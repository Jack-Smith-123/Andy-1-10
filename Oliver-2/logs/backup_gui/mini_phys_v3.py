"""OLIVER-MINI-PHYS v3: лаг-модель с сопротивлением (v -> терминал за tau).
tau решается ИЗ замеренных тормозного пути и выбега; рывки из глубины вылазок.
human-in-loop эпизод исключён из физики, но участвует в цене прогресса."""
import glob
import json
import math
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from brain.mini_ctrl import MiniCtrl

HUMAN = "20261202_031911.jsonl"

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

def merge(ds):
                D = dict(vh=[], vr=[], oL=[], oR=[], tL=[], offs=[], ex=[], time=0.0)
                B = {"inR": [], "inL": [], "outL": [], "outR": []}
                for d in ds:
                                for k in ("vh", "vr", "oL", "oR", "tL", "offs", "ex"):
                                                D[k] += d[k]
                                D["time"] += d["time"]
                                for k in B:
                                                B[k] += d["B"][k]
                D["B"] = B
                return D

def fit(D):
                v1 = q(D["vh"], 0.9) or 1.5
                v0 = q(D["vr"], 0.9) or 1.5
                br = q(D["oL"], 0.5) or 0.6
                ov = q(D["oR"], 0.5) or 0.35
                vH = 1.3 * v1
                vR = 1.3 * v0
                kL = v0 - vH * math.log(1.0 + v0 / vH)
                kR = v1 - vR * math.log(1.0 + v1 / vR)
                tH = br / max(1e-6, kL)
                tR = ov / max(1e-6, kR)
                norm = abs(q(D["tL"], 0.5)) + br
                dep = q([-e[2] for e in D["ex"]], 0.5) or norm
                extra = max(0.03, dep - norm)
                lo, hi = 0.01, 12.0
                for _ in range(60):
                                mid = (lo + hi) / 2.0
                                if tH * (mid - vH * math.log(1.0 + mid / vH)) < extra:
                                                lo = mid
                                else:
                                                hi = mid
                return dict(vH=vH, vR=vR, tH=tH, tR=tR, u=(lo + hi) / 2.0,
                                                                tint=max(1.0, D["time"] / max(1, len(D["ex"]))), norm=norm, dep=dep,
                                                                rR=mean(D["B"]["inR"]), rL=mean(D["B"]["inL"]), rO=mean(D["B"]["outL"]))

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
                                hold = ctrl.cmd == "hold"
                                tgt = P["vH"] if hold else -P["vR"]
                                tau = P["tH"] if hold else P["tR"]
                                v += (tgt - v) * min(1.0, dt / tau)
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
                return dict(win=1 if prog >= 0.95 else 0, out=out / n, left=left / n, inR=inR / n,
                                                                med=q(offs, 0.5), exn=len(ex), exdep=q([-e[2] for e in ex], 0.5))

def main():
                G = {"caught": [], "lost": []}
                GP = {"caught": [], "lost": []}
                dts = []
                for f in sorted(glob.glob("logs/mini/*.jsonl")):
                                rows = [json.loads(l) for l in open(f) if l.strip()]
                                pr = [r["prog"] for r in rows if r.get("prog") is not None]
                                if len(rows) < 50 or not pr:
                                                continue
                                g = "caught" if max(pr) >= 0.90 else "lost"
                                s = stats(rows)
                                G[g].append(s)
                                if os.path.basename(f) != HUMAN:
                                                GP[g].append(s)
                                dts += [r["dt"] for r in rows if r.get("dt")]
                dt = q(dts, 0.5) or 35.0
                print("dt %.0f ms | caught %d | lost %d | физика без human-in-loop: %d/%d" % (dt, len(G["caught"]), len(G["lost"]), len(GP["caught"]), len(GP["lost"])))
                Ps = {}
                for name in ("caught", "lost"):
                                Dg = merge(G[name])
                                Dp = merge(GP[name])
                                P = fit(Dp)
                                P["rR"] = mean(Dg["B"]["inR"])
                                P["rL"] = mean(Dg["B"]["inL"])
                                P["rO"] = mean(Dg["B"]["outL"])
                                Ps[name] = (P, Dg, Dp)
                                print("%s: vH %.2f vR %.2f tauH %.2f tauR %.2f | tug %.2f / %.1f с | rR %+.4f rL %+.4f rO %+.4f" % (name, P["vH"], P["vR"], P["tH"], P["tR"], P["u"], P["tint"], P["rR"], P["rL"], P["rO"]))
                print("=== ВАЛИДАЦИЯ baseline (shift 0, la 120) ===")
                ok = True
                for name in ("caught", "lost"):
                                P, Dg, Dp = Ps[name]
                                rs = [episode(P, 500 + i, 0.0, 120, dt) for i in range(40)]
                                so = sorted(Dp["offs"]); n = len(so)
                                ro = 100.0 * sum(1 for x in so if abs(x) > 1) / n
                                rm = q(so, 0.5)
                                rl = 100.0 * sum(1 for x in so if x < 0) / n
                                so_ = 100 * mean([r["out"] for r in rs])
                                sm = mean([r["med"] for r in rs])
                                sl = 100 * mean([r["left"] for r in rs])
                                sd = mean([r["exdep"] for r in rs])
                                print("%s РЕАЛ: med %+.2f left %.0f%% out %.0f%% | выл/эп %.1f глуб %.2f" % (name, rm, rl, ro, len(Dp["ex"]) / max(1, len(GP[name])), P["dep"]))
                                print("%s СИМ : med %+.2f left %.0f%% out %.0f%% | выл/эп %.1f глуб %.2f | win %.0f%%" % (name, sm, sl, so_, mean([r["exn"] for r in rs]), sd, 100 * mean([r["win"] for r in rs])))
                                good = abs(so_ - ro) <= 8.0 and abs(sm - rm) <= 0.20 and abs(sd - P["dep"]) <= 0.35
                                print("   вердикт: %s" % ("СОШЛОСЬ" if good else "НЕ СОШЛОСЬ"))
                                ok = ok and good
                if not ok:
                                print("ВАЛИДАЦИЯ НЕ ПРОШЛА — сетку не печатаю, калибрую дальше")
                                print("MINI-PHYS_V3_HOLD")
                                return
                print("=== СЕТКА win% / out% (N=20) ===")
                for name in ("caught", "lost"):
                                P = Ps[name][0]
                                print("--- %s ---" % name)
                                print("shift|la " + " ".join("%8d" % la for la in (120, 300, 450, 600, 800)))
                                for shift in (0.0, 0.15, 0.30, 0.45, 0.60):
                                                cells = []
                                                for la in (120, 300, 450, 600, 800):
                                                                rs = [episode(P, 1000 + i, shift, la, dt) for i in range(20)]
                                                                cells.append("%3.0f/%3.0f" % (100 * mean([r["win"] for r in rs]), 100 * mean([r["out"] for r in rs])))
                                                print("  %+.2f   " % shift + " ".join("%8s" % c for c in cells))
                print("MINI-PHYS_V3_OK")

if __name__ == "__main__":
                main()
