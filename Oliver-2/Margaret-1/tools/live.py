"""MARGARET-LIVE v4: живой кадр окна игры -> миникарта -> map.read.
Геометрия окна: сумма смещений по цепочке родителей до корня (без translate).
Печатает mask px по целям для тюнинга. Сохраняет full/mm/overlay. Не кликает.
Запуск: venv/bin/python tools/live.py [x0 y0 x1 y1]  (доли окна игры)
"""
import json
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
import mss
from Xlib import X, display
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from margaret import geom
from margaret import map as vmap
from margaret.pix import rgb_to_hsv, target_hsv

ROI = [0.770, 0.715, 1.0, 1.0]


def win():
    d = display.Display()
    rt = d.screen().root
    ids = []
    for atom in ("_NET_CLIENT_LIST_STACKING", "_NET_CLIENT_LIST"):
        prop = rt.get_full_property(d.intern_atom(atom), X.AnyPropertyType)
        if prop:
            ids = list(prop.value)
            break
    ws = [d.create_resource_object("window", i) for i in ids]
    if not ws:
        ws = rt.query_tree().children
    rows = []
    best = None
    for w in ws:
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
            cx, cy = int(g.x), int(g.y)
            cur = w.query_tree().parent
            while cur is not None and cur.id != rt.id:
                pg = cur.get_geometry()
                cx += int(pg.x)
                cy += int(pg.y)
                cur = cur.query_tree().parent
            geo = dict(x=cx, y=cy, w=int(g.width), h=int(g.height))
        except Exception:
            geo = dict(x=0, y=0, w=0, h=0)
        rows.append((name, cls, geo))
        if "albion" in hay and geo["w"] > 200:
            best = dict(name=name, cls=list(cls), **geo)
    d.close()
    if best is None:
        print("candidates:")
        for r in rows:
            print("  ", r)
    return best



def _p():
    cfg = {}
    if os.path.exists("config.json"):
        cfg = json.load(open("config.json"))
    p = dict(cfg.get("detector", {}))
    if cfg.get("map_corners"):
        p["corners"] = cfg["map_corners"]
    if cfg.get("mm_roi"):
        p["mm_roi"] = cfg["mm_roi"]
    return p

def main():
    roi = [float(v) for v in sys.argv[1:5]] if len(sys.argv) >= 5 else (_p().get("mm_roi") or ROI)
    w = win()
    print("window:", w)
    if not w:
        print("окно игры не найдено: пришли мне список candidates выше")
        return
    MSS = getattr(mss, "MSS", None) or mss.mss
    s = MSS()
    full = s.grab(s.monitors[1])
    im = Image.frombytes("RGB", full.size, full.bgra, "raw", "BGRX")
    im.save("shots/live_full.png")
    x0 = w["x"] + int(roi[0] * w["w"])
    y0 = w["y"] + int(roi[1] * w["h"])
    x1 = w["x"] + int(roi[2] * w["w"])
    y1 = w["y"] + int(roi[3] * w["h"])
    print("mm box:", x0, y0, x1, y1)
    mm = im.crop((x0, y0, x1, y1))
    mm.save("shots/live_mm.png")
    arr = np.asarray(mm.convert("RGB"))
    hsv = rgb_to_hsv(arr)
    print("mask px:", {k: int(target_hsv(hsv, vmap.DEFAULT_TARGETS[k]).sum()) for k in vmap.KINDS})
    d = vmap.read(mm, _p())
    ov = mm.convert("RGB")
    dr = ImageDraw.Draw(ov)
    if d:
        fr = geom.frame(*[np.array(c, float) for c in d["corners"]])
        for c in d["corners"]:
            dr.ellipse([c[0] - 3, c[1] - 3, c[0] + 3, c[1] + 3], outline=(255, 0, 255))
        if d["player"]:
            p = d["player"]
            dr.ellipse([p["x"] - 5, p["y"] - 5, p["x"] + 5, p["y"] + 5], outline=(0, 255, 0))
        if fr:
            M, top, B, para = fr
            for u, v in d["exits"]:
                x, y = geom.xy(top, B, u, v)
                dr.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(255, 255, 0))
            for u, v in d["reds"]:
                x, y = geom.xy(top, B, u, v)
                dr.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(255, 0, 0))
            for a, b in d["water"]:
                xa, ya = geom.xy(top, B, *a)
                xb, yb = geom.xy(top, B, *b)
                dr.rectangle([xa, ya, xb, yb], outline=(0, 255, 255))
    ov.save("shots/live_overlay.png")
    print("read:", json.dumps(d, ensure_ascii=False) if d else None)


if __name__ == "__main__":
    main()
