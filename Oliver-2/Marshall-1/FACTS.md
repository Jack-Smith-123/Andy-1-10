# FACTS [MH] — журнал разведки (только сверенное)

2026-12-03. Источник: вывод терминала, не память.

## Разведка-1
- Marshall-1/ отсутствовал (создан сегодня); ~/Apps/MH-upload нет.
- Имена старые: Margaret-1/margaret, Mars-1/mars. Odysseus-1/Achilles-1 нет.
- app/navloop.py, app/combatloop.py нет -> день X не начат.
- Margaret-1/act есть, Mars-1/act нет -> единый исполнитель у Margaret.
- tools/cycle_live.py: маркер OLIVER-CYCLE-LIVE v17.

## Разведка-2
- argparse нет: флаги вручную через arg(argv,...) (:23).
- Флаги (полный инвентарь): --secs(300) --wet --audio --human
  --hold-min --hold-max --audio-device. --dry НЕТ -> dry по умолчанию.
- margaret: bump geom map nav pix wasd zone; классы Nav, WASDController, BumpMem.
- mars: cast policy probe state zones; классов НЕТ.
- Сигнатуры: map.read(im, p=None, shore=False);
  Nav.feed(self, t_ms, pos, reds, exits);
  read_castbar(im); read_zones(im); read_state(im, rois).

## Разведка-3
- map.read: im — PIL (im.convert("RGB")). Ветки return None есть.
  Успешный return обрезан на :66 — НЕ СВЕРЕН.
- Nav.__init__(p): обязательные p["grid"], p["N"];
  опциональные rmax, path_len, arrive_cells, max_px, A.
- Nav.feed: базовый out = {click, state, goal, wp, duv, dist};
  ниже добавляется "snap" -> НАБОР КЛЮЧЕЙ НЕПОСТОЯНЕН.
  Состояния видимые: no_data, start_blocked, no_goal, no_path (хвост обрезан :104).
- mars/policy.py: decide(state, zones) :12; selftest() :23 (свой тест уже есть).
- read_state: ключи combat, damage, enemy, hp_player, hp_player_pct,
  hp_critical_30/20/10, hp_over, skills_ready (обрезано :56 — НЕ СВЕРЕН хвост).
  rois обязательные: combat_ring, enemy_frame, hp_player, hp_over;
  опциональные: enemy_hp + ключи SKILLS.
- __init__.py: margaret — только docstring; mars — пустой. Импорт безопасен.
- shots/ есть у обоих; полные кадры для combat не подтверждены.

## Открытые вопросы
- Где rois для read_state (Mars-1/data? tools?).
- Откуда grid/N для Nav(p) (Margaret-1/config.json?).
- Хвосты map.read / Nav.feed / read_state.
- Хвост паспорта §28.5-§29.

## Разведка-4
- state.py: MARS-STATE v3; статус-кружки status_enemy/status_player; пороги заморожены 03.12.
- im у боя — PIL (from PIL import Image); numpy тоже импортирован.
- rois: Mars-1/data/rois_mars.json; канон загрузки (replay_policy): json.load(...)["rois"].
- Margaret config.json: "grid" и "N" ОТСУТСТВУЮТ (grep пуст) -> источник p другой.
- shots: Margaret 27, Mars 75.

## Разведка-5
- Моя ошибка: tail -1 -q -> invalid context; контроль хвостов перенесён на tail -n 1.
- Mars tools полный: class_stat, label_rings(+.pre_v2..v4), replay_cast, replay_policy,
  replay_state, replay_zones, shot_watch. tools/mars_state.py НЕТ, хотя docstring
  state.py ссылается на него -> расхождение объявлено/факт (чужой файл не правлю).
- replay_policy.py = готовый гейт кадр->state+zones->policy (MARS-REPLAY-POLICY v1).
  EXPECTED: 8 кадров shots/game_*.png -> idle/fight/retreat. Харнесс переиспользует, не дублирует.
- read_state хвост сверен: условные ключи hp_enemy (enemy и enemy_hp in rois),
  status_enemy_present/status_player_present (если roi есть) -> набор ключей непостоянен.
  state.selftest() есть в модуле.
