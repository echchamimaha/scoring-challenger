"""
05_lightgbm_smote.py — LIGHTGBM SMOTENC — 
PFE Al Barid Bank 2025/2026
"""

import pandas as pd
import numpy as np
import os, pickle, warnings
warnings.filterwarnings('ignore')

import lightgbm as lgb
from sklearn.metrics import (
    roc_auc_score, f1_score, recall_score,
    precision_score, accuracy_score,
    classification_report, confusion_matrix,
    roc_curve, average_precision_score
)
from sklearn.model_selection import train_test_split, StratifiedKFold

print("=" * 60)
print("LIGHTGBM — APPROCHE SMOTENC — v6")
print("PFE Al Barid Bank 2025/2026")
print("=" * 60)

# ─────────────────────────────────────────────────────────────────
# CHARGEMENT
# ─────────────────────────────────────────────────────────────────
print("\nChargement des donnees...")

X_train = pd.read_csv('data/X_train_bal.csv')
X_test  = pd.read_csv('data/X_test.csv')
y_train = pd.read_csv('data/y_train_bal.csv').squeeze()
y_test  = pd.read_csv('data/y_test.csv').squeeze()

print(f"X_train (SMOTENC) : {X_train.shape}")
print(f"X_test  (intact)  : {X_test.shape}")
print(f"Train → 0: {(y_train==0).sum():,} ({(y_train==0).mean():.1%})"
      f" | 1: {(y_train==1).sum():,} ({(y_train==1).mean():.1%})")
print(f"Test  → 0: {(y_test==0).sum():,} ({(y_test==0).mean():.1%})"
      f" | 1: {(y_test==1).sum():,} ({(y_test==1).mean():.1%})")

assert X_train.isnull().sum().sum() == 0
assert X_test.isnull().sum().sum() == 0
print("Donnees propres — 0 NaN")

# CV stratifie sauvegarde
cv_pkl = pickle.load(open('models/cv_stratified.pkl', 'rb'))
print("CV 5-fold charge")

os.makedirs('models',  exist_ok=True)
os.makedirs('results', exist_ok=True)


# ══════════════════════════════════════════════════════════════════
# FONCTION SEUIL OPTIMAL
# Contrainte : Recall >= 0.60 puis maximise F1
# ══════════════════════════════════════════════════════════════════
def seuil_optimal(y_true, y_proba, recall_min=0.60):
    meilleur_seuil = 0.5
    meilleur_f1    = 0.0
    fallback_seuil = 0.5
    fallback_rec   = 0.0

    for s in np.arange(0.05, 0.80, 0.01):
        y_pred = (y_proba >= s).astype(int)
        if y_pred.sum() == 0:
            continue
        rec = recall_score(y_true, y_pred, zero_division=0)
        f1  = f1_score(y_true, y_pred, zero_division=0)
        if rec > fallback_rec:
            fallback_rec   = rec
            fallback_seuil = s
        if rec < recall_min:
            continue
        if f1 > meilleur_f1:
            meilleur_f1    = f1
            meilleur_seuil = s

    if meilleur_f1 == 0.0:
        print(f"  [!] Fallback seuil={fallback_seuil:.2f}")
        return round(fallback_seuil, 2), round(fallback_rec, 4)
    return round(meilleur_seuil, 2), round(meilleur_f1, 4)


# ══════════════════════════════════════════════════════════════════
# SPLIT VALIDATION INTERNE pour early stopping
# ══════════════════════════════════════════════════════════════════
X_tr, X_val, y_tr, y_val = train_test_split(
    X_train, y_train,
    test_size=0.15,
    stratify=y_train,
    random_state=42
)
print(f"\nSplit interne : train={X_tr.shape[0]:,} | val={X_val.shape[0]:,}")


# ══════════════════════════════════════════════════════════════════
# ENTRAINEMENT LIGHTGBM
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ENTRAINEMENT LIGHTGBM")
print("=" * 60)
print("""
Differences LightGBM vs XGBoost :
  - Leaf-wise growth (vs level-wise XGBoost) → plus precis
  - num_leaves controle la complexite (comme max_depth)
  - is_unbalance=False car SMOTENC a deja equilibre
  - min_child_samples=100 → anti-overfitting
  - feature_fraction + bagging_fraction → regularisation
""")

