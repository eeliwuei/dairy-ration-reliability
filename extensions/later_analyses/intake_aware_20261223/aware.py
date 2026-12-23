"""Refusal-aware scoring. Hidden DM of ingredient i becomes (1-r) d_i with r common to all ingredients:
mean (1-m) mu_i, covariance ((1-m)^2+s^2) diag(sd^2) + s^2 mu mu'. Nine marginal normal tails are summed as in the parent scorer."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).absolute().parent; W = H.parent
sys.path.insert(0, str(W / "external_replay_20261220"))
import numpy as np
import replay_common as rc
import common; common.configure_repo(rc.REPO)
import uncertain_delta as ud
from model import NutrientObservation, nonenergy_margin_gradient, energy_dm_gradient, choose_from_scores, observe
from ration_reliability.datamodel import ConstraintKind
from fast_energy import loss_flags
CV = .74
RULES = {"ideal_delta": None, "postUA_0p1": .1, "postUA_0p5": .5}

def scores(obs, var, qs, spec, mu, sd, m, s):
    p = ud.prepare(obs, var, spec, (1 - m) * mu, sd * ((1 - m) ** 2 + s * s) ** .5); out = np.empty((obs.n_states, len(qs)))
    for a, q in enumerate(qs):
        g, G, ok = nonenergy_margin_gradient(q, p["md"], p["rows"], p["non"])
        V = np.sum((G * p["dm_sd"][None, None, :]) ** 2, axis=2) + s * s * np.sum(G * mu[None, None, :], axis=2) ** 2
        x = q * p["dm_mean"]; T = np.einsum("bri,i->br", p["non_var_coeff"], x * x, optimize=False)
        for r, k in enumerate(p["rows"].kinds):
            if k is ConstraintKind.CONCENTRATION: T[:, r] /= x.sum() ** 2
        n, nv = ud.tails(g, V + T, ok, p["tol"][:-1])
        g, G, ok = energy_dm_gradient(q, p["md"], spec.energy, p["energy"]); T, tv = ud.energy_theta_variance(q, p)
        V = np.sum((G * p["dm_sd"][None, :]) ** 2, axis=1) + s * s * np.sum(G * mu[None, :], axis=1) ** 2
        e, ev = ud.tails(g, V + T, ok & tv, p["tol"][-1])
        z = np.c_[n, e].sum(axis=1); out[:, a] = np.where(nv.all(axis=1) & ev & np.isfinite(z), z, np.inf)
    return out

def inputs(c, test, z, rule):
    k = RULES[rule]; o = observe(test)
    if k is None: return o, np.where(np.isnan(o.theta), np.nan, 0.)
    mom = c.post.transform(NutrientObservation(rc.noisy_observations(c, o, z)[k], o.ingredient_ids, o.nutrient_ids), k); return mom.observation, mom.variance

def choose(c, obs, var, lam, m, s, chunk=500):
    Q2 = np.asarray(c.fr["menus"]["Q2"], int); q, cost, keys = lam * c.q[Q2], c.costs[Q2], [c.fr["keys"][j] for j in Q2]
    base = int(np.flatnonzero(Q2 == c.fr["baselines"]["Q2"])[0]); A = np.empty(obs.n_states, int); nf = 0
    for lo in range(0, len(A), chunk):
        h = slice(lo, lo + chunk); o = NutrientObservation(obs.theta[h], obs.ingredient_ids, obs.nutrient_ids)
        a, f = choose_from_scores(scores(o, var[h], q, c.spec, c.dm_mean, c.dm_sd, m, s), cost, keys, base); A[h] = Q2[a]; nf += int(f.sum())
    return A, nf

def refused(c, t, r, tag):
    return c.DrawSet(np.asarray(t.theta), np.asarray(t.d) * (1 - r)[:, None], t.stream, f"{t.stream_id}|{tag}", t.model_id, t.model_fingerprint, t.ingredient_ids, t.nutrient_ids, t.is_synthetic)

def losses(c, draw, lam): return np.column_stack([loss_flags(lam * q, draw, c.spec)["loss"] for q in c.q])
