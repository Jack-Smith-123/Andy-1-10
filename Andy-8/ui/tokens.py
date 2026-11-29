from tkinter import font as tkfont
from ui.themes import THEMES

P = dict(THEMES["andy"])
TAGS = {"ok": "moss", "warn": "sand", "err": "clay", "info": "muted",
        "dim": "muted", "head": "sage", "bite": "clay", "idle": "sage",
        "surf": "blue"}
FONTS = {}
SCALE = 1.0
BASE_REF = 9


def set_theme(name):
    P.clear()
    P.update(THEMES.get(name, THEMES["andy"]))


def font(cfg, delta=0, bold=False, mono=False):
    key = (int(delta), bool(bold), bool(mono))
    f = FONTS.get(key)
    if f is None:
        family = "DejaVu Sans Mono" if mono else "DejaVu Sans"
        f = tkfont.Font(name="Andy_%d_%d_%d" % key, family=family,
                        size=max(7, int(cfg["app"]["font"]) + delta),
                        weight="bold" if bold else "normal")
        FONTS[key] = f
    return f.name


def resize(cfg):
    global SCALE
    base = int(cfg["app"]["font"])
    SCALE = max(1.0, base / float(BASE_REF))
    for (d, _b, _m), f in FONTS.items():
        f.configure(size=max(7, base + d))


def pad(cfg, delta=0):
    return max(2, int(cfg["app"].get("pad", 7)) + delta)
