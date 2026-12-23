"""Post hoc: farm-3 influence on the scale share, farm classes, rows violated and mean ration by setting. Read-only on runs."""
import csv, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).absolute().parent; ER = H.parent / "external_replay_20261220"; sys.path.insert(0, str(ER))
import numpy as np
R = list(csv.DictReader(open(H / "results/farms.csv"))); M = list(csv.DictReader(open(H / "results/rations.csv")))
P = ("Q2_postUA_0p1", "Q2_postUA_0p5"); f = float; out = []
print("share all / without farm 3, by replicate; R_S, R_H without farm 3; classes without farm 3")
for c in "AC":
    for p in P:
        for r in "012":
            v = [x for x in R if (x["case"], x["rule"], x["replicate"]) == (c, p, r)]
            g = lambda L, a, b: sum(f(x["F_" + a]) - f(x["F_" + b]) for x in L); w = [x for x in v if x["farm"] != "3"]
            d = dict(case=c, rule=p, replicate=r, share_all=g(v, "T-short", "T") / g(v, "H", "T"), share_without3=g(w, "T-short", "T") / g(w, "H", "T"), R_S_without3=g(w, "T-short", "D") / g(w, "T", "D"), R_H_without3=g(w, "H", "D") / g(w, "T", "D"), sum_H_minus_S_without3_pp=g(w, "H", "T-short"), farm3_H_minus_S_pp=g([x for x in v if x["farm"] == "3"], "H", "T-short"))
            out.append(d); print(c, p[-3:], r, " ".join(f"{k}={x:.3f}" for k, x in list(d.items())[3:]))
import collections
print("loc classes excl. farm 3", collections.Counter((x["farm"], x["cls_loc"]) for x in R if x["rule"] in P and x["cls_loc"] != "tie"), "scale classes", collections.Counter((x["farm"] == "3", x["cls_scale"]) for x in R if x["rule"] in P))
with open(H / "results/influence_farm3.csv", "w", newline="") as fh: o = csv.DictWriter(fh, out[0].keys()); o.writeheader(); o.writerows(out)
rows = ["NEL", "CP", "Ca", "P", "T1", "T2", "T3", "T4", "T5"]; S = ("D", "T", "T-short", "H-frozen", "H")
for c in "AC":
    for fm in "319":
        for s in S:
            v = [x for x in M if (x["case"], x["rule"], x["farm"], x["setting"]) == (c, P[1], fm, s)]
            print(c, "farm", fm, s, " ".join(f"{n}={np.mean([f(x[f'viol_{j}_pct']) for x in v]):.2f}" for j, n in enumerate(rows)))
import replay_common as rc
c = rc.load_cell("dev_case_v3a__SD-H0__C0__trainr0"); print(c.ingredients); print("frozen DM sd", np.round(c.dm_sd, 4), "mean", np.round(c.dm_mean, 3))
for s in ("T", "H-frozen", "T-short", "H"):
    d = (H / "runs" if s == "T-short" else ER / "formal") / c.identity / f"{s}_arm1_f3w2d1.npz"
    for p in P:
        q = c.q[np.load(d)[p + "__action"]]; print(s, p[-3:], "kg", np.round(q.mean(0), 2), "DM sd kg", np.round(np.sqrt(((q * c.dm_sd) ** 2).sum(1)).mean(), 2))
