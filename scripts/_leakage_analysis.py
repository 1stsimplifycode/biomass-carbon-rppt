"""
Leakage analysis: quantify circular prediction from crown geometry.
Uses n_estimators=100 for speed; 5-fold CV throughout.
"""
import sys, numpy as np, json
from scipy import stats
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import KFold
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
sys.path.insert(0, '.')

data = np.load('outputs/gkvk/reports/multimodal_features.npz', allow_pickle=True)
X = data['X'].astype(np.float32)
y_agb = data['y_agb'].astype(np.float32)
names = list(data['feature_names'])
y = np.log10(y_agb + 1)

print(f"Loaded {X.shape[0]} crowns, {X.shape[1]} features", flush=True)

area_idx = names.index('geom_area_m2')
diam_idx = names.index('geom_diameter_m')
area_vals = X[:, area_idx].astype(float)
diam_vals = X[:, diam_idx].astype(float)

# TASK 1: correlations
print("Computing feature correlations...", flush=True)
corr_rows = []
for i, nm in enumerate(names):
    v = X[:, i].astype(float)
    p_area = float(np.corrcoef(v, area_vals)[0, 1])
    p_diam = float(np.corrcoef(v, diam_vals)[0, 1])
    sp_area = float(stats.spearmanr(v, area_vals).correlation)
    level = 'HIGH' if abs(p_area) > 0.7 else ('MEDIUM' if abs(p_area) > 0.4 else 'LOW')
    corr_rows.append({'name': nm, 'pearson_area': round(p_area, 4),
                      'spearman_area': round(sp_area, 4),
                      'pearson_diam': round(p_diam, 4),
                      'leakage_level': level})

corr_rows.sort(key=lambda x: abs(x['pearson_area']), reverse=True)
print(f"\n{'Feature':<35} {'Pearson_area':>13} {'Spearman_area':>14} {'Pearson_diam':>13} {'Leakage'}")
print("-" * 90)
for r in corr_rows:
    print(f"{r['name']:<35} {r['pearson_area']:>13.4f} {r['spearman_area']:>14.4f} "
          f"{r['pearson_diam']:>13.4f}  {r['leakage_level']}")
counts = {l: sum(1 for r in corr_rows if r['leakage_level'] == l) for l in ['HIGH', 'MEDIUM', 'LOW']}
print(f"\nLeakage summary: HIGH={counts['HIGH']}  MEDIUM={counts['MEDIUM']}  LOW={counts['LOW']}")
print(flush=True)

# TASK 2: ablated models
geom_names = {'geom_area_m2', 'geom_diameter_m', 'geom_perimeter_m', 'geom_circularity',
              'geom_solidity', 'geom_elongation', 'geom_major_axis_m', 'geom_minor_axis_m'}
shape_names = {'geom_circularity', 'geom_solidity', 'geom_elongation',
               'geom_major_axis_m', 'geom_minor_axis_m'}

def idx_of(prefix_list):
    return [i for i, n in enumerate(names) if any(n.startswith(p) for p in prefix_list)]

all_idx   = list(range(len(names)))
geom_idx  = [i for i, n in enumerate(names) if n in geom_names]
rgb_idx   = idx_of(['rgb_'])
vi_idx    = idx_of(['vi_'])
cs_idx    = idx_of(['cs_'])
gabor_idx = idx_of(['gabor_'])
topo_idx  = idx_of(['topo_'])

no_geom_idx    = [i for i in all_idx if i not in geom_idx]
no_area_diam   = [i for i in all_idx if names[i] not in ('geom_area_m2', 'geom_diameter_m')]
no_shape_idx   = [i for i in all_idx if names[i] not in shape_names]
spectral_idx   = rgb_idx + vi_idx + gabor_idx
non_geom_all   = rgb_idx + vi_idx + cs_idx + gabor_idx + topo_idx

configs = [
    ('ALL features (58)',            all_idx),
    ('NO geometry (50)',             no_geom_idx),
    ('NO area+diam (56)',            no_area_diam),
    ('NO shape metrics (53)',        no_shape_idx),
    ('RGB only (6)',                 rgb_idx),
    ('Gabor only (12)',              gabor_idx),
    ('VI only (15)',                 vi_idx),
    ('Topographic only (8)',         topo_idx),
    ('RGB+VI+Gabor, no geom (33)',   spectral_idx),
    ('ALL non-geometry (50)',        non_geom_all),
]

