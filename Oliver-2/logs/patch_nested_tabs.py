p = "ui/settings_window.py"
s = open(p, encoding="utf-8").read()
assert "NESTED-TABS v9" not in s, "уже пропатчено"
a = "TABS = (params, capture, ray, cast, act, appearance, colors)"
assert s.count(a) == 1, "якорь TABS"
s = s.replace(a, a + "\nAPP_MODS = (appearance,)  # NESTED-TABS v9", 1)
b = "\n".join([
'        for mod in TABS:',
'            outer = ttk.Frame(nb)',
'            nb.add(outer, text=getattr(mod, "TITLE", mod.__name__))'])
assert s.count(b) == 1, "якорь цикла вкладок"
N = "\n".join([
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
s = s.replace(b, N, 1)
s = s.replace('self.title("Oliver-1 — Настройки")', 'self.title("Oliver-2 — Настройки")', 1)
open(p, "w", encoding="utf-8").write(s)
print("✅ NESTED-TABS v9: БОТ / ПРИЛОЖЕНИЕ, внутри свои вкладки")
