"""OLIVER-CASTFUSE-TEST v2: замер фьюжна заброса, появления считаются ПО ЗАБРОСУ.
v1 давал ложное ДА: полоса от прошлого заброса зачитывалась в чужое удержание.
Теперь каждое нажатие обнуляет счётчик, и есть третий вердикт НЕТ ПОЛОСЫ.
Запуск: DISPLAY=:0 ./venv/bin/python tools/castfuse.py 25
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from app import config, gamewin
from act.mousewatch import MouseWatch
from vision import castbar
from vision.capture import Capture

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 25.0
cfg = config.load(); cs = cfg.get("cast", {})
HOLD = float(cs.get("hold_ms", 150))
TTL = float(cs.get("bar_ttl_ms", 600))
REL = float(cs.get("release_ms", 120))

cap = Capture(); mon = cap.open()
reg = gamewin.GameWin(cfg).region([mon["width"], mon["height"]])
if reg is None:
    print("окно игры не найдено — запусти Albion"); raise SystemExit(1)
mw = MouseWatch()
if not mw.start():
    print("мышь не поднялась:", mw.error); raise SystemExit(1)

print("окно %dx%d · удержание >=%.0f мс · окно полосы %.0f мс · дебаунг %.0f мс"
      % (reg["width"], reg["height"], HOLD, TTL, REL))
print("Сделай 3-4 заброса за %.0f с. Короткие клики тоже делай — они НЕ должны считаться." % secs)

def now(): return time.monotonic() * 1000.0

casts = []; cur = None
sp = sr = mw.presses, mw.releases
sp, sr = mw.presses, mw.releases
frames = hits = 0
last_bar = -1e9
t0 = now()
while now() - t0 < secs * 1000.0:
    t = now()
    b = castbar.detect(np.asarray(cap.grab(reg).convert("RGB")), cfg)
    frames += 1
    if b["found"]:
        hits += 1
    if mw.presses != sp:
        sp = mw.presses
        last_bar = -1e9                      # сброс: только появления ЭТОГО заброса
        cur = dict(t0=mw.down_at * 1000.0, hold=None, n=0, first=None, conf=False)
        casts.append(cur)
    if b["found"]:
        last_bar = t
    if cur is not None and mw.held:
        if b["found"]:
            cur["n"] += 1
            if cur["first"] is None:
                cur["first"] = t - cur["t0"]
        if (t - cur["t0"]) >= HOLD and cur["n"] >= 1 and (t - last_bar) <= TTL:
            cur["conf"] = True
    if mw.releases != sr:
        sr = mw.releases
        if cur is not None:
            cur["hold"] = mw.up_at * 1000.0 - cur["t0"]
            cur = None
    time.sleep(0.12)

mw.stop(); cap.sct.close()
print("")
print("  № | удержание | появлений полосы | первое через | фьюжн")
longs = []; nobar = []
for i, c in enumerate(casts, 1):
    h = c["hold"] if c["hold"] is not None else -1
    if h < HOLD:
        kind = "нет клик"
    elif c["conf"]:
        kind = "ДА ЗАБРОС"; longs.append(c)
    else:
        kind = "НЕТ ПОЛОСЫ"; nobar.append(c)
    print("  %2d | %7.0fмс | %16d | %11s | %s"
          % (i, h, c["n"],
             ("%.0fмс" % c["first"]) if c["first"] is not None else "—", kind))
ok = sum(1 for c in longs if c["conf"])
print("")
print("нажатий %d · забросов подтверждено %d · длинных без полосы %d · коротких кликов %d"
      % (len(casts), ok, len(nobar), len(casts) - len(longs) - len(nobar)))
print("покрытие по кадрам (справочно, не критерий): %d/%d = %.0f%%"
      % (hits, frames, 100.0 * hits / max(1, frames)))
if longs:
    fs = sorted(c["first"] for c in longs if c["first"] is not None)
    if fs:
        print("первое появление полосы: медиана %.0f мс, худшее %.0f мс" % (fs[len(fs)//2], fs[-1]))
print("HUNT через %.0f мс после отпускания ЛКМ" % REL)
print("")
if nobar:
    print("⚠ длинное удержание без полосы: %d шт — это НЕ заброс (или ROI мимо полосы)." % len(nobar))
    print("  теперь они не подтверждаются, в живой цикл не попадут.")
if not longs:
    print("НЕ БЫЛО ПОДТВЕРЖДЁННЫХ ЗАБРОСОВ — повтори, зажимая ЛКМ на 0.5-1 с над водой")
else:
    print("ФЬЮЖН OK: %d забросов подтверждено, каждый — своей полосой." % ok)
