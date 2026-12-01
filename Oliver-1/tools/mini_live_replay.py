"""OLIVER-MINI-LIVE-REPLAY v3 — офлайн-реплей живой записи по ВСЕЙ ленте jsonl.
[ЗАМЕР 30.11 v2] метка "маркер ездит" считала УНИКАЛЬНЫЕ x (субпиксельное дрожащение
давало 22 уникальных при размахе 3 px) -> врала. v3: движение = РАЗМАХ max-min >= 20 px.
Строка без PNG = зоны не было = m None (полная лента, эпизоды как вживую).
Запуск: ~/Apps/Andy-8/venv/bin/python tools/mini_live_replay.py [папка_записи]
"""
import glob
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image
from app import config
from brain.mini_ep import MiniEp
from vision import legacy, mini

MOVE_PX = 20.0


def latest():
    ds = sorted(d for d in glob.glob(os.path.join(config.ROOT, "logs", "mini_live", "*"))
                if os.path.isfile(os.path.join(d, "frames.jsonl")))
    return ds[-1] if ds else None


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else latest()
    if not folder or not os.path.isfile(os.path.join(folder, "frames.jsonl")):
        print("нет записи; сначала: tools/mini_live.py --secs 90 --rec")
        raise SystemExit(1)
    rows = [json.loads(l) for l in
            open(os.path.join(folder, "frames.jsonl"), encoding="utf-8") if l.strip()]
    rec = [r for r in rows if r.get("file")]
    print("запись: %s · строк %d · PNG %d" % (folder, len(rows), len(rec)))
    if not rec:
        print("в записи нет PNG"); raise SystemExit(1)
    cfg = config.load()
    p = legacy.params(cfg.get("detector", {}))
    ep = MiniEp(dict(cfg.get("mini", {})))
    eps = {}
    changed = miss = 0
    for r in rows:
        m = None
        if r.get("file"):
            path = os.path.join(folder, "frames", r["file"])
            if os.path.isfile(path):
                with Image.open(path) as im0:
                    m = mini.read(im0.convert("RGB"), p)
            else:
                miss += 1
        ep.feed(r["t"], m)
        if m and r.get("prog") is not None and m.get("prog") != r["prog"]:
            changed += 1
        d = eps.setdefault(ep.ep, dict(n=0, progs=[], fxs=[], mxs=[], bxs=set()))
        if m:
            d["n"] += 1
            if m.get("prog") is not None:
                d["progs"].append(m["prog"])
            if m.get("fish"):
                d["fxs"].append(m["fish"]["x"])
            if m.get("marker"):
                d["mxs"].append(m["marker"]["x"])
            if m.get("bx"):
                d["bxs"].add(tuple(m["bx"]))
    if miss:
        print("ВНИМАНИЕ: %d PNG из jsonl нет на диске (кормил None)" % miss)
    print("")
    print("=== ЖИВАЯ ЛЕНТА (с паузами), движение по РАЗМАХУ ===")
    for k in sorted(eps):
        d = eps[k]
        pr, fx, mx = d["progs"], d["fxs"], d["mxs"]
        ws = sorted(b[1] - b[0] for b in d["bxs"])
        rng = (max(mx) - min(mx)) if mx else 0.0
        print("  эпизод %d: игровых кадров %d · bx ширина %s (эталон 202)"
              % (k, d["n"], ws[:2]))
        print("    prog: %s..%s (уник %d) · fish x уник %d"
              % (min(pr) if pr else "-", max(pr) if pr else "-",
                 len(set(pr)), len(set(fx))))
        print("    marker x: %.1f..%.1f · РАЗМАХ %.1f px · %s"
              % (min(mx) if mx else 0, max(mx) if mx else 0, rng,
                 "ездит" if rng >= MOVE_PX else "СТОИТ (дистрактор!)"))
        print("    хвост prog: %s" % pr[-6:])
    s = ep.stats()
    print("  MiniEp: эпизодов %d · catch %d · fail %d · timeout %d"
          % (s["episodes"], s["catch"], s["fail"], s["timeout"]))
    for e in s["detail"]:
        print("    эпизод %d: результат=%s prog_last=%s в зоне=%s press=%s"
              % (e["ep"], e.get("result"), e.get("prog"), e.get("inzone"),
                 e.get("presses")))
    print("  jsonl против текущего mini.read: prog изменился в %d/%d PNG-кадрах"
          % (changed, len(rec)))
    print("=== ГОТОВО ===")


if __name__ == "__main__":
    main()
