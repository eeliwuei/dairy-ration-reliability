import sys; sys.dont_write_bytecode = True
from pathlib import Path
H = Path(__file__).absolute().parent; sys.path.insert(0, str(H))
import numpy as np, pkg_common as P
z = np.load(H / "restricted_verify_sample.npz"); n = 0; ds = dn = 0.; mis = 0
for k in z.files:
    if not k.endswith("|x"): continue
    b = k[:-2]; ing = [str(v) for v in z[b.split("|")[0] + "|ing"]]
    for x, t, S, N in zip(z[k], z[b + "|th"], z[b + "|S"], z[b + "|N"]):
        r = P.run(ing, x, t); ds = max(ds, abs(r["An_MPIn_g"] - S)); dn = max(dn, abs(r["An_MPuse_g_Trg"] - N)); mis += (r["An_MPIn_g"] < r["An_MPuse_g_Trg"] - 1e-6) != (S < N - 1e-6); n += 1
print(f"{n} saved choices re-run in nasem_dairy 1.0.2: max |supply diff| {ds:.2e} g/d, max |need diff| {dn:.2e} g/d, short/not-short disagreements {mis}")
