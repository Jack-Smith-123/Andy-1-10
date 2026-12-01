NL = chr(10)
p1 = "brain/mini_ctrl.py"
s = open(p1, encoding="utf-8").read()
assert "RIGHT-BAND v1" not in s, "mini_ctrl уже пропатчен"
a1 = '        self.lookahead_ms = float(p.get("lookahead_ms", 120))' + NL
assert s.count(a1) == 1, "якорь lookahead не уникален"
s = s.replace(a1, a1 + '        # RIGHT-BAND v1: сдвиг цели вправо, 0.0 = ничего не меняется' + NL + '        self.target_shift = float(p.get("target_shift", 0.0))' + NL, 1)
a2 = '            pred = off if self.v is None else off + self.v * self.lookahead_ms / half' + NL
assert s.count(a2) == 1, "якорь pred не уникален"
s = s.replace(a2, '            pred = off - self.target_shift + (0.0 if self.v is None else self.v * self.lookahead_ms / half)' + NL, 1)
open(p1, "w", encoding="utf-8").write(s)
print("mini_ctrl.py: RIGHT-BAND v1, target_shift по умолчанию 0.0")
p2 = "tools/cycle_live.py"
s = open(p2, encoding="utf-8").read()
assert "RIGHT-BAND v1" not in s, "cycle уже пропатчен"
a3 = '    mp["dry_run"] = not wet' + NL
assert s.count(a3) == 1, "якорь mp не уникален"
w = '    # RIGHT-BAND v1: провод мини-ползунков cycle.* -> MiniEp -> MiniCtrl' + NL
w += '    _cy = cfg.get("cycle") or {}' + NL
w += '    if _cy.get("mini_target_shift") is not None:' + NL
w += '        mp["target_shift"] = float(_cy["mini_target_shift"])' + NL
w += '    if _cy.get("mini_lookahead_ms") is not None:' + NL
w += '        mp["lookahead_ms"] = float(_cy["mini_lookahead_ms"])' + NL
s = s.replace(a3, a3 + w, 1)
open(p2, "w", encoding="utf-8").write(s)
print("cycle_live.py: провод mini_target_shift / mini_lookahead_ms")
import json
for p in ("config.json", "config_defaults.json"):
    c = json.load(open(p, encoding="utf-8"))
    cy = c.setdefault("cycle", {})
    add = []
    if "mini_target_shift" not in cy:
        cy["mini_target_shift"] = 0.0
        add.append("mini_target_shift=0.0")
    if "mini_lookahead_ms" not in cy:
        cy["mini_lookahead_ms"] = 120
        add.append("mini_lookahead_ms=120")
    json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(p, add if add else "ключи уже есть")
print("PATCH_OK")
