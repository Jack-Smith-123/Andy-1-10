"""MH-ARBITER-TEST v1 — на выдуманных входах (паспорт §28.3).
Критерий ДО: все 9 кейсов ок, покрыта каждая ветка приоритета.
Запуск: ~/Apps/Oliver-2/Achilles-1/venv/bin/python marshall/test_arbiter.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arbiter import decide

cases = [
    ("castbar",       {}, {"castbar_active": True}, {},                  "AC", "retreat"),
    ("danger",        {}, {"danger": True},         {},                  "AC", "retreat"),
    ("hp_low",        {}, {"hp_player": 0.15},      {},                  "AC", "retreat"),
    ("fight",         {}, {"combat": True, "enemy": True, "hp_player": 0.50}, {}, "AC", "fight"),
    ("mini_active",   {}, {}, {"mini_active": True},                     "O2", "mini_continue"),
    ("rod_banned",    {}, {}, {"rod_banned": True},                      "O2", "wait"),
    ("nav_goal",      {"goal": [0.5, 0.5], "click": (10, 20)}, {}, {},  "OD", "move"),
    ("default_fish",  {}, {}, {},                                         "O2", "fish"),
    ("hp_gap",        {}, {"combat": True, "enemy": True, "hp_player": 0.25}, {}, "AC", "retreat"),
]

ok = 0
bad = []
for name, nav, combat, fishing, exp_owner, exp_act in cases:
    r = decide(nav, combat, fishing, t_ms=0)
    if r["owner"] == exp_owner and r["action"] == exp_act:
        ok += 1
        print("ok %s -> %s/%s (%s)" % (name, r["owner"], r["action"], r["reason"]))
    else:
        bad.append(name)
        print("FAIL %s -> %s/%s (expected %s/%s)" %
              (name, r["owner"], r["action"], exp_owner, exp_act))
print("OK %d/%d, fails=%s" % (ok, len(cases), bad))
sys.exit(0 if not bad else 1)
