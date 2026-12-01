"""OLIVER-PVFEED v1: независимое зрение для ПРЕВЬЮ.
Захват + анализ, когда GUI-Loop остановлен (авторыбалка идёт subprocess'ом).
В игру ничего не отправляется."""
import threading
import time
from app import aim, gamewin, ray
from vision import scan
from vision.capture import Capture


class Feed:
                def __init__(self, cfg):
                                self.cfg = cfg
                                self.rate = 8.0
                                self.fps = 0.0
                                self.frames = 0
                                self.grab_ms = 0.0
                                self.work_ms = 0.0
                                self.err = None
                                self.reg = None
                                self.geom = None
                                self.mon = None
                                self._th = None
                                self._stop = threading.Event()
                                self._lock = threading.Lock()
                                self._item = None

                @property
                def active(self):
                                return self._th is not None and self._th.is_alive()

                def start(self):
                                if self.active:
                                                return False
                                self._stop.clear()
                                self.err = None
                                self._th = threading.Thread(target=self._run, daemon=True)
                                self._th.start()
                                return True

                def stop(self):
                                self._stop.set()
                                t = self._th
                                if t is not None and t.is_alive():
                                                t.join(timeout=2.0)
                                self._th = None

                def peek(self):
                                with self._lock:
                                                return self._item

                def _run(self):
                                cap = Capture()
                                try:
                                                self.mon = cap.open()
                                except Exception as e:
                                                self.err = "захват недоступен: %s" % e
                                                return
                                wh = [int(self.mon["width"]), int(self.mon["height"])]
                                gw = gamewin.GameWin(self.cfg)
                                last = None
                                try:
                                                while not self._stop.is_set():
                                                                t0 = time.perf_counter()
                                                                try:
                                                                                win = gw.get(force=True)
                                                                                reg = gw.region(wh) or dict(self.mon)
                                                                                im = cap.grab(reg)
                                                                except Exception as e:
                                                                                self.err = "кадр: %s" % e
                                                                                self._stop.wait(0.4)
                                                                                continue
                                                                t1 = time.perf_counter()
                                                                try:
                                                                                cands = scan.candidates(im, self.cfg)
                                                                except Exception as e:
                                                                                cands = []
                                                                                self.err = "анализ: %s" % e
                                                                ptr = None
                                                                try:
                                                                                ptr = aim.pointer_xy()
                                                                except Exception:
                                                                                ptr = None
                                                                geom = None
                                                                try:
                                                                                geom = ray.solve(self.cfg, wh, ptr, win)
                                                                except Exception:
                                                                                geom = None
                                                                t2 = time.perf_counter()
                                                                self.reg = reg
                                                                self.geom = geom
                                                                self.grab_ms = (t1 - t0) * 1000.0
                                                                self.work_ms = (t2 - t0) * 1000.0
                                                                self.frames += 1
                                                                now = time.monotonic()
                                                                if last is not None and now > last:
                                                                                inst = 1000.0 / (now - last)
                                                                                self.fps = inst if self.fps == 0 else self.fps * 0.85 + inst * 0.15
                                                                last = now
                                                                with self._lock:
                                                                                self._item = (im, reg, cands, geom, ptr, now)
                                                                self.err = None
                                                                period = 1.0 / max(1.0, float(self.rate))
                                                                self._stop.wait(max(0.005, period - (time.perf_counter() - t0)))
                                finally:
                                                try:
                                                                cap.sct.close()
                                                except Exception:
                                                                pass
