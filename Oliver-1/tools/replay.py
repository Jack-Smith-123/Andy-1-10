"""Реплей триггера Oliver по наборам Andy. БЕЗ кликов, только файлы.

Путь кадра как в живом цикле: engine.analyze(im, cfg) -> Trigger.feed(t_ms, r).
Эталон Andy group1 (K=3, D=0): 0 ложных покоев, 4/4 клёва, ~176 мс медиана.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/replay.py [--gates=0,6,10,20]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from PIL import Image

from app import config
from brain.trigger import Trigger
from data.sets import load_sets
from data.times import read as read_times
from vision import engine


def first_sub(rows, gate):
    for t, r in rows:
        if r and r["bite"] and int(r.get("n", 0)) >= gate:
            return t
    return None


def run_gate(D, cfg, gate):
    tp = dict(cfg["trigger"], min_n=gate)
    idle = [n for n in D if D[n][0] == "idle"]
    bite = [n for n in D if D[n][0] == "bite"]
    fp, hit, lat, det = 0, 0, [], {}
    for name, (cls, rows, src) in D.items():
        tr = Trigger(tp)
        for t, r in rows:
            tr.feed(t, r)
        fs = first_sub(rows, gate)
        lat_ms = (tr.first_fire - fs) if (tr.first_fire is not None and fs is not None) else None
        det[name] = (tr, lat_ms)
        if cls == "idle":
            fp += 1 if tr.fires else 0
        else:
            hit += 1 if tr.first_fire is not None else 0
            if lat_ms is not None:
                lat.append(lat_ms)
    med = float(np.median(lat)) if lat else None
    worst = max(lat) if lat else None
    return fp, hit, len(idle), len(bite), med, worst, det


def main():
    gates = [0, 6, 10, 20]
    for a in sys.argv[1:]:
        if a.startswith("--gates="):
            gates = [int(x) for x in a[8:].split(",") if x.strip()]
    cfg = config.load()
    root = os.path.join(cfg["paths"]["andy_shots"], cfg["paths"]["replay_group"])
    sets = load_sets(root)
    if not sets:
        print("нет наборов в " + root)
        raise SystemExit(1)
    print("наборы: " + root)
    print("=== НАБОРЫ: кадры / lost / якорь n min-med-max / время ===")
    D = {}
    for name, (cls, folder, fs) in sets.items():
        ts, src = read_times(folder, len(fs))
        rows = []
        for f, t in zip(fs, ts):
            with Image.open(os.path.join(folder, f)) as im:
                r = engine.analyze(im.convert("RGB"), cfg)
            if r is not None:
                r.pop("arr", None)
            rows.append((t * 1000.0, r))
        D[name] = (cls, rows, src)
        ns = [int(r["n"]) for _, r in rows if r]
        lost = sum(1 for _, r in rows if r is None)
        print("  %-16s %-5s %3d кадр  lost %2d  n %s  [%s]"
              % (name, cls, len(rows), lost,
                 ("%d/%d/%d" % (min(ns), int(np.median(ns)), max(ns))) if ns else "нет", src))
    print("")
    print("=== ГЕЙТ ЯКОРЯ min_n (K=%d, D=%d) — это ЗАМЕР, не выбор ==="
          % (cfg["trigger"]["need_run"], cfg["trigger"]["min_shift"]))
    print("  min_n  ложных покой  клёв найдено  задержка медиана  худшая")
    base = None
    for g in gates:
        fp, hit, ni, nb, med, worst, det = run_gate(D, cfg, g)
        print("  %5d  %d/%-11d %d/%-12d %s %s"
              % (g, fp, ni, hit, nb,
                 ("%8.0f мс" % med) if med is not None else "       —",
                 ("%8.0f мс" % worst) if worst is not None else "       —"))
        if g == 0:
            base = (fp, hit, ni, nb, med, worst, det)
    fp, hit, ni, nb, med, worst, det = base
    print("")
    print("=== ПО КАЖДОМУ НАБОРУ при min_n=0 ===")
    for name, (cls, rows, src) in D.items():
        tr, lat_ms = det[name]
        print("  %-16s %-5s макс.серия %2d  fire %-8s задержка %-8s lost %d"
              % (name, cls, tr.max_run,
                 ("%.0fмс" % tr.first_fire) if tr.first_fire is not None else "НЕТ",
                 ("%.0fмс" % lat_ms) if lat_ms is not None else "—",
                 tr.counts["lost"]))
    print("")
    multi = [(n, det[n][0].fires) for n in D
             if D[n][0] == "bite" and det[n][0].fires > 1]
    print("=== ПОВТОРНЫЕ FIRE ВНУТРИ ОДНОГО КЛЁВА (должно быть 0) ===")
    if multi:
        for n, k in multi:
            print("  %-16s fire %d раз — ПЛОХО" % (n, k))
    else:
        print("  нет: каждый клёв = ровно 1 fire")
    print("")
    ok = (not multi and fp == 0 and hit == nb and med is not None and 150 <= med <= 200 and worst <= 250)
    print("СВЕРКА с эталоном Andy: ложных 0, клёв 4/4, медиана ~176 мс, худшая ~179 мс")
    print("РЕПЛЕЙ %s" % ("СОВПАЛ :)" if ok else "РАЗОШЁЛСЯ — разбираемся ДО окна"))


if __name__ == "__main__":
    main()
