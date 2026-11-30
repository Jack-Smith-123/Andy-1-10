"""OLIVER-CASTBAR v1: признак заброса — широкая КРАСНАЯ полоса заряда внизу окна.
Чистая функция над кадром. Ищем только в нижней центральной ROI (персонаж/удочка
выше и компактнее, полоса — широкая и тонкая). Пороги снаружи [ГИП].
"""
import numpy as np
from vision import bar

DEF = dict(roi_y0=0.70, roi_y1=0.97, roi_x0=0.20, roi_x1=0.80,
           min_row=40, min_h=3, max_h=40, min_w=60,
           gone_ms=400, hunt_ms=8000)

def detect(arr, cfg):
    p = dict(DEF); p.update(cfg.get("cast", {}))
    a = np.asarray(arr, dtype=np.int16)
    H, W = a.shape[:2]
    y0, y1 = int(H * p["roi_y0"]), int(H * p["roi_y1"])
    x0, x1 = int(W * p["roi_x0"]), int(W * p["roi_x1"])
    m = bar.mask(a[y0:y1, x0:x1], bar.PRESETS["red"])
    counts = m.sum(1)
    best, run, start = None, 0, 0
    for i, ok in enumerate(counts >= int(p["min_row"])):
        if ok:
            if run == 0: start = i
            run += 1
            if best is None or run > best[1] - best[0]: best = (start, i + 1)
        else:
            run = 0
    if best is None:
        return dict(found=False)
    h = best[1] - best[0]
    if h < int(p["min_h"]) or h > int(p["max_h"]):
        return dict(found=False)
    cols = m[best[0]:best[1]].sum(0)
    nz = np.nonzero(cols >= max(1, int(h * 0.3)))[0]
    if not len(nz):
        return dict(found=False)
    w = int(nz.max()) - int(nz.min()) + 1
    if w < int(p["min_w"]):
        return dict(found=False)
    return dict(found=True, x0=x0 + int(nz.min()), y0=y0 + best[0],
                x1=x0 + int(nz.max()) + 1, y1=y0 + best[1], w=w, h=h)
