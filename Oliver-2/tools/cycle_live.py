"""OLIVER-CYCLE-LIVE v17 — полный цикл: заброс -> ожидание клёва -> подсечка ->
мини-игра -> БЛОК -> повтор. --dry = только лог (ввод НЕ отправляется),
--wet = реальные мышь/клавиатура. Дом = куда навёл курсор перед запуском.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/cycle_live.py --secs 300 --wet
"""
import os
import signal
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import config, gamewin, ray, miniroi  # MINI-ROI v16
from act.human import Human
from act.mini_mouse import MiniMouse
from brain.mini_ep import MiniEp
from brain.trigger import Trigger
from brain.hunt import pick
from vision import legacy, mini, scan
from vision.capture import Capture


def arg(argv, name, default=None):
    if name in argv:
        i = argv.index(name)
        if i + 1 < len(argv):
            return argv[i + 1]
    return default


class IO:
    """XTest-исполнители. В dry ничего не отправляется, Display не открывается."""

    def __init__(self, wet):
        self.wet = wet
        self.d = None

    def _disp(self):
        if self.d is None:
            from Xlib import display
            self.d = display.Display()
            if not self.d.has_extension("XTEST"):
                raise RuntimeError("нет XTEST")
        return self.d

    def pointer(self):
        try:
            from app.aim import pointer_xy
            return pointer_xy()
        except Exception:
            return (640.0, 400.0)

    def move_smooth(self, x, y, dur_ms, steps=3):
        if not self.wet:
            return
        from Xlib import X
        from Xlib.ext import xtest
        d = self._disp()
        x0, y0 = self.pointer()
        t0 = time.monotonic()
        for i in range(1, steps + 1):
            k = 1.0 - (1.0 - i / float(steps)) ** 2
            xtest.fake_input(d, X.MotionNotify,
                             x=int(round(x0 + (x - x0) * k)),
                             y=int(round(y0 + (y - y0) * k)))
            d.sync()
            left = dur_ms / 1000.0 * (i + 1) / steps - (time.monotonic() - t0)
            if left > 0:
                time.sleep(left)

    def click(self, x, y, hold_ms=60.0):
        if not self.wet:
            return
        from Xlib import X
        from Xlib.ext import xtest
        d = self._disp()
        xtest.fake_input(d, X.ButtonPress, 1, x=int(x), y=int(y))
        d.sync()
        time.sleep(max(0.04, hold_ms / 1000.0))
        xtest.fake_input(d, X.ButtonRelease, 1, x=int(x), y=int(y))
        d.sync()

    def key(self, name, ms):
        if not self.wet:
            return
        from Xlib import X, XK
        from Xlib.ext import xtest
        d = self._disp()
        kc = d.keysym_to_keycode(XK.string_to_keysym(name))
        if not kc:
            return
        xtest.fake_input(d, X.KeyPress, kc)
        d.sync()
        time.sleep(ms / 1000.0)
        xtest.fake_input(d, X.KeyRelease, kc)
        d.sync()


T0 = time.monotonic()


def say(msg):
    print("  %6.1fs %s" % (time.monotonic() - T0, msg), flush=True)


# AUDIO-WIRE v1
_AUD = dict(on=False, rec=None, fh=None, wav=None, ev=None, done=False, t0=None)
_SAY_BASE = say


def _aud_say(msg):
    _SAY_BASE(msg)
    fh = _AUD["fh"]
    if fh is None:
        return
    import json as _aj
    try:
        print(_aj.dumps(dict(t=round((time.monotonic() - T0) * 1000.0, 1), msg=msg)), file=fh, flush=True)
    except Exception:
        pass


