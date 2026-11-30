"""OLIVER-PANIC v4: глобальный хоткей паники через XGrabKey (X11).
Комбинации: "shift+F4", "ctrl+shift+F4", "Pause". Граб берётся во всех
вариантах Lock/NumLock — иначе с включённым NumLock хоткей не сработает.
Занятость (BadAccess) ловится честно через CatchError.
Ничего не кликает: только сообщает callback'у «СТОП».
"""
import select
import threading
from Xlib import X, XK, display, error

MODS = {"shift": X.ShiftMask, "ctrl": X.ControlMask, "control": X.ControlMask,
        "alt": X.Mod1Mask, "super": X.Mod4Mask, "win": X.Mod4Mask}
LOCKS = [0, X.LockMask, X.Mod2Mask, X.LockMask | X.Mod2Mask]
FALLBACK = ["shift+F4", "ctrl+shift+F4", "shift+F3", "ctrl+shift+F3",
            "Pause", "Scroll_Lock", "shift+F2", "ctrl+shift+F2"]


def parse(spec):
    toks = [t.strip() for t in str(spec).split("+") if t.strip()]
    if not toks:
        return "F4", 0
    mask = 0
    for t in toks[:-1]:
        mask |= MODS.get(t.lower(), 0)
    return toks[-1], mask


def _grab(d, root, spec):
    key, mask = parse(spec)
    kc = d.keysym_to_keycode(XK.string_to_keysym(key))
    if not kc:
        return None, "нет такой клавиши: %s" % key
    ec = error.CatchError(error.BadAccess, error.BadValue)
    got = []
    for lock in LOCKS:
        root.grab_key(kc, mask | lock, True,
                      X.GrabModeAsync, X.GrabModeAsync, onerror=ec)
        got.append(mask | lock)
    d.sync()
    if ec.get_error():
        for m in got:
            try:
                root.ungrab_key(kc, m)
            except Exception:
                pass
        d.sync()
        return None, "занята другой программой"
    return (kc, got), "свободна"


def try_grab(spec):
    d = display.Display()
    try:
        got, msg = _grab(d, d.screen().root, spec)
        if got is None:
            return False, msg
        kc, masks = got
        for m in masks:
            d.screen().root.ungrab_key(kc, m)
        d.sync()
        return True, "свободна"
    finally:
        d.close()


class Panic:
    def __init__(self, key="shift+F4", on_panic=None, fallback=True):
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

    def _run(self):
        d = display.Display()
        root = d.screen().root
        specs = [self.requested]
        if self.fallback:
            specs += [s for s in FALLBACK if s != self.requested]
        picked = None
        for s in specs:
            got, _ = _grab(d, root, s)
            if got is not None:
                picked = (s, got)
                break
        if picked is None:
            self.error = "все клавиши паники заняты другой программой"
            d.close()
            return
        self.key = picked[0]
        kc, masks = picked[1]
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
            for m in masks:
                try:
                    root.ungrab_key(kc, m)
                except Exception:
                    pass
            try:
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
        print("какие комбинации свободны для паники:")
        for k in FALLBACK:
            ok, msg = try_grab(k)
            print("  %-16s %s" % (k, "СВОБОДНА" if ok else msg))
        return
    key = config.load().get("act", {}).get("panic_key", "shift+F4")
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
        print("клавиша %s НЕ ЗАХВАЧЕНА: %s" % (key, p.error))
        print("свободные комбинации:")
        for k in FALLBACK:
            ok, _ = try_grab(k)
            if ok:
                print("  %s" % k)
        p.stop()
        raise SystemExit(1)
    print("")
    print(">>> НАЖМИ: %s <<<   (в любом окне, %.0f с)" % (p.key, secs))
    print("")
    t0 = time.monotonic()
    ok = hit.wait(secs)
    p.stop()
    if ok:
        print("ПАНИКА СРАБОТАЛА за %.0f мс — %s работает глобально"
              % ((time.monotonic() - t0) * 1000, p.key))
    else:
        print("%s не нажата за %.0f с — повтори тест" % (p.key, secs))
        raise SystemExit(1)


if __name__ == "__main__":
    _main()
