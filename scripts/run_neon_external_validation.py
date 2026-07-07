"""
Real external validation of the allometric-tautology premise using NEON field data.

Data provenance (all real, all field-measured, no synthetic values):
  - outputs/external_neon/field.rda: NEON Woody Vegetation Structure (DP1.10098.001),
    37,776 individual tree records, redistributed as static package data by
    Weinstein et al. (NeonTreeEvaluation_package, weecology, GitHub), sourced from
    https://data.neonscience.org/data-products/DP1.10098.001. Downloaded directly
    (no NEON API token required for this static redistribution).
  - outputs/external_neon/wood_density.zip: Zanne, Lopez-Gonzalez, Coomes, Ilic,
    Jansen, Lewis, Miller, Swenson, Wiemann, Chave (2009) "Towards a worldwide wood
    economics spectrum," Ecology Letters 12:351-366, data via Zenodo record 13322441
    (Darwin Core archive of the original Dryad dataset, doi:10.5061/dryad.234).

This script does NOT reproduce the paper's full RPPT protocol (no imagery/texture
features exist in this field dataset). It tests the narrower, foundational premise
of Table I: that a crown-size structural measurement is a near-deterministic
predictor of an allometrically-derived AGB label, on data completely independent of
GKVK (different continent, different measurement modality — field calipers instead
of imagery segmentation, different species).

Two tests, scoped to avoid misapplying a tropical-forest equation outside its
validity domain (the same mistake flagged as a GKVK limitation for palm/mango):

  1. STRUCTURAL test (all NEON sites with valid data, n≈6,937, all biomes): does
     field-measured crown diameter predict D^2*H (the geometric core of nearly every
     allometric biomass equation), without invoking any biomass coefficient at all?
  2. AGB test (GUAN site only — Puerto Rico, the one NEON site in a tropical biome
     where the Chave et al. (2014) pantropical equation is appropriate, n=71): does
     field-measured crown diameter predict Chave-equation AGB, using real
     genus-level wood density from the Zanne/Chave (2009) database?
"""
import json
import re
import zipfile
from pathlib import Path

import numpy as np
import pyreadr

EXT_DIR = Path("outputs/external_neon")


def r2_ols_loglog(x, y):
    """OLS log-log R^2 (same convention as fit_allometric_baseline in the main paper)."""
    logx = np.log1p(x)
    logy = np.log1p(y)
    X = np.column_stack([np.ones(len(logx)), logx])
    coeffs, _, _, _ = np.linalg.lstsq(X, logy, rcond=None)
    yhat = X @ coeffs
    resid = logy - yhat
    ss_res = float(np.sum(resid ** 2))
    ss_tot = float(np.sum((logy - logy.mean()) ** 2))
    r2 = 1.0 - ss_res / (ss_tot + 1e-12)
    return float(r2), resid, coeffs


def load_wood_density_by_genus():
    z = zipfile.ZipFile(EXT_DIR / "wood_density.zip")
    occ = z.read("occurrences.txt").decode("utf-8", errors="ignore").split("\n")
    meas = z.read("measurements or facts.txt").decode("utf-8", errors="ignore").split("\n")

    occ_header = occ[0].split("\t")
    id_idx = occ_header.index("OccurrenceID")
    taxon_idx = occ_header.index("TaxonID")
    occ_map = {}
    for line in occ[1:]:
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) <= max(id_idx, taxon_idx):
            continue
        occ_map[parts[id_idx]] = parts[taxon_idx]

    meas_header = meas[0].split("\t")
    occid_idx = meas_header.index("Occurrence ID")
    val_idx = meas_header.index("Measurement Value")
    genus_density = {}
    for line in meas[1:]:
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) <= max(occid_idx, val_idx):
            continue
        occid = parts[occid_idx]
        taxon = occ_map.get(occid, "")
        if not taxon:
            continue
        genus = taxon.split(" ")[0].strip()
        try:
            val = float(parts[val_idx])
        except ValueError:
            continue
        genus_density.setdefault(genus, []).append(val)

    return {g: float(np.mean(v)) for g, v in genus_density.items() if v}


def chave2014_agb_kg(dbh_cm, height_m, wood_density):
    return 0.0673 * (wood_density * (dbh_cm ** 2) * height_m) ** 0.976


