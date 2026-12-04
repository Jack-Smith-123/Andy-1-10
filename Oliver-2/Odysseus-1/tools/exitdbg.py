# MARGARET-EXITDBG v1
import os
import sys
import json
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from odysseus import zone
d = np.load("shots/zone.npz")
grid = d["grid"]
N = int(d["N"])
meta = json.load(open("zone.json"))
p = meta["player_uv"]
reach = zone.reachable(grid, (int(p[1] * N), int(p[0] * N)))
dist, idx = ndimage.distance_transform_edt(~reach, return_indices=True)
print("reachable", int(reach.sum()), "walkable", int((grid >= 0).sum()))
for e in meta["exits_uv"]:
    i, j = int(e[1] * N), int(e[0] * N)
    ni, nj = int(idx[0, i, j]), int(idx[1, i, j])
    print("exit", [round(a, 3) for a in e], "cell", (i, j), "class", int(grid[i, j]), "nearest", (ni, nj), "dist %.1f" % float(dist[i, j]), "class", int(grid[ni, nj]))
ii, jj = np.mgrid[0:N, 0:N]
edge = np.minimum(np.minimum(ii, jj), np.minimum(N - 1 - ii, N - 1 - jj))
for r in (0, 2, 4, 6, 8, 10, 12, 14, 16, 20, 24, 32):
    m = edge == r
    print("rim", r, "n", int(m.sum()), "ob %.2f" % float((grid[m] == zone.OB).mean()), "water %.2f" % float((grid[m] == zone.WA).mean()), "walk %.2f" % float((grid[m] >= 0).mean()))
