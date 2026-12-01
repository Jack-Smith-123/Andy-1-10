import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "tools/cycle_live.py"
src = open(p, encoding="utf-8").read()
if "TRACK-MINI v8" in src:
    print("уже пропатчен — пропускаю"); raise SystemExit(0)
PAIRS = []
PAIRS.append(("    home = io.pointer()",
'''    from app import focus, minibox  # TRACK-MINI v8
    mini_reg = None
    mini_log = None
    mini_good = 0.0
    mini_prev_t = 0.0
    home = io.pointer()'''))
PAIRS.append(('''            state = "FLY"
            st_t0 = time.monotonic()
            stable = 0''',
'''            state = "FLY"
            st_t0 = time.monotonic()
            stable = 0
            track_pt = None'''))
PAIRS.append(('''            if stable >= 3:
                say("поплавок в воде: якорь (%d,%d) — жду клёв"
                    % (int(r["cx"]), int(r["by"])))
                tr = Trigger(trig_cfg)''',
'''            if stable >= 3:
                track_pt = (reg["left"] + int(r["cx"]), reg["top"] + int(r["by"]))
                say("поплавок в воде: якорь (%d,%d) — жду клёв" % track_pt)
                tr = Trigger(trig_cfg)'''))
PAIRS.append(('''        elif state == "BITE":
            try:
                r = pick(scan.candidates(cap.grab(reg), cfg), geom, reg,
                         (time.monotonic() - t0) * 1000.0, hs,
                         float(cfg.get("ray", {}).get("give_ms", 1200)))
            except Exception:
                r = None''',
'''        elif state == "BITE":
            # TRACK-MINI v8: окно 96px вокруг якоря (focus v1.2) -> ~30fps
            breg = focus.box_around(track_pt[0], track_pt[1], 96, mon_wh) if track_pt else reg
            try:
                r = pick(scan.candidates(cap.grab(breg), cfg), geom, breg,
                         (time.monotonic() - t0) * 1000.0, hs,
                         float(cfg.get("ray", {}).get("give_ms", 1200)))
            except Exception:
                r = None'''))
PAIRS.append(('                    x=(int(r["cx"]) if r else None), y=(int(r["by"]) if r else None),',
'''                    x=(breg["left"] + int(r["cx"]) if r else None),
                    y=(breg["top"] + int(r["by"]) if r else None),'''))
PAIRS.append(('                anchor = (reg["left"] + int(r["cx"]), reg["top"] + int(r["by"]))',
'''                anchor = (breg["left"] + int(r["cx"]), breg["top"] + int(r["by"]))
                track_pt = anchor'''))
PAIRS.append(('            if _pn < 4 or _pd > probe_max_s:',
'            if _pn == 1:'))
PAIRS.append(('''            if g is not None and g.get("marker") is not None:
                say("полоса появилась — мини-игра")
                ep = MiniEp(mp)
                last_cmd = "release"
                mini_t0 = time.monotonic()
                state = "MINI"''',
'''            if g is not None and g.get("marker") is not None:
                say("полоса появилась — мини-игра")
                mini_reg = minibox.box(g, mon_wh)  # TRACK-MINI v8
                ep = MiniEp(mp)
                last_cmd = "release"
                mini_t0 = time.monotonic()
                mini_good = mini_t0
                mini_prev_t = mini_t0
                import os as _mo
                _md = _mo.path.join(getattr(config, "ROOT",
                    _mo.path.expanduser("~/Apps/Oliver-1")), "logs", "mini")
                _mo.makedirs(_md, exist_ok=True)
                mini_log = open(_mo.path.join(_md,
                    time.strftime("%Y%m%d_%H%M%S") + ".jsonl"), "a", encoding="utf-8")
                say("MINI-log: кроп %s" % (("%dx%d" % (mini_reg["width"], mini_reg["height"]))
                    if mini_reg else "полный"))
                state = "MINI"'''))
PAIRS.append(('''            try:
                g = mini.read(cap.grab(reg), det)
            except Exception:
                g = None
            stt = ep.feed((time.monotonic() - mini_t0) * 1000.0, g)
            cmd = ep.cmd''',
'''            # TRACK-MINI v8: кроп вокруг полосы -> ~30fps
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
                    gf = mini.read(cap.grab(reg), det)
                except Exception:
                    gf = None
                if gf is not None and gf.get("zone") is not None:
                    mini_reg = minibox.box(gf, mon_wh)
                    g = gf
                    mini_good = now_m
            t_mini = (now_m - mini_t0) * 1000.0
            stt = ep.feed(t_mini, g)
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
            mini_prev_t = now_m'''))
PAIRS.append(('''                last_cmd = cmd
            if stt in ("done", "timeout"):
                mm.release()
                last_cmd = "release"
                result = ep.ctrl.result''',
'''                last_cmd = cmd
                say("МИНИ %.1fs %s off=%s prog=%s" % (t_mini / 1000.0, cmd,
                    ("%.2f" % g["off"]) if g and g.get("off") is not None else "-",
                    ("%.3f" % g["prog"]) if g and g.get("prog") is not None else "-"))
            if stt in ("done", "timeout"):
                mm.release()
                last_cmd = "release"
                if mini_log is not None:
                    mini_log.close()
                    mini_log = None
                result = ep.ctrl.result'''))
for old, new in PAIRS:
    assert src.count(old) == 1, "якорь не найден ровно один раз: " + old[:60]
    src = src.replace(old, new, 1)
src = src.replace("OLIVER-CYCLE-LIVE v7", "OLIVER-CYCLE-LIVE v8", 1)
src = src.replace("цикл-живой v7", "цикл-живой v8", 1)
assert "TRACK-MINI v8" in src
open(p, "w", encoding="utf-8").write(src)
print("пропатчен: TRACK-MINI v8 (BITE TRACK + MINI-кроп + MINI-LOG)")
