"""MH-NAV-CONTRACT v1 — харнесс контракта навигации (dry, offline).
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
CANDS = [("Margaret-1", "margaret"), ("Odysseus-1", "odysseus")]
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
    rep = {"harness": "MH-NAV-CONTRACT v1", "module_root": root,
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
        with C.ms() as m:
            n = nav.Nav(p)
        rep["nav_ctor_ms"] = m["ms"]
        p2 = dict(p)
        p2.pop("path_len")
        p2["look"] = nc.get("path_len", 8)
        n2 = nav.Nav(p2)
        rep["look_diagnostic"] = {
            "cfg_path_len": nc.get("path_len", 8),
            "effective_with_path_len": n.look,
            "effective_with_look": n2.look,
            "note": "navtest.py:30 передаёт look=; Nav читает path_len -> default 8"}
        with C.ms() as m:
            r = n.feed(0, pos, [], exits)
        rep["feed_ms"] = m["ms"]
        rep["feed_keys"] = C.check_keys(r, FEED_BASE, FEED_COND)
        rep["feed_state"] = r.get("state")
        r0 = n.feed(0, None, [], [])
        rep["feed_no_data"] = {"state": r0.get("state"),
                               "keys": C.check_keys(r0, FEED_BASE, FEED_COND)}
        blank = Image.new("RGB", (64, 64))
        with C.ms() as m:
            rn = mapmod.read(blank)
        rep["map_none_branch"] = {"returned_none": rn is None, "ms": m["ms"]}
        shot = os.path.join(root, "shots", "big_full.png")
        fr = {"path": shot, "exists": os.path.exists(shot)}
        if fr["exists"]:
            with C.ms() as m:
                rf = mapmod.read(Image.open(shot).convert("RGB"))
            fr["ms"] = m["ms"]
            fr["returned_none"] = rf is None
            if isinstance(rf, dict):
                fr["keys"] = C.check_keys(rf, MAP_BASE)
                fr["player_present"] = rf.get("player") is not None
                fr["n_exits"] = len(rf.get("exits") or [])
            else:
                rep["findings"].append(
                    "big_full.png -> None: success-ветка map.read НЕ ПОКРЫТА, нужен кадр карты")
        rep["map_frame"] = fr
    except Exception as e:
        rep["errors"].append(repr(e))
    print(C.save_report("nav_contract.json", rep))
    fk = rep.get("feed_keys") or {}
    print("feed ms=%s state=%s missing_base=%s errors=%s" % (
        rep.get("feed_ms"), rep.get("feed_state"), fk.get("missing_base"), rep["errors"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
