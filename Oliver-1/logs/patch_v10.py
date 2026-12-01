import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "tools/cycle_live.py"
src = open(p, encoding="utf-8").read()
if "MINIBOX-ABS v10" in src:
    print("уже пропатчен — пропускаю"); raise SystemExit(0)
PAIRS = [
    ('                mini_reg = minibox.box(g, mon_wh)  # TRACK-MINI v8',
     '                mini_reg = minibox.box(g, mon_wh, origin=(reg["left"], reg["top"]))  # MINIBOX-ABS v10'),
    ('                    mini_reg = minibox.box(gf, mon_wh)',
     '                    mini_reg = minibox.box(gf, mon_wh, origin=(reg["left"], reg["top"]))  # MINIBOX-ABS v10'),
]
for old, new in PAIRS:
    assert src.count(old) == 1, "якорь не найден: " + old[:50]
    src = src.replace(old, new, 1)
src = src.replace("OLIVER-CYCLE-LIVE v9", "OLIVER-CYCLE-LIVE v10", 1)
src = src.replace("цикл-живой v9", "цикл-живой v10", 1)
assert "MINIBOX-ABS v10" in src
open(p, "w", encoding="utf-8").write(src)
print("пропатчен: MINIBOX-ABS v10")
