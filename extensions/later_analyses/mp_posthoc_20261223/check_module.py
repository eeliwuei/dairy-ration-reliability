import json, sys; sys.dont_write_bytecode = True
from pathlib import Path
H = Path(__file__).absolute().parent; sys.path.insert(0, str(H))
import numpy as np, mp, pkg_common as P
z = np.load(H / "restricted_check_states.npz"); ing = [str(i) for i in z["ingredients"]]; x, th = z["x"], z["theta"]
R = [P.run(ing, a, t) for a, t in zip(x, th)]; g = lambda k: np.array([r[k] for r in R])
assert np.ptp(g("Body_NPgain_g")) < 1e-9 and np.ptp(g("Gest_NPuse_g")) < 1e-9
animal = dict(BW=700., milk_np=float(R[0]["Trg_Mlk_NP_g"]), body_np=float(R[0]["Body_NPgain_g"]), gest_np=float(R[0]["Gest_NPuse_g"])); (H / "animal_constants.json").write_text(json.dumps(animal, indent=1))
k = mp.feed_constants({c: [P.FEEDS[i][c] for i in ing] for c in P.FEEDS[ing[0]] if c != "Fd_Name"}); I = mp.intakes(x, th[..., 0], th[..., 1], th[..., 2], k); e = mp.evaluate(I, animal)
for a, b in (("supply", "An_MPIn_g"), ("need", "An_MPuse_g_Trg"), ("mic_n", "Du_MiN_g"), ("rdp_pct", "An_RDP")): print(a, "max abs difference", np.abs(e[a] - g(b)).max())
print("animal constants", animal, "| n", len(x)); assert np.abs(e["supply"] - g("An_MPIn_g")).max() < 1e-6 and np.abs(e["need"] - g("An_MPuse_g_Trg")).max() < 1e-6
