"""OLIVER-PATCH v03: rearm_ms в конфиг и вкладку + проверка повторных fire."""


def edit(path, mark, old, new):
    src = open(path, encoding="utf-8").read()
    if mark in src:
        print(path, ": уже пропатчен — пропускаю")
        return
    assert src.count(old) == 1, path + ": якорь не найден ровно один раз"
    out = src.replace(old, new, 1)
    assert mark in out
    open(path, "w", encoding="utf-8").write(out)
    print(path, ": пропатчен")


edit("app/config.py", '"rearm_ms": 1200',
     '"rearm_calm": 4, "min_n": 0,',
     '"rearm_calm": 4, "rearm_ms": 1200, "min_n": 0,')

edit("ui/tabs_bot/params.py", "rearm_ms (взвод)",
     '("rearm_calm", t["rearm_calm"]),',
     '("rearm_ms (взвод)", t.get("rearm_ms", 1200)),')

edit("tools/replay.py", "ПОВТОРНЫЕ FIRE ВНУТРИ",
     "    ok = (fp == 0 and hit == nb",
     '    multi = [(n, det[n][0].fires) for n in D\n'
     '             if D[n][0] == "bite" and det[n][0].fires > 1]\n'
     '    print("=== ПОВТОРНЫЕ FIRE ВНУТРИ ОДНОГО КЛЁВА (должно быть 0) ===")\n'
     '    if multi:\n'
     '        for n, k in multi:\n'
     '            print("  %-16s fire %d раз — ПЛОХО" % (n, k))\n'
     '    else:\n'
     '        print("  нет: каждый клёв = ровно 1 fire")\n'
     '    print("")\n'
     '    ok = (not multi and fp == 0 and hit == nb')
print("патч завершён")
