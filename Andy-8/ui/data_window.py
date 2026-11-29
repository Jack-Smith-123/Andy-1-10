import os
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from data import groups as gb
from data import recycle, scan
from data.helpers import RECYCLE, SHOTS
from ui import theme
from ui.sets_table import SetsTable
from ui.widgets import text_area, topmost_ctl


class Data(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app, self.ctx, self.cfg = app, app.ctx, app.ctx.cfg
        theme.apply(self, self.cfg)
        self.title("Andy-8 — Данные")
        self.geometry("1250x720+15+30")
        self.root_dir = SHOTS
        self.files, self.info = [], {}
        self.report = None
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=6, pady=(6, 2))
        ttk.Button(bar, text="Папка", command=self.open_dir).pack(side="left", padx=2)
        ttk.Button(bar, text="Пересчитать", command=self.scan).pack(side="left", padx=2)
        self.b_del = ttk.Button(bar, text="Удалить", style="Danger.TButton",
                                command=self.delete)
        self.b_del.pack(side="left", padx=(10, 2))
        self.b_back = ttk.Button(bar, text="Вернуть", style="Good.TButton",
                                 command=self.restore)
        self.b_rep = ttk.Button(bar, text="Отчёт для нейросети", style="MiniOn.TButton",
                                command=self.open_report)
        self.b_rep.pack(side="left", padx=6)
        self.sum = ttk.Label(bar, text="", style="Dim.TLabel")
        self.sum.pack(side="right")
        b2 = ttk.Frame(self)
        b2.pack(fill="x", padx=6, pady=(0, 4))
        ttk.Label(b2, text="учёт:", style="Dim.TLabel").pack(side="left", padx=(0, 4))
        ttk.Button(b2, text="все", style="Mini.TButton",
                   command=lambda: self.mark_all(True)).pack(side="left", padx=1)
        ttk.Button(b2, text="никакие", style="Mini.TButton",
                   command=lambda: self.mark_all(False)).pack(side="left", padx=1)
        ttk.Label(b2, text="│ выделенные:", style="Dim.TLabel").pack(side="left", padx=(10, 4))
        ttk.Button(b2, text="учитывать", style="Good.TButton",
                   command=lambda: self.mark_sel(True)).pack(side="left", padx=1)
        ttk.Button(b2, text="не учитывать", style="Danger.TButton",
                   command=lambda: self.mark_sel(False)).pack(side="left", padx=1)
        ttk.Button(b2, text="только OK", style="Mini.TButton",
                   command=self.mark_ok).pack(side="left", padx=(10, 1))
        self.hint = ttk.Label(b2, text="", style="Dim.TLabel")
        self.hint.pack(side="right")
        self.top = tk.BooleanVar(value=True)
        tr = ttk.Frame(self)
        tr.pack(fill="x", padx=6, pady=(0, 4))
        topmost_ctl(tr, self, self.top, "это окно поверх всех").pack(side="left")
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        t1, t2, t3 = ttk.Frame(self.nb), ttk.Frame(self.nb), ttk.Frame(self.nb)
        self.nb.add(t1, text="Наборы")
        self.nb.add(t2, text="Корзина")
        self.nb.add(t3, text="Журнал")
        self.t = SetsTable(t1, self.ctx, self.changed)
        self.r = SetsTable(t2, self.ctx, self.changed)
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.changed())
        jb = ttk.Frame(t3)
        jb.pack(fill="x", pady=(4, 2))
        ttk.Button(jb, text="Скопировать", style="MiniOn.TButton",
                   command=self.copy).pack(side="left", padx=4)
        ttk.Button(jb, text="Очистить", style="Mini.TButton",
                   command=self.clear).pack(side="left")
        self.journal = text_area(t3, self.cfg, "word", 20)
        for rec in self.ctx.bus.history:
            self.put(rec)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.scan()

    def in_recycle(self):
        try:
            return self.nb.index(self.nb.select()) == 1
        except Exception:
            return False

    def active(self):
        return self.r if self.in_recycle() else self.t

    def open_dir(self):
        d = filedialog.askdirectory(initialdir=self.root_dir)
        if d:
            self.root_dir = d
            self.scan()

    def scan(self):
        t0 = time.perf_counter()
        pref = RECYCLE + os.sep
        self.files = [f for f in scan.find_files(self.root_dir) if not f.startswith(pref)]
        rf = scan.find_files(RECYCLE)
        self.info = scan.analyze_files(self.files + rf, self.cfg)
        p = self.cfg["detector"]
        self.t.load(gb.build(self.files, self.info, p, self.t.use_map))
        self.r.load(gb.build(rf, self.info, p, self.r.use_map))
        self.changed()
        self.ctx.log("data", "кадров %d · наборов %d · в корзине %d · %.0f мс"
                     % (len(self.files), len(self.t.groups), len(self.r.groups),
                        (time.perf_counter() - t0) * 1000), "ok")

    def mark_all(self, v):
        tb = self.active()
        tb.set_use(tb.groups, v)

    def mark_sel(self, v):
        tb = self.active()
        sel = tb.selected()
        if not sel:
            self.ctx.log("data", "сначала выдели строки в таблице", "warn")
            return
        tb.set_use(sel, v)
        self.ctx.log("data", "%s: %d наборов" % ("учитывать" if v else "не учитывать", len(sel)))

    def mark_ok(self):
        tb = self.active()
        for g in tb.groups:
            g["use"] = bool(g["ok"])
            tb.use_map[g["key"]] = g["use"]
        tb.fill()
        self.changed()

    def delete(self):
        tb = self.active()
        sel = tb.selected()
        if not sel:
            self.ctx.log("data", "выдели наборы, которые убрать", "warn")
            return
        if self.in_recycle():
            if not messagebox.askyesno(
                    "Удалить навсегда",
                    "Стереть %d набор(ов) безвозвратно?\n"
                    "Файлы будут удалены с диска, вернуть их будет нельзя." % len(sel),
                    parent=self):
                return
            n, errs = recycle.purge(sel)
            self.ctx.log("data", "удалено навсегда: %d наборов" % n, "warn")
        else:
            n, errs = recycle.to_recycle(sel)
            self.ctx.log("data", "в корзину перенесено: %d наборов" % n, "ok")
        for e in errs:
            self.ctx.log("data", e, "err")
        self.scan()

    def restore(self):
        sel = self.r.selected()
        if not sel:
            self.ctx.log("data", "выдели наборы в корзине", "warn")
            return
        n, errs = recycle.restore(sel)
        self.ctx.log("data", "возвращено в shots: %d наборов" % n, "ok")
        for e in errs:
            self.ctx.log("data", e, "err")
        self.scan()

    def selected_groups(self):
        tb = self.active()
        pre = "корзина, " if self.in_recycle() else ""
        sel = tb.selected()
        if sel:
            return sel, pre + "выделенные"
        return [g for g in tb.groups if g["use"]], pre + "учёт=да"

    def changed(self):
        rec = self.in_recycle()
        self.b_del.configure(text="Удалить навсегда" if rec else "Удалить")
        if rec:
            self.b_back.pack(side="left", padx=2, before=self.b_rep)
        else:
            self.b_back.pack_forget()
        tb = self.active()
        self.hint.configure(text="выделено %d из %d · галочку в колонке «учёт» ставь прямо мышью"
                            % (len(tb.selected()), len(tb.groups)))
        self.summary()
        if self.report:
            self.report.refresh()

    def summary(self):
        if self.in_recycle():
            self.sum.configure(text="корзина: %d наборов · %d кадров"
                               % (len(self.r.groups),
                                  sum(g["st"]["n"] for g in self.r.groups)))
            return
        gi = [g for g in self.t.groups if g["ok"] and g["use"] and g["cls"] == "idle"]
        gc = [g for g in self.t.groups if g["ok"] and g["use"] and g["cls"] == "bite"]
        if gi and gc:
            fg = round(min(g["st"]["frac"] for g in gc) - max(g["st"]["frac"] for g in gi), 3)
            dg = min(g["st"]["dives"] for g in gc) - max(g["st"]["dives"] for g in gi)
            self.sum.configure(text="OK: покой %d · клёв %d · зазор доли %s · нырков %d"
                               % (len(gi), len(gc), fg, dg))
        else:
            self.sum.configure(text="OK: покой %d · клёв %d — нужен хотя бы один каждого"
                               % (len(gi), len(gc)))

    def open_report(self):
        if self.report:
            self.report.close()
            return
        from ui.report_window import Report
        self.report = Report(self)

    def put(self, rec):
        self.journal.insert("end", "%s  [%s] %s\n"
                            % (time.strftime("%H:%M:%S", time.localtime(rec["t"])),
                               rec["m"], rec["s"]), rec["l"])
        if int(self.journal.index("end-1c").split(".")[0]) > 6000:
            self.journal.delete("1.0", "1200.0")
        self.journal.see("end")

    def feed(self, records):
        for rec in records:
            self.put(rec)

    def copy(self):
        txt = self.journal.get("1.0", "end-1c")
        self.journal.tag_add("sel", "1.0", "end")
        self.clipboard_clear()
        self.clipboard_append(txt)
        self.ctx.log("data", "журнал скопирован: %d символов" % len(txt), "ok")

    def clear(self):
        self.journal.delete("1.0", "end")

    def close(self):
        if self.report:
            self.report.close()
        self.app.logs = None
        self.destroy()
