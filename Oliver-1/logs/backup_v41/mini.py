"""OLIVER-MINI-MEASURE v1: снимаем геометрию мини-игры с записей Andy.
Зона = зелёная полоса; маркер = белое пятно на синей полосе под зоной.
Печатаем траекторию и скорости -> по ним строим контроллер (гистерезис/упреждение).
Запуск: ./venv/bin/python tools/mini.py   (игра не нужна)
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image
from app import config
from data.sets import load_sets
def masks(a):
    R, G, B = a[:,:,0], a[:,:,1], a[:,:,2]
    green = (G - R > 15) & (G - B > 15) & (G > 70)
    blue = (B - R > 15) & (B - G > 5) & (B > 70)
    mx = a.max(2); mn = a.min(2)
    white = (mn > 140) & ((mx - mn) < 50)
    return green, blue, white
def band_rows(m, min_row=30):
    counts = m.sum(1); best = None; run = 0; start = 0
    for i, ok in enumerate(counts >= min_row):
        if ok:
            if run == 0: start = i
            run += 1
            if best is None or run > best[1] - best[0]: best = (start, i + 1)
        else:
            run = 0
    return best
def read(a):
    green, blue, white = masks(a)
    H, W = a.shape[:2]
    gb = band_rows(green)
    if gb is None: return None
    y0, y1 = gb
    cols = green[y0:y1].sum(0)
    nz = np.nonzero(cols >= max(1, (y1 - y0) * 0.3))[0]
    if not len(nz): return None
    zx0, zx1 = int(nz.min()), int(nz.max()) + 1
    bb = band_rows(blue[y1:min(H, y1 + 60)], min_row=20)
    mx = None
    if bb is not None:
        by0, by1 = y1 + bb[0], y1 + bb[1]
        wc = white[by0:by1, :].sum(0)
        idx = np.nonzero(wc > 0)[0]
        if len(idx):
            mx = float(np.average(idx, weights=wc[idx]))
    return dict(zx0=zx0, zx1=zx1, zw=zx1 - zx0, marker=mx)
def main():
    root = config.load()["paths"]["andy_shots"]
    sets = load_sets(os.path.join(root, "group3"), classes=("mini",))
    if not sets:
        print("нет group3/mini"); return
    out = {}
    for name, (cls, folder, fs) in sets.items():
        traj = []
        for f in fs:
            a = np.asarray(Image.open(os.path.join(folder, f)).convert("RGB"), dtype=np.int16)
            r = read(a)
            if r: traj.append(r)
        if not traj:
            print("%s: зона не найдена" % name); continue
        zw = [t["zw"] for t in traj]
        ms = [t["marker"] for t in traj if t["marker"] is not None]
        dx = [abs(ms[i+1] - ms[i]) for i in range(len(ms) - 1)]
        rev = sum(1 for i in range(1, len(ms) - 1)
                  if (ms[i] - ms[i-1]) * (ms[i+1] - ms[i]) < 0)
        print("=== %s: кадров с зоной %d ===" % (name, len(traj)))
        print("  зона w: мед %d мин %d макс %d" % (int(np.median(zw)), min(zw), max(zw)))
        if ms:
            print("  маркер x: мин %.0f макс %.0f · скорость px/кадр мед %.1f макс %.1f · разворотов %d"
                  % (min(ms), max(ms), float(np.median(dx)) if dx else 0, max(dx) if dx else 0, rev))
            print("  первые 12: " + ", ".join("%.0f" % m for m in ms[:12]))
        out[name] = dict(n=len(traj), zw_med=int(np.median(zw)),
                         marker_min=min(ms) if ms else None,
                         marker_max=max(ms) if ms else None,
                         speed_med=float(np.median(dx)) if dx else 0,
                         speed_max=max(dx) if dx else 0, reversals=rev)
    with open("logs/mini_measure.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("отчёт: logs/mini_measure.json")
if __name__ == "__main__":
    main()
