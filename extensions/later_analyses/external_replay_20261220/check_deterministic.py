#!/usr/bin/env python3
"""Deterministic check (protocol section 10 item 2). No Duplessis data.

On the parent's own saved formal test states and noise normals, with the frozen
DM moments passed through the driver's replacement path, the driver must
reproduce for every state and all 10 policies the parent's chosen action and
fallback flag, and for every policy the parent's per-state failure array and
failure count. Three paths are checked:

  A  driver ``select`` on all states at once
  B  driver ``select`` on nine contiguous groups (the per-farm grouping path)
  C  evaluation on a state set rebuilt by ``with_replacement`` with the states'
     own corn DM (the driver's state-construction path)
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parent))
import replay_common as rc  # noqa: E402


def run(identity, out_dir):
    t0 = time.perf_counter()
    c = rc.load_cell(identity)
    test, z, provenance = rc.parent_saved_test(c)
    truth = rc.observe(test)
    noisy = rc.noisy_observations(c, truth, z)
    m, s = rc.moments(c, corn_mean=c.dm_mean[c.corn], corn_sd=c.dm_sd[c.corn])
    with np.load(c.formal_dir / "restricted" / "test_assignments.npz", allow_pickle=False) as a:
        parent_assign = {k: np.array(a[k]) for k in a.files}
    summary = json.loads((c.formal_dir / "summary.json").read_text())
    parent_counts = {r["policy"]: r["failure_count"] for r in summary["policies"]}
    result = dict(identity=identity, provenance=provenance, driver_sha256=rc.driver_hashes(), checks={})

    a_assign, a_fb, _, _ = rc.select(c, truth, noisy, m, s)
    n = test.n_draws
    bounds = np.linspace(0, n, 10).astype(int)
    b_assign = {p: np.empty(n, int) for p in rc.POLICIES}
    b_fb = {p: np.zeros(n, bool) for p in rc.POLICIES}
    for lo, hi in zip(bounds[:-1], bounds[1:]):
        sub = rc.observe(test.reordered(scenario_order=np.arange(lo, hi)))
        sub_noisy = {k: v[lo:hi] for k, v in noisy.items()}
        ga, gf, _, _ = rc.select(c, sub, sub_noisy, m, s)
        for p in rc.POLICIES:
            b_assign[p][lo:hi] = ga[p]
            b_fb[p][lo:hi] = gf[p]

    rebuilt = rc.with_replacement(c, test, "deterministic_identity", corn_dm=test.d[:, c.corn])
    if not (np.array_equal(rebuilt.d, test.d) and np.array_equal(rebuilt.theta, test.theta)):
        raise AssertionError("identity replacement changed the states")

    all_pass = True
    for p in rc.POLICIES:
        with np.load(c.formal_dir / "restricted" / f"{p}_assigned_outcomes.npz", allow_pickle=False) as a:
            parent_failure = np.array(a["failure"])
            parent_action = np.array(a["action_id"])
        actual = rc.evaluate(c, rebuilt, a_assign[p])
        chk = dict(
            A_actions_equal=bool(np.array_equal(a_assign[p], parent_assign[p])),
            A_fallback_equal=bool(np.array_equal(a_fb[p], parent_assign[p + "_fallback"])),
            B_actions_equal=bool(np.array_equal(b_assign[p], parent_assign[p])),
            B_fallback_equal=bool(np.array_equal(b_fb[p], parent_assign[p + "_fallback"])),
            outcome_action_ids_equal=bool(np.array_equal(parent_action, parent_assign[p])),
            C_failure_array_equal=bool(np.array_equal(actual["failure"], parent_failure)),
            C_failure_count=int(actual["failure"].sum()),
            parent_failure_count=int(parent_counts[p]),
        )
        chk["C_failure_count_equal"] = chk["C_failure_count"] == chk["parent_failure_count"]
        chk["pass"] = all(v for k, v in chk.items() if k.endswith("_equal"))
        all_pass &= chk["pass"]
        result["checks"][p] = chk
    result["pass"] = bool(all_pass)
    result["n_states"] = int(n)
    result["elapsed_s"] = time.perf_counter() - t0
    rc.write_json(out_dir / f"{identity}.json", result)
    print(json.dumps(dict(identity=identity, passed=result["pass"], elapsed_s=round(result["elapsed_s"], 1))), flush=True)
    return result["pass"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--identity", choices=rc.CELLS, required=True)
    ap.add_argument("--out", type=Path, default=rc.HOME / "checks" / "deterministic")
    a = ap.parse_args()
    sys.exit(0 if run(a.identity, a.out) else 1)


if __name__ == "__main__":
    main()
