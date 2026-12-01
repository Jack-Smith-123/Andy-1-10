"""OLIVER-MINI-PHYS v2: калибровка по корзинам роста + реальные вылазки.
[ЗАМЕР] рост inR/inL/outL; [ОПРОВЕРГНУТО] быстрый откат вне зоны и штраф off<0.
Рывки из замера; у lost вылазку даёт сам тормозной путь."""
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

def stats(rows):
                d = dict(vh=[], vr=[], oL=[], oR=[], tL=[], offs=[], ex=[], time=0.0)
                B = {"inR": [], "inL": [], "outL": [], "outR": []}
                for i in range(1, len(rows)):
                                a, b = rows[i - 1], rows[i]
                                dt = b.get("dt")
                                if not dt:
                                                continue
                                d["time"] += dt / 1000.0
                                if a.get("off") is not None and b.get("off") is not None:
                                                vv = abs((b["off"] - a["off"]) / (dt / 1000.0))
                                                if b.get("cmd") == "hold":
                                                                d["vh"].append(vv)
                                                elif b.get("cmd") == "release":
                                                                d["vr"].append(vv)
                                if a.get("prog") is not None and b.get("prog") is not None and b.get("off") is not None:
                                                o = b["off"]
                                                k = "outL" if o < -1.0 else ("outR" if o > 1.0 else ("inL" if o < 0.0 else "inR"))
                                                B[k].append((b["prog"] - a["prog"]) / (dt / 1000.0))
                for i in range(1, len(rows)):
                                c0, c1, o0 = rows[i - 1].get("cmd"), rows[i].get("cmd"), rows[i].get("off")
                                if c0 == c1 or o0 is None or c1 not in ("hold", "release"):
                                                continue
                                t0 = rows[i].get("t") or 0.0
                                seq = [r["off"] for r in rows[i:] if r.get("off") is not None and (r.get("t") or 0.0) - t0 <= 1500]
                                if not seq:
                                                continue
                                if c1 == "hold":
                                                d["tL"].append(o0)
                                                d["oL"].append(o0 - min(seq))
                                else:
                                                d["oR"].append(max(seq) - o0)
                d["offs"] = [r["off"] for r in rows if r.get("off") is not None]
                cur = None
                for r in rows:
                                o = r.get("off"); t = r.get("t") or 0.0
                                if o is not None and o < -1.0:
                                                if cur is None:
                                                                cur = [t, t, o]
                                                else:
                                                                cur[1] = t; cur[2] = min(cur[2], o)
                                elif cur:
                                                d["ex"].append(cur); cur = None
                if cur:
                                d["ex"].append(cur)
                d["B"] = B
                return d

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

def params(D):
                br = q(D["oL"], 0.5) or 0.6
                ov = q(D["oR"], 0.5) or 0.35
                vL = q(D["vr"], 0.9) or 1.5
                vR = q(D["vh"], 0.9) or 1.5
                A_H = vL * vL / (2 * br)
                A_R = vR * vR / (2 * ov)
                norm = abs(q(D["tL"], 0.5)) + br
                dep = q([-e[2] for e in D["ex"]], 0.5) or norm
                u = (2 * A_H * max(0.05, dep - norm)) ** 0.5
                tint = max(1.0, D["time"] / max(1, len(D["ex"])))
                return dict(A_H=A_H, A_R=A_R, VMAX=2 * max(vL, vR), u=u, tint=tint,
                                                                rR=mean(D["B"]["inR"]), rL=mean(D["B"]["inL"]), rO=mean(D["B"]["outL"]),
                                                                norm=norm, dep=dep)

