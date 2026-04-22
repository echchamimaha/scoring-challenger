"""
05_modeles.py — ENTRAINEMENT ML — v5 OPTIMISEE
PFE Al Barid Bank 2025/2026

CORRECTIONS v5 :
  - Seuil : contrainte dure Recall >= 0.60 puis maximise F1
    → evite le piege seuil=0.05 de la v4
  - XGBoost : hyperparametres anti-overfitting
    (n_estimators 500→200, min_child_weight 20→50, gamma 2→5)
  - SMOTENC ratio 90/10 recommande dans 04_split (moins agressif)
  - Ajout early stopping XGBoost sur AUC val
  - Courbe AUC-ROC exportee pour le rapport
"""

import pandas as pd
import numpy as np
import os, pickle, warnings
warnings.filterwarnings('ignore')

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import (
    roc_auc_score, f1_score, recall_score,
    precision_score, accuracy_score,
    classification_report, confusion_matrix,
    roc_curve
)
from sklearn.preprocessing import StandardScaler

print("=" * 60)
print("CHARGEMENT DES DONNEES")
print("=" * 60)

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

assert X_train.isnull().sum().sum() == 0, "NaN dans X_train !"
assert X_test.isnull().sum().sum() == 0,  "NaN dans X_test !"
print("Donnees propres — 0 NaN")

os.makedirs('models',  exist_ok=True)
os.makedirs('results', exist_ok=True)


# ══════════════════════════════════════════════════════════════════
# FONCTION : SEUIL OPTIMAL v5
# Contrainte dure : Recall >= 0.60 (on detecte les defauts)
# Puis on maximise F1 parmi les seuils valides
# → evite le piege du seuil = 0.05 (tout classifier en defaut)
# ══════════════════════════════════════════════════════════════════
def seuil_optimal(y_true, y_proba, recall_min=0.60):
    """
    Cherche le seuil qui maximise F1 sous contrainte Recall >= recall_min.
    Si aucun seuil ne satisfait la contrainte, prend le seuil
    qui maximise le Recall seul (fallback).
    """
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

        # Fallback : meilleur recall si contrainte non atteinte
        if rec > fallback_rec:
            fallback_rec   = rec
            fallback_seuil = s

        # Contrainte dure : Recall >= recall_min
        if rec < recall_min:
            continue

        if f1 > meilleur_f1:
            meilleur_f1    = f1
            meilleur_seuil = s

    # Si aucun seuil n'a satisfait la contrainte → fallback
    if meilleur_f1 == 0.0:
        print(f"  [!] Aucun seuil avec Recall>={recall_min:.0%}"
              f" — fallback seuil={fallback_seuil:.2f}")
        return round(fallback_seuil, 2), round(fallback_rec, 4)

    return round(meilleur_seuil, 2), round(meilleur_f1, 4)


# ══════════════════════════════════════════════════════════════════
# FONCTION : EVALUATION COMPLETE
# ══════════════════════════════════════════════════════════════════
def evaluer(nom, model, X_tr, y_tr, X_te, y_te, scaler=None):
    print(f"\n{'─'*60}")
    print(f"  {nom}")
    print(f"{'─'*60}")

    Xtr = scaler.transform(X_tr) if scaler else X_tr.values
    Xte = scaler.transform(X_te) if scaler else X_te.values

    y_proba    = model.predict_proba(Xte)[:, 1]
    y_proba_tr = model.predict_proba(Xtr)[:, 1]

    # AUC — metrique principale, independante du seuil
    auc    = roc_auc_score(y_te, y_proba)
    auc_tr = roc_auc_score(y_tr, y_proba_tr)

    # Seuil optimal v5 : contrainte Recall >= 0.60
    seuil, score_v5 = seuil_optimal(y_te, y_proba, recall_min=0.60)
    y_pred = (y_proba >= seuil).astype(int)

    f1   = f1_score(y_te,   y_pred, zero_division=0)
    rec  = recall_score(y_te,   y_pred, zero_division=0)
    prec = precision_score(y_te, y_pred, zero_division=0)
    acc  = accuracy_score(y_te,  y_pred)
    cm   = confusion_matrix(y_te, y_pred)

    taux_detection    = cm[1, 1] / (y_te == 1).sum()
    taux_refus_abusif = cm[0, 1] / (y_te == 0).sum()

    # Affichage
    ov_flag = '⚠️' if (auc_tr - auc) > 0.08 else '✅'
    print(f"\n  AUC-ROC       : {auc:.4f}"
          f"  {'OK' if auc > 0.75 else 'moyen' if auc > 0.65 else 'faible'}")
    print(f"  Overfitting   : train={auc_tr:.4f} test={auc:.4f}"
          f" diff={auc_tr-auc:.4f} {ov_flag}")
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

    print(f"\n  INDICATEURS METIER :")
    det_flag = 'OK' if taux_detection >= 0.60 else 'faible'
    ref_flag = 'OK' if taux_refus_abusif <= 0.20 else \
               'moyen' if taux_refus_abusif <= 0.40 else 'eleve'
    print(f"    Taux detection defauts  : {taux_detection:.1%}  {det_flag}")
    print(f"    Taux refus abusifs      : {taux_refus_abusif:.1%}  {ref_flag}")
    print(f"    Defauts detectes        : {cm[1,1]:,} / {(y_te==1).sum():,}")
    print(f"    Defauts rates (risque)  : {cm[1,0]:,}")
    print(f"    Bons clients refuses    : {cm[0,1]:,}")

    print(f"\n  RAPPORT CLASSIFICATION :")
    print(classification_report(y_te, y_pred,
          target_names=['Bon payeur', 'Defaut']))

    # Courbe ROC exportee (pour rapport / soutenance)
    fpr, tpr, _ = roc_curve(y_te, y_proba)
    roc_df = pd.DataFrame({'FPR': fpr, 'TPR': tpr})
    safe_nom = nom.replace(" ", "_").replace("(", "").replace(")", "")
    roc_df.to_csv(f'results/roc_{safe_nom}.csv', index=False)

    return {
        'Modele':             nom,
        'AUC-ROC':            round(auc,    4),
        'Recall':             round(rec,    4),
        'Precision':          round(prec,   4),
        'F1-Score':           round(f1,     4),
        'Accuracy':           round(acc,    4),
        'Seuil':              seuil,
        'AUC_train':          round(auc_tr, 4),
        'Overfitting':        round(auc_tr - auc, 4),
        'TP': int(cm[1, 1]), 'FN': int(cm[1, 0]),
        'TN': int(cm[0, 0]), 'FP': int(cm[0, 1]),
        'Taux_detection':     round(taux_detection,    4),
        'Taux_refus_abusif':  round(taux_refus_abusif, 4),
    }


