"""OLIVER-TAB-RAY v1.1: луч и коридор поиска — геометрия и цвета превью."""
import tkinter as tk
from tkinter import colorchooser, ttk
from app import aim
TITLE = "ЛУЧ"


def build(parent, app):
    cfg = app.cfg
    r = cfg.setdefault("ray", {})
    pv = cfg.setdefault("preview", {})
    ttk.Label(parent, text="ЛУЧ ИЗ ЦЕНТРА ЧЕРЕЗ КУРСОР",
              style="Head.TLabel").pack(anchor="w", padx=8, pady=(8, 2))
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="Заброс идёт по направлению центр → курсор. Поплавок ищем\n"
                   "в коридоре вдоль луча: чужие поплавки и красный UI отсекаются.").pack(anchor="w", padx=8)
    on = tk.BooleanVar(value=bool(r.get("on", True)))

    def on_on():
        r["on"] = bool(on.get())
        app.save_soon()
    ttk.Checkbutton(parent, text="искать по лучу (иначе старая область)",
                    variable=on, command=on_on).pack(anchor="w", padx=8, pady=(4, 0))
    ttk.Label(parent, text="ЦЕНТР ЛУЧА", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    cvar = tk.StringVar(value=r.get("center", "window"))
    info = ttk.Label(parent, style="Status.TLabel", text="")

    def upd():
        if cvar.get() == "manual":
            info.configure(text="центр: своя точка (%d, %d)" % (r.get("cx", 0), r.get("cy", 0)))
        else:
            info.configure(text="центр: %s" % cvar.get())
    for val, txt in (("window", "центр окна игры"), ("screen", "центр экрана"),
                     ("manual", "своя точка")):
        def sel(v=val):
            r["center"] = v
            cvar.set(v)
            upd()
            app.save_soon()
        ttk.Radiobutton(parent, text=txt, value=val, variable=cvar,
                        command=sel).pack(anchor="w", padx=16)

    def set_center():
        try:
            x, y = aim.pointer_xy()
        except Exception as e:
            app.ctx.log("ray", "курсор не прочитан: %s" % e, "err")
            return
        r["center"] = "manual"
        r["cx"], r["cy"] = int(x), int(y)
        cvar.set("manual")
        upd()
        app.save_soon()
        app.ctx.log("ray", "центр луча = %d,%d" % (x, y), "ok")
    ttk.Button(parent, text="◎  ЦЕНТР = КУРСОР (наведи на персонажа)",
               command=set_center).pack(anchor="w", padx=8, pady=(4, 0))
    info.pack(anchor="w", padx=8)
    upd()

    def scale(title, lo, hi, key):
        lab = ttk.Label(parent, style="Dim.TLabel",
                        text="%s: %d px" % (title, int(r.get(key, lo))))
        lab.pack(anchor="w", padx=8, pady=(6, 0))

        def on(v):
            n = int(float(v))
            r[key] = n
            lab.configure(text="%s: %d px" % (title, n))
            app.save_soon()
        s = tk.Scale(parent, from_=lo, to=hi, orient="horizontal", showvalue=False,
                     command=on, length=250)
        s.set(int(r.get(key, lo)))
        s.pack(anchor="w", padx=8)
    ttk.Label(parent, text="КОРИДОР ПОИСКА", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    scale("начало (от центра)", 0, 600, "d0")
    scale("конец", 40, 900, "d1")
    scale("ширина", 20, 500, "width")
    ttk.Label(parent, text="ЦВЕТА В ПРЕВЬЮ", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))

    def color_row(key, title, default):
        row = ttk.Frame(parent)
        row.pack(fill="x", padx=8, pady=2)
        sw = tk.Canvas(row, width=26, height=18, highlightthickness=1,
                       highlightbackground="#2a3038")
        sw.pack(side="left")

        def paint():
            sw.delete("all")
            sw.create_rectangle(0, 0, 26, 18, fill=pv.get(key, default), outline="")

        def pick():
            c = colorchooser.askcolor(color=pv.get(key, default),
                                      parent=parent, title=title)[1]
            if c:
                pv[key] = c
                paint()
                app.save_soon()
        ttk.Button(row, text=title, command=pick).pack(side="left", padx=6)
        paint()
    color_row("ray_color", "цвет луча", "#d9b26a")
    color_row("zone_color", "цвет коридора", "#8fc9a9")
    color_row("active_color", "цвет активной рамки", "#ff8c1a")
    sh = tk.BooleanVar(value=bool(pv.get("show_ray", True)))

    def on_sh():
        pv["show_ray"] = bool(sh.get())
        app.save_soon()
    ttk.Checkbutton(parent, text="показывать луч и коридор в превью",
                    variable=sh, command=on_sh).pack(anchor="w", padx=8, pady=(4, 8))
    ttk.Label(parent, text="РЕДАКТОР КОРИДОРА", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="Отдельное окно: жёлтый луч + коридор. Тяни торцы = длина,\n"
                   "боковые грани или колесо = ширина. Привязан к лучу.").pack(anchor="w", padx=8)
    def open_editor():
        from ui.ray_editor import RayEditor
        w = getattr(app, "ray_editor", None)
        if w is not None:
            try:
                w.lift(); return
            except Exception:
                pass
        app.ray_editor = RayEditor(app)
    ttk.Button(parent, text="ОТКРЫТЬ РЕДАКТОР КОРИДОРА",
               command=open_editor).pack(anchor="w", padx=8, pady=(4, 8))
