p = "ui/main_window.py"
s = open(p, encoding="utf-8").read()
blk = "\n".join([
'        self.root_nb = ttk.Notebook(self)  # TOP-TABS v9',
'        self.root_nb.pack(fill="both", expand=True, padx=6, pady=(8, 2))',
'        self.page_fish = ttk.Frame(self.root_nb)',
'        self.root_nb.add(self.page_fish, text="Рыбалка")',
'        self.page_map = ttk.Frame(self.root_nb)',
'        self.root_nb.add(self.page_map, text="Карта")',
'        ttk.Label(self.page_map, text="КАРТА — в разработке", style="Head.TLabel").pack(anchor="w", padx=10, pady=(12, 4))',
'        ttk.Label(self.page_map, style="Dim.TLabel", justify="left", wraplength=340, text="Здесь будет карта: точки, маршруты, перемещение. Раздел в разработке.").pack(anchor="w", padx=10, pady=2)',
'        self.notebook = ttk.Notebook(self.page_fish)  # TOP-TABS v9'])
n = s.count(blk)
print("блоков TOP-TABS найдено:", n)
s = s.replace(blk, "        self.notebook = ttk.Notebook(self)", 1) if n else s
a = '        self.notebook.pack(fill="both", expand=True, padx=2, pady=(4, 2))'
s = s.replace(a, '        self.notebook.pack(fill="both", expand=True, padx=6, pady=(8, 2))', 1) if s.count(a) == 1 else s
a = '        self.b_auto = ttk.Button(self.page_fish, text="🎣 АВТОРЫБАЛКА", command=self.toggle_auto)  # TOP-TABS v9'
s = s.replace(a, '        self.b_auto = ttk.Button(self, text="🎣 АВТОРЫБАЛКА", command=self.toggle_auto)', 1) if s.count(a) == 1 else s
assert "page_fish" not in s and "root_nb" not in s, "остались следы TOP-TABS"
open(p, "w", encoding="utf-8").write(s)
print("✅ главное окно снова без верхних вкладок")
