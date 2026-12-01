p = "ui/main_window.py"
s = open(p, encoding="utf-8").read()
assert "AUTO-DELAY v7" not in s, "уже пропатчено"
a = "    def _auto_begin(self):  # AUTO-MODE v3"
b = "    def _auto_start(self):  # AUTO-MODE v3"
assert s.count(a) == 1 and s.count(b) == 1, "якоря методов"
i = s.index(a); j = s.index(b)
assert i < j, "порядок методов"
NEW = "\n".join([
'    def _auto_begin(self):  # AUTO-DELAY v7',
'        if self.loop.active:',
'            self.loop.stop()',
'            self.ctx.log("bot", "АВТОРЫБАЛКА: GUI-цикл остановлен", "ok")',
'        ac = self._auto_cfg()',
'        d = int(ac.get("delay_s", 5)) if bool(ac.get("delay_on", True)) else 0',
'        self._auto_left = max(0, min(60, d))',
'        self._auto_count()',
'',
'    def _auto_count(self):  # AUTO-DELAY v7',
'        n = int(getattr(self, "_auto_left", 0))',
'        if n <= 0:',
'            self._auto_job = None',
'            self._auto_start()',
'            return',
'        self.b_auto.configure(text="⏳ %d с: курсор на дом + Alt+Tab" % n, style="Go.TButton")',
'        self.b_run.configure(text="■  СТОП  (F1)", style="Go.TButton")',
'        self.ctx.log("bot", "АВТОРЫБАЛКА: старт через %d с" % n, "dim")',
'        self._auto_left = n - 1',
'        self._auto_job = self.after(1000, self._auto_count)',
'',
'    def save_auto_delay(self):  # AUTO-DELAY v7',
'        ac = self._auto_cfg()',
'        ac["delay_on"] = bool(self.auto_delay_on.get())',
'        try:',
'            v = int(str(self.auto_delay_s.get()).strip() or "0")',
'        except Exception:',
'            v = 5',
'        ac["delay_s"] = max(0, min(60, v))',
'        self.save_soon()',
'',
''])
s = s[:i] + NEW + s[j:]
assert "AUTO-DELAY v7" in s
open(p, "w", encoding="utf-8").write(s)
print("✅ AUTO-DELAY v7: тикающий отсчёт + пауза из конфига")
