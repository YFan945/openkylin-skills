#!/bin/sh
# SPDX-License-Identifier: MulanPSL-2.0
# 自测：把 references/sample-hello 复制到临时目录，依次执行 check / dry-run / build。
set -e
SKILL_DIR=$(cd "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d /tmp/devops-dpkg-build-selftest.XXXXXX)
cp -r "$SKILL_DIR/references/sample-hello" "$WORK/ok-sample-hello"
cd "$WORK/ok-sample-hello"
python3 "$SKILL_DIR/scripts/main.py" check .
python3 "$SKILL_DIR/scripts/main.py" build . --dry-run
python3 "$SKILL_DIR/scripts/main.py" build .
ls -l "$WORK"
echo "自测完成，临时目录：$WORK（可自行删除）"
