# MARGARET-AIMTEST v1
"""Pricel XTest: MotionNotify + query_pointer, BEZ knopok."""
import os, sys, json, time
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "tools"))
from live import win
from Xlib import display, X
from Xlib.ext import xtest
cfg = json.load(open("config.json"))
w = win()
assert w, "NET OKNA IGRY"
GX, GY, WW, WH = int(w["x"]), int(w["y"]), int(w["w"]), int(w["h"])
roi = cfg["mm_roi"]
P = np.array(cfg["map_corners"], float) + np.array([GX + roi[0]*WW, GY + roi[1]*WH])
E = np.roll(P, -1, axis=0) - P
def romb(px, py):
    dv = np.array([px, py]) - P
    cr = E[:,0]*dv[:,1] - E[:,1]*dv[:,0]
    return bool((cr >= 0).all() or (cr <= 0).all())
pts = [(GX+rx, GY+ry) for ry in (202, 393, 585) for rx in (254, 529, 804)]
for (x, y) in pts:
    assert 64 <= x-GX <= 880 and 64 <= y-GY <= 640, "VNE KONVERTA"
    assert not romb(x, y), "V ROMBE"
print("GUARD_OK tochek %d | okno %d,%d %dx%d" % (len(pts), GX, GY, WW, WH))
dsp = display.Display()
q0 = dsp.screen().root.query_pointer()
orig = (q0.root_x, q0.root_y)
errs = []
for (x, y) in pts:
    xtest.fake_input(dsp, X.MotionNotify, x=x, y=y)
    dsp.sync(); time.sleep(0.05)
    q = dsp.screen().root.query_pointer()
    e = float(np.hypot(q.root_x-x, q.root_y-y))
    errs.append(e)
    print("  cel (%4d,%4d) fakt (%4d,%4d) err %.2f" % (x, y, q.root_x, q.root_y, e))
xtest.fake_input(dsp, X.MotionNotify, x=orig[0], y=orig[1]); dsp.sync()
print("MAX %.2f px | med %.2f | n %d" % (max(errs), float(np.median(errs)), len(errs)))
print("=== AIMTEST_DONE ===")
