p = "ui/main_window.py"
src = open(p, encoding="utf-8").read()
if "AUTO-MODE v3" in src:
    print("уже пропатчено — пропускаю"); raise SystemExit(0)
a = "    def toggle_auto(self):"
b = "    def open_settings(self):"
assert src.count(a) == 1 and src.count(b) == 1, "якоря методов не найдены"
i, j = src.index(a), src.index(b)
assert i < j
NEW = '''    def _auto_cfg(self):  # AUTO-MODE v3
        return self.cfg.setdefault("auto_cycle", {})

    def _auto_label(self):  # AUTO-MODE v3
        try:
            on = bool(self._auto_cfg().get("enabled", False))
            run = self.auto_proc is not None or getattr(self, "_auto_job", None) is not None
            if not on:
                self.b_auto.configure(text="🎣 АВТОРЫБАЛКА: ВЫКЛ", style="TButton")
            elif run:
                self.b_auto.configure(text="🎣 АВТОРЫБАЛКА: ВКЛ · ИДЁТ", style="Stop.TButton")
            else:
                self.b_auto.configure(text="🎣 АВТОРЫБАЛКА: ВКЛ", style="Go.TButton")
        except Exception:
            pass

    def toggle_auto(self):  # AUTO-MODE v3 — только режим
        ac = self._auto_cfg()
        ac["enabled"] = not bool(ac.get("enabled", False))
        self.save_soon()
        if ac["enabled"]:
            self.ctx.log("bot", "АВТОРЫБАЛКА: режим ВКЛ — выбери ДЕЙСТВОВАТЬ (F2), потом СТАРТ (F1)", "ok")
        else:
            self._auto_stop()
            self.ctx.log("bot", "АВТОРЫБАЛКА: режим ВЫКЛ", "ok")
        self._auto_label()

    def _auto_begin(self):  # AUTO-MODE v3
        if self.loop.active:
            self.loop.stop()
            self.ctx.log("bot", "АВТОРЫБАЛКА: GUI-цикл остановлен", "ok")
        self._auto_job = self.after(5000, self._auto_start)
        self._auto_label()
        self.ctx.log("bot", "АВТОРЫБАЛКА: старт через 5 с — курсор на дом, Alt+Tab в игру", "ok")

    def _auto_start(self):  # AUTO-MODE v3
        import os
        self._auto_job = None
        ac = self._auto_cfg()
        if not bool(ac.get("enabled", False)) or self.ctx.permit != "act":
            self.ctx.log("bot", "АВТОРЫБАЛКА: отменена (ВЫКЛ или режим ЖДАТЬ)", "err")
            self._auto_label()
            return
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        script = os.path.join(root, "tools", "cycle_live.py")
        secs = str(int(ac.get("secs", 3600)))
        cmd = [sys.executable, "-u", script, "--secs", secs, "--wet", "--human"]
        try:
            self.auto_proc = subprocess.Popen(cmd, cwd=root)
        except Exception as e:
            self.auto_proc = None
            self.ctx.log("bot", "АВТОРЫБАЛКА: ошибка %s: %s" % (type(e).__name__, e), "err")
            self._auto_label()
            return
        self.ctx.log("bot", "АВТОРЫБАЛКА запущена PID %d · лимит %s с" % (self.auto_proc.pid, secs), "ok")
        self._auto_label()
        self.after(2000, self._auto_poll)

    def _auto_poll(self):  # AUTO-MODE v3
        if self.auto_proc is None:
            return
        if self.auto_proc.poll() is not None:
            rc = self.auto_proc.returncode
            self.auto_proc = None
            self.ctx.log("bot", "АВТОРЫБАЛКА завершена (код %s)" % rc, "ok")
            self._auto_label()
            return
        self.after(2000, self._auto_poll)

    def _auto_stop(self):  # AUTO-MODE v3
        if getattr(self, "_auto_job", None) is not None:
            try:
                self.after_cancel(self._auto_job)
            except Exception:
                pass
            self._auto_job = None
        pr = self.auto_proc
        self.auto_proc = None
        if pr is not None:
            try:
                pr.send_signal(signal.SIGINT)
                pr.wait(timeout=5)
                self.ctx.log("bot", "АВТОРЫБАЛКА остановлена", "ok")
            except Exception:
                try:
                    pr.kill()
                except Exception:
                    pass
                self.ctx.log("bot", "АВТОРЫБАЛКА: процесс убит принудительно", "err")
        self._auto_label()

'''
src = src[:i] + NEW + src[j:]
GT = "\n".join([
 '        if bool(self.cfg.get("auto_cycle", {}).get("enabled", False)):  # AUTO-MODE v3',
 '            if self.auto_proc is not None or getattr(self, "_auto_job", None) is not None:',
 '                self._auto_stop()',
 '            elif self.ctx.permit == "act":',
 '                self._auto_begin()',
 '            else:',
 '                self.ctx.log("bot", "АВТОРЫБАЛКА: включи ДЕЙСТВОВАТЬ (F2), потом СТАРТ", "err")',
 '            return', ''])
GW = "\n".join([
 '        if self.auto_proc is not None or getattr(self, "_auto_job", None) is not None:  # AUTO-MODE v3',
 '            self._auto_stop()',
 '            self.ctx.log("bot", "АВТОРЫБАЛКА остановлена: режим ЖДАТЬ", "ok")', ''])
GS = "        self._auto_stop()  # AUTO-MODE v3\n"
for hdr, ins in (("    def toggle(self):\n", GT),
                 ("    def stop(self):\n", GS),
                 ("    def on_wait(self):\n", GW)):
    assert src.count(hdr) == 1, "якорь не найден: " + hdr.strip()
    src = src.replace(hdr, hdr + ins, 1)
ab = '        self.b_auto.pack(fill="x", padx=6, pady=(8, 2))\n'
assert src.count(ab) == 1, "якорь кнопки не найден"
src = src.replace(ab, ab + "        self._auto_job = None\n        self._auto_label()  # AUTO-MODE v3\n", 1)
assert "AUTO-MODE v3" in src and src.count("_auto_begin") >= 2
open(p, "w", encoding="utf-8").write(src)
print("✅ AUTO-MODE v3: кнопка = режим, запуск через СТАРТ+ДЕЙСТВОВАТЬ")
