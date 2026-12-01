"""OLIVER-MINIDUMP v2: простыня с ДВУМЯ метками — поплавок (красный) и рыбка (голубой).
Запуск: ./venv/bin/python tools/minidump.py [имя_набора]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw
from app import config
from data.sets import load_sets
from vision import mini, legacy

cfg = config.load()
p = legacy.params(cfg.get("detector", {}))
sets = load_sets(os.path.join(cfg["paths"]["andy_shots"], "group3"), classes=("mini",))
if not sets:
    print("нет group3/mini"); raise SystemExit(1)
want = sys.argv[1] if len(sys.argv) > 1 else None
name = want if want in sets else sorted(sets)[0]
cls, folder, fs = sets[name]
print("набор %s · кадров %d" % (name, len(fs)))
step = max(1, len(fs) // 12)
shots = []
for i in range(0, len(fs), step):
    im = Image.open(os.path.join(folder, fs[i])).convert("RGB")
    r = mini.read(im, p)
    z = 2
    big = im.resize((im.width * z, im.height * z), Image.NEAREST)
    d = ImageDraw.Draw(big)
    txt = "нет зоны"
    if r:
        x0, x1 = r["zone"]; y0, y1 = r["green"]
        d.rectangle([x0*z, y0*z, x1*z, y1*z], outline=(120, 255, 120))
        m = r["marker"]
        if m:
            X, Y = m["x"]*z, m["y"]*z
            d.ellipse([X-8, Y-8, X+8, Y+8], outline=(255, 80, 80), width=2)
            d.line([X, 0, X, big.height], fill=(255, 80, 80))
        f = r.get("fish")
        if f:
            X, Y = f["x"]*z, f["y"]*z
            d.ellipse([X-8, Y-8, X+8, Y+8], outline=(90, 200, 255), width=2)
        txt = "попл=%s рыбка=%s прогр=%s" % (
            ("%.0f" % m["x"]) if m else "—",
            ("%.0f" % f["x"]) if f else "—",
            r.get("prog"))
    shots.append((big, "%03d %s" % (i, txt)))
cols = 3
cw = max(s.width for s, _ in shots); ch = max(s.height for s, _ in shots)
rn = (len(shots) + cols - 1) // cols
sheet = Image.new("RGB", (cols*cw, rn*(ch+16)), (18, 18, 18))
d = ImageDraw.Draw(sheet)
for k, (im, t) in enumerate(shots):
    cx = (k % cols)*cw; cy = (k//cols)*(ch+16)
    sheet.paste(im, (cx, cy+16))
    d.text((cx+3, cy+3), t, fill=(230, 230, 230))
os.makedirs("logs/minidump", exist_ok=True)
sheet.save("logs/minidump/sheet.png")
print("простыня: logs/minidump/sheet.png — пришли её мне")
