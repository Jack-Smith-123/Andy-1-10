# MARGARET-BIG v2: захват большой карты (N) + АВТО-углы ромба по кольцу рамки.
# Кольцо = большой bbox + низкая заполненность (полое), плашка/миникарта/кнопки отсекаются.
# Углы пересчитываются КАЖДЫЙ захват -> зум и сдвиг карты учитываются автоматически.
import os
import sys
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
import mss
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live import win
from odysseus.pix import rgb_to_hsv, target_hsv
from odysseus import map as vmap
from odysseus import geom
STRUCT = np.ones((3, 3), bool)
def detect(im):
    arr = np.asarray(im.convert("RGB"))
    H, W = arr.shape[:2]
    hsv = rgb_to_hsv(arr)
    fm = target_hsv(hsv, vmap.DEFAULT_TARGETS["frame"])
    lab, n = ndimage.label(fm, structure=STRUCT)
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    best = None
    rows = []
    for i in range(1, n + 1):
        if sizes[i] < 2000:
            continue
        ys, xs = np.nonzero(lab == i)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        ba = (x1 - x0 + 1) * (y1 - y0 + 1)
        fill = sizes[i] / float(ba)
        rows.append((int(sizes[i]), (int(x0), int(y0), int(x1), int(y1)), round(fill, 3)))
        if ba > 0.12 * W * H and fill < 0.4:
            if best is None or ba > best[0]:
                best = (ba, i)
    rows.sort(key=lambda r: -r[0])
    print("frame comps (size,bbox,fill):")
    for r in rows[:6]:
        print("  ", r)
    if best is None:
        return None
    m = lab == best[1]
    ys, xs = np.nonzero(m)
    def c(sel):
        return np.array([xs[sel].mean(), ys[sel].mean()])
    return (c(ys <= ys.min() + 2), c(xs >= xs.max() - 2),
            c(ys >= ys.max() - 2), c(xs <= xs.min() + 2))
offline = "--offline" in sys.argv
if offline:
    im = Image.open("shots/big_full.png").convert("RGB")
else:
    w = win()
    print("window:", w)
    if not w:
        sys.exit(1)
    MSS = getattr(mss, "MSS", None) or mss.mss
    s = MSS()
    full = s.grab(s.monitors[1])
    im = Image.frombytes("RGB", full.size, full.bgra, "raw", "BGRX")
    im = im.crop((w["x"], w["y"], w["x"] + w["w"], w["y"] + w["h"]))
    im.save("shots/big_full.png")
    print("saved shots/big_full.png", im.size)
cs = detect(im)
if cs is None:
    print("NO ring candidate: пришли comps выше, подкручу порог или клибруем вручную")
    sys.exit(2)
fr = geom.frame(*cs)
if fr is None:
    print("degenerate corners")
    sys.exit(2)
M, top, B, para = fr
print("big corners:", [[round(float(a), 1) for a in c] for c in cs], "para=%.1f" % para)
cfg = {}
if os.path.exists("config.json"):
    cfg = json.load(open("config.json"))
cfg["big_corners"] = [[round(float(a), 2) for a in c] for c in cs]
cfg["big_para"] = round(para, 1)
json.dump(cfg, open("config.json", "w"), indent=1, ensure_ascii=False)
ov = im.copy()
dr = ImageDraw.Draw(ov)
for c in cs:
    dr.ellipse([c[0] - 4, c[1] - 4, c[0] + 4, c[1] + 4], outline=(255, 0, 255))
ov.save("shots/big_overlay.png")
print("saved config.big_corners + shots/big_overlay.png")
