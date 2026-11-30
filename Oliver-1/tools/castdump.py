"""OLIVER-CASTDUMP v1: простыня кадров ROI во время зажатого заброса.
Смотрим глазами: полоса есть в каждом кадре или нет, и где она.
Запуск: DISPLAY=:0 ./venv/bin/python tools/castdump.py  (держи заброс 4 с)
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image, ImageDraw
from app import config, gamewin
from vision.capture import Capture
cfg = config.load()
cap = Capture(); mon = cap.open()
reg = gamewin.GameWin(cfg).region([mon["width"], mon["height"]])
if reg is None:
    print("окно игры не найдено"); raise SystemExit(1)
c = cfg.get("cast", {})
x0, x1 = int(c["roi_x0"]*reg["width"]), int(c["roi_x1"]*reg["width"])
y0, y1 = int(c["roi_y0"]*reg["height"]), int(c["roi_y1"]*reg["height"])
print("окно %dx%d · ROI x %d..%d y %d..%d · ДЕРЖИ ЗАБРОС 4 с" % (reg["width"], reg["height"], x0, x1, y0, y1))
t0 = time.monotonic(); shots = []; rows = []
while time.monotonic() - t0 < 4.0:
    im = cap.grab(reg).convert("RGB")
    a = np.asarray(im, dtype=np.int16)
    sub = a[y0:y1, x0:x1]
    R, G, B = sub[:,:,0], sub[:,:,1], sub[:,:,2]
    red = (R-G > 25) & (R-B > 25) & (R >= 110)
    yellow = (R >= 110) & (G >= 88) & ((R-B) > 40) & ((G-B) > 40) & (np.abs(R-G) <= 60)
    warm = red | yellow
    best = (0, 0, 0)
    for yy in range(warm.shape[0]):
        idx = np.flatnonzero(warm[yy])
        if not len(idx):
            continue
        for s in np.split(idx, np.where(np.diff(idx) != 1)[0] + 1):
            if len(s) > best[0]:
                best = (len(s), yy, yy+1)
    run, by0, by1 = best
    found = run >= 6
    rows.append((round(time.monotonic()-t0, 2), "DA" if found else "net", run, by0+y0, by1+y0))
    crop = im.crop((x0, y0, x1, y1)).resize(((x1-x0)*2, (y1-y0)*2), Image.NEAREST)
    shots.append((crop, found, run))
    time.sleep(0.3)
cap.sct.close()
cols = 4; cw = (x1-x0)*2; ch = (y1-y0)*2
rn = (len(shots)+cols-1)//cols
sheet = Image.new("RGB", (cols*cw, rn*(ch+18)), (20, 20, 20))
d = ImageDraw.Draw(sheet)
for k, (crop, found, run) in enumerate(shots):
    cx = (k % cols)*cw; cy = (k//cols)*(ch+18)
    sheet.paste(crop, (cx, cy+18))
    d.text((cx+2, cy+2), "%s run=%d" % ("DA" if found else "net", run),
           fill=(0, 255, 0) if found else (255, 80, 80))
sheet.save("logs/castdump/sheet.png")
for r in rows:
    print(r)
print("простыня: logs/castdump/sheet.png  — пришли её мне")
