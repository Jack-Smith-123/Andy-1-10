"""Перебор min_total / min_blob по уже посчитанным кадрам. Мгновенно, ничего не меняет."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from data import scan
from vision import legacy

config.DEFAULTS["detector"].update(legacy.PARAMS)
cfg = config.load()
files = scan.find_files(os.path.join(config.ROOT, "shots"))
info = scan.analyze_files(files, cfg)
raw = {}
for f in files:
    raw.setdefault(os.path.dirname(f), []).append(f)
sets = []
for folder, fs in sorted(raw.items()):
    pairs = [(info[f]["r"]["total"], info[f]["r"]["blob"])
             for f in fs if info[f]["r"] is not None]
    sets.append(("/".join(folder.split("/")[-2:]),
                 "bite" if "bite" in folder else "idle", pairs))

COMBO = [(3, 4), (3, 3), (3, 2), (4, 3), (5, 3), (6, 3), (4, 2), (5, 2)]


def st(pairs, mt, mb):
    fl = [(t < mt or b < mb) for t, b in pairs]
    z = sum(fl)
    dv = sum(1 for i in range(1, len(fl)) if fl[i] and not fl[i - 1])
    run = mx = 0
    for v in fl:
        run = run + 1 if v else 0
        mx = max(mx, run)
    return z, dv, mx


print("в клетке: нулей/нырков   (3,4) = текущие настройки")
print("%-14s %s" % ("набор", " ".join("%7s" % ("%d,%d" % c) for c in COMBO)))
clean = [0] * len(COMBO)
for name, cls, pairs in sets:
    cells = []
    for j, (mt, mb) in enumerate(COMBO):
        z, dv, mx = st(pairs, mt, mb)
        cells.append("%7s" % ("%d/%d" % (z, dv)))
        if cls == "idle" and z == 0 and dv == 0:
            clean[j] += 1
    print("%-14s %s" % (name, " ".join(cells)))
print("%-14s %s" % ("чистых idle", " ".join("%7d" % c for c in clean)))
print("")
print("серии погружения (макс. подряд идущих 'клёв') при 3,3:")
for name, cls, pairs in sets:
    z, dv, mx = st(pairs, 3, 3)
    print("  %-14s %-5s кадров=%-3d нулей=%-3d нырков=%-2d серия=%d"
          % (name, cls, len(pairs), z, dv, mx))