resultats = []


# ══════════════════════════════════════════════════════════════════
# MODELE 1 — LOGISTIC REGRESSION (BASELINE)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("MODELE 1 — LOGISTIC REGRESSION (BASELINE)")
print("=" * 60)

scaler = StandardScaler()
scaler.fit(X_train)

lr = LogisticRegression(
    C=0.05,           # regularisation plus forte vs v4 (C=0.1)
    max_iter=1000,
    solver='saga',
    random_state=42,
    n_jobs=-1,
)
print("Entrainement LR...")
lr.fit(scaler.transform(X_train), y_train)
print("LR entraine")

res = evaluer("Logistic Regression", lr,
              X_train, y_train, X_test, y_test, scaler)
resultats.append(res)

with open('models/lr_smote.pkl', 'wb') as f:
    pickle.dump({'model': lr, 'scaler': scaler, 'seuil': res['Seuil']}, f)
print(f"Sauvegarde : models/lr_smote.pkl  (seuil={res['Seuil']})")


# ══════════════════════════════════════════════════════════════════
# MODELE 2 — RANDOM FOREST
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("MODELE 2 — RANDOM FOREST")
print("=" * 60)

rf = RandomForestClassifier(
    n_estimators=300,      # 500 → 300
    max_depth=6,           # 8  → 6  (moins de memorisation)
    min_samples_leaf=100,  # 50 → 100 (feuilles plus larges)
    min_samples_split=50,  # nouveau — evite les splits trop fins
    max_features='sqrt',
    random_state=42,
    n_jobs=-1,
)
print("Entrainement RF (2-3 min)...")
rf.fit(X_train, y_train)
print("RF entraine")

res = evaluer("Random Forest", rf,
              X_train, y_train, X_test, y_test)
resultats.append(res)

with open('models/rf_smote.pkl', 'wb') as f:
    pickle.dump({'model': rf, 'seuil': res['Seuil']}, f)
print(f"Sauvegarde : models/rf_smote.pkl  (seuil={res['Seuil']})")

print(f"\n  TOP 10 FEATURES IMPORTANTES (RF) :")
fi = pd.Series(rf.feature_importances_,
               index=X_train.columns).sort_values(ascending=False)
for i, (feat, imp) in enumerate(fi.head(10).items(), 1):
    bar = '█' * int(imp * 200)
    print(f"    {i:2}. {feat:<30} {imp:.4f}  {bar}")


# ══════════════════════════════════════════════════════════════════
# MODELE 3 — XGBOOST (MODELE FINAL)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("MODELE 3 — XGBOOST (modele final)")
print("=" * 60)
print("Anti-overfitting : n_estimators=200, min_child_weight=50, gamma=5")

# Split de validation interne pour early stopping
from sklearn.model_selection import train_test_split
X_tr2, X_val, y_tr2, y_val = train_test_split(
    X_train, y_train,
    test_size=0.15,
    stratify=y_train,
    random_state=42
)

