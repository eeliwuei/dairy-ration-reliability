#!/usr/bin/env python3
"""Branch tests of analyze.py on constructed small inputs (protocol section 10 item 7).

Every decision branch of sections 8 and 9 is exercised and asserted:
classify down/tie/up/SE=0; R defined vs undefined (sum E_T < 2 SE, and <= 0); E_H negative;
root_condition reduced/persists/inconsistent under defined R and reduced/inconsistent under undefined R;
judge reduced/persists/inconsistent; direction consistent / not; share undefined when the total is 0.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parent))
import analyze as an  # noqa: E402

hits = {}


def hit(name, cond):
    assert cond, name
    hits[name] = True


def make_get(rates, k=400, seed=0):
    """rates[code][farm] -> per-day failure probability; deterministic Bernoulli arrays with shared draws."""
    rng = np.random.default_rng(seed)
    u = rng.random(k)  # common random numbers across codes (paired)

    def get(code, arm, day, policy, field):
        r = rates[code][day[0]] if code in rates else rates["T"][day[0]]
        if field == "failure":
            return u < r
        if field == "row_violated":
            return np.tile((u < r)[:, None], (1, 9))
        if field == "cost":
            return np.ones(k)
        if field == "fallback":
            return np.zeros(k, bool)
        raise KeyError(field)
    return get


farms = list(range(1, 10))
dm_days = {(f, w, d): 0.35 for f in farms for w in (1, 2) for d in range(1, 6)}
r2 = sorted(k for k in dm_days if k[1] == 2)
r1 = sorted(k for k in dm_days if k[1] == 1)
fdm = {f: 0.35 for f in farms}

# classify
hit("classify_se0_tie", an.classify(0.0, 0.0) == "tie")
hit("classify_down", an.classify(-0.03, 0.01) == "down")
hit("classify_up", an.classify(0.03, 0.01) == "up")
hit("classify_tie", an.classify(0.005, 0.01) == "tie")

# scenario 1: strong reduction, R defined, E_H negative on some farms (H below D)
rates = dict(D={f: 0.05 for f in farms}, T={f: 0.30 for f in farms},
             H={f: (0.04 if f <= 3 else 0.08) for f in farms}, **{"H-frozen": {f: 0.10 for f in farms},
                                                                   "H-month": {f: 0.09 for f in farms}})
res = an.analyze_policy(make_get(rates), farms, r2, r1, "P", fdm)
hit("R_defined", res["R_defined"] and res["R"] is not None)
hit("E_H_negative_farm", any(v["E_H"] < 0 for v in res["farms"].values()))
hit("root_reduced_defined", res["root_condition"] == "reduced")
hit("direction_consistent_true", res["direction_consistent"])
hit("share_defined", res["share_delta_dhat"] is not None)

# scenario 2: persists (H about equal to T, both well above D)
rates2 = dict(D={f: 0.05 for f in farms}, T={f: 0.30 for f in farms}, H={f: 0.29 for f in farms},
              **{"H-frozen": {f: 0.30 for f in farms}, "H-month": {f: 0.30 for f in farms}})
res2 = an.analyze_policy(make_get(rates2), farms, r2, r1, "P", fdm)
hit("root_persists", res2["R_defined"] and res2["R"] > 0.8 and res2["root_condition"] == "persists")
hit("direction_consistent_false", not res2["direction_consistent"])

# scenario 3: inconsistent with defined R (0.5 < R <= 0.8)
rates3 = dict(D={f: 0.05 for f in farms}, T={f: 0.30 for f in farms}, H={f: 0.22 for f in farms},
              **{"H-frozen": {f: 0.25 for f in farms}, "H-month": {f: 0.25 for f in farms}})
res3 = an.analyze_policy(make_get(rates3), farms, r2, r1, "P", fdm)
hit("root_inconsistent_defined", res3["R_defined"] and 0.5 < res3["R"] <= 0.8
    and res3["root_condition"] == "inconsistent")

# scenario 4: R undefined because sum E_T <= 0 (T equal to D), counts give reduced (H well below T)
rates4 = dict(D={f: 0.20 for f in farms}, T={f: 0.20 for f in farms}, H={f: 0.05 for f in farms},
              **{"H-frozen": {f: 0.10 for f in farms}, "H-month": {f: 0.10 for f in farms}})
res4 = an.analyze_policy(make_get(rates4), farms, r2, r1, "P", fdm)
hit("R_undefined_nonpositive", (not res4["R_defined"]) and res4["R"] is None and res4["sum_E_T"] <= 0)
hit("root_reduced_undefined", res4["root_condition"] == "reduced")

# scenario 5: R undefined because 0 < sum E_T < 2 SE; counts not enough -> inconsistent; identical H and T -> SE 0 ties
rates5 = dict(D={f: 0.100 for f in farms}, T={f: 0.1005 for f in farms}, H={f: 0.1005 for f in farms},
              **{"H-frozen": {f: 0.1005 for f in farms}, "H-month": {f: 0.1005 for f in farms}})
res5 = an.analyze_policy(make_get(rates5, k=400, seed=3), farms, r2, r1, "P", fdm)
hit("R_undefined_small_positive", (not res5["R_defined"]) and res5["sum_E_T"] >= 0)
hit("root_inconsistent_undefined", res5["root_condition"] == "inconsistent")
hit("paired_se_zero_tie", all(v["H_minus_T_se"] == 0.0 and v["cls"] == "tie" for v in res5["farms"].values()))
hit("share_undefined_total_zero", res5["share_delta_dhat"] is None)

# judge
hit("judge_reduced", an.judge([res, res, res])["verdict"] == "reduced")
hit("judge_persists", an.judge([res2, res2, res2])["verdict"] == "persists")
hit("judge_inconsistent_mixed", an.judge([res, res2, res])["verdict"] == "inconsistent")
hit("judge_direction_all", an.judge([res, res, res])["direction_consistent_all_roots"] is True)

expected = {"classify_se0_tie", "classify_down", "classify_up", "classify_tie", "R_defined", "E_H_negative_farm",
            "root_reduced_defined", "direction_consistent_true", "share_defined", "root_persists",
            "direction_consistent_false", "root_inconsistent_defined", "R_undefined_nonpositive",
            "root_reduced_undefined", "R_undefined_small_positive", "root_inconsistent_undefined",
            "paired_se_zero_tie", "share_undefined_total_zero", "judge_reduced", "judge_persists",
            "judge_inconsistent_mixed", "judge_direction_all"}
missing = expected - set(hits)
result = dict(passed=not missing, branches=sorted(hits), missing=sorted(missing))
print(json.dumps(result))
if "--out" in sys.argv:  # result file registered in FREEZE_RECORD.json (protocol s10 item 7)
    import replay_common as rc  # noqa: E402
    result["driver_sha256"] = rc.driver_hashes()
    rc.write_json(Path(sys.argv[sys.argv.index("--out") + 1]) / "test_analyze.json", result)
sys.exit(1 if missing else 0)
