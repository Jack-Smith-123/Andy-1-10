import os
import tkinter as tk
from tkinter import ttk, filedialog
import numpy as np
from PIL import Image
from ui import theme
from ui.tokens import P, font
from ui.widgets import choice_row, num_row
from analysis import bars

COLS = ("кадр", "t", "поплX", "рыбаX", "заливX", "зонаL", "зонаR", "совп", "в_зоне")

class Bars(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        self.cfg = app.ctx.cfg
        theme.apply(self, self.cfg)
        self.title("Andy-8 — Полосы")
        self.geometry("880x640+320+40")
        self.folder = None
        self.res = None
        b = self.cfg.setdefault("bars", {})
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=6, pady=6)
        ttk.Button(bar, text="Папка", command=self.pick).pack(side="left", padx=2)
        ttk.Button(bar, text="Анализ", style="Go.TButton", command=self.run).pack(side="left", padx=2)
        ttk.Button(bar, text="CSV", command=self.csv).pack(side="left", padx=2)
        ttk.Button(bar, text="Копировать отчёт", command=self.copy).pack(side="left", padx=2)
        self.info = ttk.Label(bar, text="набор не выбран", style="Dim.TLabel")
        self.info.pack(side="left", padx=8)
        st = ttk.Frame(self)
        st.pack(fill="x", padx=6)
        self.v = {}
        for k, name, vals in (("band_a", "полоса A", ("green", "blue", "red", "orange", "white")),
                              ("band_b", "полоса B", ("blue", "green", "red", "orange", "white", "нет")),
                              ("marker", "маркер", ("white", "green", "blue", "red", "orange")),
                              ("fill", "заливка", ("blue", "green", "red", "orange", "white"))):
            self.v[k] = tk.StringVar(value=str(b.get(k, bars.DEF[k])))
            choice_row(st, name, self.v[k], vals, lw=10)
        self.n = {}
        for k, name, lo, hi in (("frac", "полоса, % ширины", 10, 90),
                                ("min_len", "мин. высота полосы", 2, 20),
                                ("gap", "зазор групп маркера", 1, 8),
                                ("align_tol", "допуск совпадения, px", 1, 60),
                                ("scan_first", "искать полосы в первых", 1, 300)):
            self.n[k] = tk.IntVar(value=int(b.get(k, bars.DEF[k])))
            num_row(st, self.cfg, name, self.n[k], lo, hi, length=90, lw=22)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        t1, t2, t3 = ttk.Frame(nb), ttk.Frame(nb), ttk.Frame(nb)
        nb.add(t1, text="Таблица")
        nb.add(t2, text="Отчёт")
        nb.add(t3, text="График")
        self.tv = ttk.Treeview(t1, columns=COLS, show="headings", height=18)
        sb = ttk.Scrollbar(t1, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tv.pack(side="left", fill="both", expand=True)
        for c in COLS:
            self.tv.heading(c, text=c)
            self.tv.column(c, width=76, anchor="center")
        self.txt = tk.Text(t2, bg=P["panel"], fg=P["fg"], bd=0, wrap="none",
                           font=font(self.cfg, -1, mono=True))
        self.txt.pack(fill="both", expand=True)
        self.cv = tk.Canvas(t3, bg=P["panel"], highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def commit(self):
        b = self.cfg.setdefault("bars", {})
        for k, var in self.v.items():
            b[k] = var.get()
        for k, var in self.n.items():
            b[k] = int(var.get())
        return b

    def pick(self):
        d = filedialog.askdirectory(initialdir=os.path.join(self.ctx.cfg and os.getcwd(), "shots"))
        if d:
            self.folder = d
            self.info.configure(text=os.path.basename(d))

    def run(self):
        if not self.folder:
            self.pick()
        if not self.folder:
            return
        p = self.commit()
        fs = sorted(f for f in os.listdir(self.folder) if f.lower().endswith(".png"))
        ims = [Image.open(os.path.join(self.folder, f)).convert("RGB") for f in fs]
        dt = None
        mp = os.path.join(self.folder, "meta.txt")
        if os.path.exists(mp):
            import re
            m = re.search(r"длительность=([\d.]+)", open(mp, encoding="utf-8").read())
            if m:
                dt = float(m.group(1)) / max(1, len(ims) - 1)
        self.ctx.log("bars", "анализ %d кадров из %s" % (len(ims), self.folder))
        self.res = bars.scan(ims, p, dt=dt,
                             progress=lambda i, n: self.info.configure(text="кадр %d/%d" % (i, n)))
        if not self.res:
            self.info.configure(text="ПОЛОСЫ НЕ НАЙДЕНЫ")
            self.ctx.log("bars", "полосы не найдены в первых %d кадрах" % p["scan_first"], "warn")
            return
        self.st = bars.stats(self.res, dt)
        self.fill()
        self.info.configure(text="%d кадров, маркеры %d" % (self.st["n"], self.st["good"]))
        self.ctx.log("bars", "готово: маркеров %d/%d" % (self.st["good"], self.st["n"]), "ok")

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        tol = int(self.res["q"]["align_tol"])
        for r in self.res["rows"]:
            al = "-" if r["bx"] is None or r["fx"] is None else (
                "да" if abs(r["bx"] - r["fx"]) <= tol else "НЕТ")
            iz = "-" if r["bx"] is None or r["zl"] is None else (
                "да" if r["zl"] <= r["bx"] <= r["zr"] else "НЕТ")
            self.tv.insert("", "end", values=(
                r["i"], "%.2f" % r["t"] if r["t"] else "-",
                "%.1f" % r["bx"] if r["bx"] is not None else "-",
                "%.1f" % r["fx"] if r["fx"] is not None else "-",
                "%.1f" % r["fillx"] if r["fillx"] is not None else "-",
                r["zl"], r["zr"], al, iz))
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", "\n".join(self.st["lines"]))
        self.plot()

    def plot(self):
        c = self.cv
        c.delete("all")
        w = max(c.winfo_width(), 600)
        h = max(c.winfo_height(), 240)
        rows = self.res["rows"]
        if not rows:
            return
        xmax = max(1, len(rows) - 1)
        fw = max(r["zr"] or 0 for r in rows) or 320
        def X(i):
            return 10 + (w - 20) * i / xmax
        def Y(v):
            return h - 10 - (h - 20) * (v or 0) / fw
        if self.st["zlo"] is not None:
            c.create_rectangle(X(0), Y(self.st["zlo"]), X(xmax), Y(self.st["zhi"]),
                               fill=P["sage_bg"], outline="")
        for key, col in (("bx", P["sage"]), ("fx", P["blue"]), ("fillx", P["sand"])):
            pts = [(X(i), Y(r[key])) for i, r in enumerate(rows) if r[key] is not None]
            if len(pts) > 1:
                c.create_line([v for p in pts for v in p], fill=col, width=2)
        c.create_text(12, 12, anchor="w", fill=P["sage"], text="поплавок")
        c.create_text(90, 12, anchor="w", fill=P["blue"], text="рыба")
        c.create_text(150, 12, anchor="w", fill=P["sand"], text="заливка")

    def csv(self):
        if not self.res:
            return
        out = os.path.join(os.getcwd(), "logs", "bars_%s.csv" % os.path.basename(self.folder))
        with open(out, "w", encoding="utf-8") as fh:
            fh.write("кадр,t,поплавокX,рыбаX,заливкаX,зонаL,зонаR\n")
            for r in self.res["rows"]:
                fh.write("%d,%s,%s,%s,%s,%s,%s\n" % (r["i"], r["t"], r["bx"], r["fx"],
                                                     r["fillx"], r["zl"], r["zr"]))
        self.ctx.log("bars", "csv: " + out, "ok")

    def copy(self):
        if not self.res:
            return
        txt = self.txt.get("1.0", "end-1c")
        self.clipboard_clear()
        self.clipboard_append(txt)
        self.ctx.log("bars", "отчёт скопирован: %d символов" % len(txt), "ok")

    def close(self):
        self.commit()
        self.app.bars = None
        self.destroy()
