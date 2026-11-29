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
from ui.widgets import choice_row, num_row, scroll_pane, style_extras
from vision import hsvstat as hs, palette as pal


class Palette(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        self.cfg = app.ctx.cfg
        theme.apply(self, self.cfg)
        style_extras(self)
        self.title("Andy-8 — Палитра (все цвета)")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry("%dx%d+180+20" % (min(1020, sw - 60), min(700, sh - 80)))
        self.minsize(min(880, sw - 60), min(500, sh - 80))
        self.path = None
        self.im = None
        self.res = None
        self._ph = None
        top = ttk.Frame(self)
        top.pack(fill="x", padx=8, pady=6)
        ttk.Button(top, text="Файл", command=self.pick).pack(side="left", padx=2)
        ttk.Button(top, text="Текущий кадр", command=self.from_live).pack(side="left", padx=2)
        ttk.Button(top, text="Замерить", style="Go.TButton", command=self.run).pack(side="left", padx=2)
        ttk.Button(top, text="Копировать", command=self.copy).pack(side="left", padx=2)
        ttk.Button(top, text="JSON", command=self.dump).pack(side="left", padx=2)
        self.info = ttk.Label(top, text="источник не выбран", style="Dim.TLabel")
        self.info.pack(side="left", padx=10)
        flow(top)
        pan = ttk.Frame(self)
        pan.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        left = ttk.Frame(pan, width=290)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        ctl, lcv, attach = scroll_pane(left)
        ttk.Label(ctl, text="ОБЛАСТЬ И ПОРОГИ", style="Head.TLabel").pack(anchor="w", pady=(2, 4))
        self.reg = tk.StringVar(value=hs.REGIONS[0])
        choice_row(ctl, "область", self.reg, hs.REGIONS, lw=12)
        self.n = {}
        for k, name, lo, hi, d in (("min", "мин. доля, 0.1%", 1, 100, 2),
                                   ("top", "кластеров макс", 3, 24, 14),
                                   ("x", "свой X", 0, 4000, 0), ("y", "свой Y", 0, 3000, 0),
                                   ("w", "свой шир.", 1, 1920, 120), ("h", "свой выс.", 1, 1080, 90)):
            ttk.Label(ctl, text=name, style="Dim.TLabel").pack(anchor="w", pady=(3, 0))
            self.n[k] = tk.IntVar(value=d)
            num_row(ctl, self.cfg, name, self.n[k], lo, hi, length=150, lw=0)
        attach(ctl)
        right = ttk.Frame(pan)
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))
        nb = ttk.Notebook(right)
        nb.pack(fill="both", expand=True)
        t1, t2, t3 = (ttk.Frame(nb) for _ in range(3))
        nb.add(t1, text="Отчёт")
        nb.add(t2, text="Образцы")
        nb.add(t3, text="Кадр")
        self.txt = tk.Text(t1, bg=P["panel"], fg=P["fg"], bd=0, wrap="none",
                             font=font(self.cfg, -1, mono=True))
        sb = ttk.Scrollbar(t1, orient="vertical", style="Andy.Vertical.TScrollbar", command=self.txt.yview)
        self.txt.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.txt.pack(side="left", fill="both", expand=True)
        self.sw = tk.Canvas(t2, bg=P["panel"], highlightthickness=0)
        self.sw.pack(fill="both", expand=True)
        self.sw.bind("<Configure>", lambda e: self.swatches())
        self.cv = tk.Canvas(t3, bg=P["bg"], highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        busy.attach(self)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def pick(self):
        f = filedialog.askopenfilename(initialdir=config.ROOT,
            filetypes=[("картинки", "*.png *.jpg *.jpeg *.bmp"), ("все", "*.*")])
        if not f:
            return
        self.path = f
        self.im = Image.open(f).convert("RGB")
        self.run()

    def from_live(self):
        if self.ctx.frame is None:
            self.ctx.log("palette", "нет текущего кадра — включи захват", "warn")
            return
        self.im = self.ctx.frame
        self.path = "текущий кадр"
        self.run()

    def box(self):
        if self.im is None:
            return None
        rect = tuple(int(self.n[k].get()) for k in ("x", "y", "w", "h"))
        return hs.region_box(self.reg.get(), np.asarray(self.im).shape,
                             self.ctx.result, rect)

    def run(self):
        if self.im is None:
            self.from_live()
        if self.im is None:
            return
        b = self.box()
        reg = self.reg.get()
        bb = None if reg == "весь кадр" else b
        mf = int(self.n["min"].get()) / 10.0
        tp = int(self.n["top"].get())
        self.res = busy.call(self, "палитра: кластеры цвета",
                             lambda: pal.analyze(self.im, min_frac=mf, top=tp, box=bb))
        L = pal.report(self.res, str(self.path or "кадр"))
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", "\n".join(L))
        self.swatches()
        self.draw()
        self.info.configure(text="%d кластеров" % len(self.res["cells"]))
        self.ctx.log("palette", "кластеров %d, область %s"
                     % (len(self.res["cells"]), reg), "ok")

    def swatches(self):
        c = self.sw
        c.delete("all")
        if not self.res:
            return
        w = max(c.winfo_width(), 400)
        cols = 4
        bw = (w - 20) // cols
        bh = 74
        for i, cl in enumerate(self.res["cells"]):
            r, cc = divmod(i, cols)
            x, y = 10 + cc * bw, 10 + r * bh
            hexc = "#%02x%02x%02x" % cl["rgb"]
            c.create_rectangle(x, y, x + bw - 8, y + 40, fill=hexc, outline=P["line"])
            c.create_text(x + 4, y + 46, anchor="w", fill=P["fg"],
                          font=font(self.cfg, -2, mono=True),
                          text="#%d  %.2f%%  %d,%d,%d" % (i + 1, cl["frac"], *cl["rgb"]))
            c.create_text(x + 4, y + 60, anchor="w", fill=P["muted"],
                          font=font(self.cfg, -3, mono=True),
                          text="H%d±%d S%d V%d blob%d" % (int(cl["hue"]), cl["hue_tol"],
                                cl["s"][1], cl["v"][1], cl["blob"]))
        c.configure(scrollregion=(0, 0, w, 10 + ((len(self.res["cells"]) + cols - 1) // cols) * bh))

    def draw(self):
        c = self.cv
        c.delete("all")
        if self.im is None:
            return
        s = min(3.0, max(0.4, (c.winfo_width() - 20) / max(1, self.im.width)))
        w, h = max(1, int(self.im.width * s)), max(1, int(self.im.height * s))
        try:
            from PIL import ImageTk
            self._ph = ImageTk.PhotoImage(self.im.resize((w, h), Image.NEAREST))
            c.create_image(0, 0, anchor="nw", image=self._ph)
        except Exception:
            self._ph = None
        b = self.box()
        if b:
            c.create_rectangle(b[0] * s, b[1] * s, b[2] * s, b[3] * s,
                               outline=P["moss"], width=2)
        if self.res:
            for cl in self.res["cells"][:6]:
                x0, y0, x1, y1 = cl["box"]
                hexc = "#%02x%02x%02x" % cl["rgb"]
                ox = (b[0] if b else 0) * s
                oy = (b[1] if b else 0) * s
                c.create_rectangle(ox + x0 * s, oy + y0 * s, ox + x1 * s, oy + y1 * s,
                                   outline=hexc, width=2)
        c.configure(scrollregion=(0, 0, max(w, 300), h + 20))

    def copy(self):
        t = self.txt.get("1.0", "end-1c")
        self.clipboard_clear()
        self.clipboard_append(t)
        self.ctx.log("palette", "скопировано %d символов" % len(t), "ok")

    def dump(self):
        if not self.res:
            return
        import json
        out = os.path.join(config.ROOT, "logs", "palette.json")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(self.res, fh, ensure_ascii=False, indent=1)
        self.ctx.log("palette", "json: " + out, "ok")

    def close(self):
        self.app.pal = None
        self.destroy()
