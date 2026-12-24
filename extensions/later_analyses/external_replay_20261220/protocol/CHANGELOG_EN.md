# Change log of the external_replay protocol

> **Translation note.** English translation of `CHANGELOG.md`, made on 24 December 2026, after the results were known. The Chinese file is the registered original; if the two differ, the Chinese text applies. The translation was prepared with an AI tool and follows the published copy, in which licensed values are replaced by `[withheld]`. The draft files have Chinese names, which are kept.

This file is frozen together with `PROTOCOL_external_replay_v1.0.md`; the sha256 of both are registered in `FREEZE_RECORD.json`. The protocol contains only the rules in force. This file records all changes and corrections from v0 to v1.0 and the voided dry runs.

## Archive of drafts

v0 was a draft text given by an author in conversation and has no separate file. The files of v0.1–v0.8 are kept in `<study_archive>/drafts/`:

| Version | File | sha256 |
|---|---|---|
| v0.1 | `冻结协议草案_external_replay_v0.1_20261220.md` | `96ecea1712c53a1e1abd0b9fc8893eef5025ba30b3fc8e97de4d44ef5c2b5907` |
| v0.2 | `冻结协议草案_external_replay_v0.2_20261220.md` | `7d68498385d852b8d0534aa3ab424d688453fb3c49624a2e564c1ac6a8127ca5` |
| v0.3 | `冻结协议草案_external_replay_v0.3_20261220.md` | `a4c912af58e8bb2f6b3fe205fbf58f876517d5827cd92dea0a3c32822f5d4bf7` |
| v0.4 | `冻结协议草案_external_replay_v0.4_20261220.md` | `615a09c448ffdd24c260f9279dca1110d2f23f543792630575f595dfc312678b` |
| v0.5 | `冻结协议草案_external_replay_v0.5_20261220.md` | `676f972ccf951e22205444e344794ada5dbf88b3d62ef24aa392514d42b67713` |
| v0.6 | `冻结协议草案_external_replay_v0.6_20261220.md` | `1139d35872a6e9ef0bca579ed2ceafcca61a99281c3bd54f267f6a3b6334247f` |
| v0.7 | `冻结协议草案_external_replay_v0.7_20261220.md` | `f0f908f47c4e0f75d5785e62e2a66780854a5fb5d3c441deaf1009bedcc5fd3f` |
| v0.8 | `冻结协议草案_external_replay_v0.8_20261220.md` | `1cd8f431a7ed8e9f61411091f8fd705e006c8979eaf0b8754c80dabd75dc8a95` |

## v0.1 (relative to v0)

- Open items 1, 2, 3 and 5 were filled in from the actual configuration of the repository, and values were proposed for 4 and 6.
- The DM scale used by the decision-maker, `dm_sd`, was added to Section 6. The frozen score contains this term and v0 had not dealt with it.
- The table-value arm uses the frozen DM mean of each root instead of the literal [withheld].
- The code for "DM known" was changed from K to D, to avoid confusion with the number of draws K.
- Rules for summarising the three training roots, the computation of the Monte Carlo standard error and the way Ca and P are observed in arms 2 and 3 were added.
- The clause on conditional sampling was removed from Section 5, because all evaluation units have the independent structure C0.

## v0.2

- `dm_sd` for H: the main analysis uses 0.0145, computed in advance from an independent source, and the frozen value [withheld] becomes a sensitivity analysis. It is disclosed that the round-2 RMSE of 1.46 was known before the freeze. Diagnostics and cost reports were added.
- A sensitivity analysis with a monthly `dm_sd` of 0.029 was added (changed to 0.034 in v0.4).
- K has two levels: 10,000 for the main judgement combinations of the main-comparison policies and 1,000 for the others.
- The rule for ties uses the standard error of the paired difference.
- The judgement over three roots was fixed: the condition on farm counts must hold for all three.
- Section 10, "Dry runs and regression checks", was added.
- The table-value arm is called the "frozen prior mean" in the manuscript.
- The main comparison units and all thresholds were confirmed by the authors.

## v0.3

