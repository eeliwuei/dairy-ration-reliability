#!/usr/bin/env python3
"""Cross-path deterministic check (protocol section 10 item 4). No Duplessis data.

Pseudo farm-days: 9 farms x 2 rounds x 5 days whose corn DM, Ca and P are taken from independent TAB
draws (dry-run root). K_main = 200, K_rest = 100.

  path 1  run_formal.execute (selection reuse, nested subsets, T88 split) -> npz files
  path 2  every combination unrolled into single states, each with its own dm_mean / dm_sd (and Ca, P);
          select_all called once per state, no reuse; evaluation per combination
Requirements: actions in the same ration class (below), identical fallback flags, failures, row violations
and costs for every combination and policy, and identical analyze.py outputs from both paths.

Ration classes: the parent's pool holds near-duplicate candidates (as-fed amounts differing by < 1e-9 kg/d).
Their scores can differ by no more than the rounding difference between chunked and single-state scoring, so
the argmin index inside a class can depend on the chunking. The nine pairs were listed before attempt 101 was drawn; the
script recomputes them from the pool and stops if the list differs. Raw index differences are all recorded.
"""
import argparse
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parent))
import replay_common as rc  # noqa: E402
import dryrun as dr  # noqa: E402
import run_formal as rf  # noqa: E402
import analyze as an  # noqa: E402

IDENTITY = "dev_case_v3a__SD-H0__C0__trainr0"
K_MAIN, K_REST = 200, 100
EXACT_FIELDS = ("fallback", "failure", "row_violated", "cost")
DUP_TOL = 1e-9  # kg as fed / head / d, largest difference over ingredients
DUP_PAIRS = ((69, 269), (105, 494), (141, 215), (141, 361), (200, 340), (200, 479), (215, 361), (314, 534),
             (340, 479))


def ration_classes(q, tol=DUP_TOL, expected=DUP_PAIRS):
    """Class label (smallest member index) of every candidate; stops unless the pairs equal the fixed list."""
    q = np.asarray(q, float)
    near = np.array([np.max(np.abs(q - row), axis=1) < tol for row in q])
    pairs = tuple((int(i), int(j)) for i, j in zip(*np.where(np.triu(near, 1))))
    if pairs != tuple(expected):
        raise SystemExit(f"near-duplicate pairs differ from the fixed list: {pairs}")
    label = near.argmax(axis=1)
    if not np.array_equal(near, label[:, None] == label[None, :]):
        raise SystemExit("near-duplicate relation is not transitive")
    return label


def compare(get1, get2, keys, policies, label, q):
    """(mismatches that fail the check, raw index differences inside one ration class)."""
    bad, swaps = [], []
    for code, arm, day in keys:
        for p in policies:
            where = dict(code=code, arm=str(arm), day=list(day), policy=p)
            a1, a2 = (np.asarray(g(code, arm, day, p, "action")) for g in (get1, get2))
            if a1.shape != a2.shape:
                bad.append(dict(where, field="action", reason="shape"))
            else:
                for i in np.where(a1 != a2)[0]:
                    x, y = int(a1[i]), int(a2[i])
                    row = dict(where, field="action", state=int(i), path1=x, path2=y,
                               max_abs_dq=float(np.max(np.abs(q[x] - q[y]))))
                    (swaps if label[x] == label[y] else bad).append(row)
            for fld in EXACT_FIELDS:
                if not np.array_equal(np.asarray(get1(code, arm, day, p, fld)),
                                      np.asarray(get2(code, arm, day, p, fld))):
                    bad.append(dict(where, field=fld))
    return bad, swaps


def pseudo_days(c, root):
    extra = dr.draw(c, root, 90, 1)
    ca_j, p_j = extra.nutrient_ids.index("Ca"), extra.nutrient_ids.index("P")
    keys = [(f, w, d) for f in range(1, 10) for w in (1, 2) for d in range(1, 6)]
    dm = {k: float(extra.d[i, c.corn]) for i, k in enumerate(keys)}
    ca = {k: float(extra.theta[i, c.corn, ca_j]) for i, k in enumerate(keys)}
    p = {k: float(extra.theta[i, c.corn, p_j]) for i, k in enumerate(keys)}
    return dm, ca, p


