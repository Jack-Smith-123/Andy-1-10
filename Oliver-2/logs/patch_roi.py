p = "tools/cycle_live.py"
src = open(p, encoding="utf-8").read()
assert "MINI-ROI v16" not in src, "уже пропатчено"
A = "from app import config, gamewin, ray"
assert src.count(A) == 1, "якорь import"
src = src.replace(A, A + ", miniroi  # MINI-ROI v16", 1)
B = "            geom = ray.solve(cfg, mon_wh, pt, win)"
assert src.count(B) == 1, "якорь CAST"
src = src.replace(B, B + "\n            _mroi = config.load().get('preview', {}).get('mini_roi') or {}  # MINI-ROI v16", 1)
C = "            _pf = cap.grab(reg)"
assert src.count(C) == 1, "якорь PROBE"
src = src.replace(C, "            _rb = miniroi.box(_mroi, reg)  # MINI-ROI v16\n            _pf = cap.grab(_rb)", 1)
D = "gf = mini.read(cap.grab(reg), det)"
assert src.count(D) == 1, "якорь MINI fallback"
src = src.replace(D, "gf = mini.read(cap.grab(_rb), det)  # MINI-ROI v16", 1)
E = 'origin=(reg["left"], reg["top"]))  # MINIBOX-ABS v10'
assert src.count(E) == 2, "якоря origin"
src = src.replace(E, 'origin=(_rb["left"], _rb["top"]))  # MINIBOX-ABS v10 + MINI-ROI v16')
src = src.replace("OLIVER-CYCLE-LIVE v15", "OLIVER-CYCLE-LIVE v16", 1)
src = src.replace("цикл-живой v15", "цикл-живой v16", 1)
open(p, "w", encoding="utf-8").write(src)
print("✅ MINI-ROI v16 применён")
