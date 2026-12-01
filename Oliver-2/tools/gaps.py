"""OLIVER-GAPS v1: зазоры покоя ВНУТРИ одного клёва (group1), в мс.
Основание для выбора rearm_ms. Пороги детектора не меняет.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from PIL import Image

from app import config
from data.sets import load_sets
from data.times import read as read_times
from vision import engine


def runs_of(flags):
    out, i = [], 0
    while i < len(flags):
        j = i
        while j < len(flags) and flags[j] == flags[i]:
            j += 1
        out.append((flags[i], i, j - 1))
        i = j
    return out


def main():
    cfg = config.load()
    root = os.path.join(cfg["paths"]["andy_shots"], cfg["paths"]["replay_group"])
    sets = load_sets(root)
    if not sets:
        print("нет наборов в " + root)
        raise SystemExit(1)
    print("  набор              класс нырков  зазоры покоя, мс        старый взвод 4 кадра")
    allg, old_ok = [], 0
    for name, (cls, folder, fs) in sets.items():
        ts, src = read_times(folder, len(fs))
        ts = [t * 1000.0 for t in ts]
        flags = []
        for f in fs:
            with Image.open(os.path.join(folder, f)) as im:
                r = engine.analyze(im.convert("RGB"), cfg)
            flags.append(bool(r and r["bite"]))
        rr = runs_of(flags)
        br = [x for x in rr if x[0]]
        if not br:
            print("  %-18s %-5s %6d  —" % (name, cls, 0))
            continue
        first, last = br[0][1], br[-1][2]
        inner = [(a, b) for v, a, b in rr if not v and a > first and b < last]
        gaps = [ts[b] - ts[a] for a, b in inner]
        hits = sum(1 for a, b in inner if (b - a + 1) >= 4)
        allg.extend(gaps)
        old_ok += hits
        print("  %-18s %-5s %6d  %-22s %d из %d зазоров"
              % (name, cls, len(br),
                 " ".join("%.0f" % g for g in gaps) if gaps else "нет", hits, len(inner)))
    if not allg:
        print("зазоров нет — выбирать rearm_ms не на чем")
        raise SystemExit(1)
    mx = max(allg)
    print("")
    print("ЗАМЕР: зазоров %d, медиана %.0f мс, максимум %.0f мс"
          % (len(allg), float(np.median(allg)), mx))
    print("старый взвод (4 кадра) счёл достаточными %d зазоров → отсюда повторные fire" % old_ok)
    print("новый взвод 1200 мс: запас %.1f× к максимуму" % (1200.0 / mx))
    if 1200.0 < 3.0 * mx:
        print("ВНИМАНИЕ: запаса меньше 3× — пришли вывод Квену, поднимем порог")


if __name__ == "__main__":
    main()
