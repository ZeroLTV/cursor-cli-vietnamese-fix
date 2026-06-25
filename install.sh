#!/usr/bin/env bash
#
# Cursor CLI Vietnamese IME Fix — installer (macOS / Linux)
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

PYTHON_CMD=""
for cmd in python3 python; do
    if command -v "$cmd" &>/dev/null; then
        PYTHON_CMD="$cmd"
        break
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    echo "[ERROR] Không tìm thấy Python. Cài tại https://python.org/downloads"
    exit 1
fi

echo ""
echo "Cursor CLI Vietnamese IME Fix"
echo ""

export PYTHONIOENCODING=utf-8

cd "$SCRIPT_DIR"
"$PYTHON_CMD" patcher.py

echo ""
echo "Chạy lại patch:"
echo "  $PYTHON_CMD $SCRIPT_DIR/patcher.py"
echo "Khôi phục:"
echo "  $PYTHON_CMD $SCRIPT_DIR/patcher.py --restore"
echo ""
