p = "ui/main_window.py"
L = open(p, encoding="utf-8").read().splitlines()
if any("WIN-PLACE v1" in l for l in L):
                print("уже пропатчено — пропускаю")
                raise SystemExit(0)

def find(txt):
                hits = [i for i, l in enumerate(L) if l.strip() == txt]
                assert len(hits) == 1, (txt, len(hits))
                return hits[0]

def ind(i):
                s = L[i]
                return s[:len(s) - len(s.lstrip())]

def add(i, texts):
                b = ind(i)
                L[i + 1:i + 1] = [b + t for t in texts]

def pre(i, texts):
                b = ind(i)
                L[i:i] = [b + t for t in texts]

add(find("from ui.tokens import P"), ["from app import winplace  # WIN-PLACE v1"])
add(find("self.preview = Preview(self)"), ['winplace.place(self.preview, self.cfg, "preview")  # WIN-PLACE v1', "self.save_soon()"])
add(find("self.logs = Logs(self); self.logs.feed(self.backlog)"), ['winplace.place(self.logs, self.cfg, "logs")  # WIN-PLACE v1', "self.save_soon()"])
add(find("self.settings = Settings(self)"), ['winplace.place(self.settings, self.cfg, "settings")  # WIN-PLACE v1', "self.save_soon()"])
add(find('d = int(ac.get("delay_s", 5)) if bool(ac.get("delay_on", True)) else 0'), ["self._place_all()  # WIN-PLACE v1"])
pre(find("self.after(120, self.tick)"), ["self._place_all()  # WIN-PLACE v1"])

i = find("def _auto_begin(self):  # AUTO-DELAY v7")
b = ind(i)
b4 = b + " " * 4
b8 = b4 + " " * 4
M = [
                b + "def _place_all(self):  # WIN-PLACE v1",
                b4 + 'for w, name in ((self, "main"), (self.preview, "preview"), (self.logs, "logs"), (self.settings, "settings")):',
                b8 + "if w is None:",
                b8 + " " * 4 + "continue",
                b8 + "try:",
                b8 + " " * 4 + "winplace.place(w, self.cfg, name)",
                b8 + "except Exception:",
                b8 + " " * 4 + "pass",
                b4 + "self.save_soon()",
                "",
]
L[i:i] = M
open(p, "w", encoding="utf-8").write(chr(10).join(L) + chr(10))
print("WIN-PLACE v1 применён")
