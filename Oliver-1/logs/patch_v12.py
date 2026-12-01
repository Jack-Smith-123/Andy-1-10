import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "tools/cycle_live.py"
src = open(p, encoding="utf-8").read()
if "LOCK-GATE v12" in src:
    print("уже пропатчен — пропускаю"); raise SystemExit(0)
old = '    probe_max_s = float(c.get("strike_probe_s", 1.6))'
assert src.count(old) == 1
src = src.replace(old, old + '\n    lock_min_n = int(c.get("lock_min_n", 30))  # LOCK-GATE v12', 1)
old = '                calm = [c for c in cands if not c["bite"]]'
assert src.count(old) == 1
src = src.replace(old,
    '                calm = [c for c in cands\n'
    '                        if not c["bite"] and c["n"] >= lock_min_n]  # LOCK-GATE v12', 1)
old = 'g is not None and g.get("marker") is not None and g.get("prog") is not None:  # PROBE-GATE v11'
assert src.count(old) == 2, "гейт PROBE должен быть в 2 местах"
src = src.replace(old,
    'g is not None and g.get("marker") is not None and g.get("prog") is not None\n'
    '                    and (g.get("zw") or 0) >= 100:  # PROBE-GATE v12')
src = src.replace("OLIVER-CYCLE-LIVE v11", "OLIVER-CYCLE-LIVE v12", 1)
src = src.replace("цикл-живой v11", "цикл-живой v12", 1)
assert "LOCK-GATE v12" in src
open(p, "w", encoding="utf-8").write(src)
print("cycle_live: LOCK-GATE + PROBE zw>=100")
q = "tools/runstat.py"
s = open(q, encoding="utf-8").read()
if "RUNSTAT-ABS v1.1" not in s:
    o = "    ray = None; rows = []\n    for ln in open(p, encoding=\"utf-8\", errors=\"replace\"):"
    assert s.count(o) == 1
    s = s.replace(o,
        "    ray = None; rows = []; offx = offy = 0; ver = 99  # RUNSTAT-ABS v1.1\n"
        "    for ln in open(p, encoding=\"utf-8\", errors=\"replace\"):\n"
        "        m = re.search(r\"захват: \\d+x\\d+\\+(\\d+)\\+(\\d+)\", ln)\n"
        "        if m: offx, offy = int(m.group(1)), int(m.group(2))\n"
        "        m = re.search(r\"цикл-живой v(\\d+)\", ln)\n"
        "        if m: ver = int(m.group(1))", 1)
    o = ("        if m and ray:\n"
         "            g = _geom(ray[0], ray[1], ray[2], ray[3], int(m.group(2)), int(m.group(3)))\n"
         "            if g: rows.append((float(m.group(1)), int(m.group(2)), int(m.group(3)), g))")
    assert s.count(o) == 1
    s = s.replace(o,
        "        if m and ray:\n"
        "            ax = int(m.group(2)) + (offx if ver < 8 else 0)\n"
        "            ay = int(m.group(3)) + (offy if ver < 8 else 0)\n"
        "            g = _geom(ray[0], ray[1], ray[2], ray[3], ax, ay)\n"
        "            if g: rows.append((float(m.group(1)), ax, ay, g))", 1)
    open(q, "w", encoding="utf-8").write(s)
    print("runstat: координаты старых логов приведены к экранным")
from app import config
cfg = config.load()
r = cfg.setdefault("ray", {})
print("луч было: d0=%s width=%s on=%s" % (r.get("d0"), r.get("width"), r.get("on")))
r["d0"] = 110
r["width"] = 90
r["on"] = True
config.save(cfg)
print("луч стало: d0=110 width=90 on=True")
