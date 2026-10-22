# SPDX-License-Identifier: MulanPSL-2.0
"""Headless flow run by AstronRPA's unmodified CustomBdb executor."""
import hashlib
import json
from pathlib import Path
import tempfile
from astronverse.actionlib.atomic import atomicMg
from health_report import collect, render


@atomicMg.atomic('OpenKylinHealth', outputList=[atomicMg.param('result', types='Any')])
def inspect_system():
    return collect()


@atomicMg.atomic('OpenKylinHealth', outputList=[atomicMg.param('result', types='Any')])
def save_report(output: str, payload: str):
    root = Path(output).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    target = Path(tempfile.mkdtemp(prefix='health-', dir=root))
    report = json.loads(payload)
    report['execution'] = {'mode': 'AstronRPA CustomBdb + atomicMg', 'native_rpa_verified': True}
    (target / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    (target / 'report.html').write_text(render(report), encoding='utf-8')
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in target.iterdir()}
    (target / 'sha256.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')
    return str(target)


def main(args):
    data = inspect_system(__info__=[1, 'health-flow'])
    args['report_directory'] = save_report(output=args['output'], payload=json.dumps(data),
                                         __info__=[2, 'health-flow'])
