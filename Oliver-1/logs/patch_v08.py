"""OLIVER-PATCH v08: overlap считается по живым окнам, а не по конфигу.
Раньше геометрия закрытых окон в cfg.windows давала ложное «окно на цели».
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def edit(path, mark, pairs):
    src = open(path, encoding="utf-8").read()
    if mark in src:
        print(path, ": уже пропатчен — пропускаю")
        return
    for old, new in pairs:
        assert src.count(old) == 1, path + ": якорь не найден ровно один раз: " + old[:50]
        src = src.replace(old, new, 1)
    assert mark in src
    open(path, "w", encoding="utf-8").write(src)
    print(path, ": пропатчен")


OLD = r'''    def _overlap(self, sx, sy):
        for geo in (self.cfg.get("windows") or {}).values():
            m = re.match(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", str(geo))
            if not m:
                continue
            w, h, x, y = map(int, m.groups())
            if x <= sx < x + w and y <= sy < y + h:
                return True
        return False
'''
NEW = '''    def _overlap(self, sx, sy):
        """Только ЖИВЫЕ окна: rects публикует UI каждый тик (publish_rects)."""
        for name, x0, y0, x1, y1 in self.win_rects:
            if x0 <= sx < x1 and y0 <= sy < y1:
                return True
        return False
'''
PUB = '''    def publish_rects(self):
        """Живые прямоугольники окон для ворот overlap в рабочем потоке."""
        rects = []
        for name, w in (("main", self), ("preview", self.preview),
                        ("logs", self.logs), ("settings", self.settings)):
            if w is None:
                continue
            try:
                if not w.winfo_ismapped():
                    continue
                x0, y0 = w.winfo_rootx(), w.winfo_rooty()
                rects.append((name, x0, y0,
                              x0 + w.winfo_width(), y0 + w.winfo_height()))
            except tk.TclError:
                continue
        self.loop.win_rects = rects

'''
edit("app/loop.py", "OLIVER-LOOP v3.1", [
    ("OLIVER-LOOP v3:", "OLIVER-LOOP v3.1:"),
    ("        self.m = None\n", "        self.m = None\n        self.win_rects = []\n"),
    (OLD, NEW),
])
edit("ui/main_window.py", "def publish_rects", [
    ("    def check_overlap(self, force=False):", PUB + "    def check_overlap(self, force=False):"),
    ("        if lp.active:\n            self.paint_strip()",
     "        self.publish_rects()\n        if lp.active:\n            self.paint_strip()"),
])
edit("oliver.py", "сухой движок v0.7", [
    ('"Oliver-1 запущен: скелет окна (захвата и ввода нет)"',
     '"Oliver-1 запущен: сухой движок v0.7 — кликов нет"'),
])
print("патч завершён")
