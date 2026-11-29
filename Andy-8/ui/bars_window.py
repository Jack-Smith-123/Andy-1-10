import os
import tkinter as tk
from tkinter import ttk, filedialog
import numpy as np
from PIL import Image
from app import config
from ui import busy
from ui import theme
from ui.widgets import flow
from ui.tokens import P, font
from ui.widgets import choice_row, num_row, scroll_pane, style_extras, style_compact, check_button
from vision import bar as vbar
from analysis import bars, timing

COLS = ("кадр", "t", "поплX", "рыбаX", "заливX", "зонаL", "зонаR", "совп", "в_зоне")
SEL = (("band_a", "полоса A", ("green", "blue", "red", "orange", "white")),
       ("band_b", "полоса B", ("blue", "green", "red", "orange", "white", "нет")),
       ("marker", "маркер", ("white", "green", "blue", "red", "orange")),
       ("fill", "заливка", ("blue", "green", "red", "orange", "white")),
       ("fill_side", "край заливки", ("left", "right")))
NUM = (("frac", "полоса, % ширины кадра", 5, 90),
       ("min_len", "мин. высота полосы, px", 2, 20),
       ("cols_frac", "зона, % высоты полосы", 5, 90),
       ("gap", "зазор групп маркера, px", 1, 8),
       ("align_tol", "допуск совпадения, px", 1, 60),
       ("scan_first", "искать полосы в первых", 1, 300),
       ("fill_bright", "заливка: яркость от", 20, 240),
       ("fill_margin", "заливка: перевес канала", 5, 120))

