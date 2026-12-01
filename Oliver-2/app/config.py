"""OLIVER-CONFIG v6: дефолты + deep-merge + атомарная запись.
Детектор ЗАМОРОЖЕН по замерам Andy group1: mt=2, mb=0. Не менять без новых данных.
v3: screen (область/fps), preview, guard.
v4: act — сухой прогон; реальные клики запрещены (enabled=False, dry_run=True).
"""
import copy
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULTS = {
    "version": 1,
    "app": {"theme": "oliver", "font": 11, "topmost": False},
    "windows": {},
    "paths": {
        "andy_shots": os.path.expanduser("~/Apps/Andy-8/shots"),
        "replay_group": "group1",
    },
    "screen": {"source": "window", "use_region": True, "x": 540, "y": 320, "w": 200, "h": 160, "fps": 12},
    "preview": {"zoom": 2, "detail": True, "show_ray": True,
                "ray_color": "#d9b26a", "zone_color": "#8fc9a9"},
    "guard": {"resolution": True, "overlap": True},
    "ray": {"on": True, "center": "window", "cx": 640, "cy": 400,
            "d0": 60, "d1": 420, "width": 120},
    "hotkeys": {"on": True, "run": "F1", "mode": "F2"},
    "focus": {"fps_scan": 8, "fps_track": 30, "fps_mini": 30,
              "track_size": 96, "lost_ms": 500, "mini_gone_ms": 700, "mini_pad": 20},
    "act": {
        "enabled": True, "dry_run": False, "limit": 0, "panic_key": "shift+F4",
        "move_ms": [80, 150], "pause_ms": [120, 250], "click_dy": 3,
        "focus_match": "albion", "mouse_idle_ms": 0, "anchor_max_age_ms": 250,
        "verify_window_ms": 4000, "verify_every_ms": 150,
        "verify": {"min_row": 40, "min_h": 4, "min_w": 60},
    },
    "detector": {
        "engine": "legacy",
        "red": 40, "thick": 6, "bright": 110, "neutral": 8,
        "rw": 8, "up": 2, "down": 12,
        "min_total": 2, "min_blob": 0,
    },
    "trigger": {
        "need_run": 3, "need_ms": 140, "min_shift": 0, "ref": 8,
        "rearm_calm": 4, "rearm_ms": 1200, "min_n": 0,
    },
}


def _merge(base, extra):
    out = copy.deepcopy(base)
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def file_path():
    return os.path.join(ROOT, "config.json")


def load():
    try:
        with open(file_path(), encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        data = {}
    return _merge(DEFAULTS, data)


def save(cfg):
    p = file_path()
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, p)
