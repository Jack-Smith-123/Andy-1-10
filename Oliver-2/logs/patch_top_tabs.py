p = "ui/main_window.py"
s = open(p, encoding="utf-8").read()
assert "TOP-TABS v9" not in s, "уже пропатчено"
a = "        self.notebook = ttk.Notebook(self)"
assert s.count(a) == 1, "якорь notebook"
L = [
'        self.root_nb = ttk.Notebook(self)  # TOP-TABS v9',
'        self.root_nb.pack(fill="both", expand=True, padx=6, pady=(8, 2))',
'        self.page_fish = ttk.Frame(self.root_nb)',
'        self.root_nb.add(self.page_fish, text="Рыбалка")',
'        self.page_map = ttk.Frame(self.root_nb)',
'        self.root_nb.add(self.page_map, text="Карта")',
'        ttk.Label(self.page_map, text="КАРТА — в разработке", style="Head.TLabel").pack(anchor="w", padx=10, pady=(12, 4))',
'        ttk.Label(self.page_map, style="Dim.TLabel", justify="left", wraplength=340, text="Здесь будет карта: точки, маршруты, перемещение. Раздел в разработке.").pack(anchor="w", padx=10, pady=2)',
'        self.notebook = ttk.Notebook(self.page_fish)  # TOP-TABS v9']
s = s.replace(a, "\n".join(L), 1)
b = '        self.notebook.pack(fill="both", expand=True, padx=6, pady=(8, 2))'
assert s.count(b) == 1, "якорь pack"
s = s.replace(b, '        self.notebook.pack(fill="both", expand=True, padx=2, pady=(4, 2))', 1)
c = '        self.b_auto = ttk.Button(self, text="🎣 АВТОРЫБАЛКА", command=self.toggle_auto)'
assert s.count(c) == 1, "якорь b_auto"
s = s.replace(c, '        self.b_auto = ttk.Button(self.page_fish, text="🎣 АВТОРЫБАЛКА", command=self.toggle_auto)  # TOP-TABS v9', 1)
open(p, "w", encoding="utf-8").write(s)
print("✅ TOP-TABS v9: разделы Рыбалка / Карта")
