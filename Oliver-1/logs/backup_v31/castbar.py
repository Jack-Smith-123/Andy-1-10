"""OLIVER-CASTBAR v4: рейка заряда = красный заполнитель + серая ручка.
Логика ИЛИ: длинный красный пробег (заполнение) ИЛИ серая ручка (малое заполнение).
Лоza/листва в покое не дают ни длинного красного пробега, ни серой ручки -> нет.
Возвращает диагностику (rows_max,w,h,red_in,gray_in,run) даже когда found=False,
чтобы калибровка в превью показывала, какой порог не пройден. Пороги снаружи.
"""
import numpy as np

DEF = dict(roi_y0=0.60, roi_y1=0.90, roi_x0=0.28, roi_x1=0.75,
           red=25, gray_neutral=40, gray_min=60, gray_max=255,
           min_row=10, min_h=4, max_h=30, min_w=15, max_w=260,
           min_run=30, min_gray_px=20, min_red_px=3,
           gone_ms=400, hunt_ms=8000)

def _longest_run(row):
    idx = np.flatnonzero(row)
    if not len(idx):
        return 0
    splits = np.split(idx, np.where(np.diff(idx) != 1)[0] + 1)
    return max(len(s) for s in splits)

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
    rows_max = int(counts.max()) if counts.size else 0
    best, run, start = None, 0, 0
    for i, ok in enumerate(counts >= int(p["min_row"])):
        if ok:
            if run == 0: start = i
            run += 1
            if best is None or run > best[1] - best[0]: best = (start, i + 1)
        else:
            run = 0
    out = dict(found=False, rows_max=rows_max, w=0, h=0, red_in=0, gray_in=0, run=0)
    if best is None:
        return out
    h = best[1] - best[0]
    out["h"] = h
    if h < int(p["min_h"]) or h > int(p["max_h"]):
        return out
    cols = m[best[0]:best[1]].sum(0)
    nz = np.nonzero(cols >= max(1, int(h * 0.3)))[0]
    if not len(nz):
        return out
    w = int(nz.max()) - int(nz.min()) + 1
    out["w"] = w
    if w < int(p["min_w"]) or w > int(p["max_w"]):
        return out
    br = red[best[0]:best[1], nz.min():nz.max()+1]
    bg = gray[best[0]:best[1], nz.min():nz.max()+1]
    red_in = int(br.sum()); gray_in = int(bg.sum())
    run_max = max((_longest_run(br[i]) for i in range(br.shape[0])), default=0)
    out.update(red_in=red_in, gray_in=gray_in, run=run_max)
    ok = (red_in >= int(p["min_red_px"])
          and (run_max >= int(p["min_run"]) or gray_in >= int(p["min_gray_px"])))
    if not ok:
        return out
    out.update(found=True, x0=x0 + int(nz.min()), y0=y0 + best[0],
               x1=x0 + int(nz.max()) + 1, y1=y0 + best[1])
    return out
