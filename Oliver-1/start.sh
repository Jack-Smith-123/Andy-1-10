#!/usr/bin/env bash
# Oliver-1 v2: свой venv, если рабочий; иначе fallback на Andy.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
mkdir -p logs
export DISPLAY="${DISPLAY:-:0}"
PY=""
for cand in "$PWD/venv/bin/python" "$HOME/Apps/Andy-8/venv/bin/python"; do
  if [ -x "$cand" ] && "$cand" -c "import numpy,scipy,mss,PIL,Xlib,tkinter" >/dev/null 2>&1; then
    PY="$cand"; break
  fi
done
if [ -z "$PY" ]; then echo "нет рабочего python (numpy/scipy/mss/PIL/Xlib/tkinter)"; exit 1; fi
echo "python: $PY"
"$PY" -u oliver.py 2>&1 | tee logs/last.log
exit "${PIPESTATUS[0]}"
