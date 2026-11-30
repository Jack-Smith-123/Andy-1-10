import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "ui/preview.py"
s = open(p, encoding="utf-8").read()
if "OLIVER-PREVIEW v3.1" in s:
    print(p, ": уже — пропускаю")
else:
    pairs = [
        ("OLIVER-PREVIEW v3:", "OLIVER-PREVIEW v3.1:"),
        ('text="источник: %s · кадр %d×%d +%d+%d"',
         'text="фокус: %s · %d fps · кадр %d×%d +%d+%d"'),
        ('% (src, reg["width"], reg["height"],',
         '% (getattr(loop, "mode", "?"), getattr(loop, "fps_now", 0), reg["width"], reg["height"],'),
    ]
    for old, new in pairs:
        assert s.count(old) == 1, p + ": якорь: " + old[:50]
        s = s.replace(old, new, 1)
    open(p, "w", encoding="utf-8").write(s)
    print(p, ": пропатчен")
