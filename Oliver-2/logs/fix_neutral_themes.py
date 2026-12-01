p = "ui/themes.py"
src = open(p, encoding="utf-8").read()
a = '))  # NEUTRAL-UI v6,'
assert src.count(a) == 1, "сломанный якорь не найден"
src = src.replace(a, ')),', 1)
src = src.rstrip("\n") + "\n# NEUTRAL-UI v6: Stop.TButton = сине-серый вместо красного\n"
open(p, "w", encoding="utf-8").write(src)
print("✅ запятая возвращена, маркер отдельной строкой")
