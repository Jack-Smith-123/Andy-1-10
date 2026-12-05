# Achilles-1 [MS] — бой-lite
Пакет mars: probe (сигнатуры), state (детектор MARS_STATE_V3_1).
Регрессия: logs/regress_mars_state.txt (5 кадров по именам в shots/).
Гейты: venv/bin/python -m mars.state --selftest; venv/bin/python tools/replay_state.py.
Заморожено из Andy-8 2026-12-03; лаб-копии живут в Andy tools/.

Зоны: achilles/zones.py (MARS_ZONES_V1), строгая маска R150/G100/B60, пороги red>=0.0005/blue>=0.015 (ZONES_STRICT_V1).
Регрессия 3 кадров (red_zones/blue_zones/no_zones), гейт tools/replay_zones.py.

Политика: achilles/policy.py (MARS_POLICY_V1), чистая функция state+zones -> action.
Интеграционный тест: tools/replay_policy.py (8 кадров).
Политика policy.py — КАНДИДАТ: правило red->retreat парковано до разделения маркер/телеграф, в манифест не входит.

ZONES-PARK 03.12: thr 0.0050 = [КАНДИДАТ] "красная перегрузка земли" (стволы 2.88% mob_marker = ложная тревога; ring_01 запас x1.03; телеграф cooldown 0.15% = пропуск; blue конфаундит вода 0.032 vs 0.0339). Регрессия зон НЕ переписана, replay_zones НЕ гейт до решения семантики классами/каст-баром.

Каст-бар: achilles/cast.py (MARS_CAST_V1), сигнатура — серая рейка + красный заполнитель + иконка слева.
Регрессия 9 кадров (4 каста + 5 негативов), гейт tools/replay_cast.py.

MANIFEST-HONEST v1: frozen = 7 файлов с зелёными гейтами.
zones.py + replay_zones.py + regress_mars_zones.txt ПАРКОВАНЫ в logs/mars_candidates.txt (thr 0.0050 = КАНДИДАТ, семантика не решена, replay_zones красный по старым ожиданиям). Старый манифест: logs/mars_frozen_manifest.txt.pre_honest

PUBLISH-V1 03.12: в git — код, data/*.json, logs/regress_*.txt, манифест, candidates, README, 14 кадров регрессии.
Локально припарковано: venv, __pycache__, бекапы *.pre_*, ring_*.png, кропы dbg_/big_/cc_/rc_/rd_, остальные logs.
data/rings/*.json ссылается на ring_*.png — их в git нет, датасет кругов живёт локально.

REGRESS-NEGATIVES-V1 04.12: regress_mars_state.txt 5->7 (no_zones/blue_zones = zhestkie negativy enemy=false).
STATE_ENEMY_FIX_V1: enemy_fb 0.70 + enemy_hr 0.50; DIFF old=new na 5 kadrah, na 2 novyh tolko enemy/hp_enemy.
Manifest chestno: frozen 7 / candidates 3, puti achilles/. Bekapy: .pre_negatives .pre_honest2 .pre_paths

MANIFEST-CAST10-V1 04.12: cast-gate 9->10 kadrov (+game_red_zones=False: tele est, kasta net).
CAST_NEGATIVE_10_V1 v tools/replay_cast.py; DETECT-FP ab167f49c37ab513 ne izmenilsja, cast.py CEL.
Hash replay_cast.py perevystavlen posle zelenogo gejta (10 ok). Bekap: logs/mars_frozen_manifest.txt.pre_cast10
DOLG KOSMETIKA: docstring replay_cast.py govorit 9 kadrov (fakt 10).
DOLG KOSMETIKA: state.py docstring ssylaetsja na tools/mars_state.py (tula net, est replay_state.py).

POLICY-FROZEN-V1 04.12: policy.py + replay_policy.py zamorozheny.
Pravilo: castbar -> dodge (top), hp<0.20 -> retreat, combat+enemy -> fight, else idle.
Manifest: frozen 9 (probe, state, cast, policy, replay_state, replay_cast, replay_policy, rois_mars, regress_state).
Bekap: logs/mars_frozen_manifest.txt.pre_policy_freeze

MANIFEST-DOC-V1 04.12: hash state.py perevystavlen posle doc-fix (STATE_DOC_FIX_V1).
Docstring-only, povedenie prezhnee. Bekap: mars_frozen_manifest.txt.pre_doc_manifest

AC-ROTATION-V1 05.12: rotation.py + data/rotation_config.json - shema, defolty, validator.
Defolty 2000/0/150 - zaglushki, ne zamer. SELFTEST OK 8/8. Opublikovano 7433be1.
AC-ROTATION-PLANNER-V1 05.12: rotation_planner.py - chistaja step(), vremja i RNG snaruzhi.
Nichego ne nazhimaet, otdajot plan pressa. SELFTEST OK 24/24.
AC-ROTATION-REPLAY-V1 05.12: tools/replay_rotation.py - sudja, lenta 20 s / 400 tikov.
22 ok (11 proverok x A/B) + 6 negativov pojmany -> ROTATION REPLAY OK.
CONTRACT-MH v1: tools/contract_mh.py, CONTRACT OK 10/10, opublikovano 7433be1.

AC-ROTATION-SPEC-V1 05.12: data/rotation_spec_for_o2.md - speka kljuchej vkladki Boj dlja [O2].
Setki polzunkov: spam_step_ms 50..1000, tap_ms 30..500 - UX-granicy, ne pravila validatora.
AC-SPEC-OPEN-Q1: tri otkrytyh voprosa - vladelec konfiga, setki vs validator, zaglushki KD.
Vkladku delaet [O2] otdelnym soglasovannym shagom; [AC] ee ne pravil.
