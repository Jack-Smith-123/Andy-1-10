import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "app/loop.py"
s = open(p, encoding="utf-8").read()
if "OLIVER-LOOP v6.3" in s:
    print(p, ": уже — пропускаю")
else:
    def rep(old, new, name):
        global s
        assert s.count(old) == 1, "loop: %s (найдено %d)" % (name, s.count(old))
        s = s.replace(old, new, 1)
    rep("OLIVER-LOOP v6.2:", "OLIVER-LOOP v6.3:", "header")
    rep("        self._gw = None; self._gw_ok = False; self._win = None; self._win_at = 0.0\n"
        "        self.pv_base = None; self._pv_at = 0.0",
        "        self._gw = None; self._gw_ok = False; self._win = None; self._win_at = 0.0\n"
        "        self.pv_base = None; self._pv_at = 0.0\n"
        "        self._gate_off = False; self._out_since = None", "init fields")
    rep('        self.mode = "scan"\n        self.pv_base = None; self._pv_at = 0.0\n'
        '        if self.focus is not None:',
        '        self.mode = "scan"\n        self.pv_base = None; self._pv_at = 0.0\n'
        '        self._gate_off = False; self._out_since = None\n'
        '        if self.focus is not None:', "start reset")
    rep('        if mode != prev:\n'
        '            self.bus.log("vision", "фокус: %s -> %s (%s)" % (prev, mode, self.focus.why), "ok")',
        '        if mode != prev:\n'
        '            self._gate_off = False; self._out_since = None\n'
        '            self.bus.log("vision", "фокус: %s -> %s (%s)" % (prev, mode, self.focus.why), "ok")', "rearm on mode change")
    OLD = ('                    if self.mode == "scan" and self.geom:\n'
           '                        g = self.geom\n'
           '                        if not ray.inside(reg["left"] + int(r["cx"]), reg["top"] + int(r["by"]),\n'
           '                                          g["cx"], g["cy"], g["ux"], g["uy"],\n'
           '                                          g["d0"], g["d1"], g["width"]):\n'
           '                            self.outside += 1\n'
           '                            r = None')
    NEW = ('                    if self.mode == "scan" and self.geom and not self._gate_off:\n'
           '                        g = self.geom\n'
           '                        if not ray.inside(reg["left"] + int(r["cx"]), reg["top"] + int(r["by"]),\n'
           '                                          g["cx"], g["cy"], g["ux"], g["uy"],\n'
           '                                          g["d0"], g["d1"], g["width"]):\n'
           '                            if self._out_since is None:\n'
           '                                self._out_since = t_ms\n'
           '                            give = float(self.cfg.get("ray", {}).get("give_ms", 1200))\n'
           '                            if t_ms - self._out_since >= give:\n'
           '                                self._gate_off = True\n'
           '                                self.bus.log("vision", "коридор пуст %.0f мс — ищу по всему окну"\n'
           '                                             % (t_ms - self._out_since), "warn")\n'
           '                            else:\n'
           '                                self.outside += 1\n'
           '                                r = None\n'
           '                        else:\n'
           '                            self._out_since = None')
    rep(OLD, NEW, "corridor fallback")
    open(p, "w", encoding="utf-8").write(s)
    print(p, ": пропатчен")
from app import config
cfg = config.load()
cfg.setdefault("ray", {})["give_ms"] = 1200
config.save(cfg)
print("config: ray.give_ms=1200")
