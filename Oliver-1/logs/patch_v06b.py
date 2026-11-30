import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def edit(path, mark, old, new):
    src = open(path, encoding="utf-8").read()
    if mark in src:
        print(path, ": уже — пропускаю"); return
    assert src.count(old) == 1, path + ": якорь не найден"
    open(path, "w", encoding="utf-8").write(src.replace(old, new, 1))
    print(path, ": пропатчен")
edit("app/config.py", '"panic_key": "Pause"', '"panic_key": "F4",', '"panic_key": "Pause",')
from app import config
cfg = config.load()
cfg.setdefault("act", {})["panic_key"] = "Pause"
config.save(cfg)
print("config.json: panic_key =", cfg["act"]["panic_key"])
