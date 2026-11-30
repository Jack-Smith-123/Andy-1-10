"""OLIVER-MINI v1: читатель мини-игры.
МАРКЕР = САМ ПОПЛАВОК (красный якорь + белое под ним) на ЗЕЛЁНОЙ полосе.
Прошлый замер искал белое на СИНЕЙ полосе и находил иконку рыбы (цель) —
она статична, отсюда x≈235 во всех кадрах.
Зона = зелёная полоса. Прогресс = светлая заливка синей полосы.
Пороги красного/белого берём из замороженного детектора, не выдумываем.
"""
import numpy as np
from scipy import ndimage
from vision import core_legacy as core

STRUCT = np.ones((3, 3), bool)


def _band(mask, min_row):
    counts = mask.sum(1)
    best = None; run = 0; start = 0
    for i, ok in enumerate(counts >= min_row):
        if ok:
            if run == 0:
                start = i
            run += 1
            if best is None or run > best[1] - best[0]:
                best = (start, i + 1)
        else:
            run = 0
    return best


def _extent(mask, rows, frac=0.5):
    y0, y1 = rows
    cols = mask[y0:y1].sum(0)
    nz = np.nonzero(cols >= max(1, int((y1 - y0) * frac)))[0]
    if not len(nz):
        return None
    return int(nz.min()), int(nz.max()) + 1


def _marker(a, gb, p):
    """Поплавок: красное пятно + белое под ним. Шевроны по краям белого не имеют."""
    y0, y1 = gb
    top = max(0, y0 - 70)
    sub = a[top:y1]
    h, w = sub.shape[:2]
    red = core.red_mask(sub, p["red"], p.get("thick", 6))
    if not red.any():
        red = core.red_mask(sub, p["red"], 1)
    if not red.any():
        return None
    wm = core.white(sub, p["bright"], p["neutral"])
    lab, n = ndimage.label(red, structure=STRUCT)
    sizes = np.bincount(lab.ravel())
    best = None
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        size = int(sizes[i])
        if size < 4 or size > 200:
            continue
        ys, xs = sl
        cx = (xs.start + xs.stop - 1) // 2
        by = ys.stop - 1
        wx0, wx1 = max(0, cx - 8), min(w, cx + 9)
        wy0, wy1 = max(0, by - 2), min(h, by + 13)
        tot = int(wm[wy0:wy1, wx0:wx1].sum())
        if tot < 2:
            continue
        if best is None or tot > best[0]:
            best = (tot, cx, by + top, size)
    if best is None:
        return None
    return dict(x=int(best[1]), y=int(best[2]), n=int(best[3]), white=int(best[0]))


def read(im, p=None, min_row=30):
    p = dict(p or core.P)
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    green = (G - R > 15) & (G - B > 15) & (G > 70)
    blue = (B - R > 15) & (B - G > 5) & (B > 70)
    gb = _band(green, min_row)
    if gb is None:
        return None
    zx = _extent(green, gb)
    if zx is None:
        return None
    out = dict(green=gb, zone=zx, zw=zx[1] - zx[0],
               marker=_marker(a, gb, zx, p), blue=None, bx=None, prog=None)
    bb = _band(blue, min_row)
    if bb is not None:
        out["blue"] = bb
        bx = _extent(blue, bb)
        out["bx"] = bx
        if bx:
            v = a[bb[0]:bb[1], bx[0]:bx[1]].max(2).mean(0)
            if len(v):
                thr = (float(np.percentile(v, 80)) + float(np.percentile(v, 20))) / 2.0
                filled = np.nonzero(v > thr)[0]
                out["prog"] = round((int(filled.max()) + 1) / float(len(v)), 3) if len(filled) else 0.0
    m = out["marker"]
    out["inside"] = bool(m and zx[0] <= m["x"] <= zx[1])
    if m:
        c = (zx[0] + zx[1]) / 2.0
        out["off"] = round((m["x"] - c) / max(1.0, (zx[1] - zx[0]) / 2.0), 3)
    return out
