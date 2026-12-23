"""NASEM (2021) Chapter 20 metabolizable protein supply and recommendation, vectorised over (state, ration).
Feed composition fractions of DM (CP, NDF, starch) come from the state; protein fractions A/B/C, Kd, dRUP and the
ADF:NDF ratio stay at the feed-library value, because the uncertainty model has no such columns."""
import numpy as np
BASE = dict(eff=.69, mic=1., rup="ch20", rupx=1., book6=False)
SENS = {"S0": {}, "EFF64": dict(eff=.64), "EFF66": dict(eff=.66), "EFF74": dict(eff=.74), "MIC90": dict(mic=.9), "MIC110": dict(mic=1.1),
        "RUP90": dict(rupx=.9), "RUP110": dict(rupx=1.1), "RUPtab": dict(rup="table"), "CH6": dict(book6=True)}

def feed_constants(F):
    """F: dict of per-ingredient arrays taken from the feed library (percent units)."""
    A, B, C, K, conc, npn = (np.asarray(F[k], float) / s for k, s in (("Fd_CPARU", 100), ("Fd_CPBRU", 100), ("Fd_CPCRU", 100), ("Fd_KdRUP", 1), ("Fd_Conc", 100), ("Fd_NPN_CP", 100)))
    f = 1 - conc; pas = f * 4.87 / (K + 4.87) + conc * 5.28 / (K + 5.28)
    ndf = np.asarray(F["Fd_NDF"], float); adf = np.asarray(F["Fd_ADF"], float)
    return dict(forage=f, wet=np.where((f > .5) & (np.asarray(F["Fd_DM"], float) < 71), f, 0.), adf_ndf=np.divide(adf, ndf, out=np.zeros_like(ndf), where=ndf > 0),
                rup_ch20=(A - npn) * .064 + B * pas + C - .086 / 3.39, rup_table=np.asarray(F["Fd_RUP_base"], float) / 100, drup=np.asarray(F["Fd_dcRUP"], float) / 100)

def intakes(x, CP, NDF, ST, k):
    """x: DM eaten kg/d [...,I]; composition [...,I] as fractions of DM. Returns the sums that the equations need."""
    s = lambda w: np.sum(x * w, -1)
    return dict(D=s(1.), CP=s(CP), NDF=s(NDF), ST=s(ST), ADF=s(NDF * k["adf_ndf"]), FNDF=s(NDF * k["forage"]), WET=s(k["wet"]),
                RUP_ch20=s(CP * k["rup_ch20"]), RUP_table=s(CP * k["rup_table"]), ID_ch20=s(CP * k["rup_ch20"] * k["drup"]), ID_table=s(CP * k["rup_table"] * k["drup"]))

def evaluate(I, animal, **over):
    o = {**BASE, **over}; D, b = I["D"], o["book6"]; pc = lambda v: 100 * v / D
    rup, idr = I["RUP_" + o["rup"]] * o["rupx"], I["ID_" + o["rup"]] * o["rupx"]; rdp = I["CP"] - rup
    ndf, st, cp = pc(I["NDF"]), pc(I["ST"]), pc(I["CP"])
    kn = np.maximum(-31.9 + .721 * ndf - .247 * st + 6.63 * cp - .211 * cp ** 2 - 38.7 * I["ADF"] / I["NDF"] - .121 * pc(I["WET"]) + 1.51 * D, .1)
    ks = np.clip((71.2 if b else 70.6) - 1.45 * D + .424 * pc(I["FNDF"]) + 1.39 * st - .0219 * st ** 2 - .154 * pc(I["WET"]), .1, 100)
    rn, rs = kn / 100 * I["NDF"], ks / 100 * I["ST"]; use = np.minimum(rdp, .12 * D)
    # Ch. 6 prints a product of the two saturation terms, Ch. 20 (and the software) their sum
    mic = (101 + 82.6 * use) / ((1 + .094 / rn) * (1 + .027 / rs)) if b else (100.8 + 81.56 * use) / (1 + .0939 / rn + .0274 / rs)
    mic = np.minimum(mic * o["mic"], rdp * 1000 / 6.25)
    supply = mic * 6.25 * .8 * .824 + 1000 * idr
    mfp = ((11.62 + .134 * ndf) if b else (12 + .12 * ndf)) * D * .73
    scurf = .20 * animal["BW"] ** .6 * (.85 if b else .86)
    need = (scurf + mfp + animal["milk_np"] + animal["body_np"]) / o["eff"] + animal["gest_np"] / .33 + .053 * 6.25 * animal["BW"]
    return dict(supply=supply, need=need, rdp_pct=pc(rdp), rup_pct=pc(rup), mic_n=mic)
