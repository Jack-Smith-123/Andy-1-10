"""Окно Физика: замеры ввода и движения по любому набору с полосами."""
import os
import tkinter as tk
from tkinter import ttk, filedialog
from PIL import Image
from app import config
from analysis import bars, barphys as bp, barphys_rep as rep, timing
from data.helpers import RECYCLE, SHOTS
from ui import busy
from ui import theme
from ui.tokens import P, font
from ui.widgets import flow, num_row, scroll_pane, style_extras

NUM = (("rest", "мёртвая зона, px/с", 1, 60),
       ("win", "окно фита, кадров", 3, 15),
       ("ev_min", "мин. скорость события", 5, 120),
       ("ev_max", "макс. кадров выбега", 2, 30))


class Phys(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        self.cfg = app.ctx.cfg
        theme.apply(self, self.cfg)
        style_extras(self)
        self.title("Andy-8 — Физика")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry("%dx%d+200+20" % (min(980, sw - 60), min(700, sh - 80)))
        self.minsize(min(820, sw - 60), min(460, sh - 80))
        self.folder = None
        self.R = None
        pc = self.cfg.setdefault("phys", {})
        for k, v in bp.DEF.items():
            pc.setdefault(k, v)
        top = ttk.Frame(self)
        top.pack(fill="x", padx=8, pady=6)
        ttk.Button(top, text="Папка", command=self.pick).pack(side="left", padx=2)
        ttk.Button(top, text="Авто с акцентами", command=self.auto).pack(side="left", padx=2)
        ttk.Button(top, text="Замерить", style="Go.TButton", command=self.run).pack(side="left", padx=2)
        ttk.Button(top, text="Копировать", style="MiniOn.TButton", command=self.copy).pack(side="left", padx=2)
        ttk.Button(top, text="В файл", command=self.save).pack(side="left", padx=2)
        self.info = ttk.Label(top, text="набор не выбран", style="Dim.TLabel")
        self.info.pack(side="left", padx=10)
        flow(top)
        pan = ttk.Frame(self)
        pan.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        left = ttk.Frame(pan, width=280)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        ctl, lcv, attach = scroll_pane(left)
        ttk.Label(ctl, text="ПОРОГИ", style="Head.TLabel").pack(anchor="w", pady=(2, 4))
        self.n = {}
        for k, name, lo, hi in NUM:
            ttk.Label(ctl, text=name, style="Dim.TLabel").pack(anchor="w", pady=(3, 0))
            self.n[k] = tk.IntVar(value=int(pc.get(k, bp.DEF[k])))
            num_row(ctl, self.cfg, name, self.n[k], lo, hi, length=150, lw=0)
        ttk.Label(ctl, text="порог короткого dt: 0.4 медианы\nкороче — выбрасывается",
                  style="Dim.TLabel").pack(anchor="w", pady=(8, 2))
        attach(ctl)
        right = ttk.Frame(pan)
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))
        nb = ttk.Notebook(right)
        nb.pack(fill="both", expand=True)
        self.nb = nb
        self.txt = self._text(nb, "Сводка")
        self.tra = self._text(nb, "Переходы")
        busy.attach(self)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def _text(self, nb, title):
        fr = ttk.Frame(nb)
        nb.add(fr, text=title)
        t = tk.Text(fr, bg=P["panel"], fg=P["fg"], bd=0, wrap="none",
                    font=font(self.cfg, -1, mono=True))
        sb = ttk.Scrollbar(fr, orient="vertical", style="Andy.Vertical.TScrollbar",
                           command=t.yview)
        t.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True)
        return t

    def params(self):
        pc = self.cfg.setdefault("phys", {})
        for k, var in self.n.items():
            pc[k] = int(var.get())
        pc["dt_min"] = 0.4
        self.ctx.save()
        return pc

    def pick(self):
        d = filedialog.askdirectory(initialdir=SHOTS)
        if d:
            self.folder = d
            self.run()

    def auto(self):
        best, score = None, (-1, -1)
        for root in (SHOTS, RECYCLE, os.path.join(config.ROOT, "mini")):
            for r, _, fs in os.walk(root):
                n = sum(1 for f in fs if f.lower().endswith(".png"))
                if n < 20:
                    continue
                _, acc, _ = timing.read(r, n)
                s = (1 if any(acc) else 0, n)
                if s > score:
                    best, score = r, s
        if best:
            self.folder = best
            self.ctx.log("phys", "авто-набор: %s (акценты %s, кадров %d)"
                         % (best, "есть" if score[0] else "НЕТ", score[1]), "ok")
            self.run()
        else:
            self.ctx.log("phys", "наборов с кадрами не найдено", "warn")

    def run(self):
        if not self.folder:
            self.auto()
            return
        fs = sorted(f for f in os.listdir(self.folder) if f.lower().endswith(".png"))
        if not fs:
            self.ctx.log("phys", "нет кадров: " + self.folder, "warn")
            return
        ims = busy.call(self, "физика: чтение кадров",
                        lambda: [Image.open(os.path.join(self.folder, f)).convert("RGB")
                                 for f in fs])
        times, acc, src = timing.read(self.folder, len(ims))
        _p = self.cfg.get("bars", {})
        res = busy.call(self, "физика: разбор полос",
                        lambda: bars.scan(ims, _p, times=times, acc=acc))
        if not res:
            self.info.configure(text="ПОЛОСЫ НЕ НАЙДЕНЫ")
            self.ctx.log("phys", "полосы не найдены — сначала окно Полосы", "warn")
            return
        _pp = self.params()
        self.R = busy.call(self, "физика: расчёт", lambda: bp.run(res["rows"], _pp))
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", "набор %s\nвремя: %s\n\n" % (self.folder, src)
                        + "\n".join(rep.lines(self.R)))
        self.tra.delete("1.0", "end")
        self.tra.insert("1.0", "\n".join(rep.trans(self.R)))
        self.info.configure(text="%s · кадров %d · переходов %d"
                            % (os.path.basename(self.folder), len(res["rows"]),
                               len(self.R["flips"])))
        self.ctx.log("phys", "замер: %d кадров, переходов %d"
                     % (len(res["rows"]), len(self.R["flips"])), "ok")

    def _cur(self):
        try:
            return self.tra if self.nb.index(self.nb.select()) == 1 else self.txt
        except Exception:
            return self.txt

    def copy(self):
        t = self._cur().get("1.0", "end-1c")
        self.clipboard_clear()
        self.clipboard_append(t)
        self.ctx.log("phys", "скопировано %d символов" % len(t), "ok")

    def save(self):
        out = os.path.join(config.ROOT, "logs", "phys.txt")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(self.txt.get("1.0", "end-1c") + "\n\n"
                     + self.tra.get("1.0", "end-1c"))
        self.ctx.log("phys", "сохранено: " + out, "ok")

    def close(self):
        self.app.phys = None
        self.destroy()
