"""OLIVER-HOTKEYS v1: глобальные клавиши управления (F1/F2).
Замер: игра держит F1..F12 через XGrabKey, поэтому основной путь — XRecord:
только НАБЛЮДАЕМ нажатия, ничего не перехватываем и не отправляем.
Если RECORD недоступен — пробуем граб (с запасными модификаторами).
Антидребезг 350 мс: удержание клавиши не должно щёлкать режимом.
"""
import select
import threading
import time
from Xlib import X, XK, display, error
from Xlib.protocol import rq
try:
    from Xlib.ext import record
except Exception:
    record = None

MODS = {"shift": X.ShiftMask, "ctrl": X.ControlMask, "control": X.ControlMask,
        "alt": X.Mod1Mask, "super": X.Mod4Mask, "win": X.Mod4Mask}
REAL = X.ShiftMask | X.ControlMask | X.Mod1Mask | X.Mod4Mask
LOCKS = [0, X.LockMask, X.Mod2Mask, X.LockMask | X.Mod2Mask]
DEBOUNCE = 0.35


def parse(spec):
    toks = [t.strip() for t in str(spec).split("+") if t.strip()]
    if not toks:
        return "F1", 0
    m = 0
    for t in toks[:-1]:
        m |= MODS.get(t.lower(), 0)
    return toks[-1], m


class Hotkeys:
    def __init__(self, binds, on_key):
        self.binds = {k: v for k, v in (binds or {}).items() if v}
        self.on_key = on_key
        self.backend = None
        self.bound = {}
        self.error = None
        self.hits = 0
        self._last = {}
        self._stop = threading.Event()
        self._thread = None
        self._data = None
        self._ctx = None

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
        try:
            if self._data is not None and self._ctx is not None:
                self._data.record_disable_context(self._ctx)
                self._data.sync()
        except Exception:
            pass
        if self._thread:
            self._thread.join(timeout=1.5)
            self._thread = None

    def _fire(self, name):
        now = time.monotonic()
        if now - self._last.get(name, 0.0) < DEBOUNCE:
            return
        self._last[name] = now
        self.hits += 1
        try:
            self.on_key(name)
        except Exception:
            pass

    def _run(self):
        try:
            self._record()
            return
        except Exception as e:
            self.error = "XRecord: %s" % e
        try:
            self._grab()
        except Exception as e:
            self.error = "%s | граб: %s" % (self.error or "", e)

    def _record(self):
        if record is None:
            raise RuntimeError("расширение не импортируется")
        ctrl = display.Display()
        data = display.Display()
        self._data = data
        if not data.has_extension("RECORD"):
            raise RuntimeError("нет расширения RECORD")
        want = {}
        for name, spec in self.binds.items():
            key, mask = parse(spec)
            kc = data.keysym_to_keycode(XK.string_to_keysym(key))
            if kc:
                want[(kc, mask)] = name
        if not want:
            raise RuntimeError("клавиши не распознаны")
        ctx = ctrl.record_create_context(
            0, [record.AllClients],
            [{"core_requests": (0, 0), "core_replies": (0, 0),
              "ext_requests": (0, 0, 0, 0), "ext_replies": (0, 0, 0, 0),
              "delivered_events": (0, 0),
              "device_events": (X.KeyPress, X.KeyPress),
              "errors": (0, 0), "client_started": False, "client_died": False}])
        self._ctx = ctx
        self.backend = "record"
        self.bound = dict(self.binds)

        def cb(reply):
            if self._stop.is_set():
                return
            buf = getattr(reply, "data", None)
            if not buf:
                return
            try:
                while len(buf):
                    ev, buf = rq.EventField(None).parse_binary_value(
                        buf, data.display, None, None)
                    if ev is None:
                        break
                    if getattr(ev, "type", None) != X.KeyPress:
                        continue
                    kc = int(getattr(ev, "detail", 0))
                    st = int(getattr(ev, "state", 0)) & REAL
                    name = want.get((kc, st))
                    if name:
                        self._fire(name)
            except Exception:
                pass

        try:
            ctrl.record_enable_context(ctx, cb)
        finally:
            for obj, fn in ((ctrl, "record_free_context"),):
                try:
                    getattr(obj, fn)(ctx)
                except Exception:
                    pass
            try:
                ctrl.close()
            except Exception:
                pass
            try:
                data.close()
            except Exception:
                pass
            self._data = None
            self._ctx = None

    def _grab(self):
        d = display.Display()
        root = d.screen().root
        got = {}
        for name, spec in self.binds.items():
            for cand in (spec, "shift+" + spec, "ctrl+shift+" + spec):
                key, mask = parse(cand)
                kc = d.keysym_to_keycode(XK.string_to_keysym(key))
                if not kc:
                    continue
                ec = error.CatchError(error.BadAccess, error.BadValue)
                for lock in LOCKS:
                    root.grab_key(kc, mask | lock, True,
                                  X.GrabModeAsync, X.GrabModeAsync, onerror=ec)
                d.sync()
                if ec.get_error():
                    for lock in LOCKS:
                        try:
                            root.ungrab_key(kc, mask | lock)
                        except Exception:
                            pass
                    d.sync()
                    continue
                got[name] = (kc, mask, cand)
                break
        if not got:
            d.close()
            raise RuntimeError("все клавиши заняты другой программой")
        self.backend = "grab"
        self.bound = {n: v[2] for n, v in got.items()}
        try:
            while not self._stop.is_set():
                r, _, _ = select.select([d.fileno()], [], [], 0.2)
                if not r:
                    continue
                while d.pending_events():
                    ev = d.next_event()
                    if ev.type != X.KeyPress:
                        continue
                    for n, (kc, mask, _) in got.items():
                        if ev.detail == kc and (int(ev.state) & REAL) == mask:
                            self._fire(n)
                            break
        finally:
            for n, (kc, mask, _) in got.items():
                for lock in LOCKS:
                    try:
                        root.ungrab_key(kc, mask | lock)
                    except Exception:
                        pass
            try:
                d.sync()
            except Exception:
                pass
            d.close()


def _main():
    import sys
    from app import config
    hk = config.load().get("hotkeys", {})
    got = []
    h = Hotkeys({"run": hk.get("run", "F1"), "mode": hk.get("mode", "F2")},
                lambda n: got.append(n))
    h.start()
    time.sleep(1.0)
    print("бэкенд:", h.backend, "| занято:", h.bound, "| ошибка:", h.error)
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
    if secs > 0:
        print(">>> нажми %s и %s (%.0f с) <<<" % (h.bound.get("run"), h.bound.get("mode"), secs))
        time.sleep(secs)
        print("срабатываний:", h.hits, got)
    h.stop()


if __name__ == "__main__":
    _main()
