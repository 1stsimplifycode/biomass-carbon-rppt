"""Geometry ablation: R² and RMSE_kg for every feature configuration."""
import sys, numpy as np, json
sys.path.insert(0, '.')
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import KFold
from sklearn.metrics import r2_score

data = np.load('outputs/gkvk/reports/multimodal_features.npz', allow_pickle=True)
X    = data['X'].astype(np.float64)
y_agb= data['y_agb'].astype(np.float64)
names= list(data['feature_names'])
y    = np.log10(y_agb + 1)

def cv_metrics(Xin, folds=5):
    kf = KFold(n_splits=folds, shuffle=True, random_state=42)
    r2s, rmse_logs, rmse_kgs, mae_kgs = [], [], [], []
    for tr, te in kf.split(Xin):
        rf = RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)
        rf.fit(Xin[tr], y[tr])
        p = rf.predict(Xin[te])
        r2s.append(float(r2_score(y[te], p)))
        rmse_logs.append(float(np.sqrt(np.mean((y[te]-p)**2))))
        p_kg = 10**p - 1
        rmse_kgs.append(float(np.sqrt(np.mean((y_agb[te]-p_kg)**2))))
        mae_kgs.append(float(np.mean(np.abs(y_agb[te]-p_kg))))
    return dict(r2=float(np.mean(r2s)), r2_std=float(np.std(r2s)),
                rmse_log=float(np.mean(rmse_logs)),
                rmse_kg=float(np.mean(rmse_kgs)),
                mae_kg=float(np.mean(mae_kgs)))

pfx = lambda p: [i for i,n in enumerate(names) if n.startswith(p)]
geom  = pfx('geom_')
rgb   = pfx('rgb_')
vi    = pfx('vi_')
cs    = pfx('cs_')
gabor = pfx('gabor_')
topo  = pfx('topo_')
all_  = list(range(len(names)))

area_idx = names.index('geom_area_m2')
diam_idx = names.index('geom_diameter_m')
shape_   = [i for i in geom if i not in {area_idx, diam_idx}]
non_geom = [i for i in all_ if i not in set(geom)]
no_ad    = [i for i in all_ if i not in {area_idx, diam_idx}]
no_shape = [i for i in all_ if i not in set(shape_)]
spectral = vi + gabor + rgb + cs
all_ng   = vi + gabor + rgb + cs + topo

naive_rmse = float(np.sqrt(np.mean((y_agb - y_agb.mean())**2)))
print("Naive baseline RMSE (kg): %.1f" % naive_rmse)
print()

configs = [
    ("All 58 features",                  all_),
    ("No geometry (50 feat)",            non_geom),
    ("No area+diameter only (56 feat)",  no_ad),
    ("No shape metrics (53 feat)",       no_shape),
    ("RGB only (6)",                     rgb),
    ("Gabor only (12)",                  gabor),
    ("VI only (15)",                     vi),
    ("Topographic only (8)",             topo),
    ("Spectral RGB+VI+Gabor+CS (42)",    spectral),
    ("All non-geometry (50)",            all_ng),
]

print("%-42s  %7s  %6s  %8s  %9s  %9s" % (
    "Config", "R2", "R2_std", "RMSE_log", "RMSE_kg", "MAE_kg"))
print("-" * 90)

results_dict = {}
for cname, idxs in configs:
    m = cv_metrics(X[:, idxs])
    results_dict[cname] = m
    print("%-42s  %7.4f  %6.4f  %8.4f  %9.1f  %9.1f" % (
        cname, m['r2'], m['r2_std'], m['rmse_log'], m['rmse_kg'], m['mae_kg']))

out = {'naive_baseline_rmse_kg': naive_rmse, 'configs': results_dict}
with open('outputs/gkvk/reports/geometry_ablation.json', 'w') as f:
    json.dump(out, f, indent=2)
print("\nSaved geometry_ablation.json")
