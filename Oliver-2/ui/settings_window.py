"""OLIVER-SETTINGS v8: вкладки БОТ и ПРИЛОЖЕНИЕ, прокрутка колесом (X11 Button-4/5).
После сборки каждой вкладки ui/widgets.enhance добавляет всем ползункам колесо
и числовое поле справа (единая выровненная колонка). Прокрутка ловится на этом
окне и ищет canvas под курсором — превью и другие окна не затрагивает.
"""
import tkinter as tk
from tkinter import ttk
from ui import themes, widgets
from ui.tabs_app import appearance
from ui.tabs_bot import act, capture, cast, params, ray, colors
from ui.tokens import P
TABS = (params, capture, ray, cast, act, appearance, colors)
APP_MODS = (appearance,)  # NESTED-TABS v9
class Settings(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app; self.ctx = app.ctx
        self.title("Oliver-2 — Настройки")
        self.geometry(self.ctx.cfg["windows"].get("settings", "480x560+430+60"))
        self.protocol("WM_DELETE_WINDOW", self.close)
        widgets.style(self)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        self._cvs = []
        subs = {}  # NESTED-TABS v9
        fish_nb = None  # BOT-SECTIONS v10
        for mod in TABS:
            gname = "ПРИЛОЖЕНИЕ" if mod in APP_MODS else "БОТ"
            if gname not in subs:
                gf = ttk.Frame(nb)
                nb.add(gf, text=gname)
                subs[gname] = ttk.Notebook(gf)
                subs[gname].pack(fill="both", expand=True, padx=2, pady=2)
            target = subs[gname]
            if gname == "БОТ":  # BOT-SECTIONS v10
                if fish_nb is None:
                    ff = ttk.Frame(target); target.add(ff, text="Рыбалка")
                    fish_nb = ttk.Notebook(ff)
                    fish_nb.pack(fill="both", expand=True, padx=2, pady=2)
                    mf = ttk.Frame(target); target.add(mf, text="Карта")
                    ttk.Label(mf, text="КАРТА — в разработке", style="Head.TLabel").pack(anchor="w", padx=10, pady=(12, 4))
                    ttk.Label(mf, text="Точки, маршруты, перемещение.", style="Dim.TLabel").pack(anchor="w", padx=10)
                    bf = ttk.Frame(target); target.add(bf, text="Бой")
                    ttk.Label(bf, text="БОЙ — в разработке", style="Head.TLabel").pack(anchor="w", padx=10, pady=(12, 4))
                    ttk.Label(bf, text="Настройки боя появятся позже.", style="Dim.TLabel").pack(anchor="w", padx=10)
                target = fish_nb
            outer = ttk.Frame(target)
            target.add(outer, text=getattr(mod, "TITLE", mod.__name__))
            cv = tk.Canvas(outer, highlightthickness=0, bd=0, bg=P["bg"])
            sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
            inner = ttk.Frame(cv)
            win = cv.create_window((0, 0), window=inner, anchor="nw")
            inner.bind("<Configure>", lambda e, c=cv: c.configure(scrollregion=c.bbox("all")))
            cv.bind("<Configure>", lambda e, c=cv, w=win: c.itemconfigure(w, width=e.width))
            cv.configure(yscrollcommand=sb.set)
            cv.pack(side="left", fill="both", expand=True)
            sb.pack(side="right", fill="y")
            mod.build(inner, app)
            widgets.enhance(inner, app)
            self._cvs.append(cv)
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind(seq, self._wheel)
        themes.paint(self, self.ctx.cfg)
    def _wheel(self, e):
        w = e.widget
        while w is not None and w is not self:
            if isinstance(w, tk.Canvas) and w in self._cvs:
                step = -1 if (getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0) else 1
                w.yview_scroll(step, "units")
                return "break"
            w = getattr(w, "master", None)
        return None
    def close(self):
        self.ctx.cfg["windows"]["settings"] = self.geometry()
        self.app.save_soon(); self.app.settings = None
        self.destroy()
