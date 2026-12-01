"""OLIVER-TAB-ACT v2: вкладка ВВОД. Окно игры и клавиша паники — редактируемые,
остальное только чтение. Реальных кликов нет (enabled=False, dry_run=True)."""
import tkinter as tk
from tkinter import ttk
from act import winfind
TITLE = "ВВОД"
def build(parent, app):
    cfg = app.cfg
    a = cfg.setdefault("act", {})
    ttk.Label(parent, text="ОКНО ИГРЫ", style="Head.TLabel").pack(anchor="w", padx=8, pady=(8, 2))
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="часть названия окна, без регистра. Бот найдёт окно и будет\n"
                   "действовать только когда оно в фокусе. Пример: albion").pack(anchor="w", padx=8)
    row = ttk.Frame(parent)
    row.pack(fill="x", padx=8, pady=4)
    var = tk.StringVar(value=a.get("focus_match", "albion"))
    ttk.Entry(row, textvariable=var).pack(side="left", fill="x", expand=True)
    def save_match(*_):
        a["focus_match"] = var.get().strip()
        app.save_soon()
    var.trace_add("write", save_match)
    res = ttk.Label(parent, text="окно не искалось", style="Dim.TLabel", justify="left")
    res.pack(anchor="w", padx=8)
    def do_find():
        m = a.get("focus_match", "")
        if not m:
            res.configure(text="впиши часть названия окна")
            return
        try:
            ws = winfind.find(m)
        except Exception as ex:
            res.configure(text="ошибка поиска: %s" % ex)
            return
        if not ws:
            res.configure(text="окно %r не найдено (игра запущена?)" % m)
            app.ctx.log("act", "окно %r не найдено" % m, "warn")
        else:
            w = ws[0]
            res.configure(text="найдено: %s  %dx%d+%d+%d"
                          % (w["title"][:38], w["w"], w["h"], w["x"], w["y"]))
            app.ctx.log("act", "окно найдено: %r %dx%d" % (w["title"], w["w"], w["h"]), "ok")
    ttk.Button(row, text="НАЙТИ", command=do_find).pack(side="left", padx=(6, 0))
    ttk.Label(parent, text="КЛАВИША ПАНИКИ", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    ttk.Label(parent, style="Dim.TLabel",
              text="мгновенный стоп. Если занята — бот возьмёт запасную.").pack(anchor="w", padx=8)
    prow = ttk.Frame(parent)
    prow.pack(fill="x", padx=8, pady=4)
    pvar = tk.StringVar(value=a.get("panic_key", "F8"))
    ttk.Entry(prow, textvariable=pvar, width=12).pack(side="left")
    def save_key(*_):
        a["panic_key"] = pvar.get().strip() or "F8"
        app.save_soon()
    pvar.trace_add("write", save_key)
    ttk.Label(parent, text="РЕЖИМ — ТОЛЬКО ЧТЕНИЕ", style="Head.TLabel").pack(anchor="w", padx=8, pady=(12, 2))
    rows = [("enabled (реальные клики)", a.get("enabled", False)),
            ("dry_run (только план)", a.get("dry_run", True)),
            ("лимит подсечек", a.get("limit", 3)),
            ("движение, мс", a.get("move_ms", [80, 150])),
            ("пауза, мс", a.get("pause_ms", [120, 250])),
            ("клик: кончик + dy", a.get("click_dy", 3)),
            ("покой мыши, мс [ГИП]", a.get("mouse_idle_ms", 400)),
            ("свежесть якоря, мс [ГИП]", a.get("anchor_max_age_ms", 250))]
    f = ttk.Frame(parent)
    f.pack(fill="x", padx=8, pady=6)
    for i, (name, val) in enumerate(rows):
        ttk.Label(f, text=name).grid(row=i, column=0, sticky="w", pady=1)
        ttk.Label(f, text=str(val), style="Head.TLabel").grid(row=i, column=1, sticky="e", padx=(16, 0))
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="enabled=False и dry_run=True: реальные клики запрещены.\n"
                   "Включится только после замера VERIFY и живой сверки.").pack(anchor="w", padx=8, pady=(4, 8))
