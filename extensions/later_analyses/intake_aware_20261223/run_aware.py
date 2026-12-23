import hashlib, json, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
import aware as aw
from scipy.stats import beta
rc, H = aw.rc, aw.H; PREV = aw.W / "incomplete_intake_20261223/runs"
SC = {f"{o}_{int(m*100)}": (m, 1. if o == "plan" else 1 / (1 - m)) for o in ("plan", "comp") for m in (.02, .05, .10)}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def saved_r(i, m): return np.load(PREV / i / f"U{int(m*100)}.npz")["refusal"]
def train_r(i, n, m):
    u = np.random.Generator(np.random.PCG64(int(hashlib.sha256(f"intake-aware-train-20261223|{i}".encode()).hexdigest(), 16) % 2**128)).random(n)
    k = m * (1 - m) / (aw.CV * m) ** 2 - 1; return beta.ppf(u, m * k, (1 - m) * k)
def select(i, rule):
    c = rc.load_cell(i); t, z, _ = rc.parent_saved_test(c); o, v = aw.inputs(c, t, z, rule); S = np.load(c.formal_dir / "restricted/test_assignments.npz")["Q2_" + rule]
    a, _ = aw.choose(c, o, v, 1., 0., 0.); assert np.array_equal(a, S), "zero-refusal gate failed"
    out, nf = {}, {}
    for s, (m, lam) in SC.items(): out[s], nf[s] = aw.choose(c, o, v, lam, m, aw.CV * m)
    np.savez_compressed(H / "runs" / f"{i}__select__{rule}.npz", unaware=S, **out); return "select", i, rule, nf
def loss(i, s):
    m, lam = SC[s]; c = rc.load_cell(i); t, _, _ = rc.parent_saved_test(c); L = aw.losses(c, aw.refused(c, t, saved_r(i, m), s), lam)
    b = c.cfg["parent_bindings"][c.cell["parent_key"]]; _, tr, _ = rc.rm.decode_parent(aw.Path(b["path"]), b, c.DrawSet)
    T = aw.losses(c, aw.refused(c, tr, train_r(i, tr.n_draws, m), s), lam).sum(0); fit = min(range(len(T)), key=lambda a: (int(T[a]), float(c.costs[a]), c.fr["keys"][a]))
    np.savez_compressed(H / "runs" / f"{i}__loss__{s}.npz", loss=np.packbits(L, axis=0), n=len(L), train_failures=T, refitted=fit); return "loss", i, s, int(fit)
if __name__ == "__main__":
    reg = json.loads((H / "REGISTRATION.json").read_text()); assert all(sha(H / k) == v for k, v in reg["sha256"].items()); (H / "runs").mkdir(); t = time.time(); log = []
    with ProcessPoolExecutor(12) as ex:
        F = [ex.submit(select, i, r) for r in aw.RULES for i in rc.CELLS] + [ex.submit(loss, i, s) for s in SC for i in rc.CELLS]
        for f in as_completed(F): x = f.result(); log.append(x); print(round(time.time() - t), x[0], x[1][11:], x[2], x[3], flush=True)
    rc.write_json(H / "run_log.json", log)