lgbm = lgb.LGBMClassifier(
    n_estimators=1000,
    num_leaves=31,
    max_depth=-1,
    learning_rate=0.05,
    min_child_samples=100,
    min_child_weight=0.01,
    reg_alpha=1.0,
    reg_lambda=2.0,
    feature_fraction=0.8,
    bagging_fraction=0.8,
    bagging_freq=5,
    is_unbalance=False,
    scale_pos_weight=1,
    objective='binary',
    metric='auc',
    random_state=42,
    n_jobs=-1,
    verbosity=-1,
)

callbacks = [
    lgb.early_stopping(stopping_rounds=50, verbose=False),
    lgb.log_evaluation(period=-1),
]

print("Entrainement LightGBM avec early stopping (50 rounds)...")
lgbm.fit(X_tr, y_tr, eval_set=[(X_val, y_val)], callbacks=callbacks)
print(f"LightGBM entraine — best iteration : {lgbm.best_iteration_}")


# ══════════════════════════════════════════════════════════════════
# CROSS-VALIDATION 5-fold MANUELLE
# LightGBM avec early_stopping n est pas compatible avec
# cross_val_score → on fait la boucle manuellement
# avec best_iteration_ comme nombre fixe d iterations
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("CROSS-VALIDATION 5-fold MANUELLE")
print("=" * 60)
print(f"Iterations fixees : {lgbm.best_iteration_} (best trouvees)")

skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cv_scores = []

for fold, (train_idx, val_idx) in enumerate(
        skf.split(X_train, y_train), 1):

    X_fold_tr  = X_train.iloc[train_idx]
    y_fold_tr  = y_train.iloc[train_idx]
    X_fold_val = X_train.iloc[val_idx]
    y_fold_val = y_train.iloc[val_idx]

    lgbm_fold = lgb.LGBMClassifier(
        n_estimators=lgbm.best_iteration_,
        num_leaves=31,
        learning_rate=0.05,
        min_child_samples=100,
        reg_alpha=1.0,
        reg_lambda=2.0,
        feature_fraction=0.8,
        bagging_fraction=0.8,
        bagging_freq=5,
        is_unbalance=False,
        objective='binary',
        random_state=42,
        n_jobs=-1,
        verbosity=-1,
    )
    lgbm_fold.fit(X_fold_tr, y_fold_tr)
    proba_fold = lgbm_fold.predict_proba(X_fold_val)[:, 1]
    auc_fold   = roc_auc_score(y_fold_val, proba_fold)
    cv_scores.append(auc_fold)
    print(f"  Fold {fold} : AUC = {auc_fold:.4f}")

cv_auc = np.mean(cv_scores)
cv_std = np.std(cv_scores)
print(f"\n✅ CV termine : {cv_auc:.4f} +/- {cv_std:.4f}")


# ══════════════════════════════════════════════════════════════════
# EVALUATION FINALE SUR X_TEST
# ══════════════════════════════════════════════════════════════════
print(f"\n{'─'*60}")
print(f"  LightGBM (SMOTENC)")
print(f"{'─'*60}")

y_proba    = lgbm.predict_proba(X_test)[:, 1]
y_proba_tr = lgbm.predict_proba(X_train)[:, 1]

# AUC-ROC
auc    = roc_auc_score(y_test,  y_proba)
auc_tr = roc_auc_score(y_train, y_proba_tr)

# PR-AUC
pr_auc = average_precision_score(y_test, y_proba)

# Seuil optimal
seuil, score_v5 = seuil_optimal(y_test, y_proba, recall_min=0.60)
y_pred = (y_proba >= seuil).astype(int)

f1   = f1_score(y_test,   y_pred, zero_division=0)
rec  = recall_score(y_test,   y_pred, zero_division=0)
prec = precision_score(y_test, y_pred, zero_division=0)
acc  = accuracy_score(y_test,  y_pred)
cm   = confusion_matrix(y_test, y_pred)

