"""OLIVER-PATCH v031: episodes считается по покою >= rearm_ms, а не по взводу."""
path = "brain/trigger.py"
src = open(path, encoding="utf-8").read()
if "OLIVER-TRIGGER v2.1" in src:
    print("уже v2.1 — пропускаю")
else:
    old_doc = 'Пороги детектора не дублирует: r["bite"] берётся как есть.\n"""'
    new_doc = ('Пороги детектора не дублирует: r["bite"] берётся как есть.\n'
               'v2.1: граница эпизода = покой >= rearm_ms, независимо от взвода\n'
               '(иначе клёв без fire не закрывал эпизод и счётчик врал).\n"""')
    old = ("                if not self.armed and self.calm_ms >= self.rearm_ms:\n"
           "                    self.armed = True\n"
           "                    self._in_ep = False\n"
           "                    self.events.append((t_ms, \"rearm\"))\n")
    new = ("                if self.calm_ms >= self.rearm_ms:\n"
           "                    self._in_ep = False\n"
           "                    if not self.armed:\n"
           "                        self.armed = True\n"
           "                        self.events.append((t_ms, \"rearm\"))\n")
    assert src.count(old_doc) == 1, "якорь докстроки не найден ровно один раз"
    assert src.count(old) == 1, "якорь взвода не найден ровно один раз"
    out = src.replace(old_doc, new_doc, 1).replace(old, new, 1)
    assert "OLIVER-TRIGGER v2.1" in out
    open(path, "w", encoding="utf-8").write(out)
    print("trigger v2.1 записан")
