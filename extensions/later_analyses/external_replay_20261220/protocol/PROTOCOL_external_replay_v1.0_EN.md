# Frozen protocol: replay with corn silage measured by Duplessis et al. 2024 (external_replay)

> **Translation note.** English translation of `PROTOCOL_external_replay_v1.0.md`, made on 24 December 2026, after the results were known. The Chinese file is the registered original; if the two differ, the Chinese text applies. The translation was prepared with an AI tool. It follows the published copy, in which licensed values, values computed from them and some farm means are replaced by `[withheld]`. "Root" means the root seed of a random stream, "recipe" a ration, "arm" an experimental arm and "cell" one case with one training replicate.

Version v1.0 · 2026-12-20 · Wei Liu / Seojin Jang

This file contains only the rules in force. All changes from v0 to v0.8, corrections and voided dry runs are recorded in `CHANGELOG.md` in the same folder.

How the protocol is frozen: after both authors have read and confirmed it, `freeze.py` generates the formal roots and writes `FREEZE_RECORD.json`. The freeze record registers the sha256 of this file, `CHANGELOG.md`, the driver manifest, all driver files and the result files of the six checks. The sha256 of this file and of `CHANGELOG.md` are written to the protocol list of the public repository (`extensions/protocols/PROTOCOL_SHA256.txt`) as the seventh frozen protocol. Before the freeze, no recipe is judged with these data.

## 1. Purpose

To re-evaluate the frozen selection rules under measured variation in corn-silage DM. Two questions are asked:

1. When a farm has its own recent DM measurements, how much of the failure caused by hidden DM remains?
2. How do the lower means and the variation of measured Ca and P each affect the failure rate?

This protocol is a replay of external data. Its results are reported separately from the confirmatory results of the six original frozen protocols.

## 2. Data

- Source: Duplessis et al. 2024, Can. J. Anim. Sci. 104: 356–366; Mendeley doi:10.17632/fspgsfh2km.1, CC BY 4.0.
- File: `Raw_data_Duplessis.xlsx`, 119,159 bytes, sha256 `2709508f53b3aba60d80b50dad70bf8b4b7ce98137397b5ac5c8d5410fec4f17`.
- Location: `ration_reliability_study/data/restricted_local/external_duplessis2024_20261220/`.
- Scope: rows with Sample = Corn in the DM and Minerals sheets. Legume–grass silage, the PSPS sheet and the other minerals are not used.
- Units: DM is in % as fed (dried at 100 °C for 3 days) and is divided by 100 to give the DM fraction used by the model. Ca and P are in mg/kg DM and are divided by 10,000 to give % DM. The column name for P is read after removing trailing spaces.
- State unit: the daily mean of a (farm, round, day), averaged over subsamples a and b. If only one subsample exists, its value is used. Farm-days with both subsamples missing are not evaluated.
- No outlier is removed and no distribution is fitted.
- The DM and Minerals sheets each have 340 data rows, plus a header row and trailing empty rows (the Minerals sheet ends with fully empty rows).
- Evaluation set: 88 farm-days for DM, 43 in round 1 and 45 in round 2. Corn-silage Ca and P cover 90 farm-days with none missing. Arms 2, 3 and 3m use farm-days with values for DM, Ca and P.

## 3. Contact with the data before the freeze

Operations before the freeze were: checks of structure, marginal statistics, comparison with TAB, estimation of variance components, errors of d̂ computed from DM only, comparison with the methods section of the source article, and a cell-by-cell validation of the xlsx reader. All are recorded in `PRE_FREEZE_ACCESS_LOG.md` (entries 1–18). No failure result, shortage or cost of any recipe has been computed with these data. The methods section of the manuscript states this as it is.

To complete this protocol, the configurations of the six original frozen protocols and the DM moments in the frozen policy files (`dm_mean`, `dm_sd_sample_ddof1`) were also read.

## 4. Objects that stay frozen

- **Parent protocol**: the measurement-error repair protocol `RRS-MEASUREMENT-REPAIR-20261002-V1`.
  - sha256 of the protocol file: `92a47d96586ca8f4c08d45a2b36150229f5ea96806459d9788f801afab8cfd19`, listed as measurement_repair in the public list.
  - World: SD-H0 (TAB), C0 (independent).
  - Parent training results: `ablation_formal/<case>/SD-H0/C0/root{0,1,2}`, 4,000 training states each; sha256 in `parent_bindings` of the parent protocol.
- **Evaluation units**: all 6 cells and 10 policies of the parent protocol are evaluated, with no selection afterwards.
  - Cells: dev_case_v3a (A) and dev_case_v3c (C), 3 training roots each.
  - Policies: Q3_ideal_delta, Q3_raw_noise_0p1, Q3_raw_noise_0p5, Q3_postmean_0p1, Q3_postmean_0p5, Q3_postUA_0p1, Q3_postUA_0p5, Q2_ideal_delta, Q2_postUA_0p1, Q2_postUA_0p5.
- The following are taken from the parent protocol: candidate pools (Q2, Q3), selection rules with all parameters, working prior, posterior computation, observation-noise mechanism (λ = 0.1 and 0.5, times the SD of the frozen training sample), failure event (main_reference_plan_domain, nine constraint rows and their tolerances), original requirements and planned DM. Nothing is retrained or retuned, and no candidate pool is regenerated.
- **Code**: the files listed in `code_sha256` of the parent protocol are used unchanged. The replay adds only an outer driver, which constructs states and replaces the DM moments. It does not change the scoring or selection code.
- **Driver**: the files in `external_replay_20261220/`, listed in `driver_manifest.json`:
  - `replay_common.py`: common layer;
  - `check_deterministic.py`, `check_cross.py`, `check_reader.py`, `dryrun.py`: checks;
  - `run_formal.py`: formal run;
  - `analyze.py`, `test_analyze.py`: analysis and its branch tests;
  - `freeze.py`: freeze record.
  - The environment is the `research_venv` used by the parent protocol, with no new dependency. The only exception is `check_reader.py`, which uses openpyxl in the system Python as the reference for comparison and serves only as a check.
