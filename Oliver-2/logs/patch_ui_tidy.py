p = "ui/main_window.py"
s = open(p, encoding="utf-8").read()
assert "UI-TIDY v8" not in s, "уже пропатчено"
a = '        self.mode_lab.pack(fill="x", padx=8, pady=(2, 0))'
assert s.count(a) == 1, "якорь mode_lab"
s = s.replace(a, '        # строка режима скрыта  # UI-TIDY v8', 1)
a = '        ttk.Checkbutton(self, text="поверх всех окон", variable=self.top_var,\n                        command=self.on_top).pack(anchor="w", padx=8)'
assert s.count(a) == 1, "якорь галочки"
s = s.replace(a, '        tk.Checkbutton(self, text="поверх всех окон", variable=self.top_var, command=self.on_top, **CBKW()).pack(anchor="w", padx=8)  # UI-TIDY v8', 1)
open(p, "w", encoding="utf-8").write(s)
print("✅ строка режима скрыта, галочка тёмная")
