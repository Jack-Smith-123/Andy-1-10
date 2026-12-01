p = "ui/main_window.py"
s = open(p, encoding="utf-8").read()
assert "DELAY-UI v7" not in s, "уже пропатчено"
a = '        ttk.Label(self.tab_auto, text="💡 Совет:'
assert s.count(a) == 1, "якорь вкладки"
k = s.index(a)
INS = "\n".join([
'        ttk.Label(self.tab_auto, text="Пауза перед стартом:", font=("DejaVu Sans", 10, "bold")).pack(anchor="w", padx=8, pady=(10, 2))  # DELAY-UI v7',
'        dr = ttk.Frame(self.tab_auto); dr.pack(fill="x", padx=16, pady=2)',
'        self.auto_delay_on = tk.BooleanVar(value=bool(ac.get("delay_on", True)))',
'        self.auto_delay_s = tk.StringVar(value=str(int(ac.get("delay_s", 5))))',
'        tk.Checkbutton(dr, text="делать паузу", variable=self.auto_delay_on, command=self.save_auto_delay, **CBKW()).pack(side="left")',
'        ttk.Entry(dr, textvariable=self.auto_delay_s, width=4).pack(side="left", padx=(10, 4))',
'        ttk.Label(dr, text="сек (0 = сразу)").pack(side="left")',
'        self.auto_delay_s.trace_add("write", lambda *a: self.save_auto_delay())',
''])
s = s[:k] + INS + s[k:]
open(p, "w", encoding="utf-8").write(s)
print("✅ DELAY-UI v7: галочка + поле секунд на вкладке")
