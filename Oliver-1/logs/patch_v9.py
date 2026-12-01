import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "tools/cycle_live.py"
src = open(p, encoding="utf-8").read()
if "PAUSES-OFF v9" in src:
    print("уже пропатчен — пропускаю"); raise SystemExit(0)
PAIRS = [
    ('                        to_pause("серия без рыбы")',
     '                        state = "CAST"  # PAUSES-OFF v9'),
    ('                    to_pause("поплавок не находится")',
     '                    state = "CAST"  # PAUSES-OFF v9'),
    ('''                    else:
                        state = "CAST"
                    time.sleep(1.0)''',
     '''                    else:
                        state = "CAST"
                    time.sleep(0.2)  # PAUSES-OFF v9'''),
    ('''                else:
                    state = "CAST"
                time.sleep(0.8)''',
     '''                else:
                    state = "CAST"
                time.sleep(0.2)  # PAUSES-OFF v9'''),
]
for old, new in PAIRS:
    assert src.count(old) == 1, "якорь не найден: " + old[:50]
    src = src.replace(old, new, 1)
src = src.replace("OLIVER-CYCLE-LIVE v8", "OLIVER-CYCLE-LIVE v9", 1)
src = src.replace("цикл-живой v8", "цикл-живой v9", 1)
assert "PAUSES-OFF v9" in src
open(p, "w", encoding="utf-8").write(src)
print("пропатчен: PAUSES-OFF v9 (длинные паузы сняты)")
