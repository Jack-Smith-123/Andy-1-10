import sys, os, json, importlib, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mh_common as C

OLIVER = os.path.dirname(C.ROOT)
root = os.path.join(OLIVER, "Margaret-1")
sys.path.insert(0, root)
nav = importlib.import_module("margaret.nav")
mapmod = importlib.import_module("margaret.map")

d = np.load(os.path.join(root, "shots", "zone.npz"))
grid, N = d["grid"], int(d["N"])
meta = json.load(open(os.path.join(root, "zone.json"), encoding="utf-8"))
cfg = json.load(open(os.path.join(root, "config.json"), encoding="utf-8"))
pos = meta["player_uv"]
exits = [t["uv"] for t in meta["exits_nav"]]
nc = cfg["nav"]
p = dict(grid=grid, N=N, rmax=int(cfg.get("zone_rmax", 10)),
         path_len=int(nc.get("path_len", 8)),
         arrive_cells=int(nc["arrive_cells"]),
         max_px=float(nc["max_px"]), A=nc.get("A"))
n = nav.Nav(p)

shot = os.path.join(root, "shots", "big_full.png")
im = Image.open(shot).convert("RGB")

map_stats = C.median_ms(lambda: mapmod.read(im), n=7, warmup=2)
feed_stats = C.median_ms(lambda: n.feed(0, pos, [], exits), n=7, warmup=2)

print("NAV MEDIAN (n=7, warmup=2):")
print("map.read: med=%s min=%s max=%s raw=%s" % (map_stats["med"], map_stats["min"], map_stats["max"], map_stats["raw"]))
print("Nav.feed: med=%s min=%s max=%s raw=%s" % (feed_stats["med"], feed_stats["min"], feed_stats["max"], feed_stats["raw"]))
