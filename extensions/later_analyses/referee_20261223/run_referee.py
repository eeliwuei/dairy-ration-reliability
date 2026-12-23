import hashlib, json, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
sys.dont_write_bytecode = True
R = Path(__file__).absolute().parent; W = R.parent; sys.path.insert(0, str(W / "mp_aware_20261223"))
import numpy as np
import run_mp_aware as P
M, rc, aw = P.M, P.rc, P.aw
from posterior import BoundedGaussianPosterior
M0 = json.loads((W / "manuscript_aps_draft_20261222/m0_cost_ratios.json").read_text())["M0_cost_usd_per_head_d"]
SIZES = (10, 20, 40, 80, 160, 320); CAPS = tuple(round(1.02 + .02 * j, 2) for j in range(8)); FINE = tuple(round(1 + .005 * j, 3) for j in range(61))
bits = lambda f, k, n=20000: np.unpackbits(f[k], axis=0, count=n).astype(bool)
def train(c): b = c.cfg["parent_bindings"][c.cell["parent_key"]]; return rc.rm.decode_parent(aw.Path(b["path"]), b, c.DrawSet)[1]
def obs(c, t, z, kind):
    if kind.startswith("rawvar"):
        o, _ = P.obs(c, t, z, "raw_noise_" + kind[-3:]); return o, np.where(np.isnan(o.theta), np.nan, (P.LEV[kind[-3:]] * c.post.sd[None]) ** 2)
    if kind.startswith("mis"):
        o, _ = P.obs(c, t, z, "raw_noise_0p5"); m = BoundedGaussianPosterior(P.observe(train(c)), multipliers=(.25, 1.)).transform(o, {"mis0p25": .25, "mis1p0": 1.}[kind]); return m.observation, m.variance
    return P.obs(c, t, z, kind)
def score(c, o, v, sd, mp=True, chunk=500):
    ix = [o.nutrient_ids.index(n) for n in ("CP", "NDF", "starch")]; k = M.consts(c); Q2 = np.asarray(c.fr["menus"]["Q2"], int); a, b = [], []
    for lo in range(0, len(o.theta), chunk):
        h = slice(lo, lo + chunk); s = aw.scores(P.NutrientObservation(o.theta[h], o.ingredient_ids, o.nutrient_ids), v[h], c.q[Q2], c.spec, c.dm_mean, sd, 0., 0.); a.append(s)
        if mp: b.append(s + M.mp_tail(o.theta[h][:, :, ix], np.nan_to_num(v[h][:, :, ix]), c.q[Q2], c.dm_mean, sd, k, {})[0])
    return np.concatenate(a), (np.concatenate(b) if mp else None)
def pick(c, S, sub):
    """sub: positions within Q2; returns global ration indices"""
    Q2 = np.asarray(c.fr["menus"]["Q2"], int); g = Q2[sub]; b = np.flatnonzero(g == c.fr["baselines"]["Q2"]); return g[P.choose_from_scores(S[:, sub], c.costs[g], [c.fr["keys"][j] for j in g], int(b[0]) if len(b) else 0)[0]]
