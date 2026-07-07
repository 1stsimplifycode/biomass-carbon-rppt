import sys, numpy as np, json
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import balanced_accuracy_score, f1_score
from sklearn.utils.class_weight import compute_class_weight
sys.path.insert(0, '.')

data = np.load('outputs/gkvk/reports/multimodal_features.npz', allow_pickle=True)
X = data['X'].astype(np.float32)
y_sp = data['y_species'].astype(int)
names = list(data['feature_names'])

sp_names = {0: 'other', 1: 'mango', 2: 'palm'}
unique, counts = np.unique(y_sp, return_counts=True)
print("Class distribution:", {sp_names[k]: int(v) for k, v in zip(unique, counts)})
imbalance = float(counts.max() / counts.min())
print(f"Imbalance ratio: {imbalance:.1f}x\n")

geom_idx  = [i for i, n in enumerate(names) if n.startswith('geom_')]
rgb_idx   = [i for i, n in enumerate(names) if n.startswith('rgb_')]
vi_idx    = [i for i, n in enumerate(names) if n.startswith('vi_')]
cs_idx    = [i for i, n in enumerate(names) if n.startswith('cs_')]
gabor_idx = [i for i, n in enumerate(names) if n.startswith('gabor_')]
topo_idx  = [i for i, n in enumerate(names) if n.startswith('topo_')]
no_geom   = rgb_idx + vi_idx + cs_idx + gabor_idx + topo_idx
all_idx   = list(range(len(names)))

area_idx = names.index('geom_area_m2')

# Pseudo-label audit
exg_idx = names.index('vi_ExG') if 'vi_ExG' in names else None
pseudo_audit = {}
if exg_idx is not None:
    area_vals = X[:, area_idx]
    exg_vals  = X[:, exg_idx]
    rule_match = (area_vals > 35) & (exg_vals > 0.08)
    n_labeled_mango = int((y_sp == 1).sum())
    n_rule_match = int(rule_match.sum())
    n_small_mango = int(((y_sp == 1) & (area_vals <= 35)).sum())
    pseudo_audit = {
        'mango_rule_matches': n_rule_match,
        'labeled_mango': n_labeled_mango,
        'mango_area_lt35': n_small_mango,
        'pct_small_mango': round(100 * n_small_mango / n_labeled_mango, 1),
        'area_gt35_alone': int((area_vals > 35).sum()),
        'exg_gt008_alone': int((exg_vals > 0.08).sum()),
    }
    print("=== PSEUDO-LABEL AUDIT ===")
    for k, v in pseudo_audit.items():
        print(f"  {k}: {v}")
    print()

    mango_mask = y_sp == 1
    palm_mask  = y_sp == 2
    other_mask = y_sp == 0
    print("=== FEATURE DISTRIBUTIONS PER SPECIES ===")
    for feat_nm in ['geom_area_m2', 'geom_diameter_m', 'geom_circularity',
                    'geom_elongation', 'vi_ExG', 'vi_GLI']:
        if feat_nm not in names:
            continue
        fi = names.index(feat_nm)
        print(f"  {feat_nm:<30}  mango={X[mango_mask,fi].mean():.3f}+/-{X[mango_mask,fi].std():.3f}"
              f"  palm={X[palm_mask,fi].mean():.3f}+/-{X[palm_mask,fi].std():.3f}"
              f"  other={X[other_mask,fi].mean():.3f}+/-{X[other_mask,fi].std():.3f}")
    print()

class_weights = compute_class_weight('balanced', classes=np.array([0, 1, 2]), y=y_sp)
cw_dict = {0: float(class_weights[0]), 1: float(class_weights[1]), 2: float(class_weights[2])}
print(f"Class weights (balanced): other={cw_dict[0]:.2f}  mango={cw_dict[1]:.2f}  palm={cw_dict[2]:.2f}\n")

skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

def eval_clf(clf, feat_idx, label):
    Xf = X[:, feat_idx]
    yp = cross_val_predict(clf, Xf, y_sp, cv=skf, n_jobs=-1)
    ba = balanced_accuracy_score(y_sp, yp)
    f1m = f1_score(y_sp, yp, average='macro')
    f1c = f1_score(y_sp, yp, average=None)
    return {'label': label, 'balanced_acc': round(ba, 4),
            'f1_macro': round(f1m, 4), 'f1_other': round(float(f1c[0]), 4),
            'f1_mango': round(float(f1c[1]), 4), 'f1_palm': round(float(f1c[2]), 4)}

print("=== SPECIES CLASSIFICATION BENCHMARK ===")
header = f"{'Config':<45} {'BalAcc':>8} {'F1mac':>7} {'F1_oth':>8} {'F1_mng':>8} {'F1_plm':>8}"
print(header)
print("-" * 90)

