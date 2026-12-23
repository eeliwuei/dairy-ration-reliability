import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).absolute().parent; sys.path[:0] = [str(H.parent / "external_replay_20261220")]
import numpy as np, replay_common as rc
rng = np.random.default_rng(20261223); X = {}
for a, i in enumerate(rc.CELLS):
    c = rc.load_cell(i); t, _, _ = rc.parent_saved_test(c); z = np.load(H / "runs" / f"{i}.npz"); acts = dict(np.load(c.formal_dir / "restricted/test_assignments.npz")); acts["Q2_fixed"] = np.full(t.n_draws, c.fr["baselines"]["Q2"])
    for p in rc.POLICIES + ("Q2_fixed",):
        s = rng.choice(t.n_draws, 20, replace=False); k = f"{a}|{p}"; X[k + "|x"] = c.q[acts[p][s]] * t.d[s]; X[k + "|th"] = t.theta[s]; X[k + "|S"] = z[f"{p}__S0__supply"][s]; X[k + "|N"] = z[f"{p}__S0__need"][s]
    X[f"{a}|ing"] = np.array(c.ingredients)
np.savez(H / "restricted_verify_sample.npz", **X)
