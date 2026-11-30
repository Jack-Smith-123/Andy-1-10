"""OLIVER-CASTBAR v5: рейка заряда = ТОЛЬКО яркий насыщенный красный.
Серое убрано: обесцвеченная вода проходила gray-маску и делала «полосой» весь ROI.
Яркий красный: R-G>red, R-B>red, R>=red_min (вода/листва не проходят).
Плотность red_in/(w*h): сплошная рейка ~1.0, диагональная лоза ~0.3 -> отброс.
Так ловится и малое заполнение, и не цепляется вода/лоза. Пороги снаружи.
"""
import numpy as np
DEF = dict(roi_y0=0.69, roi_y1=0.75, roi_x0=0.39, roi_x1=0.60,
           red=25, red_min=110,
           min_row=8, min_h=4, max_h=30, min_w=15, max_w=260,
           min_red_px=20, min_density=0.5,
           gone_ms=400, hunt_ms=8000)
def detect(arr, cfg):
    p = dict(DEF); p.update(cfg.get("cast", {}))
    a = np.asarray(arr, dtype=np.int16)
    H, W = a.shape[:2]
    y0, y1 = int(H*p["roi_y0"]), int(H*p["roi_y1"])
    x0, x1 = int(W*p["roi_x0"]), int(W*p["roi_x1"])
    sub = a[y0:y1, x0:x1]
    R, G, B = sub[:,:,0], sub[:,:,1], sub[:,:,2]
    red = (R-G > p["red"]) & (R-B > p["red"]) & (R >= p["red_min"])
    counts = red.sum(1)
    rows_max = int(counts.max()) if counts.size else 0
    best, run, start = None, 0, 0
    for i, ok in enumerate(counts >= int(p["min_row"])):
        if ok:
            if run == 0: start = i
            run += 1
            if best is None or run > best[1]-best[0]: best = (start, i+1)
        else:
            run = 0
    out = dict(found=False, rows_max=rows_max, w=0, h=0, red_in=0, density=0.0, why="no-band")
    if best is None:
        return out
    h = best[1]-best[0]; out["h"] = h
    if h < int(p["min_h"]) or h > int(p["max_h"]):
        out["why"] = "h"; return out
    cols = red[best[0]:best[1]].sum(0)
    nz = np.nonzero(cols >= max(1, int(h*0.3)))[0]
    if not len(nz):
        out["why"] = "cols"; return out
    w = int(nz.max())-int(nz.min())+1; out["w"] = w
    if w < int(p["min_w"]) or w > int(p["max_w"]):
        out["why"] = "w"; return out
    red_in = int(red[best[0]:best[1], nz.min():nz.max()+1].sum())
    out["red_in"] = red_in
    dens = red_in/float(w*h); out["density"] = round(dens, 2)
    if red_in < int(p["min_red_px"]):
        out["why"] = "red"; return out
    if dens < float(p["min_density"]):
        out["why"] = "density"; return out
    out.update(found=True, why="ok", x0=x0+int(nz.min()), y0=y0+best[0],
               x1=x0+int(nz.max())+1, y1=y0+best[1])
    return out
