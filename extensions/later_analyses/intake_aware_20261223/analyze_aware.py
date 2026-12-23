import csv, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import aware as aw
from scipy.stats import beta
from run_aware import SC, saved_r, PREV
rc, H = aw.rc, aw.H; ROW = ["NEL", "CP", "Ca", "P", "T1", "T2", "T3", "T4", "T5"]
cfg = json.loads(rc.PARENT_PROTOCOL.read_text()); al = cfg["families"]["rates"]["alpha"] / cfg["families"]["rates"]["bound"]
def cell(a):
    i, s = a; m, lam = SC[s]; c = rc.load_cell(i); t, _, _ = rc.parent_saved_test(c); n = t.n_draws; j = np.arange(n); z = np.load(H / "runs" / f"{i}__loss__{s}.npz"); L = np.unpackbits(z["loss"], axis=0, count=n).astype(bool)
    dr = aw.refused(c, t, saved_r(i, m), s); prev = {"plan_2": "U2", "plan_5": "U5", "plan_10": "U10", "comp_5": "C5"}.get(s); P = np.load(PREV / i / f"{prev}.npz") if prev else None; B = np.load(PREV / i / "BASE.npz")
    fl = 100 * L.all(1).mean(); fit = int(z["refitted"]); dens = lambda A: 100 * (c.costs[A].mean() * lam / c.costs[S].mean() - 1); out = []
    for r in aw.RULES:
        q = np.load(H / "runs" / f"{i}__select__{r}.npz"); S = q["unaware"]; A = q[s]; fu, fa = L[j, S], L[j, A]
        if P is not None: assert np.array_equal(fu, P[f"Q2_{r}__failure"]), "differs from previous analysis"
        ev = rc.reference_arrays(lam * c.q, A, dr, c.spec, c.evaluate_reference); assert np.array_equal(ev["failure"], fa), "loss matrix differs from canonical"
        x = fa.astype(float) - fu; base = 100 * B[f"Q2_{r}__failure"].mean(); mg = ev["margin"][:, 0]; k = int(fa.sum()); f2 = L[:, fit].astype(float)
        out.append(dict(case=i[11].upper(), replicate=int(i[-1]), scenario=s, rule=r, all_eaten_pct=base, unaware_pct=100 * fu.mean(), aware_pct=100 * fa.mean(), aware_upper_pct=100 * float(beta.ppf(1 - al, k + 1, n - k)), diff_pp=100 * x.mean(), se_pp=100 * x.std(ddof=1) / n ** .5, floor_pct=fl, refitted_fixed_pct=100 * f2.mean(), best_single_hindsight_pct=100 * L.mean(0).min(), changed_choice_pct=100 * (A != S).mean(), distinct_rations=len(set(A.tolist())), distinct_unaware=len(set(S.tolist())), cost_change_vs_unaware_plan_offer_pct=dens(A), **{f"viol_{w}_pct": 100 * float(v) for w, v in zip(ROW, ev["row_violated"].mean(0))}))
    return out
if __name__ == "__main__":
    with ProcessPoolExecutor(12) as ex: R = [x for y in ex.map(cell, [(i, s) for i in rc.CELLS for s in SC]) for x in y]
    (H / "results").mkdir(exist_ok=True)
    with open(H / "results/aware.csv", "w", newline="") as f: w = csv.DictWriter(f, R[0].keys()); w.writeheader(); w.writerows(R)
    g = lambda v, k: f"{min(x[k] for x in v):.1f}-{max(x[k] for x in v):.1f}"; S = []
    for c in "AC":
        for s in SC:
            for r in aw.RULES:
                v = [x for x in R if (x["case"], x["scenario"], x["rule"]) == (c, s, r)]; ex = [x["unaware_pct"] - x["all_eaten_pct"] for x in v]
                rm = [(x["unaware_pct"] - x["aware_pct"]) / e for x, e in zip(v, ex)]; po = [(x["floor_pct"] - x["all_eaten_pct"]) / e for x, e in zip(v, ex)]
                lab = "+".join([n for n, q in (("rule", rm), ("pool and offer", po)) if min(q) >= .5]) or "neither alone"; S.append(dict(case=c, scenario=s, rule=r, share_removed_min=min(rm), share_removed_max=max(rm), pool_share_min=min(po), pool_share_max=max(po), reading=lab))
                print(c, s, r, "eaten", g(v, "all_eaten_pct"), "| unaware", g(v, "unaware_pct"), "| aware", g(v, "aware_pct"), "| fixed refit", g(v, "refitted_fixed_pct"), "| best single", g(v, "best_single_hindsight_pct"), "| floor", g(v, "floor_pct"), "| z", g([dict(z=x["diff_pp"] / x["se_pp"]) for x in v], "z"), "| cost%", g(v, "cost_change_vs_unaware_plan_offer_pct"), "| n", g(v, "distinct_rations"), "| removed", f"{min(rm):.2f}-{max(rm):.2f} pool {min(po):.2f}-{max(po):.2f}", lab)
    with open(H / "results/readings.csv", "w", newline="") as f: w = csv.DictWriter(f, S[0].keys()); w.writeheader(); w.writerows(S)
