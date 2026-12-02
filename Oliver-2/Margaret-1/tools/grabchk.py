# MARGARET-GRABCHK v1
import os
import sys
import json
import mss
from Xlib import display
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live import win

cfg = json.load(open("config.json"))
d = display.Display()
sc = d.screen()
SW = int(sc.width_in_pixels)
SH = int(sc.height_in_pixels)
print("X screen", SW, SH, "root id", int(sc.root.id))
w = win()
print("win", w)
if not w:
    sys.exit("NO game window")
roi = cfg.get("mm_roi", [0.770, 0.715, 1.0, 1.0])
box = (int(w["x"] + roi[0] * w["w"]), int(w["y"] + roi[1] * w["h"]),
       int(w["x"] + roi[2] * w["w"]), int(w["y"] + roi[3] * w["h"]))
bw = box[2] - box[0]
bh = box[3] - box[1]
print("mm box", box, "size", bw, bh)
print("win right/bottom", w["x"] + w["w"], w["y"] + w["h"], "| screen", SW, SH)
print("box right/bottom", box[2], box[3])
print("BOX FITS", bool(box[0] >= 0 and box[1] >= 0 and box[2] <= SW and box[3] <= SH))
print("WIN FITS", bool(w["x"] >= 0 and w["y"] >= 0 and w["x"] + w["w"] <= SW and w["y"] + w["h"] <= SH))
MSS = getattr(mss, "MSS", None) or mss.mss
ms = MSS()
print("mss monitors", ms.monitors)
try:
    im = ms.grab(ms.monitors[0])
    print("GRAB full OK", im.size)
    from PIL import Image
    Image.frombytes("RGB", im.size, im.bgra, "raw", "BGRX").save("shots/grabchk.png")
    print("saved shots/grabchk.png")
except Exception as e:
    print("GRAB full FAIL", type(e).__name__, str(e)[:120])
try:
    im = ms.grab({"left": box[0], "top": box[1], "width": 8, "height": 8})
    print("GRAB 8x8 OK", im.size)
except Exception as e:
    print("GRAB 8x8 FAIL", type(e).__name__, str(e)[:120])
try:
    im = ms.grab({"left": box[0], "top": box[1], "width": bw, "height": bh})
    print("GRAB box OK", im.size)
except Exception as e:
    print("GRAB box FAIL", type(e).__name__, str(e)[:120])
