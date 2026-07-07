"""
Phase 1-3 analysis: residual Gabor, scale isolation, hypothesis falsification.
All results saved to outputs/gkvk/reports/phase_analysis.json
Uses ASCII-only print statements (Windows cp1252 safe).
"""
import numpy as np
import json
import os
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge, LinearRegression
from sklearn.model_selection import cross_val_score, KFold
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
from sklearn.preprocessing import StandardScaler
from numpy.linalg import lstsq
import warnings
warnings.filterwarnings('ignore')

SEED = 42
CV = KFold(n_splits=5, shuffle=True, random_state=SEED)
N_EST = 200

# ── Load data ──────────────────────────────────────────────────────────────────
data   = np.load('outputs/gkvk/reports/multimodal_features_v3.npz', allow_pickle=True)
X_full = data['X'].astype(float)
y_kg   = data['y_agb'].astype(float)    # raw AGB in kg
y_log  = np.log10(y_kg + 1)             # log10(AGB+1) for linear models
fnames = list(data['feature_names'])

naive_rmse = float(np.sqrt(np.mean((y_kg - y_kg.mean())**2)))
print("n=%d, AGB %.1f-%.1f kg, Naive RMSE=%.1f kg" % (len(y_kg), y_kg.min(), y_kg.max(), naive_rmse))

# Feature index groups
GEOM_IDX   = [i for i, n in enumerate(fnames) if n.startswith('geom_')]
GAB_IDX    = [i for i, n in enumerate(fnames) if n.startswith('gabor_')]
GAB_3_IDX  = [i for i, n in enumerate(fnames) if 'gabor_' in n and '_3_' in n]
GAB_8_IDX  = [i for i, n in enumerate(fnames) if 'gabor_' in n and '_8_' in n]
GAB_21_IDX = [i for i, n in enumerate(fnames) if 'gabor_' in n and '_21_' in n]
RGB_IDX    = [i for i, n in enumerate(fnames) if n.startswith('rgb_')]
VI_IDX     = [i for i, n in enumerate(fnames) if n.startswith('vi_') or n == 'json_exg_mean']
CS_IDX     = [i for i, n in enumerate(fnames) if n.startswith('cs_')]
SPEC_IDX   = GAB_IDX + RGB_IDX + VI_IDX + CS_IDX

area_idx = fnames.index('geom_area_m2')
diam_idx = fnames.index('geom_diameter_m')
area = X_full[:, area_idx]
diam = X_full[:, diam_idx]

print("Geom (%d), Gabor (%d): 3px=%d, 8px=%d, 21px=%d" % (
    len(GEOM_IDX), len(GAB_IDX), len(GAB_3_IDX), len(GAB_8_IDX), len(GAB_21_IDX)))

results = {}

# ── Helper: CV with RF on kg target ───────────────────────────────────────────
def run_cv_kg(X, y, label, n_est=N_EST):
    """y in kg; returns R2, RMSE_kg, MAE_kg in log-space for residuals or raw kg."""
    rf = RandomForestRegressor(n_estimators=n_est, random_state=SEED, n_jobs=-1)
    preds = np.zeros(len(y))
    r2s   = []
    for tr, te in CV.split(X):
        rf.fit(X[tr], y[tr])
        p = rf.predict(X[te])
        preds[te] = p
        r2s.append(r2_score(y[te], p))
    r2_m = float(np.mean(r2s))
    r2_s = float(np.std(r2s))
    rms  = float(np.sqrt(np.mean((y - preds)**2)))
    mae  = float(np.mean(np.abs(y - preds)))
    print("  %s: R2=%.4f+-%.4f, RMSE=%.2f, MAE=%.2f" % (label, r2_m, r2_s, rms, mae))
    return {'r2': r2_m, 'r2_std': r2_s, 'rmse': rms, 'mae': mae, 'n_feat': X.shape[1]}

def run_ridge_cv(X, y, label):
    sc = StandardScaler()
    Xs = sc.fit_transform(X)
    preds = np.zeros(len(y))
    r2s   = []
    for tr, te in CV.split(Xs):
        r = Ridge(alpha=1.0)
        r.fit(Xs[tr], y[tr])
        p = r.predict(Xs[te])
        preds[te] = p
        r2s.append(r2_score(y[te], p))
    r2_m = float(np.mean(r2s))
    r2_s = float(np.std(r2s))
    rms  = float(np.sqrt(np.mean((y - preds)**2)))
    mae  = float(np.mean(np.abs(y - preds)))
    print("  %s (Ridge): R2=%.4f+-%.4f, RMSE=%.2f, MAE=%.2f" % (label, r2_m, r2_s, rms, mae))
    return {'r2': r2_m, 'r2_std': r2_s, 'rmse': rms, 'mae': mae, 'n_feat': X.shape[1], 'model': 'ridge'}

