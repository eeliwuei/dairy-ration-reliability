#!/usr/bin/env python3
"""Dry run (protocol section 10 items 1, 3, 5). No Duplessis data.

  roots      generate dry-run-only roots (excluding every root registered by the six frozen protocols)
  zero_sd    corn-silage dm_sd = 0 interface test on 128 dry-run states, all 10 policies
  timing     per-state selection and evaluation seconds on one cell
  stat       statistical check: pseudo farm-days whose corn DM is a fresh TAB draw replace the corn DM
             of K_base common states (driver construction path, common random numbers), T setting;
             failure rates compared with the parent formal rates of the same cell and policy
"""
import argparse
import json
import secrets
import sys
import time
from pathlib import Path

import numpy as np
from scipy.special import ndtr

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parent))
import replay_common as rc  # noqa: E402

ROOTS_FILE = rc.HOME / "checks" / "dryrun_roots_private.json"
PROTOCOL_DIRS = ("ablation", "information", "information_reverse", "coverage_repair",
                 "measurement_repair", "continuous_repair")


def registered_roots():
    used = set()

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, int) and not isinstance(x, bool) and x >= 2 ** 20:
            used.add(int(x))

    for name in PROTOCOL_DIRS:
        cfg = json.loads((rc.ROUND3 / name / "protocol_private.json").read_text())
        for key in ("roots_private", "qualification_roots_private", "cell_roots_private"):
            walk(cfg.get(key, {}))
    return used


def make_roots(attempt):
    used = registered_roots()
    existing = json.loads(ROOTS_FILE.read_text()) if ROOTS_FILE.exists() else {}
    for v in existing.values():
        for r in v.values():
            used.add(int(r))
    key = f"attempt{attempt}"
    if key in existing:
        raise FileExistsError(f"dry-run roots for {key} already exist; never regenerate")

    def fresh():
        x = secrets.randbits(64)
        while x in used:
            x = secrets.randbits(64)
        used.add(x)
        return x

    existing[key] = {f"{cell}::{kind}": fresh() for cell in rc.CELLS for kind in ("state", "noise")}
    existing[key]["zero_sd::state"] = fresh()
    existing[key]["zero_sd::noise"] = fresh()
    rc.write_json(ROOTS_FILE, existing)
    ROOTS_FILE.chmod(0o600)
    return rc.sha(ROOTS_FILE), len(used)


def roots(attempt):
    return json.loads(ROOTS_FILE.read_text())[f"attempt{attempt}"]


def draw(c, root, n, sub):
    return c.world.draw(c.RandomStreams(int(root)), "test", n, sub)


def normals(root, shape):
    return np.random.Generator(np.random.PCG64(int(root))).standard_normal(shape)


