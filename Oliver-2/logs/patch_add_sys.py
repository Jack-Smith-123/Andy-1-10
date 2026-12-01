import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "ui/main_window.py"
src = open(p, encoding="utf-8").read()

if "ADD-SYS-IMPORT" in src:
    print("уже пропатчено — пропускаю"); raise SystemExit(0)

# Добавляем import sys после import os в начале файла
old = "import os\nimport time"
new = "import os\nimport sys  # ADD-SYS-IMPORT\nimport time"
assert old in src, "якорь не найден"
src = src.replace(old, new, 1)

# Убираем import sys изнутри метода (если есть)
src = src.replace("            import os\nimport sys\n            script", "            import os\n            script", 1)

open(p, "w", encoding="utf-8").write(src)
print("✅ ui/main_window.py: import sys добавлен на уровень модуля")