def unrolled(c, base, z, dm, combos):
    out = {}
    for code, arm, day, mean_spec, sd_spec, minerals, n in combos:
        corn_mean = None if mean_spec[0] == "frozen" else mean_spec[1]
        corn_sd = None if sd_spec == "frozen" else sd_spec
        m, s = rc.moments(c, corn_mean=corn_mean, corn_sd=corn_sd)
        assign = {p: np.empty(n, int) for p in rc.POLICIES}
        fb = {p: np.zeros(n, bool) for p in rc.POLICIES}
        for i in range(n):
            one = base.reordered(scenario_order=np.array([i]))
            if minerals is None:
                one = rc.with_replacement(c, one, f"u|{code}|{day}|{i}", corn_dm=dm[day])
            else:
                one = rc.with_replacement(c, one, f"u|{code}|{day}|{i}", corn_dm=dm[day],
                                          corn_ca=minerals[0], corn_p=minerals[1])
            tr = rc.observe(one)
            a, f, _, _ = rc.select(c, tr, rc.noisy_observations(c, tr, z[i:i + 1]), m, s)
            for p in rc.POLICIES:
                assign[p][i] = a[p][0]
                fb[p][i] = f[p][0]
        states = base.reordered(scenario_order=np.arange(n))
        if minerals is None:
            test = rc.with_replacement(c, states, f"u|{code}|{day}", corn_dm=dm[day])
        else:
            test = rc.with_replacement(c, states, f"u|{code}|{day}", corn_dm=dm[day],
                                       corn_ca=minerals[0], corn_p=minerals[1])
        rec = {}
        for p in rc.POLICIES:
            npol = n if (p in rc.PRIMARY or n == K_REST) else K_REST
            sub = test if npol == n else test.reordered(scenario_order=np.arange(npol))
            ev = rc.evaluate(c, sub, assign[p][:npol])
            rec[f"{p}__action"] = assign[p][:npol].astype(np.int32)
            rec[f"{p}__fallback"] = fb[p][:npol]
            rec[f"{p}__failure"] = ev["failure"]
            rec[f"{p}__row_violated"] = ev["row_violated"]
            rec[f"{p}__cost"] = c.costs[assign[p][:npol]].astype(np.float32)
        out[(code, arm, day)] = rec
    return out


def setup(attempt):
    """Cell, common draws, noise and pseudo farm-days; the same in every process."""
    c = rc.load_cell(IDENTITY)
    r = dr.roots(attempt)
    base = dr.draw(c, r[f"{IDENTITY}::state"], K_MAIN, 0)
    z = dr.normals(r[f"{IDENTITY}::noise"], rc.observe(base).theta.shape)
    return c, base, z, pseudo_days(c, r[f"{IDENTITY}::state"])


def _start(attempt):
    global _CTX
    c, base, z, (dm, _, _) = setup(attempt)
    _CTX = (c, base, z, dm)


def _one(combo):
    return unrolled(*_CTX, [combo])


def unrolled_parallel(attempt, combos, workers):
    """`unrolled` with one combination per task; every state is still selected in its own select_all call."""
    out = {}
    with mp.get_context("spawn").Pool(workers, initializer=_start, initargs=(attempt,)) as pool:
        for rec in pool.imap(_one, combos, chunksize=1):
            out.update(rec)
    if len(out) != len(combos):
        raise SystemExit("combinations missing from the unrolled path")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--attempt", type=int, default=101)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", type=Path, default=rc.HOME / "checks" / "cross")
    a = ap.parse_args()
    t0 = time.perf_counter()
    c, base, z, (dm, ca, p) = setup(a.attempt)
    q = np.asarray(c.q, float)
    label = ration_classes(q)
    path1_dir = a.out / f"path1_attempt{a.attempt}"
    combos, meta = rf.execute(c, base, z, dm, ca, p, K_MAIN, K_REST, path1_dir)
    t1 = time.perf_counter()
    u = unrolled_parallel(a.attempt, combos, a.workers)
    t2 = time.perf_counter()
    get1 = an.npz_getter(path1_dir)

    def get2(code, arm, day, policy, field):
        return u[(code, arm, day)][f"{policy}__{field}"]

    path2_dir = a.out / f"path2_attempt{a.attempt}"
    path2_dir.mkdir(parents=True, exist_ok=True)
    for (code, arm, day), rec in u.items():
        np.savez_compressed(path2_dir / f"{code}_arm{arm}_f{day[0]}w{day[1]}d{day[2]}.npz", **rec)
    mismatches, swaps = compare(get1, get2, u.keys(), rc.POLICIES, label, q)
    res1 = an.analyze_cell(get1, dm, rc.POLICIES)
    res2 = an.analyze_cell(get2, dm, rc.POLICIES)
    s1 = json.dumps(res1, sort_keys=True, default=rc._default)
    s2 = json.dumps(res2, sort_keys=True, default=rc._default)
    result = dict(identity=IDENTITY, attempt=a.attempt, k_main=K_MAIN, k_rest=K_REST, n_combos=len(combos),
                  n_unrolled_states=int(sum(x[-1] for x in combos)), array_mismatches=mismatches,
                  n_array_mismatches=len(mismatches),
                  duplicate_tolerance=DUP_TOL, duplicate_pairs=DUP_PAIRS,
                  n_index_differences_within_class=len(swaps), index_differences_within_class=swaps,
                  analysis_identical=(s1 == s2),
                  analysis_sha256_path1=rc.hashlib.sha256(s1.encode()).hexdigest(),
                  analysis_sha256_path2=rc.hashlib.sha256(s2.encode()).hexdigest(),
                  path1_seconds=t1 - t0, path2_seconds=t2 - t1, path2_workers=a.workers, driver_sha256=rc.driver_hashes())
    result["pass"] = (len(mismatches) == 0) and result["analysis_identical"]
    rc.write_json(a.out / f"cross_attempt{a.attempt}.json", result)
    rc.write_json(a.out / f"cross_analysis_path1_attempt{a.attempt}.json", res1)
    print(json.dumps(dict(passed=result["pass"], mismatches=len(mismatches),
                          index_differences_within_class=len(swaps), analysis_identical=result["analysis_identical"],
                          seconds=round(t2 - t0, 1))), flush=True)


if __name__ == "__main__":
    main()
