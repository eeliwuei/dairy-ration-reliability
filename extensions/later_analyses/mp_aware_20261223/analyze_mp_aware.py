import csv, json, sys
import numpy as np, mpscore as M
from scipy.stats import beta
rc, H = M.rc, M.H; cfg = json.loads(rc.PARENT_PROTOCOL.read_text()); al = cfg["families"]["rates"]["alpha"] / cfg["families"]["rates"]["bound"]; up = lambda k, n: 100 * float(beta.ppf(1 - al, k + 1, n - k)) if k < n else 100.
CON = [("full-compressed", f"Q2_{x}", f"Q3_{x}") for x in ("ideal_delta", "postUA_0p1", "postUA_0p5")] + [(f"UA-{b}", f"Q3_postUA_{l}", f"Q3_{k}_{l}") for l in ("0p1", "0p5") for b, k in (("raw", "raw_noise"), ("mean", "postmean"))] + [("ideal-fixed", "Q2_ideal_delta", "refitted_fixed")]
rates, cons, read = [], [], []
for i in rc.CELLS:
    c = rc.load_cell(i); case, rep = i[11].upper(), int(i[-1]); z = np.load(H / "runs" / f"{i}__loss.npz"); n = int(z["n"]); un = lambda k: np.unpackbits(z[k], axis=0, count=n).astype(bool); nine = un("nine"); sel = {}; [sel.update(np.load(f)) for f in sorted((H / "runs").glob(f"{i}__select__*.npz"))]; old = np.load(c.formal_dir / "restricted/test_assignments.npz"); r = np.arange(n)
    for s in M.SET:
        sh = un(f"short_{s}"); bad = nine | sh; E = {}; fl = {p: 100 * bad[:, np.asarray(c.fr["menus"][p], int)].all(1).mean() for p in ("Q2", "Q3")}
        for p in rc.POLICIES + ("refitted_fixed",):
            A = np.full(n, int(z[f"fit_{s}"])) if p == "refitted_fixed" else sel[f"{p}__{s}"]; E[p] = bad[r, A]; u = bad[r, old[p]].mean() * 100 if p != "refitted_fixed" else np.nan; ref = old[p] if p != "refitted_fixed" else old["Q2_ideal_delta"]
            rates.append(dict(case=case, replicate=rep, setting=s, rule=p, failure_pct=100 * E[p].mean(), upper_pct=up(int(E[p].sum()), n), nine_row_failure_pct=100 * nine[r, A].mean(), mp_short_pct=100 * sh[r, A].mean(), uninformed_failure_pct=u, pool_floor_pct=fl["Q3" if p.startswith("Q3") else "Q2"], cost_change_pct=100 * (c.costs[A].mean() / c.costs[ref].mean() - 1), distinct_rations=len(np.unique(A))))
        for m, a, b in CON:
            x = E[a].astype(float) - E[b]; cons.append(dict(case=case, replicate=rep, setting=s, contrast=m, rule=a, comparator=b, diff_pp=100 * x.mean(), se_pp=100 * x.std(ddof=1) / n ** .5))
rg = lambda v, d=2: f"{min(v):.{d}f}-{max(v):.{d}f}"
for s in M.SET:
    for c in "AC":
        for p in rc.POLICIES + ("refitted_fixed",): L = [x for x in rates if (x["case"], x["setting"], x["rule"]) == (c, s, p)]; print(s, c, f"{p:16s}", " ".join(f"{k}={rg([x[k] for x in L])}" for k in list(rates[0])[4:]))
for m, a, b in CON:
    for s in M.SET:
        for c in "AC":
            v = [x for x in cons if (x["case"], x["setting"], x["rule"], x["comparator"]) == (c, s, a, b)]; t = [x["diff_pp"] / x["se_pp"] if x["se_pp"] else 0 for x in v]; d = [x["diff_pp"] for x in v]
            read.append(dict(setting=s, case=c, contrast=m, rule=a, comparator=b, min_pp=min(d), max_pp=max(d), reading="preserved" if max(t) <= -2 else "reversed" if min(t) >= 2 else "not resolved"))
    print(a, "-", b, " ".join(f"{x['setting']}/{x['case']}:{x['min_pp']:.2f}..{x['max_pp']:.2f}[{x['reading']}]" for x in read[-6:]))
(H / "results").mkdir(exist_ok=True)
for n, R in (("rates.csv", rates), ("contrasts.csv", cons), ("readings.csv", read)):
    with open(H / "results" / n, "w", newline="") as f: w = csv.DictWriter(f, R[0].keys()); w.writeheader(); w.writerows(R)
