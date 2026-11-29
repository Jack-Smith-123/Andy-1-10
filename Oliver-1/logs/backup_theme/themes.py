"""OLIVER-THEMES v1: палитры (единственное место с хексами) + apply().
apply: обновляет P, настраивает ttk, обходит все живые окна (шрифт/цвета)."""
import tkinter as tk
from tkinter import ttk

from ui.tokens import P, font

THEMES = {
    "oliver": {"title": "Оливер (зелень)",
               "bg": "#14171a", "surf": "#1d2126", "line": "#2a3038",
               "ink": "#d8dde3", "muted": "#8a93a0", "sage": "#7fb069",
               "clay": "#d9825f", "sand": "#d9b26a", "accent": "#8fbf9f",
               "deep": "#0f1214"},
    "night": {"title": "Ночь (синяя)",
              "bg": "#10141c", "surf": "#182030", "line": "#26314a",
              "ink": "#d7dfeb", "muted": "#8391a8", "sage": "#6fb3a0",
              "clay": "#cf7a68", "sand": "#d3b06a", "accent": "#6fa8dc",
              "deep": "#0b0e14"},
    "coal": {"title": "Уголь (серая)",
             "bg": "#161616", "surf": "#202020", "line": "#303030",
             "ink": "#dcdcdc", "muted": "#909090", "sage": "#9fb87a",
             "clay": "#d08a6a", "sand": "#cdb271", "accent": "#b8b8b8",
             "deep": "#101010"},
}
SWATCH = ("bg", "surf", "accent", "sage", "clay")


def tokens_of(cfg):
    return THEMES.get(cfg["app"].get("theme", "oliver"), THEMES["oliver"])


def apply(root, cfg):
    t = tokens_of(cfg)
    P.clear()
    P.update(t)
    s = ttk.Style(root)
    try:
        s.theme_use("clam")
    except tk.TclError:
        pass
    f = font(cfg)
    s.configure(".", background=P["bg"], foreground=P["ink"], font=f)
    s.configure("TFrame", background=P["bg"])
    s.configure("TLabel", background=P["bg"], foreground=P["ink"], font=f)
    s.configure("Dim.TLabel", foreground=P["muted"], font=font(cfg, -1))
    s.configure("Head.TLabel", foreground=P["accent"])
    s.configure("Status.TLabel", foreground=P["sage"], font=font(cfg, 0, mono=True))
    s.configure("TButton", background=P["surf"], foreground=P["ink"],
                font=f, padding=(8, 5), relief="flat")
    s.map("TButton", background=[("active", P["line"]), ("disabled", P["surf"])],
          foreground=[("disabled", P["muted"])])
    for name, col in (("Go", P["sage"]), ("Stop", P["clay"]),
                      ("Warn", P["sand"]), ("On", P["sage"])):
        s.configure(name + ".TButton", background=col, foreground=P["deep"])
        s.map(name + ".TButton", background=[("active", col), ("disabled", P["surf"])],
              foreground=[("disabled", P["muted"])])
    s.configure("TCheckbutton", background=P["bg"], foreground=P["ink"], font=f)
    s.map("TCheckbutton", background=[("active", P["bg"])])
    s.configure("TNotebook", background=P["bg"], borderwidth=0)
    s.configure("TNotebook.Tab", background=P["surf"], foreground=P["muted"],
                padding=(10, 4), font=font(cfg, -1))
    s.map("TNotebook.Tab", background=[("selected", P["line"])],
          foreground=[("selected", P["ink"])])
    s.configure("Vertical.TScrollbar", background=P["surf"],
                troughcolor=P["bg"], arrowcolor=P["ink"])
    root.configure(bg=P["bg"])
    root.option_add("*Font", f)
    _walk(root, cfg)


def _walk(w, cfg):
    cls = w.winfo_class()
    try:
        if cls in ("Label", "Button", "Checkbutton", "Menubutton"):
            w.configure(bg=P["bg"], fg=P["ink"], font=font(cfg))
        elif cls == "Text":
            w.configure(bg=P["deep"], fg=P["ink"], font=font(cfg, -1, mono=True),
                        insertbackground=P["ink"])
        elif cls == "Canvas":
            w.configure(bg=P["bg"])
        elif cls == "Toplevel":
            w.configure(bg=P["bg"])
        elif cls == "Scale":
            w.configure(bg=P["bg"], fg=P["ink"], troughcolor=P["surf"],
                        highlightthickness=0, font=font(cfg, -1))
    except tk.TclError:
        pass
    for c in w.winfo_children():
        _walk(c, cfg)
