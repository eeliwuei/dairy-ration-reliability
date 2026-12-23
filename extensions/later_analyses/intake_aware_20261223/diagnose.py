"""POST HOC, not registered. For the ideal observation, average failure over simulated DM and refusals (true Beta and normal) for a sample of states:
a rule that minimises joint failure directly versus the summed-tail rule."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np, aware as aw
from run_aware import SC, saved_r, train_r
rc = aw.rc
def job(a):
    i, s = a; m, lam = SC[s]; c = rc.load_cell(i); t, _, _ = rc.parent_saved_test(c); b = c.cfg["parent_bindings"][c.cell["parent_key"]]; _, tr, _ = rc.rm.decode_parent(aw.Path(b["path"]), b, c.DrawSet)
    g = np.random.default_rng(5); ix = np.sort(g.choice(t.n_draws, 150, replace=False)); K = 128; r = train_r(i, 4000, m); D = np.asarray(tr.d)[g.integers(0, 4000, (150, K))] * (1 - g.choice(r, (150, K)))[:, :, None]
    dr = c.DrawSet(np.repeat(np.asarray(t.theta)[ix], K, 0), D.reshape(-1, D.shape[2]), t.stream, "diag", t.model_id, t.model_fingerprint, t.ingredient_ids, t.nutrient_ids, t.is_synthetic)
    J = np.column_stack([aw.loss_flags(lam * q, dr, c.spec)["loss"].reshape(150, K)[:, :].reshape(150, K) for q in c.q]).reshape(150, len(c.q), K)
    a, e = J[:, :, :64].mean(2), J[:, :, 64:].mean(2); k = np.arange(150); joint = a.argmin(1); ch = np.load(aw.H / "runs" / f"{i}__select__ideal_delta.npz")[s][ix]; fit = int(np.load(aw.H / "runs" / f"{i}__loss__{s}.npz")["refitted"])
    d = 100 * (e[k, joint] - e[k, ch]); return i[11:], s, "expected failure: summed-tail rule", round(100 * e[k, ch].mean(), 1), "joint-failure rule", round(100 * e[k, joint].mean(), 1), "fixed", round(100 * e[:, fit].mean(), 1), "| joint-summed", round(d.mean(), 1), "se", round(d.std() / 150 ** .5, 1)
if __name__ == "__main__":
    with ProcessPoolExecutor(8) as ex:
        for x in ex.map(job, [(i, s) for i in (rc.CELLS[1], rc.CELLS[4]) for s in ("plan_2", "plan_5", "plan_10", "comp_5")]): print(*x, flush=True)
