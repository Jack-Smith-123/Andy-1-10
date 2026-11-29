"""Проверка клавиш без GUI. Запускать при ЗАКРЫТОМ Andy."""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from app.hotkeys import Hotkeys

cfg = config.load()
hk = cfg.get("hotkeys", {})
print("конфиг:", hk)
h = Hotkeys(lambda m, s, l="info": print("[%s] %s: %s" % (l, m, s)))
h.start({hk.get("toggle", "F1"): "toggle", hk.get("record", "F2"): "record"},
        {hk.get("mark", "F3"): "mark"})
time.sleep(0.8)
print("заняты:", h.active)
print("отказали:", h.failed)
print("жми F1 / F2 / F3 (можно в окне игры), Ctrl+C — выход")
try:
    while True:
        for item in h.drain():
            print(">>>", item, time.strftime("%H:%M:%S"))
        time.sleep(0.05)
except KeyboardInterrupt:
    pass
h.stop()
