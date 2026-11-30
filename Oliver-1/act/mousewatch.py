"""OLIVER-MOUSEWATCH v2: наблюдение за ЛКМ через XRecord, БЕЗ граба.
Игра получает свои клики как обычно — мы только подсматриваем.
Время хранится в АБСОЛЮТНОМ monotonic, чтобы не путать базы с циклом.
"""
import threading
import time
from collections import deque

try:
    from Xlib import X, display
    from Xlib.ext import record
    from Xlib.protocol import rq
except Exception:
    record = None


class MouseWatch:
    def __init__(self):
        self.ok = False
        self.error = None
        self.held = False
        self.down_at = None
        self.up_at = None
        self.presses = 0
        self.releases = 0
        self.pairs = deque(maxlen=64)   # v2: готовые пары (down, up)
        self._stop = threading.Event()
        self._thread = None
        self._data = None
        self._ctx = None

    def held_for_ms(self):
        if not self.held or self.down_at is None:
            return 0.0
        return (time.monotonic() - self.down_at) * 1000.0

    def since_release_ms(self):
        if self.held or self.up_at is None:
            return 1e9
        return (time.monotonic() - self.up_at) * 1000.0

    def pop_pairs(self):
        """Готовые пары нажатие→отпускание, без гонки счётчиков."""
        out = []
        while True:
            try:
                out.append(self.pairs.popleft())
            except IndexError:
                break
        return out

    def start(self):
        if record is None:
            self.error = "расширение RECORD не импортируется"
            return False
        if self._thread and self._thread.is_alive():
            return self.ok
        self._stop.clear()
        self.error = None
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        for _ in range(40):
            if self.ok or self.error:
                break
            time.sleep(0.05)
        return self.ok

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

    def _run(self):
        ctrl = data = None
        try:
            ctrl = display.Display()
            data = display.Display()
            self._data = data
            if not data.has_extension("RECORD"):
                self.error = "нет расширения RECORD в этом X-сервере"
                return
            ctx = ctrl.record_create_context(
                0, [record.AllClients],
                [{"core_requests": (0, 0), "core_replies": (0, 0),
                  "ext_requests": (0, 0, 0, 0), "ext_replies": (0, 0, 0, 0),
                  "delivered_events": (0, 0),
                  "device_events": (X.KeyPress, X.ButtonRelease),
                  "errors": (0, 0), "client_started": False, "client_died": False}])
            self._ctx = ctx
            self.ok = True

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
                        t = getattr(ev, "type", None)
                        if t == X.ButtonPress and int(getattr(ev, "detail", 0)) == 1:
                            self.held = True
                            self.down_at = time.monotonic()
                            self.presses += 1
                        elif t == X.ButtonRelease and int(getattr(ev, "detail", 0)) == 1:
                            now = time.monotonic()
                            self.held = False
                            self.up_at = now
                            self.releases += 1
                            d = self.down_at
                            if d is not None and now > d:
                                self.pairs.append((d, now))
                            self.down_at = None
                except Exception:
                    pass

            ctrl.record_enable_context(ctx, cb)
            try:
                ctrl.record_free_context(ctx)
            except Exception:
                pass
        except Exception as e:
            self.error = "%s: %s" % (type(e).__name__, e)
        finally:
            self.ok = False
            for d in (ctrl, data):
                try:
                    if d is not None:
                        d.close()
                except Exception:
                    pass
            self._data = None
            self._ctx = None


def _main():
    import sys
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 8.0
    mw = MouseWatch()
    if not mw.start():
        print("НЕ ЗАПУСТИЛОСЬ:", mw.error)
        raise SystemExit(1)
    print("XRecord наблюдает ЛКМ. Кликай и ЗАЖИМАЙ левую кнопку %.0f с..." % secs)
    t0 = time.monotonic()
    p = r = 0
    while time.monotonic() - t0 < secs:
        if mw.presses != p:
            p = mw.presses
            print("  нажатие #%d" % p)
        if mw.releases != r:
            r = mw.releases
            print("  отпускание #%d (держали %.0f мс)"
                  % (r, (mw.up_at - mw.down_at) * 1000.0 if mw.down_at else 0))
        time.sleep(0.05)
    mw.stop()
    print("итого: нажатий %d, отпусканий %d" % (mw.presses, mw.releases))
    print("МЫШЬ OK" if mw.presses and mw.releases else "СОБЫТИЙ НЕ БЫЛО — повтори, кликая ЛКМ")


if __name__ == "__main__":
    _main()
