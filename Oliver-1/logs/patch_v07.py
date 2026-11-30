import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def edit(path, mark, pairs):
    src = open(path, encoding="utf-8").read()
    if mark in src:
        print(path, ": уже — пропускаю"); return
    for old, new in pairs:
        assert src.count(old) == 1, path + ": якорь не найден: " + old[:40]
        src = src.replace(old, new, 1)
    assert mark in src
    open(path, "w", encoding="utf-8").write(src)
    print(path, ": пропатчен")
edit("app/config.py", "verify_window_ms", [
    ('"verify": {"min_row": 40, "min_h": 4, "min_w": 60},',
     '"verify_window_ms": 4000, "verify_every_ms": 150,\n        "verify": {"min_row": 40, "min_h": 4, "min_w": 60},'),
])
edit("ui/main_window.py", "сухой движок", [
    ('text="v0.1 — наблюдатель: режима «кликнуть» не существует."',
     'text="v0.7 — сухой движок: решения есть, кликов нет (dry_run)."'),
    ('"ДЕЙСТВОВАТЬ отклонён: модуля ввода нет"',
     '"ДЕЙСТВОВАТЬ пока запрещён: сухая сверка в игре, затем реальный клик"'),
])
print("патч завершён")