def episode(P, seed, shift, la, dt_ms):
                rng = random.Random(seed)
                ctrl = MiniCtrl(dict(band=0.35, lookahead_ms=la, hold_dir=1))
                dt = dt_ms / 1000.0
                x = 0.0; v = 0.0; prog = 0.16; t = 0.0
                ntug = rng.uniform(0.5, 1.5) * P["tint"]
                n = out = left = inR = 0
                offs = []; ex = []; cur = None
                while t < 45.0:
                                m = dict(zone=(-1.0, 1.0), zw=2.0, marker=dict(x=x, y=0.0, n=40, w=8),
                                                                    inside=(-1.0 <= x <= 1.0), off=x - shift, prog=prog)
                                ctrl.feed(t * 1000.0, m)
                                a = P["A_H"] if ctrl.cmd == "hold" else -P["A_R"]
                                v = max(-P["VMAX"], min(P["VMAX"], v + a * dt))
                                if t >= ntug:
                                                v -= P["u"] * rng.uniform(0.7, 1.3)
                                                ntug = t + P["tint"] * rng.uniform(0.7, 1.3)
                                x += v * dt
                                rate = P["rR"] if 0.0 <= x <= 1.0 else (P["rL"] if -1.0 <= x < 0.0 else P["rO"])
                                prog = max(0.0, min(1.0, prog + rate * dt))
                                n += 1; out += (abs(x) > 1.0); left += (x < 0.0); inR += (x >= 0.0)
                                offs.append(x)
                                if x < -1.0:
                                                if cur is None:
                                                                cur = [t, t, x]
                                                else:
                                                                cur[1] = t; cur[2] = min(cur[2], x)
                                elif cur:
                                                ex.append(cur); cur = None
                                if prog >= 0.95:
                                                break
                                t += dt
                if cur:
                                ex.append(cur)
                return dict(win=1 if prog >= 0.95 else 0, t=t, out=out / n, left=left / n, inR=inR / n,
                                                                med=q(offs, 0.5), mn=min(offs), exn=len(ex),
                                                                exdep=q([-e[2] for e in ex], 0.5), exdur=q([(e[1] - e[0]) * 1000 for e in ex], 0.5))

def main():
                G, dt = load()
                print("dt %.0f ms | caught %d | lost %d" % (dt, len(G["caught"]), len(G["lost"])))
                Ps = {}
                for name in ("caught", "lost"):
                                D = dict(vh=[], vr=[], oL=[], oR=[], tL=[], offs=[], ex=[], time=0.0)
                                B = {"inR": [], "inL": [], "outL": [], "outR": []}
                                for rows in G[name]:
                                                s = stats(rows)
                                                for k in ("vh", "vr", "oL", "oR", "tL", "offs", "ex"):
                                                                D[k] += s[k]
                                                D["time"] += s["time"]
                                                for k in B:
                                                                B[k] += s["B"][k]
                                D["B"] = B
                                P = params(D)
                                Ps[name] = (P, D)
                                print("%s: A_H %.2f A_R %.2f rR %+.4f rL %+.4f rO %+.4f | tug u %.2f / %.1f с | norm %.2f dep %.2f" % (name, P["A_H"], P["A_R"], P["rR"], P["rL"], P["rO"], P["u"], P["tint"], P["norm"], P["dep"]))
                print("=== ВАЛИДАЦИЯ baseline (shift 0, la 120) ===")
                for name in ("caught", "lost"):
                                P, D = Ps[name]
                                rs = [episode(P, 500 + i, 0.0, 120, dt) for i in range(40)]
                                so = sorted(D["offs"]); n = len(so)
                                print("%s РЕАЛ: med %+.2f left %.0f%% out %.0f%% inR %.0f%% | выл/эп %.1f глуб %.2f длит %.0f мс" % (name, q(so, 0.5), 100.0 * sum(1 for x in so if x < 0) / n, 100.0 * sum(1 for x in so if abs(x) > 1) / n, 100.0 * len(D["B"]["inR"]) / n, len(D["ex"]) / len(G[name]), P["dep"], q([(e[1] - e[0]) for e in D["ex"]], 0.5)))
                                print("%s СИМ : med %+.2f left %.0f%% out %.0f%% inR %.0f%% | выл/эп %.1f глуб %.2f длит %.0f мс | win %.0f%%" % (name, mean([r["med"] for r in rs]), 100 * mean([r["left"] for r in rs]), 100 * mean([r["out"] for r in rs]), 100 * mean([r["inR"] for r in rs]), mean([r["exn"] for r in rs]), mean([r["exdep"] for r in rs]), mean([r["exdur"] for r in rs]), 100 * mean([r["win"] for r in rs])))
                print("=== СЕТКА win% / out% (N=20) ===")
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
                print("MINI-PHYS_V2_OK")

if __name__ == "__main__":
                main()
