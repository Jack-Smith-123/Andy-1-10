import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "app/loop.py"
s = open(p, encoding="utf-8").read()
if "OLIVER-LOOP v8" in s:
    print(p, ": уже — пропускаю"); raise SystemExit(0)
def rep(old, new, name):
    global s
    assert s.count(old) == 1, "loop: %s (найдено %d)" % (name, s.count(old))
    s = s.replace(old, new, 1)
rep("OLIVER-LOOP v7.1:", "OLIVER-LOOP v8:", "header")
rep("from vision import engine, scan\n", "from vision import engine, scan, castbar\n", "import castbar")
rep("        self._gate_off = False; self._out_since = None\n        self.scenery = 0",
    "        self._gate_off = False; self._out_since = None\n        self.scenery = 0\n"
    '        self.cast_state = "aim"; self._frozen = None\n'
    "        self._cast_gone = None; self._hunt_since = None; self._cast_bar = None", "init cast")
rep('        self.mode = "scan"\n        self._gate_off = False; self._out_since = None\n'
    '        if self.focus is not None:',
    '        self.mode = "scan"\n        self._gate_off = False; self._out_since = None\n'
    '        self.cast_state = "aim"; self._frozen = None\n'
    '        self._cast_gone = None; self._hunt_since = None; self._cast_bar = None\n'
    '        if self.focus is not None:', "start cast")
OLD_SCAN = '''                elif self.mode == "scan":
                    cands = scan.candidates(im, self.cfg)
                    calm = cands  # SCAN v2: размер отфильтрован, calm-первыми
                    self.scenery += 0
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
                            r = calm[0]'''
NEW_SCAN = '''                elif self.mode == "scan":
                    cb = castbar.detect(np.asarray(im.convert("RGB")), self.cfg)
                    self._cast_bar = cb
                    cs = self.cfg.get("cast", {})
                    if self.cast_state == "aim":
                        if cb["found"]:
                            self.cast_state = "cast"; self._cast_gone = None
                            self.bus.log("vision", "ЗАБРОС: красная полоса заряда — жду отпускания", "ok")
                        r = None
                    elif self.cast_state == "cast":
                        if cb["found"]:
                            self._cast_gone = None
                        else:
                            if self._cast_gone is None:
                                self._cast_gone = t_ms
                            if t_ms - self._cast_gone >= float(cs.get("gone_ms", 400)):
                                self.cast_state = "hunt"; self._hunt_since = t_ms
                                self._frozen = self.geom
                                self._gate_off = False; self._out_since = None
                                self.bus.log("vision", "ЗАБРОС отпущен — луч заморожен, ищу поплавок в коридоре", "ok")
                        r = None
                    else:  # hunt
                        if self._frozen:
                            self.geom = self._frozen
                        cands = scan.candidates(im, self.cfg)
                        calm = cands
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
                        if r is None and self._hunt_since is not None \\
                                and t_ms - self._hunt_since >= float(cs.get("hunt_ms", 8000)):
                            self.cast_state = "aim"; self._frozen = None
                            self.bus.log("vision", "поплавок не найден за %.0f мс — жду новый заброс"
                                         % float(cs.get("hunt_ms", 8000)), "warn")'''
rep(OLD_SCAN, NEW_SCAN, "cast FSM")
rep('                st = "mini" if self.mode == "mini" else self.tr.feed(t_ms, r)\n'
    '                if self.mode != "mini":\n'
    '                    self.session.add(t_ms, st, r)',
    '                if self.mode == "mini":\n'
    '                    st = "mini"\n'
    '                elif self.mode == "scan" and self.cast_state in ("aim", "cast"):\n'
    '                    st = self.cast_state\n'
    '                else:\n'
    '                    st = self.tr.feed(t_ms, r)\n'
    '                if self.mode == "track" or (self.mode == "scan" and self.cast_state == "hunt"):\n'
    '                    self.session.add(t_ms, st, r)', "st/session cast")
rep('            self._prev_fires = 0; self._mini_band = None; self.phase = "idle"\n'
    '            self.bus.log("vision", "мини-игра кончилась — ищу поплавок заново", "dim")',
    '            self._prev_fires = 0; self._mini_band = None; self.phase = "idle"\n'
    '            self.cast_state = "aim"; self._frozen = None\n'
    '            self.bus.log("vision", "мини-игра кончилась — жду новый заброс", "dim")', "mini end -> aim")
open(p, "w", encoding="utf-8").write(s)
print(p, ": пропатчен")