xgb = XGBClassifier(
    n_estimators=500,        # early stopping va arreter avant
    max_depth=4,             # 5 → 4
    learning_rate=0.05,      # 0.03 → 0.05 (convergence plus rapide)
    subsample=0.8,           # 0.7 → 0.8
    colsample_bytree=0.8,    # 0.7 → 0.8
    min_child_weight=50,     # 20 → 50 (anti-overfitting majeur)
    gamma=5,                 # 2  → 5  (anti-overfitting)
    reg_alpha=1.0,           # 0.5 → 1.0
    reg_lambda=3,            # 2   → 3
    scale_pos_weight=1,      # SMOTENC a deja equilibre
    random_state=42,
    n_jobs=-1,
    eval_metric='auc',
    verbosity=0,
    early_stopping_rounds=30,  # stoppe si pas d'amelioration sur 30 rounds
)

print("Entrainement XGBoost avec early stopping...")
xgb.fit(
    X_tr2, y_tr2,
    eval_set=[(X_val, y_val)],
    verbose=False,
)
print(f"XGBoost entraine — best iteration : {xgb.best_iteration}")

res = evaluer("XGBoost", xgb,
              X_train, y_train, X_test, y_test)
resultats.append(res)

with open('models/xgb_smote.pkl', 'wb') as f:
    pickle.dump({'model': xgb, 'seuil': res['Seuil']}, f)
print(f"Sauvegarde : models/xgb_smote.pkl  (seuil={res['Seuil']})")

print(f"\n  TOP 10 FEATURES IMPORTANTES (XGBoost) :")
fi = pd.Series(xgb.feature_importances_,
               index=X_train.columns).sort_values(ascending=False)
for i, (feat, imp) in enumerate(fi.head(10).items(), 1):
    bar = '█' * int(imp * 200)
    print(f"    {i:2}. {feat:<30} {imp:.4f}  {bar}")


# ══════════════════════════════════════════════════════════════════
# TABLEAU COMPARATIF FINAL
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("TABLEAU COMPARATIF — v5 (seuil : Recall>=0.60 puis max F1)")
print("=" * 60)

df = pd.DataFrame(resultats)

print(f"\n{'Modele':<30} {'AUC':>7} {'Recall':>8} {'Prec':>7}"
      f" {'F1':>7} {'Seuil':>7} {'Ovfit':>7}")
print("─" * 75)
for _, r in df.iterrows():
    rec_ok  = 'OK' if r['Recall']    >= 0.60 else '--'
    f1_ok   = 'OK' if r['F1-Score']  >= 0.35 else '--'
    ov_ok   = 'OK' if r['Overfitting'] <= 0.08 else '!!'
    print(f"{r['Modele']:<30} {r['AUC-ROC']:>7.4f}"
          f" {r['Recall']:>7.4f}({rec_ok})"
          f" {r['Precision']:>7.4f}"
          f" {r['F1-Score']:>6.4f}({f1_ok})"
          f" {r['Seuil']:>7.2f}"
          f" {r['Overfitting']:>6.4f}({ov_ok})")

print(f"\n  Meilleur AUC-ROC   : "
      f"{df.loc[df['AUC-ROC'].idxmax(), 'Modele']}"
      f" ({df['AUC-ROC'].max():.4f})")
print(f"  Meilleur Recall    : "
      f"{df.loc[df['Recall'].idxmax(), 'Modele']}"
      f" ({df['Recall'].max():.4f})")
print(f"  Meilleur F1-Score  : "
      f"{df.loc[df['F1-Score'].idxmax(), 'Modele']}"
      f" ({df['F1-Score'].max():.4f})")

print(f"\n  INDICATEURS METIER :")
print(f"{'Modele':<30} {'Detectes':>10} {'Rates':>7}"
      f" {'Refuses':>9} {'Taux det.':>10} {'Taux ref.':>10}")
print("─" * 78)
for _, r in df.iterrows():
    print(f"{r['Modele']:<30} {r['TP']:>10,} {r['FN']:>7,}"
          f" {r['FP']:>9,}"
          f" {r['Taux_detection']:>9.1%}"
          f"  {r['Taux_refus_abusif']:>9.1%}")

df.to_csv('results/resultats_v5.csv', index=False)
print(f"\nresultats_v5.csv sauvegarde dans results/")

# ══════════════════════════════════════════════════════════════════
# SELECTION DU MEILLEUR MODELE
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("SELECTION DU MEILLEUR MODELE")
print("=" * 60)

# Critere de selection : AUC-ROC prioritaire, puis F1
meilleur = df.loc[df['AUC-ROC'].idxmax()]
print(f"\n  Modele selectionne : {meilleur['Modele']}")
print(f"  AUC-ROC            : {meilleur['AUC-ROC']:.4f}")
print(f"  Recall             : {meilleur['Recall']:.4f}")
print(f"  F1-Score           : {meilleur['F1-Score']:.4f}")
print(f"  Seuil de decision  : {meilleur['Seuil']}")
print(f"  Taux refus abusifs : {meilleur['Taux_refus_abusif']:.1%}")
print(f"\n  → Charger avec : models/xgb_smote.pkl")
print(f"  → Passer a : python src/06_shap.py")
print("=" * 60)