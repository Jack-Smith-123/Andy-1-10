import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "tools/cycle_live.py"
src = open(p, encoding="utf-8").read()
if "MINI-ROI v16" in src:
print("уже пропатчено — пропускаю"); raise SystemExit(0)
from app import config
cfg = config.load()
roi = cfg.get("preview", {}).get("mini_roi", {})
print("рамка МИНИ сейчас:", roi)
A = "    max_fails = int(c.get(\"max_fails\", 3))"
assert src.count(A) == 1, "якорь max_fails"
src = src.replace(A, A + '\n    _roi = cfg.get("preview", {}).get("mini_roi") or {}  # MINI-ROI v16', 1)
B = '            _pf = cap.grab(reg)'
assert src.count(B) == 1, "якорь PROBE grab"
src = src.replace(B,
'            _roi_box = None  # MINI-ROI v16\n'
'            if _roi and all(k in _roi for k in ("x0","y0","x1","y1")):\n'
'                _roi_box = {"left":   reg["left"] + int(_roi["x0"] * reg["width"]),\n'
'                            "top":    reg["top"]  + int(_roi["y0"] * reg["height"]),\n'
'                            "width":  int((_roi["x1"] - _roi["x0"]) * reg["width"]),\n'
'                            "height": int((_roi["y1"] - _roi["y0"]) * reg["height"])}\n'
'            _pf = cap.grab(_roi_box if _roi_box else reg)', 1)
C = '                mini_reg = minibox.box(g, mon_wh, origin=(reg["left"], reg["top"]))  # MINIBOX-ABS v10'
assert src.count(C) == 2, "якорей minibox ждал 2, нашёл %d" % src.count(C)
src = src.replace(C,
'                _origin = (_roi_box["left"], _roi_box["top"]) if _roi_box else (reg["left"], reg["top"])  # MINI-ROI v16\n'
'                mini_reg = minibox.box(g, mon_wh, origin=_origin)', 1)
src = src.replace(
'                mini_reg = minibox.box(gf, mon_wh, origin=(reg["left"], reg["top"]))  # MINIBOX-ABS v10',
'                _origin = (_roi_box["left"], _roi_box["top"]) if _roi_box else (reg["left"], reg["top"])  # MINI-ROI v16\n'
'                mini_reg = minibox.box(gf, mon_wh, origin=_origin)', 1)
src = src.replace("OLIVER-CYCLE-LIVE v15", "OLIVER-CYCLE-LIVE v16", 1)
src = src.replace("цикл-живой v15", "цикл-живой v16", 1)
assert "MINI-ROI v16" in src
open(p, "w", encoding="utf-8").write(src)
print("✅ MINI-ROI v16: PROBE и MINI читают только внутри рамки preview.mini_roi")
