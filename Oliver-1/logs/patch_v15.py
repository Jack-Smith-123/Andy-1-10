import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def edit(path, mark, pairs):
    s = open(path, encoding="utf-8").read()
    if mark in s:
        print(path, ": уже — пропускаю"); return
    for old, new in pairs:
        assert s.count(old) == 1, path + ": якорь: " + old[:60]
        s = s.replace(old, new, 1)
    open(path, "w", encoding="utf-8").write(s)
    print(path, ": пропатчен")

edit("app/loop.py", "OLIVER-LOOP v6.1", [
    ("OLIVER-LOOP v6:", "OLIVER-LOOP v6.1:"),
    ("                    if self.geom:\n                        g = self.geom",
     "                    if self.mode == \"scan\" and self.geom:\n                        g = self.geom"),
])

edit("ui/preview.py", "OLIVER-PREVIEW v4.1", [
    ("OLIVER-PREVIEW v4:", "OLIVER-PREVIEW v4.1:"),
    ('        cap_z = max(1, int(self.cfg["preview"].get("zoom", 2)))\n'
     '        z = max(0.15, min(float(cap_z), fit / float(max(1, w))))',
     '        mode = getattr(loop, "mode", "scan")\n'
     '        zmax = float(self.cfg["preview"].get("zoom_max", 6))\n'
     '        cap = 1.0 if mode == "scan" else zmax\n'
     '        z = max(0.15, min(cap, fit / float(max(1, w))))'),
    ('        if g and self.cfg["preview"].get("show_ray", True) and reg:',
     '        if g and self.cfg["preview"].get("show_ray", True) and reg and mode == "scan":'),
])

edit("ui/tabs_bot/capture.py", "zoom_max", [
    ('scale("макс. зум", 1, 4, "preview", "zoom")',
     'scale("макс. зум превью (track/mini)", 1, 8, "preview", "zoom_max")'),
])

from app import config
cfg = config.load()
cfg.setdefault("preview", {})["zoom_max"] = 6
config.save(cfg)
print("config: preview.zoom_max=6")
