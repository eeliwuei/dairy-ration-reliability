import hashlib, json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).absolute().parent; sys.path[:0] = [str(H), str(H.parent / "external_replay_20261220")]
import numpy as np
import replay_common as rc, mp
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def job(ident):
    import common; common.configure_repo(rc.REPO)
    from fast_energy import loss_flags
    c = rc.load_cell(ident); t, _, _ = rc.parent_saved_test(c); n = t.n_draws; R = c.formal_dir / "restricted"; an = json.loads((H / "animal_constants.json").read_text())
    F = json.loads((H / "restricted_feed_inputs.json").read_text()); k = mp.feed_constants({z: [F[i][z] for i in c.ingredients] for z in F[c.ingredients[0]] if z != "Fd_Name"})
    th, d = np.asarray(t.theta, float), np.asarray(t.d, float); CP, NDF, ST = (th[:, :, c.nutrients.index(v)] for v in ("CP", "NDF", "starch"))
    acts = dict(np.load(R / "test_assignments.npz")); acts = {p: acts[p] for p in rc.POLICIES}; acts["Q2_fixed"] = np.full(n, c.fr["baselines"]["Q2"]); out = {}
    for p, A in acts.items():
        ev = rc.evaluate(c, t, A)
        if p != "Q2_fixed":
            with np.load(R / f"{p}_assigned_outcomes.npz") as o: assert np.array_equal(o["failure"], ev["failure"]) and np.array_equal(o["row_violated"], ev["row_violated"]), "saved outcome not reproduced"
        for z in ("failure", "unknown", "row_violated", "margin"): out[f"{p}__{z}"] = np.asarray(ev[z])
        I = mp.intakes(c.q[A] * d, CP, NDF, ST, k); assert np.allclose(I["D"], ev["supplied_dm_kg_d"], atol=1e-9)
        for s, o in mp.SENS.items():
            e = mp.evaluate(I, an, **o); assert np.isfinite(e["supply"]).all() and np.isfinite(e["need"]).all()
            for z in ("supply", "need") + (("rdp_pct", "rup_pct", "mic_n") if s == "S0" else ()): out[f"{p}__{s}__{z}"] = e[z]
    # whole pool: does any ration meet the nine rows, MP, or both?
    loss = np.column_stack([loss_flags(q, t, c.spec)["loss"] for q in c.q]).astype(bool); ok9 = ~loss
    for p, A in acts.items(): assert np.array_equal(loss[np.arange(n), A], out[p + "__failure"]), "pool flags differ from saved flags"
    short = np.empty((n, len(c.q)), bool)
    for lo in range(0, n, 250):
        h = slice(lo, lo + 250); I = mp.intakes(c.q[None] * d[h, None], CP[h, None], NDF[h, None], ST[h, None], k); e = mp.evaluate(I, an); short[h] = e["supply"] < e["need"] - 1e-6
    for p, A in acts.items(): assert np.array_equal(short[np.arange(n), A], out[p + "__S0__supply"] < out[p + "__S0__need"] - 1e-6)
    out.update(pool_nine=~ok9.any(1), pool_mp=short.all(1), pool_both=~(ok9 & ~short).any(1))
    (H / "runs").mkdir(exist_ok=True); np.savez_compressed(H / "runs" / f"{ident}.npz", **out); return ident
if __name__ == "__main__":
    reg = json.loads((H / "REGISTRATION.json").read_text()); assert all(sha(H / k) == v for k, v in reg["sha256"].items()); assert not (H / "runs").exists(), "no overwrite"
    t = time.time()
    with ProcessPoolExecutor(6) as ex:
        for x in ex.map(job, rc.CELLS): print(x, round(time.time() - t), "s", flush=True)
