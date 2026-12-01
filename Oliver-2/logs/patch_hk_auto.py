p = "ui/main_window.py"
src = open(p, encoding="utf-8").read()
if "HK-AUTO v4" in src:
    print("уже пропатчено — пропускаю"); raise SystemExit(0)
P = []
P.append(("        self._hk_run = self._hk_mode = self._hk_panic = False",
 "        self._hk_run = self._hk_mode = self._hk_panic = False\n        self._hk_auto = False  # HK-AUTO v4"))
P.append(('"panic": hk.get("panic", "F3")}, on_key=self._hk_hit)',
 '"panic": hk.get("panic", "shift+F4"),\n                                "auto": hk.get("auto", "F3")}, on_key=self._hk_hit)  # HK-AUTO v4'))
P.append(('        elif name == "panic":\n            self._hk_panic = True',
 '        elif name == "panic":\n            self._hk_panic = True\n        elif name == "auto":\n            self._hk_auto = True  # HK-AUTO v4'))
P.append(('        if self._hk_mode:\n            self._hk_mode = False; self.toggle_mode()',
 '        if self._hk_mode:\n            self._hk_mode = False; self.toggle_mode()\n        if getattr(self, "_hk_auto", False):\n            self._hk_auto = False; self.toggle_auto()  # HK-AUTO v4'))
P.append(('            elif self.ctx.permit == "act":\n                self._auto_begin()\n            else:\n                self.ctx.log("bot", "АВТОРЫБАЛКА: включи ДЕЙСТВОВАТЬ (F2), потом СТАРТ", "err")',
 '            else:  # HK-AUTO v4: F1 работает всегда, F2 решает dry/wet\n                self._auto_begin()'))
P.append(('        if not bool(ac.get("enabled", False)) or self.ctx.permit != "act":\n            self.ctx.log("bot", "АВТОРЫБАЛКА: отменена (ВЫКЛ или режим ЖДАТЬ)", "err")',
 '        if not bool(ac.get("enabled", False)):  # HK-AUTO v4\n            self.ctx.log("bot", "АВТОРЫБАЛКА: отменена (режим ВЫКЛ)", "err")'))
P.append(('        cmd = [sys.executable, "-u", script, "--secs", secs, "--wet", "--human"]',
 '        wet = "--wet" if self.ctx.permit == "act" else "--dry"  # HK-AUTO v4\n        cmd = [sys.executable, "-u", script, "--secs", secs, wet, "--human"]'))
P.append(('                self.b_auto.configure(text="🎣 АВТОРЫБАЛКА: ВКЛ", style="Go.TButton")\n        except Exception:',
 '                self.b_auto.configure(text="🎣 АВТОРЫБАЛКА: ВКЛ", style="Go.TButton")\n            if on:  # HK-AUTO v4\n                self.b_run.configure(text=("■  СТОП  (F1)" if run else "▶  СТАРТ  (F1)"),\n                                     style=("Stop.TButton" if run else "Go.TButton"))\n            elif not self.loop.active:\n                self.b_run.configure(text="▶  СТАРТ  (F1)", style="Go.TButton")\n        except Exception:'))
for old, new in P:
    assert src.count(old) == 1, "якорь не найден: " + old[:60]
    src = src.replace(old, new, 1)
assert "HK-AUTO v4" in src
open(p, "w", encoding="utf-8").write(src)
print("✅ HK-AUTO v4: F3=рыбалка, F1 всегда стартует, F2=dry/wet")