# =============================================================================
# PHASE 1A -- Gabor-Geometry Pearson correlation
# =============================================================================
print("\n=== Phase 1A: Gabor-Geometry Correlation ===")
gab_corr = {}
for idx in GAB_IDX:
    name  = str(fnames[idx])
    feat  = X_full[:, idx]
    r_area = float(np.corrcoef(area, feat)[0, 1])
    r_diam = float(np.corrcoef(diam, feat)[0, 1])
    r_agb  = float(np.corrcoef(y_kg, feat)[0, 1])
    gab_corr[name] = {'r_area': r_area, 'r_diam': r_diam, 'r_agb': r_agb}
    print("  %s: r_area=%.3f r_diam=%.3f r_agb=%.3f" % (name, r_area, r_diam, r_agb))

for scale_name, idxs in [('3px', GAB_3_IDX), ('8px', GAB_8_IDX), ('21px', GAB_21_IDX)]:
    ra = np.mean([abs(gab_corr[str(fnames[i])]['r_area']) for i in idxs])
    rd = np.mean([abs(gab_corr[str(fnames[i])]['r_diam']) for i in idxs])
    ry = np.mean([abs(gab_corr[str(fnames[i])]['r_agb'])  for i in idxs])
    print("  %s summary: mean|r_area|=%.3f mean|r_diam|=%.3f mean|r_agb|=%.3f" % (scale_name, ra, rd, ry))

results['gabor_geometry_correlation'] = gab_corr

# =============================================================================
# PHASE 1B -- Geometry-only regression to get residuals
# =============================================================================
print("\n=== Phase 1B: Geometry Regression Residuals ===")

# (a) Full geometry linear regression (log-log for allometric interpretation)
log_area = np.log10(area + 1)
log_diam = np.log10(diam + 1)
log_agb  = np.log10(y_kg + 1)

X_geom_log = np.column_stack([log_area, log_diam, X_full[:, GEOM_IDX[2:]]])  # all geom in log for area/diam
sc_g = StandardScaler()
X_geom_log_s = sc_g.fit_transform(X_geom_log)
lr_geom = LinearRegression()
lr_geom.fit(X_geom_log_s, log_agb)
pred_geom_lr = lr_geom.predict(X_geom_log_s)
r2_geom_lr   = float(r2_score(log_agb, pred_geom_lr))
resid_lr_log  = log_agb - pred_geom_lr   # residuals in log space
print("  Geometry LR (log scale): R2=%.4f, residual std=%.4f log-units" % (r2_geom_lr, resid_lr_log.std()))

# (b) Geometry RF residuals (non-linear)
geom_rf = RandomForestRegressor(n_estimators=N_EST, random_state=SEED, n_jobs=-1)
resid_rf_kg = np.zeros(len(y_kg))
for tr, te in CV.split(X_full[:, GEOM_IDX]):
    geom_rf.fit(X_full[tr][:, GEOM_IDX], y_kg[tr])
    resid_rf_kg[te] = y_kg[te] - geom_rf.predict(X_full[te][:, GEOM_IDX])
r2_geom_rf = float(1 - np.var(resid_rf_kg) / np.var(y_kg))
print("  Geometry RF (CV resid, kg): R2~=%.4f, residual std=%.1f kg" % (r2_geom_rf, resid_rf_kg.std()))

# (c) Pure allometric: log(AGB) = a + b*log(area) + c*log(diam)
X_allom = np.column_stack([np.ones(len(log_agb)), log_area, log_diam])
coefs, _, _, _ = lstsq(X_allom, log_agb, rcond=None)
pred_allom = X_allom @ coefs
r2_allom   = float(r2_score(log_agb, pred_allom))
resid_allom_log = log_agb - pred_allom
print("  Allometric LR log(area)+log(diam): R2=%.4f" % r2_allom)
print("  Allometric coefs: intercept=%.3f, b_area=%.3f, b_diam=%.3f" % (coefs[0], coefs[1], coefs[2]))
print("  Allometric residuals std=%.4f log-units" % resid_allom_log.std())

