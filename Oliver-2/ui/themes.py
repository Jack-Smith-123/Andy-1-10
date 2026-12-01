"""OLIVER-THEMES v2.1: палитры + полное тёмное оформление.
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
_lighten = lambda h, k: "#%02x%02x%02x" % tuple(min(255, int(int(str(h).lstrip("#")[i:i+2], 16) * k)) for i in (0, 2, 4))  # BTN-COLORS v9


def tokens_of(cfg):
    return THEMES.get(cfg["app"].get("theme", "oliver"), THEMES["oliver"])


def apply(root, cfg):
    P.clear()
    P.update(tokens_of(cfg))
    _styles(root, cfg)
    _palette(root)
    root.configure(bg=P.get("bg", "#14181d"))
    paint(root, cfg)


def _styles(root, cfg):
    s = ttk.Style(root)
    try:
        s.theme_use("clam")
    except tk.TclError:
        pass
    f = font(cfg)
    s.configure(".", background=P.get("bg", "#14181d"), foreground=P.get("ink", "#e8e8e8"), font=f,
                bordercolor=P["line"], lightcolor=P.get("bg", "#14181d"), darkcolor=P.get("bg", "#14181d"),
                troughcolor=P["surf"], focuscolor=P.get("accent", "#5aa0d6"))
    s.configure("TFrame", background=P.get("bg", "#14181d"))
    s.configure("TLabelframe", background=P.get("bg", "#14181d"), bordercolor=P["line"])
    s.configure("TLabelframe.Label", background=P.get("bg", "#14181d"), foreground=P.get("muted", "#8a8f98"))
    s.configure("TLabel", background=P.get("bg", "#14181d"), foreground=P.get("ink", "#e8e8e8"), font=f)
    s.configure("Dim.TLabel", foreground=P.get("muted", "#8a8f98"), font=font(cfg, -1))
    s.configure("Head.TLabel", foreground=P.get("accent", "#5aa0d6"), font=f)
    s.configure("Status.TLabel", foreground=P.get("sage", "#8fc9a9"), font=font(cfg, 0, mono=True))
    s.configure("TButton", background=P["surf"], foreground=P.get("ink", "#e8e8e8"), font=f,
                padding=(8, 5), relief="flat", bordercolor=P["line"], focusthickness=0)
    s.map("TButton",
          background=[("disabled", P["surf"]), ("pressed", P["line"]), ("active", P["line"])],
          foreground=[("disabled", P.get("muted", "#8a8f98"))])
    for name, col in (("Go", P.get("sage", "#8fc9a9")), ("Stop", P.get("steel", "#8a97a6")),
                      ("Warn", P.get("sand", "#d9b26a")), ("On", P.get("sage", "#8fc9a9")), ("Mute", P.get("steel", "#8a97a6"))):  # UI-COLORS v7
        s.configure(name + ".TButton", background=col, foreground=P.get("deep", "#0e1116"),
                    bordercolor=col, focusthickness=0)
        s.map(name + ".TButton",
              background=[("disabled", P["surf"]), ("active", col)],
              foreground=[("disabled", P.get("muted", "#8a8f98"))])
    s.configure("TCheckbutton", background=P.get("bg", "#14181d"), foreground=P.get("ink", "#e8e8e8"), font=f)
    s.map("TCheckbutton", background=[("active", P.get("bg", "#14181d"))],
          foreground=[("disabled", P.get("muted", "#8a8f98"))])
    s.configure("TRadiobutton", background=P.get("bg", "#14181d"), foreground=P.get("ink", "#e8e8e8"), font=f)
    s.map("TRadiobutton", background=[("active", P.get("bg", "#14181d"))])
    s.configure("TNotebook", background=P.get("bg", "#14181d"), borderwidth=0, tabmargins=(2, 2, 2, 0))
    ub = cfg.get("ui_buttons") or {}  # BTN-COLORS v9
    idle = ub.get("idle") or _lighten(P.get("surf", "#1d2126"), 1.20)
    hov = ub.get("hover") or _lighten(idle, 1.25)
    act = ub.get("active") or P.get("sage", "#8fc9a9")
    wrn = ub.get("warn") or P.get("sand", "#d9b26a")
    ink = P.get("ink", "#e8e8e8")
    deep = P.get("deep", "#0e1116")
    s.configure("TButton", background=idle)
    s.map("TButton", background=[("disabled", idle), ("pressed", hov), ("active", hov)])
    s.configure("Mute.TButton", background=idle, bordercolor=idle, foreground=ink)
    s.map("Mute.TButton", background=[("disabled", idle), ("pressed", hov), ("active", hov)])
    s.configure("Stop.TButton", background=idle, bordercolor=idle, foreground=ink)
    s.map("Stop.TButton", background=[("disabled", idle), ("pressed", hov), ("active", hov)])
    s.configure("Go.TButton", background=act, bordercolor=act, foreground=deep)
    s.map("Go.TButton", background=[("disabled", idle), ("active", act)])
    s.configure("On.TButton", background=act, bordercolor=act, foreground=deep)
    s.map("On.TButton", background=[("disabled", idle), ("active", act)])
    s.configure("Warn.TButton", background=wrn, bordercolor=wrn, foreground=deep)
    s.map("Warn.TButton", background=[("disabled", idle), ("active", wrn)])
    s.configure("TNotebook.Tab", background=P["surf"], foreground=P.get("muted", "#8a8f98"),
                padding=(10, 4), font=font(cfg, -1), bordercolor=P["line"])
    s.map("TNotebook.Tab",
          background=[("selected", P["line"]), ("active", P["line"])],
          foreground=[("selected", P.get("ink", "#e8e8e8")), ("active", P.get("ink", "#e8e8e8"))])
    for o in ("Vertical", "Horizontal"):
        s.configure(o + ".TScrollbar", background=P["surf"], troughcolor=P.get("deep", "#0e1116"),
                    arrowcolor=P.get("muted", "#8a8f98"), bordercolor=P.get("bg", "#14181d"), gripcount=0)
        s.map(o + ".TScrollbar", background=[("active", P["line"])])
    s.configure("TEntry", fieldbackground=P.get("deep", "#0e1116"), foreground=P.get("ink", "#e8e8e8"),
                insertcolor=P.get("ink", "#e8e8e8"), bordercolor=P["line"])
    s.configure("TCombobox", fieldbackground=P.get("deep", "#0e1116"), background=P["surf"],
                foreground=P.get("ink", "#e8e8e8"), arrowcolor=P.get("ink", "#e8e8e8"), bordercolor=P["line"])
    s.map("TCombobox", fieldbackground=[("readonly", P.get("deep", "#0e1116"))])
    s.configure("TSpinbox", fieldbackground=P.get("deep", "#0e1116"), foreground=P.get("ink", "#e8e8e8"),
                arrowcolor=P.get("ink", "#e8e8e8"), bordercolor=P["line"])
    s.configure("TProgressbar", background=P.get("sage", "#8fc9a9"), troughcolor=P.get("deep", "#0e1116"),
                bordercolor=P.get("bg", "#14181d"))
    s.configure("TSeparator", background=P["line"])
    s.configure("TPanedwindow", background=P.get("bg", "#14181d"))
    s.configure("TScale", background=P["surf"], troughcolor=P.get("deep", "#0e1116"))
    s.configure("Treeview", background=P.get("deep", "#0e1116"), fieldbackground=P.get("deep", "#0e1116"),
                foreground=P.get("ink", "#e8e8e8"), bordercolor=P["line"])
    s.configure("Treeview.Heading", background=P["surf"], foreground=P.get("muted", "#8a8f98"))
    s.map("Treeview", background=[("selected", P["line"])],
          foreground=[("selected", P.get("ink", "#e8e8e8"))])


def _palette(root):
    root.tk_setPalette(background=P.get("bg", "#14181d"), foreground=P.get("ink", "#e8e8e8"),
                       activeBackground=P["line"], activeForeground=P.get("ink", "#e8e8e8"),
                       highlightBackground=P["line"], highlightColor=P.get("accent", "#5aa0d6"),
                       insertBackground=P.get("ink", "#e8e8e8"), selectBackground=P.get("accent", "#5aa0d6"),
                       selectForeground=P.get("deep", "#0e1116"), troughColor=P["surf"])
    for pat, val in (
        ("*Frame.background", P.get("bg", "#14181d")), ("*Toplevel.background", P.get("bg", "#14181d")),
        ("*Canvas.background", P.get("bg", "#14181d")), ("*Text.background", P.get("deep", "#0e1116")),
        ("*Text.foreground", P.get("ink", "#e8e8e8")), ("*Text.insertBackground", P.get("ink", "#e8e8e8")),
        ("*Text.selectBackground", P.get("accent", "#5aa0d6")), ("*Text.selectForeground", P.get("deep", "#0e1116")),
        ("*Entry.background", P.get("deep", "#0e1116")), ("*Entry.foreground", P.get("ink", "#e8e8e8")),
        ("*Listbox.background", P.get("deep", "#0e1116")), ("*Listbox.foreground", P.get("ink", "#e8e8e8")),
        ("*Menu.background", P["surf"]), ("*Menu.foreground", P.get("ink", "#e8e8e8")),
        ("*Menu.activeBackground", P["line"]), ("*Menu.activeForeground", P.get("ink", "#e8e8e8")),
        ("*Scale.background", P.get("bg", "#14181d")), ("*Scale.troughColor", P["surf"]),
        ("*Scrollbar.background", P["surf"]), ("*Scrollbar.troughColor", P.get("deep", "#0e1116")),
        ("*tearOff", 0),
    ):
        root.option_add(pat, val)


def paint(w, cfg):
    cls = w.winfo_class()
    try:
        if cls in ("Frame", "Toplevel", "Labelframe"):
            w.configure(bg=P.get("bg", "#14181d"))
        elif cls in ("Label", "Message"):
            w.configure(bg=P.get("bg", "#14181d"), fg=P.get("ink", "#e8e8e8"), font=font(cfg))
        elif cls in ("Button", "Checkbutton", "Radiobutton", "Menubutton"):
            w.configure(bg=P["surf"], fg=P.get("ink", "#e8e8e8"), font=font(cfg),
                        activebackground=P["line"], activeforeground=P.get("ink", "#e8e8e8"),
                        highlightthickness=0)
        elif cls == "Text":
            w.configure(bg=P.get("deep", "#0e1116"), fg=P.get("ink", "#e8e8e8"), font=font(cfg, -1, mono=True),
                        insertbackground=P.get("ink", "#e8e8e8"), selectbackground=P.get("accent", "#5aa0d6"),
                        selectforeground=P.get("deep", "#0e1116"), highlightthickness=0, bd=0)
        elif cls == "Canvas":
            w.configure(bg=P.get("bg", "#14181d"))
        elif cls == "Scale":
            w.configure(bg=P.get("bg", "#14181d"), fg=P.get("ink", "#e8e8e8"), troughcolor=P["surf"],
                        activebackground=P.get("accent", "#5aa0d6"), highlightthickness=0,
                        font=font(cfg, -1))
        elif cls == "Listbox":
            w.configure(bg=P.get("deep", "#0e1116"), fg=P.get("ink", "#e8e8e8"), selectbackground=P.get("accent", "#5aa0d6"),
                        selectforeground=P.get("deep", "#0e1116"), highlightthickness=0, bd=0)
        elif cls == "Entry":
            w.configure(bg=P.get("deep", "#0e1116"), fg=P.get("ink", "#e8e8e8"), insertbackground=P.get("ink", "#e8e8e8"),
                        highlightthickness=1, highlightbackground=P["line"],
                        highlightcolor=P.get("accent", "#5aa0d6"), bd=0)
        elif cls == "Menu":
            w.configure(bg=P["surf"], fg=P.get("ink", "#e8e8e8"), activebackground=P["line"],
                        activeforeground=P.get("ink", "#e8e8e8"), bd=0)
    except tk.TclError:
        pass
    for c in w.winfo_children():
        paint(c, cfg)
# NEUTRAL-UI v6: Stop.TButton = сине-серый вместо красного
