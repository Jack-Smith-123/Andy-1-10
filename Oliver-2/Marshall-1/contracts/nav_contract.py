"""MH-NAV-CONTRACT v2 — харнесс контракта навигации (с медианой бюджета).
Проводка сверена: navtest.py (рецепт), mapbench.py:177 (канон p), литерал map.read.
grid/N: shots/zone.npz; pos/exits: zone.json; параметры: config.json.
Чужие файлы не правлю. Отчёт: Marshall-1/reports/nav_contract.json
"""
import importlib
import json
import os
import sys
import numpy as np
from PIL import Image
import mh_common as C

OLIVER = os.path.dirname(C.ROOT)
CANDS = [
    ("Odysseus-1", "odysseus"),
    ("Margaret-1", "odysseus"),
    ("Odysseus-1", "margaret"),
    ("Margaret-1", "margaret"),
]
FEED_BASE = ["click", "state", "goal", "wp", "duv", "dist"]
FEED_COND = ["snap"]
MAP_BASE = ["para", "corners", "player", "exits", "reds", "shore", "water"]

def find_root():
    for folder, pkg in CANDS:
        r = os.path.join(OLIVER, folder)
        if os.path.isdir(os.path.join(r, pkg)):
            return r, pkg
    return None, None

def main():
    root, pkg = find_root()
    rep = {"harness": "MH-NAV-CONTRACT v2", "module_root": root,
           "package": pkg, "findings": [], "errors": []}
    try:
        if root is None:
            raise RuntimeError("нет Margaret-1/Odysseus-1 с пакетом")
        
        sys.path.insert(0, root)
        nav = importlib.import_module(pkg + ".nav")
        mapmod = importlib.import_module(pkg + ".map")
        
        d = np.load(os.path.join(root, "shots", "zone.npz"))
        grid, N = d["grid"], int(d["N"])
        meta = json.load(open(os.path.join(root, "zone.json"), encoding="utf-8"))
        cfg = json.load(open(os.path.join(root, "config.json"), encoding="utf-8"))
        pos = meta["player_uv"]
        exits = [t["uv"] for t in meta["exits_nav"]]
        nc = cfg["nav"]
        p = dict(grid=grid, N=N, rmax=int(cfg.get("zone_rmax", 10)),
                 path_len=int(nc.get("path_len", 8)),
                 arrive_cells=int(nc["arrive_cells"]),
                 max_px=float(nc["max_px"]), A=nc.get("A"))
        
        # Конструктор (один раз)
        with C.ms() as m:
            n = nav.Nav(p)
        rep["nav_ctor_ms"] = m["ms"]
        
        # Feed (медиана из 5 прогонов)
        def feed_fn():
            return n.feed(0, pos, [], exits)
        
        feed_stats = C.median_ms(feed_fn, n=5, warmup=2)
        rep["feed_ms_median"] = feed_stats["med"]
        rep["feed_ms_min"] = feed_stats["min"]
        rep["feed_ms_max"] = feed_stats["max"]
        rep["feed_ms_raw"] = feed_stats["raw"]
        
        r = feed_fn()  # финальный вызов для проверки ключей
        rep["feed_keys"] = C.check_keys(r, FEED_BASE, FEED_COND)
        rep["feed_state"] = r.get("state")
        
        # Feed с пустыми данными
        r0 = n.feed(0, None, [], [])
        rep["feed_no_data"] = {"state": r0.get("state"),
                               "keys": C.check_keys(r0, FEED_BASE, FEED_COND)}
        
        # map.read с пустым изображением
        blank = Image.new("RGB", (64, 64))
        with C.ms() as m:
            rn = mapmod.read(blank)
        rep["map_none_branch"] = {"returned_none": rn is None, "ms": m["ms"]}
        
        # map.read с реальным кадром
        shot = os.path.join(root, "shots", "big_full.png")
        fr = {"path": shot, "exists": os.path.exists(shot)}
        if fr["exists"]:
            im = Image.open(shot).convert("RGB")
            def map_fn():
                return mapmod.read(im)
            
            map_stats = C.median_ms(map_fn, n=5, warmup=2)
            fr["ms_median"] = map_stats["med"]
            fr["ms_min"] = map_stats["min"]
            fr["ms_max"] = map_stats["max"]
            fr["ms_raw"] = map_stats["raw"]
            
            rf = map_fn()  # финальный вызов для проверки
            fr["returned_none"] = rf is None
            if isinstance(rf, dict):
                fr["keys"] = C.check_keys(rf, MAP_BASE)
                fr["player_present"] = rf.get("player") is not None
                fr["n_exits"] = len(rf.get("exits") or [])
        else:
            rep["findings"].append(
                "big_full.png отсутствует: success-ветка map.read НЕ ПОКРЫТА")
        
        rep["map_frame"] = fr
        
    except Exception as e:
        rep["errors"].append(repr(e))
    
    print(C.save_report("nav_contract.json", rep))
    fk = rep.get("feed_keys") or {}
    print("feed median=%s min=%s max=%s state=%s missing_base=%s errors=%s" % (
        rep.get("feed_ms_median"), rep.get("feed_ms_min"), rep.get("feed_ms_max"),
        rep.get("feed_state"), fk.get("missing_base"), rep["errors"]))
    return 0

if __name__ == "__main__":
    sys.exit(main())