configs_clf = [
    ("RF uniform, all features",
     RandomForestClassifier(200, random_state=42, n_jobs=-1), all_idx),
    ("RF uniform, geom only",
     RandomForestClassifier(200, random_state=42, n_jobs=-1), geom_idx),
    ("RF balanced-weight, all features",
     RandomForestClassifier(200, random_state=42, n_jobs=-1, class_weight='balanced'), all_idx),
    ("RF balanced-weight, no geom",
     RandomForestClassifier(200, random_state=42, n_jobs=-1, class_weight='balanced'), no_geom),
    ("RF balanced-weight, geom only",
     RandomForestClassifier(200, random_state=42, n_jobs=-1, class_weight='balanced'), geom_idx),
    ("RF balanced-weight, gabor only",
     RandomForestClassifier(200, random_state=42, n_jobs=-1, class_weight='balanced'), gabor_idx),
    ("RF balanced-weight, VI only",
     RandomForestClassifier(200, random_state=42, n_jobs=-1, class_weight='balanced'), vi_idx),
    ("RF balanced-weight, VI+Gabor+RGB",
     RandomForestClassifier(200, random_state=42, n_jobs=-1, class_weight='balanced'),
     rgb_idx + vi_idx + gabor_idx),
    ("GBT balanced-weight, all features",
     GradientBoostingClassifier(n_estimators=100, random_state=42), all_idx),
]

results = []
for label, clf, feat_idx in configs_clf:
    r = eval_clf(clf, feat_idx, label)
    results.append(r)
    print(f"  {r['label']:<43} {r['balanced_acc']:>8.4f} {r['f1_macro']:>7.4f} "
          f"{r['f1_other']:>8.4f} {r['f1_mango']:>8.4f} {r['f1_palm']:>8.4f}")

print()

# Hard example analysis
print("=== MANGO FAILURE DEEP-DIVE ===")
rf_bal = RandomForestClassifier(200, random_state=42, n_jobs=-1, class_weight='balanced')
yp_all = cross_val_predict(rf_bal, X, y_sp, cv=skf, n_jobs=-1)

mango_true = y_sp == 1
tp = int(((y_sp == 1) & (yp_all == 1)).sum())
fn = int(((y_sp == 1) & (yp_all != 1)).sum())
fp = int(((y_sp != 1) & (yp_all == 1)).sum())
fn_other = int(((y_sp == 1) & (yp_all == 0)).sum())
fn_palm  = int(((y_sp == 1) & (yp_all == 2)).sum())
total_mango = int((y_sp == 1).sum())

print(f"  True mango:            {total_mango}")
print(f"  Correctly found (TP):  {tp}  ({100*tp/total_mango:.1f}%)")
print(f"  Missed (FN):           {fn}  ({100*fn/total_mango:.1f}%)")
print(f"    -> labeled as other: {fn_other}")
print(f"    -> labeled as palm:  {fn_palm}")
print(f"  False positives (FP):  {fp}")
print()

# feature distribution: missed vs found
missed_mask = (y_sp == 1) & (yp_all != 1)
found_mask  = (y_sp == 1) & (yp_all == 1)
print("  Feature stats: MISSED vs FOUND mangos (RF balanced, all features)")
for feat_nm in ['geom_area_m2', 'geom_circularity', 'geom_elongation',
                'vi_ExG', 'gabor_Gabor_0_3_mean']:
    if feat_nm not in names:
        continue
    fi = names.index(feat_nm)
    print(f"    {feat_nm:<30} missed={X[missed_mask, fi].mean():.3f}  found={X[found_mask, fi].mean():.3f}")
print()

# Crown-area threshold sensitivity: what if we relax mango rule?
if exg_idx is not None:
    print("  Pseudo-label rule sensitivity:")
    area_vals = X[:, area_idx]
    exg_vals  = X[:, exg_idx]
    for area_th in [15, 20, 25, 30, 35, 40]:
        n = int(((area_vals > area_th) & (exg_vals > 0.05)).sum())
        print(f"    area>{area_th}m2 AND ExG>0.05 -> {n} crowns labeled mango")
    print()

output = {
    'class_distribution': {sp_names[k]: int(v) for k, v in zip(unique, counts)},
    'imbalance_ratio': round(imbalance, 2),
    'class_weights': {sp_names[k]: round(v, 3) for k, v in cw_dict.items()},
    'pseudo_label_audit': pseudo_audit,
    'benchmark': results,
    'mango_tp': tp, 'mango_fn': fn, 'mango_fp': fp,
    'mango_fn_as_other': fn_other, 'mango_fn_as_palm': fn_palm,
}
with open('outputs/gkvk/reports/species_failure_analysis.json', 'w') as f:
    json.dump(output, f, indent=2)
print("Saved: outputs/gkvk/reports/species_failure_analysis.json")
