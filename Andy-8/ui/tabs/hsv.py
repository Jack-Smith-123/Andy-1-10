import tkinter as tk
from tkinter import ttk

from ui.widgets import num_row

TITLE = "HSV"

KEYS = [("hue", "тон", 0, 359), ("tol", "допуск тона", 0, 180),
        ("sat_min", "насыщ. мин", 0, 100), ("sat_max", "насыщ. макс", 0, 100),
        ("val_min", "яркость мин", 0, 255), ("val_max", "яркость макс", 0, 255)]


def build(parent, ctx, reg):
    cfg = ctx.cfg
    t = cfg["detector"]["targets"]
    v = {}
    for kind, title in (("red", "КРАСНОЕ (поплавок)"), ("white", "БЕЛОЕ (низ поплавка)")):
        ttk.Label(parent, text=title, style="Head.TLabel").pack(anchor="w", pady=(6, 3))
        v[kind] = {}
        for k, name, lo, hi in KEYS:
            var = tk.IntVar(value=int(t[kind].get(k, lo)))
            v[kind][k] = var
            num_row(parent, cfg, name, var, lo, hi, reg=reg)
    ttk.Label(parent, text="работает только в engine=new и режимах hsv / and / or;\nпри engine=legacy эти поля игнорируются. Замеры — кнопка HSV в главном окне.",
              style="Dim.TLabel").pack(anchor="w", pady=(6, 0))

    def commit():
        for kind in v:
            for k, var in v[kind].items():
                t[kind][k] = int(var.get())
    return commit
