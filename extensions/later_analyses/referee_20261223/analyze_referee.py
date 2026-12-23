import json, sys
import run_referee as R
np, M, rc, W, H = R.np, R.M, R.rc, R.W, R.R; import csv
C = {c: [i for i in rc.CELLS if i[11] == c.lower()] for c in "AC"}; n = 20000; J = np.arange(n); out = []; dif = []
def d(a, b): x = a.astype(float) - b; s = x.std(ddof=1) / n ** .5; return 100 * x.mean(), 100 * s
def contrast(tag, case, prs):
    v = [d(*p) for p in prs]; z = [m / s if s else 0 for m, s in v]; r = "preserved" if max(z) <= -2 else "reversed" if min(z) >= 2 else "not resolved"; dif.append(dict(contrast=tag, case=case, min_pp=min(m for m, _ in v), max_pp=max(m for m, _ in v), reading=r)); print(f"  {case} {tag}: {min(m for m,_ in v):.2f} to {max(m for m,_ in v):.2f} {r}")
def rate(tag, case, L): v = [100 * x.mean() if hasattr(x, "mean") and x.dtype == bool else float(x) for x in L]; out.append(dict(item=tag, case=case, r0=v[0], r1=v[1], r2=v[2])); return f"{min(v):.2f}-{max(v):.2f}"
def main():
    cell = {i: rc.load_cell(i) for i in rc.CELLS}; L = {}
    for i in rc.CELLS: f = np.load(W / "mp_aware_20261223/runs" / f"{i}__loss.npz"); a = R.bits(f, "nine"); L[i, "NINE"], L[i, "MP"] = a, a | R.bits(f, "short_S0")
    S = {(i, k): np.load(H / "runs" / f"{i}__select__{k}.npz") for i in rc.CELLS for k in R.KINDS}; F = lambda i, k, p, e: L[i, e][J, S[i, k][f"{p}__{e}"]]
    print("1/2. 2x2"); 
    for e in ("NINE", "MP"):
        for c in "AC":
            for p in ("Q2", "Q3"):
                print(c, p, e, {k: rate(f"{k}|{p}|{e}", c, [F(i, k, p, e) for i in C[c]]) for k in R.KINDS})
                for l in ("0p1", "0p5"):
                    g = lambda a, b: contrast(f"{a}-{b}|{l}|{p}|{e}", c, [(F(i, f"{a}_{l}", p, e), F(i, f"{b}_{l}", p, e)) for i in C[c]])
                    for a, b in (("postUA", "raw_noise"), ("postUA", "postmean"), ("postUA", "rawvar"), ("rawvar", "raw_noise"), ("postmean", "raw_noise")): g(a, b)
                for m in ("mis0p25", "mis1p0"):
                    for b in ("raw_noise_0p5", "postUA_0p5"): contrast(f"{m}-{b}|{p}|{e}", c, [(F(i, m, p, e), F(i, b, p, e)) for i in C[c]])
    print("3. pool size")
    for c in "AC":
        for k in ("ideal", "postUA_0p5"):
            for m in R.SIZES:
                v = np.array([[100 * L[i, "NINE"][J, S[i, k][f"sub_{m}_{r}"]].mean() for r in range(20)] for i in C[c]]); out.append(dict(item=f"random{m}|{k}", case=c, r0=v[0].mean(), r1=v[1].mean(), r2=v[2].mean(), low=v.min(), high=v.max())); print(c, k, m, "mean", v.mean(1).round(2), "range", v.min().round(2), v.max().round(2))
            print(c, k, "Q3 size", [len(cell[i].fr["menus"]["Q3"]) for i in C[c]], "Q3", rate(f"Q3|{k}", c, [F(i, k, "Q3", "NINE") for i in C[c]]), "Q2", rate(f"Q2|{k}", c, [F(i, k, "Q2", "NINE") for i in C[c]]))
        print(c, "score-selected", rate("scorepool|ideal", c, [L[i, "NINE"][J, S[i, "ideal"]["scorepool"]] for i in C[c]])); contrast("scorepool-Q3|ideal", c, [(L[i, "NINE"][J, S[i, "ideal"]["scorepool"]], F(i, "ideal", "Q3", "NINE")) for i in C[c]]); contrast("Q2-scorepool|ideal", c, [(F(i, "ideal", "Q2", "NINE"), L[i, "NINE"][J, S[i, "ideal"]["scorepool"]]) for i in C[c]])
        print(c, "floors", {q: rate(f"floor {q}", c, [L[i, "NINE"][:, np.asarray(cell[i].fr["menus"][q], int)].all(1) for i in C[c]]) for q in ("Q0", "Q1", "Q2", "Q3", "Q4")})
    print("4. cost")
    for c in "AC":
        m0 = R.M0[c]
        for k in ("ideal", "postUA_0p5"):
            for q in ("Q2", "Q3"):
                for x in R.CAPS:
                    kk = f"cap_{q}_{x}"
                    if all(kk in S[i, k].files for i in C[c]): print(c, k, kk, "fail", rate(f"{kk}|{k}", c, [L[i, "NINE"][J, S[i, k][kk]] for i in C[c]]), "cost", rate(f"{kk}|{k}|cost", c, [cell[i].costs[S[i, k][kk]].mean() / m0 for i in C[c]]))
                print(c, k, q, "uncapped cost", [round(cell[i].costs[S[i, k][q + "__NINE"]].mean() / m0, 4) for i in C[c]])
            if all("matched" in S[i, k].files for i in C[c]): print(c, k, "matched caps", [float(S[i, k]["matched_cap"]) for i in C[c]], "cost", [round(cell[i].costs[S[i, k]["matched"]].mean() / m0, 4) for i in C[c]], rate(f"matched|{k}", c, [L[i, "NINE"][J, S[i, k]["matched"]] for i in C[c]])); contrast(f"matchedQ2-Q3|{k}", c, [(L[i, "NINE"][J, S[i, k]["matched"]], F(i, k, "Q3", "NINE")) for i in C[c]])
            else: print(c, k, "no matching cap in some replicate", ["matched" in S[i, k].files for i in C[c]])
    print("5. tolerance"); T = {i: np.load(H / "runs" / f"{i}__tolerance.npz") for i in rc.CELLS}; tb = lambda i, p, x: np.unpackbits(T[i][f"{p}__{x}"])[:n].astype(bool)
    pr = [("Q2_ideal_delta", "Q3_ideal_delta"), ("Q2_postUA_0p1", "Q3_postUA_0p1"), ("Q2_postUA_0p5", "Q3_postUA_0p5"), ("Q3_postUA_0p5", "Q3_raw_noise_0p5"), ("Q3_postUA_0p5", "Q3_postmean_0p5"), ("Q2_ideal_delta", "Q2_fixed")]
    for c in "AC":
        for x in (0, 1, 2, 5):
            print(c, f">{x}%", {p: rate(f"tol{x}|{p}", c, [tb(i, p, x) for i in C[c]]) for p in ("Q2_ideal_delta", "Q2_postUA_0p5", "Q3_ideal_delta", "Q2_fixed")})
            for a, b in pr: contrast(f"tol{x}|{a}-{b}", c, [(tb(i, a, x), tb(i, b, x)) for i in C[c]])
    print("6. DM correction")
    for c in "AC":
        for w in ("all", "corn"):
            for e in ("NINE", "MP"):
                r = {}
                for i in C[c]:
                    f = np.load(H / "runs" / f"{i}__dmcorr__{w}.npz"); N = R.bits(f, "nine"); N = N if e == "NINE" else N | R.bits(f, "short_S0"); old = np.load(cell[i].formal_dir / "restricted/test_assignments.npz"); Q2 = np.asarray(cell[i].fr["menus"]["Q2"], int); r.setdefault("floor", []).append(N[:, Q2].all(1)); r.setdefault("fixed", []).append(N[:, cell[i].fr["baselines"]["Q2"]])
                    for k, nm in (("ideal", "Q2_ideal_delta"), ("postUA_0p1", "Q2_postUA_0p1"), ("postUA_0p5", "Q2_postUA_0p5")): r.setdefault(k + " orig", []).append(N[J, old[nm] if e == "NINE" else S[i, k]["Q2__MP"]]); r.setdefault(k + " rescored", []).append(N[J, f[f"{k}__{e}"]])
                print(c, w, e, {k: rate(f"dm {w}|{k}|{e}", c, v) for k, v in r.items()})
    print("7. direct"); [print(json.loads(p.read_text())) for p in sorted((H / "runs").glob("*direct*"))]
    print("8. diets")
    for c in "AC":
        i = C[c][0]; k = cell[i]; t, _, _ = rc.parent_saved_test(k); old = np.load(k.formal_dir / "restricted/test_assignments.npz"); kk = M.consts(k); ix = [k.nutrients.index(x) for x in ("CP", "NDF", "starch")]
        for nm, a in (("Q2 fixed", np.full(n, k.fr["baselines"]["Q2"])), ("Q2 ideal", old["Q2_ideal_delta"]), ("Q2 UA0.5", old["Q2_postUA_0p5"]), ("Q2 ideal MP", S[i, "ideal"]["Q2__MP"])):
            x = k.q[a] * t.d; I = M.mp.intakes(x, *(t.theta[:, :, j] for j in ix), kk); D = I["D"]; ev = M.mp.evaluate(I, M.AN); m = lambda v: round(float(np.mean(v)), 1); print(c, nm, dict(zip([z[:12] for z in k.ingredients], (x.mean(0)).round(2).tolist())), "DM", m(D), "forage", m(100 * (x * kk["forage"]).sum(1) / D), {z: m(100 * I[y] / D) for z, y in (("CP", "CP"), ("NDF", "NDF"), ("fNDF", "FNDF"), ("starch", "ST"), ("RUP", "RUP_ch20"))}, "RDP", m(ev["rdp_pct"]), "cost", round(float(k.costs[a].mean() / R.M0[c]), 3), "CPkg", round(float(I["CP"].mean()), 2))
    for f, r in (("rates", out), ("contrasts", dif)):
        (H / "results").mkdir(exist_ok=True)
        with open(H / "results" / f"{f}.csv", "w", newline="") as h: w = csv.DictWriter(h, list(dict.fromkeys(z for x in r for z in x))); w.writeheader(); w.writerows(r)
if __name__ == "__main__": main()
