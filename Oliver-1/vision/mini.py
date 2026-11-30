"""OLIVER-MINI v3: читатель мини-игры по ЗАМЕРУ с простыни 30.11.
v2 ловил не те объекты: белая маска (neutral=8) не видит кремовый поплавок и
голубую рыбку -> красный fallback брал ОРАНЖЕВЫЕ ШЕВРОНЫ на концах полосы
(x~46/233, n~525), а "рыбкой" становилась кромка ЖЁЛТОГО конца трека (prog~1.03).
В try05 зелёная ТРАВА проходила зелёную маску -> зона уезжала на y0..26.
v3 = структурные признаки вместо "самый крупный белый":
  зона   = насыщенный зелёный (G-R>40, G-B>40, G>90) -> трава отсекается;
  маркер = оранжевый ПЛЮМАЖ СТРОГО НАД полосой (gb0-70..gb0); запасной путь —
           красная полоска поплавка ВНУТРИ колонок зоны (шевроны снаружи);
  рыбка  = светло-голубое пятно ВНУТРИ колонок трека [bx0,bx1):
           max>200, (max-min)<70, B>=R -> жёлтый конец и голубые шевроны отсекаются.
Пороги [КАНДИДАТ]: заморозка после tools/mini.py + minidump + mini_replay на group3.
Выходные ключи те же, что v2: green zone zw marker fish blue bx prog inside off.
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
                n=int(len(xs)), w=int(xs.max() - xs.min() + 1))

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
    # маркер: плюмаж НАД полосой (шевроны живут внутри полосы -> не мешают)
    top = max(0, gb[0] - PLUME_UP)
    if gb[0] > top:
        m = _blob(core.red_mask(a[top:gb[0]], p["red"], 1), 0, top)
        if m:
            m["src"] = "plume"
        out["marker"] = m
    if out["marker"] is None and zx[1] - 6 > zx[0] + 6:
        # запас: красная полоска поплавка ВНУТРИ колонок зоны (шевроны снаружи)
        m = _blob(core.red_mask(a[gb[0]:gb[1], zx[0] + 6:zx[1] - 6], p["red"], 1),
                  zx[0] + 6, gb[0])
        if m:
            m["src"] = "stripe"
        out["marker"] = m
    blue = (B - R > 15) & (B - G > 5) & (B > 70)
    bb = _band(blue, min_row)
    if bb is not None:
        out["blue"] = bb
        bx = _extent(blue, bb)
        out["bx"] = bx
        if bx:
            mx = a.max(2); mn = a.min(2)
            fm = (mx > FISH_BRIGHT) & ((mx - mn) < FISH_SAT) & (B >= R)
            f = _blob(fm[bb[0]:bb[1], bx[0]:bx[1]], bx[0], bb[0])
            if f:
                f["src"] = "fish"
            out["fish"] = f
            if f:
                span = max(1.0, float(bx[1] - bx[0]))
                out["prog"] = round((f["x"] - bx[0]) / span, 3)
    m = out["marker"]
    out["inside"] = bool(m and zx[0] <= m["x"] <= zx[1])
    if m:
        c = (zx[0] + zx[1]) / 2.0
        out["off"] = round((m["x"] - c) / max(1.0, (zx[1] - zx[0]) / 2.0), 3)
    return out
