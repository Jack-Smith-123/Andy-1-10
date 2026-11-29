"""CLI-замеры полос: python tools/bar.py <папка с кадрами> [...]"""
import os
import re
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from analysis import bars

def meta_dt(folder, n):
    p = os.path.join(folder, "meta.txt")
    if not os.path.exists(p):
        return None
    txt = open(p, encoding="utf-8").read()
    d = re.search(r"длительность=([\d.]+)", txt)
    return float(d.group(1)) / max(1, n - 1) if d else None

for folder in (sys.argv[1:] or [os.path.join(config.ROOT, "mini", "try01")]):
    fs = sorted(f for f in os.listdir(folder) if f.lower().endswith(".png"))
    if not fs:
        print("нет кадров: " + folder)
        continue
    ims = [Image.open(os.path.join(folder, f)).convert("RGB") for f in fs]
    dt = meta_dt(folder, len(ims))
    print("=== %s  кадров %d  %dx%d  интервал %s ==="
          % (folder, len(ims), ims[0].width, ims[0].height,
             "%.1f мс" % (dt * 1000) if dt else "неизвестно"))
    res = bars.scan(ims, config.load().get("bars", {}), dt=dt)
    if not res:
        print("ПОЛОСЫ НЕ НАЙДЕНЫ в первых %d кадрах" % bars.DEF["scan_first"])
        continue
    st = bars.stats(res, dt)
    print("\n".join(st["lines"]))
    print("  кадр  поплX   рыбаX  заливX  зонаL зонаR  совп")
    for r in res["rows"][:30]:
        al = "-" if r["bx"] is None or r["fx"] is None else (
            "да" if abs(r["bx"] - r["fx"]) <= int(res["q"]["align_tol"]) else "НЕТ")
        print("  %4d %7s %7s %7s %6s %6s  %s"
              % (r["i"],
                 "%.1f" % r["bx"] if r["bx"] is not None else "-",
                 "%.1f" % r["fx"] if r["fx"] is not None else "-",
                 "%.1f" % r["fillx"] if r["fillx"] is not None else "-",
                 r["zl"], r["zr"], al))
    out = os.path.join(config.ROOT, "logs",
                       "bar_" + "_".join(folder.rstrip("/").split("/")[-2:]) + ".csv")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("кадр,t,поплавокX,рыбаX,заливкаX,зонаL,зонаR\n")
        for r in res["rows"]:
            fh.write("%d,%s,%s,%s,%s,%s,%s\n" % (r["i"], r["t"], r["bx"], r["fx"],
                                                 r["fillx"], r["zl"], r["zr"]))
    print("  сохранено: " + out)
