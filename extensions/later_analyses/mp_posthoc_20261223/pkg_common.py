"""Runs the published nasem_dairy 1.0.2 full model on one (state, ration); used only to check mp.py."""
import json, copy
from pathlib import Path
import numpy as np, pandas as pd, nasem_dairy as ND
from importlib import resources
H = Path(__file__).absolute().parent; assert ND.__version__ == "1.0.2"
LIB = pd.read_csv(resources.files("nasem_dairy.data.feed_library").joinpath("NASEM_feed_library.csv")); FEEDS = json.loads((H / "restricted_feed_inputs.json").read_text())
_, A0, ES, INF = ND.demo("lactating_cow_test")
COW = dict(A0, An_Parity_rl=2, Trg_MilkProd=43., An_BW=700., An_BW_mature=700., An_BCS=3., An_LactDay=200, Trg_MilkFatp=3.8, Trg_MilkTPp=3.26, Trg_MilkLacp=4.85, Trg_FrmGain=.1, Trg_RsrvGain=.21, An_GestDay=110, An_GestLength=280, Fet_BWbrth=44.)
def run(ing, x, th, eff=None):
    lib = LIB.copy(); names = [FEEDS[i]["Fd_Name"] for i in ing]
    for n, t in zip(names, th):
        j = lib.index[lib.Fd_Name == n]; assert len(j) == 1; r = lib.loc[j[0]]; adf = r.Fd_ADF / r.Fd_NDF * t[1] * 100 if r.Fd_NDF else 0.
        for k, v in (("Fd_CP", t[0] * 100), ("Fd_NDF", t[1] * 100), ("Fd_St", t[2] * 100), ("Fd_ADF", adf)): lib[k] = lib[k].astype(float); lib.loc[j[0], k] = v
    o = ND.nasem(pd.DataFrame(dict(Feedstuff=names, kg_user=x)), dict(COW, Trg_Dt_DMIn=float(np.sum(x))), ES, feed_library=lib, infusion_input=INF); f = o.export_to_dict()
    return {k: float(f[k]) for k in ("An_MPIn_g", "An_MPuse_g_Trg", "Du_MiN_g", "An_RDP", "Dt_RUPIn", "Body_NPgain_g", "Gest_NPuse_g", "Dt_DMIn", "Trg_Mlk_NP_g")}
