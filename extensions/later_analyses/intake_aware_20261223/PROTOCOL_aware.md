# Refusal-aware re-selection (exploratory; written before any refusal-aware outcome was computed)

2026-12-23. The incomplete-intake analysis (`incomplete_intake_20261223`) judged rations chosen by rules that did not know
about refusals. This follow-up asks whether the failures come from the rules, from the unpredictability of refusals, or
from the candidate pool. Its results were known when this was written. Exploratory; no protocol verdict changes.

**Known before running.** Every candidate in both pools supplies exactly [withheld] kg planned DM. A rule that knows about refusals can
therefore only choose a denser ration; it cannot offer more feed. Two offers are analysed for this reason.

**Data.** Cases A and C, three replicates, the same 20,000 saved states, the same saved refusal draws, uniform refusals
(all ingredients in proportion). Mean refusal m = 2, 5, 10%; CV 0.74.
**Offer.** `plan`: rations as in the pool. `compensated`: every ration multiplied by 1/(1-m), so mean intake equals the plan.
Larger offers are not run: the model has no intake limit and would simply reward feeding more.

**Rules (full pool).** Ideal observation, uncertainty-aware at 0.1 and 0.5 SD. *Unaware*: the saved choices. *Aware*: the
parent score with hidden DM (1-r)d_i, r common to all ingredients: mean (1-m)mu_i, covariance
((1-m)^2+s^2)diag(sd^2) + s^2 mu mu'. The rule knows m and s, never the realised r. The pool, costs and tie rule are
unchanged; training is not repeated. *Fixed, refitted*: the single ration with fewest failures on the 4,000 saved training
states with independently drawn refusals of the same distribution (ties: cost, then key).
**Limits of the pool.** *Floor*: share of states in which every ration in the pool fails. No rule using this pool and
offer can do better, even knowing composition, DM and refusals exactly.

**Reading, fixed now.** Per case, scenario and rule, excess = unaware failure minus failure with all feed eaten.
- "rule": telling the rule removes at least half of the excess in all three replicates;
- "pool and offer": the floor minus the full-intake failure is at least half of the excess in all three replicates;
- otherwise "neither alone", and the remainder (aware minus floor) is what only knowledge of the state itself could remove.
Aware minus unaware is reported with a paired SE. Target attainment (A 5%, C 2%) uses the parent's one-sided upper
bound, required in all three replicates. All results are reported.

**Gates.** With m = s = 0 the scorer must reproduce the saved choices of the three rules in all 20,000 states of each cell.
The loss matrix must agree with the canonical evaluator, and the unaware results with the previous analysis.

**Limits.** Normal tails are used for a skewed refusal distribution. Requirements do not fall when less is eaten. The floor
concerns this pool only, not every ration that could be formulated.
