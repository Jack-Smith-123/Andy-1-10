"""OLIVER-MAIN v1: главное окно-скелет. Захвата и ввода ещё НЕТ.
СТАРТ подключим со следующим шагом (захват+превью). ДЕЙСТВОВАТЬ отказывает."""
import tkinter as tk
from tkinter import ttk

from ui import themes
from ui.logs_window import Logs
from ui.settings_window import Settings


class App(tk.Tk):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.cfg = ctx.cfg
        self.logs = self.settings = None
        self.backlog = []
        self._save_job = None
        self.title("Oliver-1")
        self.geometry(self.cfg["windows"].get("main", "390x430+40+60"))
        self.minsize(360, 400)
        themes.apply(self, self.cfg)
        self.top_var = tk.BooleanVar(value=bool(self.cfg["app"].get("topmost", False)))
        self.attributes("-topmost", self.top_var.get())
        self.b_run = ttk.Button(self, text="▶  СТАРТ  (движок — следующим шагом)",
                                style="Go.TButton", state="disabled")
        self.b_run.pack(fill="x", padx=6, pady=(8, 2))
        pr = ttk.Frame(self)
        pr.pack(fill="x", padx=6, pady=2)
        ttk.Button(pr, text="●  ЖДАТЬ", style="On.TButton",
                   command=self.on_wait).pack(side="left", expand=True, fill="x", padx=(0, 2))
        ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ",
                   command=self.on_act).pack(side="left", expand=True, fill="x", padx=(2, 0))
        ttk.Label(self, text="v0.1 — наблюдатель: кликов не существует,\n"
                  "режим ЖДАТЬ единственный. Ввод появится позже, отдельным модулем.",
                  style="Dim.TLabel", justify="left").pack(anchor="w", padx=8, pady=(0, 4))
        wr = ttk.Frame(self)
        wr.pack(fill="x", padx=6, pady=2)
        ttk.Button(wr, text="ПРЕВЬЮ (скоро)", state="disabled").pack(
            side="left", expand=True, fill="x", padx=1)
        ttk.Button(wr, text="НАСТРОЙКИ", command=self.open_settings).pack(
            side="left", expand=True, fill="x", padx=1)
        ttk.Button(wr, text="ДАННЫЕ", command=self.open_logs).pack(
            side="left", expand=True, fill="x", padx=1)
        cr = ttk.Frame(self)
        cr.pack(fill="x", padx=6, pady=2)
        ttk.Checkbutton(cr, text="поверх всех окон", variable=self.top_var,
                        command=self.on_top).pack(side="left")
        self.st = ttk.Label(self, text="скелет окна готов · режим ЖДАТЬ",
                            style="Status.TLabel")
        self.st.pack(fill="x", padx=8, pady=(6, 0))
        ttk.Label(self, text="следующий шаг: захват + превью + живой триггер",
                  style="Dim.TLabel").pack(fill="x", padx=8, pady=(2, 8))
        self.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.after(120, self.tick)

    def save_soon(self):
        if self._save_job:
            self.after_cancel(self._save_job)
        self._save_job = self.after(400, self._save_now)

    def _save_now(self):
        self._save_job = None
        self.ctx.save()

    def on_top(self):
        v = bool(self.top_var.get())
        self.cfg["app"]["topmost"] = v
        self.attributes("-topmost", v)
        self.save_soon()

    def on_wait(self):
        self.ctx.log("bot", "режим ЖДАТЬ — единственный в v0.1", "dim")

    def on_act(self):
        self.ctx.log("bot", "ДЕЙСТВОВАТЬ отклонён: v0.1 наблюдатель, модуля ввода нет", "warn")

    def open_logs(self):
        if self.logs:
            self.logs.lift()
            return
        self.logs = Logs(self)
        themes.apply(self, self.cfg)
        self.logs.feed(self.backlog)

    def open_settings(self):
        if self.settings:
            self.settings.lift()
            return
        self.settings = Settings(self)
        themes.apply(self, self.cfg)

    def tick(self):
        try:
            recs = self.ctx.bus.drain()
            if recs:
                self.backlog.extend(recs)
                if len(self.backlog) > 2000:
                    del self.backlog[:500]
                if self.logs:
                    self.logs.feed(recs)
        except Exception as e:
            print("tick:", e)
        self.after(120, self.tick)

    def quit_app(self):
        try:
            self.cfg["windows"]["main"] = self.geometry()
            if self.logs:
                self.cfg["windows"]["logs"] = self.logs.geometry()
            if self.settings:
                self.cfg["windows"]["settings"] = self.settings.geometry()
        except tk.TclError:
            pass
        self.ctx.save()
        self.destroy()
