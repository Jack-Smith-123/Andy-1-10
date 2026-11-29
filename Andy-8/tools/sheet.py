"""Склеивает набор в один лист с номерами кадров — чтобы посмотреть глазами."""
import os
import sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config

OUT = os.path.join(config.ROOT, "logs")
os.makedirs(OUT, exist_ok=True)


def sheet(folder, cols=6):
    fs = sorted(f for f in os.listdir(folder) if f.lower().endswith(".png"))
    if not fs:
        print("нет кадров: " + folder)
        return
    ims = [Image.open(os.path.join(folder, f)).convert("RGB") for f in fs]
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    bar = 14
    out = Image.new("RGB", (cols * w, rows * (h + bar)), "#161c1f")
    d = ImageDraw.Draw(out)
    for i, im in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * (h + bar)
        out.paste(im, (x, y + bar))
        d.text((x + 3, y + 2), "%02d" % i, fill="#d4b98a")
    name = "sheet_" + "_".join(folder.rstrip("/").split("/")[-2:]) + ".png"
    path = os.path.join(OUT, name)
    out.save(path)
    print("сохранено: %s  (%d кадров, %dx%d)" % (path, len(ims), out.width, out.height))


for a in (sys.argv[1:] or [os.path.join(config.ROOT, "shots", "idle", "try02"),
                           os.path.join(config.ROOT, "shots", "idle", "try05")]):
    sheet(a)
