"""Поиск кадров и их разбор. Кэш на диске + бюджет времени на порцию."""
import os
import time
from PIL import Image
from data import cache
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


def one(f, cfg):
    try:
        im = Image.open(f).convert("RGB")
    except Exception:
        return None
    r = engine.analyze(im, cfg)
    wa = int((r or {}).get("white_all", 0))
    if r is not None:
        r.pop("arr", None)
    c = klass(f)
    b = base_flag(r)
    return {"r": r, "size": im.size, "base": b, "white_all": wa,
            "flag": frame_flag(r, c, b), "problem": is_problem(r, c, b)}


def analyze_files(files, cfg, budget_ms=None, info=None):
    """budget_ms=None — всё сразу. Иначе разбор не дольше N мс, кэш читается весь."""
    s = cache.sig(cfg)
    db = cache.load()
    out = dict(info or {})
    t0 = time.perf_counter()
    for f in files:
        if f in out:
            continue
        hit = cache.get(db, f, s)
        if hit is not None:
            out[f] = hit
            continue
        if budget_ms is not None and (time.perf_counter() - t0) * 1000.0 >= budget_ms:
            continue
        v = one(f, cfg)
        if v is None:
            continue
        out[f] = v
        cache.put(db, f, s, v)
    return out
