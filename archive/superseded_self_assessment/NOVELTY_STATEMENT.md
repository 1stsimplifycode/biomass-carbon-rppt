# Novelty Statement

## Primary Contributions

1. **First end-to-end individual tree carbon estimation pipeline for a South Asian horticultural campus at sub-0.3 m GSD from freely accessible RGB satellite imagery.**
   - Prior work on Indian urban/campus trees (Singh et al. 2010; Singh et al. 2023) used coarser imagery (1–10 m) and aggregated stand-level estimates
   - This work demonstrates individual tree resolution at a scale previously only achievable with airborne or UAV surveys

2. **Self-supervised pseudo-label species classifier for tropical trees without field labels.**
   - Converts geometric priors (crown size, elongation, VI) to training labels
   - RF classifier then trained on high-dimensional texture+geometry features
   - Applicable to any tropical site where species-specific geometric signatures are known
   - This approach is not specific to GKVK and can be transferred with configuration changes

3. **Cross-tile NMS deduplication for overlapping inference tiles.**
   - Formally addresses the duplicate detection problem in sliding-window tree detection
   - Simple greedy centroid NMS implementable in any watershed-based pipeline
   - Reduces false detection rate from 3.3× overcount to near-1×

4. **Quantified 4-source Monte Carlo uncertainty for tropical campus carbon stocks.**
   - Allometric intercept, slope, CF, and BGB ratio each independently sampled
   - Provides 95% CI per species pool and total
   - Scalable to any site without modifying the uncertainty framework

## What This Work Does NOT Claim

- We do NOT claim a novel segmentation algorithm — Li et al. (2012) is an existing method
- We do NOT claim novel allometric equations — Jucker et al. (2017) equations are adapted
- We do NOT claim validated accuracy — absence of field measurements limits validation to plausibility checks
- We DO NOT claim that our carbon estimate is more accurate than Tier-2 approaches — it is positioned as a scalable Tier-1 compatible screening tool
