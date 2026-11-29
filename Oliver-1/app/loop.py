"""OLIVER-LOOP v2: рабочий поток захвата+анализа. Tk только читает результат.
Путь кадра как в реплее: engine.analyze(im, cfg) -> Trigger.feed(t_ms, r).
v2: покадровый дамп сессии (app/session.py), запись при остановке.
Ввода нет ни одного.
"""
import threading
import time
from collections import deque

from app.session import Session
from brain.trigger import Trigger
from vision import engine
from vision.capture import Capture


class Loop:
    def __init__(self, cfg, bus):
        self.cfg = cfg
        self.bus = bus
        self.session = Session()
        self.tr = None
        self.mon = None
        self.error = None
        self.frames = 0
        self.fps = 0.0
        self.grab_ms = 0.0
        self.analyze_ms = 0.0
        self.work_ms = 0.0
        self.states = deque(maxlen=600)
        self.events = deque(maxlen=200)
        self.latest = None
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None
        self._seen = 0
        self._prev = None

    @property
    def active(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        if self.active:
            return False
        self.error = None
        self.frames = 0
        self.fps = 0.0
        self.states.clear()
        self.events.clear()
        self.session.reset()
        self._seen = 0
        self._prev = None
        with self._lock:
            self.latest = None
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return True

    def stop(self):
        self._stop.set()
        t = self._thread
        if t is not None and t.is_alive():
            t.join(timeout=2.0)
        self._thread = None

    def take(self):
        with self._lock:
            out, self.latest = self.latest, None
        return out

    def _state_log(self, st, t_ms):
        prev, self._prev = self._prev, st
        if st == prev:
            return
        if st in ("lost", "noise"):
            self.bus.log("brain", "%s (t=%.0f мс)" % (
                "ПОТЕРЯ ЯКОРЯ: красного нет" if st == "lost" else "мелкий якорь: n < min_n",
                t_ms), "warn")
        elif prev in ("lost", "noise"):
            self.bus.log("brain", "якорь вернулся: %s (t=%.0f мс)" % (st, t_ms), "dim")

    def _drain_events(self):
        ev = self.tr.events
        while self._seen < len(ev):
            t_ms, name = ev[self._seen]
            self._seen += 1
            self.events.append((t_ms, name))
            if name == "fire":
                self.bus.log("brain",
                             "КЛЁВ ПОДТВЕРЖДЁН t=%.0f мс — СЕЙЧАС БЫ ПОДСЁК (режим ЖДАТЬ)" % t_ms,
                             "ok")
            else:
                self.bus.log("brain", "взвод готов снова t=%.0f мс (покой %.0f мс)"
                             % (t_ms, self.tr.calm_ms), "dim")

    def _run(self):
        cap = Capture()
        try:
            self.mon = cap.open()
        except Exception as e:
            self.error = "захват недоступен: %s" % e
            return
        now_mon = [int(self.mon["width"]), int(self.mon["height"])]
        was = self.cfg["screen"].get("mon")
        if self.cfg.get("guard", {}).get("resolution", True):
            if not was:
                self.cfg["screen"]["mon"] = now_mon
                self.bus.log("vision", "разрешение зафиксировано: %dx%d" % tuple(now_mon), "ok")
            elif list(was) != now_mon:
                self.error = ("разрешение изменилось: было %dx%d, стало %dx%d — прицелься заново"
                              % (was[0], was[1], now_mon[0], now_mon[1]))
                return
        self.tr = Trigger(self.cfg["trigger"])
        t0 = time.monotonic()
        last = None
        self.bus.log("vision", "поток запущен: %dx%d, цель %d fps, взвод %.0f мс"
                     % (now_mon[0], now_mon[1], int(self.cfg["screen"]["fps"]),
                        self.tr.rearm_ms), "ok")
        try:
            while not self._stop.is_set():
                w0 = time.perf_counter()
                try:
                    reg = cap.region(self.cfg)
                    im = cap.grab(reg)
                except Exception as e:
                    self.error = "захват сорвался: %s" % e
                    break
                w1 = time.perf_counter()
                try:
                    r = engine.analyze(im, self.cfg)
                except Exception as e:
                    r = None
                    self.bus.log("vision", "детектор: %s" % e, "err")
                w2 = time.perf_counter()
                if r is not None:
                    r.pop("arr", None)
                t_ms = (time.monotonic() - t0) * 1000.0
                st = self.tr.feed(t_ms, r)
                self.session.add(t_ms, st, r)
                self._state_log(st, t_ms)
                self._drain_events()
                self.grab_ms = (w1 - w0) * 1000.0
                self.analyze_ms = (w2 - w1) * 1000.0
                self.work_ms = (w2 - w0) * 1000.0
                self.frames += 1
                self.states.append(st)
                now = time.monotonic()
                if last is not None and now > last:
                    inst = 1.0 / (now - last)
                    self.fps = inst if self.fps == 0 else self.fps * 0.85 + inst * 0.15
                last = now
                with self._lock:
                    self.latest = (t_ms, r, im, st)
                period = 1.0 / max(1, int(self.cfg["screen"]["fps"]))
                self._stop.wait(max(0.001, period - (time.perf_counter() - w0)))
        finally:
            try:
                if cap.sct is not None:
                    cap.sct.close()
            except Exception:
                pass
            try:
                path = self.session.save()
            except Exception as e:
                path = None
                self.bus.log("data", "дамп сессии не сохранён: %s" % e, "err")
            if path:
                self.bus.log("data", "сессия записана: %s (%d кадров)"
                             % (path, len(self.session.rows)), "ok")
            self.bus.log("vision", "поток остановлен: %d кадров" % self.frames, "dim")
