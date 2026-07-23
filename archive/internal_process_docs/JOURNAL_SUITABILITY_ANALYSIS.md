# Journal Suitability Analysis

> **UPDATE (2026-07-07):** this analysis's shortlist (Ecological Indicators,
> Ecological Informatics, Environmental Modelling & Software, Remote Sensing MDPI,
> ISPRS) is all APC-based. A hard requirement for genuine Diamond OA (no fee to
> authors or readers) narrowed the actual target to **iForest — Biogeosciences and
> Forestry** (SISEF; verified via DOAJ), which was not evaluated here because this
> analysis did not have that constraint in view at the time. `MANUSCRIPT_DRAFT.md`'s
> header is the current source of truth for the target venue. The scope-fit and
> acceptance-risk reasoning below remains a useful reference for the APC venues it
> does cover, in case the Diamond OA requirement changes.

**Scope of this document:** evaluates fit between the revised manuscript (a
single-site GKVK core dataset plus a real, narrower NEON field-data external check,
RGB-only imagery, diagnostic-methodology paper introducing RPPT and four leakage
metrics with a five-category leakage taxonomy, multi-model statistical benchmark, and
7 figures) and seven candidate Q1 venues. Verified facts (aims/scope language, article
types, impact metrics) are cited to their source below. Impact factors and quartiles
change annually — **the numbers below should be re-verified against Clarivate JCR /
Scopus CiteScore at the time of submission**; figures marked "verified this session"
were checked via live search on 2026-07-03 and should still be re-checked before use in
a cover letter, since metrics update annually and search-engine snapshots can lag.

---

## 1. Remote Sensing (MDPI)

**Fit: Good, lowest barrier to entry.**

**Strengths for this paper:**
- Broad scope covers exactly this kind of applied/methodological ITC remote sensing
  study; no requirement for a novel sensor or SOTA architecture.
- Open access, fast review cycle — suitable if priority/timing matters.
- Accepts single-site case studies with an explicit limitations section, provided the
  methodological contribution (RPPT, four metrics) is the selling point rather than
  the AGB numbers themselves.
- Diagnostic/critique-of-methodology papers (e.g., papers auditing evaluation
  practice in remote sensing ML) have precedent in this venue.

**Weaknesses:**
- Perceived (rightly or not) as a lower-prestige venue than ISPRS P&RS or IEEE TGRS
  by some tenure/promotion committees; large paper volume can dilute visibility.
- Reviewers may be less statistically rigorous than at ISPRS/TGRS, which cuts both
  ways: easier acceptance, but also less rigorous vetting of the RPPT claims — the
  authors should not treat MDPI acceptance as external validation of the method's
  soundness.

**Additional experiments needed before submission:** none beyond what Tasks 1–8 of
this revision already add. This is the venue where the current single-site scope is
least likely to draw a desk rejection.

---

## 2. ISPRS Journal of Photogrammetry and Remote Sensing

**Fit: Moderate — contribution type must be reframed.**

Aims/scope (verified): the journal covers "sensors, theory and algorithms, systems,
experiments, developments and applications" in remote sensing/photogrammetry, and
seeks "high quality, peer-reviewed, preferably previously unpublished papers of a
scientific/research, technological development or application/practical nature"
[ScienceDirect ISPRS JPRS page].

**Strengths for this paper:**
- The "theory and algorithms" remit fits the RPPT framework and the analytical
  boundary-edge-density derivation well — this is exactly the kind of methodological
  contribution ISPRS JPRS publishes alongside sensor/system papers.
- High rigor bar aligns with the statistical additions in this revision (bootstrap CI,
  permutation tests, multi-model benchmark).

**Weaknesses:**
- ISPRS JPRS reviewers strongly favor either (a) large multi-site/multi-sensor
  studies or (b) a genuinely new algorithm/architecture. A single-site diagnostic
  paper without a proposed *fix* (only a diagnostic) risks a "so what do we do about
  it" rejection.
- Typical accepted papers report substantially larger and/or multi-region datasets
  than n=10,483 crowns at one site.

**Additional experiments needed:**
1. A genuine cross-site or cross-sensor replication (this is why Task 2/real
   ReforesTree validation matters specifically for this venue).
2. A proposed mitigation, not just detection: e.g., demonstrate that training on
   allometric residuals (rather than raw AGB) as a target produces a model with lower
   LSI without sacrificing practical utility, framed as a corrective recommendation,
   not only a diagnostic.

