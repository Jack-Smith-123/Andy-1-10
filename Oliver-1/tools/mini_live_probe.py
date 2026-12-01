"""OLIVER-MINI-LIVE-PROBE v3 — полный дамп красных кандидатов над полосой.
[ЗАМЕР 30.11 v2] picked marker n459 x681 НЕ попадал в top-4 -> виновник статичного
маркера был скрыт. v3: TOP=12 + отдельный список plume_window (колонки зоны +-60),
чтобы увидеть ВСЕ блобы с n/w/h и понять, кого резать фильтром формы.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/mini_live_probe.py [папка_записи]
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from app import config
from vision import mini, legacy, core_legacy as core

STRUCT = np.ones((3, 3), bool)
TOP = 12
SAMPLES = 8
WIN = 60


def blobs(mask, ox=0, oy=0, top=TOP):
    if mask is None or not mask.any():
        return []
    lab, n = ndimage.label(mask, structure=STRUCT)
    sizes = np.bincount(lab.ravel())
    if len(sizes) < 2:
        return []
    order = np.argsort(sizes[1:])[::-1][:top] + 1
    out = []
    for i in order:
        ys, xs = np.nonzero(lab == i)
        if not len(xs):
            continue
        out.append(dict(n=int(len(xs)), x=round(ox + float(xs.mean()), 1),
                        y=round(oy + float(ys.mean()), 1),
                        w=int(xs.max() - xs.min() + 1),
                        h=int(ys.max() - ys.min() + 1)))
    return out


def fmt(b):
    return "n%-5d x%-7.1f y%-6.1f w%-4d h%-3d" % (b["n"], b["x"], b["y"], b["w"], b["h"])


def latest():
    root = os.path.join(config.ROOT, "logs", "mini_live")
    if not os.path.isdir(root):
        return None
    ds = [os.path.join(root, d) for d in sorted(os.listdir(root))]
    ds = [d for d in ds if os.path.isfile(os.path.join(d, "frames.jsonl"))]
    return ds[-1] if ds else None


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else latest()
    if not folder or not os.path.isdir(folder):
        print("нет записи; сначала: tools/mini_live.py --secs 90 --rec")
        raise SystemExit(1)
    with open(os.path.join(folder, "frames.jsonl"), encoding="utf-8") as fp:
        rows = [json.loads(l) for l in fp if l.strip()]
    rec = [r for r in rows if r.get("file")]
    print("запись: %s · кадров %d · с PNG %d" % (folder, len(rows), len(rec)))
    if not rec:
        print("в записи нет PNG — запускай mini_live с --rec")
        raise SystemExit(1)
    cfg = config.load()
    p = legacy.params(cfg.get("detector", {}))
    k = min(SAMPLES, len(rec))
    idxs = sorted(set(int(round(i)) for i in np.linspace(0, len(rec) - 1, k)))
    tiles = []
    report = []
    for i in idxs:
        r = rec[i]
        with Image.open(os.path.join(folder, "frames", r["file"])) as im0:
            im = im0.convert("RGB")
        a = np.asarray(im, dtype=np.int16)
        R, G, B = a[..., 0], a[..., 1], a[..., 2]
        green = (G - R > mini.GREEN_DIFF) & (G - B > mini.GREEN_DIFF) & (G > mini.GREEN_VAL)
        gb = mini._band(green, 30)
        zx = mini._extent(green, gb) if gb else None
        m = mini.read(im, p)
        mk = m.get("marker") if m else None
        fh = m.get("fish") if m else None
        bb = m.get("blue") if m else None
        bx = m.get("bx") if m else None
        print("[%s t=%.1fs] zone x%s | ЯКОРЬ blue y%s x%s"
              % (r["file"], r["t"] / 1000.0, zx, bb, bx))
        print("  picked: marker %s | fish %s | prog %s off %s inside %s"
              % (("x%.1f n%d w%s h%s %s" % (mk["x"], mk["n"], mk.get("w"), mk.get("h"), mk.get("src"))) if mk else "-",
                 ("x%.1f n%d" % (fh["x"], fh["n"])) if fh else "-",
                 m.get("prog") if m else None, m.get("off") if m else None,
                 m.get("inside") if m else None))
        cand = {}
        if gb:
            top = max(0, gb[0] - mini.PLUME_UP)
            if gb[0] > top:
                rm = core.red_mask(a[top:gb[0]], p["red"], 1)
                cand["plume_all"] = blobs(rm, 0, top)
                if zx:
                    x0 = max(0, zx[0] - WIN)
                    x1 = min(a.shape[1], zx[1] + WIN)
                    cand["plume_window"] = blobs(rm[:, x0:x1], x0, top)
        for key, val in cand.items():
            print("  кандидаты %s (все, top%d):" % (key, TOP))
            for b in val:
                tag = "  <-- PICKED" if mk and abs(b["x"] - mk["x"]) < 1.5 and b["n"] == mk["n"] else ""
                print("    " + fmt(b) + tag)
        report.append(dict(row=r, zone=zx, blue=bb, bx=bx, cand=cand))
        ys = [x for x in (gb, bb) if x]
        y0 = max(0, min(y[0] for y in ys) - 80) if ys else 0
        y1 = min(im.height, max(y[1] for y in ys) + 30) if ys else min(im.height, 200)
        tile = im.crop((0, y0, im.width, y1)).copy()
        d = ImageDraw.Draw(tile)
        if mk:
            d.line([(mk["x"], 0), (mk["x"], tile.height)], fill=(255, 0, 0), width=1)
        if fh:
            fy = fh["y"] - y0
            d.ellipse([fh["x"] - 7, fy - 7, fh["x"] + 7, fy + 7],
                      outline=(0, 255, 255), width=2)
        if zx:
            d.line([(zx[0], tile.height - 3), (zx[1], tile.height - 3)],
                   fill=(0, 255, 0), width=2)
        d.text((4, 2), "%s t=%.1f prog=%s mx=%s"
               % (r["file"], r["t"] / 1000.0, m.get("prog") if m else None,
                  mk["x"] if mk else "-"), fill=(255, 255, 0))
        tiles.append(tile)
    W = max(t.width for t in tiles)
    H = sum(t.height + 4 for t in tiles)
    sheet = Image.new("RGB", (W, H), (20, 20, 20))
    y = 0
    for t in tiles:
        sheet.paste(t, (0, y))
        y += t.height + 4
    sp = os.path.join(folder, "probe_sheet.png")
    sheet.save(sp)
    with open(os.path.join(folder, "probe.json"), "w", encoding="utf-8") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=1)
    print("простыня: %s" % sp)
    print("отчёт: %s" % os.path.join(folder, "probe.json"))


if __name__ == "__main__":
    main()
