import time, aware as aw, numpy as np
rc = aw.rc
for i in (rc.CELLS[0], rc.CELLS[3]):
    c = rc.load_cell(i); t, z, _ = rc.parent_saved_test(c); S = np.load(c.formal_dir / "restricted/test_assignments.npz"); n = 1000
    for r in aw.RULES:
        o, v = aw.inputs(c, t, z, r); o = aw.NutrientObservation(o.theta[:n], o.ingredient_ids, o.nutrient_ids); T = time.time()
        a, f = aw.choose(c, o, v[:n], 1., 0., 0.); print(i[11:], r, "same as saved", (a == S["Q2_" + r][:n]).mean(), "s", round(time.time() - T, 2), "fallback", f, flush=True)
    # covariance check against simulation of (1-r)d for a linear function
    g = np.random.default_rng(1); m, s = .05, .037; k = m * (1 - m) / s ** 2 - 1; R = g.beta(m * k, (1 - m) * k, 400000); D = c.dm_mean + g.normal(size=(400000, len(c.dm_mean))) * c.dm_sd; w = c.q[5]
    print("sd linear", ((1 - R)[:, None] * D @ w).std() / (((1 - m) ** 2 + s * s) * ((w * c.dm_sd) ** 2).sum() + s * s * (w @ c.dm_mean) ** 2) ** .5)
    T = time.time(); L = aw.loss_flags(c.q[0], t, c.spec)["loss"]; print("loss_flags s per ration", round(time.time() - T, 3))
