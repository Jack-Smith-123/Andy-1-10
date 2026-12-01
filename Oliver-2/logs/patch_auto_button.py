import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "ui/main_window.py"
src = open(p, encoding="utf-8").read()

if "АВТОРЫБАЛКА" in src:
    print("уже пропатчено — пропускаю")
    raise SystemExit(0)

# 1. Добавляем импорты после tkinter
old_import = "import tkinter as tk"
new_import = """import tkinter as tk
import subprocess
import signal"""
assert old_import in src, "нет import tkinter as tk"
src = src.replace(old_import, new_import, 1)

# 2. Добавляем кнопку после self.b_act
old_act = '''        self.b_act = ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ (F2)", command=self.on_act)
        self.b_act.pack(side="left", expand=True, fill="x", padx=(2, 0))'''
new_act = '''        self.b_act = ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ (F2)", command=self.on_act)
        self.b_act.pack(side="left", expand=True, fill="x", padx=(2, 0))
        
        # Кнопка АВТОРЫБАЛКА (запуск cycle_live.py как subprocess)
        self.auto_proc = None
        self.b_auto = ttk.Button(self, text="🎣 АВТОРЫБАЛКА", command=self.toggle_auto)
        self.b_auto.pack(fill="x", padx=6, pady=(8, 2))'''
assert old_act in src, "нет self.b_act"
src = src.replace(old_act, new_act, 1)

# 3. Добавляем метод toggle_auto перед open_settings
old_settings = '''    def open_settings(self):'''
new_method = '''    def toggle_auto(self):
        if self.auto_proc is None:
            # Запуск subprocess
            import os
            script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "cycle_live.py")
            cmd = [self.ctx.py or "python3", script, "--secs", "0", "--wet", "--human"]
            try:
                self.auto_proc = subprocess.Popen(cmd, cwd=os.path.dirname(script))
                self.b_auto.configure(text="⏹ СТОП АВТОРЫБАЛКИ", style="Stop.TButton")
                self.ctx.log("bot", "АВТОРЫБАЛКА запущена (PID %d)" % self.auto_proc.pid, "ok")
            except Exception as e:
                self.ctx.log("bot", "Ошибка запуска: %s" % e, "err")
        else:
            # Остановка subprocess
            try:
                self.auto_proc.send_signal(signal.SIGINT)
                self.auto_proc.wait(timeout=3)
                self.ctx.log("bot", "АВТОРЫБАЛКА остановлена", "ok")
            except:
                self.auto_proc.kill()
                self.ctx.log("bot", "АВТОРЫБАЛКА убита", "err")
            self.auto_proc = None
            self.b_auto.configure(text="🎣 АВТОРЫБАЛКА", style="TButton")

    def open_settings(self):'''
assert old_settings in src, "нет open_settings"
src = src.replace(old_settings, new_method, 1)

open(p, "w", encoding="utf-8").write(src)
print("✅ ui/main_window.py: добавлена кнопка АВТОРЫБАЛКА")
