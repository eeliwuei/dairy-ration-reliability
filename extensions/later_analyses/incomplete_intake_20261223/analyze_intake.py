import csv, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).absolute().parent; sys.path.insert(0, str(H.parent / "external_replay_20261220"))
import numpy as np
import replay_common as rc
from scipy.stats import beta
SC = ["BASE", "U2", "C5", "U5", "S5r3", "S5all", "U10"]; ROW = ["NEL", "CP", "Ca", "P", "T1", "T2", "T3", "T4", "T5"]
cfg = json.loads(rc.PARENT_PROTOCOL.read_text()); al = cfg["families"]["rates"]["alpha"] / cfg["families"]["rates"]["bound"]
up = lambda k, n: 100 * float(beta.ppf(1 - al, k + 1, n - k)) if k < n else 100.
CON = [("full-compressed", f"Q2_{x}", f"Q3_{x}") for x in ("ideal_delta", "postUA_0p1", "postUA_0p5")] + [(f"UA-{b}", f"Q3_postUA_{l}", f"Q3_{k}_{l}") for l in ("0p1", "0p5") for b, k in (("raw", "raw_noise"), ("mean", "postmean"))] + [("ideal-fixed", "Q2_ideal_delta", "Q2_fixed")]
rates, pairs = [], []
req = None
for i in rc.CELLS:
    c = rc.load_cell(i); case, rep = i[11].upper(), int(i[-1]); ne = c.spec.energy.requirement_mcal_d if hasattr(c.spec.energy, "requirement_mcal_d") else None
    for s in SC:
        z = np.load(H / "runs" / i / f"{s}.npz"); P = [k[:-9] for k in z.files if k.endswith("__failure")]
        for p in P:
            F = z[p + "__failure"]; m = z[p + "__margin"][:, 0].astype(float); d = z[p + "__supplied_dm_kg_d"]; short = np.where(np.isfinite(m), np.maximum(0, -m), np.nan)
            rates.append(dict(case=case, replicate=rep, scenario=s, rule=p, failure_pct=100 * F.mean(), upper_pct=up(int(F.sum()), len(F)), unknown=int(z[p + "__unknown"].sum()), mean_dm_eaten_kg=float(d.mean()), p5_dm_eaten_kg=float(np.quantile(d, .05)), mean_refusal_pct=100 * float(z["refusal"].mean()), mean_NEL_shortage_mcal=float(np.nanmean(short)), **{f"viol_{r}_pct": 100 * float(v) for r, v in zip(ROW, z[p + "__row_violated"].mean(0))}))
        for n, a, b in CON:
            x = z[a + "__failure"].astype(float) - z[b + "__failure"]; pairs.append(dict(case=case, replicate=rep, scenario=s, contrast=n, rule=a, comparator=b, diff_pp=100 * x.mean(), se_pp=100 * x.std(ddof=1) / len(x) ** .5))
(H / "results").mkdir(exist_ok=True)
for n, R in (("rates.csv", rates), ("contrasts.csv", pairs)):
    with open(H / "results" / n, "w", newline="") as f: w = csv.DictWriter(f, R[0].keys()); w.writeheader(); w.writerows(R)
rg = lambda v, d=2: f"{min(v):.{d}f}-{max(v):.{d}f}"
for c in "AC":
    print(f"== {c}: failure % (range over replicates)")
    for p in P:
        print(f"{p:16s}", " ".join(f"{s}:{rg([x['failure_pct'] for x in rates if (x['case'],x['scenario'],x['rule'])==(c,s,p)])}" for s in SC))
    print("DM eaten", " ".join(f"{s}:{np.mean([x['mean_dm_eaten_kg'] for x in rates if (x['case'],x['scenario'])==(c,s)]):.2f}" for s in SC))
    for s in SC:
        v = [x for x in rates if (x["case"], x["scenario"], x["rule"]) == (c, s, "Q2_postUA_0p5")]; print("  rows UA0.5", s, " ".join(f"{r}={np.mean([x[f'viol_{r}_pct'] for x in v]):.2f}" for r in ROW), "upper", rg([x["upper_pct"] for x in v]))
summ = []
for n, a, b in CON:
    for c in "AC":
        L = []
        for s in SC:
            v = [x for x in pairs if (x["case"], x["scenario"], x["rule"], x["comparator"]) == (c, s, a, b)]; t = [x["diff_pp"] / x["se_pp"] if x["se_pp"] else 0 for x in v]
            r = "preserved" if max(t) <= -2 else "reversed" if min(t) >= 2 else "not resolved"; L.append(f"{s}:{rg([x['diff_pp'] for x in v])}[{r[0].upper()}]"); summ.append(dict(case=c, scenario=s, contrast=n, rule=a, comparator=b, min_pp=min(x["diff_pp"] for x in v), max_pp=max(x["diff_pp"] for x in v), reading=r))
        print(c, f"{a} - {b}", " ".join(L))
with open(H / "results/readings.csv", "w", newline="") as f: w = csv.DictWriter(f, summ[0].keys()); w.writeheader(); w.writerows(summ)
