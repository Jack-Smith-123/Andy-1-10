"""OLIVER-LOOP v8.2: AIM→CAST→HUNT→TRACK→MINI→AIM.
До заброса поплавок НЕ ищем (иначе цепляется за персонажа/удочку).
Заброс виден по красной полосе заряда; когда её отпустили — луч ЗАМОРАЖИВАЕТСЯ
и поплавок ищется только в этом коридоре (курсор потом можно двигать).
VERIFY ищет полосу мини-игры; после мини-игры — снова AIM.
"""
import threading
import time
from collections import deque
import numpy as np
from app import gamewin, ray
from app.focus import Focus
from app.session import Session
from brain.trigger import Trigger
from vision import engine, scan, castbar
from vision.capture import Capture
from act import gates, mouse, verify, winfind, xstate


class Loop:
    def __init__(self, cfg, bus):
        self.cfg = cfg; self.bus = bus
        self.session = Session()
        self.tr = None; self.mon = None; self.error = None
        self.frames = 0; self.fps = 0.0
        self.grab_ms = self.analyze_ms = self.work_ms = 0.0
        self.dt_min = 0.0; self.dt_fast = 0
        self.states = deque(maxlen=600); self.events = deque(maxlen=200)
        self.latest = None
        self._lock = threading.Lock(); self._stop = threading.Event(); self._thread = None
        self._seen = 0; self._prev = None
        self.dry_strikes = 0; self.real_strikes = 0
        self.gate_last = None
        self.verify_events = deque(maxlen=100); self.verify_ms = 0.0
        self._verify_until = self._verify_from = self._verify_next = 0.0
        self._verify_reg = None
        self._last_ptr = None; self._last_move_ms = -1e9; self._last_anchor_ms = -1e9
        self._prev_fires = 0
        self.m = None; self.win_rects = []; self.phase = "idle"; self.bot_moving = False
        self.geom = None; self.outside = 0; self.scenery = 0
        self.target = None; self.reg_now = None
        self.focus = None; self.mode = "scan"; self.fps_now = 0
        self._mini_band = None; self._r_now = None
        self._gw = None; self._gw_ok = False; self._win = None; self._win_at = 0.0
        self.pv_base = None; self._pv_at = 0.0
        self._gate_off = False; self._out_since = None
        self.cast_state = "aim"; self._frozen = None
        self._cast_gone = None; self._hunt_since = None; self._cast_bar = None

    @property
    def active(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        if self.active:
            return False
        self.error = None; self.frames = 0; self.fps = 0.0
        self.dt_min = 0.0; self.dt_fast = 0
        self.states.clear(); self.events.clear(); self.session.reset()
        self._seen = 0; self._prev = None
        self.dry_strikes = 0; self.real_strikes = 0; self.gate_last = None
        self.verify_events.clear(); self.phase = "idle"
        self._verify_from = 0.0; self._mini_band = None; self._r_now = None
        self._last_ptr = None; self._last_move_ms = -1e9; self._last_anchor_ms = -1e9
        self._prev_fires = 0; self.outside = 0; self.scenery = 0; self.target = None
        self.mode = "scan"; self.pv_base = None; self._pv_at = 0.0
        self._gate_off = False; self._out_since = None
        self.cast_state = "aim"; self._frozen = None
        self._cast_gone = None; self._hunt_since = None; self._cast_bar = None
        if self.focus is not None:
            self.focus.reset()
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
            t.join(timeout=3.0)
            if t.is_alive():
                self.bus.log("vision", "поток не встал за 3 с — второй не запускаю", "err")
                return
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
                "ПОТЕРЯ ЯКОРЯ: красного нет" if st == "lost" else "мелкий якорь", t_ms), "warn")
        elif prev in ("lost", "noise"):
            self.bus.log("brain", "якорь вернулся: %s (t=%.0f мс)" % (st, t_ms), "dim")

    def _drain_events(self):
        ev = self.tr.events
        while self._seen < len(ev):
            t_ms, name = ev[self._seen]; self._seen += 1
            self.events.append((t_ms, name))
            if name == "fire":
                self.bus.log("brain", "КЛЁВ ПОДТВЕРЖДЁН t=%.0f мс" % t_ms, "ok")
            else:
                self.bus.log("brain", "взвод готов снова t=%.0f мс" % t_ms, "dim")

    def _overlap(self, sx, sy):
        for name, x0, y0, x1, y1 in self.win_rects:
            if x0 <= sx < x1 and y0 <= sy < y1:
                return True
        return False

    def _ray_geom(self, mon):
        if not self.cfg.get("ray", {}).get("on", True):
            return None
        now = time.monotonic()
        if now - self._win_at > 1.5:
            self._win_at = now
            if self._gw is None:
                self._gw = gamewin.GameWin(self.cfg)
            self._win = self._gw.get(force=True)
        try:
            return ray.solve(self.cfg, mon, self._last_ptr, self._win)
        except Exception:
            return None

    def _wide_region(self, cap):
        mon = [int(self.mon["width"]), int(self.mon["height"])]
        if self._gw is None:
            self._gw = gamewin.GameWin(self.cfg)
        if self.cfg.get("screen", {}).get("source", "window") == "window":
            reg = self._gw.region(mon)
            if reg:
                if not self._gw_ok:
                    self._gw_ok = True
                    self.bus.log("vision", "захват окна игры: %dx%d+%d+%d"
                                 % (reg["width"], reg["height"], reg["left"], reg["top"]), "ok")
                return reg
            if self._gw_ok:
                self._gw_ok = False
                self.bus.log("vision", "окно игры не найдено — беру область из настроек", "warn")
        return cap.region(self.cfg)

    def _region(self, cap):
        mon = [int(self.mon["width"]), int(self.mon["height"])]
        self.geom = self._ray_geom(mon)
        wide = self._wide_region(cap)
        if self.focus is None:
            self.focus = Focus(self.cfg)
        anchor = None
        r0, reg0 = self._r_now, self.reg_now
        if r0 is not None and reg0:
            anchor = (reg0["left"] + int(r0["cx"]), reg0["top"] + int(r0["by"]))
        prev = self.focus.mode
        mode, reg, fps = self.focus.update(
            time.monotonic() * 1000.0, mon, wide,
            anchor=anchor, band=self._mini_band, verify_open=bool(self._verify_from))
        if prev == "mini" and mode != "mini":
            if self.tr is not None:
                self.tr.reset()
            self._prev_fires = 0; self._mini_band = None; self.phase = "idle"
            self.cast_state = "aim"; self._frozen = None
            self.bus.log("vision", "мини-игра кончилась — жду новый заброс", "dim")
        if mode != prev:
            self._gate_off = False; self._out_since = None
            self.bus.log("vision", "фокус: %s -> %s (%s)" % (prev, mode, self.focus.why), "ok")
        self.mode, self.fps_now = mode, fps
        return reg or wide

    def _ensure_mouse(self):
        """OLIVER-CASTFUSE v1.1: ЛКМ через XRecord, лениво, один раз."""
        if getattr(self, "_mw_tried", False):
            return getattr(self, "_mw", None)
        self._mw_tried = True
        self._mw = None
        if not self.cfg.get("cast", {}).get("use_mouse", True):
            return None
        try:
            from act.mousewatch import MouseWatch
            mw = MouseWatch()
            if mw.start():
                self._mw = mw
                self.bus.log("vision", "мышь: XRecord наблюдает ЛКМ (без граба)", "ok")
            else:
                self.bus.log("vision", "мышь: %s — заброс только по пикселям"
                             % (mw.error or "нет XRecord"), "warn")
        except Exception as e:
            self.bus.log("vision", "мышь: %s — заброс только по пикселям" % e, "warn")
        return self._mw

    def _gone_ms(self, cs):
        """Отпускание ЛКМ — чистый сигнал, дебаунг короткий."""
        mw = getattr(self, "_mw", None)
        if mw is not None and mw.ok:
            return float(cs.get("release_ms", 120))
        return float(cs.get("gone_ms", 400))

    def _cast_signal(self, im, t_ms):
        """OLIVER-CASTFUSE v1.3: заброс = ЛКМ зажата + полоса виделась В ЭТОМ забросе.
        v1.3: если подтвердили по мыши, а в этом кадре полосы нет — подставляем
        последнюю известную геометрию. Без этого preview падал KeyError 'x0'.
        """
        arr = np.asarray(im.convert("RGB"))
        cb = castbar.detect(arr, self.cfg)
        cs = self.cfg.get("cast", {})
        mw = self._ensure_mouse()
        cb["mouse"] = "выкл"
        if cb.get("found"):
            self._bar_box = {k: cb[k] for k in ("x0", "y0", "x1", "y1", "w", "h") if k in cb}
        if mw is None or not mw.ok:
            if cb.get("found"):
                self._bar_at = t_ms
            return cb
        if mw.presses != getattr(self, "_mw_presses", -1):
            self._mw_presses = mw.presses
            self._bar_at = -1e9
        if cb.get("found"):
            self._bar_at = t_ms
        seen = (t_ms - getattr(self, "_bar_at", -1e9)) <= float(cs.get("bar_ttl_ms", 600))
        hms = mw.held_for_ms()
        cb["mouse"] = ("держ %.0fмс" % hms) if mw.held else ("отпущ %.0fмс" % mw.since_release_ms())
        if self.cast_state == "aim":
            cb["found"] = bool(mw.held and hms >= float(cs.get("hold_ms", 150)) and seen)
        elif self.cast_state == "cast":
            cb["found"] = bool(mw.held)
        if cb.get("found") and "x0" not in cb:
            box = getattr(self, "_bar_box", None)
            if box:
                cb.update(box); cb["fused"] = True
        return cb
    def _wide_reg(self):
        a = self.cfg.get("act", {})
        mw, mh = int(self.mon["width"]), int(self.mon["height"])
        try:
            ws = winfind.find(a.get("focus_match", "albion"))
            if ws:
                w = ws[0]
                x = max(0, min(int(w["x"]), mw - 1)); y = max(0, min(int(w["y"]), mh - 1))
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
        armed_now = bool(a.get("enabled")) and not a.get("dry_run", True)
        state = dict(
            permit=("act" if a.get("enabled") else "wait"),
            focus=xr.active(), mon=mon, mon_was=self.cfg["screen"].get("mon") or mon,
            mouse_idle_ms=t_ms - self._last_move_ms,
            anchor_age_ms=t_ms - self._last_anchor_ms,
            lost=False, clip=bool(r.get("clip")), overlap=self._overlap(sx, sy),
            strikes=(self.real_strikes if armed_now else self.dry_strikes))
        ok, verdicts = gates.check(state, self.cfg)
        self.gate_last = (ok, verdicts)
        self.bus.log("act", "ворота: %s" % " ".join(
            ("+" if g else "-") + n for n, g, _ in verdicts), "ok" if ok else "warn")
        for n, g, why in verdicts:
            if not g:
                self.bus.log("act", "  закрыто %s: %s" % (n, why), "dim")
        lim = int(a.get("limit", 0))
        if armed_now and ok:
            if lim <= 0 or self.real_strikes < lim:
                self.bot_moving = True
                try:
                    self.m.strike(sx, sy)
                finally:
                    self.bot_moving = False
                self._last_ptr = None
                self.real_strikes += 1; self.phase = "struck"
                self.bus.log("act", "ПОДСЕЧКА %d%s: клик (%d,%d)"
                             % (self.real_strikes, "" if lim <= 0 else "/%d" % lim, sx, sy), "warn")
            else:
                self.bus.log("act", "лимит подсечек %d исчерпан" % lim, "warn")
        elif a.get("dry_run", True):
            if lim <= 0 or self.dry_strikes < lim:
                self.m.strike(sx, sy); self.dry_strikes += 1
                self.bus.log("act", "СУХОЙ ПРОГОН: план подсечки %d, цель (%d,%d)"
                             % (self.dry_strikes, sx, sy), "ok")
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
            self.bus.log("verify", "полосы не было за %.0f мс" % (t_ms - self._verify_from), "dim")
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
            vr = self._verify_reg
            self.bus.log("verify", "МИНИ-ИГРА через %.0f мс · полоса %dx%d · проверка %.1f мс"
                         % (t_ms - self._verify_from, b["w"], b["h"], self.verify_ms), "ok")
            self.verify_events.append((t_ms, "mini", b["w"], b["h"]))
            self._mini_band = (vr["left"] + b["x0"], vr["top"] + b["y0"],
                               vr["left"] + b["x1"], vr["top"] + b["y1"])
            self._verify_from = 0.0
            self.phase = "minigame"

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
            elif list(was) != now_mon:
                self.cfg["screen"]["mon"] = now_mon
                self.bus.log("vision", "разрешение %dx%d -> %dx%d: подстроился"
                             % (was[0], was[1], now_mon[0], now_mon[1]), "warn")
        self.tr = Trigger(self.cfg["trigger"])
        self.m = mouse.Mouse(self.cfg, self.bus)
        xr = xstate.XRead()
        t0 = time.monotonic(); last = None
        self.bus.log("vision", "поток запущен: %dx%d, взвод %.0f мс"
                     % (now_mon[0], now_mon[1], self.tr.rearm_ms), "ok")
        try:
            while not self._stop.is_set():
                w0 = time.perf_counter()
                t_ms = (time.monotonic() - t0) * 1000.0
                ptr = xr.pointer()
                if ptr:
                    if not self.bot_moving:
                        if self._last_ptr is None or abs(ptr[0]-self._last_ptr[0])+abs(ptr[1]-self._last_ptr[1]) > 2:
                            self._last_move_ms = t_ms
                    self._last_ptr = ptr
                try:
                    reg = self._region(cap)
                    im = cap.grab(reg)
                    self.reg_now = reg
                except Exception as e:
                    self.error = "захват сорвался: %s" % e
                    break
                w1 = time.perf_counter()
                if self.mode == "mini":
                    b = verify.band(np.asarray(im.convert("RGB")),
                                    **self.cfg.get("act", {}).get("verify", {}))
                    self._mini_band = (reg["left"] + b["x0"], reg["top"] + b["y0"],
                                       reg["left"] + b["x1"], reg["top"] + b["y1"]) if b["found"] else None
                    r = None
                elif self.mode == "scan":
                    cb = self._cast_signal(im, t_ms)
                    self._cast_bar = cb
                    cs = self.cfg.get("cast", {})
                    if self.cast_state == "aim":
                        if cb["found"]:
                            self.cast_state = "cast"; self._cast_gone = None; self._cast_since = t_ms
                            self.bus.log("vision", "ЗАБРОС: красная полоса заряда — жду отпускания", "ok")
                        r = None
                    elif self.cast_state == "cast":
                        if t_ms - getattr(self, "_cast_since", t_ms) >= float(cs.get("cast_max_ms", 6000)):
                            self.cast_state = "hunt"; self._hunt_since = t_ms
                            self._frozen = self.geom; self._cast_bar = None
                            self.bus.log("vision", "заброс >%.0f мс без отпускания — принудительно HUNT"
                                         % float(cs.get("cast_max_ms", 6000)), "warn")
                        elif cb["found"]:
                            self._cast_gone = None
                        else:
                            if self._cast_gone is None:
                                self._cast_gone = t_ms
                            if t_ms - self._cast_gone >= self._gone_ms(cs):
                                self.cast_state = "hunt"; self._hunt_since = t_ms
                                self._frozen = self.geom
                                self._gate_off = False; self._out_since = None
                                self.bus.log("vision", "ЗАБРОС отпущен — луч заморожен, ищу поплавок в коридоре", "ok")
                        r = None
                    else:  # hunt
                        if self._frozen:
                            self.geom = self._frozen
                        cands = scan.candidates(im, self.cfg)
                        calm = cands
                        r = None
                        if calm:
                            if self.geom and not self._gate_off:
                                g = self.geom
                                ins = [c for c in calm
                                       if ray.inside(reg["left"] + int(c["cx"]), reg["top"] + int(c["by"]),
                                                     g["cx"], g["cy"], g["ux"], g["uy"],
                                                     g["d0"], g["d1"], g["width"])]
                                if ins:
                                    r = ins[0]; self._out_since = None
                                else:
                                    if self._out_since is None:
                                        self._out_since = t_ms
                                    give = float(self.cfg.get("ray", {}).get("give_ms", 1200))
                                    if t_ms - self._out_since >= give:
                                        self._gate_off = True
                                        self.bus.log("vision", "коридор пуст %.0f мс — ищу по всему окну"
                                                     % (t_ms - self._out_since), "warn")
                                        r = calm[0]
                                    else:
                                        self.outside += 1
                            else:
                                r = calm[0]
                        if r is None and self._hunt_since is not None \
                                and t_ms - self._hunt_since >= float(cs.get("hunt_ms", 8000)):
                            self.cast_state = "aim"; self._frozen = None
                            self.bus.log("vision", "поплавок не найден за %.0f мс — жду новый заброс"
                                         % float(cs.get("hunt_ms", 8000)), "warn")
                else:
                    try:
                        r = engine.analyze(im, self.cfg)
                    except Exception as e:
                        r = None
                        self.bus.log("vision", "детектор: %s" % e, "err")
                w2 = time.perf_counter()
                if r is not None:
                    r.pop("arr", None)
                self._r_now = r
                if r is not None:
                    self._last_anchor_ms = t_ms
                    self.target = (reg["left"] + int(r["cx"]), reg["top"] + int(r["by"]))
                if self.mode == "mini":
                    st = "mini"
                elif self.mode == "scan" and self.cast_state in ("aim", "cast"):
                    st = self.cast_state
                else:
                    st = self.tr.feed(t_ms, r)
                if self.mode == "track" or (self.mode == "scan" and self.cast_state == "hunt"):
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
                    dt_ms = (now - last) * 1000.0
                    if self.dt_min == 0.0 or dt_ms < self.dt_min:
                        self.dt_min = dt_ms
                    if dt_ms < 50.0:
                        self.dt_fast += 1
                    inst = 1000.0 / dt_ms
                    self.fps = inst if self.fps == 0 else self.fps * 0.85 + inst * 0.15
                last = now
                if self.mode == "scan":
                    self.pv_base = (im, reg)
                else:
                    pv_ms = float(self.cfg.get("preview", {}).get("pv_refresh_ms", 350))
                    now_pv = time.monotonic()
                    if self.pv_base is None or (now_pv - self._pv_at) * 1000.0 >= pv_ms:
                        self._pv_at = now_pv
                        try:
                            wreg = self._wide_region(cap)
                            self.pv_base = (cap.grab(wreg), wreg)
                        except Exception:
                            pass
                with self._lock:
                    self.latest = (t_ms, r, im, st)
                period = 1.0 / max(1, int(self.fps_now or self.cfg["screen"]["fps"]))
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
            except Exception:
                path = None
            if path:
                self.bus.log("data", "сессия записана: %s (%d кадров)" % (path, len(self.session.rows)), "ok")
            self.bus.log("vision", "поток остановлен: %d кадров, сухих %d, реальных %d, вне коридора %d"
                         % (self.frames, self.dry_strikes, self.real_strikes, self.outside), "dim")
