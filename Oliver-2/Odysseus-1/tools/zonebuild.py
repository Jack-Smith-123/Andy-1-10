# MARGARET-ZONEBUILD v4: большая карта -> сетка проходимости+рельеф, BFS-связность, выходы.
import os
import sys
import json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from odysseus.pix import rgb_to_hsv, target_hsv, components
from odysseus import geom, zone
from odysseus import map as vmap
from scipy import ndimage
N = 256
im = Image.open("shots/big_full.png").convert("RGB")
arr = np.asarray(im)
H, W = arr.shape[:2]
hsv = rgb_to_hsv(arr)
h, s, v = hsv
cfg = json.load(open("config.json"))
M, top, B, para = geom.frame(*[np.array(c, float) for c in cfg["big_corners"]])
ys, xs = np.mgrid[0:H, 0:W]
d = np.stack([xs - top[0], ys - top[1]], axis=-1).astype(np.float32)
uv = d @ M.T
u, vv = uv[..., 0], uv[..., 1]
inside = (u >= 0) & (u <= 1) & (vv >= 0) & (vv <= 1)
mk = np.zeros(h.shape, bool)
for k in ("player", "arrow", "exit", "hostile"):
    mk |= target_hsv(hsv, vmap.DEFAULT_TARGETS[k])
mk = ndimage.binary_dilation(mk, structure=np.ones((3, 3), bool), iterations=2)
print("marker px", int(mk.sum()))
cls = zone.classify(h, s, v, inside, mk)
grid = zone.downsample(cls, u, vv, N)
RING_CUT = int(cfg.get("zone_ring_cut", 0))
if RING_CUT:
    fm = target_hsv(hsv, vmap.DEFAULT_TARGETS["frame"])
    lb, nn = ndimage.label(fm, structure=np.ones((3, 3), bool))
    sz = np.bincount(lb.ravel())
    sz[0] = 0
    best = None
    for i in range(1, nn + 1):
        if sz[i] < 2000:
            continue
        yy, xx = np.nonzero(lb == i)
        ba = (xx.max() - xx.min() + 1) * (yy.max() - yy.min() + 1)
        if ba > 0.12 * W * H and sz[i] / float(ba) < 0.4:
            if best is None or ba > best[0]:
                best = (ba, i)
    if best is not None:
        ring = lb == best[1]
        ci, cj = np.mgrid[0:N, 0:N]
        cu = (cj + 0.5) / N
        cv = (ci + 0.5) / N
        A = np.linalg.inv(M).T
        rx = top[0] + cu * A[0, 0] + cv * A[1, 0]
        ry = top[1] + cu * A[0, 1] + cv * A[1, 1]
        xi = np.clip(np.round(rx).astype(int), 0, W - 1)
        yi = np.clip(np.round(ry).astype(int), 0, H - 1)
        onring = ring[yi, xi]
        n0 = int((grid >= 0).sum())
        grid[onring] = zone.OUT
        print("ring cut cells", int(onring.sum()), "walkable", n0, "->", int((grid >= 0).sum()))
    else:
        print("ring cut: NO ring candidate")
counts = {int(k): int((grid == k).sum()) for k in np.unique(grid)}
print("grid counts:", counts)
pm = target_hsv(hsv, vmap.DEFAULT_TARGETS["player"])
pc = components(pm, 10, limit=3)
puv = None
if pc:
    x0, y0, x1, y1 = pc[0]["box"]
    puv = geom.uv(M, top, (x0 + x1) / 2.0, (y0 + y1) / 2.0)
print("big player uv:", puv)
em = target_hsv(hsv, vmap.DEFAULT_TARGETS["exit"])
ex = []
for c in components(em, 30, limit=8):
    x0, y0, x1, y1 = c["box"]
    eu = geom.uv(M, top, (x0 + x1) / 2.0, (y0 + y1) / 2.0)
    if -0.05 <= eu[0] <= 1.05 and -0.05 <= eu[1] <= 1.05:
        ex.append(eu)
print("big exits uv:", [[round(a, 3) for a in e] for e in ex])
start = None
if puv:
    start = zone.cell_of(puv, N)
reach = zone.reachable(grid, start) if start else np.zeros((N, N), bool)
walk = grid >= 0
print("start cell", start, "class", int(grid[start]) if start else None)
print("SANITY start walkable:", bool(start and grid[start] >= 0))
frac = reach.sum() / max(walk.sum(), 1)
print("walkable", int(walk.sum()), "reachable", int(reach.sum()), "frac %.3f" % frac)
R = int(cfg.get("zone_rmax", 6))
enav = []
for e in ex:
    cell = zone.cell_of(e, N)
    goal, dd = zone.snap_goal(reach, cell, R)
    ok = goal is not None
    enav.append(dict(uv=[round(float(t), 4) for t in e], cell=list(cell), goal=list(goal) if ok else None, dist=round(dd, 1)))
    print("exit", [round(t, 3) for t in e], "grid", int(grid[cell]), "reachable", bool(reach[cell]), "-> snap", goal, "dist %.1f" % dd, "ok", ok)
print("exits nav-ok: %d/%d (rmax %d)" % (sum(1 for t in enav if t["goal"]), len(enav), R))
np.savez("shots/zone.npz", grid=grid, corners=np.array(cfg["big_corners"]), N=N)
meta = dict(N=N, corners=cfg["big_corners"], counts=counts, player_uv=puv,
            exits_uv=ex, exits_nav=enav, reachable_frac=round(float(frac), 3))
json.dump(meta, open("zone.json", "w"), indent=1, ensure_ascii=False)
cols = {zone.OB: (255, 0, 255), zone.WA: (0, 0, 255), zone.LOW: (0, 255, 255),
        zone.HIGH: (255, 255, 0), zone.ROAD: (255, 128, 0), zone.BRIGHT: (255, 255, 255),
        zone.OUT: (0, 0, 0)}
gimg = np.zeros((N, N, 3), np.uint8)
for k, c in cols.items():
    gimg[grid == k] = c
Image.fromarray(gimg).resize((1024, 1024), Image.NEAREST).save("shots/zone_grid.png")
rimg = np.zeros((N, N, 3), np.uint8)
rimg[walk & reach] = (0, 200, 0)
rimg[walk & ~reach] = (200, 0, 0)
rimg[~walk] = (40, 40, 40)
Image.fromarray(rimg).resize((1024, 1024), Image.NEAREST).save("shots/zone_reach.png")
print("saved shots/zone.npz zone.json shots/zone_grid.png shots/zone_reach.png")