results['geometry_regression'] = {
    'geometry_lr_r2': r2_geom_lr,
    'geometry_rf_r2': r2_geom_rf,
    'allometric_lr_r2': r2_allom,
    'allometric_coefficients': {'intercept': float(coefs[0]), 'b_area': float(coefs[1]), 'b_diam': float(coefs[2])},
    'resid_lr_log_std': float(resid_lr_log.std()),
    'resid_rf_kg_std': float(resid_rf_kg.std()),
    'resid_allom_log_std': float(resid_allom_log.std())
}

# =============================================================================
# PHASE 1C -- Predict residuals using texture/spectral features
# =============================================================================
print("\n=== Phase 1C: Can Texture Predict Geometry Residuals? ===")
resid_results = {}

# All tests on allometric residuals (cleanest target: removes only area+diam)
print("  [Target: allometric residuals (log)]")
resid_results['gabor_on_allom_resid']    = run_cv_kg(X_full[:, GAB_IDX],   resid_allom_log, "Gabor->allom_resid")
resid_results['spectral_on_allom_resid'] = run_cv_kg(X_full[:, SPEC_IDX],  resid_allom_log, "Spectral->allom_resid")
resid_results['vi_on_allom_resid']       = run_cv_kg(X_full[:, VI_IDX],    resid_allom_log, "VI->allom_resid")
resid_results['rgb_on_allom_resid']      = run_cv_kg(X_full[:, RGB_IDX],   resid_allom_log, "RGB->allom_resid")
resid_results['cs_on_allom_resid']       = run_cv_kg(X_full[:, CS_IDX],    resid_allom_log, "CS->allom_resid")

print("  [Target: full geometry RF residuals (kg)]")
resid_results['gabor_on_rf_resid']       = run_cv_kg(X_full[:, GAB_IDX],   resid_rf_kg,     "Gabor->RF_resid_kg")
resid_results['spectral_on_rf_resid']    = run_cv_kg(X_full[:, SPEC_IDX],  resid_rf_kg,     "Spectral->RF_resid_kg")

print("  [Ridge on allom residuals]")
resid_results['gabor_ridge_allom']       = run_ridge_cv(X_full[:, GAB_IDX],   resid_allom_log, "Gabor Ridge->allom_resid")
resid_results['spectral_ridge_allom']    = run_ridge_cv(X_full[:, SPEC_IDX],  resid_allom_log, "Spectral Ridge->allom_resid")

results['residual_prediction'] = resid_results

# =============================================================================
# PHASE 1D -- Permutation significance test
# =============================================================================
print("\n=== Phase 1D: Permutation Significance Test (n=200) ===")
N_PERM = 200
rng = np.random.default_rng(SEED)

def permutation_r2(X, y, n_perm=N_PERM, label=''):
    rf = RandomForestRegressor(n_estimators=100, random_state=SEED, n_jobs=-1)
    true_r2 = float(np.mean(cross_val_score(rf, X, y, cv=CV, scoring='r2')))
    perm_r2s = []
    for k in range(n_perm):
        y_p = rng.permutation(y)
        perm_r2s.append(float(np.mean(cross_val_score(rf, X, y_p, cv=CV, scoring='r2'))))
    p_val = float(np.mean([p >= true_r2 for p in perm_r2s]))
    print("  Permutation %s: R2=%.4f, p=%.4f (n_perm=%d)" % (label, true_r2, p_val, n_perm))
    return {'r2': true_r2, 'p_value': p_val, 'n_perm': n_perm,
            'perm_r2_mean': float(np.mean(perm_r2s)), 'perm_r2_std': float(np.std(perm_r2s))}

perm_gab_allom = permutation_r2(X_full[:, GAB_IDX], resid_allom_log, label='Gabor->allom_resid')
perm_gab_rfres = permutation_r2(X_full[:, GAB_IDX], resid_rf_kg,     label='Gabor->RF_resid_kg')
perm_vi_allom  = permutation_r2(X_full[:, VI_IDX],  resid_allom_log, label='VI->allom_resid')

results['permutation_test'] = {
    'gabor_on_allom_residuals': perm_gab_allom,
    'gabor_on_rf_residuals':    perm_gab_rfres,
    'vi_on_allom_residuals':    perm_vi_allom
}

# =============================================================================
# PHASE 2 -- SCALE ISOLATION
# =============================================================================
print("\n=== Phase 2: Scale Isolation (3px vs 8px vs 21px) ===")
scale_results = {}

