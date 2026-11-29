"""Вкладка ПРИЛОЖЕНИЕ: шрифт (сразу во всех окнах) и темы с образцами."""
import tkinter as tk
from tkinter import ttk

from ui import themes

TITLE = "ПРИЛОЖЕНИЕ"


def build(parent, app):
    cfg = app.ctx.cfg
    ttk.Label(parent, text="ШРИФТ", style="Head.TLabel").pack(
        anchor="w", padx=8, pady=(8, 2))
    lab = ttk.Label(parent, text="размер %d — применяется сразу ко всем окнам"
                    % int(cfg["app"].get("font", 11)), style="Dim.TLabel")
    lab.pack(anchor="w", padx=8)

    def on_font(v):
        n = int(float(v))
        cfg["app"]["font"] = n
        lab.configure(text="размер %d — применяется сразу ко всем окнам" % n)
        themes.apply(app, cfg)
        app.save_soon()

    tk.Scale(parent, from_=8, to=16, orient="horizontal", showvalue=False,
             command=on_font, length=220).set(int(cfg["app"].get("font", 11)))
    for w in parent.winfo_children():
        if w.winfo_class() == "Scale":
            w.pack(anchor="w", padx=8, pady=(0, 6))
    ttk.Label(parent, text="ТЕМЫ (образцы цвета у каждой)",
              style="Head.TLabel").pack(anchor="w", padx=8, pady=(6, 2))
    box = ttk.Frame(parent)
    box.pack(fill="x", padx=8)
    btns = {}

    def paint():
        cur = cfg["app"].get("theme", "oliver")
        for k, b in btns.items():
            b.configure(text=("● " if k == cur else "○ ") + themes.THEMES[k]["title"])

    def select(k):
        cfg["app"]["theme"] = k
        themes.apply(app, cfg)
        paint()
        app.save_soon()
        app.ctx.log("ui", "тема: " + themes.THEMES[k]["title"], "ok")

    for k, t in themes.THEMES.items():
        r = ttk.Frame(box)
        r.pack(fill="x", pady=2)
        b = ttk.Button(r, text=t["title"], command=lambda k=k: select(k))
        b.pack(side="left")
        btns[k] = b
        for key in themes.SWATCH:
            c = tk.Canvas(r, width=18, height=18, highlightthickness=1,
                          highlightbackground=t["line"])
            c.create_rectangle(0, 0, 18, 18, fill=t[key], outline="")
            c.pack(side="left", padx=2)
    paint()
