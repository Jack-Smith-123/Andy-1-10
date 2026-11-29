"""OLIVER-THEMES v2: палитры + полное тёмное оформление.
Единственное место с хексами. P обновляется НА МЕСТЕ.
apply(): ttk-стили + option-база (новые tk-виджеты рождаются тёмными)
+ проход всех живых окон. paint(w,cfg): точечная покраска новых вкладок.
"""
import tkinter as tk
from tkinter import ttk

from ui.tokens import P, font

THEMES = {
    "oliver": {
        "title": "Оливер (зелень)",
        "bg": "#14171a", "surf": "#1d2126", "line": "#2a3038",
        "ink": "#d8dde3", "muted": "#8a93a0", "sage": "#7fb069",
        "clay": "#d9825f", "sand": "#d9b26a", "accent": "#8fc9a9",
        "deep": "#0f1214",
    },
    "night": {
        "title": "Ночь (синяя)",
        "bg": "#12141c", "surf": "#1a1e2a", "line": "#272c3d",
        "ink": "#d7dcea", "muted": "#8590ab", "sage": "#7fb069",
        "clay": "#e07856", "sand": "#d9b26a", "accent": "#6fa8dc",
        "deep": "#0d0f16",
    },
    "coal": {
        "title": "Уголь (серая)",
        "bg": "#171717", "surf": "#212121", "line": "#303030",
        "ink": "#dddddd", "muted": "#909090", "sage": "#8fbf7f",
        "clay": "#d98a6a", "sand": "#d9b26a", "accent": "#b8b8b8",
        "deep": "#101010",
    },
}
SWATCH = ("bg", "surf", "accent", "sage", "clay")


def tokens_of(cfg):
    return THEMES.get(cfg["app"].get("theme", "oliver"), THEMES["oliver"])


def apply(root, cfg):
    P.clear()
    P.update(tokens_of(cfg))
    _styles(root, cfg)
    _palette(root)
    root.configure(bg=P["bg"])
    paint(root, cfg)


def _styles(root, cfg):
    s = ttk.Style(root)
    try:
        s.theme_use("clam")
    except tk.TclError:
        pass
    f = font(cfg)
    s.configure(".", background=P["bg"], foreground=P["ink"], font=f,
                bordercolor=P["line"], lightcolor=P["bg"], darkcolor=P["bg"],
                troughcolor=P["surf"], focuscolor=P["accent"])
    s.configure("TFrame", background=P["bg"])
    s.configure("TLabelframe", background=P["bg"], bordercolor=P["line"])
    s.configure("TLabelframe.Label", background=P["bg"], foreground=P["muted"])
    s.configure("TLabel", background=P["bg"], foreground=P["ink"], font=f)
    s.configure("Dim.TLabel", foreground=P["muted"], font=font(cfg, -1))
    s.configure("Head.TLabel", foreground=P["accent"], font=f)
    s.configure("Status.TLabel", foreground=P["sage"], font=font(cfg, 0, mono=True))
    s.configure("TButton", background=P["surf"], foreground=P["ink"], font=f,
                padding=(8, 5), relief="flat", bordercolor=P["line"], focusthickness=0)
    s.map("TButton",
          background=[("disabled", P["surf"]), ("pressed", P["line"]), ("active", P["line"])],
          foreground=[("disabled", P["muted"])])
    for name, col in (("Go", P["sage"]), ("Stop", P["clay"]),
                      ("Warn", P["sand"]), ("On", P["sage"])):
        s.configure(name + ".TButton", background=col, foreground=P["deep"],
                    bordercolor=col, focusthickness=0)
        s.map(name + ".TButton",
              background=[("disabled", P["surf"]), ("active", col)],
              foreground=[("disabled", P["muted"])])
    s.configure("TCheckbutton", background=P["bg"], foreground=P["ink"], font=f)
    s.map("TCheckbutton", background=[("active", P["bg"])],
          foreground=[("disabled", P["muted"])])
    s.configure("TRadiobutton", background=P["bg"], foreground=P["ink"], font=f)
    s.map("TRadiobutton", background=[("active", P["bg"])])
    s.configure("TNotebook", background=P["bg"], borderwidth=0, tabmargins=(2, 2, 2, 0))
    s.configure("TNotebook.Tab", background=P["surf"], foreground=P["muted"],
                padding=(10, 4), font=font(cfg, -1), bordercolor=P["line"])
    s.map("TNotebook.Tab",
          background=[("selected", P["line"]), ("active", P["line"])],
          foreground=[("selected", P["ink"]), ("active", P["ink"])])
    for o in ("Vertical", "Horizontal"):
        s.configure(o + ".TScrollbar", background=P["surf"], troughcolor=P["deep"],
                    arrowcolor=P["muted"], bordercolor=P["bg"], gripcount=0)
        s.map(o + ".TScrollbar", background=[("active", P["line"])])
    s.configure("TEntry", fieldbackground=P["deep"], foreground=P["ink"],
                insertcolor=P["ink"], bordercolor=P["line"])
    s.configure("TCombobox", fieldbackground=P["deep"], background=P["surf"],
                foreground=P["ink"], arrowcolor=P["ink"], bordercolor=P["line"])
    s.map("TCombobox", fieldbackground=[("readonly", P["deep"])])
    s.configure("TSpinbox", fieldbackground=P["deep"], foreground=P["ink"],
                arrowcolor=P["ink"], bordercolor=P["line"])
    s.configure("TProgressbar", background=P["sage"], troughcolor=P["deep"],
                bordercolor=P["bg"])
    s.configure("TSeparator", background=P["line"])
    s.configure("TPanedwindow", background=P["bg"])
    s.configure("TScale", background=P["surf"], troughcolor=P["deep"])
    s.configure("Treeview", background=P["deep"], fieldbackground=P["deep"],
                foreground=P["ink"], bordercolor=P["line"])
    s.configure("Treeview.Heading", background=P["surf"], foreground=P["muted"])
    s.map("Treeview", background=[("selected", P["line"])],
          foreground=[("selected", P["ink"])])


