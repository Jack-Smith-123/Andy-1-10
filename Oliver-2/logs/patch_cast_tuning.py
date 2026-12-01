def patch_cast():
                p = "ui/tabs_bot/cast.py"
                L = open(p, encoding="utf-8").read().splitlines()
                if any("CAST-TUNING v11" in l for l in L):
                                print("вкладка уже пропатчена — пропускаю")
                                return
                hits = [i for i, l in enumerate(L) if l.strip() == "paint()"]
                assert len(hits) == 1, ("якорь paint()", len(hits))
                i = hits[0]
                b = L[i][:len(L[i]) - len(L[i].lstrip())]
                b4 = b + " " * 4
                b8 = b4 + " " * 4
                N = [
                                b + "# CAST-TUNING v11",
                                b + 'ttk.Label(parent, text="ЗАБРОС: УДЕРЖАНИЕ И ДЖИТТЕР", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))',
                                b + 'ttk.Label(parent, style="Dim.TLabel", justify="left", text="Дальность заброса = время удержания ЛКМ. Джиттер = разброс точки клика вокруг дома.").pack(anchor="w", padx=8)',
                                b + 'cy = cfg.setdefault("cycle", {})',
                                b + "def cscale(title, key, lo, hi, default):",
                                b4 + 'lab = ttk.Label(parent, style="Dim.TLabel", text="%s: %d" % (title, int(cy.get(key, default))))',
                                b4 + 'lab.pack(anchor="w", padx=8, pady=(4, 0))',
                                b4 + "def on(v):",
                                b8 + "cy[key] = int(float(v))",
                                b8 + 'lab.configure(text="%s: %d" % (title, cy[key]))',
                                b8 + "app.save_soon()",
                                b4 + 's = tk.Scale(parent, from_=lo, to=hi, orient="horizontal", showvalue=False, command=on, length=250)',
                                b4 + "s.set(int(cy.get(key, default)))",
                                b4 + 's.pack(anchor="w", padx=8)',
                                b + 'cscale("удержание мин, мс", "cast_hold_min_ms", 100, 900, 350)',
                                b + 'cscale("удержание макс, мс", "cast_hold_max_ms", 150, 1200, 550)',
                                b + 'cscale("джиттер точки, px", "cast_jitter_px", 0, 30, 8)',
                ]
                L[i + 1:i + 1] = N
                open(p, "w", encoding="utf-8").write(chr(10).join(L) + chr(10))
                print("CAST-TUNING v11: три ползунка на вкладке ЗАБРОС")

def patch_cycle():
                p = "tools/cycle_live.py"
                s = open(p, encoding="utf-8").read()
                if "CAST-JITTER v17" in s:
                                print("цикл уже пропатчен — пропускаю")
                                return
                a = "pt = home  # NO-MOVE v4"
                assert s.count(a) == 1, ("якорь pt=home", s.count(a))
                s = s.replace(a, "pt = hum.cast_point(home) if hum.cast_jitter_px > 0 else home  # CAST-JITTER v17", 1)
                s = s.replace("OLIVER-CYCLE-LIVE v16", "OLIVER-CYCLE-LIVE v17", 1)
                s = s.replace("цикл-живой v16", "цикл-живой v17", 1)
                open(p, "w", encoding="utf-8").write(s)
                print("CAST-JITTER v17: джиттер реально смещает точку заброса")

patch_cast()
patch_cycle()
