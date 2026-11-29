import os
from PIL import Image
from data.helpers import base_flag, frame_flag, is_problem, klass
from vision import engine

EXT = (".png", ".jpg", ".jpeg", ".bmp")


def find_files(root):
    out = []
    for r, _, fs in os.walk(root):
        for f in fs:
            if f.lower().endswith(EXT):
                out.append(os.path.join(r, f))
    return sorted(out)


def analyze_files(files, cfg):
    info = {}
    for f in files:
        try:
            im = Image.open(f).convert("RGB")
        except Exception:
            continue
        r = engine.analyze(im, cfg)
        wa = int((r or {}).get("white_all", 0))
        if r is not None:
            r.pop("arr", None)
        c = klass(f)
        b = base_flag(r)
        info[f] = {"r": r, "size": im.size, "base": b, "white_all": wa,
                   "flag": frame_flag(r, c, b), "problem": is_problem(r, c, b)}
    return info
