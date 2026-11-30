import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "app/loop.py"
s = open(p, encoding="utf-8").read()
if "OLIVER-RES-ADAPT v1" in s:
    print(p, ": уже — пропускаю")
else:
    old = ('                self.error = ("разрешение изменилось: было %dx%d, стало %dx%d — прицелься заново"\n'
           '                    % (was[0], was[1], now_mon[0], now_mon[1]))\n'
           '                return')
    new = ('                # OLIVER-RES-ADAPT v1: захват по окну — разрешение не критично\n'
           '                self.cfg["screen"]["mon"] = now_mon\n'
           '                self.bus.log("vision", "разрешение %dx%d -> %dx%d: подстроился, захват по окну"\n'
           '                    % (was[0], was[1], now_mon[0], now_mon[1]), "warn")')
    assert s.count(old) == 1, "loop: якорь разрешения не найден"
    s = s.replace(old, new, 1)
    open(p, "w", encoding="utf-8").write(s)
    print(p, ": пропатчен")

p = "ui/main_window.py"
s = open(p, encoding="utf-8").read()
old = ('        if not self.loop.active:\n'
       '            self.ctx.log("bot", "ДЕЙСТВОВАТЬ: сначала нажми СТАРТ", "warn")\n'
       '            return\n')
if old in s:
    s = s.replace(old, "", 1)
    open(p, "w", encoding="utf-8").write(s)
    print(p, ": ДЕЙСТВОВАТЬ разрешено до СТАРТА")
else:
    print(p, ": ограничение уже снято — пропускаю")
