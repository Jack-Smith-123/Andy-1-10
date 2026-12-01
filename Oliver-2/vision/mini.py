"""OLIVER-MINI v6: маркер = плюмаж, который СТОИТ на полосе (форма + касание).
[ЗАМЕР 30.11, 201339] v5 брала обломок брёвен n413-488 w60-74 x~680: статичен
(размах 3-6 px), inzone 0.0, 17-20 press на эпизод. Настоящий плюмаж во всех кадрах
трёх записей: n319-339, w28-29, h29-31, низ вплотную к верху зоны. Брёвна целиком
n1838-2005 w215-228 h62-66, низ на ~10 px выше зоны; мелочь n<=63 h<=15.
v6: полное окно PLUME_UP=70 (без узких окон, где бревно распадается на обломки),
кандидаты фильтруются по n/w/h И касанию (низ >= gb0-PLUME_TOUCH), среди выживших
берётся самый крупный. Трек/рыбка/зона = v4 без изменений (prog сверен 0/142, 0/77).
Выходные ключи те же. Откат: cp vision/mini_v5.py.bak vision/mini.py
"""
import numpy as np
from scipy import ndimage
from vision import core_legacy as core

STRUCT = np.ones((3, 3), bool)
GREEN_DIFF = 40
GREEN_VAL = 90
PLUME_UP = 70
FISH_BRIGHT = 200
FISH_SAT = 70
TRACK_DOWN = 40
TRACK_SIDE = 40
PLUME_N = (150, 450)
PLUME_W = (15, 45)
PLUME_H = (15, 45)
PLUME_TOUCH = 6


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


def _blob(mask, ox=0, oy=0):
    if not mask.any():
        return None
    lab, n = ndimage.label(mask, structure=STRUCT)
    sizes = np.bincount(lab.ravel())
    if len(sizes) < 2:
        return None
    i = int(np.argmax(sizes[1:])) + 1
    ys, xs = np.nonzero(lab == i)
    if not len(xs):
        return None
    return dict(x=round(ox + float(xs.mean()), 1),
                y=round(oy + float(ys.mean()), 1),
                n=int(len(xs)), w=int(xs.max() - xs.min() + 1),
                h=int(ys.max() - ys.min() + 1))


def _plume(mask, ox, oy, bottom):
    """Самый крупный красный блоб формы плюмажа, низом касающийся полосы."""
    if not mask.any():
        return None
    lab, n = ndimage.label(mask, structure=STRUCT)
    sizes = np.bincount(lab.ravel())
    if len(sizes) < 2:
        return None
    for i in np.argsort(sizes[1:])[::-1][:8] + 1:
        ys, xs = np.nonzero(lab == i)
        if not len(xs):
            continue
        nn = int(len(xs))
        w = int(xs.max() - xs.min() + 1)
        h = int(ys.max() - ys.min() + 1)
        y1 = oy + int(ys.max()) + 1
        if not (PLUME_N[0] <= nn <= PLUME_N[1]):
            continue
        if not (PLUME_W[0] <= w <= PLUME_W[1]):
            continue
        if not (PLUME_H[0] <= h <= PLUME_H[1]):
            continue
        if bottom - y1 > PLUME_TOUCH:
            continue
        return dict(x=round(ox + float(xs.mean()), 1),
                    y=round(oy + float(ys.mean()), 1), n=nn, w=w, h=h)
    return None


def read(im, p=None, min_row=30):
    p = dict(p or core.P)
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    green = (G - R > GREEN_DIFF) & (G - B > GREEN_DIFF) & (G > GREEN_VAL)
    gb = _band(green, min_row)
    if gb is None:
        return None
    zx = _extent(green, gb)
    if zx is None:
        return None
    out = dict(green=gb, zone=zx, zw=zx[1] - zx[0],
               marker=None, fish=None, blue=None, bx=None, prog=None)
    top = max(0, gb[0] - PLUME_UP)
    if gb[0] > top:
        m = _plume(core.red_mask(a[top:gb[0]], p["red"], 1), 0, top, gb[0])
        if m:
            m["src"] = "plume"
            out["marker"] = m
    if out["marker"] is None and zx[1] - 6 > zx[0] + 6:
        m = _blob(core.red_mask(a[gb[0]:gb[1], zx[0] + 6:zx[1] - 6], p["red"], 1),
                  zx[0] + 6, gb[0])
        if m:
            m["src"] = "stripe"
            out["marker"] = m
    y0 = gb[1]
    y1 = min(a.shape[0], gb[1] + TRACK_DOWN)
    x0 = max(0, zx[0] - TRACK_SIDE)
    x1 = min(a.shape[1], zx[1] + TRACK_SIDE)
    blue = (B - R > 15) & (B - G > 5) & (B > 70)
    bb = _band(blue[y0:y1, x0:x1], min_row)
    if bb is not None:
        bb = (y0 + bb[0], y0 + bb[1])
        out["blue"] = bb
        sub = blue[bb[0]:bb[1], x0:x1]
        ex = _extent(sub, (0, sub.shape[0]))
        if ex is not None:
            bx = (x0 + ex[0], x0 + ex[1])
            out["bx"] = bx
            mx = a.max(2); mn = a.min(2)
            fm = (mx > FISH_BRIGHT) & ((mx - mn) < FISH_SAT) & (B >= R)
            f = _blob(fm[bb[0]:bb[1], bx[0]:bx[1]], bx[0], bb[0])
            if f:
                f["src"] = "fish"
                out["fish"] = f
                span = max(1.0, float(bx[1] - bx[0]))
                out["prog"] = round((f["x"] - bx[0]) / span, 3)
    m = out["marker"]
    out["inside"] = bool(m and zx[0] <= m["x"] <= zx[1])
    if m:
        c = (zx[0] + zx[1]) / 2.0
        out["off"] = round((m["x"] - c) / max(1.0, (zx[1] - zx[0]) / 2.0), 3)
    return out
