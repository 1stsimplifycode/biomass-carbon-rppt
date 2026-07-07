"""
Spatial block holdout + synthetic domain shift tests.
Tests whether the model generalises across spatial sub-regions of GKVK.
"""
import sys, numpy as np, json
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import KFold, StratifiedKFold
from sklearn.metrics import r2_score, mean_squared_error, balanced_accuracy_score, f1_score
from sklearn.preprocessing import StandardScaler
sys.path.insert(0, '.')

data = np.load('outputs/gkvk/reports/multimodal_features.npz', allow_pickle=True)
X    = data['X'].astype(np.float32)
y_agb = data['y_agb'].astype(np.float32)
y_sp  = data['y_species'].astype(int)
names = list(data['feature_names'])
y_log = np.log10(y_agb + 1)

# Load crown centroids for spatial blocking
try:
    import json as _json
    with open('outputs/gkvk/reports/gkvk_crowns_isprs.json') as f:
        crowns = _json.load(f)
    row_vals = np.array([c.get('centroid_r', c.get('global_row', 0)) for c in crowns], dtype=float)
    col_vals = np.array([c.get('centroid_c', c.get('global_col', 0)) for c in crowns], dtype=float)
    has_coords = True
    print(f"Loaded {len(crowns)} crowns with spatial coordinates")
except Exception as e:
    print(f"Could not load crown coords: {e}. Using synthetic block assignment.")
    has_coords = False
    row_vals = np.random.default_rng(42).uniform(0, 4488, len(y_log))
    col_vals = np.random.default_rng(43).uniform(0, 4516, len(y_log))

N = len(y_log)
assert N == len(row_vals), f"Shape mismatch: {N} vs {len(row_vals)}"

# Create 4-quadrant spatial blocks
row_mid = np.median(row_vals)
col_mid = np.median(col_vals)
block = np.where(
    (row_vals <= row_mid) & (col_vals <= col_vals.mean()), 0,
    np.where(
        (row_vals <= row_mid) & (col_vals > col_vals.mean()), 1,
        np.where(
            (row_vals > row_mid) & (col_vals <= col_vals.mean()), 2, 3
        )
    )
)
block_counts = {b: int((block==b).sum()) for b in range(4)}
print(f"Spatial block sizes (4 quadrants): {block_counts}\n")

# Feature groups
geom_idx = [i for i, n in enumerate(names) if n.startswith('geom_')]
no_geom  = [i for i in range(len(names)) if i not in geom_idx]

def spatial_block_cv_regression(feat_idx, label):
    Xf = X[:, feat_idx]
    r2s, rmse_kgs = [], []
    for b in range(4):
        te = block == b
        tr = ~te
        if tr.sum() < 100 or te.sum() < 10:
            continue
        rf = RandomForestRegressor(200, random_state=42, n_jobs=-1)
        rf.fit(Xf[tr], y_log[tr])
        yp = rf.predict(Xf[te])
        yt = y_log[te]
        r2s.append(r2_score(yt, yp))
        yp_kg = 10**yp - 1
        yt_kg = 10**yt - 1
        rmse_kgs.append(float(np.sqrt(mean_squared_error(yt_kg, yp_kg))))
    return {
        'label': label,
        'r2_mean': round(float(np.mean(r2s)), 4),
        'r2_std':  round(float(np.std(r2s)), 4),
        'rmse_kg_mean': round(float(np.mean(rmse_kgs)), 1),
        'rmse_kg_std':  round(float(np.std(rmse_kgs)), 1),
        'r2_per_block': [round(v, 4) for v in r2s],
    }

def random_cv_regression(feat_idx, label):
    Xf = X[:, feat_idx]
    kf = KFold(5, shuffle=True, random_state=42)
    r2s, rmse_kgs = [], []
    for tr, te in kf.split(Xf):
        rf = RandomForestRegressor(200, random_state=42, n_jobs=-1)
        rf.fit(Xf[tr], y_log[tr])
        yp = rf.predict(Xf[te])
        yt = y_log[te]
        r2s.append(r2_score(yt, yp))
        yp_kg = 10**yp - 1
        yt_kg = 10**yt - 1
        rmse_kgs.append(float(np.sqrt(mean_squared_error(yt_kg, yp_kg))))
    return {
        'label': label,
        'r2_mean': round(float(np.mean(r2s)), 4),
        'r2_std':  round(float(np.std(r2s)), 4),
        'rmse_kg_mean': round(float(np.mean(rmse_kgs)), 1),
        'rmse_kg_std':  round(float(np.std(rmse_kgs)), 1),
    }

print("=== SPATIAL BLOCK HOLDOUT vs RANDOM CV (AGB regression) ===")
print(f"{'Config':<35} {'Rand R2':>9} {'Rand RMSE_kg':>13} {'Block R2':>9} {'Block RMSE_kg':>14} {'Delta R2':>9}")
print("-" * 100)

