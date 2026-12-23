"""Attempt 3 of analysis 5 only. Attempt 2 divided margins in declared units (g/d, % of DM) by bounds in internal units (kg/d, fraction), overstating normalised Ca, P and T1-T5 shortages; NEL and CP were right. Attempt 3 uses the declared bounds, as the registered text (existing severity denominators) requires. Attempt 2 is kept in superseded_tolerance_attempt2/.
Attempt 2 of analysis 5 only. In attempt 1 (run.log) all six tasks stopped before any output because the fixed Q2 ration is stored as fr[baselines], not in the assignment archive. Definitions unchanged; two unused lines removed."""
import sys
from run_referee import *
sys.path.insert(0, str(W / 'revision_round3_20261002/severity'))
def tolerance(i, _):
    c = rc.load_cell(i); t, _, _ = rc.parent_saved_test(c); A = np.load(c.formal_dir / "restricted/test_assignments.npz"); k = c.spec.constraints; ev = next(e for e in c.spec.events if e.event_id == rc.rm.EVENT).members; out = {}
    from types import SimpleNamespace as NS
    b = {s.constraint_id: NS(bound=float(s.bound)) for s in k.specs if s.constraint_id in ev}
    for p in list(rc.POLICIES) + ["Q2_fixed"]:
        a = np.full(t.n_draws, c.fr['baselines']['Q2']) if p == 'Q2_fixed' else A[p]; e = rc.evaluate(c, t, a); D = e["supplied_dm_kg_d"]; sh = np.zeros((t.n_draws, 9))
        for j, cid in enumerate(ev):
            den = np.full(len(D), c.spec.energy.requirement_mcal_d) if "NEL" in cid else b[cid].bound + .9 * D if cid == "PN-CA-ABS" else b[cid].bound + D if cid == "PN-P-ABS" else np.full(len(D), abs(b[cid].bound)); assert (den > 0).all()
            sh[:, j] = np.maximum(0, -np.nan_to_num(e["margin"][:, j])) / den
        for x in (0, 1, 2, 5): out[f"{p}__{x}"] = np.packbits(e["unknown"] | ((e["row_violated"] & (100 * sh > x)).any(1)))
        import run_saved_severity as SV; R_ = {s.constraint_id: s for s in k.specs}; assert all(np.allclose(SV.normalizing_denominator(R_[cid], c.spec, D)[0], (np.full(len(D), c.spec.energy.requirement_mcal_d) if 'NEL' in cid else b[cid].bound + .9 * D if cid == 'PN-CA-ABS' else b[cid].bound + D if cid == 'PN-P-ABS' else np.full(len(D), abs(b[cid].bound))), rtol=1e-12) for cid in ev)
        assert np.array_equal(np.unpackbits(out[p + "__0"]).astype(bool)[:t.n_draws], e["failure"])
    np.savez_compressed(R / "runs" / f"{i}__tolerance.npz", **out); return i, "tolerance"
if __name__ == "__main__":
    with ProcessPoolExecutor(6) as ex:
        for x in ex.map(tolerance, rc.CELLS, [0] * 6): print(*x, flush=True)
