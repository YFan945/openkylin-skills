"""Plan-Confirm 安全框架专项测试：策略基线、防重放、防篡改、TTL、漂移与脱敏。"""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import plan_confirm as pc  # noqa: E402


class PlanConfirmTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.state_dir = Path(self.tmpdir.name) / "state"
        self.store = pc.PlanStore(self.state_dir)
        self.base_time = datetime(2026, 12, 5, 10, 0, 0, tzinfo=timezone.utc)
        self.secret = b"openkylin-trusted-host-secret-32b!"
        self.secret_file = Path(self.tmpdir.name) / "host_secret.key"
        self.secret_file.write_bytes(self.secret)
        if os.name == "posix":
            os.chmod(self.secret_file, 0o600)
        self.sample_snapshot = {
            "load_state": "loaded",
            "active_state": "active",
            "sub_state": "running",
            "main_pid": 4242,
            "invocation_id": "11112222333344445555666677778888",
            "fragment_path": "/home/user/.config/systemd/user/demo.service",
            "need_daemon_reload": False,
        }

    def tearDown(self):
        self.tmpdir.cleanup()

    def _create_sample_plan(self, ttl=180):
        return self.store.create_plan(
            skill="linux-systemd",
            action="restart",
            scope="user",
            target="demo.service",
            pre_snapshot=dict(self.sample_snapshot),
            risk_level="medium",
            impact_summary="restart demo.service",
            manual_command=["systemctl", "--user", "restart", "--", "demo.service"],
            ttl_seconds=ttl,
            now_fn=lambda: self.base_time,
        )

    def test_protected_openkylin_units_are_blocked_by_policy(self):
        policy = {
            "allowed_mutations": ["start", "stop", "restart", "reload"],
            "allowed_scopes": ["user", "system"],
            "allow_unlisted_user_units": True,
            "allow_unlisted_system_units": True,
            "protected_units": list(pc.DEFAULT_PROTECTED_UNITS),
        }
        engine = pc.PolicyEngine(policy)
        protected_samples = [
            ("system", "systemd-journald.service"),
            ("system", "NetworkManager.service"),
            ("system", "ssh.service"),
            ("system", "ssh@127.0.0.1:22.service"),
            ("system", "lightdm.service"),
            ("user", "ukui-session.service"),
            ("user", "kylin-wlcom.service"),
            ("user", "pipewire.service"),
            ("user", "pulseaudio.service"),
            ("user", "gvfs-daemon.service"),
            ("user", "xdg-desktop-portal.service"),
            ("user", "fcitx5.service"),
            ("user", "ibus-daemon.service"),
            ("system", "dbus.service"),
            ("system", "polkit.service"),
        ]
        for scope, unit in protected_samples:
            with self.subTest(scope=scope, unit=unit):
                decision = engine.evaluate_mutation("restart", scope, unit)
                self.assertFalse(decision.allowed)
                self.assertEqual(decision.code, "E_PROTECTED_UNIT")

    def test_system_scope_requires_explicit_allowlist_by_default(self):
        policy = {
            "allowed_mutations": ["start", "stop", "restart", "reload"],
            "allowed_scopes": ["user", "system"],
            "allow_unlisted_user_units": True,
            "allow_unlisted_system_units": False,
            "system_unit_allowlist": ["nginx.service"],
            "protected_units": list(pc.DEFAULT_PROTECTED_UNITS),
        }
        engine = pc.PolicyEngine(policy)
        denied = engine.evaluate_mutation("restart", "system", "redis.service")
        self.assertFalse(denied.allowed)
        self.assertEqual(denied.code, "E_UNIT_NOT_ALLOWED")

        allowed = engine.evaluate_mutation("restart", "system", "nginx.service")
        self.assertTrue(allowed.allowed)
        self.assertEqual(allowed.risk_level, "high")

    def test_plan_tampering_is_detected_on_load(self):
        plan = self._create_sample_plan()
        plan_path = self.state_dir / "plans" / f"{plan['plan_id']}.json"
        raw = json.loads(plan_path.read_text(encoding="utf-8"))
        raw["target"] = "other.service"
        plan_path.write_text(json.dumps(raw), encoding="utf-8")

        with self.assertRaises(pc.PlanConfirmError) as ctx:
            self.store.load_plan(plan["plan_id"])
        self.assertEqual(ctx.exception.code, "E_PLAN_TAMPERED")

    def test_plan_expiration_rejects_and_marks_expired(self):
        plan = self._create_sample_plan(ttl=60)
        after_ttl = self.base_time + timedelta(seconds=61)
        with self.assertRaises(pc.PlanConfirmError) as ctx:
            self.store.check_pending_and_fresh(plan, now_fn=lambda: after_ttl)
        self.assertEqual(ctx.exception.code, "E_PLAN_EXPIRED")
        reloaded = self.store.load_plan(plan["plan_id"])
        self.assertEqual(reloaded["status"], "expired")

    def test_valid_host_hmac_receipt_and_nonce_replay_rejection(self):
        plan = self._create_sample_plan()
        receipt = pc.issue_host_receipt(
            plan["plan_id"],
            plan["plan_digest"],
            self.secret,
            approver="kylinbot-ui",
            approved_at=self.base_time + timedelta(seconds=10),
        )
        check_time = lambda: self.base_time + timedelta(seconds=15)
        verified = pc.verify_host_receipt(plan, receipt, self.store, secret=self.secret, now_fn=check_time)
        self.assertEqual(verified["channel"], "host_hmac_receipt")
        self.assertEqual(verified["approver"], "kylinbot-ui")

        # 同一 nonce 再次验证必须被重放防线拦截
        with self.assertRaises(pc.PlanConfirmError) as ctx:
            pc.verify_host_receipt(plan, receipt, self.store, secret=self.secret, now_fn=check_time)
        self.assertEqual(ctx.exception.code, "E_CONFIRMATION_REPLAY")

    def test_forged_receipt_signature_is_rejected(self):
        plan = self._create_sample_plan()
        receipt = pc.issue_host_receipt(
            plan["plan_id"],
            plan["plan_digest"],
            b"wrong-secret-forged-by-untrusted-model",
            approved_at=self.base_time + timedelta(seconds=5),
        )
        with self.assertRaises(pc.PlanConfirmError) as ctx:
            pc.verify_host_receipt(
                plan,
                receipt,
                self.store,
                secret=self.secret,
                now_fn=lambda: self.base_time + timedelta(seconds=10),
            )
        self.assertEqual(ctx.exception.code, "E_CONFIRMATION_INVALID")

    def test_missing_host_gate_degrades_plan_to_export_only(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(pc.ENV_CONFIRM_SECRET_FILE, None)
            plan = self._create_sample_plan()
        self.assertFalse(plan["host_confirmation_available"])
        self.assertEqual(plan["execution_mode"], "export_only")
        self.assertEqual(plan["manual_command_text"], "systemctl --user restart -- demo.service")

    def test_state_drift_detection_catches_invocation_and_pid_changes(self):
        changed = dict(self.sample_snapshot)
        changed["main_pid"] = 9999
        changed["invocation_id"] = "aaaa1111bbbb2222cccc3333dddd4444"
        diffs = pc.detect_state_drift(
            self.sample_snapshot,
            changed,
            ("load_state", "active_state", "sub_state", "main_pid", "invocation_id"),
        )
        fields = [d["field"] for d in diffs]
        self.assertEqual(fields, ["main_pid", "invocation_id"])

    def test_sanitize_text_and_audit_logger_redact_sensitive_data(self):
        raw_msg = (
            "\x1b[31mError\x1b[0m at 2026-12-05T10:00:00Z 18:05:33 host=192.0.2.25 "
            "ipv6=2001:db8::42 linklocal=fe80::1 loopback6=::1 mac=aa:bb:cc:dd:ee:ff "
            "token=supersecret123 loopback=127.0.0.1"
        )
        cleaned = pc.sanitize_text(raw_msg)
        self.assertNotIn("\x1b", cleaned)
        self.assertIn("2026-12-05T10:00:00Z", cleaned)
        self.assertIn("18:05:33", cleaned)
        self.assertNotIn("192.0.2.25", cleaned)
        self.assertNotIn("2001:db8::42", cleaned)
        self.assertNotIn("fe80::1", cleaned)
        self.assertIn("::1", cleaned)
        self.assertNotIn("aa:bb:cc:dd:ee:ff", cleaned)
        self.assertNotIn("supersecret123", cleaned)
        self.assertIn("[IP_REDACTED]", cleaned)
        self.assertIn("[IPV6_REDACTED]", cleaned)
        self.assertIn("[MAC_REDACTED]", cleaned)
        self.assertIn("token=[REDACTED]", cleaned)
        self.assertIn("127.0.0.1", cleaned)

        audit_file = self.state_dir / "audit.jsonl"
        logger = pc.AuditLogger(audit_file)
        logger.append({"note": raw_msg, "unit": "demo.service"}, now_fn=lambda: self.base_time)
        content = audit_file.read_text(encoding="utf-8")
        self.assertNotIn("192.0.2.25", content)
        self.assertNotIn("2001:db8::42", content)
        self.assertNotIn("supersecret123", content)
        parsed = json.loads(content.strip())
        self.assertEqual(parsed["recorded_at"], "2026-12-05T10:00:00Z")

    def test_host_secret_loader_rejects_short_or_missing_secret(self):
        short_file = Path(self.tmpdir.name) / "short.key"
        short_file.write_bytes(b"too-short")
        if os.name == "posix":
            os.chmod(short_file, 0o600)
        with self.assertRaises(pc.PlanConfirmError) as ctx1:
            pc.load_host_secret(str(short_file))
        self.assertEqual(ctx1.exception.code, "E_HOST_GATE_MISCONFIGURED")

        with self.assertRaises(pc.PlanConfirmError) as ctx2:
            pc.load_host_secret(str(Path(self.tmpdir.name) / "nonexistent.key"))
        self.assertEqual(ctx2.exception.code, "E_HOST_GATE_MISCONFIGURED")

    def test_corrupted_nonces_file_fails_closed(self):
        self.state_dir.mkdir(parents=True, exist_ok=True)
        nonces_path = self.state_dir / "used_nonces.json"
        nonces_path.write_text("{broken-json", encoding="utf-8")
        with self.assertRaises(pc.PlanConfirmError) as ctx1:
            self.store.record_nonce_once("a" * 32)
        self.assertEqual(ctx1.exception.code, "E_STATE_CORRUPTED")

        nonces_path.write_text('{"unexpected": "dict"}', encoding="utf-8")
        with self.assertRaises(pc.PlanConfirmError) as ctx2:
            self.store.record_nonce_once("b" * 32)
        self.assertEqual(ctx2.exception.code, "E_STATE_CORRUPTED")

    def test_prune_stale_plans_removes_old_and_keeps_recent(self):
        old_plan = self._create_sample_plan(ttl=60)
        old_path = self.state_dir / "plans" / f"{old_plan['plan_id']}.json"
        self.assertTrue(old_path.is_file())

        # 两天后创建新计划时，应自动清理超过 24 小时保留期的旧计划，同时保留新计划
        later = self.base_time + timedelta(hours=48)
        new_plan = self.store.create_plan(
            skill="linux-systemd",
            action="restart",
            scope="user",
            target="demo.service",
            pre_snapshot=dict(self.sample_snapshot),
            risk_level="medium",
            impact_summary="restart demo.service",
            manual_command=["systemctl", "--user", "restart", "--", "demo.service"],
            ttl_seconds=180,
            now_fn=lambda: later,
        )
        new_path = self.state_dir / "plans" / f"{new_plan['plan_id']}.json"
        self.assertFalse(old_path.exists())
        self.assertTrue(new_path.is_file())

    def test_interactive_tty_confirmation_uses_injected_now_fn(self):
        plan = self._create_sample_plan()
        fixed = self.base_time + timedelta(seconds=42)
        confirmed = pc.verify_interactive_tty_confirmation(
            plan,
            input_fn=lambda _: "CONFIRM restart demo.service",
            is_tty=True,
            now_fn=lambda: fixed,
        )
        self.assertEqual(confirmed["approved_at"], "2026-12-05T10:00:42Z")


if __name__ == "__main__":
    unittest.main()
