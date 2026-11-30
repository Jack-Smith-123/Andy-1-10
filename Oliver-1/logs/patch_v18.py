import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "app/loop.py"
s = open(p, encoding="utf-8").read()
if "OLIVER-LOOP v6.4" in s:
    print(p, ": уже — пропускаю")
else:
    def rep(old, new, name):
        global s
        assert s.count(old) == 1, "loop: %s (найдено %d)" % (name, s.count(old))
        s = s.replace(old, new, 1)
    rep("OLIVER-LOOP v6.3:", "OLIVER-LOOP v6.4:", "header")
    rep("        self.geom = None; self.outside = 0; self.target = None; self.reg_now = None",
        "        self.geom = None; self.outside = 0; self.target = None; self.reg_now = None\n"
        "        self.scenery = 0", "init scenery")
    rep("        self._prev_fires = 0; self.outside = 0; self.target = None",
        "        self._prev_fires = 0; self.outside = 0; self.target = None\n"
        "        self.scenery = 0", "start scenery")
    rep("                self._r_now = r",
        "                if self.mode == \"scan\" and r is not None and bool(r.get(\"bite\")):\n"
        "                    # красный БЕЗ белого = дерево/UI/берег, не покоящийся поплавок\n"
        "                    self.scenery += 1\n"
        "                    r = None\n"
        "                self._r_now = r", "calm-lock filter")
    open(p, "w", encoding="utf-8").write(s)
    print(p, ": пропатчен")
