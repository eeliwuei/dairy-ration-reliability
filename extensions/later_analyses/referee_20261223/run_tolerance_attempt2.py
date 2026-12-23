"""Attempt 2 of analysis 5 only. In attempt 1 (run.log) all six tasks stopped before any output because the fixed Q2 ration is stored as fr[baselines], not in the assignment archive. Definitions unchanged; two unused lines removed."""
import sys
from run_referee import *
def tolerance(i, _):
    c = rc.load_cell(i); t, _, _ = rc.parent_saved_test(c); A = np.load(c.formal_dir / "restricted/test_assignments.npz"); k = c.spec.constraints; ev = next(e for e in c.spec.events if e.event_id == rc.rm.EVENT).members; out = {}
    from types import SimpleNamespace as NS
    b = {cid: NS(bound=float(k.bound[k.constraint_ids.index(cid)]), constraint_id=cid, id=cid) for cid in ev}
    for p in list(rc.POLICIES) + ["Q2_fixed"]:
        a = np.full(t.n_draws, c.fr['baselines']['Q2']) if p == 'Q2_fixed' else A[p]; e = rc.evaluate(c, t, a); D = e["supplied_dm_kg_d"]; sh = np.zeros((t.n_draws, 9))
        for j, cid in enumerate(ev):
            den = np.full(len(D), c.spec.energy.requirement_mcal_d) if "NEL" in cid else b[cid].bound + .9 * D if cid == "PN-CA-ABS" else b[cid].bound + D if cid == "PN-P-ABS" else np.full(len(D), abs(b[cid].bound)); assert (den > 0).all()
            sh[:, j] = np.maximum(0, -np.nan_to_num(e["margin"][:, j])) / den
        for x in (0, 1, 2, 5): out[f"{p}__{x}"] = np.packbits(e["unknown"] | ((e["row_violated"] & (100 * sh > x)).any(1)))
        assert np.array_equal(np.unpackbits(out[p + "__0"]).astype(bool)[:t.n_draws], e["failure"])
    np.savez_compressed(R / "runs" / f"{i}__tolerance.npz", **out); return i, "tolerance"
if __name__ == "__main__":
    with ProcessPoolExecutor(6) as ex:
        for x in ex.map(tolerance, rc.CELLS, [0] * 6): print(*x, flush=True)