def select(i, kind):
    c = rc.load_cell(i); t, z, _ = rc.parent_saved_test(c); o, v = obs(c, t, z, kind); S = dict(zip(("NINE", "MP"), score(c, o, v, c.dm_sd))); Q2 = np.asarray(c.fr["menus"]["Q2"], int); Q3 = np.asarray(c.fr["menus"]["Q3"], int); p3 = np.array([int(np.flatnonzero(Q2 == a)[0]) for a in Q3]); all2 = np.arange(len(Q2)); out = {}
    for e in S: out[f"Q2__{e}"], out[f"Q3__{e}"] = pick(c, S[e], all2), pick(c, S[e], p3)
    old = np.load(c.formal_dir / "restricted/test_assignments.npz")
    for p in ("Q2", "Q3"):
        n = f"{p}_ideal_delta" if kind == "ideal" else f"{p}_{kind}"
        if n in old.files: assert np.array_equal(old[n], out[p + "__NINE"]), n
    if kind in ("ideal", "postUA_0p5"):
        g = np.random.default_rng(20261223)
        for m in SIZES:
            for r in range(20): out[f"sub_{m}_{r}"] = pick(c, S["NINE"], np.sort(g.choice(len(Q2), m, replace=False)))
        ref = M0[i[11].upper()]
        for q, pos in (("Q2", all2), ("Q3", p3)):
            for x in CAPS:
                s = pos[c.costs[Q2[pos]] <= x * ref + 1e-9]
                if len(s): out[f"cap_{q}_{x}"] = pick(c, S["NINE"], s)
        tgt = c.costs[out["Q3__NINE"]].mean(); best = None
        for x in FINE:
            s = all2[c.costs[Q2] <= x * ref + 1e-9]
            if len(s):
                a = pick(c, S["NINE"], s)
                if c.costs[a].mean() <= tgt: best = (x, a)
        if best: out["matched"], out["matched_cap"] = best[1], best[0]
        if kind == "ideal":
            tr = train(c); ot = P.observe(tr); a = pick(c, score(c, ot, np.where(np.isnan(ot.theta), np.nan, 0.), c.dm_sd, mp=False)[0], all2); n = np.bincount(a, minlength=len(c.q))[Q2]; top = np.sort(np.argsort(-n, kind="stable")[:len(Q3)]); out["scorepool"] = pick(c, S["NINE"], top); out["scorepool_ids"] = Q2[top]
    np.savez_compressed(R / "runs" / f"{i}__select__{kind}.npz", **out); return i, kind
def fixdm(c, t, which):
    d = np.array(t.d, float)
    if which == "all": d[:] = c.dm_mean
    else: d[:, c.corn] = c.dm_mean[c.corn]
    return c.DrawSet(np.asarray(t.theta), d, t.stream, f"{t.stream_id}|dmcorr_{which}", t.model_id, t.model_fingerprint, t.ingredient_ids, t.nutrient_ids, t.is_synthetic)
def dmcorr(i, which):
    c = rc.load_cell(i); t, z, _ = rc.parent_saved_test(c); x = fixdm(c, t, which); sd = c.dm_sd.copy(); sd[slice(None) if which == "all" else c.corn] = 0.; out = {}
    out["nine"] = np.packbits(np.column_stack([P.loss_flags(q, x, c.spec)["loss"] for q in c.q]).astype(bool), axis=0); out["short_S0"] = np.packbits(P.short_all(c, x, M.consts(c))["S0"], axis=0)
    for kind in ("ideal", "postUA_0p1", "postUA_0p5"):
        S = score(c, *P.obs(c, t, z, kind), sd); out[kind + "__NINE"], out[kind + "__MP"] = [pick(c, s, np.arange(s.shape[1])) for s in S]
    np.savez_compressed(R / "runs" / f"{i}__dmcorr__{which}.npz", **out); return i, "dmcorr", which
