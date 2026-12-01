"""OLIVER-CASTFUSE-TEST v3: замер фьюжна по ГОТОВЫМ парам нажатие→отпускание.
v2 давал отрицательные удержания: при быстрых кликах в один тик попадали
новое нажатие и старое отпускание. Теперь пары пишет MouseWatch, а появления
полосы привязываются к интервалу [down, up] post-hoc — гонки нет.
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

pairs = []; hits = []; frames = 0
t0 = time.monotonic()
while time.monotonic() - t0 < secs:
    b = castbar.detect(np.asarray(cap.grab(reg).convert("RGB")), cfg)
    frames += 1
    if b["found"]:
        hits.append(time.monotonic())
    pairs.extend(mw.pop_pairs())
    time.sleep(0.12)
pairs.extend(mw.pop_pairs())
still = mw.held
mw.stop(); cap.sct.close()

print("")
print("  № | удержание | появлений полосы | первое через | фьюжн")
casts = []; nobar = []; clicks = 0
for i, (d, u) in enumerate(pairs, 1):
    dur = (u - d) * 1000.0
    inside = [t for t in hits if d <= t <= u]
    n = len(inside)
    first = (inside[0] - d) * 1000.0 if inside else None
    if dur < HOLD:
        kind = "нет клик"; clicks += 1
    elif n >= 1:
        kind = "ДА ЗАБРОС"; casts.append((dur, n, first))
    else:
        kind = "НЕТ ПОЛОСЫ"; nobar.append(dur)
    print("  %2d | %7.0fмс | %16d | %11s | %s"
          % (i, dur, n, ("%.0fмс" % first) if first is not None else "—", kind))

print("")
print("нажатий %d · забросов подтверждено %d · длинных без полосы %d · коротких кликов %d"
      % (len(pairs), len(casts), len(nobar), clicks))
print("покрытие по кадрам (справочно, не критерий): %d/%d = %.0f%%"
      % (len(hits), frames, 100.0 * len(hits) / max(1, frames)))
if casts:
    fs = sorted(c[2] for c in casts if c[2] is not None)
    ds = sorted(c[0] for c in casts)
    ns = sorted(c[1] for c in casts)
    print("удержание забросов: мин %.0f медиана %.0f макс %.0f мс" % (ds[0], ds[len(ds)//2], ds[-1]))
    print("появлений на заброс: мин %d медиана %d макс %d" % (ns[0], ns[len(ns)//2], ns[-1]))
    if fs:
        print("первое появление полосы: медиана %.0f мс, худшее %.0f мс" % (fs[len(fs)//2], fs[-1]))
if clicks:
    print("короткие клики отброшены (порог %.0f мс)" % HOLD)
print("HUNT через %.0f мс после отпускания ЛКМ" % REL)
if still:
    print("замечание: на момент остановки кнопка была ещё зажата — этот заброс не учтён")
print("")
neg = [1 for d, u in pairs if u <= d]
if neg:
    print("ОШИБКА: %d пар с неположительным удержанием — пришли вывод" % len(neg))
elif nobar:
    print("⚠ длинное удержание без полосы: %d шт — не заброс, в цикл не попадёт" % len(nobar))
elif not casts:
    print("НЕ БЫЛО ПОДТВЕРЖДЁННЫХ ЗАБРОСОВ — повтори, зажимая ЛКМ на 0.5-1 с над водой")
else:
    print("ФЬЮЖН OK: %d забросов подтверждено, каждый — своей полосой." % len(casts))
