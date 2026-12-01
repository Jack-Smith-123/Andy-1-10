"""OLIVER-CASTBAR v8: рейка заряда = ТОЛЬКО яркий красный, горизонтальный пробег.
Жёлтая фаза (v7) припаркована: [ЗАМЕР] не помогла (41% против 43%), цвет всегда красный.
Пробег на строку отсекает диагональную лозу; плотность отсекает воду.
Покрытие ~46% при удержании — это duty cycle полосы [ЗАМЕР по простыне],
поэтому основную надёжность даёт фьюжн с ЛКМ (app/loop._cast_signal).
"""
import numpy as np

DEF = dict(roi_y0=0.689, roi_y1=0.75, roi_x0=0.389, roi_x1=0.601,
           red=25, red_min=110,
           min_run=6, min_h=4, max_h=30, min_w=6, max_w=260,
           min_red_px=20, min_density=0.5,
           gone_ms=1200, hunt_ms=8000, cast_max_ms=6000,
           use_mouse=True, hold_ms=150, bar_ttl_ms=600, release_ms=120)


def _longest(row):
    idx = np.flatnonzero(row)
    if not len(idx):
        return (0, 0, 0)
    best = (0, 0, 0)
    start = prev = idx[0]
    for v in idx[1:]:
        if v != prev + 1:
            if prev - start + 1 > best[0]:
                best = (prev - start + 1, start, prev + 1)
            start = v
        prev = v
    if prev - start + 1 > best[0]:
        best = (prev - start + 1, start, prev + 1)
    return best


def detect(arr, cfg):
    p = dict(DEF)
    p.update(cfg.get("cast", {}))
    a = np.asarray(arr, dtype=np.int16)
    H, W = a.shape[:2]
    Y0, Y1 = int(H * p["roi_y0"]), int(H * p["roi_y1"])
    X0, X1 = int(W * p["roi_x0"]), int(W * p["roi_x1"])
    sub = a[Y0:Y1, X0:X1]
    R, G, B = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2]
    red = (R - G > p["red"]) & (R - B > p["red"]) & (R >= p["red_min"])
    hb = red.shape[0]
    rowbest = [_longest(red[y]) for y in range(hb)]
    runs = np.array([r[0] for r in rowbest])
    rows_max = int(runs.max()) if runs.size else 0
    ok = runs >= int(p["min_run"])
    bands = []
    start = None
    for i, v in enumerate(ok):
        if v and start is None:
            start = i
        if start is not None and (not v or i == len(ok) - 1):
            bands.append((start, i if not v else i + 1))
            start = None
    out = dict(found=False, rows_max=rows_max, w=0, h=0,
               red_in=0, density=0.0, why="no-band")
    best = None
    for (y0, y1) in bands:
        h = y1 - y0
        if h < int(p["min_h"]) or h > int(p["max_h"]):
            continue
        x0 = min(rowbest[y][1] for y in range(y0, y1))
        x1 = max(rowbest[y][2] for y in range(y0, y1))
        w = x1 - x0
        if w < int(p["min_w"]) or w > int(p["max_w"]):
            continue
        red_in = int(red[y0:y1, x0:x1].sum())
        dens = red_in / float(w * h)
        if red_in < int(p["min_red_px"]) or dens < float(p["min_density"]):
            continue
        score = dens * h
        if best is None or score > best[0]:
            best = (score, dict(found=True, why="ok", rows_max=rows_max,
                                x0=X0 + x0, y0=Y0 + y0, x1=X0 + x1, y1=Y0 + y1,
                                w=w, h=h, red_in=red_in, density=round(dens, 2)))
    if best:
        return best[1]
    if bands:
        y0, y1 = bands[0]
        h = y1 - y0
        out["h"] = h
        out["why"] = "h" if (h < int(p["min_h"]) or h > int(p["max_h"])) else "density"
    return out
