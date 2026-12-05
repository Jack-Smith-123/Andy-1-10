"""MH-ARBITER v1 — чистая функция арбитра слияния.

Приоритеты (prompt28 §8, согласовано):
1. castbar/danger -> AC
2. hp<20 -> AC (retreat)
2б. combat+enemy+0.20<=hp<0.30 -> AC (retreat)
3. combat+enemy+hp>=0.30 -> AC (fight)
4. mini_active (НЕ прерывать) -> O2
5. rod_banned (НЕ кликать воду) -> O2 wait
6. nav goal -> OD; иначе O2 рыбалка

Вход: словари nav/combat/fishing состояний (могут быть None).
Выход: {owner, action, reason, t_ms}. Детерминированная, без side-effects.
"""
import time

MH_ARBITER_V1 = "MH-ARBITER v1"


def decide(nav=None, combat=None, fishing=None, t_ms=None):
    n = nav or {}
    c = combat or {}
    f = fishing or {}
    if t_ms is None:
        t_ms = time.monotonic() * 1000.0

    if c.get("castbar_active") or c.get("danger"):
        return {"owner": "AC", "action": "retreat",
                "reason": "castbar_or_danger", "t_ms": t_ms}

    hp = float(c.get("hp_player", 1.0))
    if hp < 0.20:
        return {"owner": "AC", "action": "retreat",
                "reason": "hp_below_20", "t_ms": t_ms}

    # MH-ARBITER-GAP2B v1
    if c.get("combat") and c.get("enemy") and 0.20 <= hp < 0.30:
        return {"owner": "AC", "action": "retreat",
                "reason": "hp_gap_20_30_combat", "t_ms": t_ms}

    if c.get("combat") and c.get("enemy") and hp >= 0.30:
        return {"owner": "AC", "action": "fight",
                "reason": "combat_engaged", "t_ms": t_ms}

    if f.get("mini_active"):
        return {"owner": "O2", "action": "mini_continue",
                "reason": "mini_active", "t_ms": t_ms}

    if f.get("rod_banned"):
        return {"owner": "O2", "action": "wait",
                "reason": "rod_banned", "t_ms": t_ms}

    if n.get("goal") is not None and n.get("click") is not None:
        return {"owner": "OD", "action": "move",
                "reason": "nav_has_goal", "t_ms": t_ms}

    return {"owner": "O2", "action": "fish",
            "reason": "default_fishing", "t_ms": t_ms}
