# MARGARET-NAVTEST v3
import os
import sys
import json
import time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from margaret import nav
d = np.load("shots/zone.npz")
grid = d["grid"]
N = int(d["N"])
meta = json.load(open("zone.json"))
pos = meta["player_uv"]
exits = [t["uv"] for t in meta["exits_nav"]]
n = nav.Nav(dict(grid=grid, N=N, rmax=6, path_len=8))
t0 = time.monotonic()
r = n.feed(0, pos, [], exits)
cold = (time.monotonic() - t0) * 1000
ts = []
for _ in range(20):
    t0 = time.monotonic()
    n.feed(0, pos, [], exits)
    ts.append((time.monotonic() - t0) * 1000)
print("cold ms %.1f | warm med %.2f max %.2f" % (cold, float(np.median(ts)), max(ts)))
print("dry:", r)
print("REGRESS ждём: goal [0.8827, 0.6787] dist 94 snap 0.0")
p2 = [(r["wp"][1] + 0.5) / N, (r["wp"][0] + 0.5) / N]
t0 = time.monotonic()
r3 = n.feed(100, p2, [], exits)
print("step2 ms %.2f" % ((time.monotonic() - t0) * 1000), "dist", r3["dist"], "state", r3["state"], "goal", r3["goal"])
print("INVARIANT ждём dist =", r["dist"] - 8, "(точка впереди лежит на кратчайшем пути)")
n2 = nav.Nav(dict(grid=grid, N=N, rmax=6, path_len=8, A=[[100.0, 0.0], [0.0, 100.0]]))
r2 = n2.feed(0, pos, [], exits)
print("SMOKE click", r2["click"], "ожидаем", [int(round(100 * t)) for t in r["duv"]])
