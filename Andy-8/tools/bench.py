import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image

from app import config
from vision import engine, legacy
from vision.capture import Capture

config.DEFAULTS["detector"].update(legacy.PARAMS)
cfg = config.load()


def dives(flags):
    return sum(1 for i in range(1, len(flags)) if flags[i] and not flags[i - 1])


def load_shots(limit=240):
    out = []
    for r, _, fs in os.walk(os.path.join(config.ROOT, "shots")):
        for f in sorted(fs):
            if f.lower().endswith((".png", ".jpg", ".bmp")):
                out.append(os.path.join(r, f))
    return sorted(out)[:limit]


def live(n=60):
    cap = Capture()
    cap.open()
    reg = cap.region(cfg)
    return [("live/%02d" % i, cap.grab(reg)) for i in range(n)]


def run(items, eng):
    cfg["detector"]["engine"] = eng
    t0 = time.perf_counter()
    res = [engine.analyze(im, cfg) for _, im in items]
    ms = (time.perf_counter() - t0) * 1000.0 / max(1, len(items))
    return ms, [bool(r and r["bite"]) for r in res], sum(1 for r in res if r)


def main():
    paths = load_shots()
    if paths:
        items = [(p, Image.open(p).convert("RGB")) for p in paths]
        print("источник: shots/  кадров %d  размер %dx%d"
              % (len(items), items[0][1].width, items[0][1].height))
    else:
        items = live()
        print("источник: живой захват  кадров %d" % len(items))
    a_ms, a_f, a_n = run(items, "legacy")
    b_ms, b_f, b_n = run(items, "new")
    same = sum(1 for x, y in zip(a_f, b_f) if x == y)
    print("")
    print("legacy : %6.1f мс/кадр   красное найдено %d/%d" % (a_ms, a_n, len(items)))
    print("new    : %6.1f мс/кадр   красное найдено %d/%d" % (b_ms, b_n, len(items)))
    print("ускорение %.1fx   совпадение вердикта %.1f%%"
          % (a_ms / max(0.01, b_ms), 100.0 * same / len(items)))
    print("")
    groups = {}
    for (name, _), fa, fb in zip(items, a_f, b_f):
        key = os.path.dirname(name) or "live"
        g = groups.setdefault(key, {"a": [], "b": []})
        g["a"].append(fa)
        g["b"].append(fb)
    print("%-36s %7s %9s %9s" % ("набор", "кадров", "нырки L", "нырки N"))
    for k in sorted(groups):
        g = groups[k]
        print("%-36s %7d %9d %9d" % (k[-36:], len(g["a"]), dives(g["a"]), dives(g["b"])))


if __name__ == "__main__":
    main()
