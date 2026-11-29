"""Совместный подбор min_total/min_blob/K/D: считаем НАБОРЫ, не кадры."""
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
            return rows[:n]
    p = os.path.join(folder, "meta.txt")
    if os.path.exists(p):
        m = re.search(r"длительность=([\d.]+)", open(p, encoding="utf-8").read())
        if m:
            d = float(m.group(1)) / max(1, n - 1)
            return [i * d for i in range(n)]
    return [i / 12.0 for i in range(n)]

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
        t, b, _, _ = core.blob_of(core.white(a, p["bright"], p["neutral"]), an, p)
        rows.append((t, b, an["by"], an["n"]))
    return rows

def rmax(fl):
    best, run = 0, 0
    for v in fl:
        run = run + 1 if v else 0
        best = max(best, run)
    return best

def fire_at(fl, K):
    run = 0
    for i, v in enumerate(fl):
        run = run + 1 if v else 0
        if run >= K:
            return i
    return None

def flags_of(rows, base, mt, mb, D):
    out = []
    for r in rows:
        if r is None:
            out.append(False)
            continue
        w = (r[0] < mt or r[1] < mb)
        g = ((r[2] - base) >= D) if D else True
        out.append(bool(w and g))
    return out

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
    print("нет наборов")
    raise SystemExit
data = {}
for name, (cls, folder, fs) in sets.items():
    rows = series(folder, fs, p)
    ts = times_of(folder, len(fs))
    head = [r[2] for r in rows[:8] if r]
    base = int(np.median(head)) if head else 0
    data[name] = (cls, rows, ts, base)

print("=== КАЧЕСТВО НАБОРОВ ===")
print("  набор              класс кадров  total     blob    by база  dBy макс")
sus = {}
for name, (cls, rows, ts, base) in data.items():
    tt = [r[0] for r in rows if r]
    bb = [r[1] for r in rows if r]
    dd = [r[2] - base for r in rows if r]
    if not tt:
        sus[name] = "нет якоря"
        continue
    print("  %-18s %-5s %5d  %2d..%-3d   %2d..%-3d  %5d   %+d"
          % (name, cls, len(rows), min(tt), max(tt), min(bb), max(bb), base, max(dd)))
    if cls == "idle":
        if min(tt) < 3:
            sus[name] = "в покое total min %d — белое исчезает" % min(tt)
        elif len(rows) < 20:
            sus[name] = "фрагмент %d кадров" % len(rows)

print("")
print("=== ИСКЛЮЧЕНЫ ИЗ ПОКОЯ (портят подбор) ===")
for n, why in sus.items():
    print("  %-18s %s" % (n, why))
if not sus:
    print("  нет")
clean = [n for n in data if data[n][0] == "idle" and n not in sus]
bite = [n for n in data if data[n][0] == "bite"]
print("")
print("чистых наборов покоя %d, клёва %d" % (len(clean), len(bite)))
if not clean or not bite:
    print("нужны оба класса")
    raise SystemExit

print("")
print("=== ПОИСК: ложных НАБОРОВ покоя -> 0, найдено клёва -> все ===")
print("  mt mb  K  D  ложных  найдено  задержка   запас покоя/клёва")
res = []
for mt in range(2, 7):
    for mb in range(0, 4):
        for D in (0, 2, 3, 4):
            fl = {n: flags_of(data[n][1], data[n][3], mt, mb, D) for n in data}
            for K in range(2, 6):
                fp = sum(1 for n in clean if rmax(fl[n]) >= K)
                irun = max([rmax(fl[n]) for n in clean] or [0])
                tp, lat = 0, []
                for n in bite:
                    i = fire_at(fl[n], K)
                    if i is not None:
                        tp += 1
                        j = next((k for k, v in enumerate(fl[n]) if v), i)
                        lat.append((data[n][2][i] - data[n][2][j]) * 1000.0)
                med = float(np.median(lat)) if lat else 9999.0
                brun = min([rmax(fl[n]) for n in bite] or [0])
                res.append((fp, -tp, med, mt, mb, K, D, irun, brun))
res.sort()
for fp, ntp, med, mt, mb, K, D, irun, brun in res[:14]:
    print("  %2d %2d  %2d %2d  %6d     %2d/%-2d  %7s   покой<=%2d  клёв>=%2d"
          % (mt, mb, K, D, fp, -ntp, len(bite),
             ("%.0fмс" % med) if med < 9999 else "-", irun, brun))

best = res[0]
mt, mb, K, D = best[3], best[4], best[5], best[6]
print("")
print("ЛУЧШЕЕ: min_total=%d min_blob=%d K=%d D=%d  (ложных наборов %d, клёв %d/%d)"
      % (mt, mb, K, D, best[0], -best[1], len(bite)))
print("")
print("=== ПО КАЖДОМУ НАБОРУ при лучшем ===")
for name, (cls, rows, ts, base) in data.items():
    fl = flags_of(rows, base, mt, mb, D)
    i = fire_at(fl, K)
    mark = "ИСКЛ" if name in sus else cls
    print("  %-18s %-5s серия %2d  сработал %s" % (name, mark, rmax(fl),
          ("кадр %d" % i) if i is not None else "НЕТ"))
if apply:
    cfg["detector"]["min_total"] = int(mt)
    cfg["detector"]["min_blob"] = int(mb)
    cfg.setdefault("signal", {})["need_run"] = int(K)
    cfg["signal"]["min_shift"] = int(D)
    config.save(cfg)
    print("")
    print("ЗАПИСАНО: min_total=%d min_blob=%d need_run=%d min_shift=%d" % (mt, mb, K, D))
else:
    print("")
    print("применить: та же команда с --apply")
