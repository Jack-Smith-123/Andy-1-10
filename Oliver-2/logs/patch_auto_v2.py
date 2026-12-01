import os, sys
p = "ui/main_window.py"
src = open(p, encoding="utf-8").read()
if "AUTO-RUN v2" in src:
    print("уже пропатчено — пропускаю"); raise SystemExit(0)
a = "    def toggle_auto(self):"
b = "    def open_settings(self):"
assert src.count(a) == 1 and src.count(b) == 1, "якоря методов не найдены"
i, j = src.index(a), src.index(b)
assert i < j, "порядок методов неожиданный"
NEW = '''    def toggle_auto(self):  # AUTO-RUN v2
        if getattr(self, "_auto_job", None) is not None:
            self.after_cancel(self._auto_job)
            self._auto_job = None
            self.b_auto.configure(text="🎣 АВТОРЫБАЛКА", style="TButton")
            self.ctx.log("bot", "АВТОРЫБАЛКА: отсчёт отменён", "ok")
            return
        if self.auto_proc is not None:
            self._auto_stop()
            return
        if self.loop.active:
            self.stop()
            self.ctx.log("bot", "АВТОРЫБАЛКА: GUI-цикл остановлен", "ok")
        self.b_auto.configure(text="⏳ 5с: курсор на дом + Alt+Tab в игру")
        self.ctx.log("bot", "АВТОРЫБАЛКА: старт через 5 с — курсор на дом, фокус в игру", "ok")
        self._auto_job = self.after(5000, self._auto_start)

    def _auto_start(self):  # AUTO-RUN v2
        import os
        self._auto_job = None
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        script = os.path.join(root, "tools", "cycle_live.py")
        secs = str(int(self.cfg.get("auto_cycle", {}).get("secs", 3600)))
        cmd = [sys.executable, "-u", script, "--secs", secs, "--wet", "--human"]
        try:
            self.auto_proc = subprocess.Popen(cmd, cwd=root)
        except Exception as e:
            self.auto_proc = None
            self.b_auto.configure(text="🎣 АВТОРЫБАЛКА", style="TButton")
            self.ctx.log("bot", "АВТОРЫБАЛКА: ошибка %s: %s" % (type(e).__name__, e), "err")
            return
        self.b_auto.configure(text="⏹ СТОП АВТОРЫБАЛКИ", style="Stop.TButton")
        self.ctx.log("bot", "АВТОРЫБАЛКА запущена PID %d · лимит %s с" % (self.auto_proc.pid, secs), "ok")
        self.after(2000, self._auto_poll)

    def _auto_poll(self):  # AUTO-RUN v2
        if self.auto_proc is None:
            return
        if self.auto_proc.poll() is not None:
            rc = self.auto_proc.returncode
            self.auto_proc = None
            self.b_auto.configure(text="🎣 АВТОРЫБАЛКА", style="TButton")
            self.ctx.log("bot", "АВТОРЫБАЛКА завершена (код %s)" % rc, "ok")
            return
        self.after(2000, self._auto_poll)

    def _auto_stop(self):  # AUTO-RUN v2
        p = self.auto_proc
        self.auto_proc = None
        if p is not None:
            try:
                p.send_signal(signal.SIGINT)
                p.wait(timeout=5)
                self.ctx.log("bot", "АВТОРЫБАЛКА остановлена", "ok")
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
                self.ctx.log("bot", "АВТОРЫБАЛКА: процесс убит принудительно", "err")
        self.b_auto.configure(text="🎣 АВТОРЫБАЛКА", style="TButton")

'''
src = src[:i] + NEW + src[j:]
old = "    def panic_stop(self):\n"
assert src.count(old) == 1, "якорь panic_stop не найден"
ins = old + '        if getattr(self, "auto_proc", None) is not None:  # AUTO-RUN v2\n'
ins = ins + '            self._auto_stop()\n'
src = src.replace(old, ins, 1)
assert "AUTO-RUN v2" in src
open(p, "w", encoding="utf-8").write(src)
print("✅ AUTO-RUN v2: метод переписан, паника гасит subprocess")
