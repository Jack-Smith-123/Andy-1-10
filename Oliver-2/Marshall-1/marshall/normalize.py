"""MH-NORMALIZE-AC v1 — явный маппинг родных ключей [AC] -> вход арбитра [MH].

Зачем: арбитр читает castbar_active/danger/hp_player, а [AC] отдаёт
castbar_present (cast.read_castbar), red_zones_present (zones.read_zones),
hp_player_pct (state.read_state — обещан STATE_KEYS). Без этого слоя
строка N1 таблицы арбитра молча не срабатывает.

Правило: контрактный ключ проверяется на НАЛИЧИЕ и падает громко.
.get() на контрактном ключе запрещён (prompt §7). raise, не assert:
assert исчезает под python -O.

Канон входа арбитра (marshall/arbiter.py этим файлом НЕ меняется):
    castbar_active, danger, hp_player, combat, enemy
Выход: ровно эти 5 ключей, ничего лишнего.

Границы: hp_player_pct — доля 0..1 [ЗАМЕР AC contract_mh: 1.00/0.92/0.20].
None для castbar_present/red_zones_present отвергается: тихий None —
это и есть класс ошибки, который слой закрывает.
"""
import math

MH_NORMALIZE_AC_V1 = "MH-NORMALIZE-AC v1"

REQ_STATE = ("combat", "enemy", "hp_player_pct")
REQ_ZONES = ("red_zones_present",)
OUT_KEYS = ("castbar_active", "danger", "hp_player", "combat", "enemy")


def _need(d, keys, what):
    if not isinstance(d, dict):
        raise TypeError("MH-NORMALIZE: %s must be dict, got %s" % (what, type(d).__name__))
    for k in keys:
        if k not in d:
            raise KeyError("MH-NORMALIZE: %s missing contract key %r" % (what, k))


def _flag(v, what):
    if v is None:
        raise TypeError("MH-NORMALIZE: %s is None (wiring error, not a signal)" % what)
    return bool(v)


def combat_from_ac(state, zones, castbar_present):
    """state/zones — словари [AC]; castbar_present — из cast.read_castbar()."""
    _need(state, REQ_STATE, "state")
    _need(zones, REQ_ZONES, "zones")
    hp = float(state["hp_player_pct"])
    if not math.isfinite(hp):
        raise ValueError("MH-NORMALIZE: hp_player_pct not finite: %r" % (hp,))
    if not (0.0 <= hp <= 1.0):
        raise ValueError("MH-NORMALIZE: hp_player_pct out of fraction 0..1: %r" % (hp,))
    return {
        "castbar_active": _flag(castbar_present, "castbar_present"),
        "danger": _flag(zones["red_zones_present"], "red_zones_present"),
        "hp_player": hp,
        "combat": bool(state["combat"]),
        "enemy": bool(state["enemy"]),
    }
