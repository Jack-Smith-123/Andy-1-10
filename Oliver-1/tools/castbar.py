"""OLIVER-CASTBAR-SCAN v2: покой vs заброс + позиция полосы.
Запуск: DISPLAY=:0 ./venv/bin/python tools/castbar.py
Первые 4 с — РУКИ УБРАТЬ (покой). Следующие 4 с — ДЕРЖАТЬ заброс.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from app import config, gamewin
from vision import castbar
from vision.capture import Capture
cfg = config.load()
cap = Capture(); mon = cap.open()
reg = gamewin.GameWin(cfg).region([mon["width"], mon["height"]])
if reg is None:
    print("окно игры не найдено — запусти Albion"); raise SystemExit(1)
print("окно %dx%d" % (reg["width"], reg["height"]))

def phase(name, secs, hold):
    print("--- %s (%.0f с): %s ---" % (name, secs, "ДЕРЖИ ЗАБРОС" if hold else "руки убери"))
    t0 = time.monotonic(); hits = []; boxes = []
    while time.monotonic() - t0 < secs:
        b = castbar.detect(np.asarray(cap.grab(reg).convert("RGB")), cfg)
        if b["found"]:
            hits.append(1); boxes.append((b["x0"], b["y0"], b["x1"], b["y1"], b["w"], b["h"]))
        time.sleep(0.05)
    n = int(secs / 0.05)
    print("  найдено %d/%d (%.0f%%)" % (len(hits), n, 100.0 * len(hits) / max(1, n)))
    if boxes:
        a = np.array(boxes)
        print("  позиция мед: x0=%d y0=%d x1=%d y1=%d · w=%d h=%d"
              % tuple(int(np.median(a[:, i])) for i in range(6)))
    return len(hits) / max(1, n), boxes

idle, _ = phase("ПОКОЙ", 4, False)
hold, hb = phase("ЗАБРОС", 4, True)
cap.sct.close()
print("")
if idle <= 0.10 and hold >= 0.5 and hb:
    print("ВЫВОД OK: в покое полосы нет, при забросе есть — ROI годен")
elif idle > 0.10:
    print("ВЫВОД: в покое ловится (%.0f%%) — ROI всё ещё цепляет HP/UI, пришли позицию" % (idle * 100))
else:
    print("ВЫВОД: при забросе не ловится — пришли позицию/скрин, покрутим ROI")
