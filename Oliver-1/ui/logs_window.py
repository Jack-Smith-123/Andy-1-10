"""OLIVER-LOGS v3.1: журнал. Вкладки по модулям, слева «ВСЕ».
СКОПИРОВАТЬ — выделяет ВЕСЬ текст открытой вкладки и копирует (ui/clip).
ОТЧЁТ ДЛЯ НЕЙРОСЕТИ — собирает app/report в отдельную вкладку «ОТЧЁТ»,
сразу выделяет, копирует и сохраняет logs/report/*.txt. Сбор в потоке,
Tk не блокируется. Геометрия окна в cfg.windows.logs.
"""
import os
import queue
import threading
import tkinter as tk
from tkinter import ttk
from app import report
from ui import clip, themes
from ui.tokens import P

LEVELS = {"info": "ink", "ok": "sage", "warn": "sand", "err": "clay", "dim": "muted"}


class Logs(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.ctx = app.ctx
        self.title("Oliver-1 — Данные")
        self.geometry(self.ctx.cfg["windows"].get("logs", "700x460+430+60"))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._rep_busy = False
        self._rep_q = queue.Queue()
        self._copy_job = None
        top = ttk.Frame(self)
        top.pack(fill="x", padx=6, pady=4)
        self.b_copy = ttk.Button(top, text="СКОПИРОВАТЬ", command=self.copy)
        self.b_copy.pack(side="left")
        self.b_rep = ttk.Button(top, text="ОТЧЁТ ДЛЯ НЕЙРОСЕТИ",
                                style="Warn.TButton", command=self.make_report)
        self.b_rep.pack(side="left", padx=(6, 0))
        self.hint = ttk.Label(top, text="выделит и скопирует открытую вкладку",
                              style="Dim.TLabel")
        self.hint.pack(side="left", padx=8)
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.tabs = {}
        self._mk("ВСЕ")

    def _mk(self, name):
        pal = themes.tokens_of(self.app.cfg)
        f = ttk.Frame(self.nb)
        t = tk.Text(f, wrap="none", state="disabled", bd=0, highlightthickness=0,
                    bg=pal["deep"], fg=pal["ink"], insertbackground=pal["ink"],
                    selectbackground=pal["accent"], selectforeground=pal["deep"])
        sb = ttk.Scrollbar(f, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=sb.set)
        t.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for lv, key in LEVELS.items():
            t.tag_configure(lv, foreground=pal[key])
        self.nb.add(f, text=name)
        self.tabs[name] = t
        themes.paint(f, self.app.cfg)
        return t

    def feed(self, recs):
        for tm, module, msg, level in recs:
            line = "%s  %-8s  %s\n" % (tm, module, msg)
            for name in ("ВСЕ", module):
                t = self.tabs.get(name) or self._mk(name)
                self._append(t, line, level)

    def _append(self, t, line, level):
        t.configure(state="normal")
        t.insert("end", line, level if level in LEVELS else "info")
        if int(t.index("end-1c").split(".")[0]) > 6000:
            t.delete("1.0", "500.0")
        t.see("end")
        t.configure(state="disabled")

    def _copy_reset(self):
        self._copy_job = None
        try:
            self.b_copy.configure(text="СКОПИРОВАТЬ")
        except tk.TclError:
            pass

    def copy(self):
        name = self.nb.tab(self.nb.select(), "text")
        t = self.tabs[name]
        text = t.get("1.0", "end-1c")
        if not text.strip():
            self.hint.configure(text="вкладка «%s» пуста" % name)
            return
        ok, ext = clip.copy_text(self, t, text)
        how = ext or ("буфер Tk" if ok else "НЕ СКОПИРОВАНО")
        self.hint.configure(text="«%s»: %d символов выделено → %s"
                            % (name, len(text), how))
        if self._copy_job:
            self.after_cancel(self._copy_job)
        self.b_copy.configure(text="СКОПИРОВАНО ✓")
        self._copy_job = self.after(1400, self._copy_reset)
        self.ctx.log("ui", "журнал: «%s» — %d символов выделено и скопировано (%s)"
                     % (name, len(text), how), "ok" if (ok or ext) else "err")

    def _live(self):
        lp = getattr(self.app, "loop", None)
        live = {}
        if lp is not None:
            live["active"] = lp.active
            live["frames"] = lp.frames
            live["fps"] = lp.fps
            live["grab_ms"] = lp.grab_ms
            live["analyze_ms"] = lp.analyze_ms
            live["dry_strikes"] = getattr(lp, "dry_strikes", 0)
            live["real_strikes"] = getattr(lp, "real_strikes", 0)
            live["phase"] = getattr(lp, "phase", "idle")
            live["verify_ms"] = round(getattr(lp, "verify_ms", 0.0), 1)
            tr = lp.tr
            if tr is not None:
                live["trigger"] = dict(counts=dict(tr.counts), fires=tr.fires,
                                       episodes=tr.episodes, rearm_ms=tr.rearm_ms)
            gl = getattr(lp, "gate_last", None)
            if gl:
                live["gates_ok"] = bool(gl[0])
                live["gates"] = [(n, bool(g), w) for n, g, w in gl[1]]
            ve = getattr(lp, "verify_events", None)
            if ve:
                live["verify_live"] = list(ve)[-5:]
        live["journal_tail"] = ["%s %-8s %s" % (tm, mod, msg)
                                for tm, mod, msg, lv in self.app.backlog[-120:]]
        return live

    def make_report(self):
        if self._rep_busy:
            return
        self._rep_busy = True
        self.b_rep.configure(state="disabled", text="СОБИРАЮ ОТЧЁТ…")
        self.hint.configure(text="читаю конфиг, окно игры, реплей, сессию…")
        live = self._live()
        threading.Thread(target=self._rep_worker, args=(live,), daemon=True).start()
        self.after(150, self._rep_poll)

    def _rep_worker(self, live):
        try:
            txt = report.build(self.app.cfg, live)
            path = report.save(txt)
            self._rep_q.put((txt, path, None))
        except Exception as e:
            self._rep_q.put((None, None, "%s: %s" % (type(e).__name__, e)))

    def _rep_poll(self):
        try:
            txt, path, err = self._rep_q.get_nowait()
        except queue.Empty:
            if self._rep_busy:
                self.after(150, self._rep_poll)
            return
        self._rep_busy = False
        try:
            self.b_rep.configure(state="normal", text="ОТЧЁТ ДЛЯ НЕЙРОСЕТИ")
        except tk.TclError:
            return
        if err:
            self.hint.configure(text="отчёт не собран: %s" % err)
            self.ctx.log("data", "отчёт для нейросети: %s" % err, "err")
            return
        t = self.tabs.get("ОТЧЁТ") or self._mk("ОТЧЁТ")
        t.configure(state="normal")
        t.delete("1.0", "end")
        t.configure(state="disabled")
        self._append(t, txt, "info")
        self.nb.select(t.master)
        ok, ext = clip.copy_text(self, t, txt)
        how = ext or ("буфер Tk" if ok else "НЕ СКОПИРОВАНО")
        self.hint.configure(text="отчёт: %d символов → %s" % (len(txt), how))
        self.ctx.log("data", "ОТЧЁТ ДЛЯ НЕЙРОСЕТИ: %d символов, %d строк, скопирован (%s)"
                     % (len(txt), txt.count("\n"), how), "ok")
        self.ctx.log("data", "отчёт сохранён: %s" % path, "dim")

    def close(self):
        self.ctx.cfg["windows"]["logs"] = self.geometry()
        self.app.save_soon()
        self.app.logs = None
        self.destroy()
