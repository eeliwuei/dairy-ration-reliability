"""Canonical nine-row re-evaluation of every informed choice (S0) and export of a random sample for the published software."""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, mpscore as M
rc, H = M.rc, M.H
def job(i):
    c = rc.load_cell(i); t, _, _ = rc.parent_saved_test(c); n = t.n_draws; r = np.arange(n); z = np.load(H / "runs" / f"{i}__loss.npz"); un = lambda k: np.unpackbits(z[k], axis=0, count=n).astype(bool); nine, sh = un("nine"), un("short_S0")
    sel = {}; [sel.update(np.load(f)) for f in sorted((H / "runs").glob(f"{i}__select__*.npz"))]; rng = np.random.default_rng(int(i[-1]) + 10 * (i[11] == "c")); X = {}; m = 0
    for p in rc.POLICIES:
        A = sel[p + "__S0"]; F = rc.evaluate(c, t, A)["failure"]; assert np.array_equal(F, nine[r, A]), (i, p); m += n; s = rng.choice(n, 20, replace=False); X |= {f"{p}|x": c.q[A[s]] * t.d[s], f"{p}|th": t.theta[s], f"{p}|short": sh[s, A[s]]}
    # independent test of the MP tail: simulated P(short | observed composition) with hidden DM ~ N(mu, sd) for ideal observation
    k = M.consts(c); ix = [c.nutrients.index(v) for v in ("CP", "NDF", "starch")]; e = []
    for s in rng.choice(n, 40, replace=False):
        q = c.q[[rng.integers(len(c.q))]]; co = t.theta[[s]][:, :, ix]; p = M.mp_tail(co, np.zeros_like(co), q, c.dm_mean, c.dm_sd, k, {})[0][0, 0]; d = rng.normal(c.dm_mean, c.dm_sd, (20000, len(c.dm_mean))); I = M.mp.intakes(q * d, co[0, None, :, 0], co[0, None, :, 1], co[0, None, :, 2], k); v = M.mp.evaluate(I, M.AN); e.append(abs(p - (v["supply"] < v["need"] - 1e-6).mean()))
    X["ing"] = np.array(c.ingredients); np.savez(H / f"restricted_verify_{i}.npz", **X); return m, max(e), float(np.mean(e))
if __name__ == "__main__":
    with ProcessPoolExecutor(6) as ex: R = list(ex.map(job, rc.CELLS))
    print("canonical nine-row verdicts of informed choices identical:", sum(x[0] for x in R), "| MP tail v. simulation (240 pairs): max abs error", round(max(x[1] for x in R), 4), "mean", round(np.mean([x[2] for x in R]), 4))
