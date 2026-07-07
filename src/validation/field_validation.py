"""
Fix #1 — Field validation pipeline.

Accepts field-measured DBH (cm), height (m), species, and GPS coordinates,
computes allometrically-independent AGB, and evaluates the remote sensing
predictions against these ground truth values.

No field data exists yet. This module is ready to accept it. A template CSV
is provided at outputs/gkvk/validation/field_measurement_template.csv.

Usage:
    # Once field data is collected:
    validator = FieldValidator(allometry='jucker2017')
    validator.load_field_data('outputs/gkvk/validation/field_data.csv')
    validator.match_to_crowns('outputs/gkvk/reports/gkvk_crowns_isprs.json')
    results = validator.evaluate()
    validator.save_report('outputs/gkvk/validation/field_validation_report.json')
"""

from __future__ import annotations
import csv
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np


# ── Allometric equations ───────────────────────────────────────────────────

ALLOMETRIES = {
    'jucker2017': {
        'description': 'Jucker et al. (2017) pantropical — crown area + height',
        'requires': ['crown_area_m2', 'height_m'],
        'equation': lambda ca, h: math.exp(-1.803 - 0.976 * 0.27 + 0.976 * math.log(ca) + 0.00) * 1000 / 1000,
    },
    'chave2014_dbh': {
        'description': 'Chave et al. (2014) pantropical — DBH + height + wood density',
        'requires': ['dbh_cm', 'height_m', 'wood_density_gcm3'],
        'equation': lambda d, h, rho: 0.0673 * (rho * h * (d/100)**2)**0.976,
    },
    'jucker2017_crown_dbh': {
        'description': 'Jucker et al. (2017) — DBH + crown diameter (for comparison with RS)',
        'requires': ['dbh_cm', 'crown_diameter_m'],
        'equation': lambda d, cd: math.exp(-2.0887 + 0.8405 * math.log(d) + 0.5572 * math.log(cd)),
    }
}

WOOD_DENSITY_DEFAULTS = {
    'mango':     0.660,  # Mangifera indica (GWDD)
    'palm':      0.250,  # Cocos nucifera (much lower — hollow stem, fibrous)
    'neem':      0.680,
    'banyan':    0.550,
    'other':     0.600,  # generic tropical broadleaf
}


def compute_agb_chave2014(dbh_cm: float, height_m: float,
                           wood_density: float = 0.600) -> float:
    """Chave et al. 2014 pantropical allometry (kg)."""
    return 0.0673 * (wood_density * height_m * (dbh_cm / 100) ** 2) ** 0.976 * 1000


def compute_agb_jucker_dbh(dbh_cm: float, crown_diameter_m: float) -> float:
    """Jucker et al. 2017 — DBH + crown diameter (kg)."""
    return math.exp(-2.0887 + 0.8405 * math.log(dbh_cm) + 0.5572 * math.log(crown_diameter_m)) * 1000


def compute_agb_jucker_crown(crown_area_m2: float, height_m: Optional[float] = None) -> float:
    """Jucker et al. 2017 — crown area only (height optional, kg)."""
    a, b = -1.803, 0.976
    ca = max(crown_area_m2, 0.1)
    if height_m and height_m > 0:
        return math.exp(a + b * math.log(ca * height_m)) * 1000
    return math.exp(a + b * math.log(ca)) * 1000


# ── Field data template ────────────────────────────────────────────────────

FIELD_TEMPLATE_HEADERS = [
    'tree_id',        # unique field identifier (e.g. T001)
    'gps_lat',        # WGS84 latitude (decimal degrees, N)
    'gps_lon',        # WGS84 longitude (decimal degrees, E)
    'gps_accuracy_m', # GPS accuracy in metres
    'species_common', # common name (mango, coconut, neem, etc.)
    'species_latin',  # Latin name if known
    'dbh_cm',         # diameter at breast height (1.3 m), cm
    'height_m',       # total tree height, m
    'crown_ew_m',     # crown diameter East-West, m
    'crown_ns_m',     # crown diameter North-South, m
    'condition',      # healthy / stressed / dead
    'notes',          # any field notes
    'observer',       # field observer initials
    'date',           # YYYY-MM-DD
]

