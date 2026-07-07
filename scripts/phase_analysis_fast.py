"""
Phases 2, 3 (scale isolation + falsification) — fast version.
Phase 1 results already confirmed: Gabor on allometric residuals R2=-0.002.
"""
import numpy as np, json, os
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge, LinearRegression
from sklearn.model_selection import KFold
from sklearn.metrics import r2_score
from sklearn.preprocessing import StandardScaler
from numpy.linalg import lstsq
import warnings; warnings.filterwarnings('ignore')

SEED = 42
CV   = KFold(n_splits=5, shuffle=True, random_state=SEED)
N_EST = 200

data   = np.load('outputs/gkvk/reports/multimodal_features_v3.npz', allow_pickle=True)
X_full = data['X'].astype(float)
y_kg   = data['y_agb'].astype(float)
y_log  = np.log10(y_kg + 1)
fnames = list(data['feature_names'])

GEOM_IDX   = [i for i,n in enumerate(fnames) if n.startswith('geom_')]
GAB_IDX    = [i for i,n in enumerate(fnames) if n.startswith('gabor_')]
GAB_3_IDX  = [i for i,n in enumerate(fnames) if 'gabor_' in n and '_3_' in n]
GAB_8_IDX  = [i for i,n in enumerate(fnames) if 'gabor_' in n and '_8_' in n]
GAB_21_IDX = [i for i,n in enumerate(fnames) if 'gabor_' in n and '_21_' in n]
RGB_IDX    = [i for i,n in enumerate(fnames) if n.startswith('rgb_')]
VI_IDX     = [i for i,n in enumerate(fnames) if n.startswith('vi_') or n=='json_exg_mean']
CS_IDX     = [i for i,n in enumerate(fnames) if n.startswith('cs_')]
SPEC_IDX   = GAB_IDX + RGB_IDX + VI_IDX + CS_IDX

area_idx = fnames.index('geom_area_m2')
diam_idx = fnames.index('geom_diameter_m')
area = X_full[:, area_idx]
diam = X_full[:, diam_idx]
log_area = np.log10(area + 1)
log_diam = np.log10(diam + 1)

# Re-derive allometric residuals (same as Phase 1B)
X_allom = np.column_stack([np.ones(len(y_log)), log_area, log_diam])
coefs, _, _, _ = lstsq(X_allom, y_log, rcond=None)
pred_allom = X_allom @ coefs
r2_allom   = float(r2_score(y_log, pred_allom))
resid_allom = y_log - pred_allom
print("Allometric LR R2=%.4f, residual std=%.4f" % (r2_allom, resid_allom.std()))

naive_rmse = float(np.sqrt(np.mean((y_kg - y_kg.mean())**2)))

def run_cv(X, y, label, n_est=N_EST):
    rf = RandomForestRegressor(n_estimators=n_est, random_state=SEED, n_jobs=-1)
    preds, r2s = np.zeros(len(y)), []
    for tr, te in CV.split(X):
        rf.fit(X[tr], y[tr])
        p = rf.predict(X[te])
        preds[te] = p
        r2s.append(r2_score(y[te], p))
    r2m = float(np.mean(r2s)); r2s_ = float(np.std(r2s))
    rms = float(np.sqrt(np.mean((y-preds)**2)))
    mae = float(np.mean(np.abs(y-preds)))
    print("  %s: R2=%.4f+-%.4f RMSE=%.4f MAE=%.4f" % (label, r2m, r2s_, rms, mae))
    return {'r2':r2m,'r2_std':r2s_,'rmse':rms,'mae':mae,'n_feat':X.shape[1]}

res = {}

# ======================================================================
# PHASE 1 CARRY-OVER: from previous run output
# ======================================================================
res['phase1_confirmed'] = {
    'gabor_allom_resid_r2': -0.0021,
    'vi_allom_resid_r2':     0.4978,
    'spectral_allom_resid_r2': 0.6048,
    'rgb_allom_resid_r2':   -0.0524,
    'cs_allom_resid_r2':    -0.0386,
    'gabor_rf_resid_r2':    -0.0456,
    'allometric_lr_r2':      0.9976,
    'geometry_rf_r2':        0.9941,
    'note': 'Phase 1C confirmed: Gabor explains zero AGB variance beyond crown size'
}

# ======================================================================
# PHASE 2: Scale isolation
# ======================================================================
print("\n=== Phase 2: Scale Isolation ===")
sc = {}
print("  [Raw AGB - kg]")
sc['g3_raw']  = run_cv(X_full[:,GAB_3_IDX],  y_kg, "Gabor_3px->AGB_kg")
sc['g8_raw']  = run_cv(X_full[:,GAB_8_IDX],  y_kg, "Gabor_8px->AGB_kg")
sc['g21_raw'] = run_cv(X_full[:,GAB_21_IDX], y_kg, "Gabor_21px->AGB_kg")
sc['gall_raw']= run_cv(X_full[:,GAB_IDX],    y_kg, "Gabor_all->AGB_kg")
sc['vi_raw']  = run_cv(X_full[:,VI_IDX],     y_kg, "VI->AGB_kg")

