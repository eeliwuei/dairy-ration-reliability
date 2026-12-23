"""Second implementation (fast flags, amounts evaluated per distinct ration) v. saved failures; run after the main run."""
import sys, json; sys.dont_write_bytecode = True
from pathlib import Path
H = Path(__file__).absolute().parent; W = H.parent; sys.path[:0] = [str(W / "referee_20261223"), str(W / "external_replay_20261220")]
import numpy as np
from concurrent.futures import ProcessPoolExecutor
def one(i):
    import run_referee as R, run_formal as rf
    P, rc = R.P, R.rc; rec, roots, K = rf.check_frozen(); dm, _, _ = rf.farm_days(); c = rc.load_cell(i); b = c.world.draw(c.RandomStreams(int(roots[f"{i}::state"])), "test", K, 0); L = json.loads((H / "runs" / i / "DONE.json").read_text())["load_factor"]; n = m = 0
    fp = W / "external_replay_20261220/formal" / i / "T_arm1_f3w2d1.npz"; fs = W / "external_replay_posthoc_20261223/runs" / i / "T-short_arm1_f3w2d1.npz"
    J = np.arange(2000); bs = b.reordered(scenario_order=J)
    for d in ((3, 2, 1), (6, 2, 3), (9, 2, 5)):
        r1 = np.mean([v for k, v in dm.items() if k[0] == d[0] and k[1] == 1]); assert abs(L[str(d[0])] - c.dm_mean[c.corn] / r1) < 1e-12
        s = rc.with_replacement(c, bs, "x", corn_dm=dm[d] * c.dm_mean[c.corn] / r1); Z = np.load(H / "runs" / i / f"load_f{d[0]}w2d{d[2]}.npz")
        for t, p in (("T", fp), ("Ts", fs)):
            for pol in rc.PRIMARY:
                a = np.load(p)[pol + "__action"][:2000]; f = np.zeros(2000, bool)
                for u in np.unique(a): k = a == u; f[k] = np.asarray(P.loss_flags(c.q[u], s, c.spec)["loss"]).astype(bool)[k]
                n += 2000; m += int((f != Z[f"{t}__{pol}__failure"][:2000]).sum())
        f = np.asarray(P.loss_flags(c.q[c.fr["baselines"]["Q2"]], s, c.spec)["loss"]).astype(bool); n += 2000; m += int((f != Z["F__failure"][:2000]).sum())
    return i, n, m, {k: round(v, 3) for k, v in L.items()}
if __name__ == "__main__":
    with ProcessPoolExecutor(2) as e:
        for r in e.map(one, ("dev_case_v3a__SD-H0__C0__trainr0", "dev_case_v3c__SD-H0__C0__trainr1")): print(*r)
