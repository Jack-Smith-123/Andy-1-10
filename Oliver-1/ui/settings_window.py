"""OLIVER-SETTINGS v3: окно настроек из реестра вкладок (TITLE + build)."""
import tkinter as tk
from tkinter import ttk

from ui import themes
from ui.tabs_app import appearance
from ui.tabs_bot import act, capture, params

TABS = (params, capture, act, appearance)


class Settings(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Oliver-1 — Настройки")
        self.geometry(app.ctx.cfg["windows"].get("settings", "480x600+430+60"))
        self.protocol("WM_DELETE_WINDOW", self.close)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        for mod in TABS:
            f = ttk.Frame(nb)
            nb.add(f, text=mod.TITLE)
            mod.build(f, app)
        themes.apply(app, app.cfg)

    def close(self):
        self.app.ctx.cfg["windows"]["settings"] = self.geometry()
        self.app.save_soon()
        self.app.settings = None
        self.destroy()
