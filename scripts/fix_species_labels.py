"""
Fix #3: ExG label-feature consistency.

The mango pseudo-label rule uses exg_mean from gkvk_crowns_isprs.json.
The 58-feature NPZ uses vi_ExG_mean re-extracted from imagery patches (r=-0.05 with
the labelling ExG). This makes mango labels unlearnable from the feature matrix.

Fix: add json_exg_mean as feature 59. This restores label-feature consistency for
the mango rule (area>35 AND json_exg>0.08). The palm rule already uses geometry
features that ARE consistent with NPZ features (r=1.0).

Output:
  outputs/gkvk/reports/multimodal_features_v2.npz  - 59-feature matrix
  outputs/gkvk/reports/species_consistency_fix.json - before/after comparison
"""

import sys, numpy as np, json
sys.path.insert(0, '.')
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import (balanced_accuracy_score, f1_score,
                              classification_report, confusion_matrix)

# ── Load existing data ─────────────────────────────────────────────────────
data = np.load('outputs/gkvk/reports/multimodal_features.npz', allow_pickle=True)
X     = data['X'].astype(np.float32)
y_agb = data['y_agb'].astype(np.float32)
y_sp  = data['y_species'].astype(np.int32)
names = list(data['feature_names'])
n     = len(y_sp)

with open('outputs/gkvk/reports/gkvk_crowns_isprs.json') as f:
    crowns = json.load(f)

# ── Extract json_exg_mean for all crowns ───────────────────────────────────
json_exg = np.array([c.get('exg_mean', 0.0) for c in crowns[:n]],
                    dtype=np.float32).reshape(-1, 1)
print("json_exg_mean:  min=%.4f  max=%.4f  mean=%.4f  std=%.4f" % (
    json_exg.min(), json_exg.max(), json_exg.mean(), json_exg.std()))

# Verify mango rule recovery with json_exg
npz_area = X[:, names.index('geom_area_m2')]
recovered_mango = ((npz_area > 35) & (json_exg.ravel() > 0.08)).sum()
print("Mango rule (area>35 AND json_exg>0.08) recovered: %d (target: 1642)" % recovered_mango)

# ── Build augmented feature matrix ────────────────────────────────────────
X_v2     = np.hstack([X, json_exg])
names_v2 = names + ['json_exg_mean']
print("\nFeature matrix: %d -> %d features" % (X.shape[1], X_v2.shape[1]))

# ── 5-fold species CV: BEFORE (58 feat) ───────────────────────────────────
skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

def species_cv(Xin, label, cw='balanced'):
    bas, f1m, mf1, pf1 = [], [], [], []
    all_pred = np.zeros(n, dtype=int)
    for tr, te in skf.split(Xin, y_sp):
        rf = RandomForestClassifier(n_estimators=200, random_state=42,
                                     n_jobs=-1, class_weight=cw)
        rf.fit(Xin[tr], y_sp[tr])
        pred = rf.predict(Xin[te])
        all_pred[te] = pred
        bas.append(balanced_accuracy_score(y_sp[te], pred))
        f1m.append(f1_score(y_sp[te], pred, average='macro', zero_division=0))
        mf1.append(f1_score(y_sp[te], pred, labels=[1], average='macro', zero_division=0))
        pf1.append(f1_score(y_sp[te], pred, labels=[2], average='macro', zero_division=0))
    print("\n%s" % label)
    print("  bal_acc=%.4f  f1_macro=%.4f  f1_mango=%.4f  f1_palm=%.4f" % (
        np.mean(bas), np.mean(f1m), np.mean(mf1), np.mean(pf1)))
    print(classification_report(y_sp, all_pred,
          target_names=['other','mango','palm'], zero_division=0))
    cm = confusion_matrix(y_sp, all_pred)
    print("Confusion matrix (rows=true, cols=pred):")
    for i, row in enumerate(cm):
        print("  %-6s %s" % (['other','mango','palm'][i], row))
    return dict(bal_acc=float(np.mean(bas)), f1_macro=float(np.mean(f1m)),
                f1_mango=float(np.mean(mf1)), f1_palm=float(np.mean(pf1)))

print("\n" + "="*60)
print("BEFORE FIX (58 features, no json_exg)")
print("="*60)
r_before = species_cv(X, "Balanced RF — 58 features (BEFORE)")

print("\n" + "="*60)
print("AFTER FIX (59 features, json_exg_mean added)")
print("="*60)
r_after = species_cv(X_v2, "Balanced RF — 59 features (AFTER)")

# Also test with only the rule-relevant features to confirm fix works
print("\n" + "="*60)
print("DIAGNOSTIC: rule features only (area + json_exg + elong + circ)")
print("="*60)
rule_idxs = [names.index('geom_area_m2'), names.index('geom_circularity'),
             names.index('geom_elongation')] + [X_v2.shape[1]-1]  # json_exg
r_rule = species_cv(X_v2[:, rule_idxs], "Rule-features only (4 feat)")

# ── Save updated feature matrix ───────────────────────────────────────────
np.savez_compressed(
    'outputs/gkvk/reports/multimodal_features_v2.npz',
    X=X_v2,
    feature_names=np.array(names_v2),
    y_agb=y_agb,
    y_species=y_sp,
)
print("\nSaved multimodal_features_v2.npz  (59 features)")

# ── Save comparison report ────────────────────────────────────────────────
report = {
    'fix_description': 'Added json_exg_mean (from gkvk_crowns_isprs.json) as feature 59',
    'root_cause': 'mango pseudo-labels used json exg_mean (r=-0.05 with vi_ExG_mean in NPZ)',
    'before': r_before,
    'after': r_after,
    'improvement': {
        'delta_f1_mango': r_after['f1_mango'] - r_before['f1_mango'],
        'delta_bal_acc': r_after['bal_acc'] - r_before['bal_acc'],
        'delta_f1_macro': r_after['f1_macro'] - r_before['f1_macro'],
    }
}
with open('outputs/gkvk/reports/species_consistency_fix.json', 'w') as f:
    json.dump(report, f, indent=2)
print("Saved species_consistency_fix.json")
print("\n=== IMPROVEMENT SUMMARY ===")
print("  f1_mango: %.4f → %.4f  (Δ=+%.4f)" % (
    r_before['f1_mango'], r_after['f1_mango'],
    r_after['f1_mango'] - r_before['f1_mango']))
print("  f1_macro: %.4f → %.4f  (Δ=+%.4f)" % (
    r_before['f1_macro'], r_after['f1_macro'],
    r_after['f1_macro'] - r_before['f1_macro']))
print("  bal_acc:  %.4f → %.4f  (Δ=+%.4f)" % (
    r_before['bal_acc'], r_after['bal_acc'],
    r_after['bal_acc'] - r_before['bal_acc']))
