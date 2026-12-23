"""Post-freeze exploratory arm; see ADDENDUM_scale_only.md. Reads the frozen directory, writes only here."""
import json, sys, time, hashlib
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).absolute().parent; ER = HERE.parent / "external_replay_20261220"; sys.path.insert(0, str(ER))
import numpy as np
import replay_common as rc, run_formal as rf
ident = sys.argv[1]; F = ER / "formal" / ident; OUT = HERE / "runs" / ident
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
reg = json.loads((HERE / "REGISTRATION.json").read_text())
assert all(sha(HERE / k) == v for k, v in reg["sha256"].items()), "addendum or script changed after registration"
assert not OUT.exists(), "existing run is never overwritten"
t0 = time.time(); rec, roots, K = rf.check_frozen(); dm, ca, p = rf.farm_days(); assert K == 10000
c = rc.load_cell(ident); meta = json.loads((F / "plan_meta.json").read_text())
base = c.world.draw(c.RandomStreams(int(roots[f"{ident}::state"])), "test", K, 0)
assert base.fingerprint == meta["base_fingerprint"], "state fingerprint differs"
truth = rc.observe(base); z = np.random.Generator(np.random.PCG64(int(roots[f"{ident}::noise"]))).standard_normal(truth.theta.shape)
noisy = rc.noisy_observations(c, truth, z)
a, fb = rc.select(c, truth, noisy, *rc.moments(c))[:2]
with np.load(F / "T_arm1_f3w2d1.npz") as s:
    for pol in rc.POLICIES:
        old = s[pol + "__action"]; assert np.array_equal(old, a[pol][:len(old)]), f"T not reproduced: {pol}"
print("T reproduced for all rules", round(time.time() - t0), "s", flush=True)
a, fb = rc.select(c, truth, noisy, *rc.moments(c, corn_sd=rf.SD_H))[:2]
OUT.mkdir(parents=True)
for day in sorted(k for k in dm if k[1] == 2):
    test = rc.with_replacement(c, base, f"T-short|arm1|{day}", corn_dm=dm[day])
    np.savez_compressed(OUT / f"T-short_arm1_f{day[0]}w{day[1]}d{day[2]}.npz", **rf.outcomes(c, test, a, fb, K, rf.K_REST))
rc.write_json(OUT / "DONE.json", dict(identity=ident, fingerprint_match=True, T_actions_reproduced=True, n_files=len(list(OUT.glob("*.npz"))), elapsed_s=round(time.time() - t0)))
print("done", round(time.time() - t0), "s", flush=True)