def zero_sd(attempt, out):
    c = rc.load_cell(rc.CELLS[0])
    r = roots(attempt)
    test = draw(c, r["zero_sd::state"], 128, 0)
    truth = rc.observe(test)
    noisy = rc.noisy_observations(c, truth, normals(r["zero_sd::noise"], truth.theta.shape))
    m, s = rc.moments(c, corn_sd=0.0)
    assign, fb, proxy, _ = rc.select(c, truth, noisy, m, s)
    res = dict(states=128, policies={})
    for p in rc.POLICIES:
        pr = proxy[p]
        res["policies"][p] = dict(nan_proxy=int(np.isnan(pr[~fb[p]]).sum()), fallback=int(fb[p].sum()))
    # independent re-computation of the ideal delta score with corn sd = 0 (protocol section 10 item 5)
    import run_round2 as r2
    from model import NutrientObservation, hypothetical, main_rows
    Q2 = np.asarray(c.fr["menus"]["Q2"], int)
    obs = NutrientObservation(truth.theta, truth.ingredient_ids, truth.nutrient_ids)
    parent_scores = r2.delta_scores(obs, c.q[Q2], c.spec, m, s)
    rows, ids, scales, tol = main_rows(c.spec)
    md = hypothetical(obs, m, c.spec)
    npz = r2.prepare_nonenergy(md, rows)
    ez = r2.coefficients(md, c.spec.energy)
    manual = np.empty_like(parent_scores)
    for a, q in enumerate(c.q[Q2]):
        mm, mg, mv = r2.row_margin_gradient(q, md, c.spec, rows, npz, ez)
        var = np.zeros(mm.shape)
        for i in range(mg.shape[-1]):
            var += (mg[:, :, i] * s[i]) ** 2
        boundary = -np.asarray(tol)[None, :]
        sd = np.sqrt(var)
        t = np.where(sd > 0, ndtr(np.divide(boundary - mm, np.where(sd > 0, sd, 1.0))), (mm < boundary).astype(float))
        score = t.sum(axis=1)
        manual[:, a] = np.where(np.asarray(mv).all(axis=1) & np.isfinite(score), score, np.inf)
        if np.any(mg[:, :, c.corn] != 0) and s[c.corn] != 0:
            raise AssertionError("corn sd not zero")
    finite = np.isfinite(parent_scores)
    res["ideal_delta_manual_check"] = dict(
        same_finite_mask=bool(np.array_equal(finite, np.isfinite(manual))),
        max_abs_diff=float(np.max(np.abs(parent_scores[finite] - manual[finite]))) if finite.any() else 0.0,
        any_nan=bool(np.isnan(parent_scores).any()))
    res["pass"] = (all(v["nan_proxy"] == 0 for v in res["policies"].values())
                   and res["ideal_delta_manual_check"]["same_finite_mask"]
                   and res["ideal_delta_manual_check"]["max_abs_diff"] <= 1e-12
                   and not res["ideal_delta_manual_check"]["any_nan"])
    res["driver_sha256"] = rc.driver_hashes()
    rc.write_json(out / f"zero_sd_attempt{attempt}.json", res)
    print(json.dumps(dict(check="zero_sd", passed=res["pass"])), flush=True)


def timing(attempt, out, n=2000):
    c = rc.load_cell(rc.CELLS[0])
    r = roots(attempt)
    test = draw(c, r[f"{rc.CELLS[0]}::state"], n, 2)
    truth = rc.observe(test)
    noisy = rc.noisy_observations(c, truth, normals(r[f"{rc.CELLS[0]}::noise"] ^ 0x5A5A, truth.theta.shape))
    t0 = time.perf_counter()
    assign, fb, _, _ = rc.select(c, truth, noisy, c.dm_mean, c.dm_sd)
    t_sel = time.perf_counter() - t0
    t0 = time.perf_counter()
    for p in rc.PRIMARY:
        rc.evaluate(c, test, assign[p])
    t_eval2 = time.perf_counter() - t0
    res = dict(states=n, select_all_s_per_state=t_sel / n, evaluate_s_per_state_per_policy=t_eval2 / (2 * n),
               driver_sha256=rc.driver_hashes())
    rc.write_json(out / f"timing_attempt{attempt}.json", res)
    print(json.dumps(res), flush=True)


def stat(identity, attempt, out, k_base=1000, days=20):
    t0 = time.perf_counter()
    c = rc.load_cell(identity)
    r = roots(attempt)
    base = draw(c, r[f"{identity}::state"], k_base, 0)
    pseudo = draw(c, r[f"{identity}::state"], days, 1).d[:, c.corn]  # TAB corn DM of fresh draws
    truth = rc.observe(base)
    z = normals(r[f"{identity}::noise"], truth.theta.shape)
    noisy = rc.noisy_observations(c, truth, z)
    # arm 1, T setting: the observation never contains DM, so one selection serves every pseudo day
    assign, fb, _, _ = rc.select(c, truth, noisy, c.dm_mean, c.dm_sd)
    fail = {p: np.zeros((days, k_base), bool) for p in rc.POLICIES}
    for j, dm in enumerate(pseudo):
        test = rc.with_replacement(c, base, f"pseudo_day_{j}", corn_dm=dm)
        for p in rc.POLICIES:
            fail[p][j] = rc.evaluate(c, test, assign[p])["failure"]
    summary = json.loads((c.formal_dir / "summary.json").read_text())
    parent = {x["policy"]: (x["failure_count"], x["n_states"]) for x in summary["policies"]}
    res = dict(identity=identity, attempt=attempt, k_base=k_base, pseudo_days=days, policies={})
    for p in rc.POLICIES:
        f = fail[p]
        rate = float(f.mean())
        per_k = f.mean(axis=0)
        se_cluster = float(per_k.std(ddof=1) / np.sqrt(k_base))
        se_binom = float(np.sqrt(max(rate * (1 - rate), 1e-12) / f.size))
        kp, npar = parent[p]
        pr = kp / npar
        se_par = float(np.sqrt(max(pr * (1 - pr), 1e-12) / npar))
        se_comb = float(np.hypot(se_cluster, se_par))
        zstat = (rate - pr) / se_comb if se_comb > 0 else 0.0
        res["policies"][p] = dict(dry_rate=rate, parent_rate=pr, se_dry_cluster=se_cluster,
                                  se_dry_binomial=se_binom, se_parent=se_par, z=zstat,
                                  exceeds_3se=bool(abs(zstat) > 3))
    res["exceed_count"] = int(sum(v["exceeds_3se"] for v in res["policies"].values()))
    res["elapsed_s"] = time.perf_counter() - t0
    res["driver_sha256"] = rc.driver_hashes()
    rc.write_json(out / f"stat_{identity}_attempt{attempt}.json", res)
    print(json.dumps(dict(identity=identity, exceed=res["exceed_count"], elapsed_s=round(res["elapsed_s"], 1))), flush=True)


