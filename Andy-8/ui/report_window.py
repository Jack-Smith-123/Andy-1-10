import os
import tkinter as tk
from tkinter import ttk
from app import config
from report import build as rb
from ui import theme
from ui.widgets import text_area, topmost_ctl


class Report(tk.Toplevel):
    def __init__(self, data):
        super().__init__(data)
        self.data = data
        self.ctx = data.ctx
        theme.apply(self, self.ctx.cfg)
        self.title("Andy-8 — Отчёт для нейросети")
        self.geometry("1000x700+150+30")
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=6, pady=6)
        ttk.Button(bar, text="Копировать", style="MiniOn.TButton",
                   command=self.copy).pack(side="left")
        ttk.Button(bar, text="Обновить", style="Mini.TButton",
                   command=self.refresh).pack(side="left", padx=4)
        ttk.Button(bar, text="В файл", style="Mini.TButton",
                   command=self.save).pack(side="left")
        self.info = ttk.Label(bar, text="", style="Dim.TLabel")
        self.info.pack(side="right")
        self.top = tk.BooleanVar(value=True)
        topmost_ctl(bar, self, self.top, "поверх всех").pack(side="left", padx=8)
        self.txt = text_area(self, self.ctx.cfg, "none", 30)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()

    def refresh(self):
        sel, mode = self.data.selected_groups()
        txt = rb.build(self.ctx.cfg, self.data.info, sel,
                       getattr(self.app_cap(), "mon", None), self.ctx.region, mode)
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", txt)
        self.txt.see("1.0")
        self.info.configure(text="наборов %d · %d символов" % (len(sel), len(txt)))

    def app_cap(self):
        return getattr(self.data.app, "cap", None)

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

    def close(self):
        self.data.report = None
        self.destroy()
