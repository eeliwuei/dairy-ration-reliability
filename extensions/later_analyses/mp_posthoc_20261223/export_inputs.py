import csv, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).absolute().parent; sys.path.insert(0, str(H.parent / "external_replay_20261220"))
import numpy as np, replay_common as rc
K = "Fd_Name Fd_DM Fd_Conc Fd_ADF Fd_NDF Fd_CP Fd_St Fd_CPARU Fd_CPBRU Fd_CPCRU Fd_KdRUP Fd_NPN_CP Fd_RUP_base Fd_dcRUP".split()
c = rc.load_cell(rc.CELLS[3]); R = rc.REPO / "data/restricted_local/dev_case_v3c"
ids = {r["ingredient_id"]: r["nasem_id"] for r in csv.DictReader(open(R / "ingredient_parameters.csv"))}
lib = {r["Fd_Name"]: r for r in csv.DictReader(open(R / "nasem_feed_library_extract_9b0b28e.csv"))}
par = {(r["ingredient_id"], r["item"]): float(r["value"]) for r in csv.DictReader(open(R / "ingredient_parameters.csv")) if r["value"] not in ("", "None")}
out = {}
for i in c.ingredients:
    code = ids[i][3:]; row = [r for r in lib.values() if r["UID"] == ids[i] or r["UID"].endswith(code)]; assert len(row) == 1, (i, ids[i], len(row)); r = row[0]
    out[i] = {k: (r[k] if k == "Fd_Name" else float(r[k] or 0)) for k in K}
    if (i, "RUP_pct_CP") in par: print(i, r["Fd_Name"], "library RUP", r["Fd_RUP_base"], "study", par[i, "RUP_pct_CP"], "dRUP", r["Fd_dcRUP"], par[i, "dRUP_pct_RUP"])
rc.write_json(H / "restricted_feed_inputs.json", out)
rng = np.random.default_rng(1); q = c.q[rng.choice(len(c.q), 60)]; t, _, _ = rc.parent_saved_test(c); s = rng.choice(t.n_draws, 60)
np.savez(H / "restricted_check_states.npz", x=q * t.d[s], theta=t.theta[s], ingredients=np.array(c.ingredients))
