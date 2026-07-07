"""Spatial block holdout and domain shift test."""
import sys, numpy as np, json
sys.path.insert(0, '.')
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import KFold, StratifiedKFold
from sklearn.metrics import r2_score, balanced_accuracy_score, f1_score

data = np.load('outputs/gkvk/reports/multimodal_features.npz', allow_pickle=True)
X    = data['X'].astype(np.float64)
y_agb= data['y_agb'].astype(np.float64)
y_sp = data['y_species'].astype(np.int32)
names= list(data['feature_names'])
y    = np.log10(y_agb + 1)
n    = len(y)

with open('outputs/gkvk/reports/gkvk_crowns_isprs.json') as f:
    crowns = json.load(f)

rows = np.array([c.get('global_row', c.get('centroid_r', 0)) for c in crowns[:n]], dtype=np.float64)
cols = np.array([c.get('global_col', c.get('centroid_c', 0)) for c in crowns[:n]], dtype=np.float64)
if len(rows) < n:
    rows = np.pad(rows, (0, n - len(rows)), constant_values=rows.mean())
    cols = np.pad(cols, (0, n - len(cols)), constant_values=cols.mean())
rows = rows[:n]; cols = cols[:n]

row_med = np.median(rows)
col_med = np.median(cols)
blocks = {
    'NW': (rows < row_med) & (cols < col_med),
    'NE': (rows < row_med) & (cols >= col_med),
    'SW': (rows >= row_med) & (cols < col_med),
    'SE': (rows >= row_med) & (cols >= col_med),
}

print("Block sizes:")
for bname, mask in blocks.items():
    print("  %s: %d crowns (%.1f%%)" % (bname, mask.sum(), 100*mask.sum()/n))

print("\n=== SPATIAL BLOCK HOLDOUT (Leave-One-Quadrant-Out, AGB) ===")
spatial_agb = []
for bname, te_mask in blocks.items():
    tr_mask = ~te_mask
    rf = RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)
    rf.fit(X[tr_mask], y[tr_mask])
    p = rf.predict(X[te_mask])
    r2 = float(r2_score(y[te_mask], p))
    rmse_log = float(np.sqrt(np.mean((y[te_mask]-p)**2)))
    p_kg = 10**p - 1
    rmse_kg = float(np.sqrt(np.mean((y_agb[te_mask]-p_kg)**2)))
    mae_kg  = float(np.mean(np.abs(y_agb[te_mask]-p_kg)))
    res = {'block': bname, 'n_test': int(te_mask.sum()),
           'r2': r2, 'rmse_log': rmse_log, 'rmse_kg': rmse_kg, 'mae_kg': mae_kg}
    spatial_agb.append(res)
    print("  Block %s (n=%d): R2=%.4f  RMSE_log=%.4f  RMSE_kg=%.1f  MAE_kg=%.1f" % (
        bname, te_mask.sum(), r2, rmse_log, rmse_kg, mae_kg))

# Standard 5-fold for comparison
kf = KFold(n_splits=5, shuffle=True, random_state=42)
r2s_std, rmse_kgs_std, mae_kgs_std = [], [], []
for tr, te in kf.split(X):
    rf = RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)
    rf.fit(X[tr], y[tr])
    p = rf.predict(X[te])
    r2s_std.append(float(r2_score(y[te], p)))
    p_kg = 10**p - 1
    rmse_kgs_std.append(float(np.sqrt(np.mean((y_agb[te]-p_kg)**2))))
    mae_kgs_std.append(float(np.mean(np.abs(y_agb[te]-p_kg))))

std_r2   = float(np.mean(r2s_std))
std_rmse = float(np.mean(rmse_kgs_std))
std_mae  = float(np.mean(mae_kgs_std))
sp_r2    = float(np.mean([r['r2'] for r in spatial_agb]))
sp_rmse  = float(np.mean([r['rmse_kg'] for r in spatial_agb]))
sp_mae   = float(np.mean([r['mae_kg'] for r in spatial_agb]))
print("\n  Standard 5-fold: R2=%.4f  RMSE_kg=%.1f  MAE_kg=%.1f" % (std_r2, std_rmse, std_mae))
print("  Spatial LOO:     R2=%.4f  RMSE_kg=%.1f  MAE_kg=%.1f" % (sp_r2, sp_rmse, sp_mae))
print("  Spatial penalty: delta_R2=%.4f  delta_RMSE_kg=+%.1f" % (std_r2-sp_r2, sp_rmse-std_rmse))

print("\n=== SPATIAL BLOCK HOLDOUT (Species Classification) ===")
spatial_sp = []
for bname, te_mask in blocks.items():
    tr_mask = ~te_mask
    if y_sp[tr_mask].min() == y_sp[tr_mask].max():
        continue
    rf = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1, class_weight='balanced')
    rf.fit(X[tr_mask], y_sp[tr_mask])
    pred = rf.predict(X[te_mask])
    ba  = float(balanced_accuracy_score(y_sp[te_mask], pred))
    f1m = float(f1_score(y_sp[te_mask], pred, average='macro', zero_division=0))
    f1mango = float(f1_score(y_sp[te_mask], pred, labels=[1], average='macro', zero_division=0))
    res = {'block': bname, 'n_test': int(te_mask.sum()),
           'bal_acc': ba, 'f1_macro': f1m, 'f1_mango': f1mango}
    spatial_sp.append(res)
    print("  Block %s (n=%d): bal_acc=%.4f  f1_macro=%.4f  f1_mango=%.4f" % (
        bname, te_mask.sum(), ba, f1m, f1mango))

print("\n=== SYNTHETIC DOMAIN SHIFT (noise on full feature set) ===")
rng = np.random.default_rng(42)
# Train on all data once, then test on progressively noisier versions
rf_full = RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)
kf5 = KFold(n_splits=5, shuffle=True, random_state=42)
shift_results = []
for noise_pct in [0, 10, 20, 30, 50]:
    r2s_n, rmse_kgs_n = [], []
    for tr, te in kf5.split(X):
        rf = RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)
        rf.fit(X[tr], y[tr])
        if noise_pct == 0:
            Xte = X[te]
        else:
            sig = (noise_pct/100.0) * X[tr].std(axis=0).clip(1e-8)
            Xte = X[te] + rng.normal(0, 1, X[te].shape) * sig
        p = rf.predict(Xte)
        r2s_n.append(float(r2_score(y[te], p)))
        p_kg = 10**p - 1
        rmse_kgs_n.append(float(np.sqrt(np.mean((y_agb[te]-p_kg)**2))))
    res = {'noise_pct': noise_pct, 'r2': float(np.mean(r2s_n)), 'rmse_kg': float(np.mean(rmse_kgs_n))}
    shift_results.append(res)
    print("  Noise=%3d%%: R2=%.4f  RMSE_kg=%.1f" % (noise_pct, res['r2'], res['rmse_kg']))

out = {
    'spatial_agb': spatial_agb,
    'spatial_species': spatial_sp,
    'standard_5fold': {'r2': std_r2, 'rmse_kg': std_rmse, 'mae_kg': std_mae},
    'spatial_penalty': {'delta_r2': std_r2-sp_r2, 'delta_rmse_kg': sp_rmse-std_rmse},
    'domain_shift': shift_results,
}
with open('outputs/gkvk/reports/spatial_validity.json', 'w') as f:
    json.dump(out, f, indent=2)
print("\nSaved spatial_validity.json")
