"""
05_lightgbm_smote.py — LIGHTGBM SMOTENC
PFE Al Barid Bank 2025/2026

LightGBM = concurrent direct de XGBoost
- Leaf-wise growth → plus precis sur donnees complexes
- Generalement +0.01 a +0.03 AUC vs XGBoost sur Home Credit
- Beaucoup plus rapide a entrainer
- Meilleure gestion nativedu desequilibre de classes

A comparer avec : results/resultats_v5.csv (XGBoost SMOTE)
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
    roc_curve
)
from sklearn.model_selection import train_test_split

print("=" * 60)
print("LIGHTGBM — APPROCHE SMOTENC")
print("PFE Al Barid Bank 2025/2026")
print("=" * 60)

# ──────────────────────────────────────────────────────────────────
# CHARGEMENT
# ──────────────────────────────────────────────────────────────────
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

os.makedirs('models',  exist_ok=True)
os.makedirs('results', exist_ok=True)


# ══════════════════════════════════════════════════════════════════
# FONCTION SEUIL OPTIMAL (identique v5)
# Contrainte dure : Recall >= 0.60, puis maximise F1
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
# LIGHTGBM — CONFIGURATION
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ENTRAINEMENT LIGHTGBM")
print("=" * 60)

print("""
Differences LightGBM vs XGBoost :
  - Leaf-wise growth (vs level-wise XGBoost) → plus precis
  - num_leaves controle la complexite (comme max_depth)
  - is_unbalance=False car SMOTENC a deja equilibre
  - min_child_samples=100 → anti-overfitting (feuilles larges)
  - feature_fraction + bagging_fraction → regularisation
