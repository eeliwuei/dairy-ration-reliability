# MP-informed rules (exploratory; written before any outcome of an MP-informed rule was computed)

2026-12-23. The first MP analysis found that nearly all rations chosen by the saved rules supply less MP than NASEM (2021)
recommends, although 82-84% of states had a pool ration that met the nine rows and the MP recommendation. The saved rules
were never told about MP, so comparing them on an event that contains MP says little about pool size or uncertainty
awareness. Here the same rules are given the MP row. This analysis was designed AFTER the first MP results were known.
No protocol verdict changes. Pools were generated without an MP constraint and are not regenerated.

**Rules.** The ten measurement-experiment rules, same pools, costs, tie rules, observations, posteriors and hidden-DM moments.
Score = the nine saved normal tails + one tail for MP (supply - recommendation; NASEM Ch. 20 equations). The MP margin and its
variance use the exact gradient with respect to CP, NDF, starch and DM of each ingredient (first-order delta method, as for the other
rows): DM variance for all rules, plus posterior composition variance for the uncertainty-aware rules. Coefficients of the MP
equations are treated as known.
**Event.** ADD: saved nine-row failure or MP short. Settings S0, EFF64, EFF74 (efficiency 0.69, 0.64, 0.74); the rule and the event use the
same setting.
**Comparator.** One fixed ration per cell, refitted: fewest ADD failures on the 4,000 training states, ties by cost, then key.
**Gates.** Without the MP tail the saved choices must be reproduced exactly; analytic gradients must match central differences (relative error < 1e-5).
**Outputs.** ADD failure, nine-row failure, MP short, upper bound, feed cost against the uninformed choice, share of states in which no pool
ration meets ADD (full and compressed pool), refitted fixed ration, and the paired contrasts of the first analysis.
**Reading, fixed now.** Preserved / reversed / not resolved as before (all three replicates, 2 SE). "Holds under an MP-inclusive event" = preserved in
both cases at S0. EFF64 and EFF74 are reported as sensitivity. Attainment of the case targets (A 5%, C 2%) needs the upper bound below target in all
three replicates. All outcomes are reported.
**Limits.** Same as the first MP analysis; a pool built with an MP constraint could perform differently and was not tested.