- **Conditions for refusing to run**: `run_formal.py` checks `FREEZE_RECORD.json` before it reads any Duplessis value, and refuses to run if any item does not match. The items are:
  - sha256 of this file and `CHANGELOG.md`;
  - sha256 of the driver files and the manifest;
  - all six checks of Section 10 are registered as passed, every registered result file is unchanged, and re-checking against the current files still passes (`freeze.verify`);
  - the canonical table hash is identical in `run_formal.py`, `freeze.py` and the freeze record;
  - sha256 of the file with the formal roots;
  - K of the main comparisons is at least 5,000.
- **Reuse of selections**: in arm 1 the decision-maker never observes DM; observations come only from nutrients, so replacing corn-silage DM does not change them. Given d̂ (`dm_mean`, `dm_sd`), selections on the same set of draws therefore do not depend on the DM measured that day. The driver calls the selection once for each distinct d̂; evaluation is still done for every farm-day:
  - T: 1 selection;
  - H, H-frozen and H-month: 9 each (one per farm);
  - D: 45 (one per farm-day).

  This reuses a deterministic result and is not an approximation. Arms 2, 3 and 3m change the observed Ca and P, so selection is made for every farm-day.
- Severity measures follow the definitions in S32.
- The C1 and C2 units of the coverage repair protocol are not included. Including them would require conditional sampling of the other components given measured DM, which adds a layer of assumptions. Any such extension needs a separate protocol.

## 5. Construction of states

For each farm-day that is evaluated:

- Corn-silage DM is the measured daily mean of that day.
- The other random components are sampled under SD-H0 and C0, K times per farm-day. They include CP, NDF, starch, EE, Ca and P of corn silage and all random components of the other ingredients (including their DM). Components are independent under C0 and are sampled directly from their marginal distributions.
- **Two levels of K**:
  - **K = 10,000**: the two main-comparison policies (Q2_postUA_0p1, Q2_postUA_0p5) under H, T, D and H-frozen in arm 1.
  - **K = 1,000**: every other combination, including the other 8 policies, T88, arms 2, 3 and 3m, H-month, and H-frozen for the other 8 policies.
  - Reason: failure rates of the full candidate pool in A and C are of the order of 0.8–2.2%. At 2%, the standard error of the failure rate of one farm is about 0.44 percentage points with K = 1,000 and about 0.14 with K = 10,000.
  - Resources: measured in the dry run, selection takes about 0.0070 s per state (10 policies) and evaluation about 0.00032 s per state and policy (`checks/dryrun/timing_attempt1.json`). With the reuse described in Section 4, each cell takes about 2.2 hours, and 6 cells with two processes about 6.5 hours.
- **Random streams**: at the freeze, `freeze.py` generates two new roots per cell with `secrets.randbits(64)`, one for sampling states and one for observation noise. Roots already used are excluded:
  - all roots registered in the six original protocols (`roots_private`, `qualification_roots_private` and `cell_roots_private` of each);
  - all dry-run roots of this protocol.

  The roots are written to the private file `formal_roots_private.json` (mode 0600); the public record registers only its sha256. This is the practice of the six original protocols.
- **Common random numbers**: within a cell, the same K draws and the same standardised observation noise are reused across all farm-days, all d̂, all arms and all policies. Comparisons between arms and between d̂ are therefore paired.
- **The two levels of K are nested**: each cell first generates draws and standardised noise for K = 10,000, and combinations with K = 1,000 use the first 1,000 (draw numbers 0–999). Comparisons between the two levels are therefore also paired.
- Observation noise is applied to the observations of seven nutrients by the mechanism of the parent protocol.

## 6. DM moments used by the decision-maker

For each ingredient the frozen score receives a set of moments for hidden DM: a location `dm_mean` and a scale `dm_sd`.

- All 10 rules compute margins at `dm_mean` and add `dm_sd` times the DM gradient to the variance. This holds for the original delta score `delta_score(…, dm_sd, …)` and for the UA score `uncertain_delta`; the UA rules additionally add the posterior nutrient variance.
- The frozen values for corn silage in the parent protocol come from the training sample: `dm_mean` is [withheld] and `dm_sd` is [withheld], depending on the root.
- This protocol replaces only the moments of corn silage. Those of the other ingredients are unchanged.

| Code | Corn-silage `dm_mean` (d̂) | Corn-silage `dm_sd` | Evaluation set | Role |
|---|---|---|---|---|
| H | mean of the farm's daily mean DM in round 1 (4 days for farms 6 and 7, 5 days for the others) | 0.0145 | 45 farm-days of round 2 | main analysis |
| H-month | as H | 0.034 | 45 farm-days of round 2 | sensitivity |
| H-frozen | as H | frozen value unchanged ([withheld]) | 45 farm-days of round 2 | sensitivity and decomposition |
| T | frozen value unchanged (training mean of each root) | frozen value unchanged | 45 farm-days of round 2 | paired reference |
| D | measured daily mean of the same day | 0 | 45 farm-days of round 2 | reference with corn-silage DM known |
| T88 | frozen value unchanged | frozen value unchanged | 88 farm-days of both rounds | supplementary |

**`dm_sd` for H.**

- `dm_sd` and `dm_mean` belong to the same information set. They are not trained parameters of a rule. If the decision-maker takes the location from the farm's own measurements but still scores with an uncertainty of about [withheld] percentage points, the information set contradicts itself, and an advantage of H over T could not be separated from conservatism. In the main analysis `dm_sd` is therefore replaced together with the rest of the information set.
- **The main analysis uses 0.0145**, computed in advance from an independent source and not dependent on either round of the Duplessis data.
  - Source: St-Pierre & Weiss 2015 Table 3, corn-silage DM, entered in `configs/assays.yaml` (SPW15-T3-CS-DM-DAY, -SAMP, -ANAL). The true day-to-day SD, sampling SD and analytical SD are all [withheld].
  - When the mean of 5 daily measurements predicts a later day, the error SD is [withheld] = [withheld] ≈ 1.45 percentage points, that is 0.0145.
  - d̂ for farms 6 and 7 has only 4 days; the same formula gives [withheld] ≈ 1.50. The difference is small, and 0.0145 is used for all farms.
