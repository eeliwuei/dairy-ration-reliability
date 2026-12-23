import csv, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).absolute().parent; W = HERE.parent; ER = W / "external_replay_20261220"; PH = W / "external_replay_posthoc_20261223"; sys.path.insert(0, str(ER))
import numpy as np
CON = (("T+load", "T"), ("T+load", "H"), ("Ts+load", "H"), ("Ts+load", "T+load"), ("F+load", "F"), ("F+load", "T+load"), ("F+load", "H"))
SET = ("D", "T", "T-short", "H", "T+load", "Ts+load", "T+daily", "Ts+daily", "F", "F+load", "F+daily")
def se(v): return float(v.std(ddof=1) / np.sqrt(len(v)))
def one(i):
    import replay_common as rc, run_formal as rf
    c = rc.load_cell(i); dm, _, _ = rf.farm_days(); P = rc.POLICIES; R = HERE / "runs" / i; V, C = {}, {}
    price = np.linalg.lstsq(c.q, c.costs, rcond=None)[0]; assert np.allclose(c.q @ price, c.costs, atol=1e-6); L = {int(k): v for k, v in json.loads((R / "DONE.json").read_text())["load_factor"].items()}
    daily = np.load(R / "daily.npz"); fx = int(c.fr["baselines"]["Q2"]); viol = {}
    for f in range(1, 10):
        D = sorted(k for k in dm if k[1] == 2 and k[0] == f); z = {s: [np.load((PH / "runs" if s == "T-short" else ER / "formal") / i / f"{s}_arm1_f{f}w2d{d[2]}.npz") for d in D] for s in ("D", "T", "T-short", "H")}
        l = [np.load(R / f"load_f{f}w2d{d[2]}.npz") for d in D]; pl = [np.load(R / f"plain_f{f}w2d{d[2]}.npz") for d in D]; m = lambda xs, k: np.mean([x[k] for x in xs], 0)
        for p in P:
            for s in z: V[s, f, p] = m(z[s], p + "__failure"); C[s, f, p] = (float(np.mean([x[p + "__cost"].mean() for x in z[s]])),) * 2
            for s, t in (("T+load", "T"), ("Ts+load", "Ts")):
                V[s, f, p] = m(l, f"{t}__{p}__failure"); src = z["T" if t == "T" else "T-short"][0][p + "__action"]; b = float(c.costs[src].mean()); C[s, f, p] = (b, b + float((c.q[src, c.corn] * price[c.corn] * (L[f] - 1)).mean()))
                V[t + "+daily", f, p] = daily[f"{t}__{p}__failure"].astype(float); C[t + "+daily", f, p] = (b, float(np.mean([b + (c.q[src, c.corn] * price[c.corn] * (c.dm_mean[c.corn] / dm[d] - 1)).mean() for d in D])))
                viol[s, f, p] = m(l, f"{t}__{p}__row_violated").mean(0)
            n = len(V["T", f, p]); b = float(c.costs[fx]); g = c.q[fx, c.corn] * price[c.corn]
            V["F", f, p], V["F+load", f, p], V["F+daily", f, p] = m(pl, "F__failure")[:n], m(l, "F__failure")[:n], daily["F__failure"][:n].astype(float)
            C["F", f, p] = (b, b); C["F+load", f, p] = (b, float(b + g * (L[f] - 1))); C["F+daily", f, p] = (b, float(np.mean([b + g * (c.dm_mean[c.corn] / dm[d] - 1) for d in D])))
            viol["T", f, p] = m(z["T"], p + "__row_violated").mean(0); viol["H", f, p] = m(z["H"], p + "__row_violated").mean(0); viol["F+load", f, p] = m(l, "F__row_violated").mean(0)
    A, B, G = [], [], []; k0 = dict(case=i[11].upper(), replicate=int(i[-1]))
    for p in P:
        fs = range(1, 10); ct = np.mean([C["T", f, p][0] for f in fs])
        for s in SET: A.append(dict(k0, rule=p, setting=s, draws=len(V["T", 1, p]), failure_pct=100 * np.mean([V[s, f, p].mean() for f in fs]), failure_without_farm3_pct=100 * np.mean([V[s, f, p].mean() for f in fs if f != 3]), cost_vs_T_dm_priced=np.mean([C[s, f, p][0] for f in fs]) / ct, cost_vs_T_asfed_priced=np.mean([C[s, f, p][1] for f in fs]) / ct))
        for a, b in CON:
            d = {f: V[a, f, p] - V[b, f, p] for f in fs}; t = sum(d.values()) / 9; u = sum(d[f] for f in fs if f != 3) / 8; n = [0, 0, 0]
            for f in fs: x, e = d[f].mean(), se(d[f]); n[0 if e > 0 and x <= -2 * e else 2 if e > 0 and x >= 2 * e else 1] += 1
            B.append(dict(k0, rule=p, contrast=f"{a} - {b}", mean_pp=100 * t.mean(), se_pp=100 * se(t), without_farm3_pp=100 * u.mean(), without_farm3_se_pp=100 * se(u), farms_lower=n[0], farms_tied=n[1], farms_higher=n[2]))
        for f in fs: G.append(dict(k0, rule=p, farm=f, load_factor=L[f], **{s + "_pct": 100 * V[s, f, p].mean() for s in SET}, **{f"NEL_violated_{s}_pct": 100 * viol[s, f, p][0] for s in ("T", "H", "T+load", "Ts+load", "F+load")}))
    return A, B, G
