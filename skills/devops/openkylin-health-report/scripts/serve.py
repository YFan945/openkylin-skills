#!/usr/bin/env python3
# SPDX-License-Identifier: MulanPSL-2.0
"""Authenticated local bridge from Astron Agent to the native RPA process."""
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

LOCK = threading.Lock()
OUTPUT = Path(os.environ.get('HEALTH_OUTPUT', str(Path.home() / 'openkylin-health-reports'))).resolve()
TOKEN = os.environ.get('HEALTH_API_TOKEN', '')


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, *args):
        pass

    def respond(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/health':
            self.respond(200, {'service': 'openkylin-health-report', 'version': '0.2.0'})
        else:
            self.respond(404, {'error': 'not_found'})

    def do_POST(self):
        if self.path != '/inspect':
            return self.respond(404, {'error': 'not_found'})
        if len(TOKEN) < 32 or not hmac.compare_digest(self.headers.get('Authorization', ''), 'Bearer '+TOKEN):
            return self.respond(401, {'error': 'authentication_required'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size < 0 or size > 1024:
                return self.respond(413, {'error': 'request_too_large'})
            if json.loads(self.rfile.read(size) or b'{}') != {}:
                return self.respond(400, {'error': 'this_action_accepts_no_parameters'})
        except (ValueError, json.JSONDecodeError):
            return self.respond(400, {'error': 'invalid_json'})
        if not LOCK.acquire(blocking=False):
            return self.respond(409, {'error': 'inspection_in_progress'})
        try:
            proc = subprocess.run([sys.executable, str(Path(__file__).with_name('run_native.py')),
                                   '--output', str(OUTPUT)], capture_output=True, text=True, timeout=150)
            if proc.returncode:
                return self.respond(500, {'error': 'native_rpa_failed'})
            directory = Path(json.loads(proc.stdout)['report_directory']).resolve()
            if directory.parent != OUTPUT:
                raise ValueError('Unexpected artifact path')
            report = json.loads((directory / 'report.json').read_text())
            counts = {status: sum(c['status'] == status for c in report['checks'])
                      for status in ('ok', 'warning', 'unknown')}
            summary = f"巡检完成：正常 {counts['ok']} 项，需要关注 {counts['warning']} 项，尚不能确认 {counts['unknown']} 项。"
            return self.respond(200, {'summary': summary, 'artifact_id': directory.name, 'report': report})
        except subprocess.TimeoutExpired:
            self.respond(504, {'error': 'native_rpa_timeout'})
        except (OSError, ValueError, KeyError):
            self.respond(500, {'error': 'invalid_native_result'})
        finally:
            LOCK.release()


if __name__ == '__main__':
    if len(TOKEN) < 32:
        raise SystemExit('Set HEALTH_API_TOKEN to a random secret of at least 32 characters.')
    server = ThreadingHTTPServer((os.environ.get('HEALTH_BIND', '127.0.0.1'),
                                 int(os.environ.get('HEALTH_PORT', '18765'))), Handler)
    server.serve_forever()
