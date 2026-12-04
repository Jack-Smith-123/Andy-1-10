# MARGARET-BIGPROBE v2: 4 полосы зелёного по долине гистограммы + hue травы + stats.
import os
import sys
import json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from odysseus.pix import rgb_to_hsv
from odysseus import geom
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
inside = (u > 0.03) & (u < 0.97) & (vv > 0.03) & (vv < 0.97)
green = inside & (h >= 75) & (h <= 165) & (s >= 25)
blue = inside & (h >= 180) & (h <= 230) & (s >= 15)
beige = inside & (h >= 20) & (h <= 55) & (s >= 15) & (s <= 70)
ob = green & (v < 56)
low = green & (v >= 56) & (v < 80)
high = green & (v >= 80) & (v < 110)
bright = green & (v >= 110)
def med(m):
    if not m.any():
        return None
    return [round(float(np.median(h[m])), 1), round(float(np.median(s[m])), 1), round(float(np.median(v[m])), 1)]
for name, m in (("obstacle v<56", ob), ("low 56-80", low), ("high 80-110", high), ("bright >=110", bright)):
    print("%s px=%d hsv=%s" % (name, int(m.sum()), med(m)))
grass = low | high
hh = h[grass]
hist, _ = np.histogram(hh, bins=np.arange(75, 166, 10))
print("grass hue hist10 (75..165):", hist.tolist())
for name, m in (("grass hue<115 (yellower)", grass & (h < 115)), ("grass hue>=115 (greener)", grass & (h >= 115))):
    print("%s px=%d hsv=%s" % (name, int(m.sum()), med(m)))
print("water px=%d hsv=%s" % (int(blue.sum()), med(blue)))
print("road px=%d hsv=%s" % (int(beige.sum()), med(beige)))
ov = arr.copy()
ov[ob] = (255, 0, 255)
ov[low] = (0, 255, 255)
ov[high] = (255, 255, 0)
ov[bright] = (255, 255, 255)
ov[blue] = (0, 0, 255)
ov[beige] = (255, 128, 0)
Image.fromarray(ov).save("shots/big_bands2.png")
print("saved shots/big_bands2.png")
print("bands: magenta=obstacle | cyan=low | yellow=high | white=bright | blue=water | orange=road")
