"""OLIVER-MINI-LIVE-STATS v2 — цифры из живого jsonl. Без кадров, без X11.
v2: хвост prog берём из ПОЛНОГО jsonl (не из PNG, там дропы) -> видно отъезд рыбки
при срыве; детект "маркер стоит" (уникальных x мало) -> статичный дистрактор.
Запуск: ~/Apps/Andy-8/venv/bin/python tools/mini_live_stats.py [папка]
"""
import glob, json, os, statistics as st, sys
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def latest():
    ds = sorted(d for d in glob.glob(os.path.join(ROOT, "logs", "mini_live", "*"))
                if os.path.isfile(os.path.join(d, "frames.jsonl")))
    return ds[-1] if ds else None
def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None
def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else latest()
    rows = [json.loads(l) for l in open(os.path.join(folder, "frames.jsonl"), encoding="utf-8") if l.strip()]
    play = [r for r in rows if r.get("zone")]
    print("запись: %s · кадров %d · с зоной %d · PNG %d"
          % (folder, len(rows), len(play), sum(1 for r in rows if r.get("file"))))
    for ep in sorted(set(r["ep"] for r in play)):
        e = [r for r in play if r["ep"] == ep]
        mx = [r["mx"] for r in e if r.get("mx") is not None]
        pr = [r["prog"] for r in e if r.get("prog") is not None]
        inz = [r["inside"] for r in e if r.get("inside") is not None]
        print("  эп %d: кадров %d · %.1f..%.1f с" % (ep, len(e), e[0]["t"]/1000, e[-1]["t"]/1000))
        print("    marker x: %s..%s уникальных %d %s"
              % (min(mx) if mx else "-", max(mx) if mx else "-", len(set(mx)),
                 "<- СТОИТ (дистрактор!)" if mx and len(set(mx)) <= 3 else ""))
        print("    в зоне: %.2f · prog хвост(jsonl): %s"
              % (sum(1 for x in inz if x)/len(inz) if inz else -1, pr[-8:]))
    sv = [rows[i+1]["t"]-rows[i]["t"] for i in range(len(rows)-1) if rows[i].get("file")]
    print("  кадр после PNG мед %.0f мс · grab %.1f · read %.1f"
          % (med(sv) or 0, med([r["grab_ms"] for r in rows]), med([r["read_ms"] for r in rows])))
    print("=== ГОТОВО ===")
if __name__ == "__main__":
    main()
