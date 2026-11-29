import os
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from data import cache, folders, groups as gb, recycle, scan
from data.helpers import RECYCLE, SHOTS
from ui import busy
from ui import theme
from ui.widgets import flow
from ui.sets_table import SetsTable
from ui.widgets import check_button, choice_row, topmost_ctl


class Data(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app, self.ctx, self.cfg = app, app.ctx, app.ctx.cfg
        theme.apply(self, self.cfg)
        self.title("Andy-8 — Данные")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry("%dx%d+12+24" % (min(880, sw - 30), min(620, sh - 90)))
        self.minsize(min(700, sw - 30), min(420, sh - 90))
        folders.ensure()
        self.root_dir = SHOTS
        self.files, self.info, self._all = [], {}, []
        self._rf, self._job, self._busy, self.report = None, None, False, None
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=6, pady=(6, 2))
        ttk.Button(bar, text="Пересчитать", style="Mini.TButton", command=self.scan).pack(side="left", padx=1)
        self.b_del = ttk.Button(bar, text="Удалить", style="Danger.TButton", command=self.delete)
        self.b_del.pack(side="left", padx=(8, 1))
        self.b_back = ttk.Button(bar, text="Вернуть", style="Good.TButton", command=self.restore)
        self.b_rep = ttk.Button(bar, text="Отчёт", style="MiniOn.TButton", command=self.open_report)
        self.b_rep.pack(side="left", padx=4)
        ttk.Button(bar, text="Журнал", style="Mini.TButton", command=self.open_journal).pack(side="left", padx=1)
        ttk.Button(bar, text="HSV", style="Mini.TButton", command=self.open_hsv).pack(side="left", padx=1)
        ttk.Button(bar, text="Палитра", style="Mini.TButton", command=self.open_pal).pack(side="left", padx=1)
        b2 = ttk.Frame(self)
        b2.pack(fill="x", padx=6, pady=(0, 2))
        ttk.Label(b2, text="учёт:", style="Dim.TLabel").pack(side="left", padx=(0, 3))
        ttk.Button(b2, text="все", style="Mini.TButton", command=lambda: self.mark_all(True)).pack(side="left", padx=1)
        ttk.Button(b2, text="никакие", style="Mini.TButton", command=lambda: self.mark_all(False)).pack(side="left", padx=1)
        ttk.Button(b2, text="OK", style="Mini.TButton", command=self.mark_ok).pack(side="left", padx=1)
        ttk.Label(b2, text="│ выдел:", style="Dim.TLabel").pack(side="left", padx=(6, 3))
        ttk.Button(b2, text="да", style="Good.TButton", command=lambda: self.mark_sel(True)).pack(side="left", padx=1)
        ttk.Button(b2, text="нет", style="Danger.TButton", command=lambda: self.mark_sel(False)).pack(side="left", padx=1)
        self.cmp = tk.BooleanVar(value=True)
        check_button(b2, "компакт", self.cmp).pack(side="left", padx=(6, 1))
        self.cmp.trace_add("write", lambda *a: self.refresh_cols())
        b3 = ttk.Frame(self)
        b3.pack(fill="x", padx=6, pady=(0, 2))
        ttk.Label(b3, text="перенести выделенные в:", style="Dim.TLabel").pack(side="left")
        self.gvar = tk.StringVar(value=folders.GROUPS[0])
        choice_row(b3, "", self.gvar, folders.GROUPS, lw=0)
        ttk.Button(b3, text="Перенести", style="Cls.TButton", command=self.move).pack(side="left", padx=4)
        self.top = tk.BooleanVar(value=False)
        topmost_ctl(b3, self, self.top, "поверх всех").pack(side="left", padx=8)
        self.prog = ttk.Label(b3, text="", style="Dim.TLabel")
        self.prog.pack(side="left", padx=6)
        for f in (bar, b2, b3):
            flow(f)
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=6, pady=(0, 2))
        self.tabs, self.tables = [], {}
        for gid in folders.GROUPS:
            self.add_tab(gid, folders.TITLE[gid])
        self.add_tab("all", "Все")
        self.add_tab("recycle", "Корзина")
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.tab_changed())
        self.sum = ttk.Label(self, text="", style="Dim.TLabel")
        self.sum.pack(anchor="w", padx=8)
        self.hint = ttk.Label(self, text="", style="Dim.TLabel")
        self.hint.pack(anchor="w", padx=8, pady=(0, 4))
        busy.attach(self)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.scan()

    def add_tab(self, gid, title):
        fr = ttk.Frame(self.nb)
        self.nb.add(fr, text=title)
        self.tabs.append(gid)
        self.tables[gid] = SetsTable(fr, self.ctx, self.changed)

    def gid(self):
        try:
            return self.tabs[self.nb.index(self.nb.select())]
        except Exception:
            return "all"

    def in_recycle(self):
        return self.gid() == "recycle"

    def active(self):
        return self.tables[self.gid()]

    def refresh_cols(self):
        v = bool(self.cmp.get())
        for t in self.tables.values():
            t.set_compact(v)

    def tab_changed(self):
        if self.in_recycle() and self._rf is None:
            self._rf = scan.find_files(RECYCLE)
            self.scan()
            return
        self.changed()

    def open_journal(self):
        a = self.app
        if getattr(a, "logs", None):
            a.logs.close()
            return
        from ui.logs import Logs
        a.logs = Logs(a)

    def open_hsv(self):
        if hasattr(self.app, "open_hsv"):
            self.app.open_hsv()

    def open_pal(self):
        if hasattr(self.app, "open_pal"):
            self.app.open_pal()

    def _stop(self):
        if self._job:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
        self._job = None

    def scan(self):
        self._stop()
        self._t0 = time.perf_counter()
        pref = RECYCLE + os.sep
        self.files = [f for f in scan.find_files(self.root_dir) if not f.startswith(pref)]
        self._all = self.files + (self._rf or [])
        self.info = scan.analyze_files(self._all, self.cfg, budget_ms=0)
        self._busy = True
        busy.show(self, "разбор кадров")
        self._rebuild()
        self._step()

    def _step(self):
        self._job = None
        left = sum(1 for f in self._all if f not in self.info)
        if left == 0:
            self._busy = False
            busy.hide(self, "разбор готов")
            cache.prune(set(self._all))
            cache.save()
            self._rebuild()
            self.prog.configure(text="")
            self.ctx.log("data", "кадров %d · наборов %d · %.0f мс"
                         % (len(self.files), len(self.tables["all"].groups),
                            (time.perf_counter() - self._t0) * 1000), "ok")
            return
        self.info = scan.analyze_files(self._all, self.cfg, budget_ms=24, info=self.info)
        left = sum(1 for f in self._all if f not in self.info)
        self.prog.configure(text="разбор… %d" % left)
        busy.tick(self, "разбор кадров… осталось %d" % left)
        self._rebuild()
        self._job = self.after(1, self._step)

    def _rebuild(self):
        p = self.cfg["detector"]
        ok = [f for f in self.files if f in self.info]
        for gid in folders.GROUPS:
            fs = [f for f in ok if folders.group_of(os.path.dirname(f)) == gid]
            self.tables[gid].load(gb.build(fs, self.info, p, self.tables[gid].use_map))
        self.tables["all"].load(gb.build(ok, self.info, p, self.tables["all"].use_map))
        rf = [f for f in (self._rf or []) if f in self.info]
        self.tables["recycle"].load(gb.build(rf, self.info, p, self.tables["recycle"].use_map))
        self.changed()

    def move(self):
        tb = self.active()
        sel = tb.selected()
        if not sel:
            self.ctx.log("data", "выдели наборы для переноса", "warn")
            return
        if self.in_recycle():
            self.ctx.log("data", "из корзины сначала Вернуть", "warn")
            return
        g = self.gvar.get()
        n, errs = folders.move(sel, g)
        self.ctx.log("data", "перенесено в %s: %d" % (g, n), "ok")
        for e in errs:
            self.ctx.log("data", e, "err")
        self.scan()

    def mark_all(self, v):
        tb = self.active()
        tb.set_use(tb.groups, v)

    def mark_sel(self, v):
        tb = self.active()
        sel = tb.selected()
        if not sel:
            self.ctx.log("data", "сначала выдели строки", "warn")
            return
        tb.set_use(sel, v)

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
            self.ctx.log("data", "выдели наборы", "warn")
            return
        if self.in_recycle():
            if not messagebox.askyesno("Удалить навсегда",
                    "Стереть %d набор(ов) безвозвратно?" % len(sel), parent=self):
                return
            n, errs = recycle.purge(sel)
            self.ctx.log("data", "удалено навсегда: %d" % n, "warn")
        else:
            n, errs = recycle.to_recycle(sel)
            self.ctx.log("data", "в корзину: %d" % n, "ok")
        for e in errs:
            self.ctx.log("data", e, "err")
        self._rf = scan.find_files(RECYCLE) if self._rf is not None else None
        self.scan()

    def restore(self):
        sel = self.tables["recycle"].selected()
        if not sel:
            self.ctx.log("data", "выдели наборы в корзине", "warn")
            return
        n, errs = recycle.restore(sel)
        self.ctx.log("data", "возвращено: %d" % n, "ok")
        for e in errs:
            self.ctx.log("data", e, "err")
        self.scan()

    def selected_groups(self):
        tb = self.active()
        pre = ("корзина, " if self.in_recycle() else folders.TITLE.get(self.gid(), "все") + ", ")
        sel = tb.selected()
        if sel:
            return sel, pre + "выделенные"
        return [g for g in tb.groups if g["use"]], pre + "учёт=да"

    def changed(self):
        rec = self.in_recycle()
        self.b_del.configure(text="Удалить навсегда" if rec else "Удалить")
        self.b_back.configure(state=("!disabled" if rec else "disabled"))
        tb = self.active()
        self.hint.configure(text="выделено %d из %d · галочку «учёт» ставь мышью"
                            % (len(tb.selected()), len(tb.groups)))
        self.summary()
        if self.report and not self._busy:
            self.report.refresh()

    def summary(self):
        tb = self.active()
        gi = [g for g in tb.groups if g["ok"] and g["use"] and g["cls"] == "idle"]
        gc = [g for g in tb.groups if g["ok"] and g["use"] and g["cls"] == "bite"]
        if gi and gc:
            fg = round(min(g["st"]["frac"] for g in gc) - max(g["st"]["frac"] for g in gi), 3)
            self.sum.configure(text="OK: покой %d · клёв %d · зазор доли %s"
                                 % (len(gi), len(gc), fg))
        else:
            self.sum.configure(text="OK: покой %d · клёв %d" % (len(gi), len(gc)))

    def open_report(self):
        if self.report:
            self.report.close()
            return
        from ui.report_window import Report
        self.report = Report(self)

    def feed(self, records):
        if getattr(self.app, "logs", None):
            self.app.logs.feed(records)

    def close(self):
        self._stop()
        if self.report:
            self.report.close()
        self.app.data = None
        self.destroy()