def main():
    res = pyreadr.read_r(str(EXT_DIR / "field.rda"))
    df = res["field"]

    result = {
        "meta": {
            "data_source": "NEON DP1.10098.001 (Woody Vegetation Structure), "
                            "redistributed via weecology/NeonTreeEvaluation_package",
            "wood_density_source": "Zanne et al. 2009, Ecology Letters 12:351-366, "
                                    "via Zenodo 13322441",
            "note": "All values computed on real field measurements. No synthetic or "
                    "simulated data. This validates the allometric-tautology premise "
                    "(Table I), not the full RPPT imagery-feature protocol, since no "
                    "imagery features exist in this field dataset.",
        }
    }

    # ── Test 1: structural tautology, all sites, all biomes ────────────────
    valid = df.dropna(subset=["stemDiameter", "height", "maxCrownDiameter"]).copy()
    valid = valid[(valid.stemDiameter > 0) & (valid.height > 0) & (valid.maxCrownDiameter > 0)]
    d2h = (valid.stemDiameter.values ** 2) * valid.height.values
    crown_diam = valid.maxCrownDiameter.values
    r2_struct, resid_struct, _ = r2_ols_loglog(crown_diam, d2h)

    site_counts = valid.groupby("siteID", observed=True).size()
    result["structural_tautology_all_sites"] = {
        "n_trees": int(len(valid)),
        "n_sites": int((site_counts > 0).sum()),
        "n_species": int(valid.scientificName.nunique()),
        "r2_log_crown_diam_vs_log_D2H": round(r2_struct, 4),
        "site_breakdown_n": {k: int(v) for k, v in site_counts.sort_values(ascending=False).items()},
        "interpretation": (
            "Tests whether field-measured crown diameter predicts D^2*H (the "
            "geometric core common to essentially all power-law allometric biomass "
            "equations), independent of any specific equation's coefficients or "
            "biome-specific validity. High R^2 here, on a completely independent "
            "field-measured dataset spanning 30+ NEON sites and multiple biomes, "
            "would support that allometric label tautology (Table I, GKVK) is not "
            "specific to imagery-derived, single-site, or single-biome data."
        ),
    }

    # ── Test 2: Chave (2014) AGB tautology, GUAN (tropical) only ───────────
    genus_wd = load_wood_density_by_genus()
    guan = valid[valid.siteID == "GUAN"].copy()
    guan["genus"] = guan.scientificName.apply(lambda s: str(s).split(" ")[0])
    guan["wood_density"] = guan.genus.map(genus_wd)
    matched = guan.dropna(subset=["wood_density"]).copy()

    if len(matched) >= 10:
        agb = chave2014_agb_kg(matched.stemDiameter.values, matched.height.values,
                                matched.wood_density.values)
        crown_diam_guan = matched.maxCrownDiameter.values
        r2_agb, resid_agb, _ = r2_ols_loglog(crown_diam_guan, agb)
        result["agb_tautology_guan_tropical"] = {
            "n_trees": int(len(matched)),
            "n_species": int(matched.scientificName.nunique()),
            "n_species_total_at_site": int(guan.scientificName.nunique()),
            "n_dropped_no_wood_density_match": int(len(guan) - len(matched)),
            "r2_log_crown_diam_vs_log_chave_agb": round(r2_agb, 4),
            "agb_mean_kg": round(float(agb.mean()), 2),
            "agb_median_kg": round(float(np.median(agb)), 2),
            "comparison_to_gkvk": {
                "gkvk_r2_log_area_vs_log_jucker_agb": 0.9964,
                "guan_r2_log_diam_vs_log_chave_agb": round(r2_agb, 4),
                "note": "GKVK uses log(crown AREA); GUAN test uses log(crown DIAMETER) "
                        "since that is the field-measured quantity available. Both are "
                        "monotone transforms of linear crown size, so R^2 values are "
                        "qualitatively comparable but not identical measurements.",
            },
            "interpretation": (
                "Real field DBH, height, and crown diameter at a tropical NEON site "
                "(Guanica Forest, Puerto Rico), combined with real genus-level wood "
                "density (Zanne et al. 2009) and the real Chave et al. (2014) "
                "pantropical AGB equation, already cited in this paper. Small sample "
                "(n={}) — reported as a real but low-power check, not a "
                "high-confidence replication.".format(len(matched))
            ),
        }
    else:
        result["agb_tautology_guan_tropical"] = {
            "n_trees_matched": int(len(matched)),
            "note": "Insufficient genus-level wood density matches (<10) for a "
                    "meaningful AGB tautology test at GUAN. Not computed.",
        }

    out_path = Path("outputs/gkvk/reports/neon_external_validation.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(json.dumps(result, indent=2, default=str))
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
