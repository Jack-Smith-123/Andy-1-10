import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import config
from vision import engine, legacy
from vision.capture import Capture

config.DEFAULTS["detector"].update(legacy.PARAMS)
cfg = config.load()


def measure(cap, reg, n=40):
    tg = ta = 0.0
    for i in range(n):
        t0 = time.perf_counter()
        im = cap.grab(reg)
        t1 = time.perf_counter()
        engine.analyze(im, cfg)
        t2 = time.perf_counter()
        if i >= 5:
            tg += t1 - t0
            ta += t2 - t1
    k = n - 5
    return tg / k * 1000.0, ta / k * 1000.0


def main():
    cap = Capture()
    cap.open()
    reg = cap.region(cfg)
    print("движок: %s" % cfg["detector"].get("engine"))
    print("%-14s %10s %10s %10s %9s" % ("область", "grab", "анализ", "итого", "потолок"))
    for name, r in (("кадр", reg), ("весь экран", dict(cap.mon))):
        g, a = measure(cap, r)
        tot = g + a
        print("%-14s %8.1fмс %8.1fмс %8.1fмс %7.1ffps"
              % ("%s %dx%d" % (name, r["width"], r["height"]), g, a, tot, 1000.0 / max(0.1, tot)))


main()
