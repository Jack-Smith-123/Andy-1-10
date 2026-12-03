"""MH-ARBITER v1 — чистая функция решения.
Приоритет (паспорт §28.5, промпт §8, согласован):
  1. castbar/danger  -> AC retreat
  2. hp < 0.20       -> AC retreat
  3. бой             -> AC fight
  4. mini_active     -> O2 continue (НЕ прерывать)
  5. rod_banned      -> O2 wait (НЕ кликать воду)
  6. рыбалка/навигация -> по контексту
Выход: {owner, action, reason, t_ms}
Исполнитель ОДИН на тик. Третий не писать.
"""
import time

MH_ARBITER_V1 = "MH-ARBITER v1"

OWNER_O2 = "O2"
OWNER_OD = "OD"
OWNER_AC = "AC"


def decide(fishing=None, combat=None, nav=None, t_ms=None):
    """
    fishing: dict от Оливера (§28.7):
        {fishing_intent: bool, mini_active: bool, rod_banned: bool}
    combat: dict от policy.decide(state, zones):
        {action: 'idle'|'fight'|'retreat', reason: str, hp: float}
        + опционально {castbar: bool} если детектор каст-бара вернул
    nav: dict от Nav.feed(...):
        {click, state, goal, wp, duv, dist} или результат-синоним
    t_ms: float; если None — берём time.monotonic()*1000
    """
    if t_ms is None:
        t_ms = time.monotonic() * 1000.0

    fishing = fishing or {}
    combat = combat or {}
    nav = nav or {}

    fishing_intent = bool(fishing.get("fishing_intent", True))
    mini_active = bool(fishing.get("mini_active", False))
    rod_banned = bool(fishing.get("rod_banned", False))

    c_action = combat.get("action", "idle")
    c_hp = combat.get("hp", 1.0)
    c_castbar = bool(combat.get("castbar", False))
    c_reason = combat.get("reason", "")

    # --- Приоритет 1: castbar / непосредственная опасность ---
    if c_castbar:
        return {"owner": OWNER_AC, "action": "retreat",
                "reason": "castbar/danger", "t_ms": t_ms}

    # --- Приоритет 2: критический HP ---
    if c_hp < 0.20:
        return {"owner": OWNER_AC, "action": "retreat",
                "reason": "hp<0.20", "t_ms": t_ms}

    # --- Приоритет 3: активный бой ---
    if c_action == "fight":
        return {"owner": OWNER_AC, "action": "fight",
                "reason": c_reason or "combat+enemy+hp>=0.30", "t_ms": t_ms}

    # --- Приоритет 4: мини-игра активна — НЕ прерывать ---
    if mini_active:
        return {"owner": OWNER_O2, "action": "continue_mini",
                "reason": "mini_active", "t_ms": t_ms}

    # --- Приоритет 5: удочка запрещена — НЕ кликать воду ---
    if rod_banned:
        return {"owner": OWNER_O2, "action": "wait",
                "reason": "rod_banned", "t_ms": t_ms}

    # --- Приоритет 6: рыбалка / навигация ---
    if combat.get("action") == "retreat" and not mini_active:
        return {"owner": OWNER_AC, "action": "retreat",
                "reason": c_reason or "policy_retreat", "t_ms": t_ms}

    if fishing_intent:
        return {"owner": OWNER_O2, "action": "fish",
                "reason": "fishing_intent", "t_ms": t_ms}

    if nav.get("state") not in (None, "no_data", "no_goal", "no_path"):
        return {"owner": OWNER_OD, "action": "move",
                "reason": "nav_goal", "t_ms": t_ms}

    return {"owner": OWNER_O2, "action": "idle",
            "reason": "default", "t_ms": t_ms}


def selftest():
    """Детерминированные проверки приоритетов. Печатает вердикт."""
    ok = 0
    bad = 0

    def check(name, result, want_owner, want_action):
        nonlocal ok, bad
        if result["owner"] == want_owner and result["action"] == want_action:
            ok += 1
        else:
            bad += 1
            print("FAIL %s: got owner=%s action=%s, want %s/%s" %
                  (name, result["owner"], result["action"], want_owner, want_action))

    f_default = {"fishing_intent": True, "mini_active": False, "rod_banned": False}
    c_idle = {"action": "idle", "reason": "", "hp": 0.95}
    n_idle = {"state": "no_data"}

    # Приоритет 1: castbar
    check("castbar", decide(f_default, {"action": "idle", "hp": 0.9, "castbar": True}), OWNER_AC, "retreat")
    # Приоритет 2: hp<0.20
    check("hp_low", decide(f_default, {"action": "fight", "hp": 0.15}), OWNER_AC, "retreat")
    # Приоритет 3: бой
    check("fight", decide(f_default, {"action": "fight", "hp": 0.5, "reason": "combat"}), OWNER_AC, "fight")
    # Приоритет 4: мини активна — бой НЕ прерывает мини
    check("mini_beats_fight", decide({"fishing_intent": True, "mini_active": True, "rod_banned": False},
                                       {"action": "fight", "hp": 0.5}), OWNER_O2, "continue_mini")
    # Приоритет 5: удочка запрещена
    check("rod_banned", decide({"fishing_intent": True, "mini_active": False, "rod_banned": True}, c_idle), OWNER_O2, "wait")
    # Приоритет 6: рыбалка
    check("fish", decide(f_default, c_idle, n_idle), OWNER_O2, "fish")
    # Retreat из политики (без боя)
    check("policy_retreat", decide(f_default, {"action": "retreat", "hp": 0.5, "reason": "zones"}, n_idle), OWNER_AC, "retreat")
    # Навигация когда нет рыбалки
    check("nav", decide({"fishing_intent": False, "mini_active": False, "rod_banned": False},
                         c_idle, {"state": "moving"}), OWNER_OD, "move")
    # Детерминизм
    r1 = decide(f_default, c_idle, n_idle, t_ms=1000.0)
    r2 = decide(f_default, c_idle, n_idle, t_ms=1000.0)
    if r1 == r2:
        ok += 1
    else:
        bad += 1
        print("FAIL determinism")

    print("ARBITER SELFTEST: ok=%d bad=%d" % (ok, bad))
    return bad == 0


if __name__ == "__main__":
    import sys
    sys.exit(0 if selftest() else 1)
