"""OLIVER-CASTBAR v2: полоса заряда = красный заполнитель + колпачки по краям.
Замер по скрину: рейка x~0.43-0.57, y~0.71-0.73 окна (центр по X, ~72% высоты).
v1 ловил только заполнитель (min_w=60) -> 22%: ширина заполнения гуляет 0..125.
v2 ищет ВСЮ рейку (красное|серое): колпачки стоят всегда -> ширина ~144 стабильна.
ROI узкий по скрину: HP слева внизу и скилл-бар не попадают. Пороги [ГИП].
"""
import numpy as np

DEF = dict(roi_y0=0.66, roi_y1=0.78, roi_x0=0.36, roi_x1=0.64,
           red=25, gray_neutral=25, gray_min=90, gray_max=230,
           min_row=18, min_h=6, max_h=25, min_w=90, max_w=220, min_red_px=3,
           gone_ms=400, hunt_ms=8000)

def detect(arr, cfg):
    p = dict(DEF); p.update(cfg.get("cast", {}))
    a = np.asarray(arr, dtype=np.int16)
    H, W = a.shape[:2]
    y0, y1 = int(H * p["roi_y0"]), int(H * p["roi_y1"])
    x0, x1 = int(W * p["roi_x0"]), int(W * p["roi_x1"])
    sub = a[y0:y1, x0:x1]
    R, G, B = sub[:,:,0], sub[:,:,1], sub[:,:,2]
    red = (R - G > p["red"]) & (R - B > p["red"])
    mx = sub.max(2); mn = sub.min(2)
    gray = (mx - mn <= p["gray_neutral"]) & (mx >= p["gray_min"]) & (mx <= p["gray_max"])
    m = red | gray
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
    if w < int(p["min_w"]) or w > int(p["max_w"]):
        return dict(found=False)
    red_in = int(red[best[0]:best[1], nz.min():nz.max()+1].sum())
    if red_in < int(p["min_red_px"]):
        return dict(found=False)
    return dict(found=True, x0=x0 + int(nz.min()), y0=y0 + best[0],
                x1=x0 + int(nz.max()) + 1, y1=y0 + best[1], w=w, h=h, red_in=red_in)