def tolerance(i, _):
    sys.path.insert(0, str(W / "revision_round3_20261002/severity"))
    import run_saved_severity as SV
    c = rc.load_cell(i); t, _, _ = rc.parent_saved_test(c); A = np.load(c.formal_dir / "restricted/test_assignments.npz"); k = c.spec.constraints; ev = next(e for e in c.spec.events if e.event_id == rc.rm.EVENT).members; rules = {s.constraint_id if hasattr(s, "constraint_id") else s.cid: s for s in k.specs} if not isinstance(k.specs, dict) else k.specs; out = {}
    from types import SimpleNamespace as NS
    b = {cid: NS(bound=float(k.bound[k.constraint_ids.index(cid)]), constraint_id=cid, id=cid) for cid in ev}
    for p in list(rc.POLICIES) + ["Q2_fixed"]:
        a = A[p]; e = rc.evaluate(c, t, a); D = e["supplied_dm_kg_d"]; sh = np.zeros((t.n_draws, 9))
        for j, cid in enumerate(ev):
            den = np.full(len(D), c.spec.energy.requirement_mcal_d) if "NEL" in cid else b[cid].bound + .9 * D if cid == "PN-CA-ABS" else b[cid].bound + D if cid == "PN-P-ABS" else np.full(len(D), abs(b[cid].bound)); assert (den > 0).all()
            sh[:, j] = np.maximum(0, -np.nan_to_num(e["margin"][:, j])) / den
        for x in (0, 1, 2, 5): out[f"{p}__{x}"] = np.packbits(e["unknown"] | ((e["row_violated"] & (100 * sh > x)).any(1)))
        assert np.array_equal(np.unpackbits(out[p + "__0"]).astype(bool)[:t.n_draws], e["failure"])
    np.savez_compressed(R / "runs" / f"{i}__tolerance.npz", **out); return i, "tolerance"
def direct(i, s):
    from run_aware import SC, train_r
    m, lam = SC[s]; c = rc.load_cell(i); t, _, _ = rc.parent_saved_test(c); tr = train(c); g = np.random.default_rng(7); n, K = 60, 1024; ix = np.sort(g.choice(t.n_draws, n, replace=False)); r = train_r(i, 4000, m); D = np.asarray(tr.d)[g.integers(0, 4000, (n, K))] * (1 - g.choice(r, (n, K)))[:, :, None]
    dr = c.DrawSet(np.repeat(np.asarray(t.theta)[ix], K, 0), D.reshape(-1, D.shape[2]), t.stream, "diag", t.model_id, t.model_fingerprint, t.ingredient_ids, t.nutrient_ids, t.is_synthetic); Q2 = np.asarray(c.fr["menus"]["Q2"], int)
    J = np.stack([P.loss_flags(lam * c.q[a], dr, c.spec)["loss"].reshape(n, K) for a in Q2], 1); a, e = J[:, :, :512].mean(2), J[:, :, 512:].mean(2); k = np.arange(n); ch = np.load(aw.H / "runs" / f"{i}__select__ideal_delta.npz")[s][ix]; ch = np.searchsorted(Q2, ch) if (np.diff(Q2) > 0).all() else np.array([int(np.flatnonzero(Q2 == x)[0]) for x in ch]); d = 100 * (e[k, a.argmin(1)] - e[k, ch])
    (R / "runs" / f"{i}__direct__{s}.json").write_text(json.dumps(dict(cell=i, scenario=s, summed=100 * float(e[k, ch].mean()), joint=100 * float(e[k, a.argmin(1)].mean()), diff=float(d.mean()), se=float(d.std(ddof=1) / n ** .5)))); return i, "direct", s
KINDS = ("ideal", "raw_noise_0p1", "raw_noise_0p5", "postmean_0p1", "postmean_0p5", "postUA_0p1", "postUA_0p5", "rawvar_0p1", "rawvar_0p5", "mis0p25", "mis1p0")
if __name__ == "__main__":
    reg = json.loads((R / "REGISTRATION.json").read_text()); assert all(hashlib.sha256((R / k).read_bytes()).hexdigest() == v for k, v in reg["sha256"].items()); (R / "runs").mkdir(); t0 = time.time()
    with ProcessPoolExecutor(12) as ex:
        F = [ex.submit(select, i, k) for k in KINDS for i in rc.CELLS] + [ex.submit(dmcorr, i, w) for i in rc.CELLS for w in ("all", "corn")] + [ex.submit(tolerance, i, 0) for i in rc.CELLS] + [ex.submit(direct, i, s) for i in (rc.CELLS[1], rc.CELLS[4]) for s in ("plan_2", "plan_5", "comp_5")]
        for f in as_completed(F):
            try: print(round(time.time() - t0), *f.result(), flush=True)
            except Exception as e: print("FAILED", repr(e), flush=True)
