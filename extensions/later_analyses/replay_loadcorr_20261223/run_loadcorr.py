"""Load-corrected replay; see PROTOCOL_loadcorr.md. Reads frozen and earlier directories, writes only here."""
import hashlib, json, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).absolute().parent; W = HERE.parent; ER = W / "external_replay_20261220"; PH = W / "external_replay_posthoc_20261223"; sys.path.insert(0, str(ER))
import numpy as np
import replay_common as rc, run_formal as rf
ident = sys.argv[1]; F = ER / "formal" / ident; OUT = HERE / "runs" / ident; sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
reg = json.loads((HERE / "REGISTRATION.json").read_text()); assert all(sha(HERE / k) == v for k, v in reg["sha256"].items()), "changed after registration"
assert not OUT.exists(), "existing run is never overwritten"
t0 = time.time(); rec, roots, K = rf.check_frozen(); dm, _, _ = rf.farm_days(); c = rc.load_cell(ident); meta = json.loads((F / "plan_meta.json").read_text())
base = c.world.draw(c.RandomStreams(int(roots[f"{ident}::state"])), "test", K, 0); assert base.fingerprint == meta["base_fingerprint"]
days = sorted(k for k in dm if k[1] == 2); r1 = {f: float(np.mean([v for (g, w, _), v in dm.items() if g == f and w == 1])) for f in range(1, 10)}; mu = float(c.dm_mean[c.corn])
def load(p):
    with np.load(p) as z: return {q: z[q + "__action"] for q in rc.POLICIES}, {q: z[q + "__fallback"] for q in rc.POLICIES}
T = load(F / "T_arm1_f3w2d1.npz"); S = load(PH / "runs" / ident / "T-short_arm1_f3w2d1.npz"); fx = np.full(K, int(c.fr["baselines"]["Q2"]))
st = lambda tag, x: rc.with_replacement(c, base, tag, corn_dm=x)
with np.load(F / "T_arm1_f3w2d1.npz") as z:
    s = st("chk", dm[3, 2, 1]); p = "Q2_postUA_0p5"; assert np.array_equal(rc.evaluate(c, s, T[0][p])["failure"], z[p + "__failure"]), "T not reproduced"
q = c.q.copy(); L = mu / r1[3]; q[:, c.corn] *= L
a = rc.reference_arrays(q, T[0][p], s, c.spec, c.evaluate_reference); b = rc.evaluate(c, st("chk2", dm[3, 2, 1] * L), T[0][p])
ok = a["plan_domain_status"] == b["plan_domain_status"]; both = np.isfinite(a["margin"]) & np.isfinite(b["margin"])
assert np.abs(a["margin"] - b["margin"])[both].max() < 1e-9 and np.array_equal(a["failure"][ok], b["failure"][ok]) and np.array_equal(np.isfinite(a["margin"])[ok], np.isfinite(b["margin"])[ok]), "scaled amounts differ"
print("premise status differs in", int((~ok).sum()), "of", len(ok), "states of the direct check")
print("checks passed", round(time.time() - t0), "s", flush=True); OUT.mkdir(parents=True)
def save(name, s, arms):
    o = {}
    for tag, act in arms.items():
        if tag == "F": e = rc.evaluate(c, s, fx); o["F__failure"], o["F__row_violated"] = e["failure"], e["row_violated"]
        else: o.update({f"{tag}__{k}": v for k, v in rf.outcomes(c, s, *act, K, rf.K_REST).items() if k.split("__")[1] in ("failure", "row_violated")})
    np.savez_compressed(OUT / f"{name}.npz", **o)
for d in days:
    n = f"f{d[0]}w{d[1]}d{d[2]}"; x = dm[d] * mu / r1[d[0]]; assert x <= 1
    save("load_" + n, st("load" + n, x), {"T": T, "Ts": S, "F": 0}); save("plain_" + n, st("plain" + n, dm[d]), {"F": 0})
save("daily", st("daily", mu), {"T": T, "Ts": S, "F": 0})
rc.write_json(OUT / "DONE.json", dict(identity=ident, checks=True, load_factor={f: mu / v for f, v in r1.items()}, elapsed_s=round(time.time() - t0))); print("done", round(time.time() - t0), "s", flush=True)
