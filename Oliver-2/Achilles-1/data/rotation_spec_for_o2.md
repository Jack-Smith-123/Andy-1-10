# СПЕКА вкладки «Бой» — [AC] для [O2]
AC-ROTATION-SPEC v1  05.12

Контракт: ключи один-в-один с `achilles/rotation.py` и `data/rotation_config.json`.
Спеку готовит [AC]; вкладку добавляет [O2] отдельным согласованным шагом.
Пока вкладки нет — параметры правятся в `data/rotation_config.json`,
валидатор `rotation.py` не пускает мусор и печатает конфиг читаемо.

## Секция в config.json: `rotation`

### Глобальные параметры
| ключ | тип | мин | макс | заводской | описание |
|---|---|---|---|---|---|
| enabled | bool | — | — | true | рубильник ротации |
| order | str | — | — | "12346" | порядок скиллов, перестановка "1","2","3","4","6" |
| pre_spam_ms | int | 0 | 1000 | 300 | окно пре-спама, мс |
| spam_step_ms | int | 50 | 1000 | 180 | интервал между спам-прессами, мс |
| tap_ms | int | 30 | 500 | 100 | длительность удержания клавиши, мс |

### Параметры на скилл (ключи "1","2","3","4","6")
| ключ | тип | мин | макс | заводской | описание |
|---|---|---|---|---|---|
| cooldown_ms | int | 0 | 60000 | 2000 | кулдаун скилла, мс |
| cast_ms | int | 0 | cooldown_ms | 0 | время каста, блокирует другие скиллы, мс |
| jitter_ms | int | 0 | cooldown_ms/2 | 150 | джиттер восстановления, мс |

мин/макс — предложенные сетки ползунков [ГИП]; жёсткие правила — ниже.

### Правила валидации (обязательны при записи из вкладки)
1. `order` — перестановка {"1","2","3","4","6"}, без дублей, все ключи есть в `skills`.
2. `skills` — ровно 5 ключей: "1","2","3","4","6".
3. Для каждого скилла: `jitter_ms <= cooldown_ms / 2`.
4. Для каждого скилла: `cast_ms <= cooldown_ms`.
5. `spam_step_ms > 0`, `tap_ms > 0`.
6. Все числа целые >= 0.
При нарушении `load_config` бросает `ValueError("ROTATION CFG BAD: ...")`.

### Боевые кулдауны — заглушки
Заводские 2000/0/150 — заглушки [ГИП], не замер. Реальные КД/касты будут
после скрина панели скиллов (реестр §23 п.10). До этого вкладка показывает
заводские дефолты, пользователь правит вручную в пределах мин/макс.

### Логика ротации (справка, реализована в `rotation_planner.py`)
- Ротация работает только при намерении `fight`; на `dodge`/`retreat` прессов нет.
- Жмём первый готовый скилл из `order`, один пресс за тик.
- Каст: после нажатия персонаж занят `cast_ms`, другие скиллы ждут.
- Пре-спам: начинаем жать чуть раньше готовности (игра игнорирует пресс в КД).

AC-SPEC-OPEN-Q1 05.12 - otkrytye voprosy k [O2] i [META]. Reshit DO vkladki.

Q1. VLADLEC KONFIGA - dva istochnika istiny.
Speka predlagaet sekciju rotation v config.json [O2], a validator
achilles/rotation.py chitaet data/rotation_config.json [AC].
Bez pravila oni razojdutsja na pervoj pravke. Varianty:
A. GUI pishet v svoj config.json, [AC] chitaet ego po kontraktu;
B. GUI pishet pryamo v Achilles-1/data/rotation_config.json - eto zapis
   v chuzhuju zonu, nuzhno javnoe soglasie vladelca papki;
C. odin fajl-istochnik + eksport pri starte, napravlenie zadat javno.
Poka reshenija net: istochnik istiny - data/rotation_config.json [AC].
Vybor za [O2] + [META], ne za [AC] edinolichno.

Q2. SETKI POLZUNKOV - UX-granicy, NE pravila validatora.
spam_step_ms 50..1000 i tap_ms 30..500 - predlozhenie dlja GUI, prognoz.
Validator strogo trebuet tolko > 0; ruchnaja pravka JSON vne setki zakonna.
Orientir: tap myshi 40-90 ms (pasport 9.1), dlja klavishi ne zamereno.
Press koroche 30 ms igra mozhet ne zaregistrirovat - prognoz, ne zamer.

Q3. ZAGLUSHKI. cooldown_ms/cast_ms/jitter_ms = 2000/0/150 - prognoz,
ne zamer. Realnye chisla - po skrinu paneli skillov (reestr 23 p.10/26).