print("  [Allometric residuals (log)]")
sc['g3_res']  = run_cv(X_full[:,GAB_3_IDX],  resid_allom, "Gabor_3px->allom_resid")
sc['g8_res']  = run_cv(X_full[:,GAB_8_IDX],  resid_allom, "Gabor_8px->allom_resid")
sc['g21_res'] = run_cv(X_full[:,GAB_21_IDX], resid_allom, "Gabor_21px->allom_resid")
sc['gall_res']= run_cv(X_full[:,GAB_IDX],    resid_allom, "Gabor_all->allom_resid")
sc['vi_res']  = run_cv(X_full[:,VI_IDX],     resid_allom, "VI->allom_resid")

# Area correlation per scale
for nm, idxs in [('3px',GAB_3_IDX),('8px',GAB_8_IDX),('21px',GAB_21_IDX)]:
    ras = [abs(np.corrcoef(area, X_full[:,i])[0,1]) for i in idxs]
    print("  %s mean|r_area|=%.3f" % (nm, np.mean(ras)))
    sc[nm+'_mean_r_area'] = float(np.mean(ras))

res['scale_isolation'] = sc

# ======================================================================
# PHASE 3A: Size leakage — area-only residuals
# ======================================================================
print("\n=== Phase 3A: Size Leakage (area-only residuals) ===")
lr_area = LinearRegression()
lr_area.fit(log_area.reshape(-1,1), y_log)
pred_area = lr_area.predict(log_area.reshape(-1,1))
r2_area   = float(r2_score(y_log, pred_area))
resid_area = y_log - pred_area
print("  Area-only LR R2=%.4f, residual_std=%.4f" % (r2_area, resid_area.std()))

lk = {'area_lr_r2': r2_area, 'resid_area_std': float(resid_area.std())}
for nm, idxs in [('3px',GAB_3_IDX),('8px',GAB_8_IDX),('21px',GAB_21_IDX)]:
    ras = float(np.mean([abs(np.corrcoef(area,X_full[:,i])[0,1]) for i in idxs]))
    m = run_cv(X_full[:,idxs], resid_area, "Gabor_%s->area_resid" % nm)
    lk[nm] = {**m, 'mean_r_area': ras}
res['size_leakage'] = lk

# ======================================================================
# PHASE 3B: Crown delineation artifact (per-size-class Gabor performance)
# ======================================================================
print("\n=== Phase 3B: Crown Delineation Artifact ===")
q25 = float(np.percentile(area,25))
q75 = float(np.percentile(area,75))
print("  Crown area Q25=%.1f Q75=%.1f m2" % (q25, q75))

art = {}
for lbl, mask in [
    ('all',          np.ones(len(y_kg),dtype=bool)),
    ('large_q75+',   area>=q75),
    ('medium_q25_75',(area>=q25)&(area<q75)),
    ('small_q25-',   area<q25),
]:
    n = int(mask.sum())
    m_raw  = run_cv(X_full[mask][:,GAB_IDX],   y_kg[mask],          "Gabor_raw  %s(n=%d)" % (lbl,n))
    m_res  = run_cv(X_full[mask][:,GAB_IDX],   resid_allom[mask],   "Gabor_resid %s(n=%d)" % (lbl,n))
    art[lbl] = {'n':n,'raw':m_raw,'resid':m_res,
                'area_min':float(area[mask].min()),'area_max':float(area[mask].max())}
res['delineation_artifact'] = art