print("  [Raw AGB target - kg]")
scale_results['gabor_3px_raw']  = run_cv_kg(X_full[:, GAB_3_IDX],  y_kg, "Gabor_3px->AGB_kg")
scale_results['gabor_8px_raw']  = run_cv_kg(X_full[:, GAB_8_IDX],  y_kg, "Gabor_8px->AGB_kg")
scale_results['gabor_21px_raw'] = run_cv_kg(X_full[:, GAB_21_IDX], y_kg, "Gabor_21px->AGB_kg")
scale_results['gabor_all_raw']  = run_cv_kg(X_full[:, GAB_IDX],    y_kg, "Gabor_all->AGB_kg")

print("  [Allometric residuals (log)]")
scale_results['gabor_3px_resid']  = run_cv_kg(X_full[:, GAB_3_IDX],  resid_allom_log, "Gabor_3px->allom_resid")
scale_results['gabor_8px_resid']  = run_cv_kg(X_full[:, GAB_8_IDX],  resid_allom_log, "Gabor_8px->allom_resid")
scale_results['gabor_21px_resid'] = run_cv_kg(X_full[:, GAB_21_IDX], resid_allom_log, "Gabor_21px->allom_resid")
scale_results['gabor_all_resid']  = run_cv_kg(X_full[:, GAB_IDX],    resid_allom_log, "Gabor_all->allom_resid")

print("  [Area-correlation per scale]")
for scale_name, idxs in [('3px', GAB_3_IDX), ('8px', GAB_8_IDX), ('21px', GAB_21_IDX)]:
    r_areas = [abs(np.corrcoef(area, X_full[:, i])[0, 1]) for i in idxs]
    r_agbs  = [abs(np.corrcoef(y_kg, X_full[:, i])[0, 1]) for i in idxs]
    print("  %s: mean|r_area|=%.3f mean|r_agb|=%.3f (n=%d)" % (
        scale_name, np.mean(r_areas), np.mean(r_agbs), len(idxs)))

results['scale_isolation'] = scale_results

# =============================================================================
# PHASE 3A -- Size leakage: test per-scale on area-only residuals
# =============================================================================
print("\n=== Phase 3A: Size Leakage Quantification ===")

# Area-only linear regression on log scale
lr_area = LinearRegression()
lr_area.fit(log_area.reshape(-1, 1), log_agb)
pred_area = lr_area.predict(log_area.reshape(-1, 1))
r2_area_only = float(r2_score(log_agb, pred_area))
resid_area_only = log_agb - pred_area
print("  Area-only LR (log): R2=%.4f, residual_std=%.4f" % (r2_area_only, resid_area_only.std()))

leakage = {}
for scale_name, idxs in [('3px', GAB_3_IDX), ('8px', GAB_8_IDX), ('21px', GAB_21_IDX)]:
    r_a = np.mean([abs(np.corrcoef(area, X_full[:, i])[0, 1]) for i in idxs])
    m = run_cv_kg(X_full[:, idxs], resid_area_only, "Gabor_%s->area_resid" % scale_name)
    leakage[scale_name] = {**m, 'mean_r_area': float(r_a)}

results['size_leakage'] = {
    'area_lr_r2': float(r2_area_only),
    'resid_area_std': float(resid_area_only.std()),
    **{k: v for k, v in leakage.items()}
}

# =============================================================================
# PHASE 3B -- Crown delineation artifact test
# =============================================================================
print("\n=== Phase 3B: Crown Delineation Artifact Test ===")
area_q25 = float(np.percentile(area, 25))
area_q75 = float(np.percentile(area, 75))
area_med = float(np.median(area))
print("  Crown area: Q25=%.1f, med=%.1f, Q75=%.1f m2" % (area_q25, area_med, area_q75))

artifact = {}
for label, mask in [
    ('all_crowns',           np.ones(len(y_kg), dtype=bool)),
    ('large_q75+',           area >= area_q75),
    ('medium_q25_to_q75',    (area >= area_q25) & (area < area_q75)),
    ('small_q25-',           area < area_q25),
]:
    n = int(mask.sum())
    if n < 200:
        continue
    m = run_cv_kg(X_full[mask][:, GAB_IDX], y_kg[mask],
                  "Gabor-AGB %s (n=%d)" % (label, n))
    artifact[label] = {**m, 'n': n,
                       'area_min': float(area[mask].min()),
                       'area_max': float(area[mask].max())}

results['delineation_artifact'] = artifact

