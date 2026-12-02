# MARGARET-NAVTEST v5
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
cfg = json.load(open("config.json"))
pos = meta["player_uv"]
exits = [t["uv"] for t in meta["exits_nav"]]
CN = [np.array(c, float) for c in cfg["map_corners"]]
Bm = np.stack([CN[1] - CN[0], CN[3] - CN[0]], axis=1)
S = 183.12
A = S * Bm
MAXPX = float(cfg["nav"]["max_px"])
print("A_cand", np.round(A, 0).tolist(), "s", S, "max_px", MAXPX)
print("quantum: 0.5 mm px = %.0f screen px" % (0.5 * S))
base = dict(grid=grid, N=N, rmax=int(cfg.get("zone_rmax", 10)),
            arrive_cells=int(cfg["nav"]["arrive_cells"]), max_px=MAXPX)
print("look duv raw_click len clamped_click")
rows = []
for look in range(1, 9):
    p = dict(base)
    p["path_len"] = look
    p["A"] = A.tolist()
    r = nav.Nav(p).feed(0, pos, [], exits)
    duv = r.get("duv")
    if duv is None:
        print(look, "no duv, state", r["state"])
        continue
    raw = A @ np.array(duv, float)
    ln = float(np.hypot(raw[0], raw[1]))
    rows.append((look, ln))
    print(look, duv, [int(round(t)) for t in raw], round(ln), r["click"])
ok = [t[0] for t in rows if t[1] <= MAXPX and t[1] >= S]
print("LOOK candidates (len <= max_px and >= 2 quanta):", ok)
if ok:
    print("LOOK pick = max:", max(ok))
p = dict(base)
p["path_len"] = 8
p["A"] = None
r8 = nav.Nav(p).feed(0, pos, [], exits)
print("REGRESS look=8 A=None:", r8)
print("REGRESS wait goal [0.8827,0.6787] wp [207,173] duv [0.0061,-0.0246] dist 94 snap 0.0")
p["A"] = A.tolist()
n2 = nav.Nav(p)
n2.feed(0, pos, [], exits)
ts = []
for _ in range(20):
    t0 = time.monotonic()
    n2.feed(0, pos, [], exits)
    ts.append((time.monotonic() - t0) * 1000)
print("warm med %.2f max %.2f ms" % (float(np.median(ts)), max(ts)))
