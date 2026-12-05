"""GAME-SHOT v1 — снимок окна игры для Andy-8 (лаб, DRY).
Только чтение X11 (winfind из Oliver-2) + mss. Ни кликов, ни хоткеев.
Кладёт PNG ровно в размер клиентской области окна -> доли ROI переносимы.
Запуск: venv/bin/python tools/shot.py
Гейт:   venv/bin/python tools/shot.py --selftest
"""
import argparse
import os
import sys
from PIL import Image

SHOT_V1 = "GAME-SHOT v1"
OLIVER = os.path.expanduser("~/Apps/Oliver-2")


def _is_firefox(w):
    c = (w.get("cls") or "").lower()
    t = (w.get("title") or "").lower()
    return ("firefox" in c) or ("navigator" in c) or ("mozilla firefox" in t)


def pick_game(ws):
    good = [w for w in ws if not _is_firefox(w)]
    if len(good) == 1:
        return good[0]
    if len(good) > 1:
        exact = [w for w in good if int(w.get("w", 0)) == 1024 and int(w.get("h", 0)) == 768]
        if len(exact) == 1:
            return exact[0]
    return None


def selftest():
    game = dict(id=1, title="Albion Online", cls="albion Albion", x=413, y=24, w=1024, h=768)
    ff = dict(id=2, title="Albion Online — Mozilla Firefox", cls="firefox Navigator", x=0, y=0, w=1440, h=900)
    other = dict(id=3, title="Albion wiki", cls="someapp", x=0, y=0, w=800, h=600)
    game2 = dict(id=4, title="Albion Online", cls="albion Albion", x=0, y=0, w=1024, h=768)
    checks = []
    checks.append(("game_vs_ff", pick_game([game, ff]) is game))
    checks.append(("ff_only", pick_game([ff]) is None))
    checks.append(("prefer_1024", pick_game([game, other]) is game))
    checks.append(("ambiguous", pick_game([game, game2]) is None))
    checks.append(("empty", pick_game([]) is None))
    ok = True
    for name, res in checks:
        print(("ok " if res else "FAIL ") + name)
        ok = ok and res
    if not ok:
        print("SELFTEST FAILED")
        sys.exit(1)
    print("SELFTEST OK")


def _show(ws):
    for w in ws:
        print("  id=%-9s %dx%d+%d+%d  class=%r  title=%r"
              % (w["id"], w["w"], w["h"], w["x"], w["y"], w["cls"], w["title"]))


def capture(args):
    sys.path.insert(0, OLIVER)
    from act import winfind
    import mss
    ws = winfind.find("albion")
    if args.list:
        print("окна по 'albion':")
        _show(ws)
        return
    if not ws:
        print("окно игры не найдено (запусти игру, окно должно быть видно)")
        sys.exit(1)
    if args.id:
        w = next((x for x in ws if int(x["id"]) == int(args.id)), None)
        if w is None:
            print("нет окна с id=%s; вот кандидаты:" % args.id)
            _show(ws)
            sys.exit(1)
    else:
        w = pick_game(ws)
        if w is None:
            print("не могу однозначно выбрать окно игры (Firefox-ловушка). Кандидаты:")
            _show(ws)
            print("передай --id N нужного окна")
            sys.exit(1)
    region = {"left": int(w["x"]), "top": int(w["y"]),
              "width": int(w["w"]), "height": int(w["h"])}
    with mss.mss() as sct:
        s = sct.grab(region)
        im = Image.frombytes("RGB", s.size, s.bgra, "raw", "BGRX")
    out = args.out
    d = os.path.dirname(out)
    if d:
        os.makedirs(d, exist_ok=True)
    im.save(out)
    print("[ЗАМЕР] id=%s %dx%d+%d+%d class=%r title=%r"
          % (w["id"], w["w"], w["h"], w["x"], w["y"], w["cls"], w["title"]))
    print("saved:", out, im.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="logs/game_shot.png")
    ap.add_argument("--id", type=int)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    capture(a)


if __name__ == "__main__":
    main()