- H-month states its assumption on the correlation ρ between adjacent months, and double counting of day-to-day variation was corrected. Two sensitivity levels were listed, for ρ = 0.5 and ρ = 0.
- The formula and value of `dm_sd` in the main analysis were checked; 0.0145 is used for all farms, including farms 6 and 7 with only 4 days.
- The dry run was split into a deterministic and a statistical check. The statistical check uses the combined standard error of the two runs, and the rule for a rerun was written down.
- Counting in the judgement was aligned with the rule for ties, so that the three results are mutually exclusive and cover all cases.

## v0.4

- H-month keeps only the level for ρ = 0 (0.034); ρ = 0.5 is not run.
- The decision rules were changed to:
  - clearly reduced: R ≤ 0.5, at most 1 farm up and at least 5 down;
  - still clear: R > 0.8;
  - all else: inconsistent.
  - Ties do not count towards either threshold.
- **Correction**: all 10 rules use `dm_sd`; v0.1–v0.3 wrongly stated that only the UA rules do. The original diagnostic was to "look at the direction on rules that do not use `dm_sd`". Comparison with the code showed that no such rule exists, so the diagnostic had no object and was replaced by the decomposition with H-frozen and T. H-frozen uses K = 10,000 for the main-comparison policies.
- Rules for interpreting the decomposition were written in advance.
- D was renamed "corn-silage DM known". The excess failure relative to D measures corn silage only and is kept apart from item 6b of the study plan.
- Section 13, "Table of implementation checks", was added: each statement of the protocol about the implementation is compared with the code, with file and line numbers. As a result, reporting of fallbacks by d̂ was added.
- R and the farm counts are both checked for each root and hold only if all three satisfy them.

## v0.5

- D is not guaranteed to be a lower bound and is called the "reference with corn-silage DM known". E_H and E_T keep their sign. F_D is reported by farm, next to the mean DM of the farm.
- The "direction" of the decomposition is judged from the summed difference of each root and its standard error.
- A stability threshold was added for the denominator of R: if Σ_f E_T is smaller than 2 times its standard error, R is undefined.
- Section 13 now covers the definition of candidate recipes (fixed as-fed amounts) and the use of the frozen `spec.d_hat` at the planning level of the evaluation. The limitations in Section 9 and in the manuscript were extended accordingly.
- The two levels of K stay nested: K = 1,000 uses the first 1,000 of the K = 10,000 draws.

## v0.6 (from the implementation of the driver)

- The statistical check was redesigned: attempt 1 was judged as failed (see below), and each state now receives its own independent TAB value of corn-silage DM.
- The files of the driver, the environment and the reuse of selections were described.
- The Duplessis data are read with the standard library (the frozen environment has no openpyxl, and no dependency is added).
- Items 12–15 were added to Section 13.

## v0.7

- Section 10:
  - attempt 1 is stated as voided, with the reason;
  - the design and decision rule of attempt 2 were written before it was run;
  - the deterministic cross-path check and the validation of the xlsx reader on the real file were added.
- After reading the data, the formal run asserts the numbers of rows and farm-days and the canonical hash of the parsed tables.
- The resource estimate was replaced by measured values: about 6.5 hours with two processes. The estimate "upper limit about 15 hours" of v0.4 is no longer used.
- The table by farm in Section 8 shows mean farm DM, F_D, F_T and F_H side by side.

## v0.8

- Section 10 records that attempt 2 passed by the rule, and the diagnosis of equal signs in 6 cells.
- The checks were rerun on the final files. The list of files and the version number were moved to a separate manifest, `driver_manifest.json`.
- The analysis script `analyze.py` and its branch tests `test_analyze.py` are frozen as well, and the judgement table is written directly by the script.
- The statement on the number of rows in Section 2 was corrected.

## v1.0 (relative to v0.8, from the authors' comments on v0.8)

- **The conclusion on attempt 2 was rewritten**:
  - The protocol files, file times, dispatch records and `DECISIONS.md` of the parent protocol measurement_repair were consulted. They confirm that its test roots were generated at the same moment as all rules were frozen, that formal draws were made only once and that these test states were not used while the rules were being settled. The evidence is given in Section 10, item 3, and the conclusion remains sampling variation on the side of the parent protocol.
  - The manuscript reports the two independent dry-run samples (40,000 new states per cell in total) as independent repeats of the test of the parent protocol.
