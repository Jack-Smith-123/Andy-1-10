"""OLIVER-MINI-BLOBS v1: ДИАГНОСТИКА читателя мини-игры — что именно он ловит.
Для выборки кадров печатает ВСЕ белые связные компоненты в строках зоны и в строках
синей полосы (размер, центроид, bbox, цвет) + что mini.read выбрал как marker/fish.
Цель: увидеть дистракторы (рамка зоны, UI, заглушка), которые перебивают маркер/рыбку.
Ничего не меняет, в конфиг не пишет. Отчёт: logs/mini_blobs.json.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/mini_blobs.py [имя_набора]
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image
from scipy import ndimage
from app import config
from data.sets import load_sets
from vision import mini, legacy, core_legacy as core

STRUCT = np.ones((3, 3), bool)
TOP = 4

def blobs_in(wm, a, rows, top=TOP):
    y0, y1 = rows
    sub = wm[y0:y1]
    if not sub.any():
        return []
    lab, n = ndimage.label(sub, structure=STRUCT)
    sizes = np.bincount(lab.ravel())
    order = np.argsort(sizes[1:])[::-1][:top] + 1
    out = []
    for i in order:
        ys, xs = np.nonzero(lab == i)
        cx = float(xs.mean()); cy = y0 + float(ys.mean())
        rgb = a[int(round(cy)), int(round(cx))]
        out.append(dict(n=int(len(xs)), x=round(cx, 1), y=round(cy, 1),
                        w=int(xs.max() - xs.min() + 1), h=int(ys.max() - ys.min() + 1),
                        x0=int(xs.min()), x1=int(xs.max()) + 1,
                        rgb=[int(rgb[0]), int(rgb[1]), int(rgb[2])]))
    return out

def frame_diag(im, p):
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    green = (G - R > 15) & (G - B > 15) & (G > 70)
    blue = (B - R > 15) & (B - G > 5) & (B > 70)
    gb = mini._band(green, 30)
    bb = mini._band(blue, 30)
    zx = mini._extent(green, gb) if gb else None
    bx = mini._extent(blue, bb) if bb else None
    wm = core.white(a, p["bright"], p["neutral"])
    r = mini.read(im, p)
    d = dict(green=gb, zone=zx, blue=bb, bx=bx,
             zw=(zx[1] - zx[0]) if zx else None,
             zone_blobs=blobs_in(wm, a, gb) if gb else [],
             blue_blobs=blobs_in(wm, a, bb) if bb else [],
             picked=None)
    if r:
        m = r.get("marker"); f = r.get("fish")
        d["picked"] = dict(marker=(dict(x=m["x"], n=m["n"]) if m else None),
                           fish=(dict(x=f["x"], n=f["n"]) if f else None),
                           prog=r.get("prog"), inside=r.get("inside"), off=r.get("off"))
    return d

def fmt_blob(b):
    return "n%-4d x%-6.1f y%-6.1f w%-3d h%-3d x%d..%d rgb%s" % (
        b["n"], b["x"], b["y"], b["w"], b["h"], b["x0"], b["x1"], tuple(b["rgb"]))

def main():
    cfg = config.load()
    p = legacy.params(cfg.get("detector", {}))
    sets = load_sets(os.path.join(cfg["paths"]["andy_shots"], "group3"), classes=("mini",))
    if not sets:
        print("нет group3/mini"); raise SystemExit(1)
    want = sys.argv[1] if len(sys.argv) > 1 else None
    names = [want] if want in sets else sorted(sets)
    out = {}
    for name in names:
        cls, folder, fs = sets[name]
        n = len(fs)
        idxs = sorted(set(int(round(i)) for i in np.linspace(0, n - 1, 6)))
        print("=== %s: кадров %d, выборка %s ===" % (name, n, idxs))
        rows = []
        for i in idxs:
            with Image.open(os.path.join(folder, fs[i])) as im:
                d = frame_diag(im.convert("RGB"), p)
            d["frame"] = i
            rows.append(d)
            g = d["green"]; z = d["zone"]; b = d["blue"]; bx = d["bx"]
            print("[f%04d] green y%s..%s zone x%s..%s w%s | blue y%s..%s x%s..%s" % (
                i, g[0] if g else "-", g[1] if g else "-",
                z[0] if z else "-", z[1] if z else "-", d["zw"],
                b[0] if b else "-", b[1] if b else "-",
                bx[0] if bx else "-", bx[1] if bx else "-"))
            pk = d["picked"]
            if pk:
                mk = pk["marker"]; fk = pk["fish"]
                print("  picked: marker %s | fish %s | prog %s inside %s off %s" % (
                    ("x%.0f n%d" % (mk["x"], mk["n"])) if mk else "-",
                    ("x%.0f n%d" % (fk["x"], fk["n"])) if fk else "-",
                    pk["prog"], pk["inside"], pk["off"]))
            print("  белые в строках ЗОНЫ (top%d):" % TOP)
            for bb_ in d["zone_blobs"]:
                print("    " + fmt_blob(bb_))
            print("  белые в строках СИНЕЙ полосы (top%d):" % TOP)
            for bb_ in d["blue_blobs"]:
                print("    " + fmt_blob(bb_))
        out[name] = rows
    os.makedirs(os.path.join(config.ROOT, "logs"), exist_ok=True)
    path = os.path.join(config.ROOT, "logs", "mini_blobs.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("отчёт: logs/mini_blobs.json — пришли вывод Квену :)")

if __name__ == "__main__":
    main()