- **H-month uses 0.034**: the main analysis is derived from variation within 14 days and does not count variation between months, whereas H uses round 1 to predict round 2, 4–5 weeks later.
  - Source: St-Pierre & Weiss Table 4 (SPW15-T4-CS-DM-MONTH, corn-silage DM, 12 months, 53 silos, 47 farms). The model in the source is Y = μ + farm + residual, with independent and identically distributed residuals. The true between-month SD [withheld] was obtained by removing sampling and analytical variance from the residual; it is the SD of the true monthly values around the farm mean.
  - Samples were taken once a month, so [withheld] already contains the day-to-day variation of the sampling day. After removal of the day-to-day variance, the variance of the monthly level itself is [withheld].
  - When the 5-day mean of round 1 predicts a day in round 2, the correlation between the levels of adjacent months is taken as 0, in line with independent residuals in the source model. The error SD is [withheld] ≈ 3.44, rounded to 0.034.
  - H-month does not depend on the Duplessis data and serves only as a sensitivity analysis. The three levels 0.0145, 0.034 and [withheld], in increasing order, show how results change with `dm_sd`.
- **H-frozen**: keeps the frozen value and is reported as it is.
- **Disclosure**: the 1.45 of the main analysis is almost identical to the actual round-2 RMSE of 1.46 computed before the freeze, but the two are made up differently. The day-to-day component of St-Pierre & Weiss ([withheld]) is larger than that of Duplessis (0.83), whereas 1.45 does not include the between-round variation of Duplessis (0.78); the two differences roughly cancel. The manuscript must not present this agreement as a validation by an independent source.

**Decomposition diagnostic (pre-specified).**

- H-frozen and T have the same `dm_sd` (the frozen value) and differ only in d̂. Therefore:
  - Δ_d̂ = F_H-frozen − F_T reflects only the effect of a more accurate d̂;
  - Δ_sd = F_H − F_H-frozen reflects only the effect of lowering `dm_sd` from the frozen value to 0.0145.
