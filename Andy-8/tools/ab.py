import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import config
from vision import engine, legacy
from vision.capture import Capture

config.DEFAULTS["detector"].update(legacy.PARAMS)
cfg = config.load()
OUT = os.path.join(config.ROOT, "logs")


def show(name, im, save=None):
    if save:
        im.save(os.path.join(OUT, save))
    print("%s  %dx%d" % (name, im.width, im.height))
    for eng in ("legacy", "new"):
        cfg["detector"]["engine"] = eng
        t0 = time.perf_counter()
        r = engine.analyze(im, cfg)
        ms = (time.perf_counter() - t0) * 1000.0
        if r:
            print("  %-7s %8.1fмс  красн=%-6d всего=%-5d 3x3=%-2d %s"
                  % (eng, ms, r["n"], r["total"], r["blob"],
                     "КЛЁВ" if r["bite"] else "покой"))
        else:
            print("  %-7s %8.1fмс  КРАСНОЕ НЕ НАЙДЕНО" % (eng, ms))


cap = Capture()
cap.open()
show("live кадр", cap.grab(cap.region(cfg)), "ab_region.png")
show("live весь экран", cap.grab(dict(cap.mon)), "ab_full.png")
