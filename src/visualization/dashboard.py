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
                "Overview",
                "Vegetation Segmentation",
                "Crown Detection",
                "Species Classification",
                "Biomass Modeling",
                "Carbon Estimation",
                "Validation & Statistics",
            ],
        )

    if page == "Overview":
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


def _overview_page():
    import streamlit as st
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
