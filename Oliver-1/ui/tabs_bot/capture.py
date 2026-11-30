"""OLIVER-TAB-CAPTURE v2: источник захвата, частота, масштаб превью, защита.
ПРИЦЕЛ убран: при захвате окна игры он не нужен. Луч припаркован, не удалён.
"""
import tkinter as tk
from tkinter import ttk
from app import gamewin
TITLE = "ЗАХВАТ"


def build(parent, app):
    cfg = app.cfg
    s = cfg.setdefault("screen", {})
    pv = cfg.setdefault("preview", {})
    ttk.Label(parent, text="ИСТОЧНИК ЗАХВАТА", style="Head.TLabel").pack(
        anchor="w", padx=8, pady=(8, 2))
    ttk.Label(parent, textvariable=app.region_var, style="Status.TLabel").pack(anchor="w", padx=8)
    var = tk.StringVar(value=s.get("source", "window"))

    def sel(v):
        s["source"] = v
        var.set(v)
        app.region_update()
        app.save_soon()
        app.ctx.log("vision", "источник захвата: %s" % v, "ok")
    for v, t in (("window", "окно игры целиком (как видит бот)"),
                 ("ray", "луч из центра через курсор"),
                 ("region", "фиксированная область")):
        ttk.Radiobutton(parent, text=t, value=v, variable=var,
                        command=lambda v=v: sel(v)).pack(anchor="w", padx=16, pady=1)
    win_lab = ttk.Label(parent, style="Dim.TLabel", text="окно игры не проверялось",
                        justify="left")
    win_lab.pack(anchor="w", padx=8, pady=(4, 0))

    def check_win():
        try:
            w = gamewin.GameWin(cfg).get(force=True)
        except Exception as e:
            win_lab.configure(text="ошибка поиска: %s" % e)
            return
        if w:
            win_lab.configure(text="%s\n%dx%d +%d+%d" % (w["title"][:44], w["w"], w["h"], w["x"], w["y"]))
            app.ctx.log("vision", "окно игры: %r %dx%d" % (w["title"], w["w"], w["h"]), "ok")
        else:
            win_lab.configure(text="окно игры НЕ найдено — запусти Albion")
            app.ctx.log("vision", "окно игры не найдено", "warn")
    ttk.Button(parent, text="ПРОВЕРИТЬ ОКНО ИГРЫ", command=check_win).pack(anchor="w", padx=8, pady=4)

    def scale(title, lo, hi, sec, key, after=None):
        cur = int(cfg[sec].get(key, lo))
        lab = ttk.Label(parent, style="Dim.TLabel", text="%s: %d" % (title, cur))
        lab.pack(anchor="w", padx=8, pady=(6, 0))

        def on(v):
            n = int(float(v))
            cfg[sec][key] = n
            lab.configure(text="%s: %d" % (title, n))
            app.region_update()
            app.save_soon()
            if after:
                after()
        sc = tk.Scale(parent, from_=lo, to=hi, orient="horizontal", showvalue=False,
                      command=on, length=250)
        sc.set(cur)
        sc.pack(anchor="w", padx=8)
    ttk.Label(parent, text="ЧАСТОТА И ПРЕВЬЮ", style="Head.TLabel").pack(
        anchor="w", padx=8, pady=(10, 0))
    scale("частота, fps", 4, 30, "screen", "fps")
    scale("ширина превью, px", 320, 1024, "preview", "fit_w")
    scale("обновление фона превью, мс", 150, 1000, "preview", "pv_refresh_ms")
    ttk.Label(parent, text="РАЗМЕР ОБЛАСТИ (только для режима «область»)",
              style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 0))
    scale("ширина", 120, 320, "screen", "w")
    scale("высота", 100, 240, "screen", "h")
    ttk.Label(parent, text="ЗАЩИТА", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    for key, text in (("resolution", "стоп при смене разрешения"),
                      ("overlap", "предупреждать, если окно на цели")):
        v = tk.BooleanVar(value=bool(cfg["guard"].get(key, True)))

        def on(k=key, vv=v):
            cfg["guard"][k] = bool(vv.get())
            app.save_soon()
        ttk.Checkbutton(parent, text=text, variable=v, command=on).pack(anchor="w", padx=8)
    ttk.Label(parent, text="ДИНАМИКА ФОКУСА (SCAN/TRACK/MINI)",
              style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    fc = cfg.setdefault("focus", {})
    def fscale(title, lo, hi, key):
        lab = ttk.Label(parent, style="Dim.TLabel", text="%s: %d" % (title, int(fc.get(key, lo))))
        lab.pack(anchor="w", padx=8, pady=(4, 0))
        def on(v):
            n = int(float(v)); fc[key] = n
            lab.configure(text="%s: %d" % (title, n)); app.save_soon()
        sc = tk.Scale(parent, from_=lo, to=hi, orient="horizontal", showvalue=False,
                      command=on, length=250); sc.set(int(fc.get(key, lo)))
        sc.pack(anchor="w", padx=8)
    fscale("SCAN fps (широкий поиск)", 2, 20, "fps_scan")
    fscale("TRACK fps (поплавок)", 6, 60, "fps_track")
    fscale("MINI fps (полоса)", 6, 60, "fps_mini")
    fscale("TRACK размер, px", 64, 200, "track_size")
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="Подтверждение клёва по времени (need_ms), не по кадрам —\n"
                   "поведение не зависит от fps. Пороги детектора в пикселях, не меняем.").pack(
        anchor="w", padx=8, pady=(4, 8))
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="Большой кадр дороже: если анализ не укладывается в период —\n"
                   "снизь fps. Реальную стоимость смотри в строке под превью.").pack(
                       anchor="w", padx=8, pady=(8, 8))
