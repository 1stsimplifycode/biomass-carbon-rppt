"""
Streamlit dashboard for interactive visualization of pipeline results.
Run: streamlit run src/visualization/dashboard.py
"""
import json
from pathlib import Path

import numpy as np

try:
    import streamlit as st
    import plotly.express as px
    import plotly.graph_objects as go
    import pandas as pd
    STREAMLIT_AVAILABLE = True
except ImportError:
    STREAMLIT_AVAILABLE = False


def load_results(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


def main():
    if not STREAMLIT_AVAILABLE:
        print("Install streamlit and plotly: pip install streamlit plotly")
        return

    st.set_page_config(
        page_title="Biomass & Carbon Dashboard",
        page_icon="🌳",
        layout="wide",
    )

    st.title("🌳 Satellite-Based Biomass & Carbon Stock Estimation")
    st.markdown(
        "Interactive dashboard for monitoring pipeline results across all 8 research phases."
    )

    # Sidebar
    with st.sidebar:
        st.header("Navigation")
        page = st.radio(
            "Select Phase",
            [
                "GKVK Real-Data Study (RPPT)",
                "Overview",
                "Vegetation Segmentation",
                "Crown Detection",
                "Species Classification",
                "Biomass Modeling",
                "Carbon Estimation",
                "Validation & Statistics",
            ],
        )

    if page == "GKVK Real-Data Study (RPPT)":
        _gkvk_real_study_page()
    elif page == "Overview":
        _overview_page()
    elif page == "Vegetation Segmentation":
        _segmentation_page()
    elif page == "Crown Detection":
        _detection_page()
    elif page == "Species Classification":
        _classification_page()
    elif page == "Biomass Modeling":
        _biomass_page()
    elif page == "Carbon Estimation":
        _carbon_page()
    elif page == "Validation & Statistics":
        _validation_page()


def _gkvk_real_study_page():
    import streamlit as st
    import pandas as pd

    st.header("GKVK Bengaluru — Real-Data RPPT Study")
    st.success(
        "All numbers on this page are computed from real ESRI World Imagery "
        "(0.3 m GSD) over the GKVK Bengaluru campus and real crown detections "
        "— **no synthetic or simulated data**. (The other pages in this sidebar "
        "visualize a separate synthetic-data smoke test of the generic 8-phase "
        "pipeline skeleton and are not evidence for anything below.)"
    )

    report_path = Path("outputs/gkvk/reports/gkvk_isprs_report.json")
    if not report_path.exists():
        st.warning("Run `python scripts/run_gkvk_isprs.py` first to generate this report.")
        return
    report = load_results(str(report_path))

    # ---- Manuscript evidence: RPPT / AGB leakage diagnostics ----
    st.subheader("Manuscript evidence (MANUSCRIPT_DRAFT.md)")
    st.caption(
        "MANUSCRIPT_DRAFT.md's claim is entirely about AGB (biomass) leakage "
        "diagnostics -- it does not report or claim a carbon-stock result. "
        "The tables below are that paper's actual evidence."
    )
    col1, col2, col3 = st.columns(3)
    col1.metric("Crowns detected", f"{report['total_trees']:,}")
    col2.metric("Area", f"{report['area_ha']:.1f} ha")
    col3.metric("Total AGB", f"{report['total_agb_Mg']:,.1f} Mg")

    st.markdown("**Detection density plausibility**")
    dd = report["accuracy"]["detection_density"]
    st.write(f"Detected density: **{dd['density_trees_ha']:.1f} trees/ha** "
             f"— {dd['note']} (reference range {dd['reference_range']} trees/ha)")
    st.caption(dd["reference_source"])

    st.markdown("**RPPT leakage diagnostics (Table II)**")
    model_choice = st.radio("Model", ["rf", "ridge"], horizontal=True, key="leak_model")
    leak_path = Path(f"outputs/gkvk/reports/leakage_diagnostics_{model_choice}.json")
    if leak_path.exists():
        leak = load_results(str(leak_path))
        rows = []
        for gname, g in leak["groups"].items():
            rows.append({
                "Feature group": gname,
                "R²_raw": g["r2_raw_agb"],
                "R²_resid": g["r2_allometric_residuals"],
                "LSI": g["lsi"] if g["lsi"] == g["lsi"] else "undefined (below R²_raw floor)",
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True)
        st.caption(f"Allometric baseline R²={leak['allometric_baseline']['r2']:.4f}  |  "
                   f"GRI={leak.get('gri')} ({model_choice})")
    else:
        st.info(f"Run `python scripts/run_leakage_diagnostics.py --model {model_choice}` "
                "to populate this table.")

    st.markdown("**Mango-subgroup exclusion check (leakage mechanism, Section V-E)**")
    rob_path = Path("outputs/gkvk/reports/robustness_checks.json")
    ridge_full_path = Path("outputs/gkvk/reports/leakage_diagnostics_ridge.json")
    if rob_path.exists() and ridge_full_path.exists():
        rob = load_results(str(rob_path))
        full_sample_rbis = load_results(str(ridge_full_path))["groups"]["json_exg"]["per_feature"]["f0"]["rbis"]
        mc = rob.get("mango_exclusion_check", {})
        st.write(
            f"Excluding {mc.get('n_excluded_mango'):,} mango crowns "
            f"(n={mc.get('n_remaining'):,} remaining): "
            f"json_exg_mean RBIS = **{mc.get('json_exg_rbis')}** "
            f"(full-sample RBIS = {full_sample_rbis} in Table III, read live from "
            f"leakage_diagnostics_ridge.json, not hardcoded) — "
            f"{'signal collapses, consistent with circular mango-label construction' if mc.get('json_exg_rbis', 1) < 0.05 else 'signal persists'}."
        )
    else:
        st.info("Run `python scripts/run_robustness_checks.py` and "
                "`run_leakage_diagnostics.py --model ridge` to populate this check.")

    # ---- Related but explicitly NOT in the manuscript's scope ----
    st.markdown("---")
    st.subheader("Related site statistics — not a manuscript claim")
    st.warning(
        "The carbon-stock figures below are computed by the same real pipeline "
        "(IPCC 2006 conversion applied to the same real crowns) but are **not** "
        "reported or claimed anywhere in MANUSCRIPT_DRAFT.md, which is scoped "
        "entirely to AGB leakage diagnostics. Shown here as a real, separate "
        "site statistic, not as paper evidence."
    )
    col1, col2 = st.columns(2)
    col1.metric("Total carbon (IPCC 2006)", f"{report['total_carbon_MgC']:,.1f} MgC")
    col2.metric("Mean carbon density", f"{report['carbon_density_mean_MgC_ha']:.2f} MgC/ha",
                help=f"IPCC 2006 Table 4.7 reference range: "
                     f"{report['accuracy']['carbon_plausibility']['reference_range_MgC_ha']} MgC/ha "
                     f"(within range: {report['accuracy']['carbon_plausibility']['within_reference']})")
    sp_df = pd.DataFrame([
        {"Species": sp, "Count": v["count"], "Carbon (MgC)": round(v["total_carbon_MgC"], 1),
         "95% CI": f"[{v['ci_lower_MgC']:.0f}, {v['ci_upper_MgC']:.0f}]"}
        for sp, v in report.get("by_species", {}).items()
    ])
    st.dataframe(sp_df, use_container_width=True)


def _overview_page():
    import streamlit as st
    st.info(
        "This page and the phase pages below visualize a **synthetic-data "
        "smoke test** of the generic pipeline skeleton (orchestration/capability "
        "check only). For the real GKVK study behind the manuscript, see the "
        "'GKVK Real-Data Study (RPPT)' page in the sidebar."
    )
    st.header("Project Overview")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Phases Completed", "0/8", "0%")
    col2.metric("Models Trained", "0", "")
    col3.metric("Trees Detected", "—", "")
    col4.metric("Carbon Estimated", "— MgC", "")

    st.markdown("---")
    st.subheader("Pipeline Architecture")
    st.markdown("""
    ```
    1m Satellite Image
         │
         ▼
    NDVI/EVI Computation
         │
         ▼
    Vegetation Segmentation (U-Net / DeepLabV3+)
         │
         ▼
    Individual Crown Detection (YOLO / RT-DETR / Mask R-CNN)
         │
         ▼
    Species Classification (ResNet50 / EfficientNet / ViT)
         │
         ▼
    Crown Metric Extraction + Spectral Features
         │
         ▼
    Biomass Regression (RF / XGBoost / LightGBM)
         │
         ▼
    Carbon Conversion (IPCC 2006) + Monte Carlo Uncertainty
         │
         ▼
    Carbon Stock Map (GeoTIFF)
    ```
    """)

    # Phase progress table
    phases = [
        {"Phase": 1, "Title": "Problem Formulation & Literature Survey", "Status": "✅"},
        {"Phase": 2, "Title": "Dataset Construction", "Status": "🔄"},
        {"Phase": 3, "Title": "Vegetation Segmentation", "Status": "⏳"},
        {"Phase": 4, "Title": "Crown Delineation", "Status": "⏳"},
        {"Phase": 5, "Title": "Species Classification", "Status": "⏳"},
        {"Phase": 6, "Title": "Crown Metrics & Biomass Modeling", "Status": "⏳"},
        {"Phase": 7, "Title": "Carbon Stock Estimation", "Status": "⏳"},
        {"Phase": 8, "Title": "Validation & Manuscript", "Status": "⏳"},
    ]
    import pandas as pd
    st.dataframe(pd.DataFrame(phases), use_container_width=True)


def _segmentation_page():
    import streamlit as st
    st.header("Phase 3: Vegetation Segmentation")
    results_path = Path("outputs/reports/segmentation_results.json")
    if results_path.exists():
        results = load_results(str(results_path))
        col1, col2, col3 = st.columns(3)
        col1.metric("IoU", f"{results.get('iou', 0):.3f}")
        col2.metric("Dice", f"{results.get('dice', 0):.3f}")
        col3.metric("F1", f"{results.get('f1', 0):.3f}")
    else:
        st.info("No segmentation results yet. Run `scripts/train_vegetation_seg.py` first.")


def _detection_page():
    import streamlit as st
    st.header("Phase 4: Crown Detection")
    st.info("Run `scripts/train_crown_detection.py` to generate results.")


def _classification_page():
    import streamlit as st
    st.header("Phase 5: Species Classification")
    st.info("Run `scripts/train_species_classifier.py` to generate results.")


def _biomass_page():
    import streamlit as st
    st.header("Phase 6: Biomass Modeling")
    st.info("Run `scripts/train_biomass_regressor.py` to generate results.")


def _carbon_page():
    import streamlit as st
    st.header("Phase 7: Carbon Stock Estimation")
    carbon_map_path = Path("outputs/maps/carbon_density.npy")
    if carbon_map_path.exists():
        grid = np.load(str(carbon_map_path))
        import plotly.express as px
        fig = px.imshow(
            grid,
            color_continuous_scale="YlGn",
            labels={"color": "MgC/ha"},
            title="Carbon Density Map",
        )
        st.plotly_chart(fig, use_container_width=True)
        st.metric("Mean Carbon Density", f"{grid.mean():.1f} MgC/ha")
        st.metric("Max Carbon Density", f"{grid.max():.1f} MgC/ha")
    else:
        st.info("Run `scripts/estimate_carbon.py` to generate the carbon map.")


def _validation_page():
    import streamlit as st
    st.header("Phase 8: Validation & Statistical Tests")
    st.info("Run `scripts/run_validation.py` to generate validation results.")


if __name__ == "__main__":
    main()
