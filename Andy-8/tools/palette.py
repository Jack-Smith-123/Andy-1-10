"""CLI: палитра любого скриншота или набора. python tools/palette.py <файл|папка>"""
import os
import sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from vision import palette

def first(p):
    if os.path.isdir(p):
        fs = sorted(f for f in os.listdir(p) if f.lower().endswith((".png", ".jpg", ".jpeg", ".bmp")))
        return os.path.join(p, fs[0]) if fs else None
    return p

mf = 0.2
top = 14
args = []
for a in sys.argv[1:]:
    if a.startswith("--min="):
        mf = float(a[6:])
    elif a.startswith("--top="):
        top = int(a[6:])
    else:
        args.append(a)
for p in (args or ["."]):
    f = first(p)
    if not f:
        print("нет картинок: " + p)
        continue
    im = Image.open(f).convert("RGB")
    res = palette.analyze(im, min_frac=mf, top=top)
    print("\n".join(palette.report(res, f)))
    print("")
