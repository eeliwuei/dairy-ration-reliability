"""Analysis of the exploratory T-short arm (ADDENDUM_scale_only.md) and of the rations each setting selects."""
import csv, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).absolute().parent; ER = HERE.parent / "external_replay_20261220"; sys.path.insert(0, str(ER))
import numpy as np
SET = ("D", "T", "T-short", "H-frozen", "H"); PRIM = ("Q2_postUA_0p1", "Q2_postUA_0p5")
GROUP = {1: "wetter", 3: "wetter", 4: "wetter", 5: "wetter", 7: "wetter", 2: "drier", 6: "drier", 8: "drier", 9: "near"}
sm = lambda v: (float(v.mean()), float(v.std(ddof=1) / np.sqrt(len(v))))
def cls(d, s): return "tie" if s == 0 else "down" if d <= -2 * s else "up" if d >= 2 * s else "tie"
def one(ident):
    import replay_common as rc, run_formal as rf
    c = rc.load_cell(ident); dm, _, _ = rf.farm_days(); days = sorted(k for k in dm if k[1] == 2); farms = range(1, 10)
    path = lambda s, d: (HERE / "runs" if s == "T-short" else ER / "formal") / ident / f"{s}_arm1_f{d[0]}w{d[1]}d{d[2]}.npz"
    V, C, rows, mech = {}, {}, [], []
    case, rep = ident[11].upper(), int(ident[-1]); pd = c.dm_mean
    for s in SET:
        for f in farms:
            acc = {p: [[], [], [], [], [], []] for p in rc.POLICIES}
            for d in [x for x in days if x[0] == f]:
                with np.load(path(s, d)) as z:
                    for p in rc.POLICIES:
                        a = z[p + "__action"]; q = c.q[a]; x = acc[p]
                        x[0].append(z[p + "__failure"].astype(float)); x[1].append(z[p + "__cost"].astype(float))
                        if p in PRIM:
                            x[2].append(q[:, c.corn].mean()); x[3].append((q @ pd - q[:, c.corn] * pd[c.corn] + q[:, c.corn] * dm[d]).mean())
                            x[4].append(z[p + "__row_violated"].mean(0)); x[5].append(len(np.unique(a)))
            for p in rc.POLICIES:
                x = acc[p]; V[s, f, p] = np.mean(x[0], 0); C[s, f, p] = float(np.mean(x[1]))
                if p in PRIM: mech.append(dict(case=case, replicate=rep, rule=p, setting=s, farm=f, corn_silage_kg_asfed=np.mean(x[2]), supplied_dm_kg=np.mean(x[3]), distinct_rations=np.mean(x[5]), mean_cost=C[s, f, p], **{f"viol_{j}_pct": 100 * v for j, v in enumerate(np.mean(x[4], 0))}))
    summ = []
    for p in rc.POLICIES:
        tot = {(a, b): sum(V[a, f, p] - V[b, f, p] for f in farms) for a, b in (("T", "D"), ("H", "D"), ("T-short", "D"), ("H-frozen", "D"), ("H", "T"), ("T-short", "T"), ("H", "T-short"))}
        S = {k: sm(v) for k, v in tot.items()}; r = dict(case=case, replicate=rep, rule=p, primary=p in PRIM, draws=len(V["T", 1, p]))
        for s in SET: r["F_" + s] = 100 * np.mean([V[s, f, p].mean() for f in farms]); r["cost_" + s + "_vs_T"] = np.mean([C[s, f, p] for f in farms]) / np.mean([C["T", f, p] for f in farms])
        r.update(R_H=S["H", "D"][0] / S["T", "D"][0], R_Tshort=S["T-short", "D"][0] / S["T", "D"][0], scale_share=S["T-short", "T"][0] / S["H", "T"][0], loc_pp=100 * S["H", "T-short"][0], loc_se_pp=100 * S["H", "T-short"][1])
        k = dict(down=0, tie=0, up=0); ks = dict(down=0, tie=0, up=0)
        for f in farms:
            l = sm(V["H", f, p] - V["T-short", f, p]); t = sm(V["T-short", f, p] - V["T", f, p]); k[cls(*l)] += 1; ks[cls(*t)] += 1
            rows.append(dict(case=case, replicate=rep, rule=p, farm=f, group=GROUP[f], **{"F_" + s: 100 * V[s, f, p].mean() for s in SET}, H_minus_Tshort_pp=100 * l[0], H_minus_Tshort_se=100 * l[1], cls_loc=cls(*l), Tshort_minus_T_pp=100 * t[0], Tshort_minus_T_se=100 * t[1], cls_scale=cls(*t)))
        r.update(H_vs_Tshort="{down}/{tie}/{up}".format(**k), Tshort_vs_T="{down}/{tie}/{up}".format(**ks)); summ.append(r)
    ids = [next(e for e in c.spec.events if e.event_id == __import__("run_measurement").EVENT).members]
    return summ, rows, mech, list(ids[0]), c.dm_mean[c.corn]
def w(n, R):
    with open(HERE / "results" / n, "w", newline="") as f: o = csv.DictWriter(f, R[0].keys()); o.writeheader(); o.writerows(R)
if __name__ == "__main__":
    import replay_common as rc
    (HERE / "results").mkdir(exist_ok=True)
    with ProcessPoolExecutor(6) as ex: res = list(ex.map(one, rc.CELLS))
    S, R, M = ([x for r in res for x in r[i]] for i in range(3)); w("summary.csv", S); w("farms.csv", R); w("rations.csv", M); print("rows", res[0][3])
    for x in S:
        if x["primary"]: print(x["case"], x["replicate"], x["rule"][-3:], " ".join(f"{s}={x['F_'+s]:.3f}" for s in SET), f"R_H={x['R_H']:.3f} R_S={x['R_Tshort']:.3f} share={x['scale_share']:.3f} loc={x['loc_pp']:.2f}({x['loc_se_pp']:.2f}) H/S {x['H_vs_Tshort']} S/T {x['Tshort_vs_T']} cost S/T={x['cost_T-short_vs_T']:.4f} H/T={x['cost_H_vs_T']:.4f}")
    for c in "AC":
        for p in PRIM:
            u = [x for x in S if x["case"] == c and x["rule"] == p]; big = all(x["scale_share"] >= .8 for x in u); loc = all(x["loc_pp"] <= -2 * x["loc_se_pp"] for x in u); noloc = all(x["loc_pp"] > -2 * x["loc_se_pp"] for x in u)
            print("READING", c, p, "scale dominates, location adds" if big and loc else "scale suffices" if big and noloc else "location necessary" if all(x["scale_share"] < .5 for x in u) else "both contribute / mixed")
            for f in range(1, 10):
                v = [x for x in R if x["case"] == c and x["rule"] == p and x["farm"] == f]; q = lambda k: np.mean([x[k] for x in v]); g = lambda s, k: np.mean([x[k] for x in M if (x["case"], x["rule"], x["farm"], x["setting"]) == (c, p, f, s)])
                print(f, GROUP[f][:3], " ".join(f"{s}={q('F_'+s):.3f}" for s in SET), "loc", "/".join(x["cls_loc"] for x in v), "scale", "/".join(x["cls_scale"] for x in v), "| corn kg", " ".join(f"{g(s,'corn_silage_kg_asfed'):.1f}" for s in SET), "| DM", " ".join(f"{g(s,'supplied_dm_kg'):.2f}" for s in SET))
