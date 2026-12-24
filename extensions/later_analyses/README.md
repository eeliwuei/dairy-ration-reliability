# Replay with measured dry matter and later exploratory analyses

Plans, scripts and registration records of the analyses made in December 2026. They are provided for provenance and
run only against the controlled study archive (saved states, frozen policies, licensed inputs and private seeds).
Aggregate results are in `data/aggregate_results/later_analyses_tables/`.

| Folder | Content | Status |
|---|---|---|
| `external_replay_20261220` | Frozen protocol v1.0, change log, driver, analysis script and freeze record of the replay with corn-silage dry matter measured on nine farms (Duplessis et al. 2024, doi:10.17632/fspgsfh2km.1, CC BY 4.0) | pre-specified, frozen 21 December 2026 |
| `external_replay_posthoc_20261223` | Frozen mean with the smaller dry-matter scale | exploratory, after the formal results |
| `incomplete_intake_20261223` | Saved rations re-evaluated with feed refusals; two failed attempts are kept | exploratory |
| `intake_aware_20261223` | Selection informed about refusals | exploratory |
| `mp_posthoc_20261223` | Saved rations re-evaluated for metabolisable protein | exploratory |
| `mp_aware_20261223` | Selection informed about metabolisable protein | exploratory |
| `referee_20261223` | Scoring factorial, pool size, cost, tolerance and dry-matter correction. "Referee" means internal reviews of the manuscript made with AI tools, not peer review by a journal | exploratory |
| `replay_loadcorr_20261223` | Replay with the corn-silage load corrected for farm dry matter; the attempt stopped by a check is kept | exploratory |

The registered replay protocol, its change log and some code comments are in Chinese. English translations of the protocol and
change log are in the same folder (`PROTOCOL_external_replay_v1.0_EN.md`, `CHANGELOG_EN.md`). They were made after the results
were known and are not registered documents; the Chinese files are the originals.

**Withheld values.** Licensed table values, a few values computed from them, dry-matter means of single farms and local
paths are replaced by `[withheld]`, `None` or placeholder paths. `ORIGINAL_SHA256.csv` lists every file with the SHA-256 of
the registered original and of the published copy, and marks which files were changed (`redacted`). Digests in
`FREEZE_RECORD.json` and in the `REGISTRATION.json` files refer to the originals, so they do not match redacted copies.
Restricted feed inputs, seeds, saved states and result files are not included.
The dry-matter means of single farms, masked in these copies, are given in Table S39.1
(`data/aggregate_results/later_analyses_tables/S39_1_farm_dm_context.csv`).
