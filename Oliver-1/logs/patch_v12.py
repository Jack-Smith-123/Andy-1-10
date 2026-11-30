"""OLIVER-PATCH v12: захват окна игры, превью = кадр бота, ПРИЦЕЛ припаркован."""
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

REGION = '''    def _region(self, cap):
        """OLIVER-REGION-SOURCE v1: окно игры / луч / фиксированная область."""
        mon = [int(self.mon["width"]), int(self.mon["height"])]
        src = self.cfg.get("screen", {}).get("source", "window")
        gw = getattr(self, "_gw", None)
        if gw is None:
            gw = self._gw = gamewin.GameWin(self.cfg)
        if src == "ray":
            try:
                from app import ray
                now = time.monotonic()
                if now - getattr(self, "_win_at", 0.0) > 2.0:
                    self._win_at = now
                    self._win = gw.get(force=True)
                g = ray.solve(self.cfg, mon, self._last_ptr, self._win)
                self.geom = g
                if g:
                    return g["reg"]
            except Exception as e:
                self.bus.log("vision", "луч недоступен: %s" % e, "warn")
        else:
            self.geom = None
        if src == "window":
            reg = gw.region(mon)
            if reg:
                if not getattr(self, "_gw_ok", False):
                    self._gw_ok = True
                    self.bus.log("vision", "захват окна игры: %dx%d+%d+%d"
                        % (reg["width"], reg["height"], reg["left"], reg["top"]), "ok")
                return reg
            if getattr(self, "_gw_ok", True):
                self._gw_ok = False
                self.bus.log("vision", "окно игры не найдено — беру область из настроек", "warn")
        return cap.region(self.cfg)

'''

p = "app/loop.py"
src = open(p, encoding="utf-8").read()
if "OLIVER-REGION-SOURCE v1" in src:
    print(p, ": уже — пропускаю")
else:
    imp = "from vision.capture import Capture\n"
    assert src.count(imp) == 1, "loop: импорт Capture не найден"
    src = src.replace(imp, imp + "from app import gamewin\n", 1)
    if "    def _region(self, cap):" in src:
        pat = re.compile(r"    def _region\(self, cap\):.*?(?=\n    def )", re.S)
        assert len(pat.findall(src)) == 1, "loop: _region не выделен"
        src = pat.sub(lambda m: REGION.rstrip("\n") + "\n", src, count=1)
    else:
        anchor = "    def _overlap(self, sx, sy):"
        assert src.count(anchor) == 1, "loop: нет якоря _overlap"
        src = src.replace(anchor, REGION + anchor, 1)
        call = "                    reg = cap.region(self.cfg)\n"
        assert src.count(call) == 1, "loop: вызов cap.region не найден"
        src = src.replace(call, "                    reg = self._region(cap)\n", 1)
    grab = "                    im = cap.grab(reg)\n"
    assert src.count(grab) == 1, "loop: grab(reg) не найден"
    src = src.replace(grab, grab + "                    self.reg_now = reg\n", 1)
    anc = "                if r is not None:\n                    self._last_anchor_ms = t_ms\n"
    assert src.count(anc) == 1, "loop: блок якоря не найден"
    src = src.replace(anc, anc + '                    self.target = (reg["left"] + int(r["cx"]),\n'
                                 '                                     reg["top"] + int(r["by"]))\n', 1)
    assert "OLIVER-REGION-SOURCE v1" in src
    open(p, "w", encoding="utf-8").write(src)
    print(p, ": пропатчен")


def edit(path, mark, pairs):
    s = open(path, encoding="utf-8").read()
    if mark in s:
        print(path, ": уже — пропускаю")
        return
    for old, new in pairs:
        assert s.count(old) == 1, path + ": якорь не найден: " + old[:60]
        s = s.replace(old, new, 1)
    assert mark in s
    open(path, "w", encoding="utf-8").write(s)
    print(path, ": пропатчен")


edit("app/config.py", '"source": "window"', [
    ('"screen": {"use_region": True,', '"screen": {"source": "window", "use_region": True,'),
])

edit("ui/main_window.py", "OLIVER-MAIN-NOAIM v1", [
    ("        self.b_aim.pack(fill=\"x\", padx=6, pady=2)\n",
     "        # OLIVER-MAIN-NOAIM v1: прицел убран — захват идёт по окну игры\n"),
    ('    def region_update(self):\n'
     '        s = self.cfg["screen"]\n'
     '        self.region_var.set("%d,%d  %d×%d  %d fps"\n'
     '                            % (int(s["x"]), int(s["y"]), int(s["w"]), int(s["h"]), int(s["fps"])))\n',
     '    def region_update(self):\n'
     '        s = self.cfg["screen"]\n'
     '        reg = getattr(self.loop, "reg_now", None)\n'
     '        src = s.get("source", "window")\n'
     '        if reg:\n'
     '            self.region_var.set("%d,%d  %d×%d  %d fps  [%s]"\n'
     '                                % (reg["left"], reg["top"], reg["width"], reg["height"],\n'
     '                                   int(s["fps"]), src))\n'
     '        else:\n'
     '            self.region_var.set("%d,%d  %d×%d  %d fps  [%s]"\n'
     '                                % (int(s["x"]), int(s["y"]), int(s["w"]), int(s["h"]),\n'
     '                                   int(s["fps"]), src))\n'),
    ('        s = self.cfg["screen"]\n'
     '        rx0, ry0 = int(s["x"]), int(s["y"])\n'
     '        rx1, ry1 = rx0 + int(s["w"]), ry0 + int(s["h"])\n',
     '        s = self.cfg["screen"]\n'
     '        tgt = getattr(self.loop, "target", None)\n'
     '        if s.get("source", "window") == "window":\n'
     '            if not tgt:\n'
     '                return\n'
     '            rx0, ry0 = tgt[0] - 24, tgt[1] - 24\n'
     '            rx1, ry1 = tgt[0] + 24, tgt[1] + 24\n'
     '        else:\n'
     '            rx0, ry0 = int(s["x"]), int(s["y"])\n'
     '            rx1, ry1 = rx0 + int(s["w"]), ry0 + int(s["h"])\n'),
    ("        self.publish_rects()\n", "        self.publish_rects()\n        self.region_update()\n"),
])

from app import config
cfg = config.load()
cfg.setdefault("screen", {})["source"] = "window"
cfg.setdefault("preview", {})["fit_w"] = 640
cfg.setdefault("ray", {})["on"] = False
config.save(cfg)
print("config.json: источник=окно игры, луч припаркован, превью 640 px")
