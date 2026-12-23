# Tables of the replay and later exploratory analyses (Supplementary Data S39-S43)

Aggregate results of the analyses in `extensions/later_analyses/`. Only the main settings of S39 were pre-specified; S40-S43 and the T-short tables are exploratory.

**Columns omitted from this copy.** `supplied_dm_kg` (S39_12), `mean_dm_eaten_kg` and `p5_dm_eaten_kg` (S40_1) and `load_factor` (S43_3). Combined with other released tables they would return the planned dry-matter supply or the frozen dry-matter mean of corn silage, which this repository withholds (see *Data policy* in the top-level README). All other values are identical to the Supplementary Data.

**Source of the farm dry-matter values.** S39_1 and the farm-level results are derived from Duplessis et al. (2024), Mendeley Data, doi:10.17632/fspgsfh2km.1, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). We averaged the published corn-silage measurements by farm and round and used them as model inputs. The authors of that dataset did not take part in or endorse this work.

## Tables S39

- Tabulated after the freeze from the raw replay files. The frozen report omitted several outputs listed in protocol section 8; this is a reporting deviation.
- Columns ending in _exploratory were defined after the freeze.
- Settings: D known corn-silage DM; T frozen prior; H farm round-1 mean, scale 0.0145; H-frozen same mean, frozen scale; H-month same mean, scale 0.034; H-arm2 / arm3 / arm3m measured Ca and P (original / additive shift / multiplicative shift); T88 frozen prior over both rounds.
- Draws per farm-day: 10,000 for the two Q2_postUA rules under D, T, H, H-frozen and T-short; 1,000 otherwise.
- Failure includes unknown verdicts. Shortage = max(0, -margin) over states with a defined verdict; NEL and CP divided by their targets, Ca and P by the state's requirement, T1-T5 by the absolute bound. The CP target is illustrative.
- cond_* columns cover violated states only and rest on few states when n_violated is small; blank means no violation. cvar95 is the mean of the largest 5% of defined states.
- The unit of inference is nine farms. SEs describe simulation error only.
- Units: _pct = percent; _pp = percentage points. sum_* columns are sums over nine farms, not means.

- `S39_1_farm_dm_context.csv`: Farm corn-silage DM: round means, change between rounds, round-2 range (as-fed %).
- `S39_2_failure_cost_summary.csv`: All ten rules x nine settings x three replicates: farm mean, min, median and max failure, cost relative to M0, fallback states.
- `S39_3_farm_failure.csv`: Failure by farm with Monte Carlo SE.
- `S39_4_farm_failure_first1000.csv`: Failure by farm on the first 1,000 draws for every setting. Use this table, not S39_3, to compare 1,000-draw settings (H-month and arms) with D, T or H.
- `S39_5_constraint_shortage_allfarms.csv`: Violation rate and normalised shortage by constraint, nine farms pooled (round 2).
- `S39_6_constraint_shortage_by_farm.csv`: Violation rate and normalised shortage by constraint and farm.
- `S39_7_ratio_classes_all_rules.csv`: Excess-failure ratio R, farm classes and decomposition for all rules. Only rows with judged = yes entered the pre-specified judgement.
- `S39_8_decomposition_by_farm.csv`: Decomposition by farm: change in location (delta_dhat) and in scale (delta_sd).
- `S39_9_mineral_arms_by_farm.csv`: Measured Ca/P arms by farm, paired on the first 1,000 draws.
- `S39_10_exploratory_Tshort_summary.csv`: EXPLORATORY arm T-short (frozen mean, scale 0.0145), all rules. scale_share = sum(T-short - T) / sum(H - T); loc_pp = sum over nine farms of H - T-short.
- `S39_11_exploratory_Tshort_by_farm.csv`: EXPLORATORY arm T-short by farm, with paired differences and 2-SE classes.
- `S39_12_selected_rations_by_farm.csv`: Corn-silage amount and violation rates of the rations selected by the two primary rules, by farm and setting.
- `S39_13_influence_of_farm3.csv`: EXPLORATORY: scale share and R with and without farm 3.

## Tables S40

- All results are exploratory. Scenarios: BASE complete intake; U2, U5, U10 uniform refusal with mean 2, 5, 10%; C5 offer x 1/0.95 with U5 refusal; S5r3 forage refused at three times the rate of other ingredients; S5all only forage refused. In S40_4 and S40_5, plan_m is the planned offer and comp_m the offer x 1/(1-m).
- Refusal fractions follow a beta distribution with a coefficient of variation of 0.74.
- _pct = percent; _pp = percentage points. SEs describe simulation error only.
- cost_change_vs_unaware_plan_offer_pct is relative to the original choices at the planned offer. Absolute costs are not released.
- best_single_hindsight_pct uses the test states and is not an attainable policy. unaware/aware: original/informed choices.

