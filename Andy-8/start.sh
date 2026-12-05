#!/usr/bin/env bash
cd "$(dirname "$(readlink -f "$0")")" || exit 1
mkdir -p logs
export DISPLAY="${DISPLAY:-:0}"
PY=./venv/bin/python
if [ ! -x "$PY" ]; then echo "нет venv: $PY"; exit 1; fi
"$PY" andy.py 2>&1 | tee logs/last.log
exit "${PIPESTATUS[0]}"
