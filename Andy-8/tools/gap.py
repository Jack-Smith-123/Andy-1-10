"""Зазор покой/клёв по наборам + подбор bright/neutral."""
import os
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from vision import legacy
from vision import core_legacy as core

def load(root, skip):
    out = {}
    for cls in ("idle", "bite"):
        d = os.path.join(root, cls)
        if not os.path.isdir(d):
            continue
        for t in sorted(os.listdir(d)):
            p = os.path.join(d, t)
            if not os.path.isdir(p):
                continue
            name = "%s/%s" % (cls, t)
            if any(s and s in name for s in skip):
                continue
            fs = sorted(f for f in os.listdir(p) if f.lower().endswith(".png"))
            if len(fs) < 6:
                continue
            out[name] = (cls, [np.asarray(Image.open(os.path.join(p, f)).convert("RGB"),
                                          dtype=np.int16) for f in fs])
    return out

def prep(sets, p):
    out = {}
    for name, (cls, arrs) in sets.items():
        items = []
        for a in arrs:
            an = core.anchor(a, p["red"], p["thick"])
            if an is not None:
                items.append((a, an))
        out[name] = (cls, items)
    return out

def measure(items, p, bright, neutral):
    if not items:
        return dict(frac=0.0, bmin=0, bmax=0, tmin=0, tmax=0, n=0)
    ok, ts, bs = 0, [], []
    for a, an in items:
        t, b, _, _ = core.blob_of(core.white(a, bright, neutral), an, p)
        ts.append(t)
        bs.append(b)
        if t >= p["min_total"] and b >= p["min_blob"]:
            ok += 1
    return dict(frac=ok / len(items), bmin=min(bs), bmax=max(bs),
                tmin=min(ts), tmax=max(ts), n=len(items))

skip = []
args = []
for a in sys.argv[1:]:
    if a.startswith("--skip="):
        skip = a[7:].split(",")
    else:
        args.append(a)
root = args[0] if args else os.path.join(config.ROOT, "shots")
p = dict(core.P)
d = config.load()["detector"]
for k in core.P:
    if k in d:
        p[k] = int(d[k])
sets = load(root, skip)
if not sets:
    print("нет наборов в " + root)
    raise SystemExit
data = prep(sets, p)
print("=== НАБОРЫ (якорь найден / всего) ===")
for name, (cls, items) in data.items():
    print("  %-18s %-5s %d / %d" % (name, cls, len(items), len(sets[name][1])))
print("")
print("=== ТЕКУЩИЕ: bright=%d neutral=%d min_total=%d min_blob=%d ==="
      % (p["bright"], p["neutral"], p["min_total"], p["min_blob"]))
print("  набор              доля_покоя  blob      total")
for name, (cls, items) in data.items():
    v = measure(items, p, p["bright"], p["neutral"])
    print("  %-18s %.3f       %2d..%-2d    %2d..%-2d"
          % (name, v["frac"], v["bmin"], v["bmax"], v["tmin"], v["tmax"]))
print("")
idle = [n for n in data if data[n][0] == "idle"]
bite = [n for n in data if data[n][0] == "bite"]
if not idle or not bite:
    print("нужны наборы ОБОИХ классов для подбора зазора")
    raise SystemExit
print("=== ПОДБОР: gap = min(idle доля_покоя) - max(bite доля_покоя) ===")
rows = []
for bright in (90, 110, 130, 150, 170):
    for neutral in (4, 5, 6, 8, 10, 12):
        fr = {}
        for name, (cls, items) in data.items():
            fr[name] = measure(items, p, bright, neutral)["frac"]
        gi = min(fr[n] for n in idle)
        gb = max(fr[n] for n in bite)
        rows.append((round(gi - gb, 3), bright, neutral, gi, gb))
rows.sort(reverse=True)
print("  gap     bright neutral  idle_min  bite_max")
for gap, b, n, gi, gb in rows[:14]:
    print("  %+.3f  %5d  %6d    %.3f     %.3f" % (gap, b, n, gi, gb))
print("")
print("лучшее: bright=%d neutral=%d gap=%+.3f" % (rows[0][1], rows[0][2], rows[0][0]))