class Bars(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        self.cfg = app.ctx.cfg
        theme.apply(self, self.cfg)
        style_extras(self)
        style_compact(self, self.cfg)
        self.title("Andy-8 — Полосы")
        self.update_idletasks()
        _sw, _sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry("%dx%d+200+16" % (min(1060, _sw - 40), min(740, _sh - 64)))
        self.minsize(min(880, _sw - 40), min(500, _sh - 64))
        self.folder = None
        self.res = None
        self.st = None
        self.ims = []
        self._ph = None
        self._job = None
        b = self.cfg.setdefault("bars", {})
        top = ttk.Frame(self)
        top.pack(fill="x", padx=8, pady=6)
        ttk.Button(top, text="Папка", command=self.pick).pack(side="left", padx=2)
        ttk.Button(top, text="Анализ", style="Go.TButton", command=self.run).pack(side="left", padx=2)
        ttk.Button(top, text="Подобрать заливку", style="Cls.TButton", command=self.tune).pack(side="left", padx=2)
        ttk.Button(top, text="Сброс", style="Cls.TButton", command=self.reset).pack(side="left", padx=2)
        ttk.Button(top, text="CSV", command=self.csv).pack(side="left", padx=2)
        ttk.Button(top, text="Копировать отчёт", command=self.copy).pack(side="left", padx=2)
        self.info = ttk.Label(top, text="набор не выбран", style="Dim.TLabel")
        self.info.pack(side="left", padx=10)
        flow(top)
        pan = ttk.Frame(self)
        pan.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        left = ttk.Frame(pan, width=310)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        ctl, lcv, attach = scroll_pane(left)
        ttk.Label(ctl, text="ЦВЕТА И РОЛИ", style="Head.TLabel").pack(anchor="w", pady=(2, 4))
        self.v = {}
        for k, name, vals in SEL:
            self.v[k] = tk.StringVar(value=str(b.get(k, bars.DEF[k])))
            choice_row(ctl, name, self.v[k], vals, lw=13)
            self.v[k].trace_add("write", lambda *a: self.touch())
        ttk.Label(ctl, text="ПОРОГИ", style="Head.TLabel").pack(anchor="w", pady=(10, 2))
        self.n = {}
        for k, name, lo, hi in NUM:
            ttk.Label(ctl, text=name, style="Dim.TLabel").pack(anchor="w", pady=(4, 0))
            self.n[k] = tk.IntVar(value=int(b.get(k, bars.DEF[k])))
            num_row(ctl, self.cfg, name, self.n[k], lo, hi, length=170, lw=0)
            self.n[k].trace_add("write", lambda *a: self.touch())
        ttk.Label(ctl, text="КАДР И НАКЛАДКИ", style="Head.TLabel").pack(anchor="w", pady=(10, 2))
        self.zoom = tk.IntVar(value=150)
        ttk.Label(ctl, text="масштаб, %", style="Dim.TLabel").pack(anchor="w")
        num_row(ctl, self.cfg, "", self.zoom, 50, 300, length=170, lw=0)
        self.zoom.trace_add("write", lambda *a: self.draw_frame())
        self.fno = tk.IntVar(value=0)
        ttk.Label(ctl, text="номер кадра", style="Dim.TLabel").pack(anchor="w")
        num_row(ctl, self.cfg, "", self.fno, 0, 2000, length=170, lw=0)
        self.fno.trace_add("write", lambda *a: self.draw_frame())
        st = ttk.Frame(ctl)
        st.pack(fill="x", pady=2)
        ttk.Button(st, text="◀", style="Mini.TButton", width=4, command=lambda: self.step(-1)).pack(side="left", padx=1)
        ttk.Button(st, text="▶", style="Mini.TButton", width=4, command=lambda: self.step(1)).pack(side="left", padx=1)
        self.ov = {}
        for k, t in (("bands", "полосы"), ("zone", "зона"), ("marks", "маркеры"), ("fill", "заливка")):
            self.ov[k] = tk.BooleanVar(value=True)
            check_button(ctl, t, self.ov[k]).pack(anchor="w", pady=1)
            self.ov[k].trace_add("write", lambda *a: self.draw_frame())
        attach(ctl)
        right = ttk.Frame(pan)
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))
        nb = ttk.Notebook(right)
        nb.pack(fill="both", expand=True)
        t1, t2, t3, t4 = (ttk.Frame(nb) for _ in range(4))
        nb.add(t1, text="Таблица")
        nb.add(t2, text="Отчёт")
        nb.add(t3, text="График")
        nb.add(t4, text="Кадр")
        self.tv = ttk.Treeview(t1, columns=COLS, show="headings", height=18)
        sb = ttk.Scrollbar(t1, orient="vertical", style="Andy.Vertical.TScrollbar", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tv.pack(side="left", fill="both", expand=True)
        for c in COLS:
            self.tv.heading(c, text=c)
            self.tv.column(c, width=74, anchor="center", stretch=True)
        self.txt = tk.Text(t2, bg=P["panel"], fg=P["fg"], bd=0, wrap="none",
                             font=font(self.cfg, -1, mono=True))
        tsb = ttk.Scrollbar(t2, orient="vertical", style="Andy.Vertical.TScrollbar", command=self.txt.yview)
        self.txt.configure(yscrollcommand=tsb.set)
        tsb.pack(side="right", fill="y")
        self.txt.pack(side="left", fill="both", expand=True)
        self.cv = tk.Canvas(t3, bg=P["panel"], highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.cv.bind("<Configure>", lambda e: self.plot())
        self.fcv = tk.Canvas(t4, bg=P["bg"], highlightthickness=0)
        fsb = ttk.Scrollbar(t4, orient="vertical", style="Andy.Vertical.TScrollbar", command=self.fcv.yview)
        self.fcv.configure(yscrollcommand=fsb.set)
        fsb.pack(side="right", fill="y")
        self.fcv.pack(side="left", fill="both", expand=True)
        busy.attach(self)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.draw_frame()

    def commit(self):
        b = self.cfg.setdefault("bars", {})
        for k, var in self.v.items():
            b[k] = var.get()
        for k, var in self.n.items():
            b[k] = int(var.get())
        return b

    def touch(self):
        self.draw_frame()
        if self._job:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
        if self.folder and self.ims:
            self._job = self.after(420, self.run)

    def step(self, d):
        self.fno.set(max(0, min(max(0, len(self.ims) - 1), int(self.fno.get()) + d)))

    def reset(self):
        for k, var in self.v.items():
            var.set(str(bars.DEF[k]))
        for k, var in self.n.items():
            var.set(int(bars.DEF[k]))
        self.zoom.set(150)
        self.ctx.log("bars", "настройки полос сброшены к умолчаниям", "warn")
        self.touch()

    def pick(self):
        d = filedialog.askdirectory(initialdir=os.path.join(config.ROOT, "shots"))
        if not d:
            return
        self.folder = d
        fs = sorted(f for f in os.listdir(d) if f.lower().endswith(".png"))
        self.ims = [Image.open(os.path.join(d, f)).convert("RGB") for f in fs]
        self.fno.set(0)
        self.info.configure(text="%s · %d кадров" % (os.path.basename(d), len(self.ims)))
        self.run()

    def run(self):
        self._job = None
        if not self.folder:
            self.pick()
        if not self.folder or not self.ims:
            return
        p = self.commit()
        dt = None
        mp = os.path.join(self.folder, "meta.txt")
        if os.path.exists(mp):
            import re
            m = re.search(r"длительность=([\d.]+)", open(mp, encoding="utf-8").read())
            if m:
                dt = float(m.group(1)) / max(1, len(self.ims) - 1)
        times, acc, tsrc = timing.read(self.folder, len(self.ims))
        self.res = busy.call(self, "полосы: разбор кадров",
                             lambda: bars.scan(self.ims, p, times=times, acc=acc))
        if self.res:
            self.res['tsrc'] = tsrc
        if not self.res:
            self.info.configure(text="ПОЛОСЫ НЕ НАЙДЕНЫ")
            self.ctx.log("bars", "полосы не найдены — снизь порог полосы", "warn")
            self.draw_frame()
            return
        self.st = bars.stats(self.res, dt)
        self.fill()
        self.info.configure(text="%d кадров · маркеры %d" % (self.st["n"], self.st["good"]))
        self.draw_frame()

    def tune(self):
        if not self.res:
            self.ctx.log("bars", "сначала Анализ", "warn")
            return
        _q = bars.params(self.commit())
        best = busy.call(self, "подбор заливки",
                         lambda: bars.tune_fill(self.ims, self.res, _q))
        if not best:
            self.ctx.log("bars", "подбор не удался: нет полосы B", "warn")
            return
        score, bright, n = best
        self.n["fill_bright"].set(int(bright))
        self.ctx.log("bars", "заливка: яркость от %d (разброс края %.1f px по %d кадрам)"
                     % (bright, score, n), "ok")
        self.run()

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        tol = int(self.res["q"]["align_tol"])
        for r in self.res["rows"]:
            al = "-" if r["bx"] is None or r["fx"] is None else (
                "да" if abs(r["bx"] - r["fx"]) <= tol else "НЕТ")
            iz = "-" if r["bx"] is None or r["zl"] is None else (
                "да" if r["zl"] <= r["bx"] <= r["zr"] else "НЕТ")
            self.tv.insert("", "end", values=(r["i"],
                "%.2f" % r["t"] if r["t"] else "-",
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
        if not self.res or not self.st:
            return
        w = max(c.winfo_width(), 400)
        h = max(c.winfo_height(), 200)
        rows = self.res["rows"]
        if not rows:
            return
        xmax = max(1, len(rows) - 1)
        fw = max([r["zr"] or 0 for r in rows] + [r["fx"] or 0 for r in rows]) or 320
        X = lambda i: 10 + (w - 20) * i / xmax
        Y = lambda v: h - 14 - (h - 34) * (v or 0) / fw
        if self.st["zlo"] is not None and self.st["zhi"] is not None:
            c.create_rectangle(X(0), Y(self.st["zlo"]), X(xmax), Y(self.st["zhi"]),
                               fill=P["sage_bg"], outline="")
        for key, col, dash in (("bx", P["sage"], None), ("fx", P["blue"], (5, 3)), ("fillx", P["sand"], (2, 2))):
            pts = [(X(i), Y(r[key])) for i, r in enumerate(rows) if r[key] is not None]
            if len(pts) > 1:
                c.create_line([v for p in pts for v in p], fill=col, width=2, dash=dash)
        for x, col, t in ((12, P["sage"], "поплавок"), (110, P["blue"], "рыба"), (190, P["sand"], "заливка")):
            c.create_text(x, 12, anchor="w", fill=col, text=t, font=font(self.cfg, -2))

    def draw_frame(self):
        c = self.fcv
        c.delete("all")
        if not self.ims:
            c.create_text(14, 14, anchor="w", fill=P["muted"], text="выбери папку с кадрами",
                          font=font(self.cfg, 0))
            return
        i = max(0, min(len(self.ims) - 1, int(self.fno.get())))
        im = self.ims[i]
        s = max(50, int(self.zoom.get())) / 100.0
        w, h = max(1, int(im.width * s)), max(1, int(im.height * s))
        try:
            from PIL import ImageTk
            self._ph = ImageTk.PhotoImage(im.resize((w, h), Image.NEAREST))
            c.create_image(0, 0, anchor="nw", image=self._ph)
        except Exception:
            self._ph = None
        q = bars.params(self.commit())
        arr = np.asarray(im)
        b = bars.bands_of(arr, q)
        if self.ov["bands"].get():
            for key, col in (("band_a", P["sage"]), ("band_b", P["blue"])):
                bb = b.get(key)
                if bb:
                    c.create_rectangle(0, bb[0] * s, w, bb[1] * s, outline=col, width=2)
        if b.get("band_a"):
            ya = b["band_a"]
            sub = arr[ya[0]:ya[1]]
            if self.ov["zone"].get():
                ext = vbar.cols_extent(vbar.mask(sub, vbar.PRESETS[q["band_a"]]),
                                       frac=int(q["cols_frac"]) / 100.0)
                if ext:
                    c.create_rectangle(ext[0] * s, ya[0] * s, ext[1] * s, ya[1] * s,
                                       outline=P["moss"], width=2)
            if self.ov["marks"].get():
                mk = vbar.marker(vbar.mask(sub, vbar.PRESETS[q["marker"]]), gap=int(q["gap"]))
                if mk:
                    c.create_line(mk["x"] * s, 0, mk["x"] * s, h, fill=P["sage"], width=2)
        if b.get("band_b"):
            yb = b["band_b"]
            sub = arr[yb[0]:yb[1]]
            if self.ov["marks"].get():
                mk = vbar.marker(vbar.mask(sub, vbar.PRESETS[q["marker"]]), gap=int(q["gap"]))
                if mk:
                    c.create_line(mk["x"] * s, 0, mk["x"] * s, h, fill=P["blue"], width=2, dash=(5, 3))
            if self.ov["fill"].get():
                rule = dict(vbar.PRESETS[q["fill"]], bright_min=int(q["fill_bright"]),
                            dom_margin=int(q["fill_margin"]))
                fl = vbar.fill(vbar.mask(sub, rule), side=q["fill_side"])
                if fl["len"]:
                    c.create_line(fl["x"] * s, 0, fl["x"] * s, h, fill=P["sand"], width=2, dash=(2, 2))
        c.create_text(6, h + 14, anchor="w", fill=P["muted"], font=font(self.cfg, -2),
                      text="кадр %d   зелёное: полоса A и зона   синее: полоса B и рыба   песочное: край заливки" % i)
        c.configure(scrollregion=(0, 0, max(w, 420), h + 30))

    def csv(self):
        if not self.res:
            return
        out = os.path.join(config.ROOT, "logs", "bars_%s.csv" % os.path.basename(self.folder))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write("кадр,t,поплавокX,рыбаX,заливкаX,зонаL,зонаR\n")
            for r in self.res["rows"]:
                fh.write("%d,%s,%s,%s,%s,%s,%s\n" % (r["i"], r["t"], r["bx"], r["fx"],
                                                     r["fillx"], r["zl"], r["zr"]))
        self.ctx.log("bars", "csv: " + out, "ok")

    def copy(self):
        if not self.st:
            return
        txt = self.txt.get("1.0", "end-1c")
        self.clipboard_clear()
        self.clipboard_append(txt)
        self.ctx.log("bars", "отчёт скопирован: %d символов" % len(txt), "ok")

    def close(self):
        self.commit()
        if self._job:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
        self.app.bars = None
        self.destroy()
