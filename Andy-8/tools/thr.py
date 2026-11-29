"""Подбор min_total/min_blob: ложные в покое против длины серии в клёве."""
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

def pairs_of(arrs, p):
    out = []
    for a in arrs:
        an = core.anchor(a, p["red"], p["thick"])
        if an is None:
            continue
        t, b, _, _ = core.blob_of(core.white(a, p["bright"], p["neutral"]), an, p)
        out.append((t, b))
    return out

def maxrun(flags):
    best, run = 0, 0
    for v in flags:
        run = run + 1 if v else 0
        best = max(best, run)
    return best

skip, args, apply = [], [], False
for a in sys.argv[1:]:
    if a.startswith("--skip="):
        skip = a[7:].split(",")
    elif a == "--apply":
        apply = True
    else:
        args.append(a)
root = args[0] if args else os.path.join(config.ROOT, "shots")
cfg = config.load()
p = dict(core.P)
for k in core.P:
    if k in cfg["detector"]:
        p[k] = int(cfg["detector"][k])
sets = load(root, skip)
if not sets:
    print("нет наборов в " + root)
    raise SystemExit
data = {}
print("=== НАБОРЫ: total и blob не зависят от порогов ===")
print("  набор              класс  кадров   total      blob")
for name, (cls, arrs) in sets.items():
    pr = pairs_of(arrs, p)
    data[name] = (cls, pr)
    ts = [t for t, b in pr]
    bs = [b for t, b in pr]
    print("  %-18s %-5s %5d   %2d..%-3d    %2d..%-3d"
          % (name, cls, len(pr), min(ts), max(ts), min(bs), max(bs)))
print("")
idle = [n for n in data if data[n][0] == "idle"]
bite = [n for n in data if data[n][0] == "bite"]
if not idle or not bite:
    print("нужны наборы ОБОИХ классов")
    raise SystemExit

def score(mt, mb):
    bad, irun, bruns = 0, 0, []
    for name, (cls, pr) in data.items():
        f = [(t < mt or b < mb) for t, b in pr]
        if cls == "idle":
            bad += sum(f)
            irun = max(irun, maxrun(f))
        else:
            bruns.append(maxrun(f))
    return bad, irun, (min(bruns) if bruns else 0)

cur = score(p["min_total"], p["min_blob"])
print("СЕЙЧАС min_total=%d min_blob=%d -> ложных кадров в покое %d, макс.серия покоя %d, мин.серия клёва %d"
      % (p["min_total"], p["min_blob"], cur[0], cur[1], cur[2]))
print("")
print("=== СЕТКА (лучше: меньше ложных, длиннее серия клёва) ===")
print("  min_total min_blob  ложных_покой  серия_покой  мин_серия_клёв")
rows = []
for mt in range(1, 9):
    for mb in range(0, 6):
        bad, irun, bmin = score(mt, mb)
        rows.append((bad, irun, -bmin, mt, mb))
rows.sort()
for bad, irun, nb, mt, mb in rows[:16]:
    print("  %8d %8d  %12d %12d %15d" % (mt, mb, bad, irun, -nb))
print("")
best = rows[0]
mt, mb = best[3], best[4]
print("ЛУЧШЕЕ: min_total=%d min_blob=%d  (ложных %d, серия покоя %d, мин.серия клёва %d)"
      % (mt, mb, best[0], best[1], -best[2]))
print("")
print("=== ПО КАЖДОМУ НАБОРУ при лучшем ===")
for name, (cls, pr) in data.items():
    f = [(t < mt or b < mb) for t, b in pr]
    first = next((i for i, v in enumerate(f) if v), None)
    print("  %-18s %-5s ложных/клёв кадров %2d из %2d  макс.серия %2d  первый %s"
          % (name, cls, sum(f), len(f), maxrun(f), first if first is not None else "-"))
if apply:
    cfg["detector"]["min_total"] = int(mt)
    cfg["detector"]["min_blob"] = int(mb)
    config.save(cfg)
    print("")
    print("ЗАПИСАНО в config.json: min_total=%d min_blob=%d" % (mt, mb))
else:
    print("")
    print("чтобы применить: добавь --apply к той же команде")
