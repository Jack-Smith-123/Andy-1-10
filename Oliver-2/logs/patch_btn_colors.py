p = "ui/themes.py"
s = open(p, encoding="utf-8").read()
assert "BTN-COLORS v9" not in s, "уже пропатчено"
a = 'SWATCH = ("bg", "surf", "accent", "sage", "clay")'
assert s.count(a) == 1, "якорь SWATCH"
s = s.replace(a, a + '\n_lighten = lambda h, k: "#%02x%02x%02x" % tuple(min(255, int(int(str(h).lstrip("#")[i:i+2], 16) * k)) for i in (0, 2, 4))  # BTN-COLORS v9', 1)
b = '    s.configure("TNotebook.Tab", background=P["surf"]'
assert s.count(b) == 1, "якорь Notebook.Tab"
L = [
'    ub = cfg.get("ui_buttons") or {}  # BTN-COLORS v9',
'    idle = ub.get("idle") or _lighten(P.get("surf", "#1d2126"), 1.20)',
'    hov = ub.get("hover") or _lighten(idle, 1.25)',
'    act = ub.get("active") or P.get("sage", "#8fc9a9")',
'    wrn = ub.get("warn") or P.get("sand", "#d9b26a")',
'    ink = P.get("ink", "#e8e8e8")',
'    deep = P.get("deep", "#0e1116")',
'    s.configure("TButton", background=idle)',
'    s.map("TButton", background=[("disabled", idle), ("pressed", hov), ("active", hov)])',
'    s.configure("Mute.TButton", background=idle, bordercolor=idle, foreground=ink)',
'    s.map("Mute.TButton", background=[("disabled", idle), ("pressed", hov), ("active", hov)])',
'    s.configure("Stop.TButton", background=idle, bordercolor=idle, foreground=ink)',
'    s.map("Stop.TButton", background=[("disabled", idle), ("pressed", hov), ("active", hov)])',
'    s.configure("Go.TButton", background=act, bordercolor=act, foreground=deep)',
'    s.map("Go.TButton", background=[("disabled", idle), ("active", act)])',
'    s.configure("On.TButton", background=act, bordercolor=act, foreground=deep)',
'    s.map("On.TButton", background=[("disabled", idle), ("active", act)])',
'    s.configure("Warn.TButton", background=wrn, bordercolor=wrn, foreground=deep)',
'    s.map("Warn.TButton", background=[("disabled", idle), ("active", wrn)])',
'']
s = s.replace(b, "\n".join(L) + b, 1)
open(p, "w", encoding="utf-8").write(s)
print("✅ BTN-COLORS v9: серый = surf+20%, зелёный = активна")
