import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "act/verify.py"
s = open(p, encoding="utf-8").read()
if "max_h" in s:
    print(p, ": уже — пропускаю")
else:
    a = "def band(arr, min_row=40, min_h=4, min_w=60, max_w=0):"
    b = "    if best is None or (best[1] - best[0]) < int(min_h):"
    assert s.count(a) == 1 and s.count(b) == 1, "verify: якоря не найдены"
    s = s.replace(a, "def band(arr, min_row=40, min_h=4, min_w=60, max_w=0, max_h=0):", 1)
    s = s.replace(b, "    if best is None or (best[1] - best[0]) < int(min_h) \\\n"
                     "            or (int(max_h) > 0 and (best[1] - best[0]) > int(max_h)):", 1)
    s = s.replace("OLIVER-VERIFY v1.1", "OLIVER-VERIFY v1.2", 1)
    open(p, "w", encoding="utf-8").write(s)
    print(p, ": пропатчен")

def edit(path, mark, pairs):
    s = open(path, encoding="utf-8").read()
    if mark in s:
        print(path, ": уже — пропускаю"); return
    for old, new in pairs:
        assert s.count(old) == 1, path + ": якорь: " + old[:60]
        s = s.replace(old, new, 1)
    open(path, "w", encoding="utf-8").write(s)
    print(path, ": пропатчен")
edit("ui/preview.py", "OLIVER-PREVIEW v6", [
    ("OLIVER-PREVIEW v5:", "OLIVER-PREVIEW v6:"),
    ('STATE_RU = {"calm": "покой", "bite": "под водой", "lost": "ПОТЕРЯ ЯКОРЯ",\n'
     '            "noise": "мелкий якорь", "mini": "МИНИ-ИГРА"}',
     'STATE_RU = {"calm": "покой", "bite": "под водой", "lost": "ПОТЕРЯ ЯКОРЯ",\n'
     '            "noise": "мелкий якорь", "mini": "МИНИ-ИГРА",\n'
     '            "aim": "ОЖИДАНИЕ ЗАБРОСА", "cast": "ЗАБРОС (полоса)"}'),
    ('        self.mode_lab.configure(text=MODE_RU.get(mode, mode))',
     '        cs = getattr(loop, "cast_state", "")\n'
     '        self.mode_lab.configure(text=MODE_RU.get(mode, mode) +\n'
     '                                (" · %s" % cs if mode == "scan" and cs else ""))'),
    ('        if mode != "scan" and reg is not None:',
     '        cb = getattr(loop, "_cast_bar", None)\n'
     '        if cb and cb.get("found") and mode == "scan" and base is not None:\n'
     '            bx0 = px0 + (cb["x0"] - b_reg["left"]) * z; by0 = py0 + (cb["y0"] - b_reg["top"]) * z\n'
     '            bx1 = px0 + (cb["x1"] - b_reg["left"]) * z; by1 = py0 + (cb["y1"] - b_reg["top"]) * z\n'
     '            c.create_rectangle(bx0, by0, bx1, by1, outline="#ff4040", width=2)\n'
     '            c.create_text(bx0, max(10, by0 - 8), anchor="w", fill="#ff4040",\n'
     '                          font=("DejaVu Sans Mono", 9, "bold"), text="ЗАБРОС")\n'
     '        if mode != "scan" and reg is not None:'),
])
edit("ui/main_window.py", "OLIVER-MAIN v5.1", [
    ("OLIVER-MAIN v5:", "OLIVER-MAIN v5.1:"),
    ('STATE_COLOR = {"calm": "sage", "bite": "clay", "lost": "sand", "noise": "muted", "mini": "accent"}',
     'STATE_COLOR = {"calm": "sage", "bite": "clay", "lost": "sand", "noise": "muted",\n'
     '               "mini": "accent", "aim": "deep", "cast": "clay"}'),
    ('STATE_RU = {"calm": "покой", "bite": "под водой", "lost": "ПОТЕРЯ ЯКОРЯ",\n'
     '            "noise": "мелкий якорь", "mini": "МИНИ-ИГРА"}',
     'STATE_RU = {"calm": "покой", "bite": "под водой", "lost": "ПОТЕРЯ ЯКОРЯ",\n'
     '            "noise": "мелкий якорь", "mini": "МИНИ-ИГРА",\n'
     '            "aim": "ждём заброс", "cast": "ЗАБРОС"}'),
])
from app import config
cfg = config.load()
cfg.setdefault("cast", {}).update({"roi_y0": 0.70, "roi_y1": 0.97, "roi_x0": 0.20, "roi_x1": 0.80,
    "min_row": 40, "min_h": 3, "max_h": 40, "min_w": 60, "gone_ms": 400, "hunt_ms": 8000})
cfg.setdefault("act", {}).setdefault("verify", {})["max_h"] = 60
config.save(cfg)
print("config: cast + verify.max_h=60")
