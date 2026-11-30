"""OLIVER-PATCH v11: ray/hotkeys в конфиг, лимит и покой мыши выключены."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def edit(path, mark, pairs):
    src = open(path, encoding="utf-8").read()
    if mark in src:
        print(path, ": уже — пропускаю")
        return
    for old, new in pairs:
        assert src.count(old) == 1, path + ": якорь не найден: " + old[:60]
        src = src.replace(old, new, 1)
    assert mark in src
    open(path, "w", encoding="utf-8").write(src)
    print(path, ": пропатчен")


RAY = ('"guard": {"resolution": True, "overlap": True},\n'
       '    "ray": {"on": True, "center": "window", "cx": 640, "cy": 400,\n'
       '            "d0": 60, "d1": 420, "width": 120},\n'
       '    "hotkeys": {"on": True, "run": "F1", "mode": "F2"},')
edit("app/config.py", "OLIVER-CONFIG v5", [
    ("OLIVER-CONFIG v4:", "OLIVER-CONFIG v5:"),
    ('"guard": {"resolution": True, "overlap": True},', RAY),
    ('"preview": {"zoom": 2, "detail": True},',
     '"preview": {"zoom": 2, "detail": True, "show_ray": True,\n'
     '                "ray_color": "#d9b26a", "zone_color": "#8fc9a9"},'),
    ('"enabled": False, "dry_run": True, "limit": 3, "panic_key": "shift+F4",',
     '"enabled": True, "dry_run": False, "limit": 0, "panic_key": "shift+F4",'),
    ('"focus_match": "albion", "mouse_idle_ms": 400, "anchor_max_age_ms": 250,',
     '"focus_match": "albion", "mouse_idle_ms": 0, "anchor_max_age_ms": 250,'),
])

edit("act/gates.py", "OLIVER-GATES v2", [
    ("OLIVER-GATES v1:", "OLIVER-GATES v2:"),
    ('    need = float(a.get("mouse_idle_ms", 400))\n'
     '    idle = float(s.get("mouse_idle_ms", 0))\n'
     '    add("mouse_idle", idle >= need,\n'
     '        "покой %.0f мс" % idle if idle >= need else "мышь двигали %.0f мс назад (< %.0f)" % (idle, need))',
     '    need = float(a.get("mouse_idle_ms", 0))\n'
     '    idle = float(s.get("mouse_idle_ms", 0))\n'
     '    add("mouse_idle", need <= 0 or idle >= need,\n'
     '        "выключено: рулишь курсором" if need <= 0 else\n'
     '        ("покой %.0f мс" % idle if idle >= need else "мышь двигали %.0f мс назад (< %.0f)" % (idle, need)))'),
    ('    lim = int(a.get("limit", 3))\n'
     '    n = int(s.get("strikes", 0))\n'
     '    add("limit", n < lim, "%d/%d" % (n, lim) if n < lim else "лимит %d исчерпан" % lim)',
     '    lim = int(a.get("limit", 0))\n'
     '    n = int(s.get("strikes", 0))\n'
     '    add("limit", lim <= 0 or n < lim,\n'
     '        "без лимита (%d)" % n if lim <= 0 else\n'
     '        ("%d/%d" % (n, lim) if n < lim else "лимит %d исчерпан" % lim))'),
])

edit("tools/gates_test.py", "OLIVER-GATES-TEST v2", [
    ("OLIVER-GATES-TEST v1:", "OLIVER-GATES-TEST v2:"),
    ("    cfg = config.load()\n",
     "    cfg = config.load()\n"
     '    cfg.setdefault("act", {})["mouse_idle_ms"] = 400\n'
     '    cfg["act"]["limit"] = 3\n'),
])

from app import config
cfg = config.load()
a = cfg.setdefault("act", {})
a["enabled"] = True
a["dry_run"] = False
a["limit"] = 0
a["mouse_idle_ms"] = 0
cfg.setdefault("hotkeys", {}).update({"on": True, "run": "F1", "mode": "F2"})
config.save(cfg)
print("config.json: клики ВКЛ, лимит выкл, покой мыши выкл, F1/F2")
