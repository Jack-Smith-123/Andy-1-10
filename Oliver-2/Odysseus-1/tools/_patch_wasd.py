import shutil, py_compile, time
P = "tools/mapbench.py"
s = open(P, encoding="utf-8").read()
if "WASDController" in s:
    print("ALREADY_PATCHED"); raise SystemExit(0)
assert "# MARGARET-MAPBENCH v7 HOLD" in s, "ne v7 HOLD - STOP"
B = P + ".bak.wasd_" + time.strftime("%Y%m%d_%H%M%S")
shutil.copyfile(P, B)
print("BACKUP", B)

# 1) Импорт WASDController
old1 = "from act.keys import Keys"
assert s.count(old1) == 1, "ANCHOR import keys n=%d" % s.count(old1)
s = s.replace(old1, old1 + "\nfrom odysseus.wasd import WASDController")

# 2) Флаг --wasd
old2 = 'KEYS_FLAG = "--keys" in sys.argv'
assert s.count(old2) == 1, "ANCHOR KEYS_FLAG n=%d" % s.count(old2)
s = s.replace(old2, old2 + '\nWASD_FLAG = "--wasd" in sys.argv')

# 3) Создание контроллера в worker()
old3 = "    nvo = nav.Nav(dict(grid=g, N=N, rmax=RMAX, path_len=LOOK, arrive_cells=ARR, max_px=MAXPX, A=Aeff.tolist()))"
assert s.count(old3) == 1, "ANCHOR nav.Nav n=%d" % s.count(old3)
s = s.replace(old3, old3 + """
    if WASD_FLAG:
        keys = Keys()
        controller = WASDController()
        target_uv = None
        wasd_done = False
        last_decision = {"t": -1e9, "key": None}
""")

# 4) WASD-логика в цикле тика (перед rows.append(rec))
old4 = "            rows.append(rec)"
assert s.count(old4) == 1, "ANCHOR rows.append n=%d" % s.count(old4)
wasd_block = """            if WASD_FLAG and rec.get("uv") and not wasd_done:
                current = rec["uv"]
                tn = time.monotonic() * 1000
                if target_uv is None:
                    # цель = 8 клеток на север от старта
                    target_uv = [current[0], current[1] - 0.031]
                    ev.append(dict(t=rec["t"], k="wasd_target", uv=target_uv))
                if tn - last_decision["t"] >= 2500:
                    res = controller.decide(current, target_uv, arrive_uv=0.010)
                    if res:
                        kc, name = res
                        def press_key(kc, name):
                            keys.press(kc, 2000)
                            ev.append(dict(t=round((time.monotonic() - T0) * 1000), k="wasd_attempt", key=name, keycode=kc))
                        threading.Thread(target=press_key, args=(kc, name), daemon=True).start()
                        last_decision["t"] = tn
                        last_decision["key"] = name
                    else:
                        wasd_done = True
                        ev.append(dict(t=rec["t"], k="wasd_arrived"))
"""
s = s.replace(old4, wasd_block + old4)

# 5) Обновить маркер
s = s.replace("# MARGARET-MAPBENCH v7 HOLD", "# MARGARET-MAPBENCH v8 WASD", 1)

open(P, "w", encoding="utf-8").write(s)
py_compile.compile(P, doraise=True)
print("COMPILE_OK")

t = open(P, encoding="utf-8").read()
assert "from odysseus.wasd import WASDController" in t
assert "WASD_FLAG" in t
assert "controller.decide" in t
assert "wasd_attempt" in t
assert "# MARGARET-MAPBENCH v8 WASD" in t
print("MARKERS_OK")
print("=== PATCH_WASD_DONE ===")
