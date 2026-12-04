import sys, os, json, importlib, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mh_common as C

OLIVER = os.path.dirname(C.ROOT)
root = os.path.join(OLIVER, "Achilles-1")
if not os.path.isdir(root): root = os.path.join(OLIVER, "Mars-1")
pkg = "achilles" if os.path.isdir(os.path.join(root, "achilles")) else "mars"

sys.path.insert(0, root)
state = importlib.import_module(pkg + ".state")
zones = importlib.import_module(pkg + ".zones")

rois = json.load(open(os.path.join(root, "data", "rois_mars.json"), encoding="utf-8"))["rois"]
shot = os.path.join(root, "shots", "game_combat.png")
im = np.array(Image.open(shot).convert("RGB"))

st_stats = C.median_ms(lambda: state.read_state(im, rois), n=7, warmup=2)
zn_stats = C.median_ms(lambda: zones.read_zones(im), n=7, warmup=2)

print("COMBAT MEDIAN (n=7, warmup=2):")
print("read_state: med=%s min=%s max=%s raw=%s" % (st_stats["med"], st_stats["min"], st_stats["max"], st_stats["raw"]))
print("read_zones: med=%s min=%s max=%s raw=%s" % (zn_stats["med"], zn_stats["min"], zn_stats["max"], zn_stats["raw"]))
