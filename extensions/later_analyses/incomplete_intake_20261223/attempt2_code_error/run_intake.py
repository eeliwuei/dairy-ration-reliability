import hashlib, json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).absolute().parent; sys.path.insert(0, str(H.parent / "external_replay_20261220"))
import numpy as np
from scipy.stats import beta
import replay_common as rc
SC = {"BASE": (0, "u"), "U2": (.02, "u"), "U5": (.05, "u"), "U10": (.10, "u"), "C5": (.05, "c"), "S5r3": (.05, 3.), "S5all": (.05, np.inf)}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def refusal(ident, n, m):
    if m == 0: return np.zeros(n)
    u = np.random.Generator(np.random.PCG64(int(hashlib.sha256(f"incomplete-intake-20261223|{ident}".encode()).hexdigest(), 16) % 2**128)).random(n)
    k = m * (1 - m) / (.74 * m) ** 2 - 1; return beta.ppf(u, m * k, (1 - m) * k)
def eaten(q, d, r, forage, mode):
    """eaten fraction [n,I] for as-fed rations q [n,I]; total refused DM = r * offered DM"""
    if isinstance(mode, str): return np.repeat((1 - r)[:, None], q.shape[1], 1)
    x = q * d; w = np.where(forage, 1., 0. if np.isinf(mode) else 1. / mode); D = x.sum(1); den = (x * w).sum(1)
    e = 1 - r[:, None] * D[:, None] / den[:, None] * w[None]; f = np.maximum(e, 0)
    return f
def job(a):
    ident, s = a; m, mode = SC[s]; c = rc.load_cell(ident); test, _, _ = rc.parent_saved_test(c); n = test.n_draws; R = c.formal_dir / "restricted"
    acts = dict(np.load(R / "test_assignments.npz")); acts = {p: acts[p] for p in rc.POLICIES}; acts["Q2_fixed"] = np.full(n, c.fr["baselines"]["Q2"])
    forage = np.array(["silage" in i or "hay" in i for i in c.ingredients]); assert forage.sum() == 2
    r = refusal(ident, n, m); q = c.q / (1 - m) if mode == "c" else c.q; d = np.asarray(test.d, float); out, capped = {}, {}
    memo = {}
    for p, A in acts.items():
        key = A.astype(np.int64) * n + np.arange(n); res = {k: None for k in ("failure", "unknown", "row_violated", "margin", "supplied_dm_kg_d")}
        # reuse outcomes of identical (ration, state) pairs already scored for another rule
        todo = np.array([k not in memo for k in key]) if memo and s != "BASE" else np.ones(n, bool)  # BASE: whole batch, bit-exact gate; ix = np.flatnonzero(todo)
        if len(ix):
            sub = test.reordered(scenario_order=ix); e = eaten(q[A[ix]], d[ix], r[ix], forage, mode)
            ds = sub if s == "BASE" else c.DrawSet(np.asarray(sub.theta), d[ix] * e, sub.stream, f"{sub.stream_id}|{s}|{p}", sub.model_id, sub.model_fingerprint, sub.ingredient_ids, sub.nutrient_ids, sub.is_synthetic)
            ev = rc.reference_arrays(q, A[ix], ds, c.spec, c.evaluate_reference)
            exp = (q[A[ix]] * d[ix]).sum(1) * (1 - r[ix]); cap = np.abs(ev["supplied_dm_kg_d"] - exp) > 1e-9
            for j, k in enumerate(key[ix]): memo[k] = tuple(ev[z][j] for z in res) + (cap[j],)
        T = [memo[k] for k in key]; out.update({f"{p}__{z}": np.array([t[i] for t in T]) for i, z in enumerate(res)}); capped[p] = int(sum(t[-1] for t in T))
        if s == "BASE" and p != "Q2_fixed":
            with np.load(R / f"{p}_assigned_outcomes.npz") as o:
                assert np.array_equal(o["failure"], out[p + "__failure"]) and np.array_equal(o["row_violated"], out[p + "__row_violated"]) and np.array_equal(o["margin"], out[p + "__margin"], equal_nan=True), "saved outcome not reproduced"
    (H / "runs" / ident).mkdir(parents=True, exist_ok=True); np.savez_compressed(H / "runs" / ident / f"{s}.npz", refusal=r, **{k: v.astype(np.float32) if v.dtype == float else v for k, v in out.items()})
    return ident, s, len(memo), capped, float(r.mean()), float(r.std())
if __name__ == "__main__":
    reg = json.loads((H / "REGISTRATION.json").read_text()); assert all(sha(H / k) == v for k, v in reg["sha256"].items()); assert not (H / "runs").exists(), "no overwrite"
    t = time.time(); jobs = [(i, s) for s in SC for i in rc.CELLS]
    with ProcessPoolExecutor(10) as ex:
        L = [];
        for x in ex.map(job, jobs[:6]): L.append(x)   # BASE must reproduce before any scenario starts
        print("BASE reproduced in six cells", round(time.time() - t), "s", flush=True)
        for x in ex.map(job, jobs[6:]): L.append(x); print(x[0][11], x[0][-1], x[1], round(time.time() - t), flush=True)
    rc.write_json(H / "run_log.json", [dict(cell=a, scenario=b, scored_pairs=k, states_where_forage_ran_out=v, mean_refusal=m, sd_refusal=sd) for a, b, k, v, m, sd in L])
