import csv, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).absolute().parent; sys.path[:0] = [str(H), str(H.parent / "external_replay_20261220")]
import numpy as np, replay_common as rc, mp
CON = [("full-compressed", f"Q2_{x}", f"Q3_{x}") for x in ("ideal_delta", "postUA_0p1", "postUA_0p5")] + [(f"UA-{b}", f"Q3_postUA_{l}", f"Q3_{k}_{l}") for l in ("0p1", "0p5") for b, k in (("raw", "raw_noise"), ("mean", "postmean"))] + [("ideal-fixed", "Q2_ideal_delta", "Q2_fixed")]
rates, cons, pool = [], [], []
for i in rc.CELLS:
    z = dict(np.load(H / "runs" / f"{i}.npz")); case, rep = i[11].upper(), int(i[-1]); P = [k[:-9] for k in z if k.endswith("__failure")]; pool.append(dict(case=case, replicate=rep, **{k: 100 * float(z[k].mean()) for k in ("pool_nine", "pool_mp", "pool_both")}))
    for s in mp.SENS:
        E = {}
        for p in P:
            S, N = z[f"{p}__{s}__supply"], z[f"{p}__{s}__need"]; sh = S < N - 1e-6; F = z[p + "__failure"].astype(bool); V = z[p + "__row_violated"].astype(bool); unk = ~np.isfinite(z[p + "__margin"]); cp = V[:, 1] | unk[:, 1]
            other = np.delete(V | unk, 1, 1).any(1); assert np.array_equal(other | cp, F); E[p] = dict(SAVED=F, ADD=F | sh, SWAP=other | sh); r = S / N; m = lambda x: 100 * float(np.mean(x))
            rates.append(dict(case=case, replicate=rep, setting=s, rule=p, short_pct=m(sh), short_given_cp_met_pct=m(sh[~cp]), cp_failed_pct=m(cp), cp_met_mp_met=m(~cp & ~sh), cp_met_mp_short=m(~cp & sh), cp_failed_mp_met=m(cp & ~sh), cp_failed_mp_short=m(cp & sh),
                saved_failure=m(F), add_failure=m(F | sh), swap_failure=m(other | sh), ratio_p5=float(np.quantile(r, .05)), ratio_p50=float(np.median(r)), ratio_p95=float(np.quantile(r, .95)), mean_supply_g=float(S.mean()), mean_need_g=float(N.mean()), mean_shortage_when_short_g=float((N - S)[sh].mean()) if sh.any() else 0.,
                rdp_p5=float(np.quantile(z[p + "__S0__rdp_pct"], .05)), rdp_p50=float(np.median(z[p + "__S0__rdp_pct"])), rdp_p95=float(np.quantile(z[p + "__S0__rdp_pct"], .95)), rdp_below10=m(z[p + "__S0__rdp_pct"] < 10), rdp_above12=m(z[p + "__S0__rdp_pct"] > 12)))
        for n, a, b in CON:
            for ev in ("SAVED", "ADD", "SWAP"):
                x = E[a][ev].astype(float) - E[b][ev]; cons.append(dict(case=case, replicate=rep, setting=s, event=ev, contrast=n, rule=a, comparator=b, diff_pp=100 * x.mean(), se_pp=100 * x.std(ddof=1) / len(x) ** .5))
(H / "results").mkdir(exist_ok=True)
def save(n, R):
    with open(H / "results" / n, "w", newline="") as f: w = csv.DictWriter(f, R[0].keys()); w.writeheader(); w.writerows(R)
rg = lambda v, d=2: f"{min(v):.{d}f}-{max(v):.{d}f}"; read = []
for c in "AC":
    for p in P:
        L = [x for x in rates if (x["case"], x["rule"], x["setting"]) == (c, p, "S0")]; print(c, f"{p:16s}", " ".join(f"{k}={rg([x[k] for x in L], 3 if 'ratio' in k else 2)}" for k in ("short_pct", "short_given_cp_met_pct", "cp_failed_pct", "cp_failed_mp_met", "saved_failure", "add_failure", "swap_failure", "ratio_p5", "ratio_p50", "ratio_p95", "rdp_p50", "rdp_above12", "mean_need_g", "mean_supply_g")))
for s in mp.SENS:
    v = [x["short_given_cp_met_pct"] for x in rates if x["setting"] == s]; r = "conservative" if max(v) <= 5 else "lenient" if min(v) > 5 else "mixed"; print("CP vs MP", s, rg(v), r, "| short overall", rg([x["short_pct"] for x in rates if x["setting"] == s])); read.append(dict(setting=s, event="", case="", contrast="CP target v. MP", rule="", comparator="", min=min(v), max=max(v), reading=r))
for n, a, b in CON:
    for s in mp.SENS:
        for ev in ("SAVED", "ADD", "SWAP"):
            for c in "AC":
                v = [x for x in cons if (x["case"], x["setting"], x["event"], x["rule"], x["comparator"]) == (c, s, ev, a, b)]; t = [x["diff_pp"] / x["se_pp"] if x["se_pp"] else 0 for x in v]; d = [x["diff_pp"] for x in v]
                read.append(dict(setting=s, event=ev, case=c, contrast=n, rule=a, comparator=b, min=min(d), max=max(d), reading="preserved" if max(t) <= -2 else "reversed" if min(t) >= 2 else "not resolved"))
    R = {(x["setting"], x["event"], x["case"]): x for x in read if (x["rule"], x["comparator"]) == (a, b)}; core = [R[s, e, c]["reading"] for s in ("S0", "EFF64", "EFF74", "MIC90", "MIC110") for e in ("ADD", "SWAP") for c in "AC"]
    print(f"{a} - {b}", "ROBUST" if set(core) == {"preserved"} else "not robust", " ".join(f"{c}/{e}/{s}:{R[s, e, c]['min']:.2f}..{R[s, e, c]['max']:.2f}[{R[s, e, c]['reading'][0]}]" for c in "AC" for e, s in (("SAVED", "S0"), ("ADD", "S0"), ("SWAP", "S0"), ("ADD", "EFF64"), ("SWAP", "EFF64"), ("ADD", "EFF74"), ("SWAP", "EFF74"))))
for x in pool: print({k: round(v, 2) if isinstance(v, float) else v for k, v in x.items()})
for n, R in (("rates.csv", rates), ("contrasts.csv", cons), ("readings.csv", read), ("pool.csv", pool)): save(n, R)
