p = "ui/main_window.py"
src = open(p, encoding="utf-8").read()
assert "NEUTRAL-UI v6" not in src, "уже пропатчено"
a = '"""OLIVER-MAIN v5.1: F1 старт/стоп, F2 режим, F3 паника (XRecord, игру не трогаем).'
assert src.count(a) == 1, "якорь 1"; src = src.replace(a, '"""OLIVER-MAIN v6 NEUTRAL-UI: F1 старт/стоп, F2 ждать/действовать, F3 рыбалка, паника shift+F4.', 1)
a = 'Красная полоса = боевой режим.'
assert src.count(a) == 1, "якорь 2"; src = src.replace(a, 'Спокойная серая полоса = боевой режим.', 1)
a = 'text="F1 старт/стоп · F2 режим · F3 паника · луч и зона — в ПРЕВЬЮ").pack('
assert src.count(a) == 1, "якорь 3"; src = src.replace(a, 'text="F1 старт/стоп · F2 ждать/действовать · F3 рыбалка · паника shift+F4").pack(  # NEUTRAL-UI v6', 1)
a = 'text=("БОЕВОЙ РЕЖИМ · кликов %d%s · F3 паника"'
assert src.count(a) == 1, "якорь 4"; src = src.replace(a, 'text=("БОЕВОЙ РЕЖИМ · кликов %d%s · паника shift+F4"', 1)
a = 'fg=P["deep"] if armed else P["muted"],'
assert src.count(a) == 1, "якорь 5"; src = src.replace(a, 'fg=P.get("ink", "#e8e8e8") if armed else P["muted"],  # NEUTRAL-UI v6', 1)
a = 'bg=P["clay"] if armed else P["bg"],'
assert src.count(a) == 1, "якорь 6"; src = src.replace(a, 'bg=P.get("steel", "#3f4a57") if armed else P["bg"],  # NEUTRAL-UI v6', 1)
a = 'ВКЛЮЧЕНЫ · лимит %s · F3 паника"'
assert src.count(a) == 1, "якорь 7"; src = src.replace(a, 'ВКЛЮЧЕНЫ · лимит %s · паника shift+F4"', 1)
open(p, "w", encoding="utf-8").write(src)
print("✅ main_window: надписи честные, режимная полоса графитовая")
q = "ui/themes.py"
t = open(q, encoding="utf-8").read()
o = '("Stop", P.get("clay", "#c96a4a"))'
assert t.count(o) == 1, "якорь Stop в themes не найден"
t = t.replace(o, '("Stop", P.get("steel", "#8a97a6"))  # NEUTRAL-UI v6', 1)
open(q, "w", encoding="utf-8").write(t)
print("✅ themes: СТОП / ДЕЙСТВОВАТЬ / ИДЁТ теперь сине-серые")
