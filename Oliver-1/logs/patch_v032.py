"""OLIVER-PATCH v032: граница эпизода по покою, а не по взводу.
v031 упал на неверном маркере — файл тогда НЕ был изменён."""
path = "brain/trigger.py"
MARK = "OLIVER-TRIGGER v2.1"
src = open(path, encoding="utf-8").read()
if MARK in src:
    print("уже v2.1 — пропускаю")
else:
    head_old = "OLIVER-TRIGGER v2 —"
    head_new = "OLIVER-TRIGGER v2.1 —"
    note_old = 'Пороги детектора не дублирует: r["bite"] берётся как есть.\n'
    note_new = note_old + (
        "v2.1: граница эпизода = покой >= rearm_ms, независимо от взвода\n"
        "(иначе клёв без fire не закрывал эпизод и счётчик врал).\n")
    body_old = ("                if not self.armed and self.calm_ms >= self.rearm_ms:\n"
                "                    self.armed = True\n"
                "                    self._in_ep = False\n"
                "                    self.events.append((t_ms, \"rearm\"))\n")
    body_new = ("                if self.calm_ms >= self.rearm_ms:\n"
                "                    self._in_ep = False\n"
                "                    if not self.armed:\n"
                "                        self.armed = True\n"
                "                        self.events.append((t_ms, \"rearm\"))\n")
    assert src.count(head_old) == 1, "заголовок не найден ровно один раз"
    assert src.count(note_old) == 1, "строка докстроки не найдена ровно один раз"
    assert src.count(body_old) == 1, "блок взвода не найден ровно один раз"
    out = (src.replace(head_old, head_new, 1)
              .replace(note_old, note_new, 1)
              .replace(body_old, body_new, 1))
    assert MARK in out
    assert "if self.calm_ms >= self.rearm_ms:" in out
    open(path, "w", encoding="utf-8").write(out)
    print("trigger v2.1 записан")
