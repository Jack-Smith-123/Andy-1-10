# MARGARET-PROBE v3
"""Per-comp HSV рамки + кандидаты ромба (val/geom) + дистанция выходов до рёбер."""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from odysseus.pix import rgb_to_hsv, target_hsv, components
from odysseus import map as vmap
from odysseus import geom
STRUCT = np.ones((3, 3), bool)
im = Image.open("shots/live_mm.png").convert("RGB")
arr = np.asarray(im)
H, W = arr.shape[:2]
hsv = rgb_to_hsv(arr)
h, s, v = hsv
fm = target_hsv(hsv, vmap.DEFAULT_TARGETS["frame"])
lab, n = ndimage.label(fm, structure=STRUCT)
sizes = np.bincount(lab.ravel())
sizes[0] = 0
print("frame comps:")
for i in np.argsort(sizes)[::-1]:
    if i == 0 or sizes[i] < 20:
        continue
    m = lab == i
    ys, xs = np.nonzero(m)
    med = [round(float(np.median(h[m])), 1), round(float(np.median(s[m])), 1), round(float(np.median(v[m])), 1)]
    v5, v95 = np.percentile(v[m], [5, 95])
    print("  n=%d bbox=(%d,%d,%d,%d) hsv=%s v=%.0f..%.0f" % (sizes[i], xs.min(), ys.min(), xs.max(), ys.max(), med, v5, v95))
ex_t = dict(hue=47, tol=12, sat_min=75, sat_max=100, val_min=200, val_max=255)
exits = []
for c in components(target_hsv(hsv, ex_t), 15, limit=8):
    x0, y0, x1, y1 = c["box"]
    exits.append(((x0 + x1) / 2.0, (y0 + y1) / 2.0))
print("bright exits:", [(round(a, 1), round(b, 1)) for a, b in exits])
def corners_of(m):
    ys, xs = np.nonzero(m)
    if len(xs) < 200:
        return None
    def c(sel):
        return np.array([xs[sel].mean(), ys[sel].mean()])
    return (c(ys <= ys.min() + 2), c(xs >= xs.max() - 2), c(ys >= ys.max() - 2), c(xs <= xs.min() + 2))
def seg_dist(p, a, b):
    ab = b - a
    t = np.clip(np.dot(p - a, ab) / max(float(np.dot(ab, ab)), 1e-9), 0.0, 1.0)
    return float(np.linalg.norm(p - (a + t * ab)))
def exit_dists(cs):
    T, R, B, L = cs
    out = []
    for e in exits:
        p = np.array(e, float)
        out.append(round(min(seg_dist(p, T, R), seg_dist(p, R, B), seg_dist(p, B, L), seg_dist(p, L, T)), 1))
    return out
def strip_filter(m):
    lb, nn = ndimage.label(m, structure=STRUCT)
    sz = np.bincount(lb.ravel())
    sz[0] = 0
    out = np.zeros_like(m)
    for i in range(1, nn + 1):
        if sz[i] < 50:
            continue
        ys, xs = np.nonzero(lb == i)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        w = x1 - x0 + 1
        hh = y1 - y0 + 1
        if hh <= 6 and w > 0.8 * W:
            continue
        if x1 >= W - 2 and w > 20 and hh > 20:
            continue
        out |= (lb == i)
    return out
d0 = vmap.read(im)
if d0:
    cs0 = [np.array(c, float) for c in d0["corners"]]
    print("V4 baseline para=%.1f exit_dist=%s" % (d0["para"], exit_dists(cs0)))
cands = {"F1_val": fm & (v <= 185), "F2_geom": strip_filter(fm), "F3_both": strip_filter(fm & (v <= 185))}
for name, m in cands.items():
    cs = corners_of(m)
    if cs is None:
        print(name, "-> no corners")
        continue
    fr = geom.frame(*cs)
    if fr is None:
        print(name, "-> degenerate")
        continue
    M, top, B, para = fr
    print("%s para=%.1f corners=%s exit_dist=%s" % (name, para, [[round(float(a), 1) for a in c] for c in cs], exit_dists(cs)))
    ov = im.copy()
    dr = ImageDraw.Draw(ov)
    for c in cs:
        dr.ellipse([c[0] - 3, c[1] - 3, c[0] + 3, c[1] + 3], outline=(255, 0, 255))
    for e in exits:
        dr.ellipse([e[0] - 3, e[1] - 3, e[0] + 3, e[1] + 3], outline=(0, 255, 0))
    ov.save("shots/probe_%s.png" % name)
print("saved shots/probe_F1_val.png / probe_F2_geom.png / probe_F3_both.png")
