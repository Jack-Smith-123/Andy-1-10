import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "app/loop.py"
s = open(p, encoding="utf-8").read()
if "OLIVER-LOOP v7" in s:
    print(p, ": уже — пропускаю"); raise SystemExit(0)
def rep(old, new, name):
    global s
    assert s.count(old) == 1, "loop: %s (найдено %d)" % (name, s.count(old))
    s = s.replace(old, new, 1)
rep("OLIVER-LOOP v6.4:", "OLIVER-LOOP v7:", "header")
rep("from vision import engine\n", "from vision import engine, scan\n", "import scan")
OLD = '''                else:
                    try:
                        r = engine.analyze(im, self.cfg)
                    except Exception as e:
                        r = None
                        self.bus.log("vision", "детектор: %s" % e, "err")
                w2 = time.perf_counter()
                if r is not None:
                    r.pop("arr", None)
                    if self.mode == "scan" and self.geom and not self._gate_off:
                        g = self.geom
                        if not ray.inside(reg["left"] + int(r["cx"]), reg["top"] + int(r["by"]),
                                          g["cx"], g["cy"], g["ux"], g["uy"],
                                          g["d0"], g["d1"], g["width"]):
                            if self._out_since is None:
                                self._out_since = t_ms
                            give = float(self.cfg.get("ray", {}).get("give_ms", 1200))
                            if t_ms - self._out_since >= give:
                                self._gate_off = True
                                self.bus.log("vision", "коридор пуст %.0f мс — ищу по всему окну"
                                             % (t_ms - self._out_since), "warn")
                            else:
                                self.outside += 1
                                r = None
                        else:
                            self._out_since = None
                if self.mode == "scan" and r is not None and bool(r.get("bite")):
                    # красный БЕЗ белого = дерево/UI/берег, не покоящийся поплавок
                    self.scenery += 1
                    r = None
                self._r_now = r'''
NEW = '''                elif self.mode == "scan":
                    cands = scan.candidates(im, self.cfg)
                    calm = [c for c in cands if not bool(c.get("bite"))]
                    self.scenery += len(cands) - len(calm)
                    r = None
                    if calm:
                        if self.geom and not self._gate_off:
                            g = self.geom
                            ins = [c for c in calm
                                   if ray.inside(reg["left"] + int(c["cx"]), reg["top"] + int(c["by"]),
                                                 g["cx"], g["cy"], g["ux"], g["uy"],
                                                 g["d0"], g["d1"], g["width"])]
                            if ins:
                                r = ins[0]; self._out_since = None
                            else:
                                if self._out_since is None:
                                    self._out_since = t_ms
                                give = float(self.cfg.get("ray", {}).get("give_ms", 1200))
                                if t_ms - self._out_since >= give:
                                    self._gate_off = True
                                    self.bus.log("vision", "коридор пуст %.0f мс — ищу по всему окну"
                                                 % (t_ms - self._out_since), "warn")
                                    r = calm[0]
                                else:
                                    self.outside += 1
                        else:
                            r = calm[0]
                else:
                    try:
                        r = engine.analyze(im, self.cfg)
                    except Exception as e:
                        r = None
                        self.bus.log("vision", "детектор: %s" % e, "err")
                w2 = time.perf_counter()
                if r is not None:
                    r.pop("arr", None)
                self._r_now = r'''
rep(OLD, NEW, "scan candidate pick")
open(p, "w", encoding="utf-8").write(s)
print(p, ": пропатчен")
