# Replay with the corn-silage load corrected for farm DM (exploratory)

Written 2026-12-23 after all earlier results, including the formal replay, T-short and the DM-correction analysis on simulated states, were known; before any number below was computed. It cannot change any verdict of protocol v1.0. No new root, no new selection: saved choices are re-evaluated.

**Question.** Is a farm's round-1 corn-silage DM better used to adjust the as-fed load than to choose another ration?

**Load correction.** As-fed corn silage of the chosen ration is multiplied by L_f = (frozen corn-silage DM mean of the cell) / (round-1 mean DM of farm f). Round-2 days are then evaluated at their measured DM. Only information available before round 2 is used. The evaluator needs only as-fed amount x DM, so day DM x L_f with the original amounts is identical; this is checked by scaling the amounts directly.

**Settings** (six cells, 45 round-2 farm-days, same states; K = 10,000 for Q2_postUA_0p1, Q2_postUA_0p5 and the fixed Q2 ration, 1,000 for the other eight rules, descriptive)
- T+load: choices of T, corrected load.
- Ts+load: choices of T-short (frozen mean, SD 0.0145), corrected load. This is the score matched to a corrected load.
- F, F+load: fixed Q2 ration without and with the correction.
- T+daily, Ts+daily, F+daily: load corrected with the day's own DM (planned corn DM delivered exactly); upper limit.
- Saved T, T-short, H, D for comparison.

**Contrasts** (case x noise unit; sum over nine farms of the paired difference of farm means; draw-clustered SE):
1 T+load - T; 2 T+load - H; 3 Ts+load - H; 4 Ts+load - T+load; 5 F+load - F; 6 F+load - T+load; 7 F+load - H.
Reading: "lower" / "higher" if all three replicates are <= -2 SE / >= 2 SE, otherwise "not resolved". Each contrast is also given without farm 3 (known to dominate T-short) and as farm counts lower/tied/higher. Contrast 2 is the primary one: "lower" supports load adjustment over re-selection, "higher" the reverse, "not resolved" neither.

**Cost.** Mean cost relative to T, with corn silage priced (a) per kg DM (load correction is cost-neutral) and (b) per kg as fed (cost follows the load).

**Checks before use.** State fingerprint; saved T failures reproduced exactly on one farm-day; scaled-amount evaluation identical on one farm-day. Everything computed is reported.

**Limits.** Nine farms, one province, one season; exact loading; intake complete; original nine-row event.

## Amendment 1 (2026-12-23, before any arm was computed)
Attempt 1 stopped in all six cells at the scaled-amount check; no arm was evaluated. The nine margins agreed (maximum difference 4e-14), but the evaluator tests the corn-starch-share premise at the frozen planning DM, so directly scaled amounts looked like a different plan. A farm that loads for its own DM leaves the planned DM of the ration unchanged, so the premise belongs to the original plan; evaluating day DM x L_f with the original amounts does this. The check now requires equal margins (1e-9) wherever both are defined and identical verdicts in every state whose premise status agrees. Settings, contrasts, reading and cost are unchanged.
