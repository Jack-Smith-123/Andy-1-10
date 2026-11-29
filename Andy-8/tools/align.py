"""Реальная ЛКМ вместо F3: выравнивание по F3 и перезапись колонки ввода в CSV."""
import bisect
import csv
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from analysis import timing

ROOT = config.ROOT


def read_input(path):
    ts, lb, f3 = [], [], []
    for ln in open(path, encoding="utf-8"):
        if ln.startswith("#"):
            continue
        t = ln.split()
        if len(t) >= 3:
            ts.append(float(t[0]))
            lb.append(int(t[1]))
            f3.append(int(t[2]))
    return ts, lb, f3


def flips(vals, times):
    return [times[i] for i in range(1, len(vals)) if vals[i] != vals[i - 1]]


def at(ts, vals, t):
    i = bisect.bisect_right(ts, t) - 1
    return vals[max(0, i)]


folder = sys.argv[1].rstrip("/")
name = os.path.basename(folder)
inp = os.path.join(ROOT, "logs", "input.txt")
src = os.path.join(ROOT, "logs", "bars_%s.csv" % name)
for p in (inp, src):
    if not os.path.exists(p):
        print("нет файла: " + p)
        raise SystemExit
ts, lb, f3 = read_input(inp)
rows = list(csv.reader(open(src, encoding="utf-8")))
head, body = rows[0], [r for r in rows[1:] if len(r) >= 5]
nmax = max(int(r[0]) for r in body) + 1
times, acc, tsrc = timing.read(folder, nmax)
if times is None:
    print("в marks.txt нет покадровых времён")
    raise SystemExit
idx = [i for i in range(nmax) if i < len(times) and acc[i] is not None]
mf = flips([1 if acc[i] else 0 for i in idx], [times[i] for i in idx])
inf = flips(f3, ts)
if not mf or not inf:
    print("нет переходов F3 для выравнивания")
    raise SystemExit
best = None
for a in inf:
    for b in mf:
        t0 = a - b
        bad = sum(1 for i in idx if at(ts, f3, t0 + times[i]) != (1 if acc[i] else 0))
        if best is None or bad < best[0]:
            best = (bad, t0)
bad, t0 = best
print("выравнивание: t0=%.3f · несовпадений F3 %d из %d кадров" % (t0, bad, len(idx)))
lmb = [at(ts, lb, t0 + times[i]) for i in range(nmax)]
lf = [times[i] for i in range(1, nmax) if lmb[i] != lmb[i - 1]]
print("кадров, где ЛКМ не совпала с F3: %d из %d"
      % (sum(1 for i in idx if lmb[i] != (1 if acc[i] else 0)), len(idx)))
print("СДВИГ РЕАЛЬНОЙ ЛКМ ОТНОСИТЕЛЬНО F3:")
for m in mf:
    if not lf:
        break
    near = min(lf, key=lambda x: abs(x - m))
    print("   F3 %6.2f с → ЛКМ %6.2f с   сдвиг %+5.0f мс" % (m, near, (near - m) * 1000))
dst = os.path.join(ROOT, "logs", "bars_%s_lmb.csv" % name)
with open(dst, "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(head)
    for r in body:
        i = int(r[0])
        r = list(r)
        r[2] = "True" if lmb[i] else "False"
        w.writerow(r)
print("csv с реальной ЛКМ: " + dst)
