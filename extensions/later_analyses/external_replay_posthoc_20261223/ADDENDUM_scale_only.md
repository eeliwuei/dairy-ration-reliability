# Post-freeze exploratory arm: frozen DM mean with the short-term scale ("T-short")

Written 2026-12-23, before the arm was run. EXPLORATORY: not part of protocol v1.0, and it cannot change any
verdict of that protocol. It was proposed after all formal results had been seen, including farm 9, whose round-1
mean ([withheld]) nearly equals the frozen mean and whose failure fell by about 78-88% from T to H. A large scale
effect at farms near the frozen mean is therefore expected; the informative farms are those far from it.

**Gap.** The replay ran three of the four combinations of corn-silage DM location (frozen, farm round-1 mean) and
scale (frozen [withheld], short-term 0.0145): T, H-frozen and H. This arm adds frozen location with s_d = 0.0145.

**Design.** Same six cells, formal state and noise roots, 45 round-2 farm-days, K and code path as arm 1 of the formal
run. No new roots. Judged rules: Q2_postUA_0p1 and Q2_postUA_0p5, K = 10,000. The other eight rules are saved at
K = 1,000 and are descriptive. Before the new arm is used, each cell must rebuild the formal state fingerprint and
reproduce the saved T actions exactly for all ten rules; otherwise the cell stops.

**Quantities, per cell and rule.** F = farm mean failure. Sums are over nine farms, SEs are draw-clustered (protocol
section 8).
- R_S = sum(F_Tshort - F_D) / sum(F_T - F_D), beside the formal R.
- Scale share = sum(F_Tshort - F_T) / sum(F_H - F_T).
- Location effect at the short scale = F_H - F_Tshort, per farm (down/tied/up at 2 SE) and summed.
- The same by farm group, fixed by round-1 mean against the frozen mean: wetter 1, 3, 4, 5, 7; drier 2, 6, 8; near 9.
  (Farms 1, 4 and 5 are less than 1.5 points below the frozen mean.)
- Mean cost relative to T and to H.

**Reading, fixed now.** Per case x noise unit, all three replicates must agree:
- "scale suffices": scale share >= 0.8 and the summed location effect is not <= -2 SE;
- "scale dominates, location adds": scale share >= 0.8 and the summed location effect is <= -2 SE;
- "location necessary": scale share < 0.5;
- otherwise "both contribute / mixed".
Under the first two readings the statement that farm DM measurements remove most hidden-DM failure is withdrawn and
the result is described as an effect of the scale setting. Results are reported whichever reading occurs.

**Limit.** T-short uses a scale that is wrong for an unmeasured farm: it ignores between-farm variation in mean DM.
Good performance would describe these nine farms, not justify assuming a small SD without measuring.