# =============================================================================
# PHASE 3C -- Spatial autocorrelation of Gabor residuals
# =============================================================================
print("\n=== Phase 3C: Spatial Autocorrelation of Gabor Residuals ===")
crown_json_path = 'outputs/gkvk/reports/gkvk_crowns_isprs.json'
spatial_done = False
if os.path.exists(crown_json_path):
    with open(crown_json_path) as f:
        crowns_raw = json.load(f)
    if isinstance(crowns_raw, list):
        crowns = crowns_raw
    elif 'crowns' in crowns_raw:
        crowns = crowns_raw['crowns']
    else:
        crowns = list(crowns_raw.values())[0] if isinstance(crowns_raw, dict) else []

    print("  Loaded %d crowns, keys: %s" % (len(crowns), str(list(crowns[0].keys())[:6]) if crowns else 'none'))

    xy_found = False
    if len(crowns) == len(y_kg):
        c0 = crowns[0]
        if 'x_m' in c0:
            xs = np.array([c['x_m'] for c in crowns], dtype=float)
            ys_c = np.array([c['y_m'] for c in crowns], dtype=float)
            xy_found = True
        elif 'centroid_x' in c0:
            xs = np.array([c['centroid_x'] for c in crowns], dtype=float)
            ys_c = np.array([c['centroid_y'] for c in crowns], dtype=float)
            xy_found = True
        elif 'bbox' in c0:
            # compute centroid from bbox
            xs   = np.array([(c['bbox'][0]+c['bbox'][2])/2 for c in crowns], dtype=float)
            ys_c = np.array([(c['bbox'][1]+c['bbox'][3])/2 for c in crowns], dtype=float)
            xy_found = True

    if xy_found:
        from sklearn.neighbors import NearestNeighbors
        # Get Gabor residuals (CV)
        gab_rf = RandomForestRegressor(n_estimators=N_EST, random_state=SEED, n_jobs=-1)
        gabor_resid = np.zeros(len(y_kg))
        for tr, te in CV.split(X_full[:, GAB_IDX]):
            gab_rf.fit(X_full[tr][:, GAB_IDX], y_kg[tr])
            gabor_resid[te] = y_kg[te] - gab_rf.predict(X_full[te][:, GAB_IDX])

        coords = np.column_stack([xs, ys_c])
        nbrs = NearestNeighbors(n_neighbors=9, algorithm='ball_tree').fit(coords)
        distances, indices = nbrs.kneighbors(coords)

        n = len(gabor_resid)
        e = gabor_resid - gabor_resid.mean()
        S0, num = 0.0, 0.0
        for i in range(n):
            for j in indices[i, 1:]:
                num += e[i] * e[j]
                S0 += 1.0
        denom = float(np.sum(e**2))
        moran_i = float((n / S0) * (num / denom)) if denom > 0 else 0.0
        expected_i = float(-1.0 / (n - 1))
        print("  Gabor residual Moran's I = %.4f (expected under null = %.4f)" % (moran_i, expected_i))
        results['spatial_autocorrelation'] = {
            'moran_i_gabor_residuals': moran_i,
            'expected_i': expected_i, 'n': n, 'k': 8
        }
        spatial_done = True
    else:
        print("  xy coordinates not found or length mismatch (%d crowns vs %d y)" % (len(crowns), len(y_kg)))

if not spatial_done:
    results['spatial_autocorrelation'] = {'status': 'skipped', 'reason': 'no matching xy coords'}
    print("  Spatial test skipped")

# =============================================================================
# PHASE 3D -- Label construction bias (allometric dependency)
# =============================================================================
print("\n=== Phase 3D: Label Construction Bias ===")
r_la_y  = float(np.corrcoef(log_area, log_agb)[0, 1])
r_ld_y  = float(np.corrcoef(log_diam, log_agb)[0, 1])
r_la_ld = float(np.corrcoef(log_area, log_diam)[0, 1])
print("  r(log_area, log_AGB) = %.4f" % r_la_y)
print("  r(log_diam, log_AGB) = %.4f" % r_ld_y)
print("  r(log_area, log_diam) = %.4f" % r_la_ld)
print("  Allometric LR R2 = %.4f (accounts for %.1f%% of AGB variance)" % (r2_allom, r2_allom*100))

m_gab_allom = run_cv_kg(X_full[:, GAB_IDX], resid_allom_log,
                        "Gabor->allom_resid (Phase3D check)")

