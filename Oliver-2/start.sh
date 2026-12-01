#!/usr/bin/env bash
# Oliver-2: GUI-запуск (oliver.py). Свой venv, авторыбака конфига.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
mkdir -p logs logs/backup_config
export DISPLAY="${DISPLAY:-:0}"
PY="$PWD/venv/bin/python"
if [ ! -x "$PY" ]; then echo "нет venv: $PY"; exit 1; fi
if [ -f config.json ]; then
  cp config.json "logs/backup_config/config_$(date +%Y%m%d_%H%M%S).json"
  ls -t logs/backup_config/config_*.json 2>/dev/null | tail -n +11 | xargs -r rm --
fi
echo "python: $PY"
"$PY" -u oliver.py "$@" 2>&1 | tee logs/last.log
exit "${PIPESTATUS[0]}"
