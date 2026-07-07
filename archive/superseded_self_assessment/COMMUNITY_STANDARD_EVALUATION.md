# Community Standard Evaluation
## Can this framework become a commonly cited evaluation protocol in Earth Observation AI?

**Date:** 2026-06-27
**After attempting all falsification.** This document no longer assumes the best case.

---

## After Falsification: What the Framework Actually Is

Before evaluating community standard potential, the framework must be correctly characterised.

**Before falsification:**
"A universal framework for detecting proxy learning in any remote sensing AGB model,
from RF to foundation models, applicable across ecosystems."

**After falsification (honest version):**
"A diagnostic protocol for detecting allometric leakage in individual tree crown AGB
models using imagery-derived allometric labels, empirically validated on Random Forest
and Ridge regression on one urban campus in India, with mechanistic Gabor proxy
identification and four new metrics."

This reframing is not defeatist — a paper with this honest scope is publishable.
But the community standard question must be answered for the HONEST version,
not the aspirational one.

---

## Existing Standards to Benchmark Against

### Standard 1: Spatial Cross-Validation (blockCV / Valavi et al. 2019, Ploton et al. 2020)

**What it does:** Detects spatial autocorrelation inflation in habitat model / biomass model R².
**How adopted:** Now expected in most RSE, ISPRS JPRS, ERL submissions. >500 citations in 4 years.
**Mechanism of adoption:** Ploton (2020) applied it to existing published AGB studies and showed
that R² dropped 40–75%. The community was shaken by seeing named papers shown to be inflated.

**Comparison to our framework:**
- Both reveal that standard R² is inflated / misleading
- Spatial CV addresses GENERALIZATION error; our framework addresses LABEL QUALITY
- Both are supplementary diagnostics, not replacements for the main analysis
- Spatial CV requires only train/test split protocol changes; our framework requires
  an additional analysis pipeline (allometric residualization + RPPT)
- Spatial CV is universally applicable (any spatial model); our framework is specific
  to allometric AGB regression

**Assessment:** Our framework is HARDER to adopt than spatial CV but addresses a
DIFFERENT problem. The two are complementary. If spatial CV took 4 years to achieve
broad adoption with one clear demonstration paper, our framework might take 5–7 years
with 2–3 demonstration papers.

### Standard 2: Uncertainty Quantification (GUM, 95% CI reporting)

**What it does:** Requires reporting uncertainty alongside point estimates.
**How adopted:** Slow and incomplete in remote sensing. Still many papers report single
point estimates without uncertainty. After 20+ years of advocacy, compliance is ~40%.

**Lesson:** Requiring additional computation that doesn't change the main result
is a hard adoption path. Our framework does require additional computation.

**Assessment:** Our framework is in the same adoption difficulty class as UQ — requires
extra work, and the community may resist.

### Standard 3: Ablation Study Reporting

**What it does:** Requires testing model components individually.
**How adopted:** Now standard in machine learning journals (ICLR, NeurIPS, ICML);
increasingly expected in RSE and ISPRS JPRS; still inconsistent in lower-tier journals.

**Comparison:** Our RPPT is essentially a structured ablation study (remove dominant
variable, test what remains). This analogy is useful for framing: "We are proposing
a domain-specific ablation study for allometric AGB."

**Assessment:** Framing the framework as "allometric ablation" increases adoption
probability by connecting to an already-established norm in ML communities.

### Standard 4: Reproducibility Checklists (ML Reproducibility Challenge, NeurIPS)

**What it does:** Mandates code, data, hyperparameter disclosure.
**How adopted:** Increasingly required by top ML conferences; spotty in applied RS.

**Lesson:** Adoption is fastest when journals REQUIRE compliance, not just encourage it.
If RSE or IEEE TGRS were to add "leakage diagnostic" as a required submission element,
adoption would be immediate. But getting to that stage requires 3–5 years of community
momentum first.

---

## Quantitative Adoption Probability Assessment

### Factor 1: Does the framework address a real, widespread problem?

**Evidence:** The allometric tautology is real (arithmetic). The GKVK demonstration
shows it applies to n=10,483 crowns with specific named features. The estimated 60–70%
publication failure rate, even if uncertain, is based on a coherent mechanism.

**Score: HIGH (0.85 probability that the problem is real and widespread)**

### Factor 2: Is the solution easy to implement?

**Current status:**
- LFDT: trivial (one Pearson correlation)
- Allometric model: ~5 lines of Python
- RPPT: one additional CV run (same code as main analysis, different target)
- PDS/RBIS per feature: 2 Pearson correlations each
- LSI/GRI: arithmetic from existing CV results

**Implementation time for an existing study:** 2–4 hours if the researcher already has
crown area measurements and an existing CV pipeline.

**Score: HIGH (0.80 probability of easy implementation)**

### Factor 3: Is there community momentum?

**Current momentum:**
- Jucker et al. (2017) acknowledged the label-area correlation in their original paper
- Ploton et al. (2020) demonstrated spatial inflation, creating appetite for similar diagnostics
- Several recent papers have noted "we include crown area in features" without flagging the tautology
- No paper has published the systematic RPPT protocol with named metrics

**Score: MODERATE (0.50 probability of sufficient community readiness)**

### Factor 4: Will journals mandate it?