results['label_construction_bias'] = {
    'r_log_area_log_agb':  r_la_y,
    'r_log_diam_log_agb':  r_ld_y,
    'r_log_area_log_diam': r_la_ld,
    'allometric_lr_r2':    r2_allom,
    'gabor_on_allom_residuals': m_gab_allom
}

# =============================================================================
# PHASE 3E -- Per-scale signal on allometric residuals (definitive decomposition)
# =============================================================================
print("\n=== Phase 3E: Per-Scale Gabor Signal After Allometric Removal ===")
scale_allom = {}
for scale_name, idxs in [('3px', GAB_3_IDX), ('8px', GAB_8_IDX), ('21px', GAB_21_IDX)]:
    r_a = float(np.mean([abs(np.corrcoef(area, X_full[:, i])[0, 1]) for i in idxs]))
    m = run_cv_kg(X_full[:, idxs], resid_allom_log,
                  "Gabor_%s->allom_resid" % scale_name)
    scale_allom[scale_name] = {**m, 'mean_r_area': r_a}

results['scale_allometric_residuals'] = scale_allom

# =============================================================================
# PHASE 3F -- The key diagnostic: does 3px Gabor predict allometric residuals?
# If yes: genuine structural signal. If no: pure size proxy.
# =============================================================================
print("\n=== Phase 3F: 3px-Only Gabor vs VI on Allometric Residuals ===")
only_small = {}
only_small['gabor_3px_only']  = run_cv_kg(X_full[:, GAB_3_IDX], resid_allom_log,
                                           "Gabor_3px_ONLY->allom_resid")
only_small['vi_all']          = run_cv_kg(X_full[:, VI_IDX],    resid_allom_log,
                                           "VI->allom_resid")
only_small['rgb_all']         = run_cv_kg(X_full[:, RGB_IDX],   resid_allom_log,
                                           "RGB->allom_resid")
# Key question: can small-scale texture (0.9m) predict crown structure?
only_small['gabor_3px_ridge'] = run_ridge_cv(X_full[:, GAB_3_IDX], resid_allom_log,
                                              "Gabor_3px_Ridge->allom_resid")
results['small_scale_only'] = only_small

# =============================================================================
# SUMMARY
# =============================================================================
summary = {
    'n_crowns': int(len(y_kg)),
    'naive_rmse_kg': float(naive_rmse),
    # Geometry decomposition
    'geometry_lr_r2': float(r2_geom_lr),
    'geometry_rf_r2': float(r2_geom_rf),
    'allometric_lr_r2': float(r2_allom),
    # Gabor on raw AGB
    'gabor_3px_raw_r2':  float(scale_results['gabor_3px_raw']['r2']),
    'gabor_8px_raw_r2':  float(scale_results['gabor_8px_raw']['r2']),
    'gabor_21px_raw_r2': float(scale_results['gabor_21px_raw']['r2']),
    'gabor_all_raw_r2':  float(scale_results['gabor_all_raw']['r2']),
    # Gabor on allometric residuals (KEY: is the signal beyond size?)
    'gabor_3px_allom_resid_r2':  float(scale_results['gabor_3px_resid']['r2']),
    'gabor_8px_allom_resid_r2':  float(scale_results['gabor_8px_resid']['r2']),
    'gabor_21px_allom_resid_r2': float(scale_results['gabor_21px_resid']['r2']),
    'gabor_all_allom_resid_r2':  float(scale_results['gabor_all_resid']['r2']),
    # Permutation significance
    'gabor_allom_resid_p': float(perm_gab_allom['p_value']),
    'gabor_rf_resid_p': float(perm_gab_rfres['p_value']),
    # Scale vs area correlations
    'gabor_3px_mean_r_area':  float(scale_allom['3px']['mean_r_area']),
    'gabor_8px_mean_r_area':  float(scale_allom['8px']['mean_r_area']),
    'gabor_21px_mean_r_area': float(scale_allom['21px']['mean_r_area']),
    # Spatial autocorrelation
    'moran_i': results['spatial_autocorrelation'].get('moran_i_gabor_residuals', 'N/A'),
}

results['summary'] = summary

out_path = 'outputs/gkvk/reports/phase_analysis.json'
with open(out_path, 'w') as f:
    json.dump(results, f, indent=2)

print("\n=== FINAL SUMMARY ===")
for k, v in summary.items():
    if isinstance(v, float):
        print("  %s: %.4f" % (k, v))
    else:
        print("  %s: %s" % (k, v))
print("Saved to", out_path)
