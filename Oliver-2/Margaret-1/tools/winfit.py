# MARGARET-WINFIT v1
import json
import time
import mss
from Xlib import X, display, protocol

MARGIN = 8
cfg = json.load(open("config.json"))
d = display.Display()
sc = d.screen()
rt = sc.root
SW = int(sc.width_in_pixels)
SH = int(sc.height_in_pixels)
ids = []
for atom in ("_NET_CLIENT_LIST_STACKING", "_NET_CLIENT_LIST"):
    prop = rt.get_full_property(d.intern_atom(atom), X.AnyPropertyType)
    if prop:
        ids = list(prop.value)
        break
best = None
for i in ids:
    w = d.create_resource_object("window", i)
    name = ""
    prop = w.get_full_property(d.intern_atom("_NET_WM_NAME"), X.AnyPropertyType)
    if prop and prop.value:
        name = bytes(prop.value).decode("utf-8", "replace")
    if not name:
        try:
            name = w.get_wm_name() or ""
        except Exception:
            name = ""
    try:
        cls = w.get_wm_class() or ("", "")
    except Exception:
        cls = ("", "")
    hay = (name + " " + " ".join(cls)).lower()
    try:
        g = w.get_geometry()
    except Exception:
        continue
    if "albion" in hay and int(g.width) > 200:
        best = w
if best is None:
    raise SystemExit("NO game window")


def where():
    g = best.get_geometry()
    cx, cy = int(g.x), int(g.y)
    cur = best.query_tree().parent
    while cur is not None and cur.id != rt.id:
        pg = cur.get_geometry()
        cx += int(pg.x)
        cy += int(pg.y)
        cur = cur.query_tree().parent
    return cx, cy, int(g.width), int(g.height)


x, y, ww, hh = where()
print("screen", SW, SH, "window", x, y, ww, hh)
if ww + 2 * MARGIN > SW or hh + 2 * MARGIN > SH:
    raise SystemExit("WINDOW BIGGER THAN SCREEN - sdvig ne pomozhet, verni razreshenie VM")
mv = d.intern_atom("_NET_MOVERESIZE_WINDOW")
for it in range(3):
    x, y, ww, hh = where()
    tx = max(0, min(x, SW - ww - MARGIN))
    ty = max(0, min(y, SH - hh - MARGIN))
    if tx == x and ty == y:
        break
    print("move attempt", it + 1, "from", x, y, "to", tx, ty)
    flags = 1 | (1 << 8) | (1 << 9) | (1 << 12)
    ev = protocol.event.ClientMessage(window=best, client_type=mv, data=(32, [flags, tx, ty, 0, 0]))
    rt.send_event(ev, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask)
    d.flush()
    time.sleep(0.5)
x, y, ww, hh = where()
print("window now", x, y, ww, hh, "right/bottom", x + ww, y + hh)
print("WIN FITS", bool(x >= 0 and y >= 0 and x + ww <= SW and y + hh <= SH))
roi = cfg.get("mm_roi", [0.770, 0.715, 1.0, 1.0])
box = (int(x + roi[0] * ww), int(y + roi[1] * hh), int(x + roi[2] * ww), int(y + roi[3] * hh))
print("mm box", box)
MSS = getattr(mss, "MSS", None) or mss.mss
s = MSS()
try:
    im = s.grab({"left": box[0], "top": box[1], "width": box[2] - box[0], "height": box[3] - box[1]})
    print("GRAB box OK", im.size)
except Exception as e:
    print("GRAB box FAIL", type(e).__name__, str(e)[:100])
