import os
import tkinter as tk
from tkinter import ttk, filedialog
import numpy as np
from PIL import Image
from app import config
from data.helpers import klass
from ui import busy
from ui import theme
from ui.widgets import flow
from ui.tokens import P, font
from ui.widgets import check_button, choice_row, num_row, scroll_pane, style_extras
from vision import engine, hsvstat as hs


class Hsv(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        self.cfg = app.ctx.cfg
        theme.apply(self, self.cfg)
        style_extras(self)
        self.title("Andy-8 — HSV замер")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry("%dx%d+200+20" % (min(1000, sw - 60), min(700, sh - 80)))
        self.minsize(min(860, sw - 60), min(500, sh - 80))
        self.folder = None
        self.ms = []
        self.groups = {}
        self._ph = None
        self.cfg.setdefault("hsv", {})
        top = ttk.Frame(self)
        top.pack(fill="x", padx=8, pady=6)
        ttk.Button(top, text="Папка", command=self.pick).pack(side="left", padx=2)
        ttk.Button(top, text="Замерить", style="Go.TButton", command=self.run).pack(side="left", padx=2)
        ttk.Button(top, text="Записать в цель", style="Cls.TButton", command=self.to_target).pack(side="left", padx=2)
        ttk.Button(top, text="Профиль", command=self.save_profile).pack(side="left", padx=2)
        ttk.Button(top, text="Копировать", command=self.copy).pack(side="left", padx=2)
        self.info = ttk.Label(top, text="источник: текущий кадр", style="Dim.TLabel")
        self.info.pack(side="left", padx=10)
        flow(top)
        pan = ttk.Frame(self)
        pan.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        left = ttk.Frame(pan, width=300)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        ctl, lcv, attach = scroll_pane(left)
        ttk.Label(ctl, text="ОБЛАСТЬ И ФИЛЬТР", style="Head.TLabel").pack(anchor="w", pady=(2, 4))
        self.v = {}
        for k, name, vals in (("region", "область", hs.REGIONS),
                              ("filt", "фильтр", hs.FILTERS),
                              ("target", "цель детектора", ("red", "white"))):
            self.v[k] = tk.StringVar(value=vals[0])
            choice_row(ctl, name, self.v[k], vals, lw=13)
            self.v[k].trace_add("write", lambda *a: self.draw())
        ttk.Label(ctl, text="СВОЙ ПРЯМОУГОЛЬНИК", style="Head.TLabel").pack(anchor="w", pady=(10, 2))
        self.n = {}
        for k, name, lo, hi, d in (("x", "X", 0, 4000, 0), ("y", "Y", 0, 3000, 0),
                                   ("w", "ширина", 1, 1920, 120), ("h", "высота", 1, 1080, 90),
                                   ("step", "шаг кадров", 1, 60, 1)):
            ttk.Label(ctl, text=name, style="Dim.TLabel").pack(anchor="w", pady=(3, 0))
            self.n[k] = tk.IntVar(value=d)
            num_row(ctl, self.cfg, name, self.n[k], lo, hi, length=160, lw=0)
            self.n[k].trace_add("write", lambda *a: self.draw())
        self.byclass = tk.BooleanVar(value=True)
        check_button(ctl, "группировать по классу", self.byclass).pack(anchor="w", pady=(8, 2))
        ttk.Label(ctl, text="ПРОФИЛИ", style="Head.TLabel").pack(anchor="w", pady=(10, 2))
        self.pname = tk.StringVar(value="water_day")
        e = tk.Entry(ctl, textvariable=self.pname, bg=P["surf"], fg=P["fg"],
                     relief="flat", insertbackground=P["blue"],
                     font=font(self.cfg, 0, mono=True))
        e.pack(fill="x", pady=2)
        self.pvar = tk.StringVar(value="")
        self.pbox = ttk.Combobox(ctl, textvariable=self.pvar, state="readonly",
                                 values=self.pnames())
        self.pbox.pack(fill="x", pady=2)
        ttk.Button(ctl, text="Загрузить профиль", style="Mini.TButton",
                   command=self.load_profile).pack(fill="x", pady=2)
        attach(ctl)
        right = ttk.Frame(pan)
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))
        nb = ttk.Notebook(right)
        nb.pack(fill="both", expand=True)
        t1, t2, t3 = (ttk.Frame(nb) for _ in range(3))
        nb.add(t1, text="Отчёт")
        nb.add(t2, text="Гистограммы")
        nb.add(t3, text="Кадр")
        self.txt = tk.Text(t1, bg=P["panel"], fg=P["fg"], bd=0, wrap="none",
                             font=font(self.cfg, -1, mono=True))
        sb = ttk.Scrollbar(t1, orient="vertical", style="Andy.Vertical.TScrollbar", command=self.txt.yview)
        self.txt.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.txt.pack(side="left", fill="both", expand=True)
        self.cv = tk.Canvas(t2, bg=P["panel"], highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.cv.bind("<Configure>", lambda e: self.plot())
        self.fcv = tk.Canvas(t3, bg=P["bg"], highlightthickness=0)
        self.fcv.pack(fill="both", expand=True)
        busy.attach(self)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.draw()

    def pnames(self):
        return sorted((self.cfg.get("hsv", {}).get("profiles", {}) or {}).keys())

    def rect(self):
        return tuple(int(self.n[k].get()) for k in ("x", "y", "w", "h"))

    def pick(self):
        d = filedialog.askdirectory(initialdir=os.path.join(config.ROOT, "shots"))
        if not d:
            return
        self.folder = d
        self.info.configure(text=os.path.basename(d))
        self.run()

    def frames(self):
        if not self.folder:
            im = self.ctx.frame
            return [(im, self.ctx.result)] if im else []
        fs = sorted(f for f in os.listdir(self.folder) if f.lower().endswith(".png"))
        step = max(1, int(self.n["step"].get()))
        out = []
        for i, f in enumerate(fs):
            if i % step:
                continue
            p = os.path.join(self.folder, f)
            try:
                im = Image.open(p).convert("RGB")
            except Exception:
                continue
            out.append((im, engine.analyze(im, self.cfg)))
        return out

    def run(self):
        self._step_hint = int(self.n["step"].get())
        fr = busy.call(self, "HSV: чтение кадров", self.frames)
        if not fr:
            self.ctx.log("hsv", "нет кадров: включи захват или выбери папку", "warn")
            return
        reg, filt = self.v["region"].get(), self.v["filt"].get()
        _rect = self.rect()
        def _job():
            out = []
            for im, res in fr:
                box = hs.region_box(reg, np.asarray(im).shape, res, _rect)
                out.append(hs.measure(np.asarray(im), box, filt))
            return out
        self.ms, per = busy.call(self, "HSV: замер кадров", _job), {}
        title = os.path.basename(self.folder) if self.folder else "текущий кадр"
        L = hs.report(self.ms, title)
        self.groups = {}
        if self.byclass.get() and self.folder:
            root = os.path.dirname(self.folder.rstrip("/"))
            per = {}
            for im, res in fr:
                pass
            k = klass(self.folder)
            per[k if k != "?" else "набор"] = self.ms
            self.groups = {a: hs.group(b) for a, b in per.items()}
            L += [""] + hs.compare(self.groups)
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", "\n".join(L))
        self.plot()
        self.draw()
        self.info.configure(text="%s · кадров %d" % (title, len(self.ms)))
        self.ctx.log("hsv", "замер: %d кадров, область %s, фильтр %s"
                     % (len(self.ms), reg, filt), "ok")

    def plot(self):
        c = self.cv
        c.delete("all")
        ok = [m for m in self.ms if m["n"] > 0]
        if not ok:
            c.create_text(14, 14, anchor="w", fill=P["muted"], text="сначала Замерить",
                          font=font(self.cfg, 0))
            return
        w = max(c.winfo_width(), 400)
        h = max(c.winfo_height(), 240)
        bh = (h - 40) // 3
        for row, (k, name, col) in enumerate((("h", "H тон", P["clay"]),
                                              ("s", "S насыщ", P["sand"]),
                                              ("v", "V яркость", P["blue"]))):
            agg = np.mean(np.array([m["hist"][k] for m in ok]), axis=0)
            y0 = 24 + row * bh
            n = max(1, len(agg))
            bw = (w - 60) / n
            c.create_text(10, y0 - 10, anchor="w", fill=col, text=name,
                          font=font(self.cfg, -2))
            for i, v in enumerate(agg):
                bh2 = (bh - 18) * float(v) / 7.0
                x = 40 + i * bw
                c.create_rectangle(x, y0 + bh - 18 - bh2, x + bw - 2, y0 + bh - 18,
                                   fill=col, outline="")
        self.plot_frame()

    def plot_frame(self):
        pass

    def draw(self):
        c = self.fcv
        c.delete("all")
        im = self.ctx.frame
        if im is None and self.folder:
            fs = sorted(f for f in os.listdir(self.folder) if f.lower().endswith(".png"))
            if fs:
                try:
                    im = Image.open(os.path.join(self.folder, fs[0])).convert("RGB")
                except Exception:
                    im = None
        if im is None:
            c.create_text(14, 14, anchor="w", fill=P["muted"], text="нет кадра",
                          font=font(self.cfg, 0))
            return
        s = min(3.0, max(0.5, (c.winfo_width() - 20) / max(1, im.width)))
        w, h = max(1, int(im.width * s)), max(1, int(im.height * s))
        try:
            from PIL import ImageTk
            self._ph = ImageTk.PhotoImage(im.resize((w, h), Image.NEAREST))
            c.create_image(0, 0, anchor="nw", image=self._ph)
        except Exception:
            self._ph = None
        res = self.ctx.result
        box = hs.region_box(self.v["region"].get(),
                                            np.asarray(im).shape, res, self.rect())
        x0, y0, x1, y1 = box
        c.create_rectangle(x0 * s, y0 * s, x1 * s, y1 * s, outline=P["moss"], width=2)
        c.create_text(6, h + 14, anchor="w", fill=P["muted"], font=font(self.cfg, -2),
                      text="область замера: %s" % (box,))
        c.configure(scrollregion=(0, 0, max(w, 300), h + 30))

    def to_target(self):
        ok = [m for m in self.ms if m["n"] > 0]
        if not ok:
            self.ctx.log("hsv", "сначала Замерить", "warn")
            return
        kind = self.v["target"].get()
        g = hs.group(ok)
        t = self.cfg["detector"]["targets"][kind]
        t["hue"] = int(round(g["hc"])) % 360
        t["tol"] = int(max(1, min(180, round(g["htol"]))))
        t["sat_min"] = int(max(0, round(g["s"]["lo"])))
        t["sat_max"] = int(min(100, round(g["s"]["hi"])))
        t["val_min"] = int(max(0, round(g["v"]["lo"])))
        t["val_max"] = int(min(255, round(g["v"]["hi"])))
        self.ctx.save()
        self.ctx.log("hsv", "цель %s: тон %d ±%d, S %d..%d, V %d..%d"
                     % (kind, t["hue"], t["tol"], t["sat_min"], t["sat_max"],
                        t["val_min"], t["val_max"]), "ok")
        if self.cfg["detector"].get("engine") == "legacy":
            self.ctx.log("hsv", "ВНИМАНИЕ: engine=legacy игнорирует targets — переключи на new", "warn")

    def save_profile(self):
        ok = [m for m in self.ms if m["n"] > 0]
        if not ok:
            self.ctx.log("hsv", "сначала Замерить", "warn")
            return
        g = hs.group(ok)
        name = self.pname.get().strip() or "profile"
        pr = self.cfg.setdefault("hsv", {}).setdefault("profiles", {})
        pr[name] = dict(hc=g["hc"], htol=g["htol"], s=g["s"], v=g["v"],
                        region=self.v["region"].get(), filt=self.v["filt"].get())
        self.ctx.save()
        self.pbox.configure(values=self.pnames())
        self.ctx.log("hsv", "профиль сохранён: " + name, "ok")

    def load_profile(self):
        name = self.pvar.get()
        pr = self.cfg.get("hsv", {}).get("profiles", {})
        if name not in pr:
            return
        p = pr[name]
        self.v["region"].set(p.get("region", hs.REGIONS[0]))
        self.v["filt"].set(p.get("filt", "нет"))
        self.pname.set(name)
        self.ctx.log("hsv", "профиль загружен: %s (H %.0f±%.0f, S %.0f..%.0f, V %.0f..%.0f)"
                     % (name, p["hc"], p["htol"], p["s"]["lo"], p["s"]["hi"],
                        p["v"]["lo"], p["v"]["hi"]), "ok")

    def copy(self):
        txt = self.txt.get("1.0", "end-1c")
        self.clipboard_clear()
        self.clipboard_append(txt)
        self.ctx.log("hsv", "отчёт скопирован: %d символов" % len(txt), "ok")

    def close(self):
        self.app.hsv = None
        self.destroy()
