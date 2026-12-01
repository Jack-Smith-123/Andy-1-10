import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "tools/cycle_live.py"
src = open(p, encoding="utf-8").read()
if "PROBE-LOG v7" in src:
    print("уже пропатчен — пропускаю"); raise SystemExit(0)
OLD = '''        elif state == "PROBE":
            try:
                g = mini.read(cap.grab(reg), det)
            except Exception:
                g = None
'''
NEW = '''        elif state == "PROBE":
            # PROBE-LOG v7: telemetriya kadra i otveta chitatelya, povedenie to zhe
            _pf = cap.grab(reg)
            try:
                g = mini.read(_pf, det)
                _err = ""
            except Exception as e:
                g = None
                _err = " ERR %s: %s" % (type(e).__name__, e)
            _pn = globals().get("_probe_n", 0)
            globals()["_probe_n"] = _pn + 1
            _pd = time.monotonic() - probe_t0
            say("PROBE %.2fs #%d: %s%s" % (_pd, _pn,
                "g=None" if g is None else
                "zw=%s mk=%s fish=%s prog=%s" % (g.get("zw"),
                    g.get("marker") is not None,
                    g.get("fish") is not None, g.get("prog")), _err))
            if _pn < 4 or _pd > probe_max_s:
                import os as _o
                _r = getattr(config, "ROOT", _o.path.expanduser("~/Apps/Oliver-1"))
                _d = _o.path.join(_r, "logs", "probe")
                _o.makedirs(_d, exist_ok=True)
                _pf.save(_o.path.join(_d, "s%d_t%d.png" % (stat["strikes"], _pn)))
'''
assert src.count(OLD) == 1, "якорь PROBE не найден ровно один раз"
src = src.replace(OLD, NEW, 1)
A = '            probe_t0 = time.monotonic()\n            state = "PROBE"'
assert src.count(A) == 1, "якорь STRIKE->PROBE не найден"
src = src.replace(A, A + '\n            globals()["_probe_n"] = 0  # PROBE-LOG v7', 1)
src = src.replace("OLIVER-CYCLE-LIVE v6", "OLIVER-CYCLE-LIVE v7", 1)
src = src.replace("цикл-живой v6", "цикл-живой v7", 1)
assert "PROBE-LOG v7" in src
open(p, "w", encoding="utf-8").write(src)
print("пропатчен: PROBE-LOG v7")
