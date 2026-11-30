"""OLIVER-CASTBAR-SCAN v3: покой vs заброс + геометрия рейки.
Первые 4 с — РУКИ УБРАТЬ. Следующие 4 с — ДЕРЖАТЬ заброс.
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
    t0 = time.monotonic(); hits = []; ws = []; hs = []; ri = []
    while time.monotonic() - t0 < secs:
        b = castbar.detect(np.asarray(cap.grab(reg).convert("RGB")), cfg)
        if b["found"]:
            hits.append(1); ws.append(b["w"]); hs.append(b["h"]); ri.append(b.get("red_in", 0))
        time.sleep(0.05)
    n = int(secs / 0.05)
    print("  найдено %d/%d (%.0f%%)" % (len(hits), n, 100.0 * len(hits) / max(1, n)))
    if ws:
        print("  рейка: w мед %d · h мед %d · red_in мед %d"
              % (int(np.median(ws)), int(np.median(hs)), int(np.median(ri))))
    return len(hits) / max(1, n)
idle = phase("ПОКОЙ", 4, False)
hold = phase("ЗАБРОС", 4, True)
cap.sct.close()
print("")
if idle <= 0.10 and hold >= 0.85:
    print("ВЫВОД OK: покой чистый, заброс ловится стабильно — рейка годна")
elif idle > 0.10:
    print("ВЫВОД: покой ловится (%.0f%%) — ROI цепляет лишнее, пришли позицию" % (idle * 100))
else:
    print("ВЫВОД: заброс ловится %.0f%% — пришли цифры, покрутим пороги" % (hold * 100))
