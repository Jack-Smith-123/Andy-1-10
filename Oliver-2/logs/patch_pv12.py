p = "ui/preview.py"
L = open(p, encoding="utf-8").read().splitlines()
if any("PREVIEW-THEME v12" in l for l in L):
                print("уже пропатчено — пропускаю")
                raise SystemExit(0)

def find(txt):
                hits = [i for i, l in enumerate(L) if l.strip() == txt]
                assert len(hits) == 1, (txt, len(hits))
                return hits[0]

def ind(i):
                s = L[i]
                return s[:len(s) - len(s.lstrip())]

def put(i, texts):
                b = ind(i)
                L[i:i + 1] = [b + t for t in texts]

def add(i, texts):
                b = ind(i)
                L[i + 1:i + 1] = [b + t for t in texts]

add(find("from ui.image import to_tk"), ["from ui.tokens import P  # PREVIEW-THEME v12"])

i = find("ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))")
F = ["", "", "def _sync_theme(cfg):  # PREVIEW-THEME v12"]
F += [" " * 4 + t for t in [
                "pv = cfg.get('preview') or {}",
                "C.update({'bg': P.get('bg', '#14171a'), 'surf': P.get('surf', '#1d2126'),",
                "'over': P.get('line', '#2a3038'), 'line': P.get('line', '#2a3038'),",
                "'ink': P.get('ink', '#e8e8e8'), 'dim': P.get('muted', '#8a8f98'),",
                "'accent': P.get('accent', '#8fc9a9'), 'deep': P.get('deep', '#0e1116'),",
                "'ok': P.get('sage', '#8fc9a9'), 'warn': P.get('sand', '#d9b26a'),",
                "'bad': P.get('clay', '#d9825f'),",
                "'bob': pv.get('cast_box_color', '#ff4040'),",
                "'zone': pv.get('zone_color', '#8fc9a9'),",
                "'track': pv.get('det_roi', '#5aa0d6'),",
                "'ray': pv.get('ray_color', '#ffd24a'),",
                "'mini': pv.get('mini_color', '#7ee787'),",
                "'cast': pv.get('cast_color', '#ff5ce1'),",
                "'info': pv.get('cursor_color', '#4fc3f7')})",
]]
L[i + 1:i + 1] = F

add(find("self.cfg = app.cfg"), ["_sync_theme(app.cfg)  # PREVIEW-THEME v12"])
put(find("self.minsize(900, 560)"), ["self.minsize(380, 260)  # PREVIEW-THEME v12"])

add(find('head.pack(fill="x")'), [
                'self.panel = bool((self.cfg.get("preview") or {}).get("panel", False))  # PREVIEW-PANEL v12',
                'self.b_detail = tk.Button(head, text="ПОДРОБНО", command=self._toggle_panel,',
                'bg=C["over"], fg=C["dim"], relief="flat", bd=0,',
                'highlightthickness=0, padx=12, pady=6, cursor="hand2",',
                'font=("DejaVu Sans", 9, "bold"))',
                'self.b_detail.pack(side="left", padx=(10, 6), pady=8)',
])

put(find('rail = tk.Frame(body, bg=C["surf"], width=274)'), ['rail = tk.Frame(body, bg=C["surf"], width=268)'])
add(find('rail = tk.Frame(body, bg=C["surf"], width=268)'), ['self.rail = rail  # PREVIEW-PANEL v12'])
i = find('rail.pack(side="right", fill="y", padx=(0, 8), pady=8)')
b = ind(i)
L[i:i + 1] = [b + 'if self.panel:  # PREVIEW-PANEL v12', b + " " * 4 + 'rail.pack(side="right", fill="y", padx=(0, 8), pady=8)']

add(find("self._rail(inner)"), ["self._paint_detail()  # PREVIEW-PANEL v12"])

put(find('b = tk.Button(p, text=text, command=cmd, bg=C["over"], fg=col, activebackground=col,'), ['b = tk.Button(p, text=text, command=cmd, bg=C["over"], fg=C["dim"],'])
put(find('activeforeground=C["bg"], relief="flat", bd=0, highlightthickness=0,'), ['activebackground=C["line"], activeforeground=C["ink"], relief="flat", bd=0, highlightthickness=0,'])
put(find('font=("DejaVu Sans", 9, "bold"), pady=6, cursor="hand2")'), ['font=("DejaVu Sans", 9), pady=6, cursor="hand2")'])
add(find('b.pack(fill="x", padx=10, pady=3)'), [
                'b.bind("<Enter>", lambda e, w=b: w.configure(bg=C["line"], fg=C["ink"]))',
                'b.bind("<Leave>", lambda e, w=b: w.configure(bg=C["over"], fg=C["dim"]))',
])

put(find('b.configure(bg=col if on else C["over"], fg=C["bg"] if on else C["dim"],'), ['b.configure(bg=C.get("accent", col) if on else C["over"],'])
put(find('activebackground=col, activeforeground=C["bg"])'), ['fg=C.get("deep", "#0e1116") if on else C["dim"],', 'activebackground=C.get("accent", col), activeforeground=C.get("deep", "#0e1116"))'])

i = find("def show(self, item, loop):")
b = ind(i)
b4 = b + " " * 4
b8 = b4 + " " * 4
M = [
                b + "def _paint_detail(self):  # PREVIEW-PANEL v12",
                b4 + 'self.b_detail.configure(text=("ПОДРОБНО ✓" if self.panel else "ПОДРОБНО"),',
                b4 + 'bg=C.get("accent", C["over"]) if self.panel else C["over"],',
                b4 + 'fg=C.get("deep", C["ink"]) if self.panel else C["dim"])',
                "",
                b + "def _toggle_panel(self):  # PREVIEW-PANEL v12",
                b4 + "self.panel = not self.panel",
                b4 + 'self.cfg.setdefault("preview", {})["panel"] = bool(self.panel)',
                b4 + "self.app.save_soon()",
                b4 + "if self.panel:",
                b8 + 'self.rail.pack(side="right", fill="y", padx=(0, 8), pady=8)',
                b4 + "else:",
                b8 + "self.rail.pack_forget()",
                b4 + "self._paint_detail()",
                b4 + "self._rerender()",
                "",
]
L[i:i] = M

s = chr(10).join(L) + chr(10)
s = s.replace("OLIVER-PREVIEW v11", "OLIVER-PREVIEW v12", 1)
open(p, "w", encoding="utf-8").write(s)
print("PREVIEW v12 применён: ПОДРОБНО + тема + масштаб + спокойные кнопки")