def _aud_finish():
    if _AUD["done"]:
        return
    _AUD["done"] = True
    rec = _AUD["rec"]
    info = None
    if rec is not None:
        try:
            info = rec.stop()
        except Exception:
            info = None
    n = 0
    dur = 0.0
    if info is not None:
        n = len(info["raw"])
        dur = info["dur"]
        if n:
            try:
                from app.audiorec import save_wav as _sw
                _sw(_AUD["wav"], info)
            except Exception:
                pass
    fh = _AUD["fh"]
    if fh is not None:
        try:
            import json as _aj
            _m = "AUDIO-FINISH %.3f s %d B" % (dur, n)
            print(_aj.dumps(dict(t=round((time.monotonic() - T0) * 1000.0, 1), msg=_m)), file=fh, flush=True)
            fh.close()
        except Exception:
            pass
        _AUD["fh"] = None
    _SAY_BASE("AUDIO-WIRE: записано %.2f с · %d байт · %s" % (dur, n, _AUD["wav"]))


say = _aud_say


def main():
    argv = sys.argv[1:]
    secs = float(arg(argv, "--secs", "300"))
    wet = "--wet" in argv
    # AUDIO-WIRE v1: --audio = звук + события (по умолчанию ВЫКЛ)
    _AUD["on"] = "--audio" in argv
    cfg = config.load()
    c = dict(cfg.get("cycle") or {})
    # BLOCK-WIRE v1: галочка БЛОК из GUI, дефолт True
    joy_on = bool((cfg.get("auto_cycle") or {}).get("joy", True))
    if arg(argv, "--hold-min") is not None:
        c["cast_hold_min_ms"] = float(arg(argv, "--hold-min"))
    if arg(argv, "--hold-max") is not None:
        c["cast_hold_max_ms"] = float(arg(argv, "--hold-max"))
    hum = Human(c)
    if "--human" not in argv:
        hum.cast_jitter_px = 0.0
        hum.strike_jitter_px = 0.0
        hum.drift_radius = 0.0
        hum.mini_lag = (0.0, 0.0)
    mp = dict(cfg.get("mini") or {})
    mp["dry_run"] = not wet
    # RIGHT-BAND v1: провод мини-ползунков cycle.* -> MiniEp -> MiniCtrl
    _cy = cfg.get("cycle") or {}
    if _cy.get("mini_target_shift") is not None:
        mp["target_shift"] = float(_cy["mini_target_shift"])
    if _cy.get("mini_lookahead_ms") is not None:
        mp["lookahead_ms"] = float(_cy["mini_lookahead_ms"])
    # RIGHT-BAND v1.1: мини-настройки видно в терминале
    say("мини: сдвиг %+.2f · упреждение %.0f мс" % (mp.get("target_shift", 0.0), mp.get("lookahead_ms", 120)))
    det = legacy.params(cfg.get("detector") or {})
    trig_cfg = cfg.get("trigger") or {}
    fly_max_s = float(c.get("cast_fly_max_s", 4.0))
    wait_max_s = float(c.get("wait_bite_max_s", 45.0))
    anchor_lost_s = float(c.get("anchor_lost_s", 2.5))
    probe_max_s = float(c.get("strike_probe_s", 1.6))
    lock_min_n = int(c.get("lock_min_n", 30))  # LOCK-GATE v12
    zw_min = int(c.get("probe_zw_min", 120))  # ZW-BAND v14
    zw_max = int(c.get("probe_zw_max", 200))  # ZW-BAND v14
    dive_win = int(c.get("dive_win", 14))  # DIVE-GATE v15
    dive_ratio = float(c.get("dive_ratio", 0.5))  # DIVE-GATE v15
    max_fails = int(c.get("max_fails", 3))
    # RECOVERY-PAUSE v1: 0 = выкл
    recover_s = tuple(c.get("recover_pause_s", (0.0, 0.0)))

    cap = Capture()
    mon = cap.open()
    gw = gamewin.GameWin(cfg)
    mon_wh = [int(mon["width"]), int(mon["height"])]
    gw.get(force=True)  # WIN-TRACK v11: при старте ищем окно заново
    wreg = gw.region(mon_wh)
    reg = wreg or dict(mon)
    if wreg is None:
        say("ВНИМАНИЕ: окно игры не найдено — работаю по всему экрану")
    say("захват: %dx%d+%d+%d (%s)"
        % (reg["width"], reg["height"], reg["left"], reg["top"],
           "окно игры" if wreg else "монитор"))
    mm = MiniMouse(cfg, dry=mp.get("dry_run", True))
    io = IO(wet)
    stop = {"v": False}

    def on_sig(*_):
        stop["v"] = True
    signal.signal(signal.SIGINT, on_sig)
    signal.signal(signal.SIGTERM, on_sig)

    from app import focus, minibox  # TRACK-MINI v8
    mini_reg = None
    mini_log = None
    mini_good = 0.0
    mini_prev_t = 0.0
    mini_play_at = 0.0
    home = io.pointer()
    say("цикл-живой v17 · %s · %.0f с · дом (%d,%d) · заброс %.0f-%.0f мс"
        % ("WET" if wet else "DRY", secs, home[0], home[1],
           hum.cast_hold_min, hum.cast_hold_max))
    # HOME-CURSOR v1
    say("дом курсора: ±%.0f × ±%.0f px (0 = выкл)" % hum.home_cursor)
    # HOME-CHAR v1
    say("дом персонажа: ±%.0f × ±%.0f мс (0 = выкл)" % hum.home_char)
    # BLOCK-ALWAYS v1
    say("БЛОК: тап всегда %.0f (0 = как раньше)" % hum.block_always_tap)
    # BLOCK-WAIT-SLEEP v6
    say("БЛОК: сон tap_wait %.0f-%.0f мс (0 = как раньше)" % hum.block_wait_sleep)
    # BLOCK-SPREAD-BANNER v1
    say("БЛОК: разброс W %.2f (0 = выкл)" % hum.block_tap_spread)
    # RECOVERY-PAUSE v1
    say("пауза после неудач: %.0f-%.0f с, порог %d (0 = выкл)" % (recover_s[0], recover_s[1], max_fails))
    t0 = time.monotonic()
    # AUDIO-WIRE v1: старт записи до цикла; шкала событий = T0 (как у say)
    if _AUD["on"]:
        import atexit as _ax
        import os as _ao
        from app.audiorec import AudioRec as _AR
        _ar = getattr(config, "ROOT", None)
        assert _ar, "AUDIO-WIRE: config.ROOT ne opredelyon"
        _ad = _ao.path.join(_ar, "logs", "audio")
        _ao.makedirs(_ad, exist_ok=True)
        _ast = time.strftime("%Y%m%d_%H%M%S")
        _AUD["wav"] = _ao.path.join(_ad, _ast + ".wav")
        _AUD["ev"] = _ao.path.join(_ad, _ast + ".events.jsonl")
        _am = arg(argv, "--audio-device", "alsa_output.pci-0000_02_02.0.analog-stereo.monitor")
        _AUD["rec"] = _AR({"audio": dict(rate=48000, channels=1, device=_am)}, log=lambda *a, **k: None)
        _AUD["fh"] = open(_AUD["ev"], "w", encoding="utf-8")
        _ax.register(_aud_finish)
        _AUD["t0"] = time.monotonic()
        _aok = _AUD["rec"].start()
        say("AUDIO-WIRE v1: звук %s · mono 48000 · %s" % ("ВКЛ" if _aok else "НЕ ЗАПУСТИЛСЯ", _am))
        say("AUDIO-log: %s" % _AUD["ev"])
        say("AUDIO-scale: цикл t0 %+.1f мс · parec %+.1f мс (от T0)" % ((t0 - T0) * 1000.0, (_AUD["t0"] - T0) * 1000.0))
        assert _aok, "AUDIO-WIRE: parec ne zapustilsya"
    state = "CAST"
    fails = 0
    stat = dict(casts=0, catches=0, strikes=0, fly_fail=0, no_bite=0,
                lost_bobber=0, miss_strike=0, mini_fail=0, joys=[])
    tr = None
    ep = None
    mini_t0 = 0.0
    probe_t0 = 0.0
    last_cmd = "release"
    prev_fires = 0
    anchor = None
    geom = None
    hs = {"out": None, "off": False, "outside": 0}
    st_t0 = time.monotonic()
    stable = 0
    lost_since = None
    joy_plan = None
    beat = 0.0
    drift_next = time.monotonic() + hum.next_drift()[0]
    pause_until = 0.0

    def to_pause(msg):
        nonlocal fails, state, pause_until
        lo, hi = recover_s
        if hi <= 0:
            state = "CAST"
            return
        say("%s — пауза %.0f-%.0f с" % (msg, lo, hi))
        pause_until = time.monotonic() + hum.rng.uniform(lo, hi)
        fails = 0
        state = "PAUSE"

    while not stop["v"] and (time.monotonic() - t0) < secs:
        if state == "PAUSE":
            if time.monotonic() >= pause_until:
                say("пауза окончена — забрасываю")
                state = "CAST"
            else:
                time.sleep(0.2)
                continue

        if state == "CAST":
            time.sleep(hum.rng.uniform(0.5, 1.5))
            pt = hum.cast_point(home) if hum.cast_jitter_px > 0 else home  # CAST-JITTER v17
            hold = hum.cast_hold_ms()
            say("ЗАБРОС %d: (%d,%d) удержание %.0f мс"
                % (stat["casts"] + 1, int(pt[0]), int(pt[1]), hold))
            if wet:
                io.click(pt[0], pt[1], hold_ms=hold)
            stat["casts"] += 1
            win = gw.get(force=True)
            nw = gw.region(mon_wh)  # WIN-TRACK v11: окно могло переехать
            if nw and (nw["left"], nw["top"], nw["width"], nw["height"]) != (
                    reg["left"], reg["top"], reg["width"], reg["height"]):
                say("окно игры переехало: %dx%d+%d+%d — захват обновлён"
                    % (nw["width"], nw["height"], nw["left"], nw["top"]))
                reg = nw
            geom = ray.solve(cfg, mon_wh, pt, win)
            _mroi = config.load().get('preview', {}).get('mini_roi') or {}  # MINI-ROI v16
            hs = {"out": None, "off": False, "outside": 0}
            if geom:
                say("луч заморожен: (%d,%d) -> (%d,%d)"
                    % (int(geom["cx"]), int(geom["cy"]),
                       int(pt[0]), int(pt[1])))
            else:
                say("луч не построился — поиск без коридора")
            state = "FLY"
            st_t0 = time.monotonic()
            stable = 0
            track_pt = None
            time.sleep(0.4)

        elif state == "FLY":
            try:
                # CALM-GATE v3 (§6): только calm (красное С белым)
                cands = scan.candidates(cap.grab(reg), cfg)
                calm = [c for c in cands if not c["bite"] and c["n"] >= lock_min_n]  # LOCK-GATE v12
                r = pick(calm, geom, reg,
                         (time.monotonic() - t0) * 1000.0, hs,
                         float(c.get("fly_give_ms", 1e9)))
            except Exception as e:
                r = None
                say("детектор: %s" % e)
                time.sleep(0.5)
            if r is not None:
                stable += 1
            else:
                stable = 0
            if stable >= 3:
                track_pt = (reg["left"] + int(r["cx"]), reg["top"] + int(r["by"]))
                say("поплавок в воде: якорь (%d,%d) — жду клёв" % track_pt)
                lock_n = int(r["n"])  # DIVE-GATE v15
                dive_hist = []
                calm_ns = []
                tr = Trigger(trig_cfg)
                prev_fires = tr.fires
                lost_since = None
                st_t0 = time.monotonic()
                beat = 0.0
                state = "BITE"
            elif time.monotonic() - st_t0 > fly_max_s:
                stat["fly_fail"] += 1
                fails += 1
                say("поплавок не найден за %.0f с (подряд %d)" % (fly_max_s, fails))
                if fails >= max_fails:
                    to_pause("поплавок не находится")  # RECOVERY-PAUSE v1
                else:
                    state = "CAST"
                time.sleep(0.2)  # PAUSES-OFF v9
            else:
                time.sleep(0.08)

        elif state == "BITE":
            # TRACK-MINI v8: окно 96px вокруг якоря (focus v1.2) -> ~30fps
            breg = focus.box_around(track_pt[0], track_pt[1], 96, mon_wh) if track_pt else reg
            try:
                r = pick(scan.candidates(cap.grab(breg), cfg), geom, breg,
                         (time.monotonic() - t0) * 1000.0, hs,
                         float(cfg.get("ray", {}).get("give_ms", 1200)))
            except Exception:
                r = None
            tr.feed((time.monotonic() - st_t0) * 1000.0, r)
            if r is not None and r.get("n") is not None:  # DIVE-GATE v15
                dive_hist.append(int(r["n"]))
                if len(dive_hist) > dive_win:
                    del dive_hist[0]
                if not r.get("bite"):
                    calm_ns.append(int(r["n"]))
            # BITE-LOG v6: telemetriya kadra, tolko log
            if globals().get("_blp") is None:
                import os as _o
                _r = getattr(config, "ROOT", _o.path.expanduser("~/Apps/Oliver-1"))
                _d = _o.path.join(_r, "logs", "bite")
                _o.makedirs(_d, exist_ok=True)
                globals()["_blp"] = _o.path.join(_d, time.strftime("%Y%m%d_%H%M%S") + ".jsonl")
                say("BITE-log: %s" % globals()["_blp"])
            import json as _j
            with open(globals()["_blp"], "a", encoding="utf-8") as _f:
                _f.write(_j.dumps(dict(t=round((time.monotonic() - t0) * 1000.0, 1),
                    w=round((time.monotonic() - st_t0) * 1000.0, 1), ep=round(st_t0, 3),
                    x=(breg["left"] + int(r["cx"]) if r else None),
                    y=(breg["top"] + int(r["by"]) if r else None),
                    n=(r.get("n") if r else None), b=(r.get("bite") if r else None),
                    off=bool(hs.get("off")), out=int(hs.get("outside", 0)),
                    run=int(tr.run), fires=int(tr.fires))) + chr(10))
            if r is None:
                if lost_since is None:
                    lost_since = time.monotonic()
                elif time.monotonic() - lost_since > anchor_lost_s:
                    stat["lost_bobber"] += 1
                    say("поплавок пропал — перезаброс")
                    state = "CAST"
                    continue
            else:
                lost_since = None
                anchor = (breg["left"] + int(r["cx"]), breg["top"] + int(r["by"]))
                track_pt = anchor
                if time.monotonic() - beat > 3.0:
                    beat = time.monotonic()
                    say("жду клёв... %.0f с" % (time.monotonic() - st_t0))
            if tr.fires > prev_fires:
                prev_fires = tr.fires
                _cn = sorted(calm_ns) or [lock_n]  # DIVE-GATE v15
                _base = _cn[len(_cn) // 2]
                _mn = min(dive_hist) if dive_hist else _base
                if _base > 0 and _mn > _base * dive_ratio:
                    stat["fake_bite"] = stat.get("fake_bite", 0) + 1
                    say("ЛОЖНЫЙ КЛЁВ: n min %d > %.0f%% от %d — жду нырка"
                        % (_mn, dive_ratio * 100.0, _base))
                    continue
                say("КЛЁВ ПОДТВЕРЖДЁН — подсечка")
                state = "STRIKE"
                continue
            if time.monotonic() - st_t0 > wait_max_s:
                stat["no_bite"] += 1
                say("не клюёт %.0f с — перезаброс" % wait_max_s)
                state = "CAST"
                continue
            time.sleep(0.05)

        elif state == "STRIKE":
            time.sleep(hum.strike_delay_ms() / 1000.0)
            tx, ty = home  # NO-MOVE v4
            tap = hum.strike_tap_ms()
            say("подсечка (%d,%d) тап %.0f мс" % (int(tx), int(ty), tap))
            if wet:
                io.click(tx, ty, hold_ms=tap)
            stat["strikes"] += 1
            ep = MiniEp(mp)
            last_cmd = "release"
            probe_t0 = time.monotonic()
            state = "PROBE"
            globals()["_probe_n"] = 0  # PROBE-LOG v7

        elif state == "PROBE":
            # PROBE-LOG v7: telemetriya kadra i otveta chitatelya, povedenie to zhe
            _rb = miniroi.box(_mroi, reg)  # MINI-ROI v16
            _pf = cap.grab(_rb)
            try:
                g = mini.read(_pf, det)
                _err = ""
            except Exception as e:
                g = None
                _err = " ERR %s: %s" % (type(e).__name__, e)
            _pn = globals().get("_probe_n", 0)
            globals()["_probe_n"] = _pn + 1
            _pd = time.monotonic() - probe_t0
            say("PROBE %.2fs #%d: %s%s" % (_pd, _pn,
                "g=None" if g is None else
                "zw=%s mk=%s fish=%s prog=%s" % (g.get("zw"),
                    g.get("marker") is not None,
                    g.get("fish") is not None, g.get("prog")), _err))
            if g is not None and g.get("marker") is not None and g.get("prog") is not None and zw_min <= (g.get("zw") or 0) <= zw_max:  # ZW-BAND v14
                import os as _o
                _r = getattr(config, "ROOT", _o.path.expanduser("~/Apps/Oliver-1"))
                _d = _o.path.join(_r, "logs", "probe")
                _o.makedirs(_d, exist_ok=True)
                _pf.save(_o.path.join(_d, "s%d_t%d.png" % (stat["strikes"], _pn)))
            if g is not None and g.get("marker") is not None and g.get("prog") is not None and zw_min <= (g.get("zw") or 0) <= zw_max:  # ZW-BAND v14
                say("полоса появилась — мини-игра")
                mini_reg = minibox.box(g, mon_wh, origin=(_rb["left"], _rb["top"]))  # MINIBOX-ABS v10 + MINI-ROI v16
                ep = MiniEp(mp)
                last_cmd = "release"
                mini_t0 = time.monotonic()
                mini_good = mini_t0
                mini_prev_t = mini_t0
                mini_play_at = mini_t0
                import os as _mo
                _md = _mo.path.join(getattr(config, "ROOT",
                    _mo.path.expanduser("~/Apps/Oliver-1")), "logs", "mini")
                _mo.makedirs(_md, exist_ok=True)
                mini_log = open(_mo.path.join(_md,
                    time.strftime("%Y%m%d_%H%M%S") + ".jsonl"), "a", encoding="utf-8")
                say("MINI-log: кроп %s" % (("%dx%d" % (mini_reg["width"], mini_reg["height"]))
                    if mini_reg else "полный"))
                state = "MINI"
            elif time.monotonic() - probe_t0 > probe_max_s:
                stat["miss_strike"] += 1
                try:  # PROBE-FAIL-SHOT v13
                    import os as _fo
                    _fd = _fo.path.join(getattr(config, "ROOT", "."), "logs", "probe")
                    _fo.makedirs(_fd, exist_ok=True)
                    _pf.save(_fo.path.join(_fd, "fail_s%d.png" % stat["strikes"]))
                    say("PROBE-кадр сохранён: logs/probe/fail_s%d.png" % stat["strikes"])
                except Exception as _fe:
                    say("PROBE-кадр не сохранён: %s" % _fe)
                say("полоса не появилась — перезаброс")
                state = "CAST"
            else:
                time.sleep(0.05)

        elif state == "MINI":
            # TRACK-MINI v8: кроп вокруг полосы -> ~30fps
            mreg = mini_reg or reg
            try:
                g = mini.read(cap.grab(mreg), det)
            except Exception:
                g = None
            now_m = time.monotonic()
            if g is not None:
                mini_good = now_m
            elif mini_reg is not None and now_m - mini_good > 0.5:
                try:
                    gf = mini.read(cap.grab(_rb), det)  # MINI-ROI v16
                except Exception:
                    gf = None
                if gf is not None and gf.get("zone") is not None:
                    mini_reg = minibox.box(gf, mon_wh, origin=(_rb["left"], _rb["top"]))  # MINIBOX-ABS v10 + MINI-ROI v16
                    g = gf
                    mini_good = now_m
            t_mini = (now_m - mini_t0) * 1000.0
            stt = ep.feed(t_mini, g)
            if stt == "play":
                mini_play_at = now_m
            elif now_m - mini_play_at > 2.5:  # MINI-WATCHDOG v11: не зависаем
                stat["miss_strike"] += 1
                say("мини не началась за 2.5 с — перезаброс")
                mm.release()
                last_cmd = "release"
                if mini_log is not None:
                    mini_log.close()
                    mini_log = None
                state = "CAST"
                continue
            cmd = ep.cmd
            if mini_log is not None:
                import json as _mj
                mini_log.write(_mj.dumps(dict(t=round(t_mini, 1),
                    dt=round((now_m - mini_prev_t) * 1000.0, 1), cmd=cmd,
                    off=(g or {}).get("off"), prog=(g or {}).get("prog"),
                    zw=(g or {}).get("zw"), mk=bool((g or {}).get("marker")),
                    fish=bool((g or {}).get("fish")), stt=stt,
                    inside=(g or {}).get("inside"))) + chr(10))
                mini_log.flush()
            mini_prev_t = now_m
            if cmd != last_cmd:
                lag = hum.mini_delay_ms((g or {}).get("off")) / 1000.0
                if lag > 0:
                    time.sleep(lag)
                if cmd == "hold":
                    mm.hold()
                else:
                    mm.release()
                last_cmd = cmd
                say("МИНИ %.1fs %s off=%s prog=%s" % (t_mini / 1000.0, cmd,
                    ("%.2f" % g["off"]) if g and g.get("off") is not None else "-",
                    ("%.3f" % g["prog"]) if g and g.get("prog") is not None else "-"))
            if stt in ("done", "timeout"):
                mm.release()
                last_cmd = "release"
                if mini_log is not None:
                    mini_log.close()
                    mini_log = None
                result = ep.ctrl.result
                if result == "catch":
                    stat["catches"] += 1
                    fails = 0
                    if joy_on:
                        joy_plan = hum.joy_plan()
                    else:
                        joy_plan = dict(mode="off", actions=[], pause_ms=0.0, sleep_ms=hum.rng.uniform(*hum.joy_ms))
                    stat["joys"].append(joy_plan["mode"])
                    say("ПОЙМАНА! БЛОК=%s" % joy_plan["mode"])
                    state = "JOY"
                else:
                    stat["mini_fail"] += 1
                    fails += 1
                    say("мини-игра без рыбы (%s), подряд %d" % (result, fails))
                    if fails >= max_fails:
                        to_pause("серия без рыбы")  # RECOVERY-PAUSE v1
                    else:
                        state = "CAST"
                    time.sleep(0.2)  # PAUSES-OFF v9
            else:
                time.sleep(0.03)

        elif state == "JOY":
            for (k, ms, wait_b) in joy_plan["actions"]:
                if wait_b > 0:
                    time.sleep(wait_b / 1000.0)
                say("БЛОК: тап %s %.0f мс" % (k.upper(), ms))
                io.key(k, ms)
                # BLOCK-JITTER v1: пауза после тапа
                _bp = joy_plan.get("pause_ms", 0.0)
                if _bp > 0:
                    time.sleep(_bp / 1000.0)
            time.sleep(joy_plan["sleep_ms"] / 1000.0)
            say("БЛОК прерван (%s) — забрасываю" % joy_plan["mode"])
            state = "CAST"

    mm.release()
    mm.close()
    try:
        cap.sct.close()
    except Exception:
        pass
    say("ИТОГ: забросов %d · подсечек %d · поймано %d · блоки %s"
        % (stat["casts"], stat["strikes"], stat["catches"], stat["joys"]))
    say("сбои: не всплыл %d · не клюёт %d · пропал поплавок %d · мимо подсечки %d · мини без рыбы %d"
        % (stat["fly_fail"], stat["no_bite"], stat["lost_bobber"],
           stat["miss_strike"], stat["mini_fail"]))
    print("кнопка отпущена, выход")
    # AUDIO-WIRE v1: закрыть запись на нормальном выходе (atexit — страховка)
    if _AUD["on"]:
        _aud_finish()


if __name__ == "__main__":
    main()