def stat_independent(identity, attempt, out, n=20000):
    """Statistical check (protocol section 10 item 3): every base state receives its own independent TAB corn DM."""
    t0 = time.perf_counter()
    c = rc.load_cell(identity)
    r = roots(attempt)
    base = draw(c, r[f"{identity}::state"], n, 0)
    own_dm = draw(c, r[f"{identity}::state"], n, 1).d[:, c.corn]
    truth = rc.observe(base)
    noisy = rc.noisy_observations(c, truth, normals(r[f"{identity}::noise"], truth.theta.shape))
    assign, fb, _, _ = rc.select(c, truth, noisy, c.dm_mean, c.dm_sd)  # observation never contains DM
    test = rc.with_replacement(c, base, "independent_dm", corn_dm=own_dm)
    summary = json.loads((c.formal_dir / "summary.json").read_text())
    parent = {x["policy"]: (x["failure_count"], x["n_states"]) for x in summary["policies"]}
    res = dict(identity=identity, attempt=attempt, design="independent corn DM per state", n_states=n,
               own_dm_mean=float(own_dm.mean()), own_dm_sd=float(own_dm.std(ddof=1)), policies={})
    for p in rc.POLICIES:
        f = rc.evaluate(c, test, assign[p])["failure"]
        rate = float(f.mean())
        kp, npar = parent[p]
        pr = kp / npar
        se = float(np.hypot(np.sqrt(max(rate * (1 - rate), 1e-12) / n), np.sqrt(max(pr * (1 - pr), 1e-12) / npar)))
        zstat = (rate - pr) / se
        res["policies"][p] = dict(dry_rate=rate, parent_rate=pr, se_combined=se, z=zstat,
                                  exceeds_3se=bool(abs(zstat) > 3), fallback_states=int(fb[p].sum()))
    res["exceed_count"] = int(sum(v["exceeds_3se"] for v in res["policies"].values()))
    res["elapsed_s"] = time.perf_counter() - t0
    res["driver_sha256"] = rc.driver_hashes()
    rc.write_json(out / f"stat_independent_{identity}_attempt{attempt}.json", res)
    print(json.dumps(dict(identity=identity, exceed=res["exceed_count"], elapsed_s=round(res["elapsed_s"], 1))), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=("roots", "zero_sd", "timing", "stat", "stat_independent"))
    ap.add_argument("--attempt", type=int, default=1)
    ap.add_argument("--identity", choices=rc.CELLS)
    ap.add_argument("--out", type=Path, default=rc.HOME / "checks" / "dryrun")
    a = ap.parse_args()
    if a.task == "roots":
        digest, n_used = make_roots(a.attempt)
        print(json.dumps(dict(roots_file_sha256=digest, excluded_roots=n_used)))
    elif a.task == "zero_sd":
        zero_sd(a.attempt, a.out)
    elif a.task == "timing":
        timing(a.attempt, a.out)
    elif a.task == "stat":
        stat(a.identity, a.attempt, a.out)
    else:
        stat_independent(a.identity, a.attempt, a.out)


if __name__ == "__main__":
    main()