def rd(u, m, s): return "lower" if all(x[m] <= -2 * x[s] and x[s] > 0 for x in u) else "higher" if all(x[m] >= 2 * x[s] and x[s] > 0 for x in u) else "not resolved"
if __name__ == "__main__":
    import replay_common as rc
    with ProcessPoolExecutor(6) as e: X = list(e.map(one, rc.CELLS))
    A, B, G = ([r for x in X for r in x[j]] for j in range(3))
    for r in B: u = [x for x in B if (x["case"], x["rule"], x["contrast"]) == (r["case"], r["rule"], r["contrast"])]; r["reading"] = rd(u, "mean_pp", "se_pp"); r["reading_without_farm3"] = rd(u, "without_farm3_pp", "without_farm3_se_pp")
    for n, x in (("settings", A), ("contrasts", B), ("farms", G)):
        with open(HERE / "results" / f"{n}.csv", "w", newline="") as h: o = csv.DictWriter(h, x[0].keys()); o.writeheader(); o.writerows(x)
    for c in "AC":
        for p in rc.PRIMARY:
            print("==", c, p)
            for s in SET: u = [x for x in A if (x["case"], x["rule"], x["setting"]) == (c, p, s)]; g = lambda k, d=2: "-".join(f"{v:.{d}f}" for v in (min(x[k] for x in u), max(x[k] for x in u))); print(f"  {s:9s} fail {g('failure_pct')} | no farm3 {g('failure_without_farm3_pct')} | cost {g('cost_vs_T_dm_priced',3)} asfed {g('cost_vs_T_asfed_priced',3)}")
            for a, b in CON: u = [x for x in B if (x["case"], x["rule"], x["contrast"]) == (c, p, f"{a} - {b}")]; print(f"  {a} - {b}:", " ".join(f"{x['mean_pp']:.3f}({x['se_pp']:.3f})" for x in u), u[0]["reading"], "| w/o 3:", " ".join(f"{x['without_farm3_pp']:.3f}({x['without_farm3_se_pp']:.3f})" for x in u), u[0]["reading_without_farm3"], "| farms", " ".join(f"{x['farms_lower']}/{x['farms_tied']}/{x['farms_higher']}" for x in u))
    for c in "AC":
        for p in rc.PRIMARY:
            for f in range(1, 10): u = [x for x in G if (x["case"], x["rule"], x["farm"]) == (c, p, f)]; print(c, p[-3:], f, f"L={u[0]['load_factor']:.3f}", " ".join(f"{s}={np.mean([x[s+'_pct'] for x in u]):.2f}" for s in ("D", "T", "T-short", "H", "T+load", "Ts+load", "F", "F+load")))
