import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "ui/main_window.py"
src = open(p, encoding="utf-8").read()

if "FIX-INDENT" in src:
    print("уже пропатчено — пропускаю"); raise SystemExit(0)

# Убираем лишний import sys внутри метода
old = '''    def toggle_auto(self):
        if self.auto_proc is None:
            # Запуск subprocess
            import os
import sys
            script = os.path.join'''

new = '''    def toggle_auto(self):
        if self.auto_proc is None:
            # Запуск subprocess
            import os
            script = os.path.join  # FIX-INDENT'''

assert old in src, "якорь не найден"
src = src.replace(old, new, 1)

open(p, "w", encoding="utf-8").write(src)
print("✅ ui/main_window.py: отступы исправлены")
