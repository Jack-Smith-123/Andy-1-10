"""OLIVER-LOOP v5: рабочий поток + СУХОЙ движок решений.
Захват+анализ в потоке, Tk читает результат. Путь кадра как в реплее.
v3: на fire — ворота act/gates + сухой план мыши act/mouse (dry_run),
затем окно VERIFY: ищем полосу мини-игры (в сухом прогоне кликаешь ТЫ).
Реальных кликов НЕТ: act.enabled=False, dry_run=True.
"""
import re
import threading
import time
from collections import deque
import numpy as np
from app.session import Session
from brain.trigger import Trigger
from vision import engine
from vision.capture import Capture
from app import gamewin
from app.focus import Focus
from act import gates, mouse, verify, winfind, xstate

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
        self.dry_strikes = 0
        self.gate_last = None
        self.verify_events = deque(maxlen=100)
        self._verify_until = 0.0
        self._verify_from = 0.0
        self._verify_next = 0.0
        self._verify_reg = None
        self._last_ptr = None
        self._last_move_ms = -1e9
        self._last_anchor_ms = -1e9
        self._prev_fires = 0
        self.m = None
        self.win_rects = []
        self.verify_ms = 0.0
        self.real_strikes = 0
        self.phase = "idle"

        self.focus = None
        self.mode = "scan"
        self.fps_now = 0
        self._mini_band = None
        self._r_now = None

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
        self.dry_strikes = 0
        self.gate_last = None
        self.verify_events.clear()
        self.real_strikes = 0
        self.phase = "idle"
        self._verify_from = 0.0
        self._last_ptr = None
        self._last_move_ms = -1e9
        self._last_anchor_ms = -1e9
        self._prev_fires = 0
        with self._lock:
            self.latest = None
        self.mode = "scan"; self._mini_band = None; self._r_now = None
        if self.focus is not None:
            self.focus.reset()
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
                    "КЛЁВ ПОДТВЕРЖДЁН t=%.0f мс — СЕЙЧАС БЫ ПОДСЁК (режим ЖДАТЬ)" % t_ms, "ok")
            else:
                self.bus.log("brain", "взвод готов снова t=%.0f мс (покой %.0f мс)"
                    % (t_ms, self.tr.calm_ms), "dim")

    def _wide_region(self, cap):
        """OLIVER-REGION-SOURCE v1: окно игры / луч / фиксированная область."""
        mon = [int(self.mon["width"]), int(self.mon["height"])]
        src = self.cfg.get("screen", {}).get("source", "window")
        gw = getattr(self, "_gw", None)
        if gw is None:
            gw = self._gw = gamewin.GameWin(self.cfg)
        if src == "ray":
            try:
                from app import ray
                now = time.monotonic()
                if now - getattr(self, "_win_at", 0.0) > 2.0:
                    self._win_at = now
                    self._win = gw.get(force=True)
                g = ray.solve(self.cfg, mon, self._last_ptr, self._win)
                self.geom = g
                if g:
                    return g["reg"]
            except Exception as e:
                self.bus.log("vision", "луч недоступен: %s" % e, "warn")
        else:
            self.geom = None
        if src == "window":
            reg = gw.region(mon)
            if reg:
                if not getattr(self, "_gw_ok", False):
                    self._gw_ok = True
                    self.bus.log("vision", "захват окна игры: %dx%d+%d+%d"
                        % (reg["width"], reg["height"], reg["left"], reg["top"]), "ok")
                return reg
            if getattr(self, "_gw_ok", True):
                self._gw_ok = False
                self.bus.log("vision", "окно игры не найдено — беру область из настроек", "warn")
        return cap.region(self.cfg)

    def _region(self, cap):
        """OLIVER-FOCUS-LIVE v1: SCAN окно / TRACK поплавок / MINI полоса."""
        wide = self._wide_region(cap)
        mon = [int(self.mon["width"]), int(self.mon["height"])]
        if self.focus is None:
            self.focus = Focus(self.cfg)
        anchor = None
        r0, reg0 = self._r_now, getattr(self, "reg_now", None)
        if r0 is not None and reg0:
            anchor = (reg0["left"] + int(r0["cx"]), reg0["top"] + int(r0["by"]))
        prev = self.focus.mode
        mode, reg, fps = self.focus.update(
            time.monotonic() * 1000.0, mon, wide,
            anchor=anchor, band=self._mini_band,
            verify_open=bool(self._verify_from))
        if prev == "mini" and mode != "mini":
            if self.tr is not None:
                self.tr.reset()
            self._prev_fires = 0
            self._mini_band = None
            self.phase = "idle"
            self.bus.log("vision", "мини-игра кончилась — ищу поплавок заново", "dim")
        if mode != prev:
            self.bus.log("vision", "фокус: %s -> %s (%s)" % (prev, mode, self.focus.why), "ok")
        self.mode, self.fps_now = mode, fps
        return reg or wide

    def _overlap(self, sx, sy):
        """Только ЖИВЫЕ окна: rects публикует UI каждый тик (publish_rects)."""
        for name, x0, y0, x1, y1 in self.win_rects:
            if x0 <= sx < x1 and y0 <= sy < y1:
                return True
        return False

    def _wide_reg(self):
        a = self.cfg.get("act", {})
        mw, mh = int(self.mon["width"]), int(self.mon["height"])
        try:
            ws = winfind.find(a.get("focus_match", "albion"))
            if ws:
                w = ws[0]
                x = max(0, min(int(w["x"]), mw - 1))
                y = max(0, min(int(w["y"]), mh - 1))
                return {"left": x, "top": y,
                        "width": max(40, min(int(w["w"]), mw - x)),
                        "height": max(40, min(int(w["h"]), mh - y))}
        except Exception:
            pass
        return {"left": 0, "top": 0, "width": mw, "height": mh}

    def _on_fire(self, t_ms, r, reg, xr):
        a = self.cfg.get("act", {})
        if r is None:
            return
        sx = int(reg["left"]) + int(r["cx"])
        sy = int(reg["top"]) + int(r["by"]) + int(a.get("click_dy", 3))
        mon = [int(self.mon["width"]), int(self.mon["height"])]
        state = dict(
            permit=("act" if a.get("enabled") else "wait"),
            focus=xr.active(),
            mon=mon, mon_was=self.cfg["screen"].get("mon") or mon,
            mouse_idle_ms=t_ms - self._last_move_ms,
            anchor_age_ms=t_ms - self._last_anchor_ms,
            lost=False, clip=bool(r.get("clip")),
            overlap=self._overlap(sx, sy), strikes=self.dry_strikes)
        ok, verdicts = gates.check(state, self.cfg)
        self.gate_last = (ok, verdicts)
        self.bus.log("act", "ворота: %s" % " ".join(
            ("+" if g else "-") + n for n, g, _ in verdicts), "ok" if ok else "warn")
        for n, g, why in verdicts:
            if not g:
                self.bus.log("act", "  закрыто %s: %s" % (n, why), "dim")
        lim = int(a.get("limit", 3))
        armed = bool(a.get("enabled")) and not a.get("dry_run", True) and ok
        if armed:
            if self.real_strikes < lim:
                self.m.strike(sx, sy)
                self.real_strikes += 1
                self.phase = "struck"
                self.bus.log("act", "ПОДСЕЧКА %d/%d: клик (%d,%d)"
                    % (self.real_strikes, lim, sx, sy), "warn")
            else:
                self.bus.log("act", "лимит подсечек %d исчерпан" % lim, "warn")
        elif a.get("dry_run", True):
            if self.dry_strikes < lim:
                self.m.strike(sx, sy)
                self.dry_strikes += 1
                self.bus.log("act", "СУХОЙ ПРОГОН: план подсечки %d/%d, цель (%d,%d)"
                    % (self.dry_strikes, lim, sx, sy), "ok")
            else:
                self.bus.log("act", "лимит сухих подсечек исчерпан", "dim")
        else:
            self.bus.log("act", "клик запрещён воротами", "warn")
        self._verify_from = t_ms
        self._verify_until = t_ms + float(a.get("verify_window_ms", 4000))
        self._verify_next = t_ms
        self._verify_reg = self._wide_reg()

    def _verify_tick(self, t_ms, cap):
        if not self._verify_from:
            return
        if t_ms > self._verify_until:
            self.bus.log("verify", "полосы не было за %.0f мс (в сухом прогоне кликаешь ты; если не кликал — ожидаемо)"
                % (t_ms - self._verify_from), "dim")
            self._verify_from = 0.0
            return
        if t_ms < self._verify_next or not self._verify_reg:
            return
        self._verify_next = t_ms + float(self.cfg.get("act", {}).get("verify_every_ms", 150))
        v0 = time.perf_counter()
        try:
            im = cap.grab(self._verify_reg)
            b = verify.band(np.asarray(im.convert("RGB")),
                            **self.cfg.get("act", {}).get("verify", {}))
        except Exception as e:
            self.bus.log("verify", "ошибка: %s" % e, "err")
            return
        self.verify_ms = (time.perf_counter() - v0) * 1000.0
        if b["found"]:
            self.bus.log("verify", "МИНИ-ИГРА через %.0f мс · полоса %dx%d @%d,%d · проверка %.1f мс"
                % (t_ms - self._verify_from, b["w"], b["h"],
                   self._verify_reg["left"] + b["x0"],
                   self._verify_reg["top"] + b["y0"], self.verify_ms), "ok")
            self.verify_events.append((t_ms, "mini", b["w"], b["h"]))
            self._verify_from = 0.0
            self.phase = "minigame"
            vr = self._verify_reg
            self._mini_band = (vr["left"] + b["x0"], vr["top"] + b["y0"],
                               vr["left"] + b["x1"], vr["top"] + b["y1"])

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
                # OLIVER-RES-ADAPT v1: захват по окну — разрешение не критично
                self.cfg["screen"]["mon"] = now_mon
                self.bus.log("vision", "разрешение %dx%d -> %dx%d: подстроился, захват по окну"
                    % (was[0], was[1], now_mon[0], now_mon[1]), "warn")
        self.tr = Trigger(self.cfg["trigger"])
        self.m = mouse.Mouse(self.cfg, self.bus)
        xr = xstate.XRead()
        t0 = time.monotonic()
        last = None
        self.bus.log("vision", "поток запущен: %dx%d, цель %d fps, взвод %.0f мс, сухой движок"
            % (now_mon[0], now_mon[1], int(self.cfg["screen"]["fps"]), self.tr.rearm_ms), "ok")
        try:
            while not self._stop.is_set():
                w0 = time.perf_counter()
                try:
                    reg = self._region(cap)
                    im = cap.grab(reg)
                    self.reg_now = reg
                    if self.mode == "mini":
                        b = verify.band(np.asarray(im.convert("RGB")),
                                        **self.cfg.get("act", {}).get("verify", {}))
                        self._mini_band = (reg["left"] + b["x0"], reg["top"] + b["y0"],
                                           reg["left"] + b["x1"], reg["top"] + b["y1"]) \
                            if b["found"] else None
                except Exception as e:
                    self.error = "захват сорвался: %s" % e
                    break
                w1 = time.perf_counter()
                try:
                    r = None if self.mode == "mini" else engine.analyze(im, self.cfg)
                except Exception as e:
                    r = None
                    self.bus.log("vision", "детектор: %s" % e, "err")
                w2 = time.perf_counter()
                if r is not None:
                    r.pop("arr", None)
                self._r_now = r
                t_ms = (time.monotonic() - t0) * 1000.0
                ptr = xr.pointer()
                if ptr:
                    if self._last_ptr is None or abs(ptr[0]-self._last_ptr[0])+abs(ptr[1]-self._last_ptr[1]) > 2:
                        self._last_move_ms = t_ms
                    self._last_ptr = ptr
                if r is not None:
                    self._last_anchor_ms = t_ms
                    self.target = (reg["left"] + int(r["cx"]),
                                     reg["top"] + int(r["by"]))
                st = "mini" if self.mode == "mini" else self.tr.feed(t_ms, r)
                if self.mode != "mini":
                    self.session.add(t_ms, st, r)
                self._state_log(st, t_ms)
                self._drain_events()
                if self.tr.fires > self._prev_fires:
                    self._prev_fires = self.tr.fires
                    self._on_fire(t_ms, r, reg, xr)
                self._verify_tick(t_ms, cap)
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
                period = 1.0 / max(1, int(getattr(self, "fps_now", 0) or self.cfg["screen"]["fps"]))
                self._stop.wait(max(0.001, period - (time.perf_counter() - w0)))
        finally:
            try:
                if cap.sct is not None:
                    cap.sct.close()
            except Exception:
                pass
            try:
                xr.close()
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
            self.bus.log("vision", "поток остановлен: %d кадров, сухих %d, реальных %d"
                % (self.frames, self.dry_strikes, self.real_strikes), "dim")
