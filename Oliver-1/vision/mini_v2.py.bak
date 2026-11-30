"""OLIVER-MINI v2: читатель мини-игры по ЗАМЕРУ с простыни.
ЗЕЛЁНАЯ полоса = зона; на ней ездит ПОПЛАВОК (маркер) -> белое тело в строках зоны.
СИНЯЯ полоса = прогресс; по ней едет белая РЫБКА слева направо -> белое в строках трека.
Разные строки => объекты не путаются (v1 ловил рыбку и звал её маркером).
Красный якорь оставлен запасным путём: плюмаж в мини-игре крупнее, чем в рыбалке.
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


def _white_blob(wm, rows, x_lo=0, x_hi=None):
    """Самое крупное нейтрально-белое пятно в заданных строках -> его центроид X."""
    y0, y1 = rows
    sub = wm[y0:y1] if x_hi is None else wm[y0:y1, x_lo:x_hi]
    if not sub.any():
        return None
    lab, n = ndimage.label(sub, structure=STRUCT)
    sizes = np.bincount(lab.ravel())
    if len(sizes) < 2:
        return None
    i = int(np.argmax(sizes[1:])) + 1
    ys, xs = np.nonzero(lab == i)
    if not len(xs):
        return None
    return dict(x=round(x_lo + float(xs.mean()), 1),
                y=round(y0 + float(ys.mean()), 1),
                n=int(len(xs)),
                w=int(xs.max() - xs.min() + 1))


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
    wm = core.white(a, p["bright"], p["neutral"])
    out = dict(green=gb, zone=zx, zw=zx[1] - zx[0],
               marker=None, fish=None, blue=None, bx=None, prog=None)
    out["marker"] = _white_blob(wm, gb)
    if out["marker"] is None:
        out["marker"] = _red_fallback(a, gb, p)
    bb = _band(blue, min_row)
    if bb is not None:
        out["blue"] = bb
        bx = _extent(blue, bb)
        out["bx"] = bx
        out["fish"] = _white_blob(wm, bb)
        if bx and out["fish"]:
            span = max(1.0, float(bx[1] - bx[0]))
            out["prog"] = round((out["fish"]["x"] - bx[0]) / span, 3)
    m = out["marker"]
    out["inside"] = bool(m and zx[0] <= m["x"] <= zx[1])
    if m:
        c = (zx[0] + zx[1]) / 2.0
        out["off"] = round((m["x"] - c) / max(1.0, (zx[1] - zx[0]) / 2.0), 3)
    return out


def _red_fallback(a, gb, p):
    y0, y1 = gb
    top = max(0, y0 - 80)
    sub = a[top:y1]
    red = core.red_mask(sub, p["red"], 1)
    if not red.any():
        return None
    lab, n = ndimage.label(red, structure=STRUCT)
    sizes = np.bincount(lab.ravel())
    if len(sizes) < 2:
        return None
    i = int(np.argmax(sizes[1:])) + 1
    ys, xs = np.nonzero(lab == i)
    return dict(x=round(float(xs.mean()), 1), y=round(top + float(ys.mean()), 1),
                n=int(len(xs)), w=int(xs.max() - xs.min() + 1), src="red")
