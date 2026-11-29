import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image

from app import config
from vision import legacy
from vision.capture import Capture

config.DEFAULTS["detector"].update(legacy.PARAMS)
cfg = config.load()
p = cfg["detector"]
OUT = os.path.join(config.ROOT, "logs")


def stat(name, im, save=None):
    t0 = time.perf_counter()
    r = legacy.analyze(im, p)
    ms = (time.perf_counter() - t0) * 1000.0
    if save:
        im.save(os.path.join(OUT, save))
    if r:
        print("%-26s %7.1fмс %dx%d красн=%-6d комп=%-5d всего=%-4d 3x3=%d"
              % (name, ms, im.width, im.height, r["n"], r["ncomp"], r["total"], r["blob"]))
    else:
        print("%-26s %7.1fмс %dx%d КРАСНОЕ НЕ НАЙДЕНО" % (name, ms, im.width, im.height))


def main():
    cap = Capture()
    cap.open()
    stat("live кадр", cap.grab(cap.region(cfg)), "live_region.png")
    stat("live весь экран", cap.grab(dict(cap.mon)), "live_full.png")
    paths = []
    for root, _, fs in os.walk(os.path.join(config.ROOT, "shots")):
        for f in sorted(fs):
            if f.endswith(".png"):
                paths.append(os.path.join(root, f))
    for path in sorted(paths)[:4]:
        label = os.path.basename(os.path.dirname(path)) + "/" + os.path.basename(path)
        stat(label, Image.open(path).convert("RGB"))
    print("")
    print("сохранено: logs/live_region.png и logs/live_full.png")


main()
