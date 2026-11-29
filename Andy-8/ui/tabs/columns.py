"""Вкладка: какие колонки показывать в компактном режиме таблицы."""
import tkinter as tk
from tkinter import ttk
from ui.sets_table import ALL, DEFAULT
from ui.widgets import check_button

TITLE = "Колонки"


def build(parent, ctx, reg):
    cfg = ctx.cfg
    t = cfg.setdefault("table", {})
    cur = list(t.get("compact") or DEFAULT)
    ttk.Label(parent, text="КОЛОНКИ В КОМПАКТНОМ РЕЖИМЕ", style="Head.TLabel").pack(anchor="w", pady=(2, 3))
    ttk.Label(parent, text="галочка = показывать; снято = спрятано.\nполный режим всегда показывает все.",
              style="Dim.TLabel").pack(anchor="w", pady=(0, 6))
    v = {}
    for c in ALL:
        var = tk.BooleanVar(value=c in cur)
        check_button(parent, c, var).pack(anchor="w", pady=1)
        v[c] = var
    row = ttk.Frame(parent)
    row.pack(fill="x", pady=(8, 2))
    ttk.Button(row, text="все", style="Mini.TButton",
               command=lambda: [x.set(True) for x in v.values()]).pack(side="left", padx=2)
    ttk.Button(row, text="по умолчанию", style="Mini.TButton",
               command=lambda: [x.set(c in DEFAULT) for c, x in v.items()]).pack(side="left", padx=2)
    def commit():
        t["compact"] = [c for c in ALL if v[c].get()] or list(DEFAULT)
        app = getattr(ctx, "app", None)
        for w in (getattr(app, "data", None),):
            if w is not None and hasattr(w, "refresh_cols"):
                w.refresh_cols()
    return commit
