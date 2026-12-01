"""OLIVER-CYCLE-PROBE v1 — что детектор принимает за поплавок."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from vision import legacy
from vision import core_legacy as core
from vision.capture import Capture

def main():
    cfg = config.load()
    p = legacy.params(cfg.get("detector") or {})
    cap = Capture()
    mon = cap.open()
    im = cap.grab(dict(mon))
    out = os.path.join(config.ROOT, "logs", "cycle_probe.png")
    im.save(out)
    print("экран %dx%d · PNG %s" % (mon["width"], mon["height"], out))
    r = legacy.analyze(im, p)
    if r is None:
        print("якорь не найден")
    else:
        print("ЯКОРЬ cx=%d by=%d n=%d box=%s" % (r["cx"], r["by"], r["n"], r["box"]))
        print("total=%s blob=%s bite=%s" % (r["total"], r["blob"], r["bite"]))
    a = core.np.asarray(im.convert("RGB"), dtype=core.np.int16)
    cs = core.comps(core.red_mask(a, p["red"], p["thick"]))
    cs.sort(key=len, reverse=True)
    print("красных пятен:", len(cs))
    for c in cs[:6]:
        ys = [y for y, x in c]
        xs = [x for y, x in c]
        print("  n=%d x=%d..%d y=%d..%d" % (len(c), min(xs), max(xs), min(ys), max(ys)))

if __name__ == "__main__":
    main()
