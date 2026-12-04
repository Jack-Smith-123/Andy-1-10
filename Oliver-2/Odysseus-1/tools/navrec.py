# MARGARET-NAVREC v1
"""Пассивная запись прохода: клики (XRecord) + трасса игрока (миникарта).
БОТ НЕ КЛИКАЕТ. Ходишь ты. Лог -> logs/navrec_<ts>.jsonl для navcal (матрица A).
Запуск: venv/bin/python tools/navrec.py --secs 60
"""
import os
import sys
import json
import time
import threading
import mss
from PIL import Image
from Xlib import X, display
from Xlib.ext import record
from Xlib.protocol import rq
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live import win
from odysseus import map as vmap
SECS = 60
for i, a in enumerate(sys.argv):
    if a == "--secs" and i + 1 < len(sys.argv):
        SECS = int(sys.argv[i + 1])
cfg = json.load(open("config.json"))
w = win()
print("window:", w)
if not w:
    sys.exit(1)
roi = cfg.get("mm_roi", [0.770, 0.715, 1.0, 1.0])
box = (int(w["x"] + roi[0] * w["w"]), int(w["y"] + roi[1] * w["h"]), int(w["x"] + roi[2] * w["w"]), int(w["y"] + roi[3] * w["h"]))
print("mm box:", box)
p = dict(cfg.get("detector", {}))
p["corners"] = cfg["map_corners"]
T0 = time.monotonic()
ev = []
rec_dpy = display.Display()
r0 = dict(core_requests=(0, 0), core_replies=(0, 0))
r0["ext_requests"] = (0, 0, 0, 0)
r0["ext_replies"] = (0, 0, 0, 0)
r0["delivered_events"] = (0, 0)
r0["device_events"] = (X.ButtonPress, X.ButtonRelease)
r0["errors"] = (0, 0)
r0["client_started"] = False
r0["client_died"] = False
ctx = rec_dpy.record_create_context(0, [record.AllClients], [r0])
def cb(reply):
    if reply.category != record.FromServer or reply.client_swapped:
        return
    data = reply.data
    while len(data):
        e, data = rq.EventField(None).parse_binary_value(data, rec_dpy.display, None, None)
        if e.type in (X.ButtonPress, X.ButtonRelease):
            ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="press" if e.type == X.ButtonPress else "release", b=int(e.detail), x=int(e.root_x), y=int(e.root_y)))
th = threading.Thread(target=rec_dpy.record_enable_context, args=(ctx, cb), daemon=True)
th.start()
MSS = getattr(mss, "MSS", None) or mss.mss
s = MSS()
trace = []
print("ЗАПИСЬ %d с: ходи кликами по земле, карту N не открывай, из зоны не выходи" % SECS)
try:
    while time.monotonic() - T0 < SECS:
        t = round((time.monotonic() - T0) * 1000)
        shot = s.grab({"left": box[0], "top": box[1], "width": box[2] - box[0], "height": box[3] - box[1]})
        mm = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        d = vmap.read(mm, p)
        trace.append(dict(t=t, k="uv", uv=d["player"]["uv"] if d and d.get("player") else None))
        time.sleep(0.05)
except KeyboardInterrupt:
    print("stop by Ctrl+C")
ctrl = display.Display()
ctrl.record_disable_context(ctx)
ctrl.flush()
th.join(timeout=3)
rec_dpy.record_free_context(ctx)
os.makedirs("logs", exist_ok=True)
name = "logs/navrec_%s.jsonl" % time.strftime("%Y%m%d_%H%M%S")
with open(name, "w") as f:
    f.write(json.dumps(dict(k="meta", win=w, mm_box=box, corners=cfg["map_corners"], secs=SECS)) + "\n")
    for r in ev + trace:
        f.write(json.dumps(r) + "\n")
press = [e for e in ev if e["k"] == "press" and e["b"] == 1]
print("clicks LMB", len(press), "events", len(ev), "uv samples", len(trace), "with player", sum(1 for r in trace if r["uv"]))
print("saved", name)
