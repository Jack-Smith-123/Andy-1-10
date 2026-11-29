"""OLIVER-TAB-CAPTURE v1: область, частота, зум, защита. Детектор не трогает."""
import tkinter as tk
from tkinter import ttk

TITLE = "ЗАХВАТ"


def build(parent, app):
    cfg = app.cfg
    ttk.Label(parent, text="ОБЛАСТЬ ЗАХВАТА", style="Head.TLabel").pack(
        anchor="w", padx=8, pady=(8, 2))
    ttk.Label(parent, textvariable=app.region_var, style="Status.TLabel").pack(anchor="w", padx=8)
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="ПРИЦЕЛ: нажми и за 3 секунды наведи курсор на поплавок.\n"
                   "Область встанет центром на курсор. Кликов бот не делает.").pack(
        anchor="w", padx=8, pady=(2, 4))
    ttk.Button(parent, text="◎  ПРИЦЕЛ (3 с)", command=app.aim).pack(anchor="w", padx=8)

    def scale(title, lo, hi, section, key):
        lab = ttk.Label(parent, style="Dim.TLabel",
                        text="%s: %d" % (title, int(cfg[section][key])))
        lab.pack(anchor="w", padx=8, pady=(6, 0))

        def on(v):
            n = int(float(v))
            cfg[section][key] = n
            lab.configure(text="%s: %d" % (title, n))
            app.region_update()
            app.save_soon()

        s = tk.Scale(parent, from_=lo, to=hi, orient="horizontal", showvalue=False,
                     command=on, length=240)
        s.set(int(cfg[section][key]))
        s.pack(anchor="w", padx=8)

    ttk.Label(parent, text="РАЗМЕР И ЧАСТОТА (в group1 было 200×160)",
              style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 0))
    scale("ширина", 120, 320, "screen", "w")
    scale("высота", 100, 240, "screen", "h")
    scale("частота, fps", 6, 30, "screen", "fps")
    scale("зум превью", 1, 4, "preview", "zoom")
    ttk.Label(parent, text="ЗАЩИТА", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))
    for key, text in (("resolution", "стоп при смене разрешения"),
                      ("overlap", "предупреждать, если окно перекрывает область")):
        var = tk.BooleanVar(value=bool(cfg["guard"].get(key, True)))

        def on(k=key, v=var):
            cfg["guard"][k] = bool(v.get())
            app.save_soon()

        ttk.Checkbutton(parent, text=text, variable=var, command=on).pack(anchor="w", padx=8)
    ttk.Label(parent, style="Dim.TLabel", justify="left",
              text="8–12 fps — ожидание клёва. Выше 15 — только для тестов.\n"
                   "Частота меняется на ходу, без перезапуска.").pack(
        anchor="w", padx=8, pady=(8, 8))
