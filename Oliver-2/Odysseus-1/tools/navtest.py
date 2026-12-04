# MARGARET-NAVTEST v4
import os
import sys
import json
import time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from odysseus import nav, zone

d = np.load("shots/zone.npz")
grid = d["grid"]
N = int(d["N"])
meta = json.load(open("zone.json"))
cfg = json.load(open("config.json"))
pos = meta["player_uv"]
exits = [t["uv"] for t in meta["exits_nav"]]
p = dict(grid=grid, N=N, rmax=int(cfg.get("zone_rmax", 10)), look=int(cfg["nav"].get("path_len", 8)),
         arrive_cells=int(cfg["nav"]["arrive_cells"]), max_px=float(cfg["nav"]["max_px"]),
         A=cfg["nav"]["A"])
n = nav.Nav(p)
t0 = time.monotonic()
r = n.feed(0, pos, [], exits)
print("feed ms %.3f" % ((time.monotonic() - t0) * 1000))
print("dry A=None:", r)

# Теперь боевое значение
s = 183.0
Bm = np.array([[99.0, -99.0], [67.0, 67.5]])
A_real = s * Bm
n2 = nav.Nav(dict(grid=grid, N=N, rmax=int(cfg.get("zone_rmax", 10)), look=int(cfg["nav"].get("path_len", 8)),
                  arrive_cells=int(cfg["nav"]["arrive_cells"]), max_px=float(cfg["nav"]["max_px"]),
                  A=A_real.tolist()))
r2 = n2.feed(0, pos, [], exits)
print("LIVE A_real:", r2)
print("duv=", r2.get("duv"), " click=", r2.get("click"), " state=", r2.get("state"))
print("Ожидаем: click ~ (A @ duv) = ", (A_real @ np.array(r2["duv"])).astype(int).tolist())
print("max_px=%.0f, click length=%.1f" % (float(cfg["nav"]["max_px"]), float(np.hypot(*r2["click"])) if r2["click"] else 0))
