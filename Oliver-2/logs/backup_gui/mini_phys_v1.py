"""OLIVER-MINI-PHYS v1: калиброванный физ-сим мини по ПОЛНЫМ логам (сухой).
Модель [ГИП]: ускорение hold/release + левые рывки рыбы, зона статична.
Валидация baseline против реальных off-статов, сетка сдвиг x упреждение."""
import glob
import json
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from brain.mini_ctrl import MiniCtrl

def q(a, p):
                s = sorted(a)
                return s[min(len(s) - 1, int(len(s) * p))] if s else 0.0

def mean(a):
                return sum(a) / len(a) if a else 0.0

def load():
                G = {"caught": [], "lost": []}
                dts = []
                for f in sorted(glob.glob("logs/mini/*.jsonl")):
                                rows = [json.loads(l) for l in open(f) if l.strip()]
                                pr = [r["prog"] for r in rows if r.get("prog") is not None]
                                if len(rows) < 50 or not pr:
                                                continue
                                G["caught" if max(pr) >= 0.90 else "lost"].append(rows)
                                dts += [r["dt"] for r in rows if r.get("dt")]
                return G, (q(dts, 0.5) or 35.0)

def measure(rows):
                d = dict(vh=[], vr=[], oL=[], oR=[], pin=[], pout=[], offs=[])
                for i in range(1, len(rows)):
                                a, b = rows[i - 1], rows[i]
                                dt = b.get("dt")
                                if not dt:
                                                continue
                                if a.get("off") is not None and b.get("off") is not None:
                                                vv = abs((b["off"] - a["off"]) / (dt / 1000.0))
                                                if b.get("cmd") == "hold":
                                                                d["vh"].append(vv)
                                                elif b.get("cmd") == "release":
                                                                d["vr"].append(vv)
                                if a.get("prog") is not None and b.get("prog") is not None:
                                                dp = (b["prog"] - a["prog"]) / (dt / 1000.0)
                                                d["pin" if b.get("inside") else "pout"].append(dp)
                for i in range(1, len(rows)):
                                c0, c1, o0 = rows[i - 1].get("cmd"), rows[i].get("cmd"), rows[i].get("off")
                                if c0 == c1 or o0 is None or c1 not in ("hold", "release"):
                                                continue
                                t0 = rows[i].get("t") or 0.0
                                seq = [r["off"] for r in rows[i:] if r.get("off") is not None and (r.get("t") or 0.0) - t0 <= 1500]
                                if not seq:
                                                continue
                                if c1 == "hold":
                                                d["oL"].append(o0 - min(seq))
                                else:
                                                d["oR"].append(max(seq) - o0)
                d["offs"] = [r["off"] for r in rows if r.get("off") is not None]
                return d

def params(D, tug):
                br = q(D["oL"], 0.5) or 0.6
                ov = q(D["oR"], 0.5) or 0.35
                vL = q(D["vr"], 0.9) or 1.5
                vR = q(D["vh"], 0.9) or 1.5
                return dict(A_H=vL * vL / (2 * br), A_R=vR * vR / (2 * ov),
                                                                VMAX=2.0 * max(vL, vR), tug=tug,
                                                                P_IN=max(0.02, mean(D["pin"])), P_OUT=max(0.02, -mean(D["pout"])))

def episode(P, seed, shift, la, dt_ms):
                rng = random.Random(seed)
                ctrl = MiniCtrl(dict(band=0.35, lookahead_ms=la, hold_dir=1))
                dt = dt_ms / 1000.0
                x = 0.0; v = 0.0; prog = 0.16; t = 0.0
                ntug = rng.uniform(1.5, 3.5)
                n = out = left = 0
                offs = []
                while t < 45.0:
                                m = dict(zone=(-1.0, 1.0), zw=2.0, marker=dict(x=x, y=0.0, n=40, w=8),
                                                                    inside=(-1.0 <= x <= 1.0), off=x - shift, prog=prog)
                                ctrl.feed(t * 1000.0, m)
                                a = P["A_H"] if ctrl.cmd == "hold" else -P["A_R"]
                                v = max(-P["VMAX"], min(P["VMAX"], v + a * dt))
                                if t >= ntug:
                                                v -= rng.uniform(0.4, 1.2) * P["tug"]
                                                ntug = t + rng.uniform(1.5, 3.5)
                                x += v * dt
                                ins = -1.0 <= x <= 1.0
                                prog = max(0.0, min(1.0, prog + (P["P_IN"] if ins else -P["P_OUT"]) * dt))
                                n += 1; out += (not ins); left += (x < 0.0); offs.append(x)
                                if prog >= 0.95:
                                                return dict(win=1, t=t, out=out / n, left=left / n, med=q(offs, 0.5), mn=min(offs))
                                t += dt
                return dict(win=0, t=45.0, out=out / n, left=left / n, med=q(offs, 0.5), mn=min(offs))

def main():
                G, dt = load()
                print("dt median %.0f ms | caught %d | lost %d" % (dt, len(G["caught"]), len(G["lost"])))
                if not G["caught"] or not G["lost"]:
                                print("мало логов для калибровки")
                                return
                Ps = {}
                for name, tug in (("caught", 1.0), ("lost", 1.6)):
                                D = dict(vh=[], vr=[], oL=[], oR=[], pin=[], pout=[], offs=[])
                                for rows in G[name]:
                                                d = measure(rows)
                                                for k in D:
                                                                D[k] += d[k]
                                P = params(D, tug)
                                Ps[name] = (P, D)
                                print("%s: A_H %.2f A_R %.2f VMAX %.1f P_IN %.3f P_OUT %.3f tug %.1f" % (name, P["A_H"], P["A_R"], P["VMAX"], P["P_IN"], P["P_OUT"], tug))
                print("=== ВАЛИДАЦИЯ baseline (shift 0, la 120): сим vs реальные логи ===")
                for name in ("caught", "lost"):
                                P, D = Ps[name]
                                rs = [episode(P, 500 + i, 0.0, 120, dt) for i in range(40)]
                                so = sorted(D["offs"])
                                print("%s РЕАЛ: med %+.2f left %.0f%% out %.0f%% min %.2f" % (name, q(so, 0.5), 100.0 * sum(1 for x in so if x < 0) / len(so), 100.0 * sum(1 for x in so if abs(x) > 1) / len(so), so[0]))
                                print("%s СИМ : med %+.2f left %.0f%% out %.0f%% min %.2f | win %.0f%%" % (name, mean([r["med"] for r in rs]), 100 * mean([r["left"] for r in rs]), 100 * mean([r["out"] for r in rs]), min(r["mn"] for r in rs), 100 * mean([r["win"] for r in rs])))
                print("=== СЕТКА: win% / вне-зоны% (N=20 на клетку) ===")
                for name in ("caught", "lost"):
                                P, D = Ps[name]
                                print("--- %s ---" % name)
                                print("shift|la " + " ".join("%8d" % la for la in (120, 300, 450, 600, 800)))
                                for shift in (0.0, 0.15, 0.30, 0.45, 0.60):
                                                cells = []
                                                for la in (120, 300, 450, 600, 800):
                                                                rs = [episode(P, 1000 + i, shift, la, dt) for i in range(20)]
                                                                cells.append("%3.0f/%3.0f" % (100 * mean([r["win"] for r in rs]), 100 * mean([r["out"] for r in rs])))
                                                print("  %+.2f   " % shift + " ".join("%8s" % c for c in cells))
                print("MINI-PHYS_OK")

if __name__ == "__main__":
                main()
