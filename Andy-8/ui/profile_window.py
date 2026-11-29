import os
import tkinter as tk
from tkinter import ttk
from app import config, profile as pf
from ui import busy
from ui import theme
from ui.widgets import flow
from ui.tokens import P, font
from ui.widgets import check_button


class Profile(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        self.cfg = app.ctx.cfg
        theme.apply(self, self.cfg)
        self.title("Andy-8 — Профиль для бота")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry("%dx%d+220+30" % (min(840, sw - 60), min(660, sh - 90)))
        self.minsize(min(600, sw - 60), min(400, sh - 90))
        self.secs, self.vars = {}, {}
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        t1, t2 = ttk.Frame(nb), ttk.Frame(nb)
        nb.add(t1, text="Экспорт — собрать для бота")
        nb.add(t2, text="Приём — вставить и применить")
        b1 = ttk.Frame(t1)
        b1.pack(fill="x", pady=(4, 2))
        ttk.Button(b1, text="Собрать", style="Go.TButton", command=self.build).pack(side="left")
        ttk.Button(b1, text="Копировать", style="MiniOn.TButton",
                   command=lambda: self.copy(self.out)).pack(side="left")
        ttk.Button(b1, text="В файл", style="Mini.TButton", command=self.save).pack(side="left")
        self.einfo = ttk.Label(b1, text="", style="Dim.TLabel")
        self.einfo.pack(side="left")
        flow(b1)
        self.out = self._text(t1)
        b2 = ttk.Frame(t2)
        b2.pack(fill="x", pady=(4, 2))
        ttk.Button(b2, text="Вставить из буфера", style="Mini.TButton", command=self.paste).pack(side="left")
        ttk.Button(b2, text="Разобрать", style="Go.TButton", command=self.parse).pack(side="left")
        ttk.Button(b2, text="Применить", style="MiniOn.TButton", command=self.apply).pack(side="left")
        self.iinfo = ttk.Label(b2, text="", style="Dim.TLabel")
        self.iinfo.pack(side="left")
        flow(b2)
        self.pick = ttk.Frame(t2)
        self.pick.pack(fill="x")
        self.inp = self._text(t2)
        busy.attach(self)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.build()

    def _text(self, parent):
        box = ttk.Frame(parent)
        box.pack(fill="both", expand=True, pady=(2, 4))
        t = tk.Text(box, bg=P["panel"], fg=P["fg"], bd=0, wrap="none",
                    insertbackground=P["blue"], font=font(self.cfg, -1, mono=True))
        sb = ttk.Scrollbar(box, orient="vertical", style="Andy.Vertical.TScrollbar", command=t.yview)
        t.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True)
        return t

    def groups(self):
        d = getattr(self.app, "data", None)
        if d is None:
            return []
        try:
            return d.selected_groups()[0]
        except Exception:
            return []

    def build(self):
        gs = self.groups()
        m = pf.measure_of(gs) if gs else None
        txt = busy.call(self, "профиль: сборка", lambda: pf.dump(self.cfg, measure=m))
        self.out.delete("1.0", "end")
        self.out.insert("1.0", txt)
        self.einfo.configure(text="%d символов · наборов в замере %d"
                             % (len(txt), len(gs)))

    def copy(self, widget):
        t = widget.get("1.0", "end-1c")
        self.clipboard_clear()
        self.clipboard_append(t)
        self.ctx.log("profile", "скопировано %d символов" % len(t), "ok")

    def save(self):
        path = os.path.join(config.ROOT, "logs", "profile.txt")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.out.get("1.0", "end-1c"))
        self.ctx.log("profile", "сохранено: " + path, "ok")

    def paste(self):
        try:
            t = self.clipboard_get()
        except Exception:
            self.ctx.log("profile", "буфер пуст", "warn")
            return
        self.inp.delete("1.0", "end")
        self.inp.insert("1.0", t)
        self.parse()

    def parse(self):
        self.secs, errs = pf.parse(self.inp.get("1.0", "end-1c"))
        for w in self.pick.winfo_children():
            w.destroy()
        self.vars = {}
        ttk.Label(self.pick, text="применить секции:", style="Dim.TLabel").pack(side="left")
        for name in sorted(self.secs):
            on = name in pf.APPLY
            var = tk.BooleanVar(value=on)
            check_button(self.pick, name, var).pack(side="left")
            self.vars[name] = var
        flow(self.pick)
        self.iinfo.configure(text="секций %d · ошибок %d" % (len(self.secs), len(errs)))
        if errs:
            self.ctx.log("profile", "; ".join(errs[:3]), "warn")
        self.inp.insert("end", "\n")

    def apply(self):
        if not self.secs:
            self.parse()
        if not self.secs:
            self.ctx.log("profile", "нечего применять", "warn")
            return
        want = [n for n, v in self.vars.items() if v.get()]
        log = pf.apply(self.cfg, self.secs, want)
        self.ctx.save()
        for line in log:
            self.ctx.log("profile", line, "ok")
        self.ctx.log("profile", "применено секций %d, конфиг сохранён" % len(want), "ok")
        self.iinfo.configure(text="применено: %s" % (", ".join(want) or "ничего"))

    def close(self):
        self.app.prof = None
        self.destroy()
