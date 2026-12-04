# MARGARET-RIMSEG v1
import os
import sys
import json
import numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from odysseus.pix import rgb_to_hsv, target_hsv
from odysseus import map as vmap
from odysseus import zone
STRUCT = np.ones((3, 3), bool)
d = np.load("shots/zone.npz")
grid = d["grid"]
N = int(d["N"])
meta = json.load(open("zone.json"))
arr = np.asarray(Image.open("shots/big_full.png").convert("RGB"))
H, W = arr.shape[:2]
fm = target_hsv(rgb_to_hsv(arr), vmap.DEFAULT_TARGETS["frame"])
lab, n = ndimage.label(fm, structure=STRUCT)
sizes = np.bincount(lab.ravel())
sizes[0] = 0
best = None
for i in range(1, n + 1):
    if sizes[i] < 2000:
        continue
    ys, xs = np.nonzero(lab == i)
    ba = (xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1)
    if ba > 0.12 * W * H and sizes[i] / float(ba) < 0.4:
        if best is None or ba > best[0]:
            best = (ba, i)
if best is None:
    print("NO ring candidate")
    sys.exit(2)
ring = lab == best[1]
th = 2.0 * ndimage.distance_transform_edt(ring)
print("ring px", int(ring.sum()), "thickness px p50/p90/max %.1f/%.1f/%.1f" % tuple(np.percentile(th[ring], [50, 90, 100])))
T, R, B, L = [np.array(c, float) for c in meta["corners"]]
ii, jj = np.mgrid[0:N, 0:N]
uu = (jj + 0.5) / N
vv = (ii + 0.5) / N
px = T[0] + uu * (R[0] - T[0]) + vv * (L[0] - T[0])
py = T[1] + uu * (R[1] - T[1]) + vv * (L[1] - T[1])
xi = np.clip(np.round(px).astype(int), 0, W - 1)
yi = np.clip(np.round(py).astype(int), 0, H - 1)
onring = ring[yi, xi]
edge = np.minimum(np.minimum(ii, jj), np.minimum(N - 1 - ii, N - 1 - jj))
print("rim: r ring_share road_share walk_share")
for r in (0, 2, 4, 6, 8, 10, 11, 12, 13, 14, 16, 20, 24):
    m = edge == r
    k = max(int(m.sum()), 1)
    print(r, "%.2f %.2f %.2f" % (float(onring[m].sum()) / k, float((grid[m] == zone.ROAD).sum()) / k, float((grid[m] >= 0).sum()) / k))
print("cells on ring", int(onring.sum()), "walkable among them", int((onring & (grid >= 0)).sum()), "max rim", int(edge[onring].max()))