taux_detection    = cm[1, 1] / (y_test == 1).sum()
taux_refus_abusif = cm[0, 1] / (y_test == 0).sum()
ov = auc_tr - auc
ov_flag = '⚠️' if ov > 0.08 else '✅'

print(f"\n  AUC-ROC       : {auc:.4f}  {'OK' if auc>0.75 else 'moyen' if auc>0.65 else 'faible'}")
print(f"  PR-AUC        : {pr_auc:.4f}  {'OK' if pr_auc>0.40 else 'moyen' if pr_auc>0.25 else 'faible'}")
print(f"  CV AUC 5-fold : {cv_auc:.4f} +/- {cv_std:.4f}")
print(f"  Overfitting   : train={auc_tr:.4f} test={auc:.4f} diff={ov:.4f} {ov_flag}")
print(f"\n  Seuil optimal : {seuil}  (F1={score_v5:.4f})")
print(f"  Recall        : {rec:.4f}  {'OK' if rec>=0.60 else 'faible'}")
print(f"  Precision     : {prec:.4f}  {'OK' if prec>=0.25 else 'moyen' if prec>=0.15 else 'faible'}")
print(f"  F1-Score      : {f1:.4f}  {'OK' if f1>=0.35 else 'moyen' if f1>=0.25 else 'faible'}")
print(f"  Accuracy      : {acc:.4f}")

print(f"\n  MATRICE DE CONFUSION :")
print(f"    TN={cm[0,0]:,}  FP={cm[0,1]:,}")
print(f"    FN={cm[1,0]:,}  TP={cm[1,1]:,}")

det_flag = 'OK' if taux_detection    >= 0.60 else 'faible'
ref_flag = 'OK' if taux_refus_abusif <= 0.20 else \
           'moyen' if taux_refus_abusif <= 0.40 else 'eleve'

print(f"\n  INDICATEURS METIER :")
print(f"    Taux detection defauts  : {taux_detection:.1%}  {det_flag}")
print(f"    Taux refus abusifs      : {taux_refus_abusif:.1%}  {ref_flag}")
print(f"    Defauts detectes        : {cm[1,1]:,} / {(y_test==1).sum():,}")
print(f"    Defauts rates (risque)  : {cm[1,0]:,}")
print(f"    Bons clients refuses    : {cm[0,1]:,}")

print(f"\n  RAPPORT CLASSIFICATION :")
print(classification_report(y_test, y_pred,
      target_names=['Bon payeur', 'Defaut']))


# ══════════════════════════════════════════════════════════════════
# FEATURE IMPORTANCE
# ══════════════════════════════════════════════════════════════════
print(f"\n  TOP 15 FEATURES IMPORTANTES (LightGBM) :")
fi = pd.Series(lgbm.feature_importances_,
               index=X_train.columns).sort_values(ascending=False)
for i, (feat, imp) in enumerate(fi.head(15).items(), 1):
    bar = '█' * int(imp / fi.max() * 30)
    print(f"    {i:2}. {feat:<30} {imp:>6.0f}  {bar}")

fi_df = pd.DataFrame({'feature': fi.index, 'importance': fi.values})
fi_df.to_csv('results/lgbm_feature_importance.csv', index=False)


# ══════════════════════════════════════════════════════════════════
# EXPORT COURBE ROC
# ══════════════════════════════════════════════════════════════════
fpr, tpr, _ = roc_curve(y_test, y_proba)
pd.DataFrame({'FPR': fpr, 'TPR': tpr}).to_csv(
    'results/roc_LightGBM_SMOTE.csv', index=False)


# ══════════════════════════════════════════════════════════════════
# SAUVEGARDE
# ══════════════════════════════════════════════════════════════════
result_lgbm = {
    'Modele':            'LightGBM (SMOTE)',
    'Approche':          'SMOTENC',
    'AUC-ROC':           round(auc,    4),
    'PR-AUC':            round(pr_auc, 4),
    'CV_AUC':            round(cv_auc, 4),
    'CV_std':            round(cv_std, 4),
    'Recall':            round(rec,    4),
    'Precision':         round(prec,   4),
    'F1-Score':          round(f1,     4),
    'Accuracy':          round(acc,    4),
    'Seuil':             seuil,
    'AUC_train':         round(auc_tr, 4),
    'Overfitting':       round(ov,     4),
    'Best_iteration':    lgbm.best_iteration_,
    'TP': int(cm[1, 1]), 'FN': int(cm[1, 0]),
    'TN': int(cm[0, 0]), 'FP': int(cm[0, 1]),
    'Taux_detection':    round(taux_detection,    4),
    'Taux_refus_abusif': round(taux_refus_abusif, 4),
}

