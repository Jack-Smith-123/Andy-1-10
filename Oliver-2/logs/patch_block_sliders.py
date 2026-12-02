p = "ui/tabs_bot/params.py"
s = open(p, encoding="utf-8").read()
NL = chr(10)
assert "BLOCK-SLIDERS v1" not in s, "уже пропатчено"
anchor = '    mscale("упреждение, мс", "mini_lookahead_ms", 60, 800, 120, 10, "%.0f")' + NL
assert s.count(anchor) == 1, "якорь MINI-TUNING"
ins = NL
ins += '    # BLOCK-SLIDERS v1: пауза после тапа WASD + разброс тапа W' + NL
ins += '    _ttk.Label(parent, text="БЛОК: ЗАДЕРЖКИ", style="Head.TLabel").pack(anchor="w", padx=8, pady=(10, 2))' + NL
ins += '    _ttk.Label(parent, style="Dim.TLabel", justify="left", text="Пауза после каждого тапа WASD (чистое время, персонаж не смещается). Разброс W — независимая длина компенсирующего тапа (включать после дома персонажа).").pack(anchor="w", padx=8)' + NL
ins += '    def mscale_pair(title, key, lo, hi, default_lo, default_hi, step, fmt):' + NL
ins += '        cur = cy.get(key, [default_lo, default_hi])' + NL
ins += '        lab = _ttk.Label(parent, style="Dim.TLabel", text=("%s: " + fmt + ".." + fmt) % (title, float(cur[0]), float(cur[1])))' + NL
ins += '        lab.pack(anchor="w", padx=8, pady=(4, 0))' + NL
ins += '        def on_lo(v):' + NL
ins += '            c = cy.get(key, [default_lo, default_hi])' + NL
ins += '            c[0] = min(float(v), c[1])' + NL
ins += '            cy[key] = c' + NL
ins += '            lab.configure(text=("%s: " + fmt + ".." + fmt) % (title, c[0], c[1]))' + NL
ins += '            app.save_soon()' + NL
ins += '        def on_hi(v):' + NL
ins += '            c = cy.get(key, [default_lo, default_hi])' + NL
ins += '            c[1] = max(float(v), c[0])' + NL
ins += '            cy[key] = c' + NL
ins += '            lab.configure(text=("%s: " + fmt + ".." + fmt) % (title, c[0], c[1]))' + NL
ins += '            app.save_soon()' + NL
ins += '        sc_lo = _tk.Scale(parent, from_=lo, to=hi, resolution=step, orient="horizontal", showvalue=False, command=on_lo, length=250)' + NL
ins += '        sc_lo.set(float(cur[0]))' + NL
ins += '        sc_lo.pack(anchor="w", padx=8)' + NL
ins += '        sc_hi = _tk.Scale(parent, from_=lo, to=hi, resolution=step, orient="horizontal", showvalue=False, command=on_hi, length=250)' + NL
ins += '        sc_hi.set(float(cur[1]))' + NL
ins += '        sc_hi.pack(anchor="w", padx=8)' + NL
ins += '    mscale_pair("пауза после тапа, мс", "block_pause_ms", 0, 400, 0, 0, 10, "%.0f")' + NL
ins += '    mscale("разброс тапа W, %", "block_tap_spread", 0.0, 0.50, 0.0, 0.05, "%.2f")' + NL
s = s.replace(anchor, anchor + ins, 1)
open(p, "w", encoding="utf-8").write(s)
print("params.py: BLOCK-SLIDERS v1")
print("PATCH_OK")
