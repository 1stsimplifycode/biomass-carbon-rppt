"""
RPPT Live Diagnostic: a QgsProcessingAlgorithm that runs the Residual
Predictive Power Test (MANUSCRIPT_DRAFT.md) on a user-supplied orthomosaic +
crown-polygon layer, on demand, in QGIS's Processing Toolbox.

Scope (see qgis_plugin/README.md for the full design rationale): dataset-level
diagnostic report (LSI/RBIS/PDS/GRI + 3 summary figures), not a per-crown
classification -- RPPT's metrics are properties of a feature column across the
whole crown set, not of an individual crown (the one per-crown output this
algorithm CAN legitimately produce, the allometric residual, is optional and
off by default -- see ADD_RESIDUAL_LAYER).
"""

from __future__ import annotations

import datetime
import json
import time
from pathlib import Path

import numpy as np
from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsFeature,
    QgsFeatureSink,
    QgsField,
    QgsFields,
    QgsGeometry,
    QgsPointXY,
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputHtml,
    QgsProcessingParameterBoolean,
    QgsProcessingParameterEnum,
    QgsProcessingParameterFeatureSink,
    QgsProcessingParameterField,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterVectorLayer,
    QgsWkbTypes,
)
from qgis.PyQt.QtCore import QMetaType

from ..adapters.dependency_check import check_dependencies
from ..adapters.raster_adapter import RasterSource
from ..adapters.vector_adapter import ProjectedCRSRequiredError, bbox_pixel_from_vertices, iter_crown_polygons, resolve_working_crs
from ..core.allometry import jucker_2017_agb_kg
from ..core.feature_extraction import extract_patch_features, order_feature_dict
from ..core.geometry import crown_geometry_features
from ..core.leakage_metrics import compute_diagnostic_table, fit_allometric_baseline
from ..core.interpretation import summarize_diagnostic

# Same slicing as scripts/run_leakage_diagnostics.py's FEATURE_GROUPS_V3,
# applied to the 51-column vector this plugin's order_feature_dict() produces
# in the same block order by construction (see core/VENDORED_FROM.md).
FEATURE_GROUPS_V3 = {
    "gabor_21px": [9, 12, 15, 18],
    "gabor_3px": [10, 13, 16, 19],
    "gabor_8px": [11, 14, 17, 20],
    "gabor_all": list(range(9, 21)),
    "vi_ensemble": list(range(35, 51)),
    "vi_no_exg": list(range(35, 50)),
    "json_exg": [50],
    "geometry": list(range(21, 29)),
    "rgb_colour": list(range(29, 35)),
    "colour_space": list(range(0, 9)),
    "full": list(range(0, 51)),
    "spectral_only": list(range(0, 21)) + list(range(29, 51)),
}

JUCKER_FALLBACK_WARNING = (
    "AGB was NOT supplied for one or more crowns and was derived from the pantropical "
    "Jucker et al. (2017) crown-area equation. This makes the resulting LSI/RBIS values a "
    "SELF-CONSISTENCY DEMONSTRATION, not a genuine leakage measurement: the AGB label was "
    "generated from the same crown-area measurement any geometry-correlated feature is being "
    "tested against, so a high LSI for such a feature is close to guaranteed by construction, "
    "not evidence about that feature's real relationship to biomass. Supply a field-measured "
    "or independently-derived AGB attribute for a genuine result."
)


