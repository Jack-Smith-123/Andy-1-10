"""OLIVER-SETTINGS v6: вкладки БОТ и ПРИЛОЖЕНИЕ, каждая с прокруткой."""
import tkinter as tk
from tkinter import ttk
from ui import themes
from ui.tabs_app import appearance
from ui.tabs_bot import act, capture, cast, params, ray

TABS = (params, capture, ray, cast, act, appearance)


class Settings(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app; self.ctx = app.ctx
        self.title("Oliver-1 — Настройки")
        self.geometry(self.ctx.cfg["windows"].get("settings", "480x560+430+60"))
        self.protocol("WM_DELETE_WINDOW", self.close)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        for mod in TABS:
            outer = ttk.Frame(nb)
            nb.add(outer, text=getattr(mod, "TITLE", mod.__name__))
            cv = tk.Canvas(outer, highlightthickness=0, bd=0)
            sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
            inner = ttk.Frame(cv)
            inner.bind("<Configure>", lambda e, c=cv: c.configure(scrollregion=c.bbox("all")))
            cv.create_window((0, 0), window=inner, anchor="nw")
            cv.configure(yscrollcommand=sb.set)
            cv.pack(side="left", fill="both", expand=True)
            sb.pack(side="right", fill="y")
            cv.bind_all("<MouseWheel>", lambda e, c=cv: c.yview_scroll(int(-e.delta / 120), "units"))
            mod.build(inner, app)
        themes.paint(self, self.ctx.cfg)

    def close(self):
        self.ctx.cfg["windows"]["settings"] = self.geometry()
        self.app.save_soon(); self.app.settings = None
        self.destroy()
