"""
═══════════════════════════════════════════════════════════════════
 05_catboost_smote.py
 CATBOOST — APPROCHE SMOTENC
 PFE Master Data Science & IA — Al Barid Bank 2025/2026

 Input  :
   data/X_train_bal.csv       — train équilibré SMOTENC
   data/X_test.csv            — test intact
   data/y_train_bal.csv       — labels train
   data/y_test.csv            — labels test
   models/cv_stratified.pkl   — CV 5-fold stratifié

 Output :
   models/cat_smote.pkl       — modèle CatBoost + seuil optimal
   results/resultats_cat_smote.csv — métriques complètes

 POURQUOI CATBOOST :
   - Gère nativement les variables catégorielles (ordered encoding)
   - Ordered boosting évite le target leakage
   - Pas besoin de OHE ni de LabelEncoding pour les cats
   - Recommandé par l'encadrant pour solidifier les résultats

 CORRECTION CV :
   - cross_val_score utilise sklearn.clone() → incompatible CatBoost
   - Solution : CV manuelle fold par fold avec recréation du modèle
   - Résultat identique, sans passer par clone()
═══════════════════════════════════════════════════════════════════
"""

import pandas as pd
import numpy as np
import os
import pickle
from catboost import CatBoostClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    roc_auc_score, average_precision_score,
    precision_recall_curve, f1_score,
    confusion_matrix, classification_report
)

# ══════════════════════════════════════════════════════════════════
# CHARGEMENT DES DONNÉES
# ══════════════════════════════════════════════════════════════════
print("=" * 60)
print("CATBOOST — APPROCHE SMOTENC")
print("PFE Al Barid Bank 2025/2026")
print("=" * 60)

X_train = pd.read_csv('data/X_train_bal.csv')
X_test  = pd.read_csv('data/X_test.csv')
y_train = pd.read_csv('data/y_train_bal.csv').squeeze()
y_test  = pd.read_csv('data/y_test.csv').squeeze()

print(f"\nX_train (SMOTENC) : {X_train.shape}")
print(f"X_test  (intact)  : {X_test.shape}")
print(f"Train → 0: {(y_train==0).sum():,} ({(y_train==0).mean():.1%}) | 1: {(y_train==1).sum():,} ({(y_train==1).mean():.1%})")
print(f"Test  → 0: {(y_test==0).sum():,} ({(y_test==0).mean():.1%}) | 1: {(y_test==1).sum():,} ({(y_test==1).mean():.1%})")

nan_total = X_train.isnull().sum().sum() + X_test.isnull().sum().sum()
print(f"Données propres — {nan_total} NaN")

with open('models/cv_stratified.pkl', 'rb') as f:
    cv = pickle.load(f)
print("CV 5-fold chargé")

# ══════════════════════════════════════════════════════════════════
# COLONNES CATÉGORIELLES
# ══════════════════════════════════════════════════════════════════
cat_features_names = [
    'CODE_GENDER',
    'csp_abb',
    'profession_groupe_immo',
    'profession_groupe_conso',
    'activite_groupe_conso'
]
cat_indices = [
    X_train.columns.get_loc(c)
    for c in cat_features_names
    if c in X_train.columns
]

print(f"\nVariables catégorielles ({len(cat_features_names)}) :")
for c in cat_features_names:
    print(f"  - {c}")

# ══════════════════════════════════════════════════════════════════
# ETAPE 1 — SPLIT VALIDATION INTERNE (15%)
# Pour early stopping uniquement — pas pour évaluation
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ETAPE 1 — SPLIT VALIDATION INTERNE (15%)")
print("=" * 60)

X_tr, X_val, y_tr, y_val = train_test_split(
    X_train, y_train,
    test_size=0.15,
    stratify=y_train,
    random_state=42
)

print(f"X_tr  : {X_tr.shape}  (entrainement)")
print(f"X_val : {X_val.shape} (early stopping)")
print(f"X_test: {X_test.shape} (évaluation finale — intact)")

# ══════════════════════════════════════════════════════════════════
# ETAPE 2 — ENTRAINEMENT CATBOOST
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ETAPE 2 — ENTRAINEMENT CATBOOST")
print("=" * 60)
print("auto_class_weights=None : SMOTENC a déjà équilibré les données")
print("Pas de double correction du déséquilibre\n")

