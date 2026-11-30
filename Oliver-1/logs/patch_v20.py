import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "app/loop.py"
s = open(p, encoding="utf-8").read()
if "OLIVER-LOOP v7.1" in s:
    print(p, ": уже — пропускаю")
else:
    old = ("                    calm = [c for c in cands if not bool(c.get(\"bite\"))]\n"
           "                    self.scenery += len(cands) - len(calm)")
    new = ("                    calm = cands  # SCAN v2: размер отфильтрован, calm-первыми\n"
           "                    self.scenery += 0")
    assert s.count(old) == 1, "loop: якорь calm не найден"
    s = s.replace(old, new, 1)
    s = s.replace("OLIVER-LOOP v7:", "OLIVER-LOOP v7.1:", 1)
    open(p, "w", encoding="utf-8").write(s)
    print(p, ": пропатчен")
from app import config
cfg = config.load()
cfg.setdefault("scan", {}).update({"max_n": 200, "min_n": 4})
config.save(cfg)
print("config: scan.max_n=200 min_n=4")
