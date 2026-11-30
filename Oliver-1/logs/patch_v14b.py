import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

p = "act/hotkeys.py"
s = open(p, encoding="utf-8").read()
old = "from Xlib import X, XK, display, error, rq"
if old in s:
    s = s.replace(old, "from Xlib import X, XK, display, error\nfrom Xlib.protocol import rq", 1)
    open(p, "w", encoding="utf-8").write(s)
    print(p, ": импорт rq исправлен")
elif "from Xlib.protocol import rq" in s:
    print(p, ": уже исправлен — пропускаю")
else:
    raise SystemExit("hotkeys: не нашёл строку импорта Xlib — пришли мне grep")

p = "act/verify.py"
s = open(p, encoding="utf-8").read()
if "max_w" in s:
    print(p, ": max_w уже есть — пропускаю")
else:
    a = "def band(arr, min_row=40, min_h=4, min_w=60):"
    b = "    return dict(found=(w >= int(min_w)), h=y1 - y0, w=w, n=n,"
    assert s.count(a) == 1, "verify: сигнатура band не найдена"
    assert s.count(b) == 1, "verify: строка found не найдена"
    s = s.replace(a, "def band(arr, min_row=40, min_h=4, min_w=60, max_w=0):", 1)
    s = s.replace(b, "    return dict(found=(w >= int(min_w) and (int(max_w) <= 0 or w <= int(max_w))),\n"
                     "                h=y1 - y0, w=w, n=n,", 1)
    open(p, "w", encoding="utf-8").write(s)
    print(p, ": max_w добавлен")
