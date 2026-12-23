import hashlib, json, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
import mpscore as M
from fast_energy import loss_flags
from model import NutrientObservation, choose_from_scores, observe
aw, rc, H = M.aw, M.rc, M.H; sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
LEV = {"0p1": .1, "0p5": .5}; KINDS = ("ideal", "raw_noise_0p1", "raw_noise_0p5", "postmean_0p1", "postmean_0p5", "postUA_0p1", "postUA_0p5")
def obs(c, t, z, kind):
    o = observe(t); zero = lambda x: np.where(np.isnan(x.theta), np.nan, 0.)
    if kind == "ideal": return o, zero(o)
    l = LEV[kind[-3:]]; r = NutrientObservation(rc.noisy_observations(c, o, z)[l], o.ingredient_ids, o.nutrient_ids)
    if kind.startswith("raw"): return r, zero(r)
    m = c.post.transform(r, l); return m.observation, (m.variance if kind.startswith("postUA") else zero(m.observation))
def select(i, kind):
    c = rc.load_cell(i); t, z, _ = rc.parent_saved_test(c); o, v = obs(c, t, z, kind); k = M.consts(c); ix = [o.nutrient_ids.index(n) for n in ("CP", "NDF", "starch")]; S = np.load(c.formal_dir / "restricted/test_assignments.npz")
    pools = ("Q2", "Q3") if kind == "ideal" or kind.startswith("postUA") else ("Q3",); out = {}
    big = np.asarray(c.fr["menus"][pools[0]], int); pos = {p: np.array([int(np.flatnonzero(big == a)[0]) for a in c.fr["menus"][p]]) for p in pools}; idx = {p: np.asarray(c.fr["menus"][p], int) for p in pools}
    name = lambda p: f"{p}_ideal_delta" if kind == "ideal" else f"{p}_{kind}"; n = t.n_draws; A = {(p, s): np.empty(n, int) for p in pools for s in ("NONE",) + tuple(M.SET)}; assert np.isfinite(o.theta[:, :, ix]).all()
    for lo in range(0, n, 500):
        h = slice(lo, lo + 500); so = NutrientObservation(o.theta[h], o.ingredient_ids, o.nutrient_ids); base = aw.scores(so, v[h], c.q[big], c.spec, c.dm_mean, c.dm_sd, 0., 0.)
        for s in ("NONE",) + tuple(M.SET):
            sc = base if s == "NONE" else base + M.mp_tail(o.theta[h][:, :, ix], np.nan_to_num(v[h][:, :, ix]), c.q[big], c.dm_mean, c.dm_sd, k, M.SET[s])[0]
            for p in pools:
                b = int(np.flatnonzero(idx[p] == c.fr["baselines"][p])[0]); a, _ = choose_from_scores(sc[:, pos[p]], c.costs[idx[p]], [c.fr["keys"][j] for j in idx[p]], b); A[p, s][h] = idx[p][a]
    for (p, s), a in A.items():
        if s == "NONE": assert np.array_equal(a, S[name(p)]), f"saved choice not reproduced {i} {name(p)}: {(a != S[name(p)]).sum()}"
        else: out[f"{name(p)}__{s}"] = a
    np.savez_compressed(H / "runs" / f"{i}__select__{kind}.npz", **out); return "select", i, kind
def short_all(c, t, k):
    th, d = np.asarray(t.theta, float), np.asarray(t.d, float); co = th[:, :, [c.nutrients.index(n) for n in ("CP", "NDF", "starch")]]; out = {s: np.empty((t.n_draws, len(c.q)), bool) for s in M.SET}
    for lo in range(0, t.n_draws, 500):
        h = slice(lo, lo + 500); per = {s: d[h] * (w[0][None] + sum(co[h][..., j] * w[j + 1][None] for j in range(3))) for s, w in M.weights(k).items()}; I = {s: per[s] @ c.q.T for s in M.KEYS}
        for s, o in M.SET.items(): out[s][h] = M.margin(I, o) < -1e-6
    return out
def loss(i, _):
    c = rc.load_cell(i); k = M.consts(c); t, _, _ = rc.parent_saved_test(c); b = c.cfg["parent_bindings"][c.cell["parent_key"]]; _, tr, _ = rc.rm.decode_parent(aw.Path(b["path"]), b, c.DrawSet); out = {}
    N = {w: np.column_stack([loss_flags(q, x, c.spec)["loss"] for q in c.q]).astype(bool) for w, x in (("test", t), ("train", tr))}; Sx = {"test": short_all(c, t, k), "train": short_all(c, tr, k)}
    out["nine"] = np.packbits(N["test"], axis=0); out["n"] = t.n_draws
    for s in M.SET:
        out[f"short_{s}"] = np.packbits(Sx["test"][s], axis=0); T = (N["train"] | Sx["train"][s]).sum(0); out[f"fit_{s}"] = min(range(len(T)), key=lambda a: (int(T[a]), float(c.costs[a]), c.fr["keys"][a]))
    np.savez_compressed(H / "runs" / f"{i}__loss.npz", **out); return "loss", i, ""
def gradient_check():
    c = rc.load_cell(rc.CELLS[3]); t, _, _ = rc.parent_saved_test(c); k = M.consts(c); ix = [c.nutrients.index(n) for n in ("CP", "NDF", "starch")]; rng = np.random.default_rng(2); worst = 0.
    for a in rng.choice(len(c.q), 25):
        q, co = c.q[[a]], t.theta[[rng.integers(t.n_draws)]][:, :, ix]; n = q.shape[1]; var = np.zeros_like(co); zero = np.zeros(n); g = lambda C, mu: M.mp_tail(C, var, q, mu, zero, k, {})[1][0, 0]
        for i in range(n):
            e = np.zeros(n); e[i] = 1e-5; num = (g(co, c.dm_mean + e) - g(co, c.dm_mean - e)) / 2e-5; an = M.mp_tail(co, var, q, c.dm_mean, (e > 0) * 1., k, {})[2][0, 0] ** .5; worst = max(worst, abs(an - abs(num)) / max(1., abs(num)))
            for j in range(3):
                C = np.zeros_like(co); C[0, i, j] = 1e-6; num = (g(co + C, c.dm_mean) - g(co - C, c.dm_mean)) / 2e-6; an = M.mp_tail(co, (C > 0) * 1., q, c.dm_mean, zero, k, {})[2][0, 0] ** .5; worst = max(worst, abs(an - abs(num)) / max(1., abs(num)))
    assert worst < 1e-5, worst; return worst
if __name__ == "__main__":
    reg = json.loads((H / "REGISTRATION.json").read_text()); assert all(sha(H / k) == v for k, v in reg["sha256"].items()); t = time.time(); print("gradient check, worst relative error", gradient_check(), flush=True); (H / "runs").mkdir()
    with ProcessPoolExecutor(12) as ex:
        F = [ex.submit(select, i, r) for r in KINDS for i in rc.CELLS] + [ex.submit(loss, i, 0) for i in rc.CELLS]
        for f in as_completed(F): x = f.result(); print(round(time.time() - t), *x, flush=True)
