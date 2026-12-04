# MARGARET-ZONEDBG v1
import os
import sys
import json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from odysseus.pix import rgb_to_hsv
from odysseus import geom, zone
N = 256
cfg = json.load(open("config.json"))
meta = json.load(open("zone.json"))
grid = np.load("shots/zone.npz")["grid"]
h, s, v = rgb_to_hsv(np.asarray(Image.open("shots/big_full.png").convert("RGB")))
H, W = h.shape
M, top, B, para = geom.frame(*[np.array(c, float) for c in cfg["big_corners"]])
ys, xs = np.mgrid[0:H, 0:W]
d = np.stack([xs - top[0], ys - top[1]], axis=-1).astype(np.float32)
uv = d @ M.T
u, w = uv[..., 0], uv[..., 1]
inside = (u >= 0) & (u <= 1) & (w >= 0) & (w <= 1)
cls = zone.classify(h, s, v, inside)
gx = np.clip((u * N).astype(np.int32), 0, N - 1)
gy = np.clip((w * N).astype(np.int32), 0, N - 1)
flat = (gy * N + gx).ravel()
c_in = np.bincount(flat[inside.ravel()], minlength=N * N).reshape(N, N)
c_cl = np.bincount(flat[(cls != zone.OUT).ravel()], minlength=N * N).reshape(N, N)
print("inside px", int(inside.sum()), "unclassified inside px", int((inside & (cls == zone.OUT)).sum()))
print("cells: no pixels", int((c_in == 0).sum()), "| all px unclassified", int(((c_in > 0) & (c_cl == 0)).sum()), "| grid OUT", int((grid == zone.OUT).sum()))
pts = [("player", meta["player_uv"])] + [("exit", e) for e in meta["exits_uv"]]
for name, p in pts:
    i, j = int(p[1] * N), int(p[0] * N)
    kinds = np.unique(cls[(gy == i) & (gx == j)], return_counts=True)
    print(name, [round(a, 3) for a in p], "cell", (i, j), "grid", int(grid[i, j]), "px", int(c_in[i, j]), "classified", int(c_cl[i, j]), "kinds", kinds)
