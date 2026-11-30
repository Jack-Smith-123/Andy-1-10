"""OLIVER-PATCH v04: секция act (сухой прогон) + вкладка ВВОД в настройки."""
def edit(path, mark, pairs):
    src = open(path, encoding="utf-8").read()
    if mark in src:
        print(path, ": уже пропатчен — пропускаю")
        return
    for old, new in pairs:
        assert src.count(old) == 1, path + ": якорь не найден ровно один раз: " + old[:40]
        src = src.replace(old, new, 1)
    assert mark in src
    open(path, "w", encoding="utf-8").write(src)
    print(path, ": пропатчен")

ACT = ('"guard": {"resolution": True, "overlap": True},\n'
       '    "act": {\n'
       '        "enabled": False, "dry_run": True, "limit": 3, "panic_key": "F8",\n'
       '        "move_ms": [80, 150], "pause_ms": [120, 250], "click_dy": 3,\n'
       '        "focus_match": "albion", "mouse_idle_ms": 400, "anchor_max_age_ms": 250,\n'
       '        "verify": {"min_row": 40, "min_h": 4, "min_w": 60},\n'
       '    },')
edit("app/config.py", '"act": {', [
    ('"""OLIVER-CONFIG v3:', '"""OLIVER-CONFIG v4:'),
    ('v3: screen (область/fps), preview, guard.',
     'v3: screen (область/fps), preview, guard.\n'
     'v4: act — сухой прогон; реальные клики запрещены (enabled=False, dry_run=True).'),
    ('"guard": {"resolution": True, "overlap": True},', ACT),
])
edit("ui/settings_window.py", "OLIVER-SETTINGS v3", [
    ('"""OLIVER-SETTINGS v2:', '"""OLIVER-SETTINGS v3:'),
    ("from ui.tabs_bot import capture, params",
     "from ui.tabs_bot import act, capture, params"),
    ("TABS = (params, capture, appearance)",
     "TABS = (params, capture, act, appearance)"),
])
print("патч завершён")