- **The grounds for "the path for constructing states did not change the failure rate"** are now the paired differences between replaced and retained DM and the bitwise reproduction of the parent test states. The comparison of failure rates in attempt 2 itself carries the difference in level on the parent side and is no longer used as grounds for this statement.
- **The text was split**: the protocol contains only the rules in force, without version marks, and all changes are in this file.
  - The old estimate of 15 hours was removed from Section 5; only measured values are kept.
  - The wording "two levels of H-month" was removed from Section 6; only 0.034 is given.
  - Section 10 was renumbered: 1 timing, 2 deterministic, 3 statistical, 4 cross-path, 5 zero variance and interface, 6 reader, 7 branch tests of the analysis script, 8 final files and freeze record. Section numbers quoted in the driver code were updated.
- **The table of open items in Section 12** was updated to the actual status:
  - K is settled at 10,000 and 1,000;
  - dry-run roots have been generated; formal roots are generated at the freeze;
  - the driver, analysis script and manifest are complete, and the six checks were run on the files that were final at the time (cross-path attempt 100 failed, see below);
  - item 10, "Read and confirmed by both authors", was added.
- **Section 13**:
  - item 15 now gives the validation on the real file (2,030 cells of the DM sheet and 4,666 cells of the Minerals sheet agree cell by cell, and the canonical hash);
  - items 16–18 were added: saving with nested K, checks of the freeze, and output of the judgement table.
- **Section 7**: the code 3m for the multiplicative shift was added to the table of arms, with K.
- **The items checked by the freeze record were aligned with Section 10** and increased from two to six: deterministic, statistical, cross-path, zero variance, reader, and branch tests of the analysis script.
  - `freeze.py` is new: it registers the sha256 of the result files one by one and also generates the formal roots.
  - `check_reader.py` is new: it turns the reader validation made in a temporary directory in v0.7 into a formal check script, with the same method.
  - `test_analyze.py` now writes a result file.
  - `run_formal.py` checks the six items one by one before running (`freeze.verify`) and checks the sha256 of this file and of the protocol.
  - `check_reader.py` and `freeze.py` were added to the driver manifest, whose version is now v1.0.
- **Reruns**: the rerun on the final files at v0.8 was voided because the driver files changed afterwards; its results are kept in `checks/SUPERSEDED_final_rerun_v0.8/`. After a section number in a comment of `dryrun.py` was corrected, a rerun that had just started was also stopped (`checks/ABORTED_restart/`). The six checks were then run in full on the final files, and the cross-path check failed (see "Cross-path check, attempt 100" below); this batch is kept in `checks/SUPERSEDED_final_cross_attempt100_FAILED/`. After item 4 of Section 10 was revised, all six checks were rerun, with results in `checks/final/`. The statistical check was reproduced deterministically with the same roots as attempt 2, and failure rates had to equal those of the original run exactly.

- **Confirmation by the authors**: on 2026-12-21 both authors confirmed the text of the reading version (sha256 `b8e7b0ffac1fee8e7690e2e3ed2fab9671ca5d46f4eef6cbaa26ffa3d5a4da3f`). The frozen version differs from it only in the status of item 10 in Section 12, and this file only gained the present entry. The reading version is kept in `checks/read_version_20261221/`.

## Voided dry run: statistical check, attempt 1

- **Design**: 20 pseudo farm-days × 1,000 common draws, with standard errors on the dry-run side clustered by draw k.
- **Result**: 17 of 60 comparisons exceeded 3 standard errors (7 in root0 and 8 in root2 of A, 2 in root1 of C), so the check was judged as failed by the rule.
- **Diagnosis** (`checks/diag_stat_attempt1.py`, dry-run data only): the cause is a flaw in the design, not an error of the driver.
  - Failure changes strongly with the corn-silage DM of the day. Within one cell, the failure rates of the 20 pseudo farm-days ranged from about 0% to 30%, with correlations with DM of −0.57 to −0.77.
  - The DM of the 20 pseudo farm-days was drawn only once and shared by all draws. The means drawn for root0 and root2 of A were high (0.367 and 0.377; frozen mean [withheld]) and that for root1 of C was low (0.343), so the failure rates of all policies shifted in the same direction.
  - The standard error clustered by draw k does not include this variation between days. With two-way standard errors by draw × day, all 60 comparisons are within 3 standard errors (|z| ≤ 1.15), but the standard error is then about 1 percentage point and the test has almost no power.
