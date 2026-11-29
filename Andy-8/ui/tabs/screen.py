import tkinter as tk
from tkinter import ttk
from ui.widgets import check_button

from ui.widgets import num_row

TITLE = "Экран"


def build(parent, ctx, reg):
    cfg = ctx.cfg
    s = cfg["screen"]
    ttk.Label(parent, text="ОБЛАСТЬ ЗАХВАТА", style="Head.TLabel").pack(anchor="w", pady=(2, 3))
    use = tk.BooleanVar(value=bool(s.get("use_region", True)))
    check_button(parent, "кадр вместо всего экрана", use).pack(anchor="w")
    specs = [("x", "X", 0, 4000), ("y", "Y", 0, 3000),
             ("w", "ширина", 80, 1920), ("h", "высота", 60, 1080),
             ("fps", "кадров/сек", 2, 60)]
    v = {}
    for k, name, lo, hi in specs:
        v[k] = tk.IntVar(value=int(s.get(k, lo)))
        num_row(parent, cfg, name, v[k], lo, hi, reg=reg)
    ttk.Label(parent, text="меньше кадр = быстрее захват", style="Dim.TLabel").pack(anchor="w", pady=(4, 0))

    def commit():
        for k in v:
            s[k] = int(v[k].get())
        s["use_region"] = bool(use.get())
    return commit
