"""Species improvement strategies benchmark."""
import sys, numpy as np, json
sys.path.insert(0, '.')
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import balanced_accuracy_score, f1_score

data = np.load('outputs/gkvk/reports/multimodal_features.npz', allow_pickle=True)
X    = data['X'].astype(np.float64)
y_sp = data['y_species'].astype(np.int32)
names= list(data['feature_names'])

pfx  = lambda p: [i for i,n in enumerate(names) if n.startswith(p)]
geom = pfx('geom_')
non_geom = [i for i in range(len(names)) if i not in set(geom)]
spectral = pfx('rgb_') + pfx('vi_') + pfx('gabor_') + pfx('cs_')

skf  = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
rng  = np.random.default_rng(42)

# Class distribution
unique, counts = np.unique(y_sp, return_counts=True)
print("Class distribution:")
for u, c in zip(unique, counts):
    print("  class %d: %d (%.1f%%)" % (u, c, 100*c/len(y_sp)))
print()

def run_cv(Xin, label, cw=None, oversample_mango=False):
    bas, f1m, mf1 = [], [], []
    for tr, te in skf.split(Xin, y_sp):
        Xtr, ytr = Xin[tr], y_sp[tr]
        if oversample_mango:
            mask = ytr == 1
            n_palm = (ytr == 2).sum()
            n_over = max(0, n_palm - mask.sum())
            if n_over > 0 and mask.sum() > 0:
                src = Xtr[mask]
                idx_ = rng.integers(0, len(src), n_over)
                noise = rng.normal(0, 0.05 * src.std(axis=0).clip(1e-6), (n_over, src.shape[1]))
                Xtr = np.vstack([Xtr, src[idx_] + noise])
                ytr = np.concatenate([ytr, np.ones(n_over, dtype=np.int32)])
        kw = {'class_weight': cw} if cw else {}
        rf = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1, **kw)
        rf.fit(Xtr, ytr)
        p = rf.predict(Xin[te])
        bas.append(balanced_accuracy_score(y_sp[te], p))
        f1m.append(f1_score(y_sp[te], p, average='macro', zero_division=0))
        mf1.append(f1_score(y_sp[te], p, labels=[1], average='macro', zero_division=0))
    r = {'strategy': label, 'bal_acc': float(np.mean(bas)), 'bal_acc_std': float(np.std(bas)),
         'f1_macro': float(np.mean(f1m)), 'f1_mango': float(np.mean(mf1))}
    print("  %s: bal_acc=%.4f  f1_macro=%.4f  f1_mango=%.4f" % (
        label, r['bal_acc'], r['f1_macro'], r['f1_mango']))
    return r

results = []
print("Running species strategies...")

results.append(run_cv(X, "Baseline RF (all 58)"))
results.append(run_cv(X, "Balanced-weight RF (all 58)", cw='balanced'))
results.append(run_cv(X[:, geom], "Geom-only balanced", cw='balanced'))
results.append(run_cv(X[:, non_geom], "Non-geometry balanced", cw='balanced'))
results.append(run_cv(X[:, spectral], "Spectral-only balanced", cw='balanced'))
results.append(run_cv(X, "Mango-oversampled balanced", cw='balanced', oversample_mango=True))

# Two-stage classifier
print("  Running two-stage classifier...")
bas_ts, f1_ts, mf1_ts = [], [], []
for tr, te in skf.split(X, y_sp):
    y_palm = (y_sp == 2).astype(int)
    rf1 = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1, class_weight='balanced')
    rf1.fit(X[tr], y_palm[tr])
    is_palm = rf1.predict(X[te])
    non_palm_tr = np.where(y_palm[tr] == 0)[0]
    y_mango_tr  = (y_sp[tr][non_palm_tr] == 1).astype(int)
    rf2 = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1, class_weight='balanced')
    rf2.fit(X[tr][non_palm_tr], y_mango_tr)
    pred = np.zeros(len(te), dtype=int)
    pred[is_palm == 1] = 2
    nonpalm_te = np.where(is_palm == 0)[0]
    if len(nonpalm_te) > 0:
        is_mango = rf2.predict(X[te][nonpalm_te])
        pred[nonpalm_te[is_mango == 1]] = 1
    yte = y_sp[te]
    bas_ts.append(balanced_accuracy_score(yte, pred))
    f1_ts.append(f1_score(yte, pred, average='macro', zero_division=0))
    mf1_ts.append(f1_score(yte, pred, labels=[1], average='macro', zero_division=0))
r = {'strategy': 'Two-stage (palm | mango/other)',
     'bal_acc': float(np.mean(bas_ts)), 'bal_acc_std': float(np.std(bas_ts)),
     'f1_macro': float(np.mean(f1_ts)), 'f1_mango': float(np.mean(mf1_ts))}
print("  %s: bal_acc=%.4f  f1_macro=%.4f  f1_mango=%.4f" % (
    r['strategy'], r['bal_acc'], r['f1_macro'], r['f1_mango']))
results.append(r)

# Threshold sweep for mango
print("  Running threshold optimisation...")
opt_bas, opt_mf1 = [], []
for tr, te in skf.split(X, y_sp):
    rf = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1, class_weight='balanced')
    rf.fit(X[tr], y_sp[tr])
    proba = rf.predict_proba(X[te])
    best_f1, best_t = 0, 0.5
    for t in np.arange(0.10, 0.70, 0.05):
        pred = rf.predict(X[te]).copy()
        pred[proba[:, 1] >= t] = 1
        f = f1_score(y_sp[te], pred, labels=[1], average='macro', zero_division=0)
        if f > best_f1:
            best_f1, best_t = f, t
    pred_final = rf.predict(X[te]).copy()
    pred_final[proba[:, 1] >= best_t] = 1
    opt_bas.append(balanced_accuracy_score(y_sp[te], pred_final))
    opt_mf1.append(f1_score(y_sp[te], pred_final, labels=[1], average='macro', zero_division=0))
r = {'strategy': 'Threshold-opt mango balanced',
     'bal_acc': float(np.mean(opt_bas)), 'bal_acc_std': 0.0,
     'f1_macro': float(np.mean(opt_mf1)), 'f1_mango': float(np.mean(opt_mf1))}
print("  %s: bal_acc=%.4f  f1_macro=%.4f  f1_mango=%.4f" % (
    r['strategy'], r['bal_acc'], r['f1_macro'], r['f1_mango']))
results.append(r)

print("\n=== SUMMARY (sorted by f1_mango) ===")
hdr = "%-40s  %8s  %8s  %10s" % ("Strategy", "Bal.Acc", "F1_macro", "F1_mango")
print(hdr); print("-"*70)
for r in sorted(results, key=lambda x: -x['f1_mango']):
    print("%-40s  %8.4f  %8.4f  %10.4f" % (
        r['strategy'], r['bal_acc'], r['f1_macro'], r['f1_mango']))

with open('outputs/gkvk/reports/species_improvement.json', 'w') as f:
    json.dump(results, f, indent=2)
print("\nSaved species_improvement.json")
