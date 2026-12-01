"""OLIVER-TAB-CAST v1: калибровка рамки заброса. ROI двигается и по превью мышью."""
import tkinter as tk
from tkinter import colorchooser, ttk
TITLE = "ЗАБРОС"
def build(parent, app):
    cfg = app.cfg
    c = cfg.setdefault("cast", {})
    pv = cfg.setdefault("preview", {})
    ttk.Label(parent, text="РАМКА ЗАБРОСА (ROI)", style="Head.TLabel").pack(anchor="w", padx=8, pady=(8, 2))
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="Розовая рамка в превью: тяни левой кнопкой, размер — колесом.\n"
                   "Держи заброс = НАЙДЕН, отпустил = нет. Крути, пока так.").pack(anchor="w", padx=8)
    def roi_scale(title, key):
        lab = ttk.Label(parent, style="Dim.TLabel", text="%s: %.2f" % (title, c.get(key, 0)))
        lab.pack(anchor="w", padx=8, pady=(4, 0))
        def on(v):
            c[key] = round(float(v) / 100.0, 3)
            lab.configure(text="%s: %.2f" % (title, c[key])); app.save_soon()
        s = tk.Scale(parent, from_=0, to=100, orient="horizontal", showvalue=False,
                     command=on, length=250)
        s.set(int(c.get(key, 0) * 100)); s.pack(anchor="w", padx=8)
    roi_scale("лево x0", "roi_x0"); roi_scale("право x1", "roi_x1")
    roi_scale("верх y0", "roi_y0"); roi_scale("низ y1", "roi_y1")
    ttk.Label(parent, text="ПОРОГИ", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    def iscale(title, key, lo, hi):
        lab = ttk.Label(parent, style="Dim.TLabel", text="%s: %d" % (title, int(c.get(key, lo))))
        lab.pack(anchor="w", padx=8, pady=(4, 0))
        def on(v):
            c[key] = int(float(v)); lab.configure(text="%s: %d" % (title, c[key])); app.save_soon()
        s = tk.Scale(parent, from_=lo, to=hi, orient="horizontal", showvalue=False,
                     command=on, length=250)
        s.set(int(c.get(key, lo))); s.pack(anchor="w", padx=8)
    iscale("мин. пикселей в строке", "min_row", 4, 60)
    iscale("мин. ширина рейки", "min_w", 5, 150)
    iscale("мин. красный пробег", "min_run", 5, 150)
    iscale("мин. серая ручка", "min_gray_px", 0, 200)
    ttk.Label(parent, text="ВИД", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    sh = tk.BooleanVar(value=bool(pv.get("show_cast", True)))
    def on_sh():
        pv["show_cast"] = bool(sh.get()); app.save_soon()
    ttk.Checkbutton(parent, text="показывать рамку заброса в превью",
                    variable=sh, command=on_sh).pack(anchor="w", padx=8)
    row = ttk.Frame(parent); row.pack(fill="x", padx=8, pady=2)
    sw = tk.Canvas(row, width=26, height=18, highlightthickness=1, highlightbackground="#2a3038")
    sw.pack(side="left")
    def paint():
        sw.delete("all"); sw.create_rectangle(0, 0, 26, 18, fill=pv.get("cast_color", "#ff5ce1"), outline="")
    def pick():
        col = colorchooser.askcolor(color=pv.get("cast_color", "#ff5ce1"), parent=parent, title="цвет рамки заброса")[1]
        if col:
            pv["cast_color"] = col; paint(); app.save_soon()
    ttk.Button(row, text="цвет рамки заброса", command=pick).pack(side="left", padx=6)
    paint()
    # CAST-TUNING v11
    # CAST-TUNING v12: диапазон до 5000
    ttk.Label(parent, text="ЗАБРОС: УДЕРЖАНИЕ И ДЖИТТЕР", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    ttk.Label(parent, style="Dim.TLabel", justify="left", text="Дальность заброса = время удержания ЛКМ. Джиттер = разброс точки клика вокруг дома.").pack(anchor="w", padx=8)
    cy = cfg.setdefault("cycle", {})
    def cscale(title, key, lo, hi, default):
        lab = ttk.Label(parent, style="Dim.TLabel", text="%s: %d" % (title, int(cy.get(key, default))))
        lab.pack(anchor="w", padx=8, pady=(4, 0))
        def on(v):
            cy[key] = int(float(v))
            lab.configure(text="%s: %d" % (title, cy[key]))
            app.save_soon()
        s = tk.Scale(parent, from_=lo, to=hi, orient="horizontal", showvalue=False, command=on, length=250)
        s.set(int(cy.get(key, default)))
        s.pack(anchor="w", padx=8)
    cscale("удержание мин, мс", "cast_hold_min_ms", 100, 5000, 350)
    cscale("удержание макс, мс", "cast_hold_max_ms", 150, 5000, 550)
    cscale("джиттер точки, px", "cast_jitter_px", 0, 5000, 8)
