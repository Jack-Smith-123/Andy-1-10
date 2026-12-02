NL = chr(10)
p = "act/human.py"
s = open(p, encoding="utf-8").read()
assert "BLOCK-JITTER v1" not in s, "human уже пропатчен"
a = '        self.joy_tap = tuple(p.get("joy_tap_ms", (50.0, 80.0)))' + NL
assert s.count(a) == 1, "якорь joy_tap"
b = '        # BLOCK-JITTER v1: 0 = поведение как раньше' + NL
b += '        self.block_tap_spread = float(p.get("block_tap_spread", 0.0))' + NL
b += '        self.block_pause = tuple(p.get("block_pause_ms", (0.0, 0.0)))' + NL
s = s.replace(a, a + b, 1)
a2 = '    def joy_plan(self):' + NL
assert s.count(a2) == 1, "якорь joy_plan"
h = '    def _tap_w(self, tap):' + NL
h += '        if self.block_tap_spread <= 0:' + NL
h += '            return tap' + NL
h += '        d = self.rng.uniform(-self.block_tap_spread, self.block_tap_spread)' + NL
h += '        return max(20.0, tap * (1.0 + d))' + NL + NL
h += '    def _pause(self):' + NL
h += '        if self.block_pause[1] <= 0:' + NL
h += '            return 0.0' + NL
h += '        return self.rng.uniform(self.block_pause[0], self.block_pause[1])' + NL + NL
h += '    def joy_plan(self):' + NL
h += '        d = self._joy_plan_raw()' + NL
h += '        d["pause_ms"] = self._pause()' + NL
h += '        return d' + NL + NL
h += '    def _joy_plan_raw(self):' + NL
s = s.replace(a2, h, 1)
a3 = '("w", tap, self.rng.uniform(400.0, 1200.0))'
assert s.count(a3) == 1, "якорь W тапа"
s = s.replace(a3, '("w", self._tap_w(tap), self.rng.uniform(400.0, 1200.0))', 1)
open(p, "w", encoding="utf-8").write(s)
print("human.py: BLOCK-JITTER v1")
p2 = "tools/cycle_live.py"
s = open(p2, encoding="utf-8").read()
assert "BLOCK-JITTER v1" not in s, "cycle уже пропатчен"
a4 = '                say("БЛОК: тап %s %.0f мс" % (k.upper(), ms))' + NL + '                io.key(k, ms)' + NL
assert s.count(a4) == 1, "якорь JOY"
b4 = '                # BLOCK-JITTER v1: пауза после тапа' + NL
b4 += '                _bp = joy_plan.get("pause_ms", 0.0)' + NL
b4 += '                if _bp > 0:' + NL
b4 += '                    time.sleep(_bp / 1000.0)' + NL
s = s.replace(a4, a4 + b4, 1)
open(p2, "w", encoding="utf-8").write(s)
print("cycle_live.py: пауза после тапа WASD")
import json
for f in ("config.json", "config_defaults.json"):
    c = json.load(open(f, encoding="utf-8")); cy = c.setdefault("cycle", {})
    cy.setdefault("block_tap_spread", 0.0); cy.setdefault("block_pause_ms", [0.0, 0.0])
    json.dump(c, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f, "| блок:", cy["block_tap_spread"], cy["block_pause_ms"])
print("PATCH_OK")
