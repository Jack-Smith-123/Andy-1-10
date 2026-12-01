p = "ui/preview.py"
L = open(p, encoding="utf-8").read().splitlines()
if any("PREVIEW-GATE v13" in l for l in L):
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

add(find("from ui.tokens import P  # PREVIEW-THEME v12"), ["from app import winplace  # PREVIEW-GATE v13", "from brain import hunt  # PREVIEW-GATE v13"])
put(find("det=True, ray=True, roi=True, cur=True, lab=True, grid=False)"), ["det=True, ray=True, roi=True, cur=True, lab=True, grid=False, raw=False)"])
add(find('self._toggle(p, "grid", "сетка 64 px", C["track"])'), ['self._toggle(p, "raw", "сырые кандидаты (отладка)", C["warn"])  # PREVIEW-GATE v13'])
put(find("for c in self._cands:"), ['for c in (self._cands if self.view["raw"] else ([self._lock] if self._lock else [])):  # PREVIEW-GATE v13'])
i = find("self._off = off")
b = ind(i)
L[i + 1:i + 1] = [
                b + "self._lock = None  # PREVIEW-GATE v13",
                b + 'if not self.view["raw"]:',
                b + " " * 4 + '_c30 = [c for c in self._cands if not c.get("bite") and (c.get("n") or 0) >= 30]',
                b + " " * 4 + "try:",
                b + " " * 8 + 'self._lock = hunt.pick(_c30, self._geom_v, reg, 0.0, {"out": None, "off": False, "outside": 0}, 1e9)',
                b + " " * 4 + "except Exception:",
                b + " " * 8 + "self._lock = None",
]
put(find("if calm:"), ['if calm and (self.view["raw"] or self._lock):'])
put(find('b = max(calm, key=lambda c: c.get("n") or 0)'), ['b = self._lock if (self._lock and not self.view["raw"]) else max(calm, key=lambda c: c.get("n") or 0)'])
add(find("self._build()"), ['winplace.place(self, self.cfg, "preview")  # PREVIEW-GATE v13'])
add(find('self.cfg.setdefault("preview", {})["panel"] = bool(self.panel)'), ['winplace.place(self, self.cfg, "preview")  # PREVIEW-GATE v13'])
open(p, "w", encoding="utf-8").write(chr(10).join(L) + chr(10))
print("PREVIEW-GATE v13 применён")
