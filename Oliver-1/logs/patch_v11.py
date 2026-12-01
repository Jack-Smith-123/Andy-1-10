import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "tools/cycle_live.py"
src = open(p, encoding="utf-8").read()
if "PROBE-GATE v11" in src:
    print("уже пропатчен — пропускаю"); raise SystemExit(0)
PAIRS = [
('''    wreg = gw.region(mon_wh)
    reg = wreg or dict(mon)''',
'''    gw.get(force=True)  # WIN-TRACK v11: при старте ищем окно заново
    wreg = gw.region(mon_wh)
    reg = wreg or dict(mon)
    if wreg is None:
        say("ВНИМАНИЕ: окно игры не найдено — работаю по всему экрану")'''),
('''            win = gw.get(force=True)
            geom = ray.solve(cfg, mon_wh, pt, win)''',
'''            win = gw.get(force=True)
            nw = gw.region(mon_wh)  # WIN-TRACK v11: окно могло переехать
            if nw and (nw["left"], nw["top"], nw["width"], nw["height"]) != (
                    reg["left"], reg["top"], reg["width"], reg["height"]):
                say("окно игры переехало: %dx%d+%d+%d — захват обновлён"
                    % (nw["width"], nw["height"], nw["left"], nw["top"]))
                reg = nw
            geom = ray.solve(cfg, mon_wh, pt, win)'''),
('''    mini_good = 0.0
    mini_prev_t = 0.0''',
'''    mini_good = 0.0
    mini_prev_t = 0.0
    mini_play_at = 0.0'''),
('''            if _pn == 1:''',
'''            if g is not None and g.get("marker") is not None and g.get("prog") is not None:  # PROBE-GATE v11'''),
('''            if g is not None and g.get("marker") is not None:
                say("полоса появилась — мини-игра")''',
'''            if g is not None and g.get("marker") is not None and g.get("prog") is not None:  # PROBE-GATE v11
                say("полоса появилась — мини-игра")'''),
('''                mini_good = mini_t0
                mini_prev_t = mini_t0''',
'''                mini_good = mini_t0
                mini_prev_t = mini_t0
                mini_play_at = mini_t0'''),
('''            t_mini = (now_m - mini_t0) * 1000.0
            stt = ep.feed(t_mini, g)
            cmd = ep.cmd''',
'''            t_mini = (now_m - mini_t0) * 1000.0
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
            cmd = ep.cmd'''),
]
for old, new in PAIRS:
    assert src.count(old) == 1, "якорь не найден: " + old[:60]
    src = src.replace(old, new, 1)
src = src.replace("OLIVER-CYCLE-LIVE v10", "OLIVER-CYCLE-LIVE v11", 1)
src = src.replace("цикл-живой v10", "цикл-живой v11", 1)
assert "PROBE-GATE v11" in src and "MINI-WATCHDOG v11" in src
open(p, "w", encoding="utf-8").write(src)
print("пропатчен: PROBE-GATE + MINI-WATCHDOG + WIN-TRACK v11")
