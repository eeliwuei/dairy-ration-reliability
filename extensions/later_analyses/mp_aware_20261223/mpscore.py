import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).absolute().parent; sys.path[:0] = [str(H), str(H.parent / "intake_aware_20261223")]
import numpy as np, aware as aw, mp
rc, ud = aw.rc, aw.ud; AN = json.loads((H / "animal_constants.json").read_text()); FEED = json.loads((H / "restricted_feed_inputs.json").read_text())
SET = {"S0": {}, "EFF64": dict(eff=.64), "EFF74": dict(eff=.74)}; KEYS = ("D", "CP", "NDF", "ST", "ADF", "FNDF", "WET", "RUP_ch20", "ID_ch20")
def consts(c): return mp.feed_constants({z: [FEED[i][z] for i in c.ingredients] for z in FEED[c.ingredients[0]] if z != "Fd_Name"})
def weights(k):
    """intake sum s = sum_i x_i (w0_i + wCP_i CP_i + wNDF_i NDF_i + wST_i ST_i)"""
    n = len(k["forage"]); o, z = np.ones(n), np.zeros(n)
    return {"D": (o, z, z, z), "CP": (z, o, z, z), "NDF": (z, z, o, z), "ST": (z, z, z, o), "ADF": (z, z, k["adf_ndf"], z), "FNDF": (z, z, k["forage"], z), "WET": (k["wet"], z, z, z), "RUP_ch20": (z, k["rup_ch20"], z, z), "ID_ch20": (z, k["rup_ch20"] * k["drup"], z, z)}
def margin(I, o): e = mp.evaluate({**I, "RUP_table": 0, "ID_table": 0}, AN, **o); return e["supply"] - e["need"]
def mp_tail(comp, var, Q, mu, sd, k, o):
    """comp, var [B,I,3]; Q [K,I]; returns P(MP margin < -1e-6) [B,K], margin, gradients"""
    W = weights(k); X = Q * mu; per = {s: w[0][None] + sum(comp[..., j] * w[j + 1][None] for j in range(3)) for s, w in W.items()}; I = {s: per[s] @ X.T for s in KEYS}; g = margin(I, o)
    G = {}
    for s in KEYS:
        h = 1e-5 * np.maximum(np.abs(I[s]), 1e-2); G[s] = (margin({**I, s: I[s] + h}, o) - margin({**I, s: I[s] - h}, o)) / (2 * h)
    V = np.zeros_like(g); gd = 0
    for i in range(Q.shape[1]):
        a = sum(G[s] * per[s][:, i, None] for s in KEYS); V += (a * Q[None, :, i] * sd[i]) ** 2
        for j in range(3):
            if var[:, i, j].any(): V += var[:, i, j, None] * (sum(G[s] * W[s][j + 1][i] for s in KEYS) * X[None, :, i]) ** 2
    from scipy.special import ndtr
    m = g + 1e-6; sdv = np.sqrt(V); t = np.where(sdv > 0, ndtr(-m / np.where(sdv > 0, sdv, 1)), (m < 0).astype(float)); return t, g, V