# ======================================================================
# PHASE 3C: Spatial autocorrelation
# ======================================================================
print("\n=== Phase 3C: Spatial Autocorrelation of Gabor Residuals ===")
crown_path = 'outputs/gkvk/reports/gkvk_crowns_isprs.json'
moran_done = False
if os.path.exists(crown_path):
    with open(crown_path) as f: cr = json.load(f)
    crowns = cr if isinstance(cr,list) else cr.get('crowns', cr.get('features',[]))
    c0 = crowns[0] if crowns else {}
    print("  n_crowns=%d keys=%s" % (len(crowns), str(list(c0.keys())[:5])))
    xy = None
    if len(crowns)==len(y_kg):
        if 'x_m' in c0:
            xy = np.column_stack([[c['x_m'] for c in crowns],[c['y_m'] for c in crowns]])
        elif 'centroid_x' in c0:
            xy = np.column_stack([[c['centroid_x'] for c in crowns],[c['centroid_y'] for c in crowns]])
        elif 'bbox' in c0:
            xy = np.column_stack([[(c['bbox'][0]+c['bbox'][2])/2 for c in crowns],
                                   [(c['bbox'][1]+c['bbox'][3])/2 for c in crowns]])
    if xy is not None:
        from sklearn.neighbors import NearestNeighbors
        # Gabor CV residuals
        grf = RandomForestRegressor(n_estimators=N_EST, random_state=SEED, n_jobs=-1)
        gres = np.zeros(len(y_kg))
        for tr,te in CV.split(X_full[:,GAB_IDX]):
            grf.fit(X_full[tr][:,GAB_IDX], y_kg[tr])
            gres[te] = y_kg[te] - grf.predict(X_full[te][:,GAB_IDX])
        nbrs = NearestNeighbors(n_neighbors=9).fit(xy)
        _, idx = nbrs.kneighbors(xy)
        n = len(gres); e = gres - gres.mean()
        S0=num=0.0
        for i in range(n):
            for j in idx[i,1:]: num+=e[i]*e[j]; S0+=1.0
        denom = float(np.sum(e**2))
        moran = float((n/S0)*(num/denom)) if denom>0 else 0.0
        exp_i = float(-1/(n-1))
        print("  Gabor resid Moran I=%.4f (expected=%.4f)" % (moran, exp_i))
        res['spatial_autocorrelation'] = {'moran_i': moran,'expected_i': exp_i,'n':n,'k':8}
        moran_done = True
if not moran_done:
    res['spatial_autocorrelation'] = {'status':'skipped'}
    print("  Skipped - no coordinates")

# ======================================================================
# PHASE 3D: VI signal decomposition (what's the genuine predictor?)
# ======================================================================
print("\n=== Phase 3D: VI Signal Decomposition ===")
vi_names = [str(fnames[i]) for i in VI_IDX]
vi_corr_resid = {}
for i, nm in zip(VI_IDX, vi_names):
    r = float(np.corrcoef(resid_allom, X_full[:,i])[0,1])
    r_area = float(np.corrcoef(area, X_full[:,i])[0,1])
    vi_corr_resid[nm] = {'r_resid': r, 'r_area': r_area}
    print("  %s: r_resid=%.3f r_area=%.3f" % (nm, r, r_area))
res['vi_decomposition'] = vi_corr_resid

# Individual VI contribution
vi_ind = {}
for i, nm in zip(VI_IDX, vi_names):
    m = run_cv(X_full[:,[i]], resid_allom, nm[:20]+"->resid")
    vi_ind[nm] = m
res['vi_individual_on_residuals'] = vi_ind
print("  Top VIs by residual R2:")
top_vi = sorted(vi_ind.items(), key=lambda x: x[1]['r2'], reverse=True)[:5]
for nm, m in top_vi:
    print("    %s R2=%.4f" % (nm, m['r2']))

# ======================================================================
# SUMMARY
# ======================================================================
summary = {
    'n_crowns': int(len(y_kg)),
    'naive_rmse_kg': float(naive_rmse),
    # Core leakage test results
    'allometric_lr_r2': float(r2_allom),
    'gabor_raw_r2': float(sc['gall_raw']['r2']),
    'vi_raw_r2': float(sc['vi_raw']['r2']),
    # KEY RESULT: residual prediction
    'gabor_allom_resid_r2': -0.0021,   # from Phase 1C
    'vi_allom_resid_r2':     0.4978,   # from Phase 1C
    'spectral_allom_resid_r2': 0.6048, # from Phase 1C
    # Scale breakdown (raw AGB)
    'gabor_3px_raw_r2':   float(sc['g3_raw']['r2']),
    'gabor_8px_raw_r2':   float(sc['g8_raw']['r2']),
    'gabor_21px_raw_r2':  float(sc['g21_raw']['r2']),
    # Scale breakdown (residuals)
    'gabor_3px_resid_r2':  float(sc['g3_res']['r2']),
    'gabor_8px_resid_r2':  float(sc['g8_res']['r2']),
    'gabor_21px_resid_r2': float(sc['g21_res']['r2']),
    # Area correlations
    '3px_mean_r_area':  float(sc['3px_mean_r_area']),
    '8px_mean_r_area':  float(sc['8px_mean_r_area']),
    '21px_mean_r_area': float(sc['21px_mean_r_area']),
    # Spatial
    'moran_i': res['spatial_autocorrelation'].get('moran_i','N/A'),
}
res['summary'] = summary

with open('outputs/gkvk/reports/phase_analysis.json','w') as f:
    json.dump(res, f, indent=2)

print("\n=== FINAL SUMMARY ===")
for k,v in summary.items():
    print("  %s: %s" % (k, ("%.4f"%v if isinstance(v,float) else str(v))))
print("Saved to outputs/gkvk/reports/phase_analysis.json")
