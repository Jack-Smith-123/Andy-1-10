"""OLIVER-CASTBAR-SCAN v5: покой vs заброс + причина отказа (h/w/density/red)."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from app import config, gamewin
from vision import castbar
from vision.capture import Capture
cfg = config.load()
cap = Capture(); mon = cap.open()
reg = gamewin.GameWin(cfg).region([mon["width"], mon["height"]])
if reg is None:
    print("окно игры не найдено"); raise SystemExit(1)
c = cfg.get("cast", {})
print("окно %dx%d · ROI px x %d..%d y %d..%d"
      % (reg["width"], reg["height"],
         int(c.get("roi_x0",0)*reg["width"]), int(c.get("roi_x1",1)*reg["width"]),
         int(c.get("roi_y0",0)*reg["height"]), int(c.get("roi_y1",1)*reg["height"])))
def phase(name, secs, hold):
    print("--- %s (%.0f с): %s ---" % (name, secs, "ДЕРЖИ ЗАБРОС" if hold else "руки убери"))
    t0 = time.monotonic(); hits = 0; n = 0; whys = {}; mx = dict(rows=0,w=0,h=0,red=0,dens=0.0)
    while time.monotonic()-t0 < secs:
        b = castbar.detect(np.asarray(cap.grab(reg).convert("RGB")), cfg)
        n += 1; hits += 1 if b["found"] else 0
        if not b["found"]:
            whys[b.get("why","?")] = whys.get(b.get("why","?"),0)+1
        mx["rows"]=max(mx["rows"],b.get("rows_max",0)); mx["w"]=max(mx["w"],b.get("w",0))
        mx["h"]=max(mx["h"],b.get("h",0)); mx["red"]=max(mx["red"],b.get("red_in",0))
        mx["dens"]=max(mx["dens"],b.get("density",0.0))
        time.sleep(0.05)
    print("  найдено %d/%d (%.0f%%) · макс rows=%d w=%d h=%d red=%d dens=%.2f"
          % (hits,n,100.0*hits/max(1,n),mx["rows"],mx["w"],mx["h"],mx["red"],mx["dens"]))
    if whys: print("  отказы:", whys)
    return hits/max(1,n)
idle = phase("ПОКОЙ",4,False)
hold = phase("ЗАБРОС",4,True)
cap.sct.close()
print("")
if idle<=.1 and hold>=.85: print("ВЫВОД OK: покой чистый, заброс ловится")
elif idle>.1: print("ВЫВОД: покой ловится — сузь ROI/подними min_density")
else: print("ВЫВОД: заброс не ловится — смотри отказы выше")
