"""MARGARET-MAP v7: ромб -> (u,v). Опора = КАЛИБРОВАННЫЕ углы (config.map_corners).
v5: есть p["corners"] -> геометрия по ним (snap в параллелограмм; para = разброс кликов);
нет углов -> авто-объединение дуг рамки (v4). exit-таргет по замеру: sat>=75, val>=200.
Чистый модуль: PIL/np внутрь, dict наружу; без X11/Tk/часов.
"""
import numpy as np
from scipy import ndimage
from margaret import geom
from margaret.pix import rgb_to_hsv, target_hsv, components
KINDS = ("frame", "grass", "water", "arrow", "player", "exit", "hostile")
STRUCT = np.ones((3, 3), bool)
DEFAULT_TARGETS = {
    "frame": dict(hue=35, tol=12, sat_min=15, sat_max=60, val_min=140, val_max=255),
    "grass": dict(hue=120, tol=45, sat_min=35, sat_max=100, val_min=50, val_max=255),
    "water": dict(hue=205, tol=20, sat_min=20, sat_max=75, val_min=90, val_max=230),
    "arrow": dict(hue=210, tol=18, sat_min=55, sat_max=100, val_min=140, val_max=255),
    "player": dict(hue=209, tol=5, sat_min=50, sat_max=100, val_min=245, val_max=255),
    "exit": dict(hue=47, tol=12, sat_min=75, sat_max=100, val_min=200, val_max=255),
    "hostile": dict(hue=0, tol=14, sat_min=55, sat_max=100, val_min=90, val_max=255),
}
def _clean(m, min_n=80):
    lab, n = ndimage.label(m, structure=STRUCT)
    if n == 0:
        return m
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    keep = np.nonzero(sizes >= min_n)[0]
    return np.isin(lab, keep)
def _corners(m):
    ys, xs = np.nonzero(m)
    if len(xs) < 200:
        return None
    def c(sel):
        return np.array([xs[sel].mean(), ys[sel].mean()])
    return (c(ys <= ys.min() + 2), c(xs >= xs.max() - 2),
            c(ys >= ys.max() - 2), c(xs <= xs.min() + 2))
def _snap(cs):
    top, right, bot, left = [np.array(c, float) for c in cs]
    d = (top + bot - right - left) / 4.0
    return (top - d, right + d, bot - d, left + d)
def read(im, p=None, shore=False):
    p = dict(p or {})
    arr = np.asarray(im.convert("RGB"))
    hsv = rgb_to_hsv(arr)
    tg = p.get("targets") or DEFAULT_TARGETS
    ms = {k: target_hsv(hsv, tg[k]) for k in KINDS if k in tg}
    base = np.zeros(arr.shape[:2], bool)
    cal = p.get("corners") or p.get("map_corners")
    para = None
    if cal and len(cal) == 4:
        raw = [np.array(c, float) for c in cal]
        para = float(np.hypot(*(raw[2] - raw[1] - raw[3] + raw[0])))
        corners = _snap(raw)
    else:
        g = None
        if "frame" in ms and ms["frame"].any():
            g = _clean(ms["frame"], 50)
        if g is None or not g.any():
            g = _clean(ms["grass"]) if "grass" in ms else None
        if g is None:
            return None
        corners = _corners(g)
        if corners is None:
            return None
    fr = geom.frame(*corners)
    if fr is None:
        return None
    M, top, B, para_auto = fr
    if para is None:
        para = para_auto
    def uv(x, y):
        return [round(v, 4) for v in geom.uv(M, top, x, y)]
    out = dict(para=round(para, 1),
               corners=[list(map(float, c)) for c in corners],
               player=None, exits=[], reds=[], shore=[], water=[])
    def blobs(kind, min_n, max_w=10**9):
        res = []
        for c in components(ms.get(kind, base), min_n, limit=12):
            x0, y0, x1, y1 = c["box"]
            if x1 - x0 > max_w or y1 - y0 > max_w:
                continue
            res.append(((x0 + x1) / 2.0, (y0 + y1) / 2.0, c["size"]))
        return res
    a = blobs("player", 3, 60) or blobs("arrow", int(p.get("map_arrow_min", 3)), int(p.get("map_arrow_max", 60)))
    for x, y, n in sorted(a, key=lambda t: -t[2]):
        if n > int(p.get("map_arrow_max_n", 90)):
            continue
        u, v = uv(x, y)
        if -0.05 <= u <= 1.05 and -0.05 <= v <= 1.05:
            out["player"] = dict(x=x, y=y, n=n, uv=[u, v])
            break
    for x, y, n in blobs("exit", int(p.get("map_exit_min", 15))):
        u, v = uv(x, y)
        if -0.08 <= u <= 1.08 and -0.08 <= v <= 1.08:
            out["exits"].append([u, v])
    for x, y, n in blobs("hostile", int(p.get("map_red_min", 8))):
        u, v = uv(x, y)
        if -0.05 <= u <= 1.05 and -0.05 <= v <= 1.05:
            out["reds"].append([u, v])
    if "water" in ms:
        w = ms["water"]
        for c in components(w, 200, limit=6):
            x0, y0, x1, y1 = c["box"]
            out["water"].append([uv(x0, y0), uv(x1, y1)])
        if shore:
            edge = w & ~ndimage.binary_erosion(w, structure=STRUCT)
            ys, xs = np.nonzero(edge)
            for i in range(0, len(xs), 6):
                out["shore"].append(uv(xs[i], ys[i]))
    return out
def _selftest():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (400, 300), (0, 0, 0))
    dr = ImageDraw.Draw(im)
    top, right, left = (200, 20), (380, 110), (20, 110)
    bot = (200, 200)
    dr.polygon([top, right, bot, left], fill=(60, 140, 60))
    dr.rectangle([180, 40, 240, 80], fill=(90, 140, 170))
    dr.rectangle([208, 98, 212, 102], fill=(40, 120, 255))
    dr.rectangle([197, 8, 203, 14], fill=(255, 210, 40))
    dr.rectangle([386, 107, 392, 113], fill=(255, 210, 40))
    dr.rectangle([148, 148, 155, 155], fill=(220, 40, 40))
    d = read(im, shore=True)
    assert d and d["player"], d
    M, t, B, para = geom.frame(top, right, bot, left)
    eu = geom.uv(M, t, 210, 100)
    got = d["player"]["uv"]
    assert abs(got[0] - eu[0]) < 0.02 and abs(got[1] - eu[1]) < 0.02, (got, eu)
    assert len(d["exits"]) == 2, d["exits"]
    assert len(d["reds"]) == 1, d["reds"]
    assert d["shore"] and d["water"]
    print("map selftest OK, uv=%s para=%.1f" % (got, d["para"]))
if __name__ == "__main__":
    _selftest()