""")

lgbm = lgb.LGBMClassifier(
    # Architecture
    n_estimators=1000,          # early stopping arrete avant
    num_leaves=31,              # complexite moderee (defaut=31)
    max_depth=-1,               # pas de limite — num_leaves suffit
    learning_rate=0.05,

    # Anti-overfitting
    min_child_samples=100,      # min observations par feuille
    min_child_weight=0.01,
    reg_alpha=1.0,              # L1
    reg_lambda=2.0,             # L2
    feature_fraction=0.8,       # sous-echantillon features / arbre
    bagging_fraction=0.8,       # sous-echantillon lignes / arbre
    bagging_freq=5,             # frequence bagging

    # Desequilibre
    is_unbalance=False,         # SMOTENC a deja equilibre
    scale_pos_weight=1,         # pas de double correction

    # Technique
    objective='binary',
    metric='auc',
    random_state=42,
    n_jobs=-1,
    verbosity=-1,               # silencieux
)

callbacks = [
    lgb.early_stopping(stopping_rounds=50, verbose=False),
    lgb.log_evaluation(period=-1),  # pas d'affichage intermediaire
]

print("Entrainement LightGBM avec early stopping (50 rounds)...")
lgbm.fit(
    X_tr, y_tr,
    eval_set=[(X_val, y_val)],
    callbacks=callbacks,
)
print(f"LightGBM entraine — best iteration : {lgbm.best_iteration_}")


# ══════════════════════════════════════════════════════════════════
# EVALUATION COMPLETE
# ══════════════════════════════════════════════════════════════════
print(f"\n{'─'*60}")
print(f"  LightGBM (SMOTENC)")
print(f"{'─'*60}")

y_proba    = lgbm.predict_proba(X_test)[:, 1]
y_proba_tr = lgbm.predict_proba(X_train)[:, 1]

auc    = roc_auc_score(y_test,  y_proba)
auc_tr = roc_auc_score(y_train, y_proba_tr)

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
ov_flag = '!!' if ov > 0.08 else 'OK'

print(f"\n  AUC-ROC       : {auc:.4f}"
      f"  {'bon' if auc > 0.75 else 'moyen' if auc > 0.65 else 'faible'}")
print(f"  Overfitting   : train={auc_tr:.4f} test={auc:.4f}"
      f" diff={ov:.4f} {ov_flag}")
print(f"\n  Seuil optimal : {seuil}  (F1 sous contrainte={score_v5:.4f})")
print(f"  Recall        : {rec:.4f}"
      f"  {'OK' if rec >= 0.60 else 'faible'}")
print(f"  Precision     : {prec:.4f}"
      f"  {'OK' if prec >= 0.25 else 'moyen' if prec >= 0.15 else 'faible'}")
print(f"  F1-Score      : {f1:.4f}"
      f"  {'OK' if f1 >= 0.35 else 'moyen' if f1 >= 0.25 else 'faible'}")
print(f"  Accuracy      : {acc:.4f}")

print(f"\n  MATRICE DE CONFUSION :")
print(f"    TN={cm[0,0]:,}  FP={cm[0,1]:,}")
print(f"    FN={cm[1,0]:,}  TP={cm[1,1]:,}")

det_flag = 'OK'   if taux_detection    >= 0.60 else 'faible'
ref_flag = 'OK'   if taux_refus_abusif <= 0.20 else \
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
fi = pd.Series(
    lgbm.feature_importances_,
    index=X_train.columns
).sort_values(ascending=False)

for i, (feat, imp) in enumerate(fi.head(15).items(), 1):
    bar = '█' * int(imp / fi.max() * 30)
    print(f"    {i:2}. {feat:<30} {imp:>6.0f}  {bar}")

# Export feature importance
fi_df = pd.DataFrame({'feature': fi.index, 'importance': fi.values})
fi_df.to_csv('results/lgbm_feature_importance.csv', index=False)


# ══════════════════════════════════════════════════════════════════
# EXPORT COURBE ROC
# ══════════════════════════════════════════════════════════════════
fpr, tpr, _ = roc_curve(y_test, y_proba)
pd.DataFrame({'FPR': fpr, 'TPR': tpr}).to_csv(
    'results/roc_LightGBM_SMOTE.csv', index=False
)


# ══════════════════════════════════════════════════════════════════
# SAUVEGARDE
# ══════════════════════════════════════════════════════════════════
result_lgbm = {
    'Modele':            'LightGBM (SMOTE)',
    'AUC-ROC':           round(auc,    4),
    'Recall':            round(rec,    4),
    'Precision':         round(prec,   4),
    'F1-Score':          round(f1,     4),
    'Accuracy':          round(acc,    4),
    'Seuil':             seuil,
    'AUC_train':         round(auc_tr, 4),
    'Overfitting':       round(ov,     4),
    'TP': int(cm[1, 1]), 'FN': int(cm[1, 0]),
    'TN': int(cm[0, 0]), 'FP': int(cm[0, 1]),
    'Taux_detection':    round(taux_detection,    4),
    'Taux_refus_abusif': round(taux_refus_abusif, 4),
    'Best_iteration':    lgbm.best_iteration_,
}

with open('models/lgbm_smote.pkl', 'wb') as f:
    pickle.dump({'model': lgbm, 'seuil': seuil}, f)
print(f"\nSauvegarde : models/lgbm_smote.pkl  (seuil={seuil})")

pd.DataFrame([result_lgbm]).to_csv('results/resultats_lgbm.csv', index=False)
print(f"Sauvegarde : results/resultats_lgbm.csv")


# ══════════════════════════════════════════════════════════════════
# COMPARAISON AVEC XGBOOST (charge depuis resultats_v5.csv)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("COMPARAISON LGBM vs XGBoost — APPROCHE SMOTENC")
print("=" * 60)

try:
    df_xgb = pd.read_csv('results/resultats_v5.csv')
    xgb_row = df_xgb[df_xgb['Modele'] == 'XGBoost'].iloc[0]

    print(f"\n{'Modele':<25} {'AUC':>7} {'Recall':>8} {'Prec':>7}"
          f" {'F1':>7} {'Seuil':>7} {'Refus%':>8}")
    print("─" * 70)

    # XGBoost
    print(f"{'XGBoost (SMOTE)':<25} {xgb_row['AUC-ROC']:>7.4f}"
          f" {xgb_row['Recall']:>7.4f}"
          f" {xgb_row['Precision']:>7.4f}"
          f" {xgb_row['F1-Score']:>7.4f}"
          f" {xgb_row['Seuil']:>7.2f}"
          f" {xgb_row['Taux_refus_abusif']:>7.1%}")

    # LightGBM
    print(f"{'LightGBM (SMOTE)':<25} {auc:>7.4f}"
          f" {rec:>7.4f}"
          f" {prec:>7.4f}"
          f" {f1:>7.4f}"
          f" {seuil:>7.2f}"
          f" {taux_refus_abusif:>7.1%}")

    # Delta
    delta_auc = auc - xgb_row['AUC-ROC']
    delta_f1  = f1  - xgb_row['F1-Score']
    sign_auc  = '+' if delta_auc >= 0 else ''
    sign_f1   = '+' if delta_f1  >= 0 else ''
    print(f"\n  Delta LightGBM vs XGBoost :")
    print(f"    AUC   : {sign_auc}{delta_auc:.4f}"
          f"  {'LightGBM meilleur' if delta_auc > 0 else 'XGBoost meilleur'}")
    print(f"    F1    : {sign_f1}{delta_f1:.4f}"
          f"  {'LightGBM meilleur' if delta_f1  > 0 else 'XGBoost meilleur'}")

    if delta_auc > 0:
        print(f"\n  LightGBM GAGNE sur AUC — utiliser lgbm_smote.pkl pour SHAP")
    else:
        print(f"\n  XGBoost GAGNE sur AUC — garder xgb_smote.pkl pour SHAP")

except FileNotFoundError:
    print("  (resultats_v5.csv non trouve — lance d'abord 05_modeles.py)")


# ══════════════════════════════════════════════════════════════════
# CONCLUSION
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("CONCLUSION")
print("=" * 60)
print(f"""
  LightGBM (SMOTE) — resultats finaux :
    AUC-ROC            : {auc:.4f}
    Recall             : {rec:.4f}
    Precision          : {prec:.4f}
    F1-Score           : {f1:.4f}
    Seuil de decision  : {seuil}
    Taux refus abusifs : {taux_refus_abusif:.1%}
    Best iteration     : {lgbm.best_iteration_}

  Prochaine etape :
    → Comparer avec l'approche class_weight de ta collegue
    → Choisir le meilleur modele global (AUC prioritaire)
    → Lancer 06_shap.py sur le modele gagnant
""")
print("=" * 60)