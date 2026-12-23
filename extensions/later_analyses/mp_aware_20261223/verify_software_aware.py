import sys; sys.dont_write_bytecode = True
from pathlib import Path
H = Path(__file__).absolute().parent; sys.path.insert(0, str(H.parent / "mp_posthoc_20261223"))
import numpy as np, pkg_common as P
n = bad = 0
for f in sorted(H.glob("restricted_verify_*.npz")):
    z = np.load(f); ing = [str(v) for v in z["ing"]]
    for k in z.files:
        if k.endswith("|x"):
            for x, t, s in zip(z[k], z[k[:-1] + "th"], z[k[:-1] + "short"]): r = P.run(ing, x, t); n += 1; bad += (r["An_MPIn_g"] < r["An_MPuse_g_Trg"] - 1e-6) != bool(s)
print(f"{n} informed choices re-run in nasem_dairy 1.0.2: verdict disagreements {bad}")
