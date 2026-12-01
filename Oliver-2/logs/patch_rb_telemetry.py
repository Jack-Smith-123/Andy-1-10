NL = chr(10)
p = "tools/cycle_live.py"
s = open(p, encoding="utf-8").read()
assert "RIGHT-BAND v1.1" not in s, "телеметрия уже добавлена"
L = s.splitlines(True)
i_say = next((i for i, l in enumerate(L) if l.strip().startswith("def say(")), None)
i_wire = next((i for i, l in enumerate(L) if 'mp["lookahead_ms"] = float(_cy["mini_lookahead_ms"])' in l), None)
assert i_say is not None, "не нашёл def say"
assert i_wire is not None, "не нашёл провод мини"
assert i_say < i_wire, "say определён позже провода — не вставляю"
L.insert(i_wire + 1, '    # RIGHT-BAND v1.1: мини-настройки видно в терминале' + NL)
L.insert(i_wire + 2, '    say("мини: сдвиг %+.2f · упреждение %.0f мс" % (mp.get("target_shift", 0.0), mp.get("lookahead_ms", 120)))' + NL)
open(p, "w", encoding="utf-8").write("".join(L))
print("cycle_live.py: RIGHT-BAND v1.1 — строка про мини при старте")