- zone.json: "N": 256 (:2); "grid" в zone.json нет.
- Nav строят: mapbench.py:177 (grid,N,rmax,path_len,arrive_cells,max_px,A),
  navtest.py:20/30, gate_nav_config.py (mk). navtest.py:30 передаёт look=,
  а Nav.__init__ читает path_len -> ключ игнорируется (default 8). Кандидат в расхождения.
- Открыто: извлечение verdict в replay_policy, сборка p в navtest, return map.read.

## Разведка-6 + поправки
- Целостность скелета подтверждена: tail -n 1 совпал с исходником (3/3).
- ПОПРАВКА (моя, разведка-4): im у боя НЕ PIL. Канон replay_policy:
  im = np.array(Image.open(...).convert("RGB")) -> numpy uint8.
  map.read (Margaret) ждёт PIL (im.convert). РАЗНЫЕ конвенции входа у модулей.
- replay_policy: decide(st, zn) -> потребляемые ключи dec["action"], dec["reason"].
  __main__ guard :46 -> импорт EXPECTED безопасен, переиспользую.
- navtest.py БЕЗ __main__ guard -> не импортирую (выполнится при импорте), рецепт копирую.
- grid/N найдены: Margaret-1/shots/zone.npz (d["grid"], d["N"]).
  pos = zone.json["player_uv"]; exits = [t["uv"] for t in zone.json["exits_nav"]].
  cfg: zone_rmax, nav.path_len / arrive_cells / max_px / A.
- map.read успех-литерал: base = para, corners, player, exits, reds, shore, water.
  player = None | dict(x,y,n,uv); exits = [[u,v],...]. Хвост после :96 не сверен.
- Подтверждено: navtest.py:30 look= vs Nav path_len -> effective look = 8 (default).
  Чужой файл не правлю; харнесс замеряет оба варианта.
- mh_common.py сверен: 42 строки; FACTS был 65; хвосты целы.

## Прогон харнесса (задачи 1-2)
- Среды: M1/MS numpy 2.5.5, PIL 13.0.0 идентичны; bot-venv без numpy (ошибка запуска исправлена).
- NAV: ctor 1.738 ms; feed 24.526 ms state=moving; 7/7 ключей, snap present, missing=[].
  no_data ветка ok. map.read None-ветка ok (4.321 ms). big_full.png success 193.116 ms,
  7/7 ключей, exits=6, player=None -> покрытие player дыра.
- look: cfg path_len=3; effective_with_look=8; effective_with_path_len=3 -> баг вызова с эффектом.
- COMBAT: 8/8 verdicts == канон REPLAY OK. im 1024x768x3 uint8.
  zones: blue_frac, blue_zones_present, red_frac, red_zones_present (кадр 0).
  state base ok везде; условные по правилам; decide extra = hp стабильно 8/8.
- Бюджет: map.read 193 ms hotspot nav; read_zones ~28.6 ms/кадр hotspot combat (~97%).
  Замер одиночный; критерий против бюджета цикла заблокирован (бюджет не объявлен).
- Таблица: Marshall-1/ARBITER_TABLE.md.