- `S40_1_refusal_failure_by_rule.csv`: Failure, one-sided upper bound, unknown verdicts, mean energy shortage and violation rates by rule and scenario.
- `S40_2_paired_differences.csv`: Paired differences in failure with Monte Carlo SE.
- `S40_3_comparison_readings.csv`: Range over replicates and reading (preserved / not resolved / reversed) for each comparison.
- `S40_4_informed_rules_and_pool_floor.csv`: Full-pool rules: original choices (unaware), informed choices (aware), refitted fixed ration, best single ration in hindsight, pool floor and relative cost change.
- `S40_5_informed_rule_readings.csv`: Shares of the excess failure and reading for the informed rules.

## Tables S41

- All results are exploratory. Settings: S0 target efficiency 0.69; EFF64, EFF66, EFF74 efficiency 0.64, 0.66, 0.74; MIC90, MIC110 microbial nitrogen x 0.9, 1.1; RUP90, RUP110 rumen-undegradable protein x 0.9, 1.1; RUPtab tabulated RUP; CH6 equations as printed in Chapter 6.
- Events: SAVED original nine rows; ADD nine rows plus MP; SWAP MP instead of CP.
- _pct = percent; _pp = percentage points; _g = g/day; ratio = MP supply divided by recommendation. SEs describe simulation error only.
- cost_change_pct is relative to the original choices of the same rule. Absolute costs are not released.
- CP target v. MP: conservative / lenient / mixed, percentage of CP-adequate states that are MP-deficient (min, max over rules and cells).

- `S41_1_mp_supply_and_failure.csv`: MP supply, NASEM recommendation, rumen-degradable protein and failure for the original choices, by rule and setting.
- `S41_2_paired_differences_original.csv`: Paired differences in failure for the original choices, with Monte Carlo SE.
- `S41_3_readings_original.csv`: Range over replicates and reading for each comparison and for the CP target.
- `S41_4_pool_floors.csv`: States (percent) in which no ration of the full pool met the nine rows (pool_nine), MP (pool_mp) or both (pool_both).
- `S41_5_informed_rules.csv`: Rules informed about MP: failure, upper bound, pool floor and relative cost change.
- `S41_6_paired_differences_informed.csv`: Paired differences in failure for the informed rules, with Monte Carlo SE.
- `S41_7_readings_informed.csv`: Range over replicates and reading for the informed rules.

## Tables S42

- All results are exploratory. NINE: original nine rows; MP: nine rows plus metabolisable protein at a target efficiency of 0.69.
- rawvar: raw observation plus noise variance; postUA: uncertainty-aware; mis0p25, mis1p0: assumed noise SD 0.25 or 1.0 when the true value was 0.5.
- randomN: random subsets of N rations (low, high: range over 60 subsets); scorepool: rations most often chosen in training; cap_Q_x: cost limit x times M0; matched: cost-matched.
- tolX: only shortages above X percent of the limit count; dm corn, dm all: as-fed amounts corrected for DM (orig: saved choices; rescored: rule given the correction); Q3: choices from the compressed pool; measurement error: error in the DM used for the correction.

- `S42_1_failure_rates.csv`: Failure (percent; items ending in |cost: mean cost relative to M0) for each training replicate (r0, r1, r2).
- `S42_2_paired_differences.csv`: Paired differences in failure: range over replicates (percentage points) and reading.

## Tables S43

- Exploratory replay with the corn-silage load corrected for farm DM; registered on 23 December 2026 after all other results were known.
- T, H, T-short, D: settings of the replay without load correction. +load: as-fed corn silage multiplied by the frozen mean DM over the farm round-1 mean; +daily: corrected with the DM of the day. Ts: choices of T-short. F: fixed ration of the full pool.
- dm_priced: corn silage priced per kg DM (correction is cost-neutral); asfed_priced: cost follows the amount loaded.
- Rules Q2_postUA_0p1 and Q2_postUA_0p5 use 10,000 draws per farm-day; the others use 1,000 and are descriptive.

- `S43_1_failure_and_cost.csv`: Failure (percent, mean of farms) and mean feed cost relative to T for each rule, setting and training replicate.
- `S43_2_paired_differences.csv`: Paired differences in mean farm failure (percentage points), farm counts at 2 SE and reading.
- `S43_3_by_farm.csv`: Failure and energy (NEL) violations by farm.
