"""Кэш разбора кадров: путь + mtime + size + подпись параметров детектора."""
import hashlib
import json
import os
from app import config

PATH = os.path.join(config.ROOT, "logs", "scan_cache.json")
KEYS = ("engine", "red_mode", "white_mode", "red", "thick", "bright", "neutral",
        "rw", "up", "down", "min_total", "min_blob", "min_red", "targets")
_DB = None


def sig(cfg):
    d = cfg.get("detector", {})
    blob = json.dumps({k: d.get(k) for k in KEYS}, sort_keys=True, ensure_ascii=False)
    return hashlib.md5(blob.encode("utf-8")).hexdigest()[:12]


def load():
    global _DB
    if _DB is None:
        try:
            _DB = json.load(open(PATH, encoding="utf-8"))
        except Exception:
            _DB = {}
        if not isinstance(_DB, dict):
            _DB = {}
    return _DB


def stamp(f):
    try:
        st = os.stat(f)
        return [int(st.st_mtime), int(st.st_size)]
    except OSError:
        return None


def _tup(o):
    if isinstance(o, list):
        return tuple(_tup(x) for x in o)
    if isinstance(o, dict):
        return {k: _tup(v) for k, v in o.items()}
    return o


def get(db, f, s):
    e = db.get(f)
    if not e or e.get("sig") != s or e.get("st") != stamp(f):
        return None
    v = e.get("v")
    return _tup(v) if v else None


def put(db, f, s, v):
    st = stamp(f)
    if st is None:
        return
    db[f] = {"sig": s, "st": st, "v": v}


def save():
    if _DB is None:
        return
    try:
        os.makedirs(os.path.dirname(PATH), exist_ok=True)
        tmp = PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(_DB, fh, ensure_ascii=False)
        os.replace(tmp, PATH)
    except Exception:
        pass


def prune(live):
    if _DB is None:
        return 0
    dead = [k for k in _DB if k not in live]
    for k in dead:
        _DB.pop(k, None)
    return len(dead)
