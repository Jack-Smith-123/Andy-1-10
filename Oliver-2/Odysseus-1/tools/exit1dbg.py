# MARGARET-EXIT1DBG v1
import os
import sys
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from odysseus import zone
K = 12
d = np.load("shots/zone.npz")
grid = d["grid"]
N = int(d["N"])
meta = json.load(open("zone.json"))
ii, jj = np.mgrid[0:N, 0:N]
edge = np.minimum(np.minimum(ii, jj), np.minimum(N - 1 - ii, N - 1 - jj))
g2 = grid.copy()
g2[edge < K] = zone.OUT
start = zone.cell_of(meta["player_uv"], N)
reach = zone.reachable(g2, start)
dist, idx = ndimage.distance_transform_edt(~reach, return_indices=True)
print("cut", K, "walk", int((g2 >= 0).sum()), "reach", int(reach.sum()))
T, R, B, L = [np.array(c, float) for c in meta["corners"]]
def px(cell):
    p = T + ((cell[1] + 0.5) / N) * (R - T) + ((cell[0] + 0.5) / N) * (L - T)
    return float(p[0]), float(p[1])
for t in meta["exits_nav"]:
    c = tuple(t["cell"])
    gg, dd = zone.snap_goal(reach, c, 6)
    ni, nj = int(idx[0, c[0], c[1]]), int(idx[1, c[0], c[1]])
    print("exit", t["uv"], "cell", c, "cls", int(g2[c]), "snap6", gg, "near", (ni, nj), "d %.1f" % float(dist[c]), "cls", int(g2[ni, nj]), "rim", int(edge[ni, nj]))
c = tuple(meta["exits_nav"][0]["cell"])
ni, nj = int(idx[0, c[0], c[1]]), int(idx[1, c[0], c[1]])
i0, i1 = max(0, c[0] - 14), min(N, c[0] + 15)
j0, j1 = max(0, c[1] - 14), min(N, c[1] + 15)
sub = g2[i0:i1, j0:j1]
rs = reach[i0:i1, j0:j1]
ch = np.full(sub.shape, " ", dtype="U1")
ch[sub == zone.OB] = "#"
ch[sub == zone.WA] = "~"
ch[(sub == zone.ROAD) & rs] = "="
ch[(sub == zone.ROAD) & ~rs] = "-"
w = (sub >= 0) & (sub != zone.ROAD)
ch[w & rs] = "."
ch[w & ~rs] = ","
ch[c[0] - i0, c[1] - j0] = "X"
ch[ni - i0, nj - j0] = "G"
print("legend: X exit, G nearest reachable, # obstacle, ~ water, = road reachable, - road cut, . grass reachable, , grass cut, space frame")
print("\n".join("".join(r) for r in ch))
im = Image.open("shots/big_full.png").convert("RGB")
x, y = px(c)
gx, gy = px((ni, nj))
box = (int(x) - 55, int(y) - 55, int(x) + 55, int(y) + 55)
crop = im.crop(box).resize((550, 550), Image.NEAREST)
dr = ImageDraw.Draw(crop)
dr.ellipse([(x - box[0]) * 5 - 7, (y - box[1]) * 5 - 7, (x - box[0]) * 5 + 7, (y - box[1]) * 5 + 7], outline=(255, 0, 255), width=2)
dr.ellipse([(gx - box[0]) * 5 - 7, (gy - box[1]) * 5 - 7, (gx - box[0]) * 5 + 7, (gy - box[1]) * 5 + 7], outline=(0, 255, 0), width=2)
crop.save("shots/exit1_zoom.png")
print("saved shots/exit1_zoom.png")
