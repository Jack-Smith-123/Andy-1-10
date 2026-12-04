# MARGARET-ARROWID v1: крупные кропы всех arrow-блобов + hsv/center/uv.
import os
import sys
import json
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from odysseus.pix import rgb_to_hsv, target_hsv, components
from odysseus import map as vmap
from odysseus import geom
im = Image.open("shots/live_mm.png").convert("RGB")
arr = np.asarray(im)
hsv = rgb_to_hsv(arr)
m = target_hsv(hsv, vmap.DEFAULT_TARGETS["arrow"])
cs = json.load(open("config.json"))["map_corners"]
M, top, B, para = geom.frame(*[np.array(c, float) for c in cs])
comps = components(m, 3, limit=8)
sheet = Image.new("RGB", (max(1, len(comps)) * 90, 110), (20, 20, 20))
dr = ImageDraw.Draw(sheet)
hh, ss, vv = hsv
for i, c in enumerate(comps):
    x0, y0, x1, y1 = c["box"]
    crop = im.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 6, (y1 - y0) * 6), Image.NEAREST)
    sheet.paste(crop, (i * 90 + 5, 25))
    dr.text((i * 90 + 5, 5), "idx%d n%d" % (i, c["size"]), fill=(255, 255, 0))
    reg = np.zeros_like(m)
    reg[y0:y1, x0:x1] = m[y0:y1, x0:x1]
    med = [round(float(np.median(hh[reg])), 1), round(float(np.median(ss[reg])), 1), round(float(np.median(vv[reg])), 1)]
    yc, xc = y0 + (y1 - y0) // 2, x0 + (x1 - x0) // 2
    cen = float(m[max(0, yc - 1):yc + 2, max(0, xc - 1):xc + 2].mean())
    u, v = geom.uv(M, top, (x0 + x1) / 2.0, (y0 + y1) / 2.0)
    print("idx%d n=%d box=%s hsv=%s center3=%.2f uv=[%.3f,%.3f]" % (i, c["size"], (x0, y0, x1, y1), med, cen, u, v))
sheet.save("shots/arrow_id.png")
print("saved shots/arrow_id.png")
