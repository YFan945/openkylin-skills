# SPDX-License-Identifier: MulanPSL-2.0
import json
from pathlib import Path
import subprocess
import threading
import unittest
from unittest.mock import patch, Mock
import urllib.request
import urllib.error

import health_report as health
import serve


class DiagnosticsTests(unittest.TestCase):
    def collect(self, *, stale=False, failed=False, limited=False):
        def read(path, *args, **kwargs):
            return 'ID=openkylin\nPRETTY_NAME="openKylin 3.0"\nVERSION_ID=3.0' if path.as_posix()=='/etc/os-release' else 'MemTotal: 1000 kB\nMemAvailable: 500 kB'
        def run(argv):
            if failed: return -1, '', 'TimeoutExpired'
            if argv[0]=='journalctl': return 0, '', 'You are not seeing messages from other users.' if limited else ''
            return 0, '', ''
        stamp=Mock()
        stamp.is_file.return_value=True
        stamp.name='repo_Packages'
        stamp.stat.return_value.st_mtime=0 if stale else health.datetime.now().timestamp()
        with patch.object(Path,'read_text',read), patch.object(Path,'glob',return_value=[stamp]), patch.object(health,'command',run):
            return health.collect()

    def test_failed_commands_are_unknown(self):
        results={c['id']:c['status'] for c in self.collect(failed=True)['checks']}
        self.assertEqual([results[k] for k in ('services','updates','journal')],['unknown']*3)

    def test_stale_cache_is_unknown(self):
        self.assertEqual(next(c for c in self.collect(stale=True)['checks'] if c['id']=='updates')['status'],'unknown')

    def test_limited_logs_are_unknown(self):
        self.assertEqual(next(c for c in self.collect(limited=True)['checks'] if c['id']=='journal')['status'],'unknown')

    def test_wrong_system_rejected(self):
        with patch.object(Path,'read_text',return_value='ID=other'):
            with self.assertRaises(RuntimeError): health.collect()

    def test_html_escapes_system_and_check_text(self):
        report=self.collect()
        report['system']['name']='<script>alert(1)</script>'
        report['checks'][0]['evidence']='<img src=x onerror=alert(1)>'
        output=health.render(report)
        self.assertNotIn('<script>',output)
        self.assertNotIn('<img',output)
        self.assertIn('&lt;script&gt;',output)

    def test_command_timeout(self):
        with patch.object(subprocess,'run',side_effect=subprocess.TimeoutExpired('test',20)):
            self.assertEqual(health.command(['test']),(-1,'','TimeoutExpired'))


class BridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        serve.TOKEN='a'*48
        cls.server=serve.ThreadingHTTPServer(('127.0.0.1',0),serve.Handler)
        cls.worker=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.worker.start()
        cls.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join()

    def call(self,body=b'{}',authorized=True):
        headers={'Authorization':'Bearer '+serve.TOKEN} if authorized else {}
        req=urllib.request.Request('http://127.0.0.1:'+str(self.server.server_port)+'/inspect',data=body,headers=headers)
        try:
            with self.opener.open(req,timeout=5) as r: return r.status,json.load(r)
        except urllib.error.HTTPError as e:
            return e.code,json.load(e)

    def test_requires_authentication(self):
        with patch.object(serve.subprocess,'run') as run:
            self.assertEqual(self.call(authorized=False)[0],401)
            run.assert_not_called()

    def test_rejects_commands_and_invalid_json(self):
        with patch.object(serve.subprocess,'run') as run:
            for body in (b'{"command":"whoami"}',b'{'):
                self.assertEqual(self.call(body)[0],400)
            self.assertEqual(self.call(b'x'*1025)[0],413)
            run.assert_not_called()

    def test_busy_run_rejected(self):
        with serve.LOCK:
            self.assertEqual(self.call()[0],409)

    def test_failed_native_execution_is_not_success(self):
        with patch.object(serve.subprocess,'run',return_value=Mock(returncode=1)):
            self.assertEqual(self.call(),(500,{'error':'native_rpa_failed'}))

    def test_native_timeout(self):
        with patch.object(serve.subprocess,'run',side_effect=subprocess.TimeoutExpired('native',150)):
            self.assertEqual(self.call()[0],504)


if __name__=='__main__':
    unittest.main()
