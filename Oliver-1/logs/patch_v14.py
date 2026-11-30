import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "act/verify.py"
s = open(p, encoding="utf-8").read()
if "OLIVER-VERIFY v1.1" in s:
    print(p, ": уже — пропускаю")
else:
    s = s.replace("OLIVER-VERIFY v1 —", "OLIVER-VERIFY v1.1 —", 1)
    s = s.replace("def band(arr, min_row=40, min_h=4, min_w=60):",
                  "def band(arr, min_row=40, min_h=4, min_w=60, max_w=0):", 1)
    s = s.replace("return dict(found=(w >= int(min_w)), h=y1 - y0, w=w, n=n,",
                  "return dict(found=(w >= int(min_w) and (int(max_w) <= 0 or w <= int(max_w))),\n"
                  "                h=y1 - y0, w=w, n=n,", 1)
    open(p, "w", encoding="utf-8").write(s)
    print(p, ": пропатчен")
from app import config
cfg = config.load()
cfg.setdefault("ray", {})["on"] = True
cfg.setdefault("preview", {}).update({"show_ray": True, "ray_color": "#ffd24a", "zone_color": "#8fc9a9"})
cfg.setdefault("act", {})["focus_match"] = "albion"
cfg["act"]["limit"] = 0
cfg.setdefault("act", {}).setdefault("verify", {})["max_w"] = 400
cfg.setdefault("hotkeys", {}).update({"on": True, "run": "F1", "mode": "F2", "panic": "F3"})
cfg.setdefault("screen", {})["source"] = "window"
config.save(cfg)
print("config: луч ВКЛ, жёлтый луч, focus=albion, limit=0, verify.max_w=400, F1/F2/F3")
