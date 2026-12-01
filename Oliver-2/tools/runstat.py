"""OLIVER-RUNSTAT v1: авто-разбор прогонов cycle_live. Только чтение, без игры.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/runstat.py
Показывает: геометрию каждого лока (along/perp от луча), частоту BITE,
время до первого клёва, сводку MINI. Ложный лок виден сразу по числам.
"""
import glob, json, math, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def _new(pat, n=1):
    return sorted(glob.glob(os.path.join(ROOT, pat)))[-n:]

def _geom(cx, cy, px, py, x, y):
    dx, dy = px - cx, py - cy
    L = math.hypot(dx, dy)
    if L < 1: return None
    ux, uy = dx / L, dy / L
    vx, vy = x - cx, y - cy
    return vx * ux + vy * uy, abs(-vx * uy + vy * ux)

print("=== ЛОКИ: вдоль луча / вбок (px) ===")
_lp = glob.glob(os.path.join(ROOT, "logs/wet_*.txt")) + glob.glob(os.path.join(ROOT, "logs/test_last.log"))  # RUNSTAT-LOGS v1.2
for p in sorted(_lp, key=os.path.getmtime)[-6:]:
    ray = None; rows = []; offx = offy = 0; ver = 99  # RUNSTAT-ABS v1.1
    for ln in open(p, encoding="utf-8", errors="replace"):
        m = re.search(r"захват: \d+x\d+\+(\d+)\+(\d+)", ln)
        if m: offx, offy = int(m.group(1)), int(m.group(2))
        m = re.search(r"цикл-живой v(\d+)", ln)
        if m: ver = int(m.group(1))
        m = re.search(r"луч заморожен: \((\d+),(\d+)\) -> \((\d+),(\d+)\)", ln)
        if m: ray = tuple(int(v) for v in m.groups())
        m = re.search(r"^\s*([\d.]+)s поплавок в воде: якорь \((\d+),(\d+)\)", ln)
        if m and ray:
            ax = int(m.group(2)) + (offx if ver < 8 else 0)
            ay = int(m.group(3)) + (offy if ver < 8 else 0)
            g = _geom(ray[0], ray[1], ray[2], ray[3], ax, ay)
            if g: rows.append((float(m.group(1)), ax, ay, g))
    if not rows: continue
    print(os.path.basename(p))
    for t, x, y, (al, pp) in rows:
        flag = "  <-- ВБЛИЗИ ПЕРСОНАЖА" if al < 110 else ("  <-- ВБОК ОТ ЛУЧА" if pp > 25 else "")
        print("  %6.1fs якорь(%4d,%4d) вдоль %5.0f вбок %4.0f%s" % (t, x, y, al, pp, flag))

print("")
print("=== BITE: частота и время до клёва ===")
for p in _new("logs/bite/*.jsonl", 2):
    rows = [json.loads(l) for l in open(p)]
    eps = {}
    for r in rows: eps.setdefault(r["ep"], []).append(r)
    print(os.path.basename(p))
    for ep, rs in eps.items():
        ts = [r["t"] for r in rs]
        dt = sorted(ts[i+1]-ts[i] for i in range(len(ts)-1))
        fb = next((r["w"] for r in rs if r["b"]), None)
        ns = [r["n"] for r in rs if r["n"] is not None]
        print("  ep %.0f: кадров %3d dt %3.0fмс | n мед %2s | первый клёв %s | fires %d" % (
            ep, len(rs), dt[len(dt)//2] if dt else 0,
            int(sorted(ns)[len(ns)//2]) if ns else "-",
            ("%.1fс" % (fb/1000.0)) if fb is not None else "нет", rs[-1]["fires"]))

print("")
print("=== MINI ===")
for p in _new("logs/mini/*.jsonl", 4):
    rs = [json.loads(l) for l in open(p)]
    if not rs: continue
    dt = sorted(r["dt"] for r in rs[1:])
    play = sum(1 for r in rs if r["stt"] == "play")
    pr = [r["prog"] for r in rs if r["prog"] is not None]
    print("  %s: %4d тиков, dt %3.0f, play %3d%%, prog макс %s, финал %s" % (
        os.path.basename(p), len(rs), dt[len(dt)//2] if dt else 0,
        100*play//len(rs), ("%.3f" % max(pr)) if pr else "-", rs[-1]["stt"]))
