import os
import tkinter as tk
from tkinter import ttk
from app import config
from report import build as rb
from ui import busy
from ui import theme
from ui.widgets import flow
from ui.widgets import check_button, text_area, topmost_ctl

FLAGS = (("frames", "кадры"), ("maps", "карта окна"), ("meta", "meta"),
         ("geom", "геометрия"), ("hsv", "HSV"), ("rgb", "RGB"), ("pal", "палитра"))
DEF = {"frames": True, "maps": False, "meta": True, "geom": True,
       "hsv": True, "rgb": True, "pal": False, "color_frames": 6, "pal_min": 0.5}


class Report(tk.Toplevel):
    def __init__(self, data):
        super().__init__(data)
        self.data = data
        self.ctx = data.ctx
        theme.apply(self, self.ctx.cfg)
        self.title("Andy-8 — Отчёт для нейросети")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry("%dx%d+180+24" % (min(940, sw - 220), min(660, sh - 90)))
        self.rc = self.ctx.cfg.setdefault("report", {})
        for k, v in DEF.items():
            self.rc.setdefault(k, v)
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=6, pady=(6, 2))
        ttk.Button(bar, text="Копировать", style="MiniOn.TButton", command=self.copy).pack(side="left")
        ttk.Button(bar, text="Обновить", style="Mini.TButton", command=self.refresh).pack(side="left", padx=4)
        ttk.Button(bar, text="В файл", style="Mini.TButton", command=self.save).pack(side="left")
        ttk.Button(bar, text="Профиль для бота", style="Cls.TButton",
                   command=self.to_profile).pack(side="left")
        self.top = tk.BooleanVar(value=False)
        topmost_ctl(bar, self, self.top, "поверх всех").pack(side="left", padx=8)
        self.info = ttk.Label(bar, text="", style="Dim.TLabel")
        self.info.pack(side="right")
        flow(bar)
        fl = ttk.Frame(self)
        fl.pack(fill="x", padx=6, pady=(0, 4))
        ttk.Label(fl, text="в отчёт:", style="Dim.TLabel").pack(side="left", padx=(0, 4))
        self.v = {}
        for k, t in FLAGS:
            var = tk.BooleanVar(value=bool(self.rc.get(k, DEF[k])))
            check_button(fl, t, var).pack(side="left", padx=2)
            var.trace_add("write", lambda *a, kk=k: self.flag(kk))
            self.v[k] = var
        flow(fl)
        self.txt = text_area(self, self.ctx.cfg, "none", 28)
        busy.attach(self)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()

    def flag(self, k):
        self.rc[k] = bool(self.v[k].get())
        self.ctx.save()
        self.refresh()

    def refresh(self):
        sel, mode = self.data.selected_groups()
        _mon = getattr(getattr(self.data.app, "cap", None), "mon", None)
        txt = busy.call(self, "отчёт: сборка",
                        lambda: rb.build(self.ctx.cfg, self.data.info, sel, _mon,
                                         self.ctx.region, mode))
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", txt)
        self.txt.see("1.0")
        self.info.configure(text="наборов %d · %d символов" % (len(sel), len(txt)))

    def copy(self):
        txt = self.txt.get("1.0", "end-1c")
        self.txt.tag_add("sel", "1.0", "end")
        self.txt.focus_set()
        self.clipboard_clear()
        self.clipboard_append(txt)
        self.ctx.log("report", "отчёт скопирован: %d символов" % len(txt), "ok")

    def save(self):
        path = os.path.join(config.ROOT, "report.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.txt.get("1.0", "end-1c"))
        self.ctx.log("report", "сохранено: " + path, "ok")

    def to_profile(self):
        if hasattr(self.data.app, "open_profile"):
            self.data.app.open_profile()

    def close(self):
        self.data.report = None
        self.destroy()
