import json
NEW = 0.05
for p in ("config.json", "config_defaults.json"):
    c = json.load(open(p, encoding="utf-8"))
    ex = c.setdefault("scan", {}).setdefault("exclude", {})
    old = ex.get("top")
    if old == NEW:
        print(p, "уже 0.05 — пропускаю")
        continue
    assert old is not None, (p, "нет scan.exclude.top")
    ex["top"] = NEW
    json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(p, "scan.exclude.top", old, "->", NEW)
