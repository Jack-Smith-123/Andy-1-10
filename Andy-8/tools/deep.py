import os
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from vision import legacy

config.DEFAULTS["detector"].update(legacy.PARAMS)
cfg = config.load()
p = legacy.params(cfg["detector"])


def deep(folder, count=3):
    files = sorted(f for f in os.listdir(folder) if f.lower().endswith(".png"))
    print("=== %s  кадров %d ===" % (folder, len(files)))
    print("белое считается так: max(R,G,B) > %d и spread*%d < max" % (p["bright"], p["neutral"]))
    for name in files[:count]:
        im = Image.open(os.path.join(folder, name)).convert("RGB")
        r = legacy.analyze(im, p)
        if r is None:
            print("%s  КРАСНОЕ НЕ НАЙДЕНО" % name)
            continue
        a = r["arr"]
        mx, mn = a.max(2), a.min(2)
        print("%s красн=%d комп=%d bbox=%s cx=%d by=%d roi=%s всего=%d 3x3=%d"
              % (name, r["n"], r["ncomp"], r["box"], r["cx"], r["by"],
                 r["roi"], r["total"], r["blob"]))
        print("   roi_max=%d roi_min=%d roi_mean=%.1f белых_в_кадре=%d"
              % (r["roi_max"], r["roi_min"], r["roi_mean"], r["white_all"]))
        x0, y0, x1, y1 = r["roi"]
        print("   самые яркие пиксели кадра:")
        for i in np.argsort(mx.ravel())[-6:][::-1]:
            y, x = divmod(int(i), mx.shape[1])
            px = a[y, x]
            inside = x0 <= x < x1 and y0 <= y < y1
            print("     (%3d,%3d) RGB=%3d,%3d,%3d max=%3d spread=%3d %s"
                  % (x, y, px[0], px[1], px[2], mx[y, x], mx[y, x] - mn[y, x],
                     "В ОКНЕ" if inside else ""))
    print("")


for folder in (sys.argv[1:] or [os.path.join(config.ROOT, "shots", "bite", "try05"),
                                os.path.join(config.ROOT, "shots", "idle", "try05")]):
    deep(folder)
