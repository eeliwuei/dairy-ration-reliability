"""Independent check. (1) aware ideal-observation score rebuilt from canonical margins with numerical DM gradients and the full covariance
matrix; (2) pool floor and refitted-ration losses rebuilt with the canonical evaluator; (3) post hoc: does the score or its normal shape limit the rule?"""
from concurrent.futures import ProcessPoolExecutor
import numpy as np, aware as aw
from scipy.stats import norm
from run_aware import SC, saved_r, train_r
rc = aw.rc
def ds(t, th, d): return aw.rc_ds(t, th, d)
def job(a):
    i, s = a; m, lam = SC[s]; sd_r = .74 * m; c = rc.load_cell(i); t, _, _ = rc.parent_saved_test(c); I = len(c.ingredients); g = np.random.default_rng(11); ev = next(e for e in c.spec.events if e.event_id == rc.rm.EVENT)
    mk = lambda th, d: c.DrawSet(th, d, t.stream, "verify", t.model_id, t.model_fingerprint, t.ingredient_ids, t.nutrient_ids, t.is_synthetic)
    mu, sd = c.dm_mean, c.dm_sd; C = ((1 - m) ** 2 + sd_r ** 2) * np.diag(sd ** 2) + sd_r ** 2 * np.outer(mu, mu); x0 = (1 - m) * mu; h = 1e-5
    ix = np.sort(g.choice(t.n_draws, 8, replace=False)); D = np.vstack([x0] + [x0 + z * h * np.eye(I)[k] for k in range(I) for z in (1, -1)]); draw = mk(np.repeat(np.asarray(t.theta)[ix], len(D), 0), np.tile(D, (len(ix), 1)))
    tol = np.array([c.spec.energy.tolerance_mcal_d if e == c.spec.energy.constraint_id else c.spec.constraints.tol[list(c.spec.constraints.constraint_ids).index(e)] for e in ev.members]); sc = np.empty((len(ix), len(c.q)))
    for a, q in enumerate(c.q):
        M = rc.reference_arrays(lam * c.q, np.full(draw.n_draws, a), draw, c.spec, c.evaluate_reference)["margin"].reshape(len(ix), len(D), 9); G = (M[:, 1::2] - M[:, 2::2]) / (2 * h); V = np.einsum("sir,ij,sjr->sr", G, C, G); sc[:, a] = norm.cdf((-tol - M[:, 0]) / np.sqrt(V)).sum(1)
    ch = np.load(aw.H / "runs" / f"{i}__select__ideal_delta.npz")[s][ix]; gap = (sc[np.arange(len(ix)), ch] - sc.min(1)).max(); same = int((sc.argmin(1) == ch).sum())
    z = np.load(aw.H / "runs" / f"{i}__loss__{s}.npz"); L = np.unpackbits(z["loss"], axis=0, count=t.n_draws).astype(bool); al = np.flatnonzero(L.all(1)); js = np.r_[g.choice(al, 6, replace=False), g.choice(t.n_draws, 6, replace=False)]; dr = mk(np.asarray(t.theta)[js], np.asarray(t.d)[js] * (1 - saved_r(i, m)[js])[:, None])
    F = np.column_stack([rc.reference_arrays(lam * c.q, np.full(12, a), dr, c.spec, c.evaluate_reference)["failure"] for a in range(len(c.q))]); return i[11:], s, "chosen=argmin", same, "/", len(ix), "score gap", f"{gap:.1e}", "| loss cells equal", bool((F == L[js]).all()), F.size
if __name__ == "__main__":
    with ProcessPoolExecutor(8) as ex:
        for x in ex.map(job, [(i, s) for i in (rc.CELLS[1], rc.CELLS[5]) for s in ("plan_2", "plan_5", "plan_10", "comp_5")]): print(*x, flush=True)
