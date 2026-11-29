import tkinter as tk
from tkinter import ttk

from ui import busy
from ui import theme
from ui.tabs import columns, detector, hotkeys, hsv, screen, signal, ui_app
from ui.tokens import resize
from ui.widgets import scroll_area, topmost_ctl

TABS = [screen, detector, hsv, signal, hotkeys, ui_app, columns]


class Settings(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        theme.apply(self, self.ctx.cfg)
        self.title("Andy-8 — Настройки")
        self.geometry("470x740+330+30")
        self.commits = []
        self.top = tk.BooleanVar(value=True)
        tr = ttk.Frame(self)
        tr.pack(fill="x", padx=8, pady=(6, 0))
        topmost_ctl(tr, self, self.top, "это окно поверх всех").pack(
            side="left", expand=True, fill="x")
        foot = ttk.Frame(self)
        foot.pack(side="bottom", fill="x", padx=8, pady=8)
        ttk.Button(foot, text="Применить", style="Go.TButton", command=self.apply).pack(
            side="left", expand=True, fill="x", padx=(0, 4))
        ttk.Button(foot, text="Закрыть", style="Mini.TButton", command=self.close).pack(
            side="left", expand=True, fill="x", padx=(4, 0))
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        for mod in TABS:
            page = ttk.Frame(nb)
            nb.add(page, text=mod.TITLE)
            pad = ttk.Frame(scroll_area(page))
            pad.pack(fill="both", expand=True, padx=8, pady=6)
            try:
                c = mod.build(pad, self.ctx, self.commits)
                if c:
                    self.commits.append(c)
            except Exception as e:
                self.ctx.log("ui", "вкладка %s: %s" % (mod.TITLE, e), "err")
        busy.attach(self)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def apply(self):
        for c in self.commits:
            try:
                c()
            except Exception as e:
                self.ctx.log("ui", "применение: %s" % e, "err")
        resize(self.ctx.cfg)
        theme.apply(self.app, self.ctx.cfg)
        if hasattr(self.app, "hk_apply"):
            self.app.hk_apply()
        self.ctx.save()
        self.ctx.log("ui", "настройки применены и сохранены", "ok")

    def close(self):
        self.app.settings = None
        self.destroy()
