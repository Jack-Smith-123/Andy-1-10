"""CLI: физика мини-игры по CSV из tools/bar.py. Один модуль с окном Физика."""
import csv
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from analysis import barphys as bp, barphys_rep as rep

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def newest():
    d = os.path.join(ROOT, "logs")
    fs = [os.path.join(d, f) for f in os.listdir(d)
          if f.startswith("bars_") and f.endswith(".csv")]
    return max(fs, key=os.path.getmtime) if fs else None


def rows_of(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        rd = csv.reader(fh)
        next(rd, None)
        for r in rd:
            if len(r) < 5:
                continue
            try:
                out.append(dict(i=int(r[0]), t=float(r[1]),
                                acc={"True": True, "False": False}.get(r[2]),
                                bx=float(r[3]), fx=float(r[4])))
            except ValueError:
                continue
    return out


for path in (sys.argv[1:] or [newest()]):
    if not path or not os.path.exists(path):
        print("нет CSV — сначала прогони tools/bar.py")
        continue
    rows = rows_of(path)
    print("=== ФИЗИКА: %s · строк %d ===" % (path, len(rows)))
    R = bp.run(rows)
    print("\n".join(rep.lines(R)))
    print("")
    print("\n".join(rep.trans(R)))
