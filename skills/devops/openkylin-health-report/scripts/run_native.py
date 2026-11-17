#!/usr/bin/env python3
# SPDX-License-Identifier: MulanPSL-2.0
"""Use the installed official executor; never fall back to standalone mode."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys


def run(output):
    from astronverse.executor.debug.bdb import CustomBdb
    from astronverse.actionlib.report import report as native_report
    import inspect
    engine_file = Path(inspect.getfile(CustomBdb))
    events = []

    class Trace:
        def info(self, event):
            events.append({'time': datetime.now(timezone.utc).isoformat(),
                           'key': getattr(event, 'key', ''), 'line': getattr(event, 'line', None),
                           'status': str(getattr(event, 'status', ''))})
        warning = info
        error = info

    def notify(event, **kwargs):
        events.append({'event': event, 'line': kwargs.get('line')})

    native_report.set_code(Trace())
    project = Path(__file__).resolve().parent / 'native_flow'
    arguments = {'output': str(Path(output).expanduser().resolve())}
    engine = CustomBdb(project_dir=str(project), ext_dir=str(project.parent),
                       notify=notify, err_handler=lambda exc: type(exc).__name__)
    try:
        engine.cmd_start(g_v={'_args': arguments})
    finally:
        native_report.set_code(None)
    target = Path(arguments['report_directory'])
    evidence = {'engine': 'astronverse.executor.debug.bdb.CustomBdb',
                'engine_sha256': hashlib.sha256(engine_file.read_bytes()).hexdigest(),
                'python': sys.version.split()[0], 'events': events}
    (target / 'rpa-trace.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
    hashes = {name: hashlib.sha256((target / name).read_bytes()).hexdigest()
              for name in ('report.html', 'report.json', 'rpa-trace.json')}
    (target / 'sha256.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')
    return str(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    print(json.dumps({'report_directory': run(parser.parse_args().output)}))
