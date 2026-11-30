"""OLIVER-CASTBAR v3: рейка заряда = красный заполнитель + СЕРАЯ РУЧКА на его конце.
Ручка едет вместе с заполнением (не фиксирована), поэтому при малом заряде рейка
короткая -> v2 (min_w=90) терял кадры. v3: пороги ниже + ОБЯЗАТЕЛЬНА серая ручка
(у листвы/лозы серого нет -> покой остаётся 0%). ROI узкий по скрину.
"""
import numpy as np

DEF = dict(roi_y0=0.66, roi_y1=0.78, roi_x0=0.36, roi_x1=0.64,
           red=25, gray_neutral=25, gray_min=90, gray_max=230,
           min_row=8, min_h=4, max_h=25, min_w=20, max_w=220,
           min_red_px=3, min_gray_px=20,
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
    band_r = red[best[0]:best[1], nz.min():nz.max()+1]
    band_g = gray[best[0]:best[1], nz.min():nz.max()+1]
    red_in = int(band_r.sum()); gray_in = int(band_g.sum())
    if red_in < int(p["min_red_px"]) or gray_in < int(p["min_gray_px"]):
        return dict(found=False)
    return dict(found=True, x0=x0 + int(nz.min()), y0=y0 + best[0],
                x1=x0 + int(nz.max()) + 1, y1=y0 + best[1], w=w, h=h,
                red_in=red_in, gray_in=gray_in)