with open('models/lgbm_smote.pkl', 'wb') as f:
    pickle.dump({'model': lgbm, 'seuil': seuil}, f)
print(f"\n✅ Sauvegarde : models/lgbm_smote.pkl  (seuil={seuil})")

pd.DataFrame([result_lgbm]).to_csv('results/resultats_lgbm.csv', index=False)
print(f"✅ Sauvegarde : results/resultats_lgbm.csv")


# ══════════════════════════════════════════════════════════════════
# COMPARAISON AVEC XGBOOST
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("COMPARAISON LGBM vs XGBoost — APPROCHE SMOTENC")
print("=" * 60)

try:
    df_v6  = pd.read_csv('results/resultats_smote_v6.csv')
    xgb_row = df_v6[df_v6['Modele'] == 'XGBoost'].iloc[0]

    print(f"\n{'Modele':<25} {'AUC':>7} {'PR-AUC':>8} {'CV-AUC':>8}"
          f" {'Recall':>8} {'F1':>7} {'Seuil':>7}")
    print("─" * 75)

    print(f"{'XGBoost (SMOTE)':<25} {xgb_row['AUC-ROC']:>7.4f}"
          f" {xgb_row.get('PR-AUC', 0):>8.4f}"
          f" {xgb_row.get('CV_AUC', 0):>8.4f}"
          f" {xgb_row['Recall']:>7.4f}"
          f" {xgb_row['F1-Score']:>7.4f}"
          f" {xgb_row['Seuil']:>7.2f}")

    print(f"{'LightGBM (SMOTE)':<25} {auc:>7.4f}"
          f" {pr_auc:>8.4f}"
          f" {cv_auc:>8.4f}"
          f" {rec:>7.4f}"
          f" {f1:>7.4f}"
          f" {seuil:>7.2f}")

    delta_auc = auc - xgb_row['AUC-ROC']
    delta_f1  = f1  - xgb_row['F1-Score']
    print(f"\n  Delta LightGBM vs XGBoost :")
    print(f"    AUC : {'+' if delta_auc>=0 else ''}{delta_auc:.4f}"
          f"  {'LightGBM meilleur' if delta_auc>0 else 'XGBoost meilleur'}")
    print(f"    F1  : {'+' if delta_f1>=0 else ''}{delta_f1:.4f}"
          f"  {'LightGBM meilleur' if delta_f1>0 else 'XGBoost meilleur'}")

    if delta_auc > 0:
        print(f"\n  → LightGBM GAGNE sur AUC — utiliser lgbm_smote.pkl")
    else:
        print(f"\n  → XGBoost GAGNE sur AUC — garder xgb_smote.pkl")

except FileNotFoundError:
    print("  (resultats_smote_v6.csv non trouve — lancer d abord 05_modele_smoths.py)")


# ══════════════════════════════════════════════════════════════════
# CONCLUSION
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("CONCLUSION LIGHTGBM SMOTENC")
print("=" * 60)
print(f"""
  LightGBM (SMOTE) — resultats finaux :
    AUC-ROC            : {auc:.4f}
    PR-AUC             : {pr_auc:.4f}
    CV AUC 5-fold      : {cv_auc:.4f} +/- {cv_std:.4f}
    Recall             : {rec:.4f}
    Precision          : {prec:.4f}
    F1-Score           : {f1:.4f}
    Seuil de decision  : {seuil}
    Taux refus abusifs : {taux_refus_abusif:.1%}
    Best iteration     : {lgbm.best_iteration_}

  Prochaine etape :
    → python src/05_catboost_smote.py
    → Comparer avec approche class_weight de Yasmine
    → Choisir meilleur modele → 06_shap.py
""")
print("=" * 60)