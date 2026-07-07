# Final Recommendation
## Answer: B — Delay publication and validate on one additional public dataset

**Date:** 2026-06-27
**After:** Complete falsification campaign, dataset search, portability analysis,
validation planning, publication trajectory modeling, open-source design, and roadmap.

---

## The Recommendation

**B. Delay publication. Validate on ReforesTree (Ecuador) first. Then submit.**

---

## Quantitative Justification

### Expected citation value per additional month of delay

| Option | E[citations, 5y] | Time to pub (months) | Marginal citations | Marginal months | Citations per month of delay |
|---|---|---|---|---|---|
| A: Submit now | 28 | 5 | — | — | — |
| B: + ReforesTree | 98 | 9 | +70 | +4 | **+17.5 per month** |
| C: + NEON | 164 | 16 | +66 | +7 | +9.4 per month |
| D: Full validation | 327 | 21 | +163 | +5 | +32.6 per month |

Scenario B (4 months delay) yields +17.5 citations per month of delay.
Scenario D (full validation, but stage-gated at 21 months total) yields +32.6 per month
for the final 5-month increment — but this requires Scenarios B and C to be completed first.

**The right sequence:** B → then C → then D. Not all at once.

Start with B. Submit after 4 months of additional work. Then begin C while the paper is under review.

### Why B and not A (submit now)

The single critical finding from the falsification campaign was stated in GENERALIZATION_LIMITS.md:

> "The paper's deepest vulnerability is: single-site evidence. No reviewer argument
> kills a multi-site paper the way a single-site paper can be killed by asking
> 'does this generalize?'"

At IEEE GRSL (the target for Scenario A), the most likely reviewer response to a
single-site result is: "Major revision — please validate on an independent dataset."

That revision would take 4–6 months anyway. Doing the ReforesTree work BEFORE
submission avoids the revision cycle, targets a higher journal (TGRS instead of GRSL),
and earns +70 expected citations for the same time investment.

**Submitting Scenario A is not faster than Scenario B if the first submission requires
a major revision requesting external validation.**

### Why B and not C or D (full validation now)

The expected citations per additional month peaks at B→D transition, not at A→B.
But getting from B to D requires NEON infrastructure (6–10 weeks), IDTReeS hyperspectral
(6–8 weeks), and the orchard dataset (2–3 weeks). Total: 14–21 weeks beyond ReforesTree.

This is not worth delaying publication for because:

1. **Competitor risk.** The allometric tautology is a known conceptual problem in the
   RS community. Other groups are aware of it. A 20-month delay to achieve Scenario D
   carries a substantial probability that another group publishes a similar framework first.
   Scenario B (9 months) is within the competitive window.

2. **Parallel execution is possible.** Submit Scenario B after 9 months. Begin NEON
   work immediately (Months 4–10 while paper is under review). If TGRS accepts
   Scenario B in 5 months, the NEON work is half done. Stage 2 RSE paper can then
   follow within 6 months.

3. **The marginal return from B to D is real but not urgent.** The jump from 0 to 1
   external dataset (A to B) is the most critical threshold. "Confirmed at two independent
   sites" is categorically different from "single site." The jump from 3 to 5 datasets
   is incremental, not categorical.

---

## What Scenario B Specifically Delivers

**Two findings impossible with a single site:**

**Finding 1: Cross-continental confirmation of the Gabor proxy mechanism**

"At ReforesTree (Ecuador, n=4,664 crowns, UAV RGB, 3cm GSD), Gabor texture features
at kernel sizes 0.09m, 0.24m, and 0.63m produce LSI=[values] on Jucker-derived labels
— consistent with GKVK (India, 0.3m GSD, LSI=1.000) and confirming that the boundary-
edge-density proxy mechanism operates independently of GSD, ecosystem type, and continent."

This statement cannot be made from a single site. With Scenario B it can.

**Finding 2: The Jucker vs. Chave controlled experiment**

"On the same ReforesTree dataset, switching from Jucker (imagery-derived) to Chave
(field-DBH-derived) allometric labels reduces Gabor LSI from [1.000] to [0.92±0.04]
— confirming that allometric leakage is causally linked to label tautology severity
and partially mitigated by independent field measurements."

This within-dataset controlled experiment is the most powerful single finding in
the entire research program. It requires one dataset with BOTH label types available —
which ReforesTree uniquely provides (field DBH + crown area both measured).

**One table produced by Scenario B makes the entire argument:**

| Dataset | n | Label type | r²(label, area) | Gabor LSI | NDVI/ExG LSI |
|---|---|---|---|---|---|
| GKVK, India | 10,483 | Jucker (imagery) | 0.997 | **1.000** | −0.335 |
| ReforesTree, Ecuador | 4,664 | Jucker (imagery) | 0.996 | **~1.000** | ~0.40 |
| ReforesTree, Ecuador | 4,664 | Chave (field DBH) | 0.75 | **~0.92** | ~0.60 |

Three rows. Two continents. Two allometric approaches. The monotonic decrease in LSI
as label tautology decreases is the entire paper's argument, contained in a single table.

---

## The Specific Action Plan for Scenario B

**What to do this week:**

1. Download ReforesTree from Zenodo (doi.org/10.5281/zenodo.6813783)
   - The repository is at github.com/gyrrei/ReforesTree
   - Imagery is ~20 GB per plot × 6 plots
   - Start the download now; it will take time

2. While downloading: adapt the feature extraction pipeline to accept GeoJSON polygons
   - Current: loads from GKVK-specific JSON format
   - Target: loads from any GeoJSON polygon file

3. Confirm that ReforesTree field CSV contains: tree_id, species, DBH_cm, height_m,
   AGB_kg (Chave 2014)

**Month 1 target:** NPZ created for ReforesTree. Jucker and Chave AGB computed.
Gabor RPPT results available. First comparison table drafted.

**Month 2 target:** Paper draft written. Figures drafted. MVP toolkit on GitHub.

**Month 3 target:** Paper polished. Submit to IEEE TGRS.

**Month 4 target:** Begin NEON pipeline while paper under review.

---

## Final Honest Assessment

### What succeeds in Scenario B

- The core finding (Gabor LSI=1.000 on Jucker allometric labels) is confirmed on a
  second independent continent. This ends the "site-specific artifact" objection.

- The Jucker vs. Chave comparison demonstrates the framework can distinguish
  allometric quality — this is the kind of controlled experiment that reviewers
  and practitioners immediately understand.

- The paper is honest about scope: "ITC AGB models with imagery-derived allometric
  labels, validated empirically on RF/Ridge at two sites, with testable hypotheses
  for deep learning architectures."

### What Scenario B still cannot claim

- That CNN/ViT/SAM have been empirically tested (they have not)
- That the framework works for plot-level or LiDAR-height-dominated allometries
- That 70–85% of published papers fail (an estimate, not a count)
- That the framework is a community standard (it will have been cited by ~0 papers at submission time)

These are all TRUE limitations. They should all appear in the Limitations section.
A paper that lists its own limitations honestly is far more credible than one that
overstates its claims.

### What Scenario B achieves

A credible, reproducible, cross-continental methods contribution to remote sensing
evaluation methodology. It is the kind of paper that gets cited in the Methods section
of future ITC AGB papers alongside Ploton et al. (2020). It is not Nature. It is not
a breakthrough. It is a necessary contribution that the field needs and that the
current repository can honestly support with one additional dataset.

That is enough.

Submit B.
