import tkinter as tk
from tkinter import ttk
from ui.themes import ORDER, SWATCH, THEMES
from ui.tokens import P, font
from ui.widgets import check_button, num_row

TITLE = "Приложение"


def build(parent, ctx, reg):
    cfg = ctx.cfg
    a = cfg["app"]
    cur = tk.StringVar(value=a.get("theme", "andy"))
    ttk.Label(parent, text="ТЕМА ОФОРМЛЕНИЯ", style="Head.TLabel").pack(
        anchor="w", pady=(2, 3))
    ttk.Label(parent, text="пять квадратиков: фон · панель · текст · акцент · тревога",
              style="Dim.TLabel").pack(anchor="w", pady=(0, 4))
    rows = {}

    def pick(n):
        cur.set(n)
        for k, b in rows.items():
            b.configure(bg=P["sel"] if k == n else P["surf"],
                        fg=P["fg"] if k == n else P["muted"])

    for name in ORDER:
        th = THEMES[name]
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=2)
        b = tk.Button(row, text=th["title"], width=20, anchor="w",
                      bg=P["surf"], fg=P["fg"], activebackground=P["line"],
                      activeforeground=P["fg"], relief="flat", bd=0,
                      highlightthickness=0, padx=8, pady=5, takefocus=0,
                      font=font(cfg, 0), command=lambda n=name: pick(n))
        b.pack(side="left", padx=(0, 8))
        for key in SWATCH:
            tk.Label(row, bg=th[key], width=3, height=1, relief="flat",
                     highlightthickness=1, highlightbackground=P["line"]).pack(
                side="left", padx=2)
        rows[name] = b
    pick(cur.get())
    ttk.Label(parent, text="РАЗМЕРЫ", style="Head.TLabel").pack(anchor="w", pady=(12, 3))
    fsize = tk.IntVar(value=int(a.get("font", 11)))
    padv = tk.IntVar(value=int(a.get("pad", 7)))
    num_row(parent, cfg, "шрифт", fsize, 8, 18, length=140, lw=14, reg=reg)
    num_row(parent, cfg, "толщина кнопок", padv, 2, 14, length=140, lw=14, reg=reg)
    ttk.Label(parent, text="«Применить» сразу меняет шрифт и кнопки во всех окнах",
              style="Dim.TLabel").pack(anchor="w", pady=(2, 0))
    ttk.Label(parent, text="ОКНА", style="Head.TLabel").pack(anchor="w", pady=(12, 3))
    top = tk.BooleanVar(value=bool(a.get("topmost", True)))
    check_button(parent, "главное окно поверх всех", top).pack(fill="x", pady=2)

    def commit():
        a["theme"] = cur.get()
        a["font"] = int(fsize.get())
        a["pad"] = int(padv.get())
        a["topmost"] = bool(top.get())
        try:
            ctx.bus.log("ui", "тема: %s, шрифт %d, кнопки %d"
                        % (a["theme"], a["font"], a["pad"]), "ok")
        except Exception:
            pass
    return commit
