"""OLIVER-FOCUS-TEST v1: сценарий scan→track→mini→scan на выдуманных находках."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config
from app.focus import Focus

cfg = config.load()
cfg.setdefault("focus", {})
mon = [1280, 800]
wide = {"left": 259, "top": 24, "width": 1024, "height": 768}
f = Focus(cfg)
seq = [
    (0,    None, None, False, "scan"),
    (100,  (700, 300), None, False, "track"),
    (200,  (702, 301), None, False, "track"),
    (300,  None, None, True,  "track"),   # потеря после подсечки, verify открыт — не сдаёмся
    (900,  None, (600, 400, 760, 426), True, "mini"),
    (1000, None, (600, 400, 760, 426), False, "mini"),
    (1800, None, None, False, "scan"),    # полоса исчезла >700мс
    (1900, (710, 310), None, False, "track"),
]
for t, a, b, vo, want in seq:
    mode, reg, fps = f.update(t, mon, wide, anchor=a, band=b, verify_open=vo)
    assert mode == want, "t=%d: ждали %s, получили %s" % (t, want, mode)
    assert reg and reg["width"] >= 8 and reg["height"] >= 8
    if mode == "track":
        assert reg["width"] <= int(cfg["focus"].get("track_size", 96)) + 2
print("ФОКУС OK: scan→track→mini→scan, TRACK %dx%d, fps scan/track/mini = %d/%d/%d"
      % (reg["width"], reg["height"], f._fps("scan"), f._fps("track"), f._fps("mini")))