---

## 3. IEEE Geoscience and Remote Sensing (TGRS / current Letter target GRSL)

**Fit: Weak for TGRS as full paper; original GRSL Letter framing was reasonable but constrains scope.**

**Strengths:**
- IEEE GRSL/TGRS readership is the correct audience for a leakage-diagnostic paper —
  this is exactly the community publishing the R²>0.80 ITC AGB results this paper
  scrutinizes.
- The mathematical formalism (LSI, PDS, RBIS, GRI derivations) matches TGRS's
  preference for closed-form, reproducible metrics over purely qualitative critique.

**Weaknesses:**
- TGRS reviewers are traditionally the most demanding on statistical benchmarking
  breadth (multiple models, ablations, significance testing) — this revision's Task 3
  and Task 5 additions are necessary, not optional, for this venue.
- TGRS strongly prefers technical/algorithmic novelty (a new architecture, a new
  sensor fusion method) over a purely diagnostic/critical contribution. A paper whose
  main claim is "a common practice in this field is wrong" is a harder sell here than
  at Ecological Informatics or Environmental Modelling & Software, where methodology
  critique papers are more established as a genre.
- 5-page GRSL Letter format cannot hold the expanded statistical and multi-model
  content this revision adds — hence the decision (Task 5) to restructure as a
  full-length paper, which points away from GRSL as the format and toward TGRS full
  paper or a different venue entirely.

**Additional experiments needed:** the full multi-model benchmark (Task 5), and
ideally a demonstration on a second sensor modality (even a second RGB source at
different GSD) — TGRS reviewers respond well to "does this hold at a different
resolution" tests, which this paper's three-Gabor-scale result already partially
answers but only within one site.

---

## 4. Ecological Informatics

**Fit: Strong.**

**Verified 2026 metrics:** Impact Factor 7.3, Q1 in its category [journalimpact.org /
research.com Ecological Informatics 2026 pages — re-verify at submission]. Aims/scope
(verified): "high quality, peer-reviewed articles on all aspects of computational
ecology, data science... interdisciplinary focus at the crossover between ecology and
informatics... image-based monitoring, sensor-based data acquisition, and ecological
data modeling and prediction" [ScienceDirect Ecological Informatics page].

**Strengths for this paper:**
- This is close to an ideal scope match: the paper is fundamentally about the
  interaction between an ecological quantity (AGB), an allometric model, and an
  imagery-derived informatics pipeline. Diagnostic/methodological critique of
  ecological modeling practice is a recognized and well-received genre here.
  Ecological Informatics has historically been receptive to papers that improve
  ecological-modeling *practice* rather than only reporting a new predictive result.
- The RPPT protocol, positioned as a reusable practitioner checklist (already present
  in the Appendix), fits this journal's applied, tool-oriented readership well.

**Weaknesses:**
- Ecological rigor expectations (species-level allometric validity, field
  measurement standards) are higher here than in a remote-sensing-only venue; the
  "AGB labels are allometric proxy values, not field-validated measurements"
  caveat already in the manuscript will draw closer scrutiny from biometrician
  reviewers at this venue than at ISPRS/TGRS.

**Additional experiments needed:**
1. A comparison against at least one field-measured (not imagery-derived) allometric
   benchmark, even a small one, would substantially strengthen fit here — this
   journal's reviewers are more likely than remote-sensing venues to require it.
2. Explicit discussion of species-specific allometric parameter uncertainty (the
   Jucker equation's calibration population vs. the actual GKVK species mix).

---

## 5. Environmental Modelling & Software

**Fit: Strong, if reframed around the open-source RPPT toolkit.**

Aims/scope (verified): the journal seeks contributions that "improve our capacity to
represent, understand, predict or manage the behaviour of natural environmental
systems... and to communicate those improvements to a wide scientific and
professional audience," accepting research articles, reviews, introductory overviews,
and position papers [Elsevier EMS Guide for Authors].

**Strengths for this paper:**
- This journal explicitly values software/tool contributions, not just novel
  predictive results — the open-source `src/evaluation/leakage_metrics.py` and the
  RPPT five-step practitioner checklist are a natural fit for their "software" remit,
  more so than at any of the four other venues.
- A methodology/diagnostic paper that changes modeling *practice* across a field
  (the stated goal in Section VI) matches this journal's explicit "communicate
  improvements to a wide... audience" framing better than a narrow technical result
  would.

**Weaknesses:**
- Environmental Modelling & Software reviewers will expect software-engineering
  rigor around the released code (tests, documented API, versioning) that goes beyond
  what is typically expected in a remote-sensing methods paper.
- The journal's core readership models broader environmental systems (hydrology,
  land-use, biogeochemistry); a remote-sensing-specific paper needs an introduction
  that motivates the leakage problem for that broader audience, not just an ITC AGB
  audience.

