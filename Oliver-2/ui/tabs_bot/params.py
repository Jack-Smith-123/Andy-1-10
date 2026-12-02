"""Вкладка БОТ: замороженные параметры, только чтение."""
from tkinter import ttk

TITLE = "БОТ"


def build(parent, app):
    cfg = app.ctx.cfg
    ttk.Label(parent, text="ДЕТЕКТОР И ТРИГГЕР — ЗАМОРОЖЕНЫ",
              style="Head.TLabel").pack(anchor="w", padx=8, pady=(8, 2))
    ttk.Label(parent, text="замер group1: 0 ложных на 330 кадрах покоя, 4/4 клёва,\n"
              "медиана 176 мс, худшая 179 мс. Менять — только через новые замеры в Andy.",
              style="Dim.TLabel", justify="left").pack(anchor="w", padx=8)
    d, t = cfg["detector"], cfg["trigger"]
    rows = [("min_total", d["min_total"]), ("min_blob", d["min_blob"]),
            ("need_run (K)", t["need_run"]), ("min_shift (D)", t["min_shift"]),
            ("min_n (гейт якоря)", t["min_n"]), ("rearm_ms (взвод)", t.get("rearm_ms", 1200)),
            ("ref (база by)", t["ref"])]
    f = ttk.Frame(parent)
    f.pack(fill="x", padx=8, pady=6)
    for i, (name, val) in enumerate(rows):
        ttk.Label(f, text=name).grid(row=i, column=0, sticky="w", pady=1)
        ttk.Label(f, text=str(val), style="Head.TLabel").grid(
            row=i, column=1, sticky="e", padx=(16, 0))
    ttk.Label(parent, text="гейт min_n=0 — замер: нырок сжимает якорь до n=6..7,\n"
              "гейт 10+ ломает клёв (709..826 мс). Редактирование появится с act/.",
              style="Dim.TLabel", justify="left").pack(anchor="w", padx=8, pady=(4, 8))
    # MINI-TUNING v1: цель мини-игры (RIGHT-BAND)
    import tkinter as _tk
    from tkinter import ttk as _ttk
    _ttk.Label(parent, text="МИНИ-ИГРА: ЦЕЛЬ И УПРЕЖДЕНИЕ", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    _ttk.Label(parent, style="Dim.TLabel", justify="left", text="Сдвиг цели вправо: 0 — как раньше, 0.30 — держим поплавок правее середины. Упреждение — насколько вперёд смотрит контроллер.").pack(anchor="w", padx=8)
    cy = cfg.setdefault("cycle", {})
    def mscale(title, key, lo, hi, default, step, fmt):
        lab = _ttk.Label(parent, style="Dim.TLabel", text=("%s: " + fmt) % (title, float(cy.get(key, default))))
        lab.pack(anchor="w", padx=8, pady=(4, 0))
        def on(v):
            cy[key] = round(float(v), 3)
            lab.configure(text=("%s: " + fmt) % (title, cy[key]))
            app.save_soon()
        sc = _tk.Scale(parent, from_=lo, to=hi, resolution=step, orient="horizontal", showvalue=False, command=on, length=250)
        sc.set(float(cy.get(key, default)))
        sc.pack(anchor="w", padx=8)
    mscale("сдвиг цели", "mini_target_shift", 0.0, 0.60, 0.0, 0.05, "%.2f")
    mscale("упреждение, мс", "mini_lookahead_ms", 60, 800, 120, 10, "%.0f")

    # BLOCK-SLIDERS v1: пауза после тапа WASD + разброс тапа W
    _ttk.Label(parent, text="БЛОК: ЗАДЕРЖКИ", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    _ttk.Label(parent, style="Dim.TLabel", justify="left", text="Пауза после каждого тапа WASD (чистое время, персонаж не смещается). Разброс W — независимая длина компенсирующего тапа (включать после дома персонажа).").pack(anchor="w", padx=8)
    def mscale_pair(title, key, lo, hi, default_lo, default_hi, step, fmt):
        cur = cy.get(key, [default_lo, default_hi])
        lab = _ttk.Label(parent, style="Dim.TLabel", text=("%s: " + fmt + ".." + fmt) % (title, float(cur[0]), float(cur[1])))
        lab.pack(anchor="w", padx=8, pady=(4, 0))
        def on_lo(v):
            c = cy.get(key, [default_lo, default_hi])
            c[0] = min(float(v), c[1])
            cy[key] = c
            lab.configure(text=("%s: " + fmt + ".." + fmt) % (title, c[0], c[1]))
            app.save_soon()
        def on_hi(v):
            c = cy.get(key, [default_lo, default_hi])
            c[1] = max(float(v), c[0])
            cy[key] = c
            lab.configure(text=("%s: " + fmt + ".." + fmt) % (title, c[0], c[1]))
            app.save_soon()
        sc_lo = _tk.Scale(parent, from_=lo, to=hi, resolution=step, orient="horizontal", showvalue=False, command=on_lo, length=250)
        sc_lo.set(float(cur[0]))
        sc_lo.pack(anchor="w", padx=8)
        sc_hi = _tk.Scale(parent, from_=lo, to=hi, resolution=step, orient="horizontal", showvalue=False, command=on_hi, length=250)
        sc_hi.set(float(cur[1]))
        sc_hi.pack(anchor="w", padx=8)
    mscale_pair("пауза после тапа, мс", "block_pause_ms", 0, 400, 0, 0, 10, "%.0f")
    mscale("разброс тапа W, доля", "block_tap_spread", 0.0, 0.50, 0.0, 0.05, "%.2f")

    # HOME-CURSOR v1: прямоугольник дома курсора, px (0 = выкл)
    _ttk.Label(parent, text="ДОМ КУРСОРА (px)", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    _ttk.Label(parent, style="Dim.TLabel", justify="left", text="Половина ширины и высоты зоны вокруг курсора при старте. Джиттер заброса за неё не выйдет. 0 = выключено (как раньше).").pack(anchor="w", padx=8)
    hc = cy.setdefault("home_cursor_px", [0.0, 0.0])
    def hscale(title, idx):
        lab = _ttk.Label(parent, style="Dim.TLabel", text="%s: %.0f px" % (title, float(hc[idx])))
        lab.pack(anchor="w", padx=8, pady=(4, 0))
        def on(v):
            hc[idx] = float(v)
            lab.configure(text="%s: %.0f px" % (title, hc[idx]))
            app.save_soon()
        sc = _tk.Scale(parent, from_=0, to=200, resolution=5, orient="horizontal", showvalue=False, command=on, length=250)
        sc.set(float(hc[idx]))
        sc.pack(anchor="w", padx=8)
    hscale("полуширина X", 0)
    hscale("полувысота Y", 1)

    # HOME-CHAR v1: дом персонажа в мс ходьбы, ось S/W (0 = выкл)
    _ttk.Label(parent, text="ДОМ ПЕРСОНАЖА (мс)", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    _ttk.Label(parent, style="Dim.TLabel", justify="left", text="Половина зоны по оси S/W в мс ходьбы. Тапы WASD не выведут персонажа за неё. 0 = выключено. Ось A/D появится во v2.").pack(anchor="w", padx=8)
    hm = cy.setdefault("home_char_ms", [0.0, 0.0])
    def cscale(title, idx):
        lab = _ttk.Label(parent, style="Dim.TLabel", text="%s: %.0f мс" % (title, float(hm[idx])))
        lab.pack(anchor="w", padx=8, pady=(4, 0))
        def on(v):
            hm[idx] = float(v)
            lab.configure(text="%s: %.0f мс" % (title, hm[idx]))
            app.save_soon()
        sc = _tk.Scale(parent, from_=0, to=600, resolution=10, orient="horizontal", showvalue=False, command=on, length=250)
        sc.set(float(hm[idx]))
        sc.pack(anchor="w", padx=8)
    cscale("полувысота Y (S/W)", 1)

    # BLOCK-ALWAYS v1: обязательный тап после улова
    _ttk.Label(parent, text="БЛОК: ТАП ВСЕГДА", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    _ttk.Label(parent, style="Dim.TLabel", justify="left", text="1 = тап WASD после каждой рыбы, блок празднования сбивается всегда (длинная пауза сохраняется). 0 = как раньше: иногда бот просто ждёт и блок остаётся.").pack(anchor="w", padx=8)
    mscale("тап всегда (0=нет, 1=да)", "block_always_tap", 0.0, 1.0, 0.0, 1.0, "%.0f")

    # RECOVERY-PAUSE v1: пауза после серии неудач
    _ttk.Label(parent, text="ПАУЗА ПОСЛЕ НЕУДАЧ", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    _ttk.Label(parent, style="Dim.TLabel", justify="left", text="После N неудач подряд бот ждёт случайную паузу и НЕ кликает (персонаж не убегает). Длительность 0 = выключено.").pack(anchor="w", padx=8)
    mscale("неудач подряд до паузы", "max_fails", 1, 10, 3, 1, "%.0f")
    mscale_pair("пауза восстановления, с", "recover_pause_s", 0, 60, 0, 0, 5, "%.0f")

    # BLOCK-WAIT-SLEEP v6: сон после сбивающего тапа
    _ttk.Label(parent, text="СОН БЛОКА (tap_wait)", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    _ttk.Label(parent, style="Dim.TLabel", justify="left", text="Блок уже сбит первым тапом, долгий сон не нужен. 0 = как раньше (2600-3600 мс). Боевое 300-700 мс, как у tap_pair.").pack(anchor="w", padx=8)
    mscale_pair("сон после тапа, мс", "block_wait_sleep_ms", 0, 4000, 0, 0, 50, "%.0f")