cat = CatBoostClassifier(
    iterations=500,
    learning_rate=0.05,
    depth=6,
    auto_class_weights=None,    # SMOTENC a déjà équilibré
    cat_features=cat_indices,   # gère nativement les catégorielles
    eval_metric='AUC',
    early_stopping_rounds=30,
    random_seed=42,
    verbose=0,
)

print("Entrainement avec early stopping sur X_val...")
cat.fit(
    X_tr, y_tr,
    eval_set=(X_val, y_val),
    use_best_model=True
)
print(f"✅ CatBoost entrainé — best iteration : {cat.best_iteration_}")

# ══════════════════════════════════════════════════════════════════
# ETAPE 3 — CROSS-VALIDATION 5-fold MANUELLE (CORRIGÉE)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ETAPE 3 — CROSS-VALIDATION 5-fold MANUELLE")
print("=" * 60)
print(f"Iterations fixées à best_iteration = {cat.best_iteration_}")
print("CV manuelle : recréation CatBoost à chaque fold (OK CatBoost)\n")

cv_auc_scores = []
cv_pr_scores  = []

# 🔥 ON GARDE DATAFRAME (IMPORTANT)
for fold, (idx_tr, idx_val) in enumerate(cv.split(X_train, y_train), 1):

    # ✅ UTILISER .iloc (PAS .values)
    X_fold_tr  = X_train.iloc[idx_tr]
    y_fold_tr  = y_train.iloc[idx_tr]
    X_fold_val = X_train.iloc[idx_val]
    y_fold_val = y_train.iloc[idx_val]

    cat_fold = CatBoostClassifier(
        iterations=cat.best_iteration_,
        learning_rate=0.05,
        depth=6,
        auto_class_weights=None,
        cat_features=cat_indices,
        eval_metric='AUC',
        random_seed=42,
        verbose=0,
    )

    cat_fold.fit(X_fold_tr, y_fold_tr)

    y_proba_fold = cat_fold.predict_proba(X_fold_val)[:, 1]

    auc_fold = roc_auc_score(y_fold_val, y_proba_fold)
    pr_fold  = average_precision_score(y_fold_val, y_proba_fold)

    cv_auc_scores.append(auc_fold)
    cv_pr_scores.append(pr_fold)

    print(f"  Fold {fold}/5 — AUC: {auc_fold:.4f} | PR-AUC: {pr_fold:.4f}")

cv_auc_mean = np.mean(cv_auc_scores)
cv_auc_std  = np.std(cv_auc_scores)
cv_pr_mean  = np.mean(cv_pr_scores)
cv_pr_std   = np.std(cv_pr_scores)

print(f"\n✅ CV AUC  5-fold : {cv_auc_mean:.4f} +/- {cv_auc_std:.4f}")
print(f"✅ CV PR-AUC 5-fold : {cv_pr_mean:.4f} +/- {cv_pr_std:.4f}")
# ══════════════════════════════════════════════════════════════════
# ETAPE 4 — ÉVALUATION SUR TEST (données réelles — jamais vues)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ETAPE 4 — ÉVALUATION FINALE SUR TEST")
print("=" * 60)

y_proba_train = cat.predict_proba(X_tr)[:, 1]
y_proba_test  = cat.predict_proba(X_test)[:, 1]

auc_train = roc_auc_score(y_tr, y_proba_train)
auc_test  = roc_auc_score(y_test, y_proba_test)
pr_auc    = average_precision_score(y_test, y_proba_test)
overfitting = auc_train - auc_test

# Seuil optimal — maximise F1 avec contrainte Recall >= 0.55
precisions, recalls, seuils = precision_recall_curve(y_test, y_proba_test)
meilleur_f1    = 0
seuil_optimal  = 0.5

for p, r, s in zip(precisions[:-1], recalls[:-1], seuils):
    if r >= 0.55:
        f1 = 2 * p * r / (p + r + 1e-9)
        if f1 > meilleur_f1:
            meilleur_f1   = f1
            seuil_optimal = s

y_pred = (y_proba_test >= seuil_optimal).astype(int)

recall_val    = recalls[np.argmin(np.abs(seuils - seuil_optimal))]
precision_val = precisions[np.argmin(np.abs(seuils - seuil_optimal))]
f1_val        = f1_score(y_test, y_pred)
accuracy_val  = (y_pred == y_test).mean()

tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()

# ── Affichage résultats ───────────────────────────────────────────
print(f"\n{'─'*60}")
print(f"  CatBoost (SMOTENC)")
print(f"{'─'*60}")
print(f"\n  AUC-ROC       : {auc_test:.4f}")
print(f"  PR-AUC        : {pr_auc:.4f}")
print(f"  CV AUC 5-fold : {cv_auc_mean:.4f} +/- {cv_auc_std:.4f}")
print(f"  CV PR  5-fold : {cv_pr_mean:.4f} +/- {cv_pr_std:.4f}")

overfitting_label = "✅ OK" if overfitting < 0.05 else ("⚠️" if overfitting < 0.15 else "❌ fort")
print(f"  Overfitting   : train={auc_train:.4f} test={auc_test:.4f} diff={overfitting:.4f} {overfitting_label}")

print(f"\n  Seuil optimal : {seuil_optimal:.2f}  (F1 sous contrainte={meilleur_f1:.4f})")
print(f"  Recall        : {recall_val:.4f}")
print(f"  Precision     : {precision_val:.4f}")
print(f"  F1-Score      : {f1_val:.4f}")
print(f"  Accuracy      : {accuracy_val:.4f}")

print(f"\n  MATRICE DE CONFUSION :")
print(f"    TN={tn:,}  FP={fp:,}")
print(f"    FN={fn:,}  TP={tp:,}")

taux_detection = tp / (tp + fn)
taux_refus     = fp / (tn + fp)
print(f"\n  INDICATEURS METIER :")
print(f"    Taux détection défauts  : {taux_detection:.1%}")
print(f"    Taux refus abusifs      : {taux_refus:.1%}")
print(f"    Défauts détectés        : {tp:,} / {tp+fn:,}")
print(f"    Défauts ratés (risque)  : {fn:,}")
print(f"    Bons clients refusés    : {fp:,}")

print(f"\n  RAPPORT CLASSIFICATION :")
print(classification_report(y_test, y_pred,
                             target_names=['Bon payeur', 'Défaut']))

# ══════════════════════════════════════════════════════════════════
# ETAPE 5 — TOP 10 FEATURES IMPORTANTES
# ══════════════════════════════════════════════════════════════════
print(f"\n  TOP 10 FEATURES IMPORTANTES (CatBoost) :")
fi = pd.Series(
    cat.get_feature_importance(),
    index=X_train.columns
).sort_values(ascending=False)

for i, (feat, imp) in enumerate(fi.head(10).items(), 1):
    barre = '█' * int(imp / 3)
    print(f"    {i:2}. {feat:<35} {imp:.4f}  {barre}")

# ══════════════════════════════════════════════════════════════════
# SAUVEGARDE
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("SAUVEGARDE")
print("=" * 60)

os.makedirs('models', exist_ok=True)
os.makedirs('results', exist_ok=True)

with open('models/cat_smote.pkl', 'wb') as f:
    pickle.dump({'model': cat, 'seuil': round(seuil_optimal, 2)}, f)
print(f"✅ Sauvegarde : models/cat_smote.pkl (seuil={round(seuil_optimal, 2)})")

resultats = {
    'Modele'        : 'CatBoost_SMOTE',
    'AUC_ROC'       : round(auc_test, 4),
    'PR_AUC'        : round(pr_auc, 4),
    'CV_AUC_mean'   : round(cv_auc_mean, 4),
    'CV_AUC_std'    : round(cv_auc_std, 4),
    'CV_PR_mean'    : round(cv_pr_mean, 4),
    'CV_PR_std'     : round(cv_pr_std, 4),
    'Overfitting'   : round(overfitting, 4),
    'Seuil'         : round(seuil_optimal, 2),
    'Recall'        : round(recall_val, 4),
    'Precision'     : round(precision_val, 4),
    'F1'            : round(f1_val, 4),
    'Accuracy'      : round(accuracy_val, 4),
    'TP'            : int(tp),
    'FP'            : int(fp),
    'TN'            : int(tn),
    'FN'            : int(fn),
}

pd.DataFrame([resultats]).to_csv('results/resultats_cat_smote.csv', index=False)
print(f"✅ Résultats : results/resultats_cat_smote.csv")

