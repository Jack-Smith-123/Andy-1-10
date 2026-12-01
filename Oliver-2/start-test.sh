#!/usr/bin/env bash
# Oliver-2: отладочный запуск cycle_live. БЕЗ авторыбалки.
# Примеры:
#   ./start-test.sh --secs 120 --wet --human
#   ./start-test.sh --secs 60 --dry
cd "$(dirname "$(readlink -f "$0")")" || exit 1
mkdir -p logs
export DISPLAY="${DISPLAY:-:0}"
PY="$PWD/venv/bin/python"
if [ ! -x "$PY" ]; then echo "нет venv: $PY"; exit 1; fi
echo "python: $PY"
echo "аргументы: $@"
"$PY" -u tools/cycle_live.py "$@" 2>&1 | tee logs/test_last.log
echo
echo "=== авто-разбор ==="
"$PY" tools/runstat.py
exit "${PIPESTATUS[0]}"
