# SPDX-License-Identifier: MulanPSL-2.0
import argparse
from pathlib import Path
import zipfile


def package(output):
    root = Path(__file__).resolve().parent.parent
    files = [root / name for name in ('SKILL.md', 'LICENSE.txt', 'preview.png')]
    for folder in ('scripts', 'references'):
        files.extend(p for p in (root / folder).rglob('*')
                     if p.is_file() and '__pycache__' not in p.parts
                     and p.suffix in ('.py', '.md', '.json', '.yaml'))
    if any(not p.is_file() for p in files):
        raise RuntimeError('Required package file is missing')
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            archive.write(path, path.relative_to(root).as_posix())
    print(f'{len(files)} files packaged')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    package(parser.parse_args().output)
