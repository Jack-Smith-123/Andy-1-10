"""Глобальные клавиши X11. F1/F2 — нажатие, F3 — удержание с автоповтором."""
import queue
import select
import threading
import time


class Hotkeys:
    def __init__(self, log=None):
        self.q = queue.Queue()
        self.log = log or (lambda *a, **k: None)
        self._thread = None
        self._stop = None
        self._last = {}
        self.active = {}
        self.failed = {}

    def start(self, mapping, hold=None):
        self.stop()
        self._last.clear()
        self.active = {}
        self.failed = {}
        ev = threading.Event()
        self._stop = ev
        self._thread = threading.Thread(
            target=self._run, args=(dict(mapping), dict(hold or {}), ev), daemon=True)
        self._thread.start()

    def stop(self):
        ev, t = self._stop, self._thread
        self._stop, self._thread = None, None
        if ev is not None:
            ev.set()
        if t is not None and t.is_alive():
            t.join(timeout=2.5)
            if t.is_alive():
                self.log("hotkeys", "старый поток не завершился — возможен конфликт", "warn")
        self.active = {}

    def drain(self):
        out = []
        while True:
            try:
                out.append(self.q.get_nowait())
            except queue.Empty:
                break
        return out

    def _run(self, mapping, hold, stop):
        try:
            from Xlib import X, XK, display
        except ImportError:
            self.log("hotkeys", "нет python-xlib — клавиши выключены", "err")
            return
        try:
            d = display.Display()
        except Exception as e:
            self.log("hotkeys", "X11 недоступен: %s" % e, "err")
            return
        root = d.screen().root
        masks = (0, X.LockMask, X.Mod2Mask, X.LockMask | X.Mod2Mask)
        errs = []

        def err(e, req):
            errs.append(type(e).__name__)

        press, holdc, names = {}, {}, {}
        for src, dst in ((mapping, press), (hold, holdc)):
            for name, cmd in src.items():
                code = d.keysym_to_keycode(XK.string_to_keysym(str(name)))
                if not code:
                    self.log("hotkeys", "клавиша не распознана: %s" % name, "warn")
                    continue
                if code in names:
                    self.log("hotkeys", "%s назначена дважды — работает только одно действие"
                             % name, "err")
                before = len(errs)
                for m in masks:
                    try:
                        root.grab_key(code, m, True, X.GrabModeAsync,
                                      X.GrabModeAsync, onerror=err)
                    except Exception as e:
                        errs.append(type(e).__name__)
                try:
                    d.sync()
                except Exception as e:
                    errs.append(type(e).__name__)
                bad = len(errs) - before
                if bad >= len(masks):
                    kind = errs[before] if bad else "BadAccess"
                    self.failed[name] = kind
                    self.log("hotkeys", "%s ЗАНЯТА (%s) — не работает. Закрой второй Andy "
                             "или выбери другую клавишу" % (name, kind), "err")
                    continue
                dst[code] = cmd
                names[code] = name
                if bad:
                    self.log("hotkeys", "%s: %d из %d комбинаций заняты системой, "
                             "чистое нажатие работает" % (name, bad, len(masks)), "warn")
        if not names:
            self.log("hotkeys", "ни одна клавиша не занята — выбери другие "
                     "в Настройки → Клавиши", "err")
            try:
                d.close()
            except Exception:
                pass
            return
        self.active = dict(names)
        self.log("hotkeys", "включены: " + ", ".join(
            "%s=%s" % (names[c], press.get(c) or holdc.get(c)) for c in names), "ok")
        fd = d.fileno()
        held, rel_at = {}, {}
        while not stop.is_set():
            try:
                now = time.monotonic()
                for code in list(rel_at):
                    if now >= rel_at[code]:
                        del rel_at[code]
                        held.pop(code, None)
                        self.q.put((holdc[code], False))
                r, _, _ = select.select([fd], [], [], 0.03 if rel_at else 0.2)
                if not r:
                    continue
                while True:
                    ev = d.next_event()
                    t = getattr(ev, "type", None)
                    code = getattr(ev, "detail", 0)
                    if t == X.KeyPress:
                        if code in holdc:
                            rel_at.pop(code, None)
                            if not held.get(code):
                                held[code] = True
                                self.q.put((holdc[code], True))
                        elif code in press:
                            cmd = press[code]
                            ts = time.monotonic()
                            if ts - self._last.get(cmd, 0.0) > 0.35:
                                self._last[cmd] = ts
                                self.q.put(cmd)
                    elif t == X.KeyRelease and code in holdc and held.get(code):
                        rel_at[code] = time.monotonic() + 0.09
                    if not d.pending_events():
                        break
            except Exception as e:
                if not stop.is_set():
                    self.log("hotkeys", "поток клавиш: %s" % e, "err")
                break
        for code in list(held):
            self.q.put((holdc[code], False))
        for code in names:
            for m in masks:
                try:
                    root.ungrab_key(code, m, onerror=err)
                except Exception:
                    pass
        try:
            d.sync()
            d.close()
        except Exception:
            pass