- The two effects may have opposite directions: a more accurate d̂ lowers failure, whereas a smaller `dm_sd` makes the rule less conservative and may raise failure.
- For the two main-comparison policies, Δ_d̂, Δ_sd and the share of Δ_d̂ in the total difference F_H − F_T are reported by farm and summed by root. If the total difference is 0, the share is undefined and only the two terms are reported. Shares are computed from summed values.
- **Judging the direction**: for each root, Σ_f Δ_d̂ and Σ_f (F_H − F_T) are computed, each with the standard error of the summed paired difference. For this standard error, the total difference over the 9 farms is computed for each draw k, and the SD of these K values is divided by √K. If both sums are at or below −2 times their standard errors, the direction is consistent for that root. The direction is consistent overall only if it is consistent for all three roots.
- **Interpretation**:
  - If the judgement is "clearly reduced" and the direction is consistent, the manuscript states that the more accurate d̂ from the farm's own DM measurements is the main source.
  - If the judgement is "clearly reduced" but the direction is not consistent, the manuscript attributes the improvement to the information set as a whole (the farm's measurements and their precision), not to a more accurate d̂.

**Cost.** For every d̂ and arm, the mean cost of the selected recipes (relative to M0) is reported, together with the cost differences among H, H-month, H-frozen and T. The price of conservative scoring appears in cost.

**Scope and nature of D.**

- H, T and D replace corn silage only. The DM of the other ingredients still follows TAB in both the true state and the decision, and stays hidden. D therefore means "corn-silage DM known", not "all DM known". The excess failures E_H and E_T of Section 9 likewise measure only the failure caused by hidden corn-silage DM.
- D and item 6b of the study plan (the counterfactual d = d̂ for all ingredients) are two different comparisons and are not merged into one result.
- `dm_sd` = 0 in D applies to all 10 rules: a known DM should not add a variance penalty.
- D is not guaranteed to be a lower bound. With `dm_sd` = 0 the rule leaves no margin at all for corn-silage DM. The score is approximate, and the DM variance term also hedges other sources of error, so F_H can be lower than F_D and E_H can be negative. The protocol and the manuscript always call D the "reference with corn-silage DM known" and never a "lower bound".
- F_D itself is reported by farm, next to the mean DM of the farm. D is not the same rule as I1_true_DM in the information protocol (a family of rules that uses DM only), and the two are not compared.

**Corresponding practical situations and wording in the manuscript.**

- H corresponds to a farm that uses its last measurements to formulate later rations (information set IS-2 in the configuration). D corresponds to known corn-silage DM. T corresponds to the setting of the original manuscript.
- The `dm_mean` used by T and T88 is called the "frozen prior mean" in the manuscript. A footnote gives its range [withheld] (depending on the training root); it is not written as "table value [withheld]".

## 7. Arms

| Arm | Corn-silage components replaced by measured values | d̂ | K | Role |
|---|---|---|---|---|
| 1 | DM | H, H-month, H-frozen, T, D, T88 | see Section 5 | main analysis and its references |
| 2 | DM + Ca + P, original values | H | 1,000 | secondary |
| 3 | DM + Ca + P, with Ca and P shifted additively back to the table values | H | 1,000 | secondary |
| 3m | DM + Ca + P, with Ca and P shifted multiplicatively back to the table values | H | 1,000 | sensitivity of arm 3 |

- H in arms 2, 3 and 3m means the setting of the main analysis (`dm_sd` = 0.0145).
- In arms 2, 3 and 3m, DM, Ca and P are the daily means of the same farm-day, which keeps their correlation. Farm-days with any of the three missing do not enter these arms, and the number excluded is reported (expected to be 0 in round 2).
- **Additive shift in arm 3**: (table value − mean) is added to each Ca value, and likewise for P (table values [withheld]). The mean is taken over the 88 farm-days of both rounds that have values for DM, Ca and P. An additive shift keeps the measured SD and correlation structure.
- **Multiplicative shift in arm 3m**: each Ca value is multiplied by table value / mean, and likewise for P, with the mean defined as in arm 3. It is reported once, as a sensitivity analysis.
- In arms 2, 3 and 3m, the decision-maker observes for corn-silage Ca and P "the measured value after replacement plus observation noise by the mechanism of the parent protocol". The working prior is unchanged; its location is the mean of the training sample, close to the table value. The lower means of Ca and P therefore enter the observations in part and are shrunk by the prior towards the table values.
- Meaning of the two differences:
  - arm 2 minus arm 3: the contribution of misspecified means of Ca and P;
  - arm 3 minus arm 1-H: the contribution of replacing TAB variation by measured variation of Ca and P.

## 8. Outcome measures

- **Main measure**: the rate of the main failure event. It is averaged first over the K draws within each farm-day and then over days within the farm, giving one value per farm.
- It is computed separately for each cell (case × root) and policy, and then summarised as in Section 9.
- For every measure the 9 farm values are listed, with the minimum, median and maximum.
- Failure rates are reported separately for the nine constraint rows.
- The size of the shortage when a row is violated is reported by the definitions of S32.
- **Standard error of a farm value**: reflects only the simulation error of the K draws. Common random numbers are reused across days of the same farm, so the mean failure indicator over the days of the farm is computed first for each draw k, and the standard error is the SD of these K values / √K.
- **Farm differences between two d̂** (such as F_H − F_T) use the standard error of the paired difference: for each draw k the difference is computed first (after averaging over days), and then the SD of the K differences / √K.
- The mean cost of the selected recipes (relative to M0) is reported for each d̂ and arm.
- The number of fallbacks is reported for each d̂, arm and policy, that is, the number of states in which all candidate scores are non-finite and the baseline recipe is used. Whether a candidate score is finite depends on the `dm_mean` passed in (Section 13, item 4), so changing d̂ may change the number of fallbacks.
- The unit of inference is the 9 farms. No confidence interval for an overall failure rate is reported and no significance test is made.
- The mean deviation of measured round-2 DM from d̂(H) is listed by farm.
- **The table by farm** shows side by side: mean round-2 DM of the farm, F_D, F_T, F_H, F_H-frozen and F_H-month. The dry run showed that the failure rate of a single day varies from about 0% to 30% with corn-silage DM, so results of single farms are expected to be determined mainly by the DM level of the farm. The interpretation "coverage of the candidate pool" in Section 9 is expected to be a main part of the results.
- All computations and judgements of Sections 8 and 9 are made by `analyze.py`. `report()` writes the following files directly, and nothing is summarised by hand after the formal run:
  - table by farm `farm_table.csv`;
  - results by cell `per_cell_results.json`;
  - judgement tables `judgments.json` and `judgments.csv`.

## 9. Pre-specified comparisons and criteria

**Main comparison units**: Q2_postUA_0p1 and Q2_postUA_0p5. This is the rule described in the abstract of the original manuscript as "adding posterior variance to posterior means", on the full candidate pool at two noise levels, for cases A and C with 3 training roots each. The judgement uses H (`dm_sd` = 0.0145), T and D. The other 8 policies are all reported as in Section 8 and take no part in the judgement. The diagnostics of Section 6 are reported separately.

**Definitions.** For each cell and each farm f:

- The excess failure caused by hidden corn-silage DM is E_H(f) = F_H(f) − F_D(f) and E_T(f) = F_T(f) − F_D(f). It measures corn silage only; the DM of the other ingredients is hidden in all three.
- Summed ratio R = Σ_f E_H(f) / Σ_f E_T(f).
- E_H and E_T keep their sign and are not truncated at 0. A negative R satisfies R ≤ 0.5, and the judgement continues with the other conditions for "clearly reduced".
- If Σ_f E_T(f) is smaller than 2 times the standard error of its summed paired difference (including values ≤ 0), R is undefined for that root. The standard error of Σ_f E_T is computed by taking Σ_f (F_T − F_D) for each draw k and then SD / √K.

**Summary.**

- The conditions (R and farm counts) are checked for each root separately and hold only if all three roots satisfy them. If the three roots give different conclusions, the unit is classed as "inconsistent".
- For each case × noise level, Σ_f E_H and Σ_f E_T are each added over the 3 roots to give a pooled R, and the R of each root is also reported. The pooled R is descriptive only and takes no part in the judgement.

**Expectation before the freeze.** The RMSE of the error of d̂(H) in round 2 is 1.46 percentage points. With [withheld], the RMSE of the error of the table value is 4.40 (88 farm-days of both rounds). The former is about one quarter of the SD [withheld] set in the model, so R is expected to be clearly below 1.

**Classification of farms.** In each cell, each farm is placed in exactly one of three classes by the paired difference F_H − F_T and its standard error SE (Section 8):

- **Down**: F_H − F_T ≤ −2 SE;
- **Tied**: |F_H − F_T| < 2 SE;
- **Up**: F_H − F_T ≥ 2 SE.

If the SE of the paired difference is 0 (for example, when both d̂ select the same recipe in every draw for the farm), F_H − F_T must be 0 and the farm is "tied".

**Judgement.** Each case × noise level is judged separately:

| Result | Conditions that every root must satisfy (when R is defined) | Statement in the manuscript |
|---|---|---|
| Clearly reduced | R ≤ 0.5, at most 1 farm "up" and at least 5 farms "down" | When a farm has its own recent measurements, the availability of candidates is the main factor and hidden DM a secondary one. The hidden-DM results of the original manuscript become a reference |
| Still clear | R > 0.8 | Variation between rounds and from day to day is itself enough to cause failure, and the original conclusion still holds with farm information |
| Inconsistent | all other cases | Described by farm, without a general conclusion |

- For a root with undefined R, only the farm counts are used. If at most 1 farm is up and at least 5 are down, the conditions for "clearly reduced" are met; otherwise the root is "inconsistent".
- Ties do not count towards either threshold. For farms whose mean DM is close to the frozen prior mean, d̂ is almost the same in H and T and a tie is inevitable. Such a tie neither shows that the effect of hidden DM persists nor should prevent a judgement of reduction. R is weighted by excess failure, and these farms contribute little to its numerator and denominator, so "still clear" depends on R only.
- The three results are mutually exclusive and cover all cases: the conditions on R for the first two do not overlap, and the third is everything else. For example, with 4 farms down and 5 tied, R ≤ 0.8 gives "inconsistent" and R > 0.8 gives "still clear".
- If judgements differ among cases or noise levels, each is reported. The abstract states only conclusions shared by all units.
- Thresholds confirmed by both authors: 0.5 and 0.8 for R, at most 1 farm up, at least 5 farms down, and 2 standard errors for ties.

**Interpretation of candidate-pool coverage (written in advance).** Candidate recipes are fixed as as-fed amounts per cow and day (Section 13, item 10). H, T and D only change the d̂ used for scoring among the same recipes; the amounts fed are not adjusted to the DM of the farm. On farms whose mean DM is far from the frozen prior mean (such as [withheld]), few recipes in the pool may be suitable even if corn-silage DM is known, and failure then appears in F_D. Therefore:

- A high F_D on extreme farms is interpreted as insufficient coverage of that DM level by the candidate pool and belongs to the conclusion on candidate availability.
- The statement for "still clear" concerns only E_H (the excess failure of hidden DM). A high F_D is not attributed to variation between rounds or days.

**Limitation of T and T88.** T and T88 compare the frozen mean with measured absolute values. Differences in level caused by drying at 100 °C without correction for volatiles enter the results, and the manuscript states this in both places. H uses the difference between two rounds measured by the same method and is not affected.

**Limitation of H.** `dm_sd` in the main analysis comes from another study (11 farms in the United States, a 14-day scale). It is close to the actual error on the Duplessis farms but is made up differently (Section 6). Differences of H from H-month and H-frozen are reported with the decomposition of Section 6 to show how far the conclusion depends on `dm_sd`.

## 10. Checks before the freeze

All checks below are completed before the freeze and, except item 6, do not use the Duplessis data. Result files are in `external_replay_20261220/checks/`.

1. **Timing**: measured on 1 cell and used to set K in Section 5 (`checks/dryrun/timing_attempt1.json`).

2. **Deterministic check** (`check_deterministic.py`): the driver reads the test states and observation noise saved by the formal run of the parent protocol (`restricted/test_states.npz` and `restricted/independent_nutrient_noise_normals.npz` under `measurement_formal/<case>/SD-H0/C0/...`) and runs 6 cells and 10 policies with setting T.
   - Before reading, the sha256 of these files are checked against the registration of the parent protocol.
   - Three paths are compared: selection as a whole, selection in groups, and evaluation after an identity replacement through `with_replacement`.
   - Requirement: the recipe selected in each state equals `test_assignments.npz` of the parent protocol item by item; fallback flags and failures by state are equal; the failure count of each policy equals `*_assigned_outcomes.npz` and the result files of the parent protocol exactly.
   - This step has no statistical error, and any difference is a failure of the check. If it fails, the driver is examined first; the frozen rules must not be changed.

3. **Statistical check** (`dryrun.py stat_independent`): tests the path by which the driver writes corn-silage DM into the states.
   - Construction: 20,000 base states are drawn with roots reserved for dry runs, then another 20,000 states are drawn, and the corn-silage DM of the latter replaces that of the base states one by one through `with_replacement`. Under C0 corn-silage DM is independent of the other components, so the resulting states are independent and identically distributed with the same distribution as the test states of the parent protocol. Selection is made once with the frozen moments and evaluation is made state by state. The 6 cells and 10 policies are run with setting T and compared with the failure rate of the parent protocol for the same cell and policy. The standard error of the difference combines the binomial standard errors of both sides (20,000 independent states each).
   - Decision rule (written before the run): if none of the 60 comparisons exceeds 3 standard errors, the check passes. If exactly 1 exceeds the limit, it is rerun once with a newly generated set of dry-run roots and passes if none exceeds the limit in the rerun; otherwise it fails. If 2 or more exceed the limit in the first run, it fails. With a fully correct driver, the probability of a false failure is about 3%; the comparisons are not independent, so this is approximate.
   - This item tests only the path that writes DM. It does not cover the crossing of farm-days with draws or the reuse of selections, which are covered by item 4.
   - This is the second run of the statistical check (attempt 2). The first run (attempt 1) was voided because of a design flaw; the reason and diagnosis are recorded in `CHANGELOG.md` and the data are kept in `checks/dryrun/`.
   - **Result**: all 60 comparisons are within 3 standard errors (largest |z| 2.80), so the check passes by the rule.
   - **Diagnosis of equal signs**: the mean z is positive in all 6 cells (+0.07 to +1.29; sign test p ≈ 0.03). The following diagnostics were made for this reason, all with dry-run data and data of the parent protocol only (scripts `checks/diag_stat_attempt2.py`, `checks/diag_stat_attempt2b.py`; data `checks/dryrun/diag_stat_attempt2*.json`, `checks/dryrun/diag_parent_regeneration.json`):
     - Pooled estimate: failure in the dry run is on average 0.08–0.17 percentage points higher than in the parent protocol, with pooled z of +1.24 to +2.89.
     - Distribution of corn-silage DM: mean, SD, 0.1%–99.9% quantiles and extremes are close between the dry run and the test states of the parent protocol; two-sample KS test p = 0.08–0.82.
     - Marginal distributions of the other components: 58–67 fields are compared per cell; the largest |z| for a difference in means is 2.82, SD ratios are 0.97–1.02, and constant fields are identical.
     - Paired difference between replaced and retained DM: on the same base states and the same selections, the difference in failure between "DM replaced" and "original DM retained" is positive in some of the 6 cells and negative in others (−0.11 to +0.12 percentage points, largest |z| 2.31).
     - Bitwise reproduction: calling `world.draw` with the test roots of the parent protocol reproduces its saved test states bit by bit in all 6 cells (fingerprint, theta and DM identical).
     - Two independent dry-run samples: the base states of attempt 2 with original DM and states drawn directly with new roots (attempt 200) were both selected and evaluated by the procedure of the parent protocol. They agree with each other (pooled difference for Q2_ideal_delta −0.031 percentage points, z = −0.64), and both are higher than the parent protocol.
   - **Origin of the test roots of the parent protocol** (compared with the protocol files of `measurement_repair/`, file times, `dispatch_manifest.json` and `DECISIONS.md`):
     - `roots_private` is empty in the draft `protocol_draft.json` (2026-10-02 17:09:50 KST), whose status is `draft_NOT_FROZEN_NO_FORMAL_DRAWS`.
     - The test roots first appear in the frozen file `protocol_private.json`, with `freeze_utc` 2026-10-02T08:12:08Z, `formal_draws_at_freeze` 0 and `scientific_retry_allowed` false.
     - Apart from `protocol_id` and `roots_private`, all fields of the draft and the frozen file are identical.
     - The qualification tests before the freeze (16:52–17:04; records of two failed runs are kept) used only old saved states; the test roots did not exist then.
     - The formal run was dispatched only once (dispatched 17:12, completed 17:22, exit code 0 for all 6 cells, one log per cell), and there is no second measurement_formal directory.
     - These 12 root values do not occur in any other JSON file of the working directory. The sha256 of `run_measurement.py`, `uncertain_delta.py` and `posterior.py` registered in the frozen file match the existing files.
     - `DECISIONS.md` contains no record of a change to the measurement rules after the freeze. After the freeze these test states were read only by read-only analysis, audit and reproduction scripts.
     - It is therefore confirmed that the test roots of the parent protocol were generated at the same moment as all rules were frozen, that formal draws were made only once, and that these test states were not used while the rules were being settled.
   - **Conclusion**: the path by which the driver constructs states has no fault, and the freeze is not affected. The grounds are the mixed signs of the paired differences and the bitwise reproduction of the parent test states by the sampling code. The test states of the parent protocol were not used indirectly in settling the rules, so the level on the parent side, lower by about 0.1 percentage points, is treated as sampling variation: pooled z is 2.4–3.0, an overall low level in one realisation of 6 cells.
   - **Reporting in the manuscript**: the two independent dry-run samples are reported as independent repeats of the test of the parent protocol, in addition to the original confidence intervals. With 40,000 new states per cell (20,000 base states of attempt 2 and 20,000 new states of attempt 200), failure is about 0.1 percentage points higher than originally reported:
     - pooled differences for the 10 policies are +0.06 to +0.15 percentage points;
     - Q2_postUA_0p1: 1.41% → 1.53% (+0.12, z = 2.81);
     - Q2_postUA_0p5: 2.62% → 2.71% (+0.08, z = 1.48).

     Policies share states within a cell, so these z values are not independent. The formal run compares arms and d̂ by paired differences on the same states and is not affected by this difference in level.

4. **Deterministic cross-path check** (`check_cross.py`): covers the crossed structure, the nesting of K and the reuse of selections in the formal run.
   - Construction: on dev_case_v3a__SD-H0__C0__trainr0, farm-days of 9 pseudo-farms × 2 rounds × 5 days are built with newly generated dry-run roots (attempt 101). Pseudo-DM and pseudo-Ca and P are the corresponding corn-silage values of independent TAB draws; round 1 is used only to compute d̂ for H. The numbers of draws are K_main = 200 and K_rest = 100, nested.
   - Path 1: calls `run_formal.execute`, the function executed in the formal run, including reuse of selections, nested subsets and the split of T88. It covers T, H, H-frozen, H-month, D and T88 and arms 2, 3 and 3m.
   - Path 2: expands all combinations into ordinary states, each carrying its own `dm_mean` and `dm_sd` (and, in arms 2, 3 and 3m, its own Ca and P), and calls `select_all`, already verified by item 2, state by state without any reuse. Evaluation is likewise made for each combination.
   - Near-duplicate candidates: among the 599 recipes in the parent candidate pool of this cell, 9 pairs have a largest difference in the amount of any ingredient below 10⁻⁹ kg/day (in fact at most 2.3 × 10⁻¹¹; for all other pairs it is at least 4.7 × 10⁻⁹). These 9 pairs form 5 recipe classes: {69, 269}, {105, 494}, {141, 215, 361}, {200, 340, 479} and {314, 534} (candidate indices). Score differences within a class can be as small as floating-point rounding. Rounding differs between computation in blocks and state by state, so the index selected within a class may differ. The list is fixed in the script, which recomputes it from the candidate pool at run time and stops if it does not match.
   - Requirement: the recipes selected by the two paths belong to the same recipe class (a recipe not in the list is a class of its own, so its index must be equal); fallback flags, failures by state, violations by row and cost are identical; and all results computed from the two paths with `analyze.analyze_cell` (failure by farm, paired differences and their standard errors, R, farm classes and decomposition terms) are identical. Any mismatch is a failure of the check. Index differences within a class are recorded one by one in the result file and their number is reported.
   - This is the second run (attempt 101). The first run (attempt 100) required identical candidate indices and failed. The rule on recipe classes was revised after this failure had been seen and before the roots of attempt 101 were generated; the history is recorded in `CHANGELOG.md`.
   - **Result** (attempt 101): passed. In 405 combinations and 58,500 expanded states there is no difference between classes; fallback flags, failures by state, violations by row, cost and all analysis results are identical; there is 1 index difference within a class (arm 3m, Q2_ideal_delta, 314 and 534 exchanged, largest difference in amount 5.7 × 10⁻¹⁴ kg/day).
   - This step has no statistical error. Selection in arms 2, 3 and 3m depends on the Ca and P observed that day and cannot be reused by farm; this is also verified here.

5. **Zero variance and interface check** (`dryrun.py zero_sd`): a dedicated test of corn-silage `dm_sd` = 0. On 128 dry-run states for each of the 10 policies, it requires that:
   - the input checks of the score functions (frozen hidden-DM moments) pass normally and the replacement acts only on the corn-silage column;
   - all scores are finite, or are marked invalid by the original rule, with no NaN or exception;
   - results agree with zero-variance tail probabilities computed by hand from the code row by row (1 if the margin is below the tolerance, otherwise 0; the UA rules also add posterior nutrient variance).

6. **Validation of the xlsx reader on the real file** (`check_reader.py`): the standard-library reader of `run_formal.py` reads the DM and Minerals sheets of the real file, and the result is compared cell by cell with that of openpyxl in the system Python. Numbers are compared as equal floats, strings as they are, and empty cells must be empty in both.
   - This is a check of data structure without any judgement of recipes. It is entered in the log of access before the freeze.
   - Result: 341 rows (with header) and 2,030 cells in the DM sheet and 341 rows and 4,666 cells in the Minerals sheet agree cell by cell. The canonical hash of the two parsed sheets is `bdd5d4f64d75b83e15ae14c0864fd8783361b44e382e0517ff3daac297663267` (sha256 of a canonical JSON of sheet names, row and column order and cell values).
   - After reading the data, the formal run asserts the following and stops at any mismatch: 340 data rows in each sheet, 88 farm-days for corn-silage DM, and the same canonical hash.

7. **Branch tests of the analysis script** (`test_analyze.py`): small constructed inputs cover and assert all 22 decision branches of `analyze.py`, including:
   - the two cases of undefined R (denominator ≤ 0, and denominator below 2 standard errors);
   - a standard error of 0 for the paired difference;
   - negative E_H.

   In addition, item 4 runs `analyze_cell` in full on dry-run output.

8. **Final files and freeze record** (`freeze.py`):
   - The six checks above (items 2–7) are all run on the final version of the driver files, with results in `checks/final/`. Each result file records the sha256 of the driver files that produced it, and `freeze.py` requires them to match the current files. The statistical check is reproduced on the final files with the same roots as attempt 2, and the failure rate of every policy must equal that of the original run exactly (a deterministic reproduction, not a new sample).
   - `FREEZE_RECORD.json` registers the result files of the six checks and their sha256 one by one. `run_formal.py` checks them again before running (Section 4).
   - Results of checks on earlier versions are kept but not registered:
     - early results in `checks/deterministic/` and `checks/dryrun/`;
     - `checks/SUPERSEDED_final_rerun_v0.8/`;
     - `checks/SUPERSEDED_final_cross_attempt100_FAILED/` (the failed cross-path attempt 100 and the other five results of the same batch);
     - the runs stopped midway, `checks/cross/ABORTED_pre_final_path1_attempt100` and `checks/ABORTED_restart/`.
   - **Use of these checks in the methods section of the manuscript**:
     - The deterministic check shows that, on the states of the parent protocol, the driver agrees with the frozen rules state by state.
     - The new path for constructing states did not change the failure rate. The grounds are the mixed signs of the paired differences between replaced and retained DM in item 3 and the bitwise reproduction of the parent test states by the sampling code. The comparison of failure rates between attempt 2 and the parent protocol itself carries the difference in level on the parent side and is not used as grounds for this statement.

## 11. Deviations and records

- Run logs, results by farm-day and summary tables are stored in the controlled archive with registered sha256.
- Any operation that deviates from this protocol is recorded and listed in the manuscript.
- Analyses added after the freeze are all labelled exploratory. H-month, H-frozen and the decomposition, pre-specified in Section 6, are not among them.
- Statements in the manuscript are limited to measured corn-silage DM (and Ca and P in arms 2, 3 and 3m) of 9 farms in Quebec in autumn 2021; CP, NDF, starch and EE still come from the TAB setting.
- The manuscript also states that the replay evaluates the selection made by frozen rules within the existing candidate pool (recipes with fixed as-fed amounts), and that adjusting the amounts fed to measured DM is outside its scope.

## 12. Status at the freeze

| No. | Item | Status |
|---|---|---|
| 1 | sha256 of the data file | registered (Section 2) |
| 2 | Parent protocol and world | measurement_repair, SD-H0, C0 |
| 3 | Evaluation units | 6 cells × 10 policies |
| 4 | K | settled: 10,000 for the main judgement combinations, 1,000 for the others, nested |
| 5 | Random streams | dry-run roots generated (attempts 1, 2, 100, 101, 200; private file `checks/dryrun_roots_private.json`); formal roots generated by `freeze.py` at the freeze |
| 6 | Main comparison units | confirmed: Q2_postUA_0p1, Q2_postUA_0p5 |
| 7 | Thresholds of Section 9 | confirmed |
| 8 | `dm_sd` for H | settled: 0.0145 in the main analysis (all farms); 0.034 (H-month) and the frozen value (H-frozen) for sensitivity |
| 9 | Driver, analysis script and manifest | completed; the six checks of Section 10, items 2–7, all pass on the final files (the cross-path check in its second run, see Section 10, item 4) |
| 10 | Read and confirmed by both authors | confirmed (2026-12-21, Wei Liu, Seojin Jang) |

## 13. Table of implementation checks

This table compares each statement of the protocol about the implementation with the code. Paths are relative to `<study_archive>/`. Line numbers in files of the parent protocol refer to the files as read on 2026-12-20, whose sha256 are registered in `code_sha256` of the parent protocol; sha256 of the driver files are registered in `FREEZE_RECORD.json`.

| # | Statement in the protocol | Evidence in the code | Result |
|---|---|---|---|
| 1 | The decision-maker observes seven nutrients and observes neither DM nor the derived energy column | `experiments_20261001/recourse/model.py:33–38` (`observe` takes only theta, removes the energy column and never reads `draws.d`); `model.py:19–20` (`NutrientObservation` rejects a DM or energy column); `nutrient_ids` of the parent training states are CP, NDF, starch, EE, ash, Ca, P and NEL_fixedDMI | Agrees. Observations cover all 8 ingredients × 7 components |
| 2 | Observation noise: additive N(0, (λ × SD of the frozen training sample)²); only observations are truncated to [0, 1], true values are unchanged | `revision_round3_20261002/information/scorer.py:100–115`; the scale is `post.sd` (`measurement_repair/run_measurement.py:151`), the SD of the training sample (`measurement_repair/posterior.py:64`, `scorer.py:88–97`) | Agrees. Fields with training SD 0 have noise 0; missing values stay missing |
| 3 | In arms 2, 3 and 3m the decision-maker sees the replaced measured Ca and P plus noise, and the working prior is unchanged | Observations come from theta of the test states through `observe` (`run_measurement.py:146`) and noise is added to them (`run_measurement.py:151`); the working prior is built only from training observations (`run_measurement.py:103, 106`; `posterior.py:58–64`), and `transform` receives neither true values nor DM (`posterior.py:91–93`) | Agrees, provided the driver replaces corn-silage Ca and P in theta before calling `observe`. The driver does so, as verified by Section 10, item 4 |
| 4 | At evaluation, the candidate pool is not screened again in any way that depends on the DM moments | The pool comes from the frozen `menus` of the parent protocol (`run_measurement.py:53`); `choose_from_scores` (`model.py:154–163`) takes the lowest score among all candidates and breaks ties by cost and key | There is no explicit screening. Whether a candidate score is finite does depend on `dm_mean`: `hypothetical` requires DM in (0, 1] (`model.py:48–49`), `delta_score` returns infinity for invalid rows (`model.py:151`), candidates with non-finite scores are skipped, and if all are non-finite the baseline is used (`model.py:161–162`). Section 8 therefore reports fallbacks by d̂ |
| 5 | `dm_mean` of T and T88 is the training-sample mean of each root and `dm_sd` the training-sample SD (ddof = 1) | `revision_round3_20261002/ablation/run_ablation.py:406–408` (`train.d.mean(axis=0)` and `train.d.std(axis=0, ddof=1)` are written to the frozen policy); read by `run_measurement.py:52` | Agrees |
| 6 | All 10 rules use `dm_sd` | Original delta: `optimization_round2/run_round2.py:35–42` calls `model.py:141–144` (variance = Σ(gradient × `dm_sd`)²); UA: `measurement_repair/uncertain_delta.py:76, 109` (DM variance term plus posterior nutrient variance) | Agrees |
| 7 | The score functions work with `dm_sd` = 0 | `model.py:143` rejects only negative values; `model.py:145–149` uses a step when the row SD is 0 (1 if the margin is below the tolerance); `uncertain_delta.py:18–24` treats zero variance in the same way; `uncertain_delta.py:34` rejects only negative and non-finite values | Agrees; confirmed by the test in Section 10, item 5 |
| 8 | Actual failure is evaluated with the true DM of the test state | `revision_round3_20261002/ablation/run_ablation.py:82–100` (`reference_arrays` calls `evaluate_reference` with the test `DrawSet`, which contains the true `d`) | Agrees. The driver writes measured corn-silage DM into `d` of the test state; the decision side meets d̂ only through `dm_mean` |
| 9 | Scoring and selection use the original code of the parent protocol; the driver replaces only the corn-silage column of `dm_mean` and `dm_sd` | `run_measurement.py:52` reads `dm_mean` and `dm_sd_sample_ddof1` from the `parent` dictionary and passes them to all score functions | Agrees: the driver copies the `parent` dictionary, replaces this column and calls `select_all` (`run_measurement.py:51–77`) without changing its code |
| 10 | Candidate recipes are fixed as as-fed amounts per cow and day | `ration_reliability_study/src/ration_reliability/evaluation/reference.py:773–774` (`q` of `evaluate_reference` is "kg as fed / head / d"); DM supply in the UA score is computed as `q × dm_mean` (`measurement_repair/uncertain_delta.py:77, 87`); `q` of the candidates comes from the frozen policy of the parent protocol (`run_measurement.py:52`) | Agrees. Changing d̂ changes the scores, not the amounts fed |
| 11 | At evaluation, the structural rows at the planning level and the domain status of Table 5-1 use the frozen `spec.d_hat` and do not follow d̂ of H | `reference.py:785` (`d_hat=spec.d_hat` when `q` is an array); `reference.py:802–804` (planning-level status is computed from `q`, `spec.d_hat` and nominal composition) | Agrees. This is part of the definition of the failure event in the parent protocol and is not changed here |
| 12 | The driver replaces the DM moments of the corn-silage column only; scoring and selection call the original functions of the parent protocol | `moments` and `select` in `external_replay_20261220/replay_common.py` (copy the frozen policy dictionary, replace `dm_mean` and `dm_sd_sample_ddof1`, call `run_measurement.select_all`) | Agrees. Verified by Section 10, item 2: with the frozen moments passed through this path, selections, fallbacks and failures for 6 cells × 10 policies equal the parent protocol state by state |
| 13 | When replacing states, the driver changes only corn-silage DM (and Ca and P in arms 2, 3 and 3m); the energy column is unchanged | `with_replacement` in `replay_common.py` (asserts after replacement that the energy column is unchanged element by element); energy density uses only NDF, lignin, starch, fatty acids, CP and ash (`ration_reliability_study/src/ration_reliability/nutrition/energy.py:228`), not Ca or P | Agrees |
| 14 | In arm 1, selections for the same d̂ do not depend on the DM measured that day and can be reused | `model.py:33–38` (`observe` does not read `d`); `run_measurement.py:51–77` (`select_all` receives only observations, posterior and DM moments); `execute` in `run_formal.py` caches selections by d̂ | Agrees; verified by Section 10, item 4, with a state-by-state path without reuse |
| 15 | The Duplessis data are read with a standard-library xlsx reader; the numbers of rows and farm-days and the canonical hash are asserted after reading | `read_xlsx`, `canonical_tables` and `farm_days` in `run_formal.py` (assert 340/340 rows, 88 farm-days and `TABLES_CANONICAL_SHA256`); `check_reader.py` | Agrees. Validated first on synthetic workbooks (column names with trailing spaces, empty cells, missing cells at the end; no Duplessis data), then on the real file against openpyxl cell by cell: all 2,030 cells of the DM sheet and 4,666 cells of the Minerals sheet agree, canonical hash `bdd5d4f6…3267` (Section 10, item 6) |
| 16 | The two levels of K are nested, and the other 8 policies save only the first 1,000 draws | `plan` in `run_formal.py` (K of each combination) and `outcomes` (the first `k_rest` draws for policies outside the main comparison) | Agrees; verified by Section 10, item 4 |
| 17 | The formal run checks the freeze record and the six checks before reading the data | `check_frozen` in `run_formal.py` (protocol, change log, driver, manifest, canonical hash, root file, K); `verify` and `collect` in `freeze.py` (check sha256, pass flags and the driver hashes at generation for each result file) | Agrees |
| 18 | The judgement tables are written directly by the script | `report` in `analyze.py` (`farm_table.csv`, `per_cell_results.json`, `judgments.json`, `judgments.csv`) | Agrees; Section 10, item 7, tests all branches |
