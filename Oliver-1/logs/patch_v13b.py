import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def edit(path, mark, pairs):
    s = open(path, encoding="utf-8").read()
    if mark in s: print(path, ": уже — пропускаю"); return
    for old, new in pairs:
        assert s.count(old) == 1, path + ": якорь: " + old[:60]
        s = s.replace(old, new, 1)
    open(path, "w", encoding="utf-8").write(s); print(path, ": пропатчен")

DYN = '''    ttk.Label(parent, text="ДИНАМИКА ФОКУСА (SCAN/TRACK/MINI)",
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
              text="Подтверждение клёва по времени (need_ms), не по кадрам —\\n"
                   "поведение не зависит от fps. Пороги детектора в пикселях, не меняем.").pack(
        anchor="w", padx=8, pady=(4, 8))
'''
edit("ui/tabs_bot/capture.py", "ДИНАМИКА ФОКУСА", [
    ('    ttk.Label(parent, style="Dim.TLabel", justify="left",\n'
     '              text="Большой кадр дороже',
     DYN + '    ttk.Label(parent, style="Dim.TLabel", justify="left",\n'
     '              text="Большой кадр дороже'),
])
edit("ui/preview.py", "OLIVER-PREVIEW v3.1", [
    ("OLIVER-PREVIEW v3:", "OLIVER-PREVIEW v3.1:"),
    ('        self.reg_lab.configure(text="источник: %s · кадр %d×%d +%d+%d"\n'
     '                               % (src, reg["width"], reg["height"],\n'
     '                                  reg["left"], reg["top"]))',
     '        self.reg_lab.configure(text="фокус: %s · %d fps · кадр %d×%d +%d+%d"\n'
     '                               % (getattr(loop, "mode", "?"), getattr(loop, "fps_now", 0),\n'
     '                                  reg["width"], reg["height"], reg["left"], reg["top"]))'),
])
