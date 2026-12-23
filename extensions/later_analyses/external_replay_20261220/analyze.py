#!/usr/bin/env python3
"""Analysis of the external replay (protocol sections 6, 8, 9). Pure functions of saved arrays.

Data access goes through ``get(code, arm, day, policy, field) -> np.ndarray`` so that the same code
serves the formal npz outputs and the cross-path check's in-memory arrays. Days are (farm, week, day).
Per-farm values: a per-draw vector (mean over the farm's days of the failure indicator at draw k);
the farm value is its mean, and standard errors follow protocol section 8 (draw-clustered).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
TWO_SE = 2.0
R_REDUCED, R_PERSISTS = 0.5, 0.8
MAX_UP, MIN_DOWN = 1, 5


def per_draw(get, code, arm, days, policy, k=None):
    """Draw-wise mean over ``days`` of the failure indicator (first ``k`` draws)."""
    rows = []
    for d in days:
        f = np.asarray(get(code, arm, d, policy, "failure"), float)
        rows.append(f if k is None else f[:k])
    n = min(len(r) for r in rows)
    return np.mean([r[:n] for r in rows], axis=0)


def se_mean(v):
    v = np.asarray(v, float)
    return float(v.std(ddof=1) / np.sqrt(len(v))) if len(v) > 1 else 0.0


def paired(a, b):
    n = min(len(a), len(b))
    d = np.asarray(a[:n]) - np.asarray(b[:n])
    return float(d.mean()), se_mean(d), d


def classify(diff, se):
    if se == 0.0:
        return "tie"
    if diff <= -TWO_SE * se:
        return "down"
    if diff >= TWO_SE * se:
        return "up"
    return "tie"


def analyze_policy(get, farms, r2_days, r1_days, policy, farm_dm_r2):
    """One cell (root) and one policy: everything protocol sections 8 and 9 need."""
    days_of = {f: [d for d in r2_days if d[0] == f] for f in farms}
    vec = {code: {f: per_draw(get, code, 1, days_of[f], policy) for f in farms}
           for code in ("H", "T", "D", "H-frozen", "H-month")}
    out = dict(policy=policy, farms={})
    sum_EH, sum_ET, sum_dd, sum_tot = None, None, None, None
    counts = dict(down=0, tie=0, up=0)
    for f in farms:
        rec = dict(round2_dm_mean=farm_dm_r2[f])
        for code in vec:
            rec[f"F_{code}"] = float(vec[code][f].mean())
            rec[f"MCSE_{code}"] = se_mean(vec[code][f])
        dHT, seHT, dHT_k = paired(vec["H"][f], vec["T"][f])
        eh, _, eh_k = paired(vec["H"][f], vec["D"][f])
        et, _, et_k = paired(vec["T"][f], vec["D"][f])
        dd, sedd, dd_k = paired(vec["H-frozen"][f], vec["T"][f])
        ds, seds, _ = paired(vec["H"][f], vec["H-frozen"][f])
        rec.update(H_minus_T=dHT, H_minus_T_se=seHT, E_H=eh, E_T=et, delta_dhat=dd, delta_dhat_se=sedd,
                   delta_sd=ds, delta_sd_se=seds, cls=classify(dHT, seHT))
        counts[rec["cls"]] += 1
        sum_EH = eh_k if sum_EH is None else sum_EH[:len(eh_k)] + eh_k[:len(sum_EH)]
        sum_ET = et_k if sum_ET is None else sum_ET[:len(et_k)] + et_k[:len(sum_ET)]
        sum_dd = dd_k if sum_dd is None else sum_dd[:len(dd_k)] + dd_k[:len(sum_dd)]
        sum_tot = dHT_k if sum_tot is None else sum_tot[:len(dHT_k)] + dHT_k[:len(sum_tot)]
        out["farms"][str(f)] = rec
    SEH, SET = float(sum_EH.mean()), float(sum_ET.mean())
    SET_se = se_mean(sum_ET)
    R_defined = SET >= TWO_SE * SET_se and SET > 0
    R = SEH / SET if R_defined else None
    Sdd, Sdd_se = float(sum_dd.mean()), se_mean(sum_dd)
    Stot, Stot_se = float(sum_tot.mean()), se_mean(sum_tot)
    direction_consistent = (Sdd <= -TWO_SE * Sdd_se) and (Stot <= -TWO_SE * Stot_se)
    out.update(sum_E_H=SEH, sum_E_T=SET, sum_E_T_se=SET_se, R=R, R_defined=bool(R_defined), counts=counts,
               sum_delta_dhat=Sdd, sum_delta_dhat_se=Sdd_se, sum_H_minus_T=Stot, sum_H_minus_T_se=Stot_se,
               share_delta_dhat=(Sdd / Stot) if Stot != 0 else None,
               direction_consistent=bool(direction_consistent))
    out["root_condition"] = root_condition(R, R_defined, counts)
    # T88 over both rounds (round-2 days are the first draws of T, nested)
    t88 = {}
    for f in farms:
        r1 = [d for d in r1_days if d[0] == f]
        v1 = per_draw(get, "T88", 1, r1, policy) if r1 else None
        v2 = vec["T"][f]
        n = min(len(v1), len(v2)) if v1 is not None else len(v2)
        nd1, nd2 = len(r1), len(days_of[f])
        both = ((v1[:n] * nd1 if v1 is not None else 0) + v2[:n] * nd2) / (nd1 + nd2)
        t88[str(f)] = float(np.mean(both))
    out["F_T88"] = t88
    return out


def root_condition(R, R_defined, counts):
    if R_defined:
        if R <= R_REDUCED and counts["up"] <= MAX_UP and counts["down"] >= MIN_DOWN:
            return "reduced"
        if R > R_PERSISTS:
            return "persists"
        return "inconsistent"
    if counts["up"] <= MAX_UP and counts["down"] >= MIN_DOWN:
        return "reduced"
    return "inconsistent"


def judge(root_results):
    """Protocol section 9: a case x noise unit is 'reduced' / 'persists' only if all three roots agree."""
    conds = [r["root_condition"] for r in root_results]
    if all(c == "reduced" for c in conds):
        verdict = "reduced"
    elif all(c == "persists" for c in conds):
        verdict = "persists"
    else:
        verdict = "inconsistent"
    pooled_EH = sum(r["sum_E_H"] for r in root_results)
    pooled_ET = sum(r["sum_E_T"] for r in root_results)
    return dict(verdict=verdict, root_conditions=conds,
                pooled_R_descriptive=(pooled_EH / pooled_ET) if pooled_ET != 0 else None,
                direction_consistent_all_roots=all(r["direction_consistent"] for r in root_results))


def arms(get, farms, r2_days, policy="Q2_postUA_0p1"):
    """Arm 2 minus arm 3 (mean misspecification) and arm 3 minus arm 1-H (variation), per farm."""
    res = {}
    for f in farms:
        days = [d for d in r2_days if d[0] == f]
        a1 = per_draw(get, "H", 1, days, policy)
        a2 = per_draw(get, "H", 2, days, policy)
        a3 = per_draw(get, "H", 3, days, policy)
        a3m = per_draw(get, "H", "3m", days, policy)
        res[str(f)] = dict(F_arm2=float(a2.mean()), F_arm3=float(a3.mean()), F_arm3m=float(a3m.mean()),
                           arm2_minus_arm3=paired(a2, a3)[:2], arm3_minus_arm1H=paired(a3, a1)[:2],
                           arm3m_minus_arm1H=paired(a3m, a1)[:2])
    return res


def row_rates_and_cost(get, code, arm, days, policy):
    rv = np.concatenate([np.asarray(get(code, arm, d, policy, "row_violated")) for d in days])
    cost = np.concatenate([np.asarray(get(code, arm, d, policy, "cost"), float) for d in days])
    fb = int(sum(np.asarray(get(code, arm, d, policy, "fallback")).sum() for d in days))
    return dict(row_violation_rate=rv.mean(axis=0).tolist(), mean_cost=float(cost.mean()), fallback_states=fb)


def npz_getter(cell_out):
    cache = {}

    def get(code, arm, day, policy, field):
        key = (code, arm, day)
        if key not in cache:
            with np.load(cell_out / f"{code}_arm{arm}_f{day[0]}w{day[1]}d{day[2]}.npz", allow_pickle=False) as a:
                cache[key] = {k: np.array(a[k]) for k in a.files}
        return cache[key][f"{policy}__{field}"]

    return get


def analyze_cell(get, dm_days, policies):
    """dm_days: {(farm, week, day): corn DM fraction} of the evaluation table."""
    farms = sorted({d[0] for d in dm_days})
    r2 = sorted(d for d in dm_days if d[1] == 2)
    r1 = sorted(d for d in dm_days if d[1] == 1)
    farm_dm_r2 = {f: float(np.mean([dm_days[d] for d in r2 if d[0] == f])) for f in farms}
    res = dict(policies={p: analyze_policy(get, farms, r2, r1, p, farm_dm_r2) for p in policies})
    res["arms_primary_0p1"] = arms(get, farms, r2, "Q2_postUA_0p1")
    res["arms_primary_0p5"] = arms(get, farms, r2, "Q2_postUA_0p5")
    res["rows_cost_fallback"] = {
        f"{code}|{p}": row_rates_and_cost(get, code, 1, r2, p)
        for code in ("H", "T", "D", "H-frozen", "H-month") for p in policies}
    return res


FARM_TABLE_FIELDS = ("farm", "round2_dm_mean", "F_D", "F_T", "F_H", "F_H-frozen", "F_H-month",
                     "H_minus_T", "H_minus_T_se", "cls", "E_H", "E_T", "delta_dhat", "delta_dhat_se",
                     "delta_sd", "delta_sd_se")


def report(cell_dirs, dm_days, out_dir, primary=("Q2_postUA_0p1", "Q2_postUA_0p5"), all_policies=None):
    """Write per-cell results, per-farm tables and the protocol section 9 judgment table, all script-generated.

    cell_dirs: {identity: directory of that cell's npz files}. Identities follow '<case>__SD-H0__C0__trainr<k>'.
    """
    import csv
    out_dir.mkdir(parents=True, exist_ok=True)
    policies = tuple(all_policies) if all_policies else tuple(primary)
    per_cell = {ident: analyze_cell(npz_getter(Path(d)), dm_days, policies) for ident, d in cell_dirs.items()}
    (out_dir / "per_cell_results.json").write_text(json.dumps(per_cell, indent=2, default=_jsonable) + "\n")
    with open(out_dir / "farm_table.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(("identity", "policy") + FARM_TABLE_FIELDS)
        for ident, res in per_cell.items():
            for pol in policies:
                for farm, rec in res["policies"][pol]["farms"].items():
                    w.writerow((ident, pol, farm) + tuple(rec.get(k) for k in FARM_TABLE_FIELDS[1:]))
    cases = sorted({ident.split("__")[0] for ident in per_cell})
    judgments = []
    for case in cases:
        roots = sorted(i for i in per_cell if i.startswith(case + "__"))
        for pol in primary:
            rr = [per_cell[i]["policies"][pol] for i in roots]
            j = judge(rr)
            judgments.append(dict(case=case, policy=pol, roots=roots, **j,
                                  per_root=[dict(identity=i, R=x["R"], R_defined=x["R_defined"], counts=x["counts"],
                                                 root_condition=x["root_condition"],
                                                 direction_consistent=x["direction_consistent"],
                                                 share_delta_dhat=x["share_delta_dhat"])
                                            for i, x in zip(roots, rr)]))
    (out_dir / "judgments.json").write_text(json.dumps(judgments, indent=2, default=_jsonable) + "\n")
    with open(out_dir / "judgments.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(("case", "policy", "verdict", "root_conditions", "pooled_R_descriptive",
                    "direction_consistent_all_roots"))
        for j in judgments:
            w.writerow((j["case"], j["policy"], j["verdict"], "/".join(j["root_conditions"]),
                        j["pooled_R_descriptive"], j["direction_consistent_all_roots"]))
    return per_cell, judgments


def _jsonable(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, np.ndarray):
        return v.tolist()
    if isinstance(v, tuple):
        return list(v)
    raise TypeError(type(v))


if __name__ == "__main__":
    print(json.dumps(dict(note="import and call report(); run_formal.py outputs are analysed after the formal run")))
