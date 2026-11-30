"""OLIVER-PANIC v3: глобальный хоткей через XGrabKey (X11).
Честно ловит BadAccess. Тест слушает ТОЛЬКО выбранную клавишу (без путаницы).
Рабочий режим (fallback=True) берёт запасную, если выбранная занята.
"""
import select
import threading
from Xlib import X, XK, display, error

FALLBACK = ["F4", "F8", "F9", "F10", "F12", "Pause", "Scroll_Lock",
            "Insert", "Home", "F1", "F2", "F3", "F5", "F6", "F7"]

def _keycode(d, key):
    return d.keysym_to_keycode(XK.string_to_keysym(key))

def try_grab(key):
    d = display.Display()
    try:
        kc = _keycode(d, key)
        if not kc:
            return False, "нет такой клавиши"
        root = d.screen().root
        ec = error.CatchError(error.BadAccess, error.BadValue)
        root.grab_key(kc, X.AnyModifier, True,
                      X.GrabModeAsync, X.GrabModeAsync, onerror=ec)
        d.sync()
        if ec.get_error():
            return False, "занята другой программой"
        root.ungrab_key(kc, X.AnyModifier)
        d.sync()
        return True, "свободна"
    finally:
        d.close()

class Panic:
    def __init__(self, key="F4", on_panic=None, fallback=True):
        self.requested = key
        self.key = key
        self.on_panic = on_panic
        self.fallback = fallback
        self._stop = threading.Event()
        self._thread = None
        self.error = None
        self.ready = False
        self.pressed = 0

    def start(self):
        if self._thread and self._thread.is_alive():
            return False
        self._stop.clear()
        self.error = None
        self.ready = False
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return True

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None

    def _pick(self, d):
        keys = [self.requested]
        if self.fallback:
            keys += [k for k in FALLBACK if k != self.requested]
        root = d.screen().root
        for k in keys:
            kc = _keycode(d, k)
            if not kc:
                continue
            ec = error.CatchError(error.BadAccess, error.BadValue)
            root.grab_key(kc, X.AnyModifier, True,
                          X.GrabModeAsync, X.GrabModeAsync, onerror=ec)
            d.sync()
            if not ec.get_error():
                self.key = k
                return kc
        return None

    def _run(self):
        d = display.Display()
        root = d.screen().root
        kc = self._pick(d)
        if kc is None:
            self.error = "клавиша %s занята другой программой" % self.requested
            d.close()
            return
        self.ready = True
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
    from app import config
    args = sys.argv[1:]
    if "--scan" in args:
        print("какие клавиши свободны для паники:")
        for k in FALLBACK:
            ok, msg = try_grab(k)
            print("  %-12s %s" % (k, "СВОБОДНА" if ok else msg))
        return
    cfg = config.load()
    key = cfg.get("act", {}).get("panic_key", "F4")
    secs = 15.0
    for a in args:
        try:
            secs = float(a)
        except ValueError:
            pass
    hit = threading.Event()
    p = Panic(key, on_panic=hit.set, fallback=False)
    if not p.start():
        print("уже запущен")
        raise SystemExit(1)
    for _ in range(40):
        if p.ready or p.error:
            break
        time.sleep(0.05)
    if p.error:
        print("клавиша %s ЗАНЯТА другой программой — выбери другую." % key)
        print("свободные клавиши:")
        for k in FALLBACK:
            ok, _ = try_grab(k)
            if ok:
                print("  %s" % k)
        p.stop()
        raise SystemExit(1)
    print("")
    print(">>> НАЖМИ КЛАВИШУ: %s <<<   (в любом окне, %.0f с)" % (p.key, secs))
    print("")
    t0 = time.monotonic()
    ok = hit.wait(secs)
    p.stop()
    if ok:
        print("ПАНИКА СРАБОТАЛА за %.0f мс — клавиша %s работает глобально"
              % ((time.monotonic() - t0) * 1000, p.key))
    else:
        print("клавиша %s не нажата за %.0f с — повтори тест" % (p.key, secs))
        raise SystemExit(1)

if __name__ == "__main__":
    _main()
