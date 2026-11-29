import tkinter as tk
from tkinter import ttk

from ui.widgets import choice_row, num_row

TITLE = "Детектор"

SPEC = [("red", "красный порог", 0, 120), ("thick", "плотн. красного", 1, 9),
        ("bright", "яркость", 0, 255), ("neutral", "нейтральн. 1/N", 1, 24),
        ("rw", "полуширина окна", 1, 40), ("up", "окно вверх", 0, 20),
        ("down", "окно вниз", 0, 60), ("min_total", "мин. всего", 0, 60),
        ("min_blob", "мин. 3x3", 0, 9)]


def build(parent, ctx, reg):
    cfg = ctx.cfg
    d = cfg["detector"]
    ttk.Label(parent, text="ДВИЖОК", style="Head.TLabel").pack(anchor="w", pady=(2, 3))
    eng = tk.StringVar(value=d.get("engine", "legacy"))
    rm = tk.StringVar(value=d.get("red_mode", "rgb"))
    wm = tk.StringVar(value=d.get("white_mode", "rgb"))
    choice_row(parent, "движок", eng, ("legacy", "new", "both"))
    choice_row(parent, "красное", rm, ("rgb", "hsv", "and", "or"))
    choice_row(parent, "белое", wm, ("rgb", "hsv", "and", "or"))
    ttk.Label(parent, text="legacy=старый core, new=numpy, both=оба сразу",
              style="Dim.TLabel").pack(anchor="w", pady=(2, 6))
    ttk.Label(parent, text="ПАРАМЕТРЫ", style="Head.TLabel").pack(anchor="w", pady=(6, 3))
    v = {}
    for k, name, lo, hi in SPEC:
        v[k] = tk.IntVar(value=int(d.get(k, lo)))
        num_row(parent, cfg, name, v[k], lo, hi, reg=reg)
    mr = tk.IntVar(value=int(d.get("min_red", 15)))
    num_row(parent, cfg, "мин. красного", mr, 1, 300, reg=reg)

    def commit():
        d["engine"] = eng.get()
        d["red_mode"] = rm.get()
        d["white_mode"] = wm.get()
        for k in v:
            d[k] = int(v[k].get())
        d["min_red"] = int(mr.get())
    return commit
