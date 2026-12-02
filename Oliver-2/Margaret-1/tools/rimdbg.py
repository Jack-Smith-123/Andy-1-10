# MARGARET-RIMDBG v1
import os
import sys
import json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from margaret import zone
d = np.load("shots/zone.npz")
grid = d["grid"]
N = int(d["N"])
meta = json.load(open("zone.json"))
ii, jj = np.mgrid[0:N, 0:N]
edge = np.minimum(np.minimum(ii, jj), np.minimum(N - 1 - ii, N - 1 - jj))
print("rim shares: r ROAD LOW HIGH OB WA BRIGHT")
for r in range(0, 26, 2):
    m = edge == r
    n = max(int(m.sum()), 1)
    print(r, " ".join("%.2f" % (float((grid[m] == k).sum()) / n) for k in (zone.ROAD, zone.LOW, zone.HIGH, zone.OB, zone.WA, zone.BRIGHT)))
start = zone.cell_of(meta["player_uv"], N)
for t in meta["exits_nav"]:
    c = t["cell"]
    g = t["goal"]
    print("exit", t["uv"], "cell rim", int(edge[c[0], c[1]]), "goal", g, "goal rim", int(edge[g[0], g[1]]) if g else None)
for K in (0, 8, 10, 11, 12, 14):
    g2 = grid.copy()
    g2[edge < K] = zone.OUT
    reach = zone.reachable(g2, start)
    res = []
    for t in meta["exits_nav"]:
        gg, dd = zone.snap_goal(reach, tuple(t["cell"]), 6)
        res.append((gg, round(dd, 1)))
    print("cut", K, "walk", int((g2 >= 0).sum()), "reach", int(reach.sum()), "exits", res)
