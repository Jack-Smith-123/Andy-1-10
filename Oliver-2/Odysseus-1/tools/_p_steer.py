import shutil, py_compile, time

P = "tools/mapbench.py"
s = open(P, encoding="utf-8").read()

if "steer_worker" in s:
    print("ALREADY_V9"); raise SystemExit(0)

assert "# MARGARET-MAPBENCH v8 WASD SAFE" in s, "MARKER ne v8 WASD SAFE - STOP"

B = P + ".bak.steer_" + time.strftime("%Y%m%d_%H%M%S")
shutil.copyfile(P, B)
print("BACKUP", B)

# 1) Add random import
old_imp = "import os, sys, json, time, math, threading, queue"
assert s.count(old_imp) == 1
s = s.replace(old_imp, old_imp + ", random")

# 2) Update marker
s = s.replace("# MARGARET-MAPBENCH v8 WASD SAFE", "# MARGARET-MAPBENCH v9 STEER", 1)

# 3) Inject steer_worker before def worker():
a4 = " " * 4
a8 = " " * 8
a12 = " " * 12
a16 = " " * 16

worker_func = [
"def steer_worker(keys_obj, steer_queue, stop_event, ev_list, T0_val):",
a4 + "held = set()",
a4 + "while not stop_event.is_set():",
a8 + "try:",
a12 + "item = steer_queue.get(timeout=0.1)",
a8 + "except queue.Empty:",
a12 + "continue",
a8 + "if item is None: break",
a8 + "kcs, name = item",
a8 + "desired = set(kcs)",
a8 + "if desired == held: continue",
a8 + "to_press = desired - held",
a8 + "to_release = held - desired",
a8 + "if not (desired & held) and held:",
a12 + "for kc in held:",
a16 + "keys_obj.up(kc)",
a16 + "ev_list.append(dict(t=round((time.monotonic() - T0_val)*1000), k=\"wasd_up\", d=kc))",
a12 + "held.clear()",
a12 + "time.sleep(random.uniform(0.04, 0.09))",
a8 + "for kc in to_press:",
a12 + "keys_obj.down(kc)",
a12 + "ev_list.append(dict(t=round((time.monotonic() - T0_val)*1000), k=\"wasd_down\", d=kc))",
a12 + "if len(to_press) > 1:",
a16 + "time.sleep(random.uniform(0.02, 0.06))",
a8 + "for kc in to_release:",
a12 + "keys_obj.up(kc)",
a12 + "ev_list.append(dict(t=round((time.monotonic() - T0_val)*1000), k=\"wasd_up\", d=kc))",
a8 + "held = desired",
a8 + "if name == \"arrived\":",
a12 + "ev_list.append(dict(t=round((time.monotonic() - T0_val)*1000), k=\"wasd_arrived\"))",
a12 + "for kc in list(held):",
a16 + "keys_obj.up(kc)",
a16 + "ev_list.append(dict(t=round((time.monotonic() - T0_val)*1000), k=\"wasd_up\", d=kc))",
a12 + "held.clear()",
a12 + "break",
"",
"def worker():"
]
old_worker = "def worker():"
assert s.count(old_worker) == 1
s = s.replace(old_worker, "\n".join(worker_func))

# 4) Update init block
old_init = [
"    if WASD_FLAG:",
"        keys = Keys()",
"        controller = WASDController()",
"        target_uv = None",
"        wasd_done = False",
"        last_decision = {\"t\": -1e9, \"key\": None}"
]
new_init = old_init + [
"        steer_q = queue.Queue()",
"        threading.Thread(target=steer_worker, args=(keys, steer_q, STOP, ev, T0), daemon=True).start()"
]
old_init_str = "\n".join(old_init)
new_init_str = "\n".join(new_init)
assert s.count(old_init_str) == 1, "INIT block not found"
s = s.replace(old_init_str, new_init_str)

# 5) Update loop block
old_loop = [
"            if WASD_FLAG and rec.get(\"uv\") and not wasd_done:",
"                current = rec[\"uv\"]",
"                tn = time.monotonic() * 1000",
"                if target_uv is None:",
"                    # цель = 8 клеток на север от старта",
"                    target_uv = [current[0], current[1] - 0.031]",
"                    ev.append(dict(t=rec[\"t\"], k=\"wasd_target\", uv=target_uv))",
"                if tn - last_decision[\"t\"] >= 2500:",
"                    res = controller.decide(current, target_uv, arrive_uv=0.010)",
"                    if res:",
"                        kc, name = res",
"                        def press_key(kc, name):",
"                            if STOP.is_set():",
"                                return",
"                            try:",
"                                keys.press(kc, 2000)",
"                                ev.append(dict(t=round((time.monotonic() - T0) * 1000), k=\"wasd_attempt\", key=name, keycode=kc))",
"                            except Exception as e:",
"                                ev.append(dict(t=round((time.monotonic() - T0) * 1000), k=\"wasd_error\", err=str(e)[:60]))",
"                        threading.Thread(target=press_key, args=(kc, name), daemon=True).start()",
"                        last_decision[\"t\"] = tn",
"                        last_decision[\"key\"] = name",
"                    else:",
"                        wasd_done = True",
"                        ev.append(dict(t=rec[\"t\"], k=\"wasd_arrived\"))"
]
new_loop = [
"            if WASD_FLAG and rec.get(\"uv\") and not wasd_done:",
"                current = rec[\"uv\"]",
"                tn = time.monotonic() * 1000",
"                if target_uv is None:",
"                    # цель = 8 клеток на север от старта",
"                    target_uv = [current[0], current[1] - 0.031]",
"                    ev.append(dict(t=rec[\"t\"], k=\"wasd_target\", uv=target_uv))",
"                if tn - last_decision[\"t\"] >= 2500:",
"                    res = controller.decide8(current, target_uv, arrive_uv=0.010)",
"                    if res:",
"                        kcs, name = res",
"                        steer_q.put((kcs, name))",
"                        ev.append(dict(t=rec[\"t\"], k=\"wasd_attempt\", keys=list(kcs), name=name))",
"                        last_decision[\"t\"] = tn",
"                        last_decision[\"key\"] = name",
"                    else:",
"                        wasd_done = True",
"                        steer_q.put(((), \"arrived\"))"
]
old_loop_str = "\n".join(old_loop)
new_loop_str = "\n".join(new_loop)
assert s.count(old_loop_str) == 1, "LOOP block not found"
s = s.replace(old_loop_str, new_loop_str)

open(P, "w", encoding="utf-8").write(s)
py_compile.compile(P, doraise=True)
print("COMPILE_OK")
t = open(P, encoding="utf-8").read()
assert "steer_worker" in t
assert "decide8" in t
assert "import os, sys, json, time, math, threading, queue, random" in t
assert "# MARGARET-MAPBENCH v9 STEER" in t
print("MARKERS_OK")
print("=== PATCH_STEER_DONE ===")
