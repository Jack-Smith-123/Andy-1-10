# MH — таблица "объявлено / факт" (задачи 1-2, 2026-12-03)

Факт: reports/nav_contract.json, reports/combat_contract.json.
Харнесс: MH-NAV-CONTRACT v1, MH-COMBAT-CONTRACT v1. Запуск: venv модулей.

## Контракты
| Функция | Объявлено | Факт | Статус |
|---|---|---|---|
| map.read | para,corners,player,exits,reds,shore,water; None-ветки | big_full: 7/7, None ok; player=None | СВЕРЕН, дыра покрытия |
| Nav.__init__ | grid,N; path_len,rmax,arrive_cells,max_px,A | ctor 1.738 ms; look= игнорируется | СВЕРЕН + баг вызова |
| Nav.feed | click,state,goal,wp,duv,dist; +snap | moving 7/7, snap present; no_data ok | СВЕРЕН |
| read_state | base 10; условные hp_enemy,status_* | 8/8 base ok, условные по правилам | СВЕРЕН |
| read_zones | не объявлен | blue_frac,blue_zones_present,red_frac,red_zones_present | ФАКТ |
| decide | action,reason (по replay) | + hp на 8/8; verdicts 8/8 == канон | СВЕРЕН |

## Бюджет мс (одиночный замер, не медиана)
- map.read 193.116 ms (hotspot nav); Nav.feed 24.526 ms (look=3 по cfg); ctor 1.738 ms
- read_state 0.75-1.46 ms/кадр; read_zones 24.0-32.4 ms/кадр (hotspot combat ~97%);
  decide 0.003-0.026 ms/кадр
- Ориентир на тик: ~249 ms (сумма отдельных замеров, не совмещённый цикл)
- Критерий "против бюджета цикла" ЗАБЛОКИРОВАН: бюджет не объявлен.

## Расхождения (чужие файлы не правлю)
1. [OD] navtest.py:17/30 look= vs path_len: cfg 3 -> effective 8. Подтверждено.
2. [AC] docstring state.py: tools/mars_state.py не существует (есть replay_state.py).
3. [AC/INFO] decide.hp не потребляется replay; семантику сверить при задаче 3.
4. [O2] bot-venv без numpy; venv модулей идентичны -> гейт: subprocess по venv.
5. [OD/FIXTURE] нужен кадр карты со стрелкой (big_full: player=None).
6. [MH] nav PIL vs combat numpy uint8 -> арбитр нормализует.
7. [MH] feed +snap, state +hp_enemy/status_* -> база subset факт держит.

## Регрессия
- combat 8/8 == replay_policy REPLAY OK; missing_base=[] везде.

## ОБНОВЛЕНИЕ: Бюджет мс (МЕДИАНА, N=7, warmup=2)
- map.read: 172.3 мс (холодный 272 мс)
- Nav.feed: 0.07 мс (холодный 21.8 мс)
- read_state: 0.63 мс
- read_zones: 27.6 мс
- Сумма теплой медианы: ~200.6 мс.
- ВЫВОД: 200.6 мс >> 55 мс (тик BITE). Двухскоростная схема (1-5 fps для map/zones) ДОКАЗАНА. Задача 1 ЗАКРЫТА.


## ОБНОВЛЕНИЕ 2: прогон после фикса median_ms (N=7, warmup=2)
- Инструмент починен: sorted(times[warmup:]) — отбрасываются 2 первых хронологических, не 2 быстрых.
- Гейт фикса: синтетика MEDIAN_FIX_OK 30.0/10.0/50.0; арифметика med==median(raw[2:]) сверена 4/4.
- Тёплые медианы: map.read 186.242 · Nav.feed 0.063 · read_state 1.016 · read_zones 30.441.
- decide ~0.007 — старый одиночный замер, не переснят (долг).
- Сумма ~217.8 мс >> 55 мс (тик BITE). Вывод прогона 1 (200.6 мс) подтверждён повторно.
- Числа между прогонами плавают (среда, §1); двухскоростная схема устойчива в обоих.
