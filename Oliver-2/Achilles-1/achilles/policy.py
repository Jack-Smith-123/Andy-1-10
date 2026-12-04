"""MARS-POLICY v1 — чистая функция решения (DRY, без X11).
Принимает state (mars.state) и zones (mars.zones), возвращает намерение.
Правила (простые, заморожены 2026-12-03):
- hp<20% -> retreat (panic)
- red_zones -> retreat (dodge)
- combat + enemy + hp>30% -> fight
- else -> idle
"""
MARS_POLICY_V1 = "MARS-POLICY v1"


def decide(state, zones, castbar=False):
    hp = state.get("hp_player_pct", 1.0)
    if castbar:
        return {"action": "dodge", "reason": "castbar", "hp": hp}
    if hp < 0.20:
        return {"action": "retreat", "reason": "hp_critical_20", "hp": hp}
    if zones.get("red_zones_present", False):
        return {"action": "retreat", "reason": "red_zones", "hp": hp}
    if state.get("combat") and state.get("enemy") and hp >= 0.30:
        return {"action": "fight", "reason": "combat_enemy", "hp": hp}
    return {"action": "idle", "reason": "no_threat", "hp": hp}


def selftest():
    c = []
    # idle: no combat, no enemy, hp=1.0 -> idle
    s_idle = {"hp_player_pct": 0.999, "combat": False, "enemy": False}
    z_idle = {"red_zones_present": False}
    c.append(("idle", decide(s_idle, z_idle)["action"] == "idle"))
    
    # combat: combat+enemy, hp=0.98 -> fight
    s_fight = {"hp_player_pct": 0.986, "combat": True, "enemy": True}
    z_fight = {"red_zones_present": False}
    c.append(("fight", decide(s_fight, z_fight)["action"] == "fight"))
    
    # lowhp: hp=0.195 -> retreat
    s_low = {"hp_player_pct": 0.195, "combat": True, "enemy": True}
    z_low = {"red_zones_present": False}
    c.append(("retreat_hp", decide(s_low, z_low)["action"] == "retreat"))
    
    # red_zones: hp=1.0, red_zones=True -> retreat
    s_red = {"hp_player_pct": 0.999, "combat": False, "enemy": False}
    z_red = {"red_zones_present": True}
    c.append(("retreat_red", decide(s_red, z_red)["action"] == "retreat"))
    
    ok = True
    for n, res in c:
        print(("ok " if res else "FAIL ") + n)
        ok = ok and res
    if not ok:
        print("SELFTEST FAILED"); raise SystemExit(1)
    print("SELFTEST OK")


if __name__ == "__main__":
    selftest()

POLICY_DODGE_V1 = "castbar -> dodge top priority"