def _palette(root):
    root.tk_setPalette(background=P["bg"], foreground=P["ink"],
                       activeBackground=P["line"], activeForeground=P["ink"],
                       highlightBackground=P["line"], highlightColor=P["accent"],
                       insertBackground=P["ink"], selectBackground=P["accent"],
                       selectForeground=P["deep"], troughColor=P["surf"])
    for pat, val in (
        ("*Frame.background", P["bg"]), ("*Toplevel.background", P["bg"]),
        ("*Canvas.background", P["bg"]), ("*Text.background", P["deep"]),
        ("*Text.foreground", P["ink"]), ("*Text.insertBackground", P["ink"]),
        ("*Text.selectBackground", P["accent"]), ("*Text.selectForeground", P["deep"]),
        ("*Entry.background", P["deep"]), ("*Entry.foreground", P["ink"]),
        ("*Listbox.background", P["deep"]), ("*Listbox.foreground", P["ink"]),
        ("*Menu.background", P["surf"]), ("*Menu.foreground", P["ink"]),
        ("*Menu.activeBackground", P["line"]), ("*Menu.activeForeground", P["ink"]),
        ("*Scale.background", P["bg"]), ("*Scale.troughColor", P["surf"]),
        ("*Scrollbar.background", P["surf"]), ("*Scrollbar.troughColor", P["deep"]),
        ("*tearOff", 0),
    ):
        root.option_add(pat, val)


def paint(w, cfg):
    cls = w.winfo_class()
    try:
        if cls in ("Frame", "Toplevel", "Labelframe"):
            w.configure(bg=P["bg"])
        elif cls in ("Label", "Message"):
            w.configure(bg=P["bg"], fg=P["ink"], font=font(cfg))
        elif cls in ("Button", "Checkbutton", "Radiobutton", "Menubutton"):
            w.configure(bg=P["surf"], fg=P["ink"], font=font(cfg),
                        activebackground=P["line"], activeforeground=P["ink"],
                        highlightthickness=0)
        elif cls == "Text":
            w.configure(bg=P["deep"], fg=P["ink"], font=font(cfg, -1, mono=True),
                        insertbackground=P["ink"], selectbackground=P["accent"],
                        selectforeground=P["deep"], highlightthickness=0, bd=0)
        elif cls == "Canvas":
            w.configure(bg=P["bg"])
        elif cls == "Scale":
            w.configure(bg=P["bg"], fg=P["ink"], troughcolor=P["surf"],
                        activebackground=P["accent"], highlightthickness=0,
                        font=font(cfg, -1))
        elif cls == "Listbox":
            w.configure(bg=P["deep"], fg=P["ink"], selectbackground=P["accent"],
                        selectforeground=P["deep"], highlightthickness=0, bd=0)
        elif cls == "Entry":
            w.configure(bg=P["deep"], fg=P["ink"], insertbackground=P["ink"],
                        highlightthickness=1, highlightbackground=P["line"],
                        highlightcolor=P["accent"], bd=0)
        elif cls == "Menu":
            w.configure(bg=P["surf"], fg=P["ink"], activebackground=P["line"],
                        activeforeground=P["ink"], bd=0)
    except tk.TclError:
        pass
    for c in w.winfo_children():
        paint(c, cfg)