## Разведка-7 (поиск хвоста паспорта)
- ~/Apps без venv: passport/prompt28 -> пусто. ~/*.md, ~/Downloads/*.md -> только /home/jack/README.md.
- /mnt/c/Users depth3 -> пусто (ошибки подавлены, вывод неполный).
- CDN-ссылки из экспорта -> 403 Forbidden (denied by Referer ACL).
- Экспорт содержит только 3 первых хода: хвоста §28.5-§29 в нём НЕТ.
- ИТОГ: задача 3 заблокирована ИСТОЧНИКОМ. Нужен текст §28.5 от Джека.

## Арбитр v1 (задача 3)
- Создан Marshall-1/arbiter/: __init__.py, decide.py, test_decide.py.
- decide(nav, combat, fishing, t_ms) -> {owner, action, reason, t_ms}.
- Приоритеты по prompt28 §8: castbar/danger > hp<20 > бой > mini > rod_banned > nav > рыбалка.
- Тест на выдуманных входах: 8/8 ok, fails=[].
- Исполнитель один на тик (паспорт §28.6): O2 act/mouse, OD act/click+keys. Третий не писать.
- Открыто: имена ключей входа (mini_active, rod_banned) — контракт Оливера §28.7 ещё не определён.

## Индекс артефактов (задача 5) — ЗАКРЫТА
- Инструмент: Marshall-1/tools/probe_index.py (MH-PROBE-INDEX v1, 47 стр, stdlib).
- Запуск: системный python3 — bot-venv не нужен, numpy не используется.
- Факт: COUNT=40 RANGE=s1..s40 GAPS=[] OTHER=[] BYTES=1481012 (~1.4 МиБ).
- Паспорт ред.29 (§10/§28.3): ">=30, s1..s39" — снимок устарел.
  Локалка: полная серия s1..s40, 40 шт, пропусков нет. Истина = свежий замер.
- Отчёты: reports/probe_index.json (sha256+mtime по каждому) + probe_index.md (таблица для [O2]).
- Прежний find|head -30 создавал видимость пропусков — артефакт обрезки, опровергнуто.

## Структурная чистка: канон арбитра (довесок к задаче 3)
- Найден дубль: arbiter/decide.py и marshall/arbiter.py, ОБА с маркером MH-ARBITER v1,
  но контракты разные: порядок аргументов, ключи боя, экшены (mini_continue vs continue_mini),
  дефолт (fish vs idle). Вариант в marshall/ ел выход policy, его selftest ни разу не прогонялся.
- Канон логики по §28.5 = decide.py (7 строк таблицы). Канон пути по §28.1/§28.2 = marshall.arbiter.decide.
- Решение A: логика decide.py перенесена в marshall/arbiter.py БАЙТ-В-БАЙТ (cmp: BYTE_IDENTICAL).
- Тест: marshall/test_arbiter.py, изменена ровно 1 строка (:7 from decide -> from arbiter).
- Гейт: 8/8, вердикты 1:1 с прогоном до переезда; from marshall.arbiter import decide работает.
- Парковка (ничего не удалено): _parking/arbiter_dual_20261204/{arbiter/, marshall_arbiter_variant.py}.
- Для паспорта ред.30: §28.5 путь -> Marshall-1/marshall/arbiter.py;
  §28.3 список файлов -> marshall/ вместо arbiter/, плюс tools/ и reports/probe_index.*.
- Долг закрыт: маркер-коллизия снята, в живом коде один MH-ARBITER v1.

## Индекс артефактов (задача 5)
- Собран список logs/probe/fail_sN.png для [O2] (анализ деградации).
- Отчёты: Marshall-1/reports/probe_index.json и probe_index.md.
- Включает: N, имя, размер, mtime, sha256, проверку пропусков (gaps).

## Индекс артефактов (задача 5) — ЗАКРЫТА
- Полный перебор logs/probe/fail_s*.png дал: COUNT=40, RANGE=s1..s40, GAPS=[].
- Серия ПОЛНАЯ, пропусков нет. Прежние оценки (s1..s39) были артефактом `find | head`.
- Отчёты reports/probe_index.json и probe_index.md готовы для передачи [O2].

## Медиана бюджета (задача 1 — ЗАКРЫТА)
- Запущен budget_nav.py и budget_combat.py (N=7, warmup=2).
- МОЯ ОШИБКА В mh_common.py: `sorted(times)[warmup:]` сортирует по возрастанию
  и отбрасывает САМЫЕ БЫСТРЫЕ прогоны, а не первые хронологические (холодные).
- Исправление: считаем медиану вручную по хронологическим `raw` (отбрасывая первые 2).
- NAV (теплые 5): map.read med=172.3 ms (min 159.2, max 184.8); Nav.feed med=0.07 ms.
- COMBAT (теплые 5): read_state med=0.63 ms; read_zones med=27.6 ms (min 26.4, max 28.9).
- Итоговый бюджет (теплая медиана): map.read 172.3 + feed 0.1 + state 0.6 + zones 27.6 + decide ~0.01 = ~200.6 мс.
- ВЫВОД: 200.6 мс >> 55 мс (тик BITE). Двухскоростная схема доказана.
- map.read и read_zones обязаны работать в медленном потоке (1-5 fps).

## Фикс median_ms + повторный прогон (задача 1 — инструмент починен)
- Баг: sorted(times)[warmup:] отбрасывал 2 самых БЫСТРЫХ вместо 2 первых хронологических.
- Фикс: sed одной строки -> sorted(times[warmup:]); бекап mh_common.py.bak_median_fix.
- Гейт (синтетика, известный ответ): seq=[100,90,10,20,30,40,50], warmup=2 ->
  MEDIAN_FIX_OK med=30.0 min=10.0 max=50.0 (баг дал бы 50.0). COMPILE_OK.
- Повторный прогон budget_nav/budget_combat (N=7, warmup=2); med==median(raw[2:]) сверено 4/4:
  map.read med=186.242 (min 165.429, max 253.268), холодный 249.037.
  Nav.feed med=0.063 (min 0.06, max 0.09), холодный 26.565.
  read_state med=1.016 (min 0.924, max 1.322), холодный 1.389.
  read_zones med=30.441 (min 28.464, max 36.761), холодный 36.539.
- Сумма тёплых медиан ~217.8 мс (decide ~0.007 — старый одиночный замер, не переснят).
- Числа отличаются от прогона 1 (200.6 мс) — среда плавает (§1); вывод устойчив в обоих:
  200.6 и 217.8 >> 55 мс (тик BITE). Двухскоростная схема подтверждена повторно.
- Прогон 1 остаётся историческим замером; его ручные цифры верны для того момента.

## nav_contract v2 — проверка закрыта (долг)
- py_compile (python3): NAV_SYNTAX_OK. Прогон в Margaret-1/venv: errors=[], missing_base=[].
- HARNESS=MH-NAV-CONTRACT v2 (отчёт перезаписан, не старый v1).
- feed: med=0.069 min=0.063 max=0.139 мс (n=5, warmup=2), state=moving.
- map_frame.player_present=False — ожидаемо, долг фикстуры big_full.png без стрелки.
- Методология: map.read в v2 меряется ВМЕСТЕ с Image.open (I/O внутри таймера) ->
  цифры выше, чем у budget_nav (чистый map.read). Выравнивание — отдельный долг.
- Долг «v2 закоммичен, но не проверялся» ЗАКРЫТ. Отчёт nav_contract.json обновлён.

## Наблюдение: EXPECTED боя 8/10 (долг [AC])
> ОПРОВЕРГНУТО ред.35: дефект был в проводке [MH], не в [AC]. См. секцию «Снятие диагноза castbar» ниже.
- Харнесс [MH] дал 8/10 на каноне [AC].
- Причина: на кадрах cast_02.png и cast_03.png state.read_state возвращает castbar_active=None.
- Policy [AC] корректно выбирает fight (т.к. combat=True, enemy=True, danger=None).
- Это дефект детектора каст-бара [AC] (или качества кадров), а не логики арбитра или харнесса.
- Кадры game_red_zones (retreat) и game_combat (fight) отработали верно.

## CANDS swap: приоритет новому имени (адаптация к rename)
- В обоих контрактах (nav, combat) старое имя шло первым, что нарушало §28.1.
- Исправлено: Odysseus-1 и Achilles-1 теперь первые в списке CANDS (4 комбинации folder×package).
- Регрессия (old ≡ new): nav errors=[], combat verdicts_ok=8/10 (ровно как до правки). ИСТОРИЧЕСКАЯ строка: верна на момент записи, текущее — 10/10 после fa6a4b6.
- Отчёт nav_contract.json успешно перепрогнан и снова зелёный (долг красного отчёта закрыт).

## Гигиена витрины + гейт 4 комбинаций CANDS
- Причина регресса: .gitignore жил ТОЛЬКО в зеркале; rsync --delete снёс его -> 3 .bak снова в индексе (78425e4).
- Правило: файл, живущий только в зеркале, умирает при каждом rsync --delete из локалки.
- Лечение: .gitignore (*.bak*) создан в ЛОКАЛКЕ Marshall-1/; git rm --cached x3; коммит 90e5ed2 (1 вставка / 255 удалений).
- Страж усилен: считает ВСЕ строки D (объявлено ровно 3), а не только .py; git check-ignore = 3 (функция, не маркер).
- Гейт порядка 4 комбо (синтетика, isdir подменён в памяти): ORDER4_OK 4 4 odysseus achilles.
- Mid-flight: MID_NAV_OK Margaret-1/odysseus; MID_COMBAT_OK Mars-1/achilles; старый 2-комбо список -> (None,None).
- Негатив жёсткий, тест различает old/new. Отчёты не тронуты: md5 трёх json ДО == ПОСЛЕ.
- Изоляция: приехал 7433be1 [AC] rotation v1; tree-hash Marshall-1 b87d87b8... ДО ff == ПОСЛЕ ff при РАЗНЫХ базах.
- Опровергнуто: "sed [OD] тронул 8 файлов Marshall-1" — в 6200232..2e332bb только 3 моих [MH] коммита; 8 = мои же файлы.
- Граница: из 4 комбинаций прогоняны 2 сценария на модуль; новая-папка/старый-пакет и старая/старый — только структурно.

## Снятие диагноза castbar + проводка харнесса (ред.35)
- СНЯТ диагноз «дефект детектора каст-бара [AC]», записанный выше и опубликованный в adcda7f. Он НЕВЕРЕН.
- Встречный замер [AC]: tools/contract_mh.py -> CONTRACT OK 10/10, cb=True на cast_02/03.
- Ключа castbar_active в read_state НЕТ вообще; сигнал живёт в cast.read_castbar()[castbar_present].
- Мой харнесс звал decide(st, zn) БЕЗ castbar (строка 72) -> policy законно отвечал fight. Дефект МОЙ.
- Починка: маркер MH-COMBAT-CASTBAR-WIRING v1; грузится pkg.cast; cb под таймером m3; decide(..., castbar=cb) под m4.
- В отчёт добавлены row[castbar_present] и row[danger] (= red_zones_present), прямой индекс, не .get().
- Гейт: verdicts_ok 10/10 (было 8/10), errors=[], 4 ключа ms_total, cb/danger не None ни на одном кадре.
- Изменились ровно 2 кадра: cast_02/03 fight -> dodge/castbar. Остальные 8 вердиктов прежние (old==new).
- game_lowhp: danger=True, но reason=hp_critical_20 — приоритет hp<0.20 выше red_zones, порядок верный.
- ms_total за 10 кадров (СУММА, один проход, НЕ медиана): read_state 25.362, read_zones 422.611, read_castbar 521.43, decide 0.061.
- На кадр: 2.536 / 42.261 / 52.143 / 0.0061 мс; итого ~96.9 мс против тика BITE 53-55 мс.
- read_castbar — САМАЯ дорогая перцепция (~52 мс ≈ тик). Место ей в медленной полосе, не в тике BITE.
- read_state/read_zones выросли против прошлого прогона (10.916/316.401); патчу не приписываю, нужна медиана.
- Старый отчёт 8/10 сохранён: reports/combat_contract.json.bak_8of10 (под *.bak*, в репо не едет).
- Граница: строка harness осталась MH-COMBAT-CONTRACT v1 (маркер отдельный) — долг; ms_total не медиана.

## 4 комбинации folder×package + регрессия (защита от mid-flight rename)
- В обоих контрактах (nav, combat) CANDS расширен до 4 комбинаций:
  nav: Odysseus-1/odysseus, Margaret-1/odysseus, Odysseus-1/margaret, Margaret-1/margaret.
  combat: Achilles-1/achilles, Mars-1/achilles, Achilles-1/mars, Mars-1/mars.
- Приоритет новому имени сохранён (первая комбинация).
- Регрессия (old ≡ new): nav errors=[], combat verdicts_ok=8/10. ПОМЕТКА: УСТАРЕЛО после fa6a4b6 — стало 10/10.
- Патч нейтрален, харнесс защищён от переходных состояний при rename соседей.

## Выравнивание таймера + README (методологический долг закрыт)
- Image.open вынесен из таймера: map_fn() теперь меряет только mapmod.read(im).
- Замер: map_frame.ms_median=185.728 (min 183.583, max 191.231); n=5, warmup=2 -> медиана по 3 тёплым (ms_raw 5 значений).
- Сравнение с budget_nav (186.242): совпадают в пределах среды (<0.3%).
- Методологический долг "цифры несравнимы" (§28.4) закрыт: теперь один и тот же предмет.
- README переписан: актуальные имена, 4 комбинации, статус задач 1-5.

## Прототип гейта слияния (Задача 4) — офлайн-доказательство
- Написан `tools/gate_merge_prototype.py`: юнит-прогон В ОДНОМ процессе, системный python3, не в venv модуля. Subprocess-изоляции НЕТ (grep -c subprocess = 0).
- 7 позитивных кейсов (молчащие nav/combat, явные False, неполные данные) -> все дали O2/fish.
- 1 негативный кейс (hp < 0.20) -> дал AC/retreat (NOT fish).
- Итог: GATE_MERGE_PROTOTYPE_OK, ok=8 bad=0.
- Доказано: при отсутствии сигналов от [OD] и [AC] арбитр корректно передаёт управление [O2] (рыбалка).

## Журнал: снятие ложной подписи прототипа + находки арбитра (ред.36)
MH-FACTS-RETRACT-SUBPROCESS v1
- СНЯТА подпись «subprocess-изоляция, без numpy» у прототипа: grep -c subprocess в tools/gate_merge_prototype.py = 0.
- Факт: юнит-прогон шёл В ОДНОМ процессе, системным python3, не в venv модуля. Изоляции не было — подпись не совпала с проверкой.
- Задача 4 НЕ закрыта: §28.8 требует subprocess по venv + реплей канона 10079 тиков + пустой diff. Сделан только юнит-срез 8/8.
- Строка регрессии в секции «4 комбинации» помечена как устаревшая: после fa6a4b6 — 10/10.
- Атрибуция по numstat: патч Image.open опубликован в 262b7df (contracts/nav_contract.py 2/1), не в 82bfb8f (там FACTS + README).
- Подпись 262b7df «4 combos + regression green» не описывает свою главную правку. Приёмка по name-status, не по сообщению.
- Таймер: ms_median 185.728 = медиана по 3 тёплым (n=5, warmup=2, ms_raw 5 значений); подпись «5 прогонов» была неточной.
- Находка 1 (МОЙ контракт): arbiter.py:30 читает hp_player, а [AC] STATE_KEYS обещает hp_player_pct. Ключ не обещан: исчезнет -> .get даст 1.0, строка hp<0.20 молча не сработает.
- Находка 2: arbiter.py:26 читает castbar_active/danger, докстринг :4 пишет castbar/danger; [AC] отдаёт castbar_present/red_zones_present. Явного маппинга нет нигде.
- Находка 3: на касте арбитр отдаёт retreat, [AC] policy отдаёт dodge. Словарь действий расходится — нужен явный маппинг на день X.
- Риск дня X: сырой выход [AC] в арбитр -> строка №1 таблицы не сработает. Гейт обязан содержать кейс «моб кастует -> AC», иначе он вакуумно-зелёный.
- Наблюдение [КАНДИДАТ]: hp 0.20-0.30 при combat+enemy -> O2/fish (зазор между строками 2 и 3 таблицы §28.5). Код соответствует канону; решение через [META], молча не правлю.
- Граница: находки 1-3 — в моём контракте, не дефект [AC] (встречный замер CONTRACT OK 10/10). Нормализатор ключей — отдельный шаг, канон-тест 8/8 не ломать.
## Строка 2б: зазор hp 0.20-0.30 при бое → AC retreat (ред.38)
- Дыра безопасности: при combat+enemy и hp 0.20-0.30 арбитр отдавал O2/fish.
- Бот рыбачил с 25% HP под атакой моба. 8/8 проходило, т.к. кейса на зазор не было.
- Решение META (ред.38, §31.5): строка 2б между строками 2 и 3 таблицы.
- Патч: новая ветка в arbiter.py + кейс hp_gap в test_arbiter.py + обновление ожидания в прототипе.
- Гейт: test_arbiter 9/9 (было 8/8), prototype 8/8, old≡new на 8 старых кейсах.
- reason=hp_gap_20_30_combat — новый, явный; [AC] мапит по (action, reason).
- md5 arbiter.py ИЗМЕНИЛСЯ (осознанно); md5 test_normalize.py НЕ изменился.
## Строка 2б: зазор hp 0.20-0.30 при бое → AC retreat (ред.38)
- Дыра безопасности: при combat+enemy и hp 0.20-0.30 арбитр отдавал O2/fish.
- Бот рыбачил с 25% HP под атакой моба. 8/8 проходило, т.к. кейса на зазор не было.
- Решение META (ред.38, §31.5): строка 2б между строками 2 и 3 таблицы.
- Патч: новая ветка в arbiter.py + кейс hp_gap в test_arbiter.py + обновление ожидания в прототипе.
- Гейт: test_arbiter 9/9 (было 8/8), prototype 8/8, old≡new на 8 старых кейсах.
- reason=hp_gap_20_30_combat — новый, явный; [AC] мапит по (action, reason).
- md5 arbiter.py ИЗМЕНИЛСЯ (осознанно); md5 test_normalize.py НЕ изменился.
