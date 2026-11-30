"""OLIVER-LOGS v2: журнал. Вкладки по модулям, слева «ВСЕ».
Новая вкладка красится сразу (themes.paint), а не ждёт общего apply.
СКОПИРОВАТЬ копирует открытую вкладку. Геометрия в cfg.windows.logs.
"""
import tkinter as tk
from tkinter import ttk

from ui import themes
from ui.tokens import P

LEVELS = {"info": "ink", "ok": "sage", "warn": "sand", "err": "clay", "dim": "muted"}


class Logs(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        self.title("Oliver-1 — Данные")
        self.geometry(self.ctx.cfg["windows"].get("logs", "640x420+430+60"))
        self.protocol("WM_DELETE_WINDOW", self.close)
        top = ttk.Frame(self)
        top.pack(fill="x", padx=6, pady=4)
        ttk.Button(top, text="СКОПИРОВАТЬ", command=self.copy).pack(side="left")
        ttk.Label(top, text="открытая вкладка → буфер обмена",
                  style="Dim.TLabel").pack(side="left", padx=8)
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.tabs = {}
        self._mk("ВСЕ")

    def _mk(self, name):
        pal = themes.tokens_of(self.app.cfg)
        f = ttk.Frame(self.nb)
        t = tk.Text(f, wrap="none", state="disabled", bd=0, highlightthickness=0,
                    bg=pal["deep"], fg=pal["ink"], insertbackground=pal["ink"],
                    selectbackground=pal["accent"], selectforeground=pal["deep"])
        sb = ttk.Scrollbar(f, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=sb.set)
        t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for lv, key in LEVELS.items():
            t.tag_configure(lv, foreground=pal[key])
        self.nb.add(f, text=name)
        self.tabs[name] = t
        themes.paint(f, self.app.cfg)
        return t

    def feed(self, recs):
        for tm, module, msg, level in recs:
            line = "%s  %-8s  %s\n" % (tm, module, msg)
            for name in ("ВСЕ", module):
                t = self.tabs.get(name) or self._mk(name)
                self._append(t, line, level)

    def _append(self, t, line, level):
        t.configure(state="normal")
        t.insert("end", line, level if level in LEVELS else "info")
        if int(t.index("end-1c").split(".")[0]) > 4000:
            t.delete("1.0", "500.0")
        t.see("end")
        t.configure(state="disabled")

    def copy(self):
        name = self.nb.tab(self.nb.select(), "text")
        self.clipboard_clear()
        self.clipboard_append(self.tabs[name].get("1.0", "end-1c"))
        self.ctx.log("ui", "журнал: вкладка «%s» скопирована" % name, "ok")

    def close(self):
        self.ctx.cfg["windows"]["logs"] = self.geometry()
        self.app.save_soon()
        self.app.logs = None
        self.destroy()
