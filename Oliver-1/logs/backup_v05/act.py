"""OLIVER-TAB-ACT v1: вкладка ВВОД — только чтение. Реальных кликов нет."""
from tkinter import ttk
TITLE = "ВВОД"
def build(parent, app):
    a = app.cfg.get("act", {})
    ttk.Label(parent, text="ВВОД (act/) — СУХОЙ ПРОГОН",
              style="Head.TLabel").pack(anchor="w", padx=8, pady=(8, 2))
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="enabled=False и dry_run=True: реальные клики запрещены.\n"
                   "Включается только после замера VERIFY и живой сверки.").pack(anchor="w", padx=8)
    rows = [("enabled (реальные клики)", a.get("enabled", False)),
            ("dry_run (только план)", a.get("dry_run", True)),
            ("лимит подсечек", a.get("limit", 3)),
            ("паника", a.get("panic_key", "F8")),
            ("движение, мс", a.get("move_ms", [80, 150])),
            ("пауза, мс", a.get("pause_ms", [120, 250])),
            ("клик: кончик + dy", a.get("click_dy", 3)),
            ("фокус окна [ГИП]", a.get("focus_match", "albion")),
            ("покой мыши, мс [ГИП]", a.get("mouse_idle_ms", 400)),
            ("свежесть якоря, мс [ГИП]", a.get("anchor_max_age_ms", 250))]
    f = ttk.Frame(parent)
    f.pack(fill="x", padx=8, pady=6)
    for i, (name, val) in enumerate(rows):
        ttk.Label(f, text=name).grid(row=i, column=0, sticky="w", pady=1)
        ttk.Label(f, text=str(val), style="Head.TLabel").grid(
            row=i, column=1, sticky="e", padx=(16, 0))
    v = a.get("verify", {})
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="VERIFY (полоса мини-игры) [ГИП до замера]:\n"
                   "min_row=%s min_h=%s min_w=%s. Замер: tools/verify.py."
                   % (v.get("min_row"), v.get("min_h"), v.get("min_w"))).pack(
                       anchor="w", padx=8, pady=(4, 8))
