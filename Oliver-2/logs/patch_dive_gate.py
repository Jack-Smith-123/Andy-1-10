import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = "tools/cycle_live.py"
src = open(p, encoding="utf-8").read()
if "DIVE-GATE v15" in src:
    print("уже пропатчено — пропускаю"); raise SystemExit(0)
A = '    zw_max = int(c.get("probe_zw_max", 200))  # ZW-BAND v14'
assert src.count(A) == 1, "якорь zw_max"
src = src.replace(A, A
 + '\n    dive_win = int(c.get("dive_win", 14))  # DIVE-GATE v15'
 + '\n    dive_ratio = float(c.get("dive_ratio", 0.5))  # DIVE-GATE v15', 1)
B = ('                say("поплавок в воде: якорь (%d,%d) — жду клёв" % track_pt)\n'
     '                tr = Trigger(trig_cfg)')
assert src.count(B) == 1, "якорь лок"
src = src.replace(B,
 '                say("поплавок в воде: якорь (%d,%d) — жду клёв" % track_pt)\n'
 '                lock_n = int(r["n"])  # DIVE-GATE v15\n'
 '                dive_hist = []\n'
 '                calm_ns = []\n'
 '                tr = Trigger(trig_cfg)', 1)
C = '            tr.feed((time.monotonic() - st_t0) * 1000.0, r)'
assert src.count(C) == 1, "якорь tr.feed"
src = src.replace(C, C + '\n'
 + '            if r is not None and r.get("n") is not None:  # DIVE-GATE v15\n'
 + '                dive_hist.append(int(r["n"]))\n'
 + '                if len(dive_hist) > dive_win:\n'
 + '                    del dive_hist[0]\n'
 + '                if not r.get("bite"):\n'
 + '                    calm_ns.append(int(r["n"]))', 1)
m = re.search(r'^([ \t]*)say\("КЛЁВ ПОДТВЕРЖДЁН — подсечка"\)[ \t]*$', src, re.M)
assert m, "якорь КЛЁВ ПОДТВЕРЖДЁН не найден"
i = m.group(1)
L = [i + '_cn = sorted(calm_ns) or [lock_n]  # DIVE-GATE v15',
     i + '_base = _cn[len(_cn) // 2]',
     i + '_mn = min(dive_hist) if dive_hist else _base',
     i + 'if _base > 0 and _mn > _base * dive_ratio:',
     i + '    stat["fake_bite"] = stat.get("fake_bite", 0) + 1',
     i + '    say("ЛОЖНЫЙ КЛЁВ: n min %d > %.0f%% от %d — жду нырка"',
     i + '        % (_mn, dive_ratio * 100.0, _base))',
     i + '    continue']
src = src[:m.start()] + "\n".join(L) + "\n" + src[m.start():]
src = src.replace("OLIVER-CYCLE-LIVE v14", "OLIVER-CYCLE-LIVE v15", 1)
src = src.replace("цикл-живой v14", "цикл-живой v15", 1)
assert "DIVE-GATE v15" in src
open(p, "w", encoding="utf-8").write(src)
print("✅ DIVE-GATE v15: отступ взят из файла")
from app import config
cfg = config.load(); d = cfg.setdefault("cycle", {})
d["dive_win"] = 14; d["dive_ratio"] = 0.5
config.save(cfg)
print("✅ cycle.dive_win=14 dive_ratio=0.5")
