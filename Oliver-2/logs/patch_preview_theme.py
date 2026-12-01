p = "ui/preview.py"
s = open(p, encoding="utf-8").read()
assert "PREVIEW-THEME v12" not in s, "уже пропатчено"
a = "from ui.image import to_tk"
assert s.count(a) == 1, "якорь 1"; s = s.replace(a, a + "\nfrom ui.tokens import P  # PREVIEW-THEME v12", 1)
a = "ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))"
assert s.count(a) == 1, "якорь 2"
F = "\n".join([
'',
'',
'def _sync_theme(cfg):  # PREVIEW-THEME v12',
'    pv = cfg.get("preview") or {}',
'    C.update({"bg": P.get("bg", "#14171a"), "surf": P.get("surf", "#1d2126"),',
'              "over": P.get("line", "#2a3038"), "line": P.get("line", "#2a3038"),',
'              "ink": P.get("ink", "#e8e8e8"), "dim": P.get("muted", "#8a8f98"),',
'              "accent": P.get("accent", "#8fc9a9"), "deep": P.get("deep", "#0e1116"),',
'              "ok": P.get("sage", "#8fc9a9"), "warn": P.get("sand", "#d9b26a"),',
'              "bad": P.get("clay", "#d9825f"),',
'              "bob": pv.get("cast_box_color", "#ff4040"),',
'              "zone": pv.get("zone_color", "#8fc9a9"),',
'              "track": pv.get("det_roi", "#5aa0d6"),',
'              "ray": pv.get("ray_color", "#ffd24a"),',
'              "mini": pv.get("mini_color", "#7ee787"),',
'              "cast": pv.get("cast_color", "#ff5ce1"),',
'              "info": pv.get("cursor_color", "#4fc3f7")})',
''])
s = s.replace(a, a + F, 1)
a = "        self.cfg = app.cfg"
assert s.count(a) == 1, "якорь 3"; s = s.replace(a, a + "\n        _sync_theme(app.cfg)  # PREVIEW-THEME v12", 1)
a = "        self.minsize(900, 560)"
assert s.count(a) == 1, "якорь 4"; s = s.replace(a, "        self.minsize(420, 300)  # PREVIEW-THEME v12", 1)
a = '        head.pack(fill="x")\n        tk.Label(head, text="ЗРЕНИЕ БОТА", bg=C["surf"], fg=C["ink"],'
assert s.count(a) == 1, "якорь 5"
H = "\n".join([
'        head.pack(fill="x")',
'        self.panel = bool((self.cfg.get("preview") or {}).get("panel", False))  # PREVIEW-PANEL v12',
'        self.b_detail = tk.Button(head, text="ПОДРОБНО", command=self._toggle_panel,',
'                                  bg=C["over"], fg=C["dim"], relief="flat", bd=0,',
'                                  highlightthickness=0, padx=12, pady=6, cursor="hand2",',
'                                  font=("DejaVu Sans", 9, "bold"))',
'        self.b_detail.pack(side="left", padx=(10, 6), pady=8)',
'        tk.Label(head, text="ЗРЕНИЕ БОТА", bg=C["surf"], fg=C["ink"],'])
s = s.replace(a, H, 1)
a = '        rail = tk.Frame(body, bg=C["surf"], width=274)\n        rail.pack(side="right", fill="y", padx=(0, 8), pady=8)\n        rail.pack_propagate(False)'
assert s.count(a) == 1, "якорь 6"
R = "\n".join([
'        self.body = body  # PREVIEW-PANEL v12',
'        rail = tk.Frame(body, bg=C["surf"], width=268)',
'        self.rail = rail',
'        if self.panel:',
'            rail.pack(side="right", fill="y", padx=(0, 8), pady=8)',
'        rail.pack_propagate(False)'])
s = s.replace(a, R, 1)
a = "        self._rail(inner)"
assert s.count(a) == 1, "якорь 7"; s = s.replace(a, a + "\n        self._paint_detail()  # PREVIEW-PANEL v12", 1)
a = '        b = tk.Button(p, text=text, command=cmd, bg=C["over"], fg=col, activebackground=col,\n                      activeforeground=C["bg"], relief="flat", bd=0, highlightthickness=0,\n                      font=("DejaVu Sans", 9, "bold"), pady=6, cursor="hand2")'
assert s.count(a) == 1, "якорь 8"
B = "\n".join([
'        b = tk.Button(p, text=text, command=cmd, bg=C["over"], fg=C["dim"],',
'                      activebackground=C["line"], activeforeground=C["ink"],',
'                      relief="flat", bd=0, highlightthickness=0,',
'                      font=("DejaVu Sans", 9), pady=6, cursor="hand2")',
'        b.bind("<Enter>", lambda e, w=b: w.configure(bg=C["line"], fg=C["ink"]))',
'        b.bind("<Leave>", lambda e, w=b: w.configure(bg=C["over"], fg=C["dim"]))'])
s = s.replace(a, B, 1)
a = '            b.configure(bg=col if on else C["over"], fg=C["bg"] if on else C["dim"],\n                        activebackground=col, activeforeground=C["bg"])'
assert s.count(a) == 1, "якорь 9"
S = "\n".join([
'            b.configure(bg=C.get("accent", col) if on else C["over"],',
'                        fg=C.get("deep", "#0e1116") if on else C["dim"],',
'                        activebackground=C.get("accent", col),',
'                        activeforeground=C.get("deep", "#0e1116"))'])
s = s.replace(a, S, 1)
a = "    def show(self, item, loop):"
assert s.count(a) == 1, "якорь 10"
M = "\n".join([
'    def _paint_detail(self):  # PREVIEW-PANEL v12',
'        self.b_detail.configure(text=("ПОДРОБНО ✓" if self.panel else "ПОДРОБНО"),',
'                                bg=C.get("accent", C["over"]) if self.panel else C["over"],',
'                                fg=C.get("deep", C["ink"]) if self.panel else C["dim"])',
'',
'    def _toggle_panel(self):  # PREVIEW-PANEL v12',
'        self.panel = not self.panel',
'        self.cfg.setdefault("preview", {})["panel"] = bool(self.panel)',
'        try:',
'            self.app.save_soon()',
'        except Exception:',
'            pass',
'        if self.panel:',
'            self.rail.pack(side="right", fill="y", padx=(0, 8), pady=8)',
'        else:',
'            self.rail.pack_forget()',
'        self._paint_detail()',
'        self._rerender()',
'',
''])
s = s.replace(a, M + a, 1)
open(p, "w", encoding="utf-8").write(s)
print("✅ PREVIEW-THEME v12 + PREVIEW-PANEL v12")