- **Action**: attempt 1 was not passed by using the two-way standard error. The design was changed to independent DM for each state and run as attempt 2 with newly generated dry-run roots. The results and diagnosis of attempt 1 are kept in `checks/dryrun/stat_*_attempt1.json` and `checks/dryrun/diag_stat_attempt1.json` and are stated in the methods section of the manuscript.
- **Implication for the formal run**: in the formal run the DM of each farm-day is measured and inference is conditional on these farm-days, so the standard error of Section 8, clustered by draw k, is appropriate. The failure rate of a single farm will, however, depend strongly on its DM level, in line with the interpretation "coverage of the candidate pool" in Section 9.

## Failed check: cross-path attempt 100 (2026-12-21)

- **Original rule**: the candidate index of the selected recipe, fallback flags, failures by state, violations by row and cost are identical between the two paths, and the analysis results are identical.
- **Result**: failed. In 405 combinations and 58,500 expanded states, the candidate index differed in 46 places in 41 combinations, all under H; 45 were on pseudo-farms 3 and 4 (40 for Q2_postUA_0p5 and 5 for Q2_postUA_0p1) and 1 on pseudo-farm 7 (arm 3, Q2_ideal_delta). The other four fields and the analysis results were identical. The other five checks of the same batch passed.
- **Cause**: the candidate pool of the parent protocol contains near-duplicate recipes. The formal path computes scores in blocks of 128 states and the checking path state by state; their rounding errors differ (score differences of 10⁻¹⁹ to 10⁻¹⁷ in the 3 places examined), so the minimum fell on different indices of the same recipe. Recomputation of the 41 combinations state by state showed that all 46 differences are exchanges between 141 and 361 or between 314 and 534, with a largest difference in amount of 2.0 × 10⁻¹³ kg/day. Scripts and data are in `checks/SUPERSEDED_final_cross_attempt100_FAILED/diagnosis/`; no Duplessis data were used.
- **Revision** (made after this failure had been seen, with the agreement of the authors): in Section 10, item 4, "the index of the selected recipe is equal" became "the selected recipes belong to the same recipe class". Recipe classes are defined by a threshold of 10⁻⁹ kg/day; 9 near-duplicate pairs form 5 classes, and the list is fixed in `check_cross.py`. The other four fields and the analysis results must still be identical.
- **What did not change**: the execution path, selection, evaluation and analysis code of the formal run, the decision rules of Section 9, and the candidate pool and selection code of the parent protocol.
- **Action**: attempt 100 stays recorded as failed and is not re-judged by the new rule. After the revision was written, new dry-run roots (attempt 101) were generated for another run. Changes to `check_cross.py` and `freeze.py` changed the driver hashes, so the other five checks were all rerun as well.
- **Code changes**: `check_cross.py` gained the recipe classes, a record of each difference and saved arrays of the checking path; `freeze.py` now registers the result file of attempt 101. The new comparison function was first tested on the arrays of attempt 100: the 46 exchanges within classes were accepted, while exchanges between classes, any change to the other four fields and an incomplete list were all rejected (`diagnosis/test_compare.py`).
- **The checking path was made parallel**: attempt 101 was first started in a single process and stopped on purpose after a few minutes, before path 1 was finished and before any comparison was produced (partial files are kept in `checks/ABORTED_restart/final_attempt101_serial_before_parallel/`). Path 2 of `check_cross.py` was then changed to several processes, with one task per combination; `select_all` is still called separately for each state and the computation is unchanged. `diagnosis/test_parallel.py` tests that parallel and single-process results agree. Attempt 101 was run from the start with the same roots.
- **Result of attempt 101**: passed. There were 0 differences between classes and 1 index difference within a class (314 and 534); the other four fields and the analysis results are identical. The other five checks all passed on the same final files.

## Other records kept

- A cross-path check stopped midway (code before v0.8): `checks/cross/ABORTED_pre_final_path1_attempt100`, `checks/logs/ABORTED_pre_final_cross_attempt100.log`.
- Results of the deterministic check and the zero-variance test before v0.8: `checks/deterministic/`, `checks/dryrun/zero_sd_attempt1.json`.
- Record of the reader validation of v0.7: `checks/xlsx/real_file_reader_validation.json`.
- All access to the data before the freeze: `PRE_FREEZE_ACCESS_LOG.md`, entries 1–19.
