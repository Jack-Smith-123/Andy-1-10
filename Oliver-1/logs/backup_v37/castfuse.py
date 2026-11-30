"""OLIVER-CASTFUSE-TEST v1: замер ФЬЮЖНА заброса на реальных забросах.
Меряет УСЛОВНО: не «доля кадров с полосой», а «сколько забросов подтверждено».
Запуск: DISPLAY=:0 ./venv/bin/python tools/castfuse.py 25
Сделай 3-4 заброса за это время (зажимай ЛКМ как обычно). Oliver должен быть закрыт.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from app import config, gamewin
from act.mousewatch import MouseWatch
from vision import castbar
from vision.capture import Capture

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 25.0
cfg = config.load()
cs = cfg.get("cast", {})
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

print("окно %dx%d · удержание >=%.0f мс · окно полосы %.0f мс · дебаунг отпускания %.0f мс"
      % (reg["width"], reg["height"], HOLD, TTL, REL))
print("Сделай 3-4 заброса за %.0f с. Короткие клики тоже делай — они должны НЕ считаться." % secs)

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
        hits += 1; last_bar = t
    if mw.presses != sp:
        sp = mw.presses
        cur = dict(t0=mw.down_at * 1000.0, hold=None, n=0, first=None, conf=False)
        casts.append(cur)
    if cur is not None and mw.held:
        if b["found"]:
            cur["n"] += 1
            if cur["first"] is None:
                cur["first"] = t - cur["t0"]
        if (t - cur["t0"]) >= HOLD and (t - last_bar) <= TTL:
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
longs = []
for i, c in enumerate(casts, 1):
    h = c["hold"] if c["hold"] is not None else -1
    kind = "ЗАБРОС" if h >= HOLD else "клик"
    if h >= HOLD:
        longs.append(c)
    print("  %2d | %7.0fмс | %16d | %11s | %s %s"
          % (i, h, c["n"],
             ("%.0fмс" % c["first"]) if c["first"] is not None else "—",
             "ДА" if c["conf"] else "нет", kind))
ok = sum(1 for c in longs if c["conf"])
print("")
print("нажатий всего %d · из них забросов (>=%.0fмс) %d · подтверждено фьюжном %d"
      % (len(casts), HOLD, len(longs), ok))
print("покрытие по кадрам (справочно, не критерий): %d/%d = %.0f%%"
      % (hits, frames, 100.0 * hits / max(1, frames)))
if longs:
    fs = [c["first"] for c in longs if c["first"] is not None]
    if fs:
        fs.sort()
        print("первое появление полосы: медиана %.0f мс, худшее %.0f мс"
              % (fs[len(fs)//2], fs[-1]))
    print("HUNT наступает через %.0f мс после отпускания ЛКМ" % REL)
print("")
if not longs:
    print("НЕ БЫЛО ЗАБРОСОВ — повтори, зажимая ЛКМ на 0.5-1 с")
elif ok == len(longs):
    print("ФЬЮЖН OK: каждый заброс подтверждён. Покрытие 41% по кадрам не мешает.")
else:
    print("ФЬЮЖН ПРОПУСТИЛ %d забросов — пришли таблицу, посмотрим почему" % (len(longs)-ok))
