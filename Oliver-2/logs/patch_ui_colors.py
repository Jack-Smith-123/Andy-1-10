q = "ui/themes.py"
t = open(q, encoding="utf-8").read()
a = '("Warn", P.get("sand", "#d9b26a")), ("On", P.get("sage", "#8fc9a9"))):'
assert t.count(a) == 1, "якорь стилей"
t = t.replace(a, '("Warn", P.get("sand", "#d9b26a")), ("On", P.get("sage", "#8fc9a9")), ("Mute", P.get("steel", "#8a97a6"))):  # UI-COLORS v7', 1)
open(q, "w", encoding="utf-8").write(t)
print("themes: серый стиль Mute добавлен")
p = "ui/main_window.py"
s = open(p, encoding="utf-8").read()
assert "UI-COLORS v7" not in s, "уже пропатчено"
a = 'from ui.tokens import P'
assert s.count(a) == 1, "0"; s = s.replace(a, a + '\nCBKW = lambda: dict(bg=P.get("bg", "#14181d"), fg=P.get("ink", "#e8e8e8"), selectcolor=P.get("surf", "#1b2027"), activebackground=P.get("bg", "#14181d"), activeforeground=P.get("accent", "#8fc9a9"), highlightthickness=0, bd=0)  # UI-COLORS v7', 1)
a = 'text="🎣 АВТОРЫБАЛКА: ВЫКЛ", style="TButton"'
assert s.count(a) == 1, "1"; s = s.replace(a, 'text="🎣 АВТОРЫБАЛКА: ВЫКЛ", style="Mute.TButton"', 1)
a = 'text="🎣 АВТОРЫБАЛКА: ВКЛ · ИДЁТ", style="Stop.TButton"'
assert s.count(a) == 1, "2"; s = s.replace(a, 'text="🎣 АВТОРЫБАЛКА: ВКЛ · ИДЁТ", style="Go.TButton"', 1)
a = 'style=("Stop.TButton" if run else "Go.TButton"))'
assert s.count(a) == 1, "3"; s = s.replace(a, 'style=("Go.TButton" if run else "Mute.TButton"))  # UI-COLORS v7', 1)
a = '                self.b_run.configure(text="▶  СТАРТ  (F1)", style="Go.TButton")'
assert s.count(a) == 1, "4"; s = s.replace(a, '                self.b_run.configure(text="▶  СТАРТ  (F1)", style="Mute.TButton")', 1)
a = '        self.b_run.configure(text="■  СТОП  (F1)", style="Stop.TButton")'
assert s.count(a) == 1, "5"; s = s.replace(a, '        self.b_run.configure(text="■  СТОП  (F1)", style="Go.TButton")', 1)
a = '        self.b_run.configure(text="▶  СТАРТ  (F1)", style="Go.TButton")'
assert s.count(a) == 1, "6"; s = s.replace(a, '        self.b_run.configure(text="▶  СТАРТ  (F1)", style="Mute.TButton")', 1)
a = 'self.b_wait.configure(style="TButton" if armed else "On.TButton")'
assert s.count(a) == 1, "7"; s = s.replace(a, 'self.b_wait.configure(style="Mute.TButton" if armed else "On.TButton")', 1)
a = 'self.b_act.configure(style="Stop.TButton" if armed else "TButton")'
assert s.count(a) == 1, "8"; s = s.replace(a, 'self.b_act.configure(style="Go.TButton" if armed else "Mute.TButton")', 1)
a = '        ttk.Checkbutton(self.tab_auto, text="✅ Заброс", variable=self.auto_cast, command=self.save_auto_cycle).pack(anchor="w", padx=16, pady=2)'
assert s.count(a) == 1, "cb1"; s = s.replace(a, '        tk.Checkbutton(self.tab_auto, text="Заброс", variable=self.auto_cast, command=self.save_auto_cycle, **CBKW()).pack(anchor="w", padx=16, pady=2)', 1)
a = '        ttk.Checkbutton(self.tab_auto, text="✅ Подсечка", variable=self.auto_strike, command=self.save_auto_cycle).pack(anchor="w", padx=16, pady=2)'
assert s.count(a) == 1, "cb2"; s = s.replace(a, '        tk.Checkbutton(self.tab_auto, text="Подсечка", variable=self.auto_strike, command=self.save_auto_cycle, **CBKW()).pack(anchor="w", padx=16, pady=2)', 1)
a = '        ttk.Checkbutton(self.tab_auto, text="✅ Мини-игра", variable=self.auto_mini, command=self.save_auto_cycle).pack(anchor="w", padx=16, pady=2)'
assert s.count(a) == 1, "cb3"; s = s.replace(a, '        tk.Checkbutton(self.tab_auto, text="Мини-игра", variable=self.auto_mini, command=self.save_auto_cycle, **CBKW()).pack(anchor="w", padx=16, pady=2)', 1)
a = '        ttk.Checkbutton(self.tab_auto, text="✅ Радость (Блок)", variable=self.auto_joy, command=self.save_auto_cycle).pack(anchor="w", padx=16, pady=2)'
assert s.count(a) == 1, "cb4"; s = s.replace(a, '        tk.Checkbutton(self.tab_auto, text="Блок (радость)", variable=self.auto_joy, command=self.save_auto_cycle, **CBKW()).pack(anchor="w", padx=16, pady=2)', 1)
open(p, "w", encoding="utf-8").write(s)
print("✅ UI-COLORS v7: серый/зелёный + тёмные галочки")
