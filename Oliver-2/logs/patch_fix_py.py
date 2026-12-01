import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "ui/main_window.py"
src = open(p, encoding="utf-8").read()

if "FIX-CTX-PY" in src:
    print("уже пропатчено — пропускаю"); raise SystemExit(0)

# 1. Добавляем import sys (если ещё нет)
if "import sys" not in src:
    src = src.replace("import os", "import os\nimport sys", 1)

# 2. Заменяем проблемную строку
old = 'cmd = [self.ctx.py or "python3", script, "--secs", "0", "--wet", "--human"]'
new = 'cmd = [sys.executable, script, "--secs", "0", "--wet", "--human"]  # FIX-CTX-PY'
assert src.count(old) == 1, "якорь не найден"
src = src.replace(old, new, 1)

open(p, "w", encoding="utf-8").write(src)
print("✅ ui/main_window.py: self.ctx.py -> sys.executable")
