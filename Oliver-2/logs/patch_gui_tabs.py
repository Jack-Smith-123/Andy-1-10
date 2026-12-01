import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "ui/main_window.py"
src = open(p, encoding="utf-8").read()

if "Авторыбалка (цикл)" in src:
    print("Уже пропатчено — пропускаю")
    raise SystemExit(0)

# 1. Меняем заголовок
src = src.replace('self.title("Oliver-1")', 'self.title("Oliver-2")')

# 2. Заменяем прямую упаковку кнопок на Notebook с вкладками
old_init = '''        self.b_run = ttk.Button(self, text="▶  СТАРТ  (F1)", style="Go.TButton", command=self.toggle)
        self.b_run.pack(fill="x", padx=6, pady=(8, 2))
        pr = ttk.Frame(self); pr.pack(fill="x", padx=6, pady=2)
        self.b_wait = ttk.Button(pr, text="●  ЖДАТЬ (F2)", style="On.TButton", command=self.on_wait)
        self.b_wait.pack(side="left", expand=True, fill="x", padx=(0, 2))
        self.b_act = ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ (F2)", command=self.on_act)
        self.b_act.pack(side="left", expand=True, fill="x", padx=(2, 0))'''

new_init = '''        # Notebook для вкладок
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=6, pady=(8, 2))
        
        # Вкладка 1: Основная
        self.tab_main = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_main, text="Основная")
        
        self.b_run = ttk.Button(self.tab_main, text="▶  СТАРТ  (F1)", style="Go.TButton", command=self.toggle)
        self.b_run.pack(fill="x", padx=6, pady=(8, 2))
        pr = ttk.Frame(self.tab_main); pr.pack(fill="x", padx=6, pady=2)
        self.b_wait = ttk.Button(pr, text="●  ЖДАТЬ (F2)", style="On.TButton", command=self.on_wait)
        self.b_wait.pack(side="left", expand=True, fill="x", padx=(0, 2))
        self.b_act = ttk.Button(pr, text="○  ДЕЙСТВОВАТЬ (F2)", command=self.on_act)
        self.b_act.pack(side="left", expand=True, fill="x", padx=(2, 0))
        
        # Вкладка 2: Авторыбалка
        self.tab_auto = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_auto, text="Авторыбалка (цикл)")
        
        ac = self.cfg.setdefault("auto_cycle", {})
        self.auto_cast = tk.BooleanVar(value=bool(ac.get("cast", True)))
        self.auto_strike = tk.BooleanVar(value=bool(ac.get("strike", True)))
        self.auto_mini = tk.BooleanVar(value=bool(ac.get("mini", True)))
        self.auto_joy = tk.BooleanVar(value=bool(ac.get("joy", True)))
        
        ttk.Label(self.tab_auto, text="Элементы цикла (вкл/выкл):", font=("DejaVu Sans", 10, "bold")).pack(anchor="w", padx=8, pady=(8, 4))
        ttk.Checkbutton(self.tab_auto, text="✅ Заброс", variable=self.auto_cast, command=self.save_auto_cycle).pack(anchor="w", padx=16, pady=2)
        ttk.Checkbutton(self.tab_auto, text="✅ Подсечка", variable=self.auto_strike, command=self.save_auto_cycle).pack(anchor="w", padx=16, pady=2)
        ttk.Checkbutton(self.tab_auto, text="✅ Мини-игра", variable=self.auto_mini, command=self.save_auto_cycle).pack(anchor="w", padx=16, pady=2)
        ttk.Checkbutton(self.tab_auto, text="✅ Радость (Блок)", variable=self.auto_joy, command=self.save_auto_cycle).pack(anchor="w", padx=16, pady=2)
        
        ttk.Label(self.tab_auto, text="💡 Совет: отключите 'Заброс', чтобы искать рыбу вручную, но пусть бот сам играет в мини.", wraplength=320, justify="left").pack(anchor="w", padx=8, pady=(12, 8))'''

assert old_init in src, "Якорь кнопок не найден"
src = src.replace(old_init, new_init)

# 3. Добавляем метод сохранения перед open_settings
old_settings = '''    def open_settings(self):'''
new_method = '''    def save_auto_cycle(self):
        ac = self.cfg.setdefault("auto_cycle", {})
        ac["cast"] = self.auto_cast.get()
        ac["strike"] = self.auto_strike.get()
        ac["mini"] = self.auto_mini.get()
        ac["joy"] = self.auto_joy.get()
        self.save_soon()

    def open_settings(self):'''

assert old_settings in src, "Якорь open_settings не найден"
src = src.replace(old_settings, new_method)

# 4. Чуть расширяем окно по умолчанию для вкладок
src = src.replace('self.geometry(self.cfg["windows"].get("main", "400x560+40+60"))', 'self.geometry(self.cfg["windows"].get("main", "420x580+40+60"))')

open(p, "w", encoding="utf-8").write(src)
print("✅ ui/main_window.py обновлён: добавлены вкладки и настройки цикла")
