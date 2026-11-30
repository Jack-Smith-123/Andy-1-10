"""OLIVER-PATCH v06: panic_key=F4 + исправленный знак геометрии в winfind."""
def edit(path, mark, pairs):
    src = open(path, encoding="utf-8").read()
    if mark in src:
        print(path, ": уже пропатчен — пропускаю")
        return
    for old, new in pairs:
        assert src.count(old) == 1, path + ": якорь не найден ровно один раз: " + old[:40]
        src = src.replace(old, new, 1)
    assert mark in src
    open(path, "w", encoding="utf-8").write(src)
    print(path, ": пропатчен")

edit("app/config.py", '"panic_key": "F4"', [
    ('"panic_key": "F8",', '"panic_key": "F4",'),
])
edit("act/winfind.py", "x, y = -int(t.x), -int(t.y)", [
    ("x, y = int(t.x), int(t.y)", "x, y = -int(t.x), -int(t.y)"),
])
from app import config
cfg = config.load()
cfg.setdefault("act", {})["panic_key"] = "F4"
config.save(cfg)
print("config.json: panic_key =", cfg["act"]["panic_key"])