FIELD_TEMPLATE_EXAMPLE_ROWS = [
    ['T001', '13.0742', '77.5801', '3.0', 'mango', 'Mangifera indica',
     '42.5', '8.2', '9.1', '8.6', 'healthy', 'Near gate 3', 'AG', '2026-07-01'],
    ['T002', '13.0755', '77.5823', '2.5', 'coconut', 'Cocos nucifera',
     '25.0', '12.5', '4.2', '3.9', 'healthy', 'Row planting', 'AG', '2026-07-01'],
]


def generate_field_template(output_csv: str) -> None:
    """Write a blank field measurement CSV template."""
    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)
    with open(output_csv, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(FIELD_TEMPLATE_HEADERS)
        writer.writerows(FIELD_TEMPLATE_EXAMPLE_ROWS)
    print("Field template written to %s" % output_csv)


# ── Coordinate matching ────────────────────────────────────────────────────

def latlon_to_utm_m(lat: float, lon: float, zone_origin_lat: float = 13.0,
                    zone_origin_lon: float = 77.5) -> Tuple[float, float]:
    """
    Approximate lat/lon → local metres (equirectangular projection).
    Accurate to ~±1m at GKVK scale.
    For publication use pyproj: Transformer(CRS('EPSG:4326'), CRS('EPSG:32643'))
    """
    R = 6371000.0
    y_m = (lat - zone_origin_lat) * (math.pi / 180) * R
    x_m = (lon - zone_origin_lon) * (math.pi / 180) * R * math.cos(zone_origin_lat * math.pi / 180)
    return x_m, y_m


def match_field_to_crowns(field_records: List[dict],
                           crowns: List[dict],
                           max_dist_m: float = 5.0,
                           gsd_m: float = 0.30) -> List[dict]:
    """
    Match each field-measured tree to the nearest detected crown by GPS proximity.

    Returns list of match dicts with keys:
        tree_id, crown_id, dist_m, field_agb_kg, crown_agb_kg, species_field, species_pred
    """
    matches = []
    crown_xy = []
    for c in crowns:
        cx = c.get('x_m', c.get('centroid_c', 0) * gsd_m)
        cy = c.get('y_m', c.get('centroid_r', 0) * gsd_m)
        crown_xy.append((cx, cy))

    for rec in field_records:
        try:
            fx, fy = latlon_to_utm_m(float(rec['gps_lat']), float(rec['gps_lon']))
        except (KeyError, ValueError):
            continue

        best_dist = float('inf')
        best_idx  = -1
        for i, (cx, cy) in enumerate(crown_xy):
            d = math.sqrt((fx - cx) ** 2 + (fy - cy) ** 2)
            if d < best_dist:
                best_dist = d
                best_idx  = i

        if best_dist <= max_dist_m and best_idx >= 0:
            c = crowns[best_idx]
            sp = rec.get('species_common', 'other').lower()
            wd = WOOD_DENSITY_DEFAULTS.get(sp, WOOD_DENSITY_DEFAULTS['other'])
            try:
                h   = float(rec.get('height_m', 0) or 0)
                dbh = float(rec.get('dbh_cm', 0) or 0)
                agb = compute_agb_chave2014(dbh, h, wd) if (dbh > 0 and h > 0) else None
            except ValueError:
                agb = None

            matches.append({
                'tree_id':        rec.get('tree_id', '?'),
                'crown_id':       c.get('id', c.get('label', best_idx)),
                'dist_m':         round(best_dist, 2),
                'field_agb_kg':   round(agb, 1) if agb else None,
                'crown_agb_kg':   round(c.get('agb_kg', 0), 1),
                'species_field':  sp,
                'species_pred':   c.get('species', 'other'),
                'dbh_cm':         rec.get('dbh_cm'),
                'height_m':       rec.get('height_m'),
            })

    return matches


# ── Main validation evaluator ──────────────────────────────────────────────

class FieldValidator:
    """
    End-to-end field validation pipeline.

    Instantiate, load data, run evaluate(), save report.
    """

    def __init__(self, allometry: str = 'chave2014_dbh'):
        self.allometry    = allometry
        self.field_data   = []
        self.crowns       = []
        self.matches      = []

    def load_field_data(self, csv_path: str) -> int:
        with open(csv_path, newline='') as f:
            reader = csv.DictReader(f)
            self.field_data = [row for row in reader]
        print("Loaded %d field records from %s" % (len(self.field_data), csv_path))
        return len(self.field_data)

    def load_crowns(self, crowns_json: str) -> int:
        with open(crowns_json) as f:
            self.crowns = json.load(f)
        print("Loaded %d crowns from %s" % (len(self.crowns), crowns_json))
        return len(self.crowns)

    def match_to_crowns(self, max_dist_m: float = 5.0) -> int:
        self.matches = match_field_to_crowns(self.field_data, self.crowns, max_dist_m)
        n_valid = sum(1 for m in self.matches if m['field_agb_kg'] is not None)
        print("Matched %d/%d field trees  (%d with valid AGB)" % (
            len(self.matches), len(self.field_data), n_valid))
        return len(self.matches)

    def evaluate(self) -> dict:
        valid = [m for m in self.matches if m['field_agb_kg'] is not None]
        if not valid:
            return {'error': 'No valid matched pairs with AGB'}

        y_true = np.array([m['field_agb_kg']  for m in valid])
        y_pred = np.array([m['crown_agb_kg']  for m in valid])

        ss_res = np.sum((y_true - y_pred) ** 2)
        ss_tot = np.sum((y_true - y_true.mean()) ** 2)
        r2     = 1.0 - ss_res / (ss_tot + 1e-12)
        rmse   = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
        mae    = float(np.mean(np.abs(y_true - y_pred)))
        bias   = float(np.mean(y_pred - y_true))
        mape   = float(np.mean(np.abs((y_true - y_pred) / (y_true + 1e-6)))) * 100

        # Species accuracy
        sp_correct = sum(1 for m in valid if m['species_field'] == m['species_pred'])
        sp_acc     = sp_correct / len(valid) if valid else 0.0

        result = {
            'n_matched':          len(valid),
            'agb_r2':             round(float(r2), 4),
            'agb_rmse_kg':        round(rmse, 1),
            'agb_mae_kg':         round(mae, 1),
            'agb_bias_kg':        round(bias, 1),
            'agb_mape_pct':       round(mape, 1),
            'mean_field_agb_kg':  round(float(y_true.mean()), 1),
            'mean_pred_agb_kg':   round(float(y_pred.mean()), 1),
            'species_accuracy':   round(sp_acc, 4),
            'allometry':          self.allometry,
            'matches':            self.matches,
        }
        return result

    def save_report(self, output_json: str) -> None:
        result = self.evaluate()
        Path(output_json).parent.mkdir(parents=True, exist_ok=True)
        with open(output_json, 'w') as f:
            json.dump(result, f, indent=2)
        print("Report saved to %s" % output_json)

    def print_summary(self) -> None:
        result = self.evaluate()
        if 'error' in result:
            print("ERROR:", result['error'])
            return
        print("\n=== FIELD VALIDATION RESULTS ===")
        print("  n_matched:         %d" % result['n_matched'])
        print("  AGB R2:            %.4f" % result['agb_r2'])
        print("  AGB RMSE:          %.1f kg" % result['agb_rmse_kg'])
        print("  AGB MAE:           %.1f kg" % result['agb_mae_kg'])
        print("  AGB Bias:          %.1f kg (%s)" % (
            result['agb_bias_kg'],
            'over-estimate' if result['agb_bias_kg'] > 0 else 'under-estimate'))
        print("  AGB MAPE:          %.1f%%" % result['agb_mape_pct'])
        print("  Species accuracy:  %.1f%%" % (100 * result['species_accuracy']))
