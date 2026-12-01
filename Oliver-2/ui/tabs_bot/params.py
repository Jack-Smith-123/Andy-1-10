"""Вкладка БОТ: замороженные параметры, только чтение."""
from tkinter import ttk

TITLE = "БОТ"


def build(parent, app):
    cfg = app.ctx.cfg
    ttk.Label(parent, text="ДЕТЕКТОР И ТРИГГЕР — ЗАМОРОЖЕНЫ",
              style="Head.TLabel").pack(anchor="w", padx=8, pady=(8, 2))
    ttk.Label(parent, text="замер group1: 0 ложных на 330 кадрах покоя, 4/4 клёва,\n"
              "медиана 176 мс, худшая 179 мс. Менять — только через новые замеры в Andy.",
              style="Dim.TLabel", justify="left").pack(anchor="w", padx=8)
    d, t = cfg["detector"], cfg["trigger"]
    rows = [("min_total", d["min_total"]), ("min_blob", d["min_blob"]),
            ("need_run (K)", t["need_run"]), ("min_shift (D)", t["min_shift"]),
            ("min_n (гейт якоря)", t["min_n"]), ("rearm_ms (взвод)", t.get("rearm_ms", 1200)),
            ("ref (база by)", t["ref"])]
    f = ttk.Frame(parent)
    f.pack(fill="x", padx=8, pady=6)
    for i, (name, val) in enumerate(rows):
        ttk.Label(f, text=name).grid(row=i, column=0, sticky="w", pady=1)
        ttk.Label(f, text=str(val), style="Head.TLabel").grid(
            row=i, column=1, sticky="e", padx=(16, 0))
    ttk.Label(parent, text="гейт min_n=0 — замер: нырок сжимает якорь до n=6..7,\n"
              "гейт 10+ ломает клёв (709..826 мс). Редактирование появится с act/.",
              style="Dim.TLabel", justify="left").pack(anchor="w", padx=8, pady=(4, 8))