**Current journal landscape:**
- RSE: Increasingly strict about validation methodology
- ISPRS JPRS: Senior editors now request spatial CV; expanding to other diagnostics
- IEEE TGRS: More open to methodological innovations
- GRSL: Letters format — less suitable for mandating standards (too short for detailed diagnostics)

**Score: LOW-MODERATE (0.30 probability of journal mandate within 5 years)**

### Factor 5: Is there resistance?

**Sources of resistance:**
1. ~60–70% of published papers would face retrospective scrutiny
2. Labs that have published high-R² AGB papers may view the framework as threatening
3. "We already know crown area explains AGB" — experienced researchers know this; the framework formalises the known but doesn't add NEW information to them
4. Additional computation requirement for authors

**Score: HIGH resistance (0.70 probability of significant community pushback)**

### Combined Adoption Probability Estimate

Using a simplified model:
P(meaningful adoption within 5 years) = P(real problem) × P(easy implementation) × P(community momentum) × P(journal support) × P(no fatal resistance)

= 0.85 × 0.80 × 0.50 × 0.30 × (1-0.70)
= 0.85 × 0.80 × 0.50 × 0.30 × 0.30
= 0.031

**3.1% probability of becoming a MANDATED standard within 5 years.**

But "meaningful adoption" is weaker than "mandatory standard":
P(commonly cited, >100 citations/year in 5 years) =
= P(paper published) × P(makes strong claim) × P(gets picked up by influential group) × P(journals receptive)
= 0.80 × 0.70 × 0.40 × 0.50
= 0.112

**~11% probability of becoming commonly cited (>100 citations/year) within 5 years.**

The more realistic scenario: 50–200 citations total in 5 years (similar to a good
methodological letter), not the 500+ citation trajectory of Ploton et al.

---

## What Would Dramatically Increase Adoption Probability?

### Intervention 1: Apply the framework to 3–5 specific published papers

If the paper includes a section titled "Retrospective Analysis" and applies the
RPPT to publicly available datasets from published papers, showing their LSI values
explicitly, adoption probability roughly doubles.

This is what Ploton et al. (2020) did — not just proposed the method but showed
specific published results were inflated. That's the move that makes a methods paper
impactful.

**Challenge:** Requires access to published datasets and permission to critique named papers.
This is ethically and politically complex.

**Estimated adoption impact: +15–20% probability increase**

### Intervention 2: Release a Python package simultaneously

`pip install leakage-check` with a clear API makes the implementation effort near-zero.
Early adopters who use the package cite the paper. Package citations compound.

**Estimated adoption impact: +10–15% probability increase**

### Intervention 3: Target a higher-impact journal

Nature Methods or Nature Machine Intelligence would give broader audience.
But the evidence base (one site, two architectures, allometric label specific) is
insufficient for Nature Methods. PNAS is possible if the carbon policy angle is strong.

For a focused methods letter: IEEE GRSL is the correct target, not Nature.

### Intervention 4: Replicate on a publicly available benchmark dataset

If GKVK data were released as open data on Zenodo with full feature matrix and labels,
other groups could reproduce and extend the analysis. Open data substantially increases
citation rate and adoption.

**Estimated adoption impact: +20–25% probability increase**

---

## Honest Summary of Community Standard Potential

| Criterion | Score | Explanation |
|---|---|---|
| Technical validity | HIGH | Arithmetic foundation, reproducible |
| Ease of adoption | MODERATE | 2–4 hours to implement for existing studies |
| Novelty | MODERATE-HIGH | No direct prior equivalent |
| Journal uptake likelihood | LOW-MODERATE | Possible in 5 years, not certain |
| Community resistance | HIGH | Majority of published work affected |
| Citation potential | LOW-MODERATE | 50–200 citations in 5 years realistic |
| Community standard (mandatory) | VERY LOW | ~3% in 5 years |
| Commonly cited reference | LOW-MODERATE | ~11% in 5 years |

**Comparison with Ploton 2020:**

| Dimension | Ploton 2020 | This framework |
|---|---|---|
| Datasets demonstrated on | 3 global tropical forest datasets | 1 urban campus |
| Problem | Spatial autocorrelation inflation | Allometric label tautology |
| Impact: R² drop shown | 40–75% reduction | LSI=1.0 (100% tautological) |
| Actionability | "Use spatial CV instead of random CV" | "Report RPPT alongside R²" |
| Community prior awareness | Spatial CV existed; Ploton formalized it | Allometric issue known; RPPT is new |
| 5-year citations | 500+ | Estimated 50–200 |

**The gap is real.** Ploton et al. showed the problem on three independent large datasets
from different continents. This framework demonstrates it on one urban campus. To reach
Ploton-level impact, the framework needs 2–3 additional independent demonstrations before
or at the time of publication.

**Final honest estimate:**
The framework has the intellectual content of a landmark methods paper but the current
evidence base of a proof-of-concept. With additional datasets, it could reach Ploton-level
impact. With current evidence, it is a strong but site-limited methods contribution.

Probability of becoming a de facto standard in ITC AGB remote sensing (like spatial CV):
- Current evidence base: **5–15% within 10 years**
- With 3 additional datasets: **25–40% within 10 years**
- With journal mandate + open toolkit + retrospective analysis: **40–60% within 10 years**