**Additional experiments needed:**
1. Package the diagnostic code as an installable, tested module (not just a script)
   with a documented API — treat this as a required deliverable for this venue
   specifically, more than for the other four.
2. A brief demonstration that the RPPT protocol applies to a second, non-Gabor
   feature type end-to-end (already partially present via the VI ensemble analysis)
   framed explicitly as a software usage example.

---

## 6. Ecological Indicators

**Fit: Strong — arguably the single best scope match for the metrics contribution specifically.**

**Verified 2026 metrics:** Q1 in Decision Sciences, Ecology, and Ecology/Evolution/
Behavior/Systematics categories; SCImago SJR 1.959 [SCImago / research.com Ecological
Indicators 2026 pages — re-verify at submission]. Aims/scope (verified): the journal's
"ultimate aim... is to integrate the monitoring and assessment of ecological and
environmental indicators with management practices," explicitly covering "theoretical,
modelling and quantitative applications such as index development" and "new indicators
and new approaches and methods for indicator development, testing and use"
[ScienceDirect Ecological Indicators page].

**Strengths for this paper:**
- This is, word-for-word, what this paper is: PDS, RBIS, LSI, and GRI are four new
  *indices*, developed, tested, and validated (including a real external NEON check and
  extensive robustness/sensitivity testing) against a documented failure mode. Few
  journals in this space state "index development... testing and use" as directly in
  their scope.
- The journal's applied-management framing fits the RPPT practitioner checklist
  (Appendix) well — it is written as a usable protocol for practitioners, not only a
  theoretical contribution.

**Weaknesses:**
- Less remote-sensing-specific readership than Ecological Informatics, ISPRS, or
  Remote Sensing — the imagery/Gabor-texture-specific material (Sections IV-C, V-A–D)
  may need a more accessible framing for readers less familiar with texture features
  and GSD.
- Historically publishes shorter, more indicator-focused papers; this manuscript's full
  theoretical (Section III) and multi-model statistical (Section V) apparatus may need
  trimming or heavier reliance on supplementary material to fit typical article length.

**Additional experiments needed:** none beyond what this revision already adds; this is
a strong near-term target given the current real evidence base.

## 7. ISPRS Open Journal of Photogrammetry and Remote Sensing

**Fit: Moderate — same scope as ISPRS JPRS (Section 2) at a more accessible acceptance tier.**

**Verified 2026 metrics:** SCImago SJR 1.463, H-index 14–15 [Editage / research.com
ISPRS Open Journal pages — re-verify at submission]. Gold open access since 2021,
CC BY or CC BY-NC-ND licensing [ScienceDirect / DOAJ]. Aims/scope (verified): identical
language to the flagship ISPRS JPRS — "sensors, theory and algorithms, systems,
experiments, developments and applications" in photogrammetry/remote sensing
[ScienceDirect ISPRS Open Journal page], published by the same society (ISPRS) as a
newer, fully open-access sibling of the flagship journal.

**Strengths for this paper:**
- Same scope fit as ISPRS JPRS (Section 2 above): the "theory and algorithms" remit
  suits RPPT's analytical derivation and diagnostic framework well.
- As a younger, currently lower-impact-metric journal than its flagship sibling, it
  carries a meaningfully lower bar for the "large multi-site validated result" standard
  that makes flagship ISPRS JPRS a reach target (Section 2) — a more realistic near-term
  fit for a single-primary-site paper with one real (if narrower) external validation.
- Gold open access matches this paper's own open-source/reproducibility framing.

**Weaknesses:**
- Same substantive concern as flagship ISPRS JPRS: reviewers drawn from the same
  photogrammetry/remote-sensing community may still expect either a proposed
  algorithmic fix (not just a diagnostic) or broader multi-site validation.
- Lower current impact metrics than the other Q1-verified venues in this analysis,
  which may matter for some author career considerations even though the scope fit is
  good.

**Additional experiments needed:** same as ISPRS JPRS (Section 2) — a genuine second-site
replication and/or a proposed mitigation strengthen fit considerably, though the bar is
somewhat lower here than at the flagship journal.

