"""Реплей триггера клёва: задержка и ложные срабатывания по наборам."""
import os
import re
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from vision import legacy
from vision import core_legacy as core

def times_of(folder, n):
    p = os.path.join(folder, "marks.txt")
    if os.path.exists(p):
        rows, on = [], False
        for ln in open(p, encoding="utf-8"):
            if ln.startswith("КАДРЫ:"):
                on = True
                continue
            if not on:
                continue
            t = ln.split()
            if len(t) >= 4:
                try:
                    rows.append(float(t[1]))
                except ValueError:
                    pass
        if len(rows) >= n:
            return rows[:n], "marks.txt"
    p = os.path.join(folder, "meta.txt")
    if os.path.exists(p):
        m = re.search(r"длительность=([\d.]+)", open(p, encoding="utf-8").read())
        if m:
            d = float(m.group(1)) / max(1, n - 1)
            return [i * d for i in range(n)], "meta среднее"
    return [i / 12.0 for i in range(n)], "нет времени"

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
            out[name] = (cls, p, fs)
    return out

def series(folder, fs, p):
    rows = []
    for f in fs:
        a = np.asarray(Image.open(os.path.join(folder, f)).convert("RGB"), dtype=np.int16)
        an = core.anchor(a, p["red"], p["thick"])
        if an is None:
            rows.append(None)
            continue
        t, bl, _, _ = core.blob_of(core.white(a, p["bright"], p["neutral"]), an, p)
        rows.append(dict(by=an["by"], n=an["n"], total=t, blob=bl,
                         sub=(t < p["min_total"] or bl < p["min_blob"])))
    return rows

def fires(rows, K, mode, need_by, base):
    run, out = 0, []
    for i, r in enumerate(rows):
        if r is None:
            run = 0
            continue
        d = r["by"] - base
        w = r["sub"]
        g = d >= need_by
        ok = (w and g) if mode == "wd" else (g if mode == "d" else w)
        run = run + 1 if ok else 0
        if run == K:
            out.append(i)
            run = 0
    return out

skip, args, ref = [], [], 8
for a in sys.argv[1:]:
    if a.startswith("--skip="):
        skip = a[7:].split(",")
    elif a.startswith("--ref="):
        ref = int(a[6:])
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
D = {}
print("=== НАБОРЫ (база by = медиана первых %d кадров) ===" % ref)
for name, (cls, folder, fs) in sets.items():
    rows = series(folder, fs, p)
    ts, src = times_of(folder, len(fs))
    head = [r["by"] for r in rows[:ref] if r]
    base = int(np.median(head)) if head else 0
    nsub = sum(1 for r in rows if r and r["sub"])
    calm = [r["blob"] for r in rows if r and not r["sub"]]
    D[name] = (cls, rows, ts, base)
    print("  %-16s %-5s %3d кадр  by база %3d  под водой %3d  blob покоя %s  [%s]"
          % (name, cls, len(rows), base, nsub,
             ("%d..%d" % (min(calm), max(calm))) if calm else "нет", src))
print("")
idle = [n for n in D if D[n][0] == "idle"]
bite = [n for n in D if D[n][0] == "bite"]
print("=== СЕТКА: ложные / найденные / задержка от первого «под водой» ===")
print("  режим  D  K   idle ложных   bite найдено   задержка медиана   худшая")
best = None
for mode, need in (("w", 0), ("wd", 2), ("wd", 3), ("d", 3)):
    for K in range(1, 7):
        fp, hit, lat = 0, 0, []
        for n in idle:
            cls, rows, ts, base = D[n]
            if fires(rows, K, mode, need, base):
                fp += 1
        for n in bite:
            cls, rows, ts, base = D[n]
            first = next((i for i, r in enumerate(rows) if r and r["sub"]), None)
            fr = fires(rows, K, mode, need, base)
            if fr:
                hit += 1
                if first is not None:
                    lat.append((ts[fr[0]] - ts[first]) * 1000.0)
        med = float(np.median(lat)) if lat else None
        worst = max(lat) if lat else None
        print("  %-5s %2d %2d   %d/%-9d %d/%-12d %s %s"
              % (mode, need, K, fp, len(idle), hit, len(bite),
                 ("%8.0f мс" % med) if med is not None else "       —",
                 ("%8.0f мс" % worst) if worst is not None else "       —"))
        if idle and bite and fp == 0 and hit == len(bite) and med is not None:
            if best is None or med < best[0]:
                best = (med, mode, need, K)
print("")
if not idle:
    print("НЕТ наборов idle — ложные срабатывания измерить нечем, запиши покой")
elif best:
    print("лучшее без ложных: режим=%s D=%d K=%d, задержка %.0f мс" % (best[1], best[2], best[3], best[0]))
else:
    print("ни одна комбинация не дала 0 ложных при полном покрытии клёва")
