"""Патч ANDY-SETS v1: load() в pick/thr/trigger -> общий сканер.
Идемпотентный: маркер 'from data.sets import load_sets'."""
import re

MARK = "from data.sets import load_sets"
PAT = re.compile(r"def load\(root, skip\):.*?(?=\ndef )", re.S)
NEW = (
    "def load(root, skip):\n"
    "    \"\"\"Общий сканер ANDY-SETS v1: класс из пути, группы вглубь.\"\"\"\n"
    "    from data.sets import load_sets\n"
    "    return load_sets(root, skip)\n"
)

for path in ("tools/pick.py", "tools/thr.py", "tools/trigger.py"):
    src = open(path, encoding="utf-8").read()
    if MARK in src:
        print(path, ": уже пропатчен — пропускаю")
        continue
    assert len(PAT.findall(src)) == 1, path + ": def load не найден ровно один раз"
    out = PAT.sub(lambda m: NEW, src, count=1)
    assert MARK in out
    assert ("def series(" in out) or ("def pairs_of(" in out)
    open(path, "w", encoding="utf-8").write(out)
    print(path, ": пропатчен")
print("патч завершён")
