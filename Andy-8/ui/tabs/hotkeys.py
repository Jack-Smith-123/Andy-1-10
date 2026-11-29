import tkinter as tk
from tkinter import ttk
from ui.widgets import check_button
from ui.widgets import choice_row

TITLE = "Клавиши"
KEYS = ["F%d" % i for i in range(1, 13)]


def build(parent, ctx, reg):
    cfg = ctx.cfg
    h = cfg.setdefault("hotkeys", {"on": True, "toggle": "F1", "record": "F2"})
    ttk.Label(parent, text="ГЛОБАЛЬНЫЕ КЛАВИШИ", style="Head.TLabel").pack(
        anchor="w", pady=(2, 3))
    ttk.Label(parent, text="работают, когда активно окно игры",
              style="Dim.TLabel").pack(anchor="w")
    on = tk.BooleanVar(value=bool(h.get("on", True)))
    check_button(parent, "включить", on).pack(anchor="w", pady=(4, 6))
    tg = tk.StringVar(value=h.get("toggle", "F1"))
    rc = tk.StringVar(value=h.get("record", "F2"))
    mk = tk.StringVar(value=h.get("mark", "F3"))
    choice_row(parent, "старт / стоп", tg, KEYS)
    choice_row(parent, "запись", rc, KEYS)
    choice_row(parent, "акцент (зажать)", mk, KEYS)
    ttk.Label(parent, text="клавиши перехватываются во всей системе,\n"
                           "пока Andy запущен · применить = сразу",
              style="Dim.TLabel").pack(anchor="w", pady=(8, 0))

    def commit():
        h["on"] = bool(on.get())
        h["toggle"] = tg.get()
        h["record"] = rc.get()
        h["mark"] = mk.get()
    return commit