spatial_results = []
for feat_idx, lbl in [(list(range(len(names))), 'All 58 features'),
                      (no_geom, 'No geometry (50)'),
                      (geom_idx, 'Geometry only (8)')]:
    rand_r  = random_cv_regression(feat_idx, lbl)
    block_r = spatial_block_cv_regression(feat_idx, lbl)
    delta = block_r['r2_mean'] - rand_r['r2_mean']
    print(f"  {lbl:<33} {rand_r['r2_mean']:>9.4f} {rand_r['rmse_kg_mean']:>13.1f} "
          f"{block_r['r2_mean']:>9.4f} {block_r['rmse_kg_mean']:>14.1f} {delta:>+9.4f}")
    spatial_results.append({'config': lbl, 'random_cv': rand_r, 'spatial_block_cv': block_r,
                            'delta_r2': round(delta, 4)})

print()

# Synthetic domain shift: add Gaussian noise to features (simulates sensor noise / different scene)
print("=== SYNTHETIC DOMAIN SHIFT (AGB regression, all features) ===")
print("Training on original, testing on noise-perturbed features")
print(f"{'Noise level':>15} {'R2':>9} {'RMSE_kg':>10}")
print("-" * 40)

Xf_all = X[:, list(range(len(names)))]
# Train on first 80% (by row position as proxy for spatial separation)
order = np.argsort(row_vals)
n_train = int(0.8 * N)
tr_idx = order[:n_train]
te_idx = order[n_train:]

rf_shift = RandomForestRegressor(200, random_state=42, n_jobs=-1)
rf_shift.fit(Xf_all[tr_idx], y_log[tr_idx])

shift_results = []
for noise_frac in [0.0, 0.05, 0.10, 0.20, 0.30]:
    rng = np.random.default_rng(99)
    if noise_frac == 0:
        Xte = Xf_all[te_idx]
    else:
        feat_std = Xf_all.std(axis=0)
        Xte = Xf_all[te_idx] + rng.normal(0, noise_frac * feat_std, Xf_all[te_idx].shape).astype(np.float32)
    yp = rf_shift.predict(Xte)
    yt = y_log[te_idx]
    r2 = r2_score(yt, yp)
    yp_kg = 10**yp - 1
    yt_kg = 10**yt - 1
    rmse_kg = float(np.sqrt(mean_squared_error(yt_kg, yp_kg)))
    print(f"  noise={noise_frac:.0%}        {r2:>9.4f} {rmse_kg:>10.1f}")
    shift_results.append({'noise_frac': noise_frac, 'r2': round(r2,4), 'rmse_kg': round(rmse_kg,1)})

# Uncertainty calibration check: how wide are prediction intervals?
print()
print("=== PREDICTION INTERVAL CALIBRATION ===")
# Use RF leaf variance as proxy uncertainty
rf_main = RandomForestRegressor(200, random_state=42, n_jobs=-1)
kf = KFold(5, shuffle=True, random_state=42)
all_true_kg, all_pred_kg, all_std_log = [], [], []
for tr, te in kf.split(X):
    rf_main.fit(X[tr], y_log[tr])
    tree_preds = np.array([t.predict(X[te]) for t in rf_main.estimators_])
    pred_mean = tree_preds.mean(axis=0)
    pred_std  = tree_preds.std(axis=0)
    all_pred_kg.extend((10**pred_mean - 1).tolist())
    all_true_kg.extend((10**y_log[te] - 1).tolist())
    all_std_log.extend(pred_std.tolist())

all_pred_kg = np.array(all_pred_kg)
all_true_kg = np.array(all_true_kg)
all_std_log = np.array(all_std_log)
# 95% PI: pred_log +/- 1.96*std_log
all_pred_log = np.log10(all_pred_kg + 1)
all_true_log = np.log10(all_true_kg + 1)
pi_lo_kg = 10**(all_pred_log - 1.96*all_std_log) - 1
pi_hi_kg = 10**(all_pred_log + 1.96*all_std_log) - 1
coverage = float(np.mean((all_true_kg >= pi_lo_kg) & (all_true_kg <= pi_hi_kg)))
pi_width  = float(np.mean(pi_hi_kg - pi_lo_kg))
print(f"  95% PI coverage (should be 0.95): {coverage:.3f}")
print(f"  Mean PI width (kg):               {pi_width:.1f}")
print(f"  Calibration error (|coverage - 0.95|): {abs(coverage - 0.95):.3f}")

output = {
    'spatial_block_counts': block_counts,
    'spatial_vs_random_cv': spatial_results,
    'domain_shift_results': shift_results,
    'calibration': {
        'target_coverage': 0.95,
        'actual_coverage': round(coverage, 4),
        'pi_width_kg_mean': round(pi_width, 1),
        'calibration_error': round(abs(coverage - 0.95), 4),
    }
}
with open('outputs/gkvk/reports/external_validity.json', 'w') as f:
    json.dump(output, f, indent=2)
print()
print("Saved: outputs/gkvk/reports/external_validity.json")
