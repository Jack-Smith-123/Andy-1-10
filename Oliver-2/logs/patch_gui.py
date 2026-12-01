import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "ui/main_window.py"
src = open(p, encoding="utf-8").read()

if "Авторыбалка (реальные клики)" in src:
    print("Уже пропатчено — пропускаю")
    raise SystemExit(0)

# 1. Добавляем галочку и кнопку после кнопок ЖДАТЬ/ДЕЙСТВОВАТЬ
old_buttons = '''        self.b_act = ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ (F2)", command=self.on_act)
        self.b_act.pack(side="left", expand=True, fill="x", padx=1)'''

new_buttons = '''        self.b_act = ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ (F2)", command=self.on_act)
        self.b_act.pack(side="left", expand=True, fill="x", padx=1)

        # Авторыбалка и сброс настроек
        self.auto_var = tk.BooleanVar(value=bool(self.cfg["app"].get("auto_fishing", False)))
        self.cb_auto = ttk.Checkbutton(self, text="✅ Авторыбалка (реальные клики)", 
                                       variable=self.auto_var, command=self.on_auto_toggle)
        self.cb_auto.pack(fill="x", padx=6, pady=(4, 2))
        
        self.b_reset = ttk.Button(self, text="🔄 Сброс настроек к заводским", command=self.reset_config)
        self.b_reset.pack(fill="x", padx=6, pady=(2, 8))'''

assert old_buttons in src, "Якорь кнопок не найден"
src = src.replace(old_buttons, new_buttons)

# 2. Добавляем методы on_auto_toggle и reset_config перед методом open_settings
old_settings = '''    def open_settings(self):'''
new_methods = '''    def on_auto_toggle(self):
        if self.auto_var.get():
            self.on_act()
        else:
            self.on_wait()
        self.cfg["app"]["auto_fishing"] = self.auto_var.get()
        self.save_soon()

    def reset_config(self):
        import shutil, os
        src_cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config_defaults.json")
        dst_cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.json")
        if os.path.exists(src_cfg):
            shutil.copy(src_cfg, dst_cfg)
            self.ctx.log("bot", "⚠️ Настройки сброшены к заводским! Перезапустите бота для применения.")
        else:
            self.ctx.log("bot", "❌ Файл config_defaults.json не найден!")

    def open_settings(self):'''

assert old_settings in src, "Якорь open_settings не найден"
src = src.replace(old_settings, new_methods)

open(p, "w", encoding="utf-8").write(src)
print("✅ main_window.py обновлён")
