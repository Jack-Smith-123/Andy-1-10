# MH-PROBE-INDEX v1
"""Индекс fail_sN.png из logs/probe для [O2]. Читаю чужое, пишу только свои reports/."""
import hashlib, json, os, re, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.dirname(ROOT), "logs", "probe")
REP = os.path.join(ROOT, "reports")
def main():
    if not os.path.isdir(SRC):
        print("FAIL: нет каталога %s" % SRC)
        return 1
    rows = []
    other = []
    for name in sorted(os.listdir(SRC)):
        if not name.startswith("fail_"):
            continue
        m = re.fullmatch(r"fail_s(\d+)\.png", name)
        if not m:
            other.append(name)
            continue
        p = os.path.join(SRC, name)
        data = open(p, "rb").read()
        rows.append(dict(n=int(m.group(1)), name=name, bytes=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            mtime=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(p)))))
    rows.sort(key=lambda r: r["n"])
    ns = [r["n"] for r in rows]
    gaps = sorted(set(range(min(ns), max(ns) + 1)) - set(ns)) if ns else []
    rep = dict(tool="MH-PROBE-INDEX v1", src=SRC, count=len(rows),
        n_min=min(ns) if ns else None, n_max=max(ns) if ns else None,
        gaps=gaps, other_fail=other, total_bytes=sum(r["bytes"] for r in rows), files=rows)
    os.makedirs(REP, exist_ok=True)
    jp = os.path.join(REP, "probe_index.json")
    with open(jp, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    mp = os.path.join(REP, "probe_index.md")
    with open(mp, "w", encoding="utf-8") as f:
        f.write("# Индекс артефактов деградации для [O2] (MH-PROBE-INDEX v1)\n")
        f.write("Источник: %s | всего %d | s%s..s%s | пропуски N: %s\n\n" % (SRC, len(rows), rep["n_min"], rep["n_max"], gaps if gaps else "нет"))
        f.write("| N | файл | байт | mtime | sha256 |\n|---|---|---|---|---|\n")
        for r in rows:
            f.write("| %d | %s | %d | %s | %s |\n" % (r["n"], r["name"], r["bytes"], r["mtime"], r["sha256"][:8]))
    print("COUNT=%d RANGE=s%s..s%s GAPS=%s OTHER=%s BYTES=%d" % (len(rows), rep["n_min"], rep["n_max"], gaps, other, rep["total_bytes"]))
    print(jp)
    print(mp)
    return 0
if __name__ == "__main__":
    sys.exit(main())
