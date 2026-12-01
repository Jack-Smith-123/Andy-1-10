p = "ui/settings_window.py"
s = open(p, encoding="utf-8").read()
assert "BOT-SECTIONS v10" not in s, "уже пропатчено"
old = "\n".join([
'        subs = {}  # NESTED-TABS v9',
'        for mod in TABS:',
'            gname = "ПРИЛОЖЕНИЕ" if mod in APP_MODS else "БОТ"',
'            if gname not in subs:',
'                gf = ttk.Frame(nb)',
'                nb.add(gf, text=gname)',
'                subs[gname] = ttk.Notebook(gf)',
'                subs[gname].pack(fill="both", expand=True, padx=2, pady=2)',
'            outer = ttk.Frame(subs[gname])',
'            subs[gname].add(outer, text=getattr(mod, "TITLE", mod.__name__))'])
assert s.count(old) == 1, "якорь NESTED-TABS не найден"
new = "\n".join([
'        subs = {}  # NESTED-TABS v9',
'        fish_nb = None  # BOT-SECTIONS v10',
'        for mod in TABS:',
'            gname = "ПРИЛОЖЕНИЕ" if mod in APP_MODS else "БОТ"',
'            if gname not in subs:',
'                gf = ttk.Frame(nb)',
'                nb.add(gf, text=gname)',
'                subs[gname] = ttk.Notebook(gf)',
'                subs[gname].pack(fill="both", expand=True, padx=2, pady=2)',
'            target = subs[gname]',
'            if gname == "БОТ":  # BOT-SECTIONS v10',
'                if fish_nb is None:',
'                    ff = ttk.Frame(target); target.add(ff, text="Рыбалка")',
'                    fish_nb = ttk.Notebook(ff)',
'                    fish_nb.pack(fill="both", expand=True, padx=2, pady=2)',
'                    mf = ttk.Frame(target); target.add(mf, text="Карта")',
'                    ttk.Label(mf, text="КАРТА — в разработке", style="Head.TLabel").pack(anchor="w", padx=10, pady=(12, 4))',
'                    ttk.Label(mf, text="Точки, маршруты, перемещение.", style="Dim.TLabel").pack(anchor="w", padx=10)',
'                    bf = ttk.Frame(target); target.add(bf, text="Бой")',
'                    ttk.Label(bf, text="БОЙ — в разработке", style="Head.TLabel").pack(anchor="w", padx=10, pady=(12, 4))',
'                    ttk.Label(bf, text="Настройки боя появятся позже.", style="Dim.TLabel").pack(anchor="w", padx=10)',
'                target = fish_nb',
'            outer = ttk.Frame(target)',
'            target.add(outer, text=getattr(mod, "TITLE", mod.__name__))'])
s = s.replace(old, new, 1)
open(p, "w", encoding="utf-8").write(s)
print("✅ БОТ: Рыбалка / Карта / Бой")
