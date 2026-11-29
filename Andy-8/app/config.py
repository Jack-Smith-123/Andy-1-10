import copy, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "config.json")

DEFAULTS = {
    "version": 1,
    "app": {"theme": "andy", "font": 11, "pad": 7, "topmost": True},
    "screen": {"use_region": True, "x": 480, "y": 280, "w": 320, "h": 240, "fps": 12},
    "preview": {"zoom": 150, "detail": False, "roi": True, "box": True, "white": True,
                "topmost": True, "step": 6, "bottom_gap": 40},
    "record": {"n": 10, "auto": True, "autothr": 2, "manual": "idle",
               "video": True, "audio": False},
    "hotkeys": {"on": True, "toggle": "F1", "record": "F2", "mark": "F3"},
    "detector": {
        "engine": "legacy", "red_mode": "rgb", "white_mode": "rgb", "min_red": 15,
        "targets": {
            "red":   {"hue": 0, "tol": 18, "sat_min": 35, "sat_max": 100,
                      "val_min": 60, "val_max": 255},
            "white": {"hue": 0, "tol": 180, "sat_min": 0, "sat_max": 25,
                      "val_min": 150, "val_max": 255},
        },
    },
    "signal": {"need_dives": 2, "min_gap_ms": 150, "max_gap_ms": 1000,
               "hold_ms": 1500, "rearm_calm": 4},
    "audio": {"device": "alsa_output.pci-0000_02_02.0.analog-stereo.monitor",
              "rate": 48000, "preroll_ms": 1500, "postroll_ms": 500},
    "windows": {},
}


def merge(base, extra):
    out = copy.deepcopy(base)
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge(out[k], v)
        else:
            out[k] = v
    return out


def load(path=PATH):
    data = {}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception:
            data = {}
    return merge(DEFAULTS, data)


def save(cfg, path=PATH):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def get(cfg, key, default=None):
    cur = cfg
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def put(cfg, key, value):
    parts = key.split(".")
    cur = cfg
    for p in parts[:-1]:
        cur = cur.setdefault(p, {})
    cur[parts[-1]] = value
