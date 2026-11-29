import time
import tkinter as tk
from tkinter import ttk

from ui import busy
from ui import theme
from ui.widgets import flow
from ui.widgets import text_area


class Logs(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        theme.apply(self, self.ctx.cfg)
        self.title("Andy-8 — Данные")
        self.geometry("860x600+360+40")
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=6, pady=6)
        ttk.Button(bar, text="Скопировать", style="MiniOn.TButton", command=self.copy).pack(side="left")
        ttk.Button(bar, text="Очистить", style="Mini.TButton", command=self.clear).pack(side="left", padx=4)
        self.status = ttk.Label(bar, text="", style="Dim.TLabel")
        self.status.pack(side="right")
        flow(bar)
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.views = {}
        self.add("Все")
        for rec in self.ctx.bus.history:
            self.add(rec["m"])
            line = self.line(rec)
            self.put(self.views["Все"], line, rec["l"])
            self.put(self.views[rec["m"]], line, rec["l"])
        busy.attach(self)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def add(self, name):
        if name in self.views:
            return
        frame = ttk.Frame(self.nb)
        self.nb.add(frame, text=name)
        self.views[name] = text_area(frame, self.ctx.cfg, "word", 20)

    def line(self, rec):
        return "%s  [%s] %s" % (time.strftime("%H:%M:%S", time.localtime(rec["t"])), rec["m"], rec["s"])

    def put(self, w, line, tag):
        w.insert("end", line + "\n", tag)
        if int(w.index("end-1c").split(".")[0]) > 6000:
            w.delete("1.0", "1200.0")
        w.see("end")

    def feed(self, records):
        for rec in records:
            self.add(rec["m"])
            line = self.line(rec)
            self.put(self.views["Все"], line, rec["l"])
            self.put(self.views[rec["m"]], line, rec["l"])
        self.status.configure(text="записей: %d" % len(self.ctx.bus.history))

    def current(self):
        try:
            name = self.nb.tab(self.nb.index(self.nb.select()), "text")
            return self.views.get(name), name
        except Exception:
            return None, None

    def copy(self):
        w, name = self.current()
        if w is None:
            return
        txt = w.get("1.0", "end-1c")
        w.tag_add("sel", "1.0", "end")
        w.focus_set()
        self.clipboard_clear()
        self.clipboard_append(txt)
        self.ctx.log("ui", "скопирована вкладка «%s»: %d символов" % (name, len(txt)), "ok")

    def clear(self):
        w, _ = self.current()
        if w is not None:
            w.delete("1.0", "end")

    def close(self):
        self.app.logs = None
        self.destroy()
