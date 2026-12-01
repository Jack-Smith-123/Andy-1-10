p = "ui/tabs_bot/cast.py"
s = open(p, encoding="utf-8").read()
assert "CAST-TUNING v12" not in s, "уже пропатчено"
for old, new in (
    ('cscale("удержание мин, мс", "cast_hold_min_ms", 100, 900, 350)',
     'cscale("удержание мин, мс", "cast_hold_min_ms", 100, 5000, 350)'),
    ('cscale("удержание макс, мс", "cast_hold_max_ms", 150, 1200, 550)',
     'cscale("удержание макс, мс", "cast_hold_max_ms", 150, 5000, 550)'),
    ('cscale("джиттер точки, px", "cast_jitter_px", 0, 30, 8)',
     'cscale("джиттер точки, px", "cast_jitter_px", 0, 5000, 8)')):
    assert s.count(old) == 1, old
    s = s.replace(old, new, 1)
i = s.index("# CAST-TUNING v11")
b = s[s.rfind("\n", 0, i) + 1:i]
s = s.replace("# CAST-TUNING v11", "# CAST-TUNING v11\n" + b + "# CAST-TUNING v12: диапазон до 5000", 1)
open(p, "w", encoding="utf-8").write(s)
print("CAST-TUNING v12: все три ползунка до 5000")
