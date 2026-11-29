import tkinter as tk
from tkinter import ttk

from ui.widgets import num_row

TITLE = "Сигнал"


def build(parent, ctx, reg):
    cfg = ctx.cfg
    s = cfg["signal"]
    ttk.Label(parent, text="ПОДТВЕРЖДЕНИЕ КЛЁВА", style="Head.TLabel").pack(anchor="w", pady=(2, 3))
    ttk.Label(parent, text="пороги замерены на 10 наборах; живой триггер — следующий шаг",
              style="Dim.TLabel").pack(anchor="w", pady=(0, 4))
    specs = [("need_dives", "нырков подряд", 1, 6),
             ("min_gap_ms", "мин. интервал, мс", 50, 2000),
             ("max_gap_ms", "макс. интервал, мс", 100, 4000),
             ("hold_ms", "держать, мс", 200, 5000),
             ("rearm_calm", "спокойных кадров", 1, 20),
             ("need_run", "кадров под водой", 1, 12),
             ("min_shift", "сдвиг низа, px", 0, 12)]
    v = {}
    for k, name, lo, hi in specs:
        v[k] = tk.IntVar(value=int(s.get(k, lo)))
        num_row(parent, cfg, name, v[k], lo, hi, reg=reg)

    def commit():
        for k in v:
            s[k] = int(v[k].get())
    return commit
