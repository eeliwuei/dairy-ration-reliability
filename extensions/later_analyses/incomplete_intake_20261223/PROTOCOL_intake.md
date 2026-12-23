# Incomplete-intake re-evaluation (exploratory; written before any scenario outcome was computed)

2026-12-23. All earlier results assume that every kg of supplied DM is eaten. This analysis re-judges the SAVED rations
and states of the measurement experiment (cases A and C, C0/TAB, three replicates, 20,000 states each) when part of the
feed is refused. No policy is retrained, no ration is reselected and no composition state is redrawn. The rules therefore
do not know about refusals. The authors had seen all earlier results; the design (random refusals and sorting rather than
a flat discount) was agreed on 2026-12-20. Exploratory: no protocol verdict changes.

**Mechanics.** Every row of the failure event depends on feed amount only through q_i * d_i, and the energy chain uses its
sum as DMI. Eating a fraction e_i of ingredient i is therefore evaluated exactly by replacing d_i with e_i * d_i.
Requirements, milk yield, body weight and the CP target are unchanged; a cow eating less is not allowed to produce less.

**Refusal fraction.** r_s, one per state, Beta with mean m and CV 0.74. The CV is the day-to-day CV of refusal rate on 22
commercial freestall farms (Sova et al. 2014, abstract). r is independent of composition, DM and ration, and the same
uniform draw is used for all scenarios and rules (seed = SHA-256 of "incomplete-intake-20261223|<cell>"). The mean is not
taken from one source; three levels are used: 2% (midpoint of the 1-3% advised for high-producing cows, Penn State
Extension), 5%, and 10% as a stress level. At 10%, mean intake in A and C returns approximately to the reference supply.

| Scenario | Eaten fraction |
|---|---|
| BASE | 1 (must reproduce the saved outcomes exactly) |
| U2, U5, U10 | 1 - r for every ingredient, m = 2, 5, 10% |
| C5 | all amounts offered scaled by 1/(1 - 0.05), then U5: mean intake equals the plan, only variation remains |
| S5r3 | total refusal as U5; forage (corn silage, hay) refused at 3 times the rate of other ingredients |
| S5all | total refusal as U5; only forage refused (bound) |

Sorting is modelled by ingredient, although cows sort by particle size. It could not be calibrated: refusals on 20
farms had 25.1% more NDF than the offered ration (Carneiro et al. 2021), whereas in the model even forage-only refusals
are at most about 16% richer, because soybean hulls and cottonseed are also high in NDF. S5r3 and S5all are assumptions.

**Rules.** The ten saved rules plus the fixed Q2 ration.

**Outputs.** Failure (including unknown), row violation rates, DM eaten, mean NEL shortage; paired contrasts with SE:
full minus compressed pool (ideal, UA 0.1, UA 0.5); on Q3, UA minus raw and UA minus posterior mean at 0.1 and 0.5;
full-pool ideal minus fixed ration.

**Reading, fixed now.** Within a case and scenario a contrast is "preserved" if the difference is <= -2 SE in all three
replicates, "reversed" if >= 2 SE in all three, otherwise "not resolved". Contrasts not preserved under BASE are not
counted against a scenario. A relative conclusion is called robust to incomplete intake if preserved in both cases under
U2, U5, C5 and S5r3; U10 and S5all are reported as stress. Absolute performance is compared with the case targets (A 5%,
C 2%) using point estimates and the parent experiment's one-sided upper bound; attainment is claimed only if the bound is
below target in all three replicates. All outcomes are reported.

**Limits.** Independence of refusals from ration and composition, no intake regulation, no effect of refusals on milk, no
adjustment of deliveries (except C5) and assumed sorting. This is not a model of voluntary intake.