class RunRPPTDiagnosticAlgorithm(QgsProcessingAlgorithm):
    INPUT_RASTER = "INPUT_RASTER"
    INPUT_CROWNS = "INPUT_CROWNS"
    AGB_FIELD = "AGB_FIELD"
    MODEL_TYPE = "MODEL_TYPE"
    OUTPUT_FOLDER = "OUTPUT_FOLDER"
    ADD_RESIDUAL_LAYER = "ADD_RESIDUAL_LAYER"
    RESIDUAL_LAYER_SINK = "RESIDUAL_LAYER_SINK"
    OUTPUT_HTML = "OUTPUT_HTML"

    MODEL_OPTIONS = ["ridge", "rf"]

    def createInstance(self):
        return RunRPPTDiagnosticAlgorithm()

    def name(self):
        return "run_diagnostic"

    def displayName(self):
        return "RPPT Live Diagnostic"

    def group(self):
        return "RPPT Leakage Diagnostics"

    def groupId(self):
        return "rppt"

    def shortHelpString(self):
        return (
            "Runs the Residual Predictive Power Test (RPPT) on a user-supplied orthomosaic + "
            "crown-polygon layer: for each of several feature groups (Gabor texture, vegetation "
            "indices, colour space, geometry), computes how much of that group's predictive "
            "power on AGB collapses once crown geometry is regressed out (Leakage Sensitivity "
            "Index). If the crown layer has no AGB attribute, AGB is estimated from the "
            "pantropical Jucker et al. (2017) crown-area equation -- in that case the result is "
            "a self-consistency check, not a genuine leakage measurement (see output warning)."
        )

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterRasterLayer(self.INPUT_RASTER, "Orthomosaic (RGB, local file)"))
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_CROWNS, "Crown polygons", types=[QgsProcessing.TypeVectorPolygon]))
        self.addParameter(QgsProcessingParameterField(
            self.AGB_FIELD, "AGB field (kg) -- leave blank to use the Jucker (2017) fallback",
            parentLayerParameterName=self.INPUT_CROWNS,
            type=QgsProcessingParameterField.Numeric, optional=True))
        self.addParameter(QgsProcessingParameterEnum(
            self.MODEL_TYPE, "Model", options=self.MODEL_OPTIONS, defaultValue=0))
        self.addParameter(QgsProcessingParameterBoolean(
            self.ADD_RESIDUAL_LAYER, "Also output a per-crown allometric-residual layer",
            defaultValue=False))
        self.addParameter(QgsProcessingParameterFolderDestination(self.OUTPUT_FOLDER, "Output folder"))
        self.addParameter(QgsProcessingParameterFeatureSink(
            self.RESIDUAL_LAYER_SINK, "Allometric residual layer (optional)",
            type=QgsProcessing.TypeVectorPolygon, optional=True, createByDefault=False))
        self.addOutput(QgsProcessingOutputHtml(self.OUTPUT_HTML, "Diagnostic report"))

    # ------------------------------------------------------------------

    def processAlgorithm(self, parameters, context, feedback):
        missing = check_dependencies()
        absent = [k for k, ok in missing.items() if not ok]
        if absent:
            raise QgsProcessingException(
                f"Missing required packages: {absent}. Use the plugin's "
                f"'RPPT: Check/Install Dependencies...' menu action first."
            )

        raster_layer = self.parameterAsRasterLayer(parameters, self.INPUT_RASTER, context)
        vector_layer = self.parameterAsVectorLayer(parameters, self.INPUT_CROWNS, context)
        agb_field = self.parameterAsString(parameters, self.AGB_FIELD, context) or None
        model_type = self.MODEL_OPTIONS[self.parameterAsEnum(parameters, self.MODEL_TYPE, context)]
        add_residual_layer = self.parameterAsBoolean(parameters, self.ADD_RESIDUAL_LAYER, context)
        out_folder = Path(self.parameterAsString(parameters, self.OUTPUT_FOLDER, context))
        out_folder.mkdir(parents=True, exist_ok=True)
        (out_folder / "figures").mkdir(exist_ok=True)

        raster_path = raster_layer.dataProvider().dataSourceUri()
        # Strip GDAL sublayer/band-selection suffixes some providers append.
        raster_path = raster_path.split("|")[0]

        t0 = time.time()
        feedback.pushInfo(f"Opening raster: {raster_path}")
        raster_source = RasterSource(raster_path)

        try:
            working_crs = resolve_working_crs(vector_layer, raster_layer.crs())
        except ProjectedCRSRequiredError as e:
            raise QgsProcessingException(str(e))

        feedback.pushInfo("Extracting per-crown features...")
        feature_rows = []
        kept_crowns = []
        area_m2_list, diam_m_list, agb_kg_list = [], [], []
        used_jucker_fallback = False
        n_skipped_small = 0
        crowns_iter = list(iter_crown_polygons(vector_layer, working_crs, agb_field))
        n_total = len(crowns_iter)
        if n_total == 0:
            raise QgsProcessingException("No usable polygon features found in the crown layer.")

        for i, crown in enumerate(crowns_iter):
            if feedback.isCanceled():
                break
            geom_feats = crown_geometry_features(crown["vertices_xy"])
            row0, col0, row1, col1 = bbox_pixel_from_vertices(crown["vertices_xy"], raster_source)
            patch = raster_source.read_patch_rgb(row0, col0, row1, col1)
            if patch.shape[0] == 0:
                n_skipped_small += 1
                continue
            patch_feats = extract_patch_features(patch)
            if not patch_feats:
                n_skipped_small += 1
                continue
            try:
                vec, _names = order_feature_dict(patch_feats, geom_feats)
            except ValueError as e:
                feedback.pushWarning(f"Crown fid={crown['fid']}: {e}")
                continue

            feature_rows.append(vec)
            kept_crowns.append(crown)
            area_m2_list.append(geom_feats["area_m2"])
            diam_m_list.append(geom_feats["diameter_m"])
            if crown["agb_kg"] is not None:
                agb_kg_list.append(crown["agb_kg"])
            else:
                used_jucker_fallback = True
                agb_kg_list.append(float(jucker_2017_agb_kg(np.array([geom_feats["area_m2"]]))[0]))

            if i % max(1, n_total // 20) == 0:
                feedback.setProgress(int(100 * i / n_total))

        n_used = len(feature_rows)
        if n_used < 15:
            raise QgsProcessingException(
                f"Only {n_used} crowns produced usable features (of {n_total} supplied, "
                f"{n_skipped_small} skipped as too small). RPPT's cross-validated diagnostics "
                f"need a reasonable sample size (>=15, and realistically many more for stable "
                f"results) -- supply more crowns or check the raster/crown-layer alignment."
            )
        feedback.pushInfo(f"Extracted features for {n_used}/{n_total} crowns "
                           f"({n_skipped_small} skipped as too small).")

        X = np.stack(feature_rows, axis=0)
        area_m2 = np.array(area_m2_list, dtype=np.float64)
        diam_m = np.array(diam_m_list, dtype=np.float64)
        agb_kg = np.array(agb_kg_list, dtype=np.float64)

        if used_jucker_fallback:
            feedback.pushWarning(JUCKER_FALLBACK_WARNING)

        feature_groups = {name: X[:, idx] for name, idx in FEATURE_GROUPS_V3.items()}

        cv = min(5, max(2, n_used // 5))
        feedback.pushInfo(f"Running RPPT diagnostics (model={model_type}, cv={cv})...")
        diag = compute_diagnostic_table(feature_groups, area_m2, agb_kg, diam_m,
                                         model_type=model_type, cv=cv)
        summary = summarize_diagnostic(diag)

        allom_resid, _ = fit_allometric_baseline(area_m2, agb_kg, diam_m)

        figures = self._make_figures(X, area_m2, agb_kg, allom_resid, diag, feature_groups,
                                      model_type, out_folder / "figures", feedback)

        report = {
            "meta": {
                "generated_at_utc": datetime.datetime.utcnow().isoformat() + "Z",
                "raster_path": raster_path,
                "crown_layer": vector_layer.name(),
                "n_crowns_supplied": n_total,
                "n_crowns_used": n_used,
                "n_crowns_skipped_too_small": n_skipped_small,
                "agb_source": "Jucker (2017) fallback (see warning)" if used_jucker_fallback
                              else f"field: {agb_field}",
                "model_type": model_type,
                "cv_folds": cv,
                "elapsed_seconds": round(time.time() - t0, 1),
                "json_exg_mean_caveat": (
                    "approximated from vi_ExG_mean (patch-based), not the manuscript's "
                    "detection-time crown-mask ExG -- see core/feature_extraction.py"
                ),
            },
            "diagnostic": diag,
        }

        (out_folder / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        (out_folder / "report.txt").write_text("\n".join(summary["summary_lines"]), encoding="utf-8")
        html = self._build_html_report(report, summary, figures, used_jucker_fallback)
        (out_folder / "report.html").write_text(html, encoding="utf-8")

        if add_residual_layer:
            self._write_residual_layer(parameters, context, kept_crowns, allom_resid, working_crs)

        feedback.pushInfo(f"Done in {time.time()-t0:.1f}s. Report: {out_folder / 'report.html'}")
        return {
            self.OUTPUT_FOLDER: str(out_folder),
            self.OUTPUT_HTML: str(out_folder / "report.html"),
        }

    # ------------------------------------------------------------------

    def _make_figures(self, X, area_m2, agb_kg, allom_resid, diag, feature_groups, model_type, fig_dir, feedback):
        from ..core.figures import baseline_decomposition_figure, proxy_map_figure, raw_vs_residual_scatter_figure
        from sklearn.linear_model import Ridge
        from sklearn.model_selection import KFold, cross_val_predict
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler

        log_agb = np.log1p(agb_kg)
        log_area = np.log1p(area_m2)
        figures = {}

        p1 = fig_dir / "baseline_decomposition.png"
        baseline_decomposition_figure(log_area, log_agb, allom_resid, diag["allometric_baseline"]["r2"], p1)
        figures["baseline_decomposition"] = p1.name

        groups_sorted = sorted(
            ((g, v) for g, v in diag["groups"].items() if g != "geometry" and not np.isnan(v["lsi"])),
            key=lambda kv: -kv[1]["lsi"],
        )
        scatter_targets = ["full"] if "full" in feature_groups else []
        if groups_sorted:
            scatter_targets.append(groups_sorted[0][0])

        n_splits = min(5, max(2, len(agb_kg) // 5))
        kf = KFold(n_splits=n_splits, shuffle=True, random_state=42)
        model = Pipeline([("s", StandardScaler()), ("r", Ridge(alpha=1.0))])
        for gname in dict.fromkeys(scatter_targets):
            Xg = feature_groups[gname]
            if Xg.ndim == 1:
                Xg = Xg.reshape(-1, 1)
            pred_raw = cross_val_predict(model, Xg, log_agb, cv=kf)
            pred_resid = cross_val_predict(model, Xg, allom_resid, cv=kf)
            r2_raw = diag["groups"][gname]["r2_raw_agb"]
            r2_resid = diag["groups"][gname]["r2_allometric_residuals"]
            p = fig_dir / f"scatter_{gname}.png"
            raw_vs_residual_scatter_figure(log_agb, pred_raw, allom_resid, pred_resid,
                                            gname, r2_raw, r2_resid, p)
            figures[f"scatter_{gname}"] = p.name

        p3 = fig_dir / "proxy_map.png"
        proxy_map_figure(diag["groups"], p3)
        figures["proxy_map"] = p3.name
        return figures

    def _build_html_report(self, report, summary, figures, used_jucker_fallback):
        meta = report["meta"]
        warning_html = (
            f'<p style="color:#8a0e0e;font-weight:bold;border:2px solid #8a0e0e;padding:8px;">'
            f'{JUCKER_FALLBACK_WARNING}</p>' if used_jucker_fallback else ""
        )
        rows = []
        for gname, g in report["diagnostic"]["groups"].items():
            lsi = g["lsi"]
            lsi_s = "n/a" if (lsi is None or (isinstance(lsi, float) and np.isnan(lsi))) else f"{lsi:.3f}"
            rows.append(
                f"<tr><td>{gname}</td><td>{g['r2_raw_agb']:.3f}</td>"
                f"<td>{g['r2_allometric_residuals']:.3f}</td><td>{lsi_s}</td>"
                f"<td>{summary['group_sentences'].get(gname, '')}</td></tr>"
            )
        fig_html = "".join(
            f'<figure><img src="figures/{fname}" style="max-width:600px;"><figcaption>{key}</figcaption></figure>'
            for key, fname in figures.items()
        )
        return f"""<html><head><meta charset="utf-8"><title>RPPT Diagnostic Report</title></head><body>
<h1>RPPT Diagnostic Report</h1>
{warning_html}
<p>Generated {meta['generated_at_utc']} | crowns used: {meta['n_crowns_used']}/{meta['n_crowns_supplied']}
(skipped too small: {meta['n_crowns_skipped_too_small']}) | AGB source: {meta['agb_source']}
| model: {meta['model_type']} | cv folds: {meta['cv_folds']}</p>
<p>Allometric baseline R2 = {report['diagnostic']['allometric_baseline']['r2']:.4f}</p>
<table border="1" cellpadding="4" cellspacing="0">
<tr><th>Feature group</th><th>R2_raw</th><th>R2_resid</th><th>LSI</th><th>Interpretation</th></tr>
{''.join(rows)}
</table>
{fig_html}
</body></html>"""

    def _write_residual_layer(self, parameters, context, kept_crowns, allom_resid, working_crs):
        """kept_crowns and allom_resid are aligned 1:1 by construction (both
        built by appending in the same per-crown loop in processAlgorithm)."""
        fields = QgsFields()
        fields.append(QgsField("fid", QMetaType.Type.Int))
        fields.append(QgsField("allometric_residual", QMetaType.Type.Double))
        fields.append(QgsField("abs_residual", QMetaType.Type.Double))
        sink, dest_id = self.parameterAsSink(
            parameters, self.RESIDUAL_LAYER_SINK, context, fields,
            QgsWkbTypes.Polygon, working_crs)
        if sink is None:
            return
        for crown, resid in zip(kept_crowns, allom_resid):
            f = QgsFeature(fields)
            ring = [QgsPointXY(x, y) for x, y in crown["vertices_xy"]]
            f.setGeometry(QgsGeometry.fromPolygonXY([ring]))
            f.setAttributes([crown["fid"], float(resid), float(abs(resid))])
            sink.addFeature(f, QgsFeatureSink.FastInsert)