naive_rmse_kg = float(np.sqrt(np.mean((y_agb - y_agb.mean()) ** 2)))
naive_log     = float(np.sqrt(np.mean((y - y.mean()) ** 2)))
print(f"Naive baseline RMSE: {naive_rmse_kg:.1f} kg  (RMSE_log={naive_log:.4f})", flush=True)
print()

def cv_metrics(feat_idx, n_splits=5, n_est=100, seed=42):
    if not feat_idx:
        return dict(r2=0.0, rmse_log=99.0, rmse_kg=99999.0, mae_log=99.0, mae_kg=99999.0)
    Xf = X[:, feat_idx]
    kf = KFold(n_splits=n_splits, shuffle=True, random_state=seed)
    r2s, rmse_logs, rmse_kgs, mae_logs, mae_kgs = [], [], [], [], []
    for tr, te in kf.split(Xf):
        rf = RandomForestRegressor(n_estimators=n_est, random_state=seed, n_jobs=-1)
        rf.fit(Xf[tr], y[tr])
        yp = rf.predict(Xf[te])
        yt = y[te]
        r2s.append(float(r2_score(yt, yp)))
        rmse_log = float(np.sqrt(mean_squared_error(yt, yp)))
        rmse_logs.append(rmse_log)
        mae_logs.append(float(mean_absolute_error(yt, yp)))
        yp_kg = 10 ** yp - 1
        yt_kg = 10 ** yt - 1
        rmse_kgs.append(float(np.sqrt(mean_squared_error(yt_kg, yp_kg))))
        mae_kgs.append(float(mean_absolute_error(yt_kg, yp_kg)))
    return dict(r2=round(float(np.mean(r2s)), 4),
                rmse_log=round(float(np.mean(rmse_logs)), 4),
                rmse_kg=round(float(np.mean(rmse_kgs)), 1),
                mae_log=round(float(np.mean(mae_logs)), 4),
                mae_kg=round(float(np.mean(mae_kgs)), 1))

print("=== GEOMETRY ABLATION BENCHMARK (5-fold RF, 100 trees) ===")
print(f"{'Config':<35} {'R2':>8} {'RMSE_log':>10} {'RMSE_kg':>10} {'MAE_log':>9} {'MAE_kg':>9}")
print("-" * 90)

ablation_results = []
for cfg_name, idx_list in configs:
    print(f"  Running: {cfg_name}...", flush=True)
    m = cv_metrics(idx_list)
    print(f"{cfg_name:<35} {m['r2']:>8.4f} {m['rmse_log']:>10.4f} "
          f"{m['rmse_kg']:>10.1f} {m['mae_log']:>9.4f} {m['mae_kg']:>9.1f}", flush=True)
    ablation_results.append({'config': cfg_name, **m})

best_non_geom = max(ablation_results[1:], key=lambda x: x['r2'])
print(f"\nBest non-geometry config: {best_non_geom['config']}")
print(f"  True independent R2   = {best_non_geom['r2']:.4f}")
print(f"  True independent RMSE = {best_non_geom['rmse_kg']:.1f} kg")
print(f"  Naive baseline RMSE   = {naive_rmse_kg:.1f} kg")
print(f"  Improvement over naive = {(1 - best_non_geom['rmse_kg']/naive_rmse_kg)*100:.1f}%")

result = {
    'feature_correlations': corr_rows,
    'model_ablations': ablation_results,
    'naive_baseline_rmse_kg': round(naive_rmse_kg, 1),
    'naive_baseline_rmse_log': round(naive_log, 4),
    'true_independent_r2': best_non_geom['r2'],
    'true_independent_rmse_kg': best_non_geom['rmse_kg'],
    'true_independent_config': best_non_geom['config'],
}
with open('outputs/gkvk/reports/leakage_analysis.json', 'w') as f:
    json.dump(result, f, indent=2)
print("\nSaved: outputs/gkvk/reports/leakage_analysis.json")