---

## Acceptance Risk Summary (qualitative, based on current real evidence only)

| Journal | Scope fit | Evidence bar met? | Qualitative acceptance risk |
|---|---|---|---|
| Ecological Indicators | Excellent (index development is literally the scope) | Yes | **Lower risk** |
| Ecological Informatics | Excellent (computational ecology + diagnostics) | Yes | **Lower risk** |
| Environmental Modelling & Software | Strong (values open-source tooling) | Yes, if code is packaged (Missing Experiments Checklist item 12) | **Lower-to-moderate risk** |
| Remote Sensing (MDPI) | Good (broad applied scope) | Yes | **Lower risk** (fallback) |
| ISPRS Open Journal of P&RS | Moderate (theory/algorithms remit, lower bar than flagship) | Partially — no proposed fix, single primary site | **Moderate risk** |
| ISPRS JPRS (flagship) | Moderate (same remit, higher bar) | No — expects multi-site or a proposed algorithmic fix | **Higher risk** |
| IEEE TGRS | Weak for a diagnostic-only contribution at full-paper length | No — prefers technical/algorithmic novelty | **Higher risk** |

This table reflects the manuscript's *current* real evidence base (one primary site, one
narrower real external field-data check, no proposed algorithmic fix). It is not a
prediction of any specific editorial outcome.

## Recommendation

Given the current manuscript scope (one real primary site, one real but narrower NEON
external field-data check, RGB-only, real multi-model statistical benchmark, no second
imagery-based dataset validated on real data), the three strongest realistic near-term
targets are **Ecological Indicators**, **Ecological Informatics**, and **Environmental
Modelling & Software** — all three have explicit, verified editorial appetite for
methodology/diagnostic/index contributions and open-source tooling, which matches what
this paper actually offers (a diagnostic toolkit, four new indices, and reusable code,
not a new SOTA predictive model or a multi-site validated result). **Remote Sensing
(MDPI)** is a safe fallback with the lowest barrier to entry. **ISPRS Open Journal**
is a moderate-risk target worth considering as a middle option between the lower-risk
group and the higher-risk flagship venues. **ISPRS JPRS** and **IEEE TGRS** remain
reach targets: the disk-space blocker on ReforesTree's *tabular* data was resolved this
session (Table IV now reports a real ReforesTree allometric-tautology result via a
~22 MB partial download), but the *imagery-based* second-site RPPT replication these
venues realistically expect (Gabor-texture features and the four diagnostic metrics
computed at a second site) remains undone — closing that gap, and adding a proposed
mitigation/fix rather than only a diagnosis, would make these targets realistic.

**Primary target: Ecological Indicators.** **Backup target: Ecological Informatics** (or
Environmental Modelling & Software if the code-packaging item below is completed first).

---

## Final Pre-Submission Checklist (this document's contribution to PRE_SUBMISSION_CHANGES.md)

Journal-selection-specific items only; see PRE_SUBMISSION_CHANGES.md for the full,
non-journal-specific list.

1. Re-verify all impact factor / SJR / quartile figures cited in this document against
   current Clarivate JCR or Scopus CiteScore data at submission time — all figures here
   were captured via live search on 2026-07-03 and will drift.
2. If targeting Ecological Indicators or Ecological Informatics: no additional
   experiments required; consider trimming Section III (theoretical taxonomy) for
   length if the target journal's typical article length is shorter than this
   manuscript's current full-length draft.
3. If targeting Environmental Modelling & Software: complete Missing Experiments
   Checklist item 12 (package `src/evaluation/leakage_metrics.py` as an installable,
   tested module) before submission — this venue specifically evaluates software
   quality, not just the scientific result.
4. If targeting ISPRS Open Journal or ISPRS JPRS: the ReforesTree *tabular* validation
   is now real and unblocked (Table IV), but do not submit implying a full second-site
   RPPT replication until either (a) the imagery-based Gabor-texture/diagnostic-metric
   replication (Missing Experiments Checklist item 2) is completed at ReforesTree or
   another site, or (b) a proposed mitigation (not just diagnosis) is added, per the
   acceptance-risk table above.
5. Do not submit to IEEE TGRS without a substantially expanded technical/algorithmic
   contribution beyond what this revision adds — current evidence suggests this
   remains a higher-risk target for a diagnostic-only paper regardless of statistical
   rigor.
