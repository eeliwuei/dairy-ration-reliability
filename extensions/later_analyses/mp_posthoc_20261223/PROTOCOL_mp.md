# Metabolizable-protein re-evaluation (exploratory; written before any MP outcome of a study ration was computed)

2026-12-23. The failure event uses a crude protein (CP) target from an example cow (NASEM 2021, Table 21-3). CP says
nothing about ruminal degradability. This analysis asks whether the SAVED rations also supply the metabolizable protein (MP)
that the same report recommends. Measurement experiment, cases A and C, C0/TAB, three replicates, 20,000 saved states
each, ten saved rules plus the fixed Q2 ration. Nothing is retrained, reselected or redrawn; the rules do not know about
MP. The authors had seen all earlier results. Exploratory: no protocol verdict changes. What had been seen before this
text was fixed: only absolute differences between our code and the software on 60 (state, ration) pairs (< 1e-6 g/d).

**MP supply and recommendation.** NASEM (2021) Chapter 20 equations as implemented in nasem_dairy 1.0.2: microbial N from
RDP and rumen-digested NDF and starch, capped at RDP supply; digested RUP by feed; recommendation = (scurf + metabolic
fecal + milk + body gain) / 0.69 + gestation / 0.33 + endogenous urinary (Eq 6-14a). Same cow as the study (700 kg, 43
kg/d milk, 3.26% true protein, day 200, 110 days pregnant, frame gain 0.10 and reserve gain 0.21 kg/d). The metabolic fecal
term depends on the DM and NDF of the state, so the recommendation varies by state. All supplied DM is eaten.
CP, NDF, starch and DM come from the state. Protein fractions, degradation rate, RUP digestibility and ADF:NDF are fixed at
table values: the uncertainty model has no such columns, so MP variability is understated.
NASEM calls these values recommendations given mainly for general comparison; individual amino acids are not judged here.

**Events.** Short = supply < recommendation - 1e-6 g/d. ADD = saved failure or short. SWAP = failure in the other eight rows
(violated or unknown) or short, i.e. MP instead of CP.

**Sensitivity, one at a time.** Target efficiency 0.64, 0.66 (mean observed), 0.74; microbial N x0.9, x1.1; RUP x0.9, x1.1
(RDP by difference); tabulated RUP without the regression intercept; constants and form printed in Chapter 6 instead of 20.

**Outputs.** By case, replicate, rule: short rate, supply/recommendation percentiles, mean shortage, RDP % of DM (against the
10-12% NASEM advises); 2 x 2 table of CP row and MP; ADD and SWAP failure; share of states in which no ration of the pool
meets the nine rows, MP, or both. Paired contrasts as in the incomplete-intake analysis.

**Reading, fixed now.** (1) CP target against MP: "conservative" if at most 5% of the CP-satisfying states are short for every
rule in every cell of both cases; "lenient" if more than 5% for every rule and cell; otherwise "mixed". Reported for S0 and
every sensitivity. (2) A contrast is "preserved" if <= -2 SE in all three replicates, "reversed" if >= 2 SE in all three,
otherwise "not resolved"; contrasts not preserved for the saved event are not counted. A conclusion is robust to the protein
criterion if preserved in both cases under ADD and SWAP for S0, EFF64, EFF74, MIC90 and MIC110. All outcomes are reported.

**Gates.** Saved failure flags and row flags must be reproduced exactly; pool flags must match the saved flags at the saved
choices. The published software is afterwards run on a random sample of saved choices as an independent check.
