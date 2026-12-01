import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "tools/cycle_live.py"
src = open(p, encoding="utf-8").read()
if "ZW-BAND v14" in src:
    print("уже пропатчено — пропускаю"); raise SystemExit(0)
A = '    lock_min_n = int(c.get("lock_min_n", 30))  # LOCK-GATE v12'
assert src.count(A) == 1, "якорь lock_min_n не найден"
src = src.replace(A, A
 + '\n    zw_min = int(c.get("probe_zw_min", 120))  # ZW-BAND v14'
 + '\n    zw_max = int(c.get("probe_zw_max", 200))  # ZW-BAND v14', 1)
B = 'if g is not None and g.get("marker") is not None and g.get("prog") is not None and (g.get("zw") or 0) >= 100:  # PROBE-GATE v12'
assert src.count(B) == 2, "гейт PROBE ожидался в 2 местах, найдено %d" % src.count(B)
C = 'if g is not None and g.get("marker") is not None and g.get("prog") is not None and zw_min <= (g.get("zw") or 0) <= zw_max:  # ZW-BAND v14'
src = src.replace(B, C)
src = src.replace("OLIVER-CYCLE-LIVE v12", "OLIVER-CYCLE-LIVE v14", 1)
src = src.replace("цикл-живой v12", "цикл-живой v14", 1)
assert "ZW-BAND v14" in src
open(p, "w", encoding="utf-8").write(src)
print("✅ cycle_live: коридор ширины 120..200")
m = re.search(r'c = cfg\.get\("([a-z_]+)"', src)
sec = m.group(1) if m else None
print("секция конфига цикла:", sec)
q = "tools/runstat.py"
s = open(q, encoding="utf-8").read()
if "RUNSTAT-LOGS v1.2" not in s:
    o = 'for p in _new("logs/wet_*.txt", 6):'
    assert s.count(o) == 1, "якорь runstat не найден"
    n = ('_lp = glob.glob(os.path.join(ROOT, "logs/wet_*.txt")) + '
         'glob.glob(os.path.join(ROOT, "logs/test_last.log"))  # RUNSTAT-LOGS v1.2\n'
         'for p in sorted(_lp, key=os.path.getmtime)[-6:]:')
    s = s.replace(o, n, 1)
    open(q, "w", encoding="utf-8").write(s)
    print("✅ runstat: видит test_last.log")
if sec:
    from app import config
    cfg = config.load(); d = cfg.setdefault(sec, {})
    d["probe_zw_min"] = 120; d["probe_zw_max"] = 200
    config.save(cfg)
    print("✅ config[%s]: probe_zw_min=120 probe_zw_max=200" % sec)
