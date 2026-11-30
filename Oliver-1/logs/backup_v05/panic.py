"""OLIVER-PANIC v1: глобальный хоткей паники через XGrabKey (X11).
Работает в любом окне, даже когда игра перехватила клавиатуру.
Ничего не кликает: только сообщает callback'у «СТОП».
"""
import select
import threading

class Panic:
    def __init__(self, key="F8", on_panic=None):
        self.key = key
        self.on_panic = on_panic
        self._stop = threading.Event()
        self._thread = None
        self.error = None
        self.pressed = 0

    def start(self):
        if self._thread and self._thread.is_alive():
            return False
        self._stop.clear()
        self.error = None
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return True

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None

    def _run(self):
        from Xlib import X, XK, display
        d = display.Display()
        kc = d.keysym_to_keycode(XK.string_to_keysym(self.key))
        root = d.screen().root
        try:
            root.grab_key(kc, X.AnyModifier, True, X.GrabModeAsync, X.GrabModeAsync)
            d.sync()
        except Exception as e:
            self.error = "не удалось захватить %s: %s" % (self.key, e)
            d.close()
            return
        try:
            while not self._stop.is_set():
                r, _, _ = select.select([d.fileno()], [], [], 0.2)
                if not r:
                    continue
                while d.pending_events():
                    ev = d.next_event()
                    if ev.type == X.KeyPress:
                        self.pressed += 1
                        if self.on_panic:
                            try:
                                self.on_panic()
                            except Exception:
                                pass
        finally:
            try:
                root.ungrab_key(kc, X.AnyModifier)
                d.sync()
            except Exception:
                pass
            d.close()

def _main():
    import sys
    import time
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
    hit = threading.Event()
    p = Panic("F8", on_panic=hit.set)
    if not p.start():
        print("уже запущен")
        raise SystemExit(1)
    print("нажми F8 в течение %.0f с (в любом окне, игра не нужна)..." % secs)
    t0 = time.monotonic()
    ok = hit.wait(secs)
    p.stop()
    if p.error:
        print("ОШИБКА:", p.error)
        raise SystemExit(1)
    if ok:
        print("ПАНИКА СРАБОТАЛА за %.0f мс — F8 работает глобально" % ((time.monotonic() - t0) * 1000))
    else:
        print("F8 не нажат за %.0f с — повтори тест" % secs)
        raise SystemExit(1)

if __name__ == "__main__":
    _main()
