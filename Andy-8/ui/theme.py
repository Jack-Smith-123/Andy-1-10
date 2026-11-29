from tkinter import ttk
from ui import tokens
from ui.tokens import P, font, pad


def apply(root, cfg):
    tokens.set_theme(cfg["app"].get("theme", "andy"))
    tokens.resize(cfg)
    root.configure(bg=P["bg"])
    s = ttk.Style(root)
    s.theme_use("clam")
    f, fs = font(cfg), font(cfg, -1)
    p = pad(cfg)
    s.configure(".", background=P["bg"], foreground=P["fg"], fieldbackground=P["surf"],
                bordercolor=P["line"], lightcolor=P["surf"], darkcolor=P["surf"],
                troughcolor=P["panel"], focuscolor=P["blue"])
    s.configure("TFrame", background=P["bg"])
    s.configure("TLabel", background=P["bg"], foreground=P["fg"], font=f)
    s.configure("Dim.TLabel", background=P["bg"], foreground=P["muted"], font=fs)
    s.configure("Head.TLabel", background=P["bg"], foreground=P["sage"],
                font=font(cfg, 0, True))
    s.configure("TButton", background=P["surf"], foreground=P["fg"], borderwidth=0,
                padding=p, font=f, anchor="center")
    s.map("TButton", background=[("active", P["line"])])
    for name, bg, fg, pd, fnt, anc in (
        ("Go", P["sage_bg"], P["sage"], p + 3, font(cfg, 2, True), "center"),
        ("Stop", P["clay_bg"], P["clay"], p + 3, font(cfg, 2, True), "center"),
        ("Dump", P["blue_bg"], P["blue"], p + 3, font(cfg, 2, True), "center"),
        ("Rec", P["clay_bg"], P["clay"], p + 3, font(cfg, 2, True), "center"),
        ("Cls", P["surf"], P["muted"], p, font(cfg, 1, True), "center"),
        ("CalmOn", P["sage_bg"], P["sage"], p, font(cfg, 1, True), "center"),
        ("BiteOn", P["clay_bg"], P["clay"], p, font(cfg, 1, True), "center"),
        ("Auto", P["sand_bg"], P["sand"], p, font(cfg, 1, True), "center"),
        ("CheckOff", P["surf"], P["muted"], p - 1, font(cfg, 0, True), "w"),
        ("CheckOn", P["sage_bg"], P["sage"], p - 1, font(cfg, 0, True), "w"),
        ("Danger", P["clay_bg"], P["clay"], p - 2, font(cfg, 0, True), "center"),
        ("Good", P["sage_bg"], P["sage"], p - 2, font(cfg, 0, True), "center"),
        ("Mini", P["panel"], P["muted"], max(2, p - 3), fs, "center"),
        ("MiniOn", P["blue_bg"], P["blue"], max(2, p - 3), font(cfg, -1, True), "center"),
        ("Apply", P["sage_bg"], P["sage"], p - 1, font(cfg, 0, True), "center")):
        s.configure(name + ".TButton", background=bg, foreground=fg, borderwidth=0,
                    padding=pd, font=fnt, anchor=anc)
        s.map(name + ".TButton", background=[("active", P["line"])],
              foreground=[("active", P["fg"])])
    s.configure("TCheckbutton", background=P["bg"], foreground=P["fg"], font=f,
                padding=p - 2)
    s.map("TCheckbutton", background=[("active", P["bg"])],
          foreground=[("active", P["sage"])])
    for opt, val in (("indicatorbackground", P["surf"]), ("indicatorcolor", P["surf"]),
                     ("indicatorforeground", P["sage"]), ("indicatormargin", 5),
                     ("indicatorsize", 15), ("indicatorrelief", "flat")):
        try:
            s.configure("TCheckbutton", **{opt: val})
        except Exception:
            pass
    s.configure("TRadiobutton", background=P["bg"], foreground=P["fg"], font=f)
    s.configure("TNotebook", background=P["bg"], borderwidth=0, tabmargins=(4, 4, 0, 0))
    s.configure("TNotebook.Tab", background=P["panel"], foreground=P["muted"],
                padding=(14, p - 1), font=font(cfg, 0, True))
    s.map("TNotebook.Tab", background=[("selected", P["surf"])],
          foreground=[("selected", P["fg"])])
    s.configure("Treeview", background=P["panel"], fieldbackground=P["panel"],
                foreground=P["fg"], borderwidth=0,
                rowheight=int(cfg["app"]["font"] * 2 + 8), font=font(cfg, 0, mono=True))
    s.configure("Treeview.Heading", background=P["surf"], foreground=P["muted"],
                borderwidth=0, padding=(4, p - 3), font=font(cfg, -1, True))
    s.map("Treeview", background=[("selected", P["sel"])], foreground=[("selected", P["fg"])])
    s.map("Treeview.Heading", background=[("active", P["line"])])
    s.configure("TScrollbar", background=P["surf"], troughcolor=P["bg"],
                bordercolor=P["bg"], arrowcolor=P["muted"], borderwidth=0, width=12)
    s.map("TScrollbar", background=[("active", P["line"])])
    s.configure("Andy.TCombobox", fieldbackground=P["surf"], background=P["surf"],
                foreground=P["fg"], arrowcolor=P["muted"], bordercolor=P["line"],
                lightcolor=P["surf"], darkcolor=P["surf"], padding=p - 3)
    s.map("Andy.TCombobox", fieldbackground=[("readonly", P["surf"])],
          foreground=[("readonly", P["fg"])])
    root.option_add("*TCombobox*Listbox.background", P["panel"])
    root.option_add("*TCombobox*Listbox.foreground", P["fg"])
    root.option_add("*TCombobox*Listbox.selectBackground", P["sel"])
    return s
