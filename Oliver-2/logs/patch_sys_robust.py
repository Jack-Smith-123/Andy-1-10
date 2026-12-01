import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "ui/main_window.py"
src = open(p, encoding="utf-8").read()

if "ADD-SYS-IMPORT" in src:
    print("уже пропатчено — пропускаю"); raise SystemExit(0)

# Проверяем, есть ли sys на уровне модуля (не внутри метода)
lines = src.split("\n")
has_sys_top = False
for i, line in enumerate(lines[:30]):  # смотрим первые 30 строк
    if line.strip().startswith("import sys") and not line.startswith(" "):
        has_sys_top = True
        break

if not has_sys_top:
    # Добавляем после первого import
    for i, line in enumerate(lines):
        if line.startswith("import ") and not line.startswith("import sys"):
            lines.insert(i+1, "import sys  # ADD-SYS-IMPORT")
            break
    src = "\n".join(lines)
    print("✅ import sys добавлен на уровень модуля")
else:
    print("✅ import sys уже есть на уровне модуля")

# Убираем import sys изнутри метода toggle_auto (если есть)
src = src.replace("            import os\nimport sys\n            script", "            import os\n            script", 1)
src = src.replace("            import os\n            import sys\n            script", "            import os\n            script", 1)

open(p, "w", encoding="utf-8").write(src)
