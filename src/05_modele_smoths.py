"""
05_modele_smoths.py — ENTRAINEMENT ML SMOTENC — v6
PFE Al Barid Bank 2025/2026

AJOUTS v6 :
  + PR-AUC (average_precision_score)
  + Cross-validation 5-fold (cv_stratified.pkl)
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
    roc_curve, average_precision_score
)
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import cross_val_score, train_test_split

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

# ── Charger le CV stratifie sauvegarde ───────────────────────────
cv = pickle.load(open('models/cv_stratified.pkl', 'rb'))
print("CV 5-fold stratifie charge")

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
# FONCTION EVALUATION — AUC + PR-AUC + CV + seuil
# ══════════════════════════════════════════════════════════════════
def evaluer(nom, model, X_tr, y_tr, X_te, y_te, scaler=None):
    print(f"\n{'─'*60}")
    print(f"  {nom}")
    print(f"{'─'*60}")

    Xtr = scaler.transform(X_tr) if scaler else X_tr.values
    Xte = scaler.transform(X_te) if scaler else X_te.values

    y_proba    = model.predict_proba(Xte)[:, 1]
    y_proba_tr = model.predict_proba(Xtr)[:, 1]

    # ── AUC-ROC ───────────────────────────────────────────────────
    auc    = roc_auc_score(y_te, y_proba)
    auc_tr = roc_auc_score(y_tr, y_proba_tr)

    # ── PR-AUC ────────────────────────────────────────────────────
    pr_auc = average_precision_score(y_te, y_proba)

    # ── CROSS-VALIDATION 5-fold ───────────────────────────────────
    # Pour XGBoost : on supprime early_stopping_rounds
    # car cross_val_score n a pas d eval_set
    print(f"  Cross-validation 5-fold...")
    Xtr_cv = scaler.transform(X_tr) if scaler else X_tr

    params = model.get_params()
    if 'early_stopping_rounds' in params and params['early_stopping_rounds']:
        # XGBoost — creer copie sans early stopping
        model_cv = model.__class__(
            **{k: v for k, v in params.items()
               if k != 'early_stopping_rounds'}
        )
        model_cv.set_params(early_stopping_rounds=None)
    else:
        from sklearn.base import clone
        model_cv = clone(model)

    cv_scores = cross_val_score(
        model_cv, Xtr_cv, y_tr,
        cv=cv, scoring='roc_auc', n_jobs=-1
    )
    cv_auc = cv_scores.mean()
    cv_std = cv_scores.std()
    print(f"  CV : {cv_auc:.4f} +/- {cv_std:.4f}")

    # ── SEUIL OPTIMAL ─────────────────────────────────────────────
    seuil, score_v5 = seuil_optimal(y_te, y_proba, recall_min=0.60)
    y_pred = (y_proba >= seuil).astype(int)

    f1   = f1_score(y_te,   y_pred, zero_division=0)
    rec  = recall_score(y_te,   y_pred, zero_division=0)
    prec = precision_score(y_te, y_pred, zero_division=0)
    acc  = accuracy_score(y_te,  y_pred)
    cm   = confusion_matrix(y_te, y_pred)

    taux_detection    = cm[1, 1] / (y_te == 1).sum()
    taux_refus_abusif = cm[0, 1] / (y_te == 0).sum()

    # ── AFFICHAGE ─────────────────────────────────────────────────
    ov_flag = '⚠️' if (auc_tr - auc) > 0.08 else '✅'
    print(f"\n  AUC-ROC       : {auc:.4f}"
          f"  {'OK' if auc > 0.75 else 'moyen' if auc > 0.65 else 'faible'}")
    print(f"  PR-AUC        : {pr_auc:.4f}"
          f"  {'OK' if pr_auc > 0.40 else 'moyen' if pr_auc > 0.25 else 'faible'}")
    print(f"  CV AUC 5-fold : {cv_auc:.4f} +/- {cv_std:.4f}")
    print(f"  Overfitting   : train={auc_tr:.4f} test={auc:.4f}"
          f" diff={auc_tr-auc:.4f} {ov_flag}")
    print(f"\n  Seuil optimal : {seuil}  (F1={score_v5:.4f})")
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

    fpr, tpr, _ = roc_curve(y_te, y_proba)
    safe = nom.replace(" ","_").replace("(","").replace(")","")
    pd.DataFrame({'FPR':fpr,'TPR':tpr}).to_csv(
        f'results/roc_{safe}.csv', index=False)

    return {
        'Modele':            nom,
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
        'Overfitting':       round(auc_tr - auc, 4),
        'TP': int(cm[1, 1]), 'FN': int(cm[1, 0]),
        'TN': int(cm[0, 0]), 'FP': int(cm[0, 1]),
        'Taux_detection':    round(taux_detection,    4),
        'Taux_refus_abusif': round(taux_refus_abusif, 4),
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
    C=0.05,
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
    n_estimators=300,
    max_depth=6,
    min_samples_leaf=100,
    min_samples_split=50,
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
    print(f"    {i:2}. {feat:<30} {imp:.4f}  {'█'*int(imp*200)}")


# ══════════════════════════════════════════════════════════════════
# MODELE 3 — XGBOOST
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("MODELE 3 — XGBOOST")
print("=" * 60)

X_tr2, X_val, y_tr2, y_val = train_test_split(
    X_train, y_train,
    test_size=0.15,
    stratify=y_train,
    random_state=42
)

xgb = XGBClassifier(
    n_estimators=500,
    max_depth=4,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    min_child_weight=50,
    gamma=5,
    reg_alpha=1.0,
    reg_lambda=3,
    scale_pos_weight=1,
    random_state=42,
    n_jobs=-1,
    eval_metric='auc',
    verbosity=0,
    early_stopping_rounds=30,
)

print("Entrainement XGBoost avec early stopping...")
xgb.fit(X_tr2, y_tr2, eval_set=[(X_val, y_val)], verbose=False)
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
    print(f"    {i:2}. {feat:<30} {imp:.4f}  {'█'*int(imp*200)}")


# ══════════════════════════════════════════════════════════════════
# TABLEAU COMPARATIF FINAL
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("TABLEAU COMPARATIF — v6 (AUC + PR-AUC + CV 5-fold)")
print("=" * 60)

df = pd.DataFrame(resultats)

print(f"\n{'Modele':<25} {'AUC':>7} {'PR-AUC':>8} {'CV-AUC':>8}"
      f" {'Recall':>8} {'F1':>7} {'Seuil':>7}")
print("─" * 75)
for _, r in df.iterrows():
    rec_ok = 'OK' if r['Recall']   >= 0.60 else '--'
    ov_ok  = 'OK' if r['Overfitting'] <= 0.08 else '!!'
    print(f"{r['Modele']:<25} {r['AUC-ROC']:>7.4f}"
          f" {r['PR-AUC']:>8.4f}"
          f" {r['CV_AUC']:>8.4f}"
          f" {r['Recall']:>7.4f}({rec_ok})"
          f" {r['F1-Score']:>7.4f}"
          f" {r['Seuil']:>7.2f}")

print(f"\n  Meilleur AUC-ROC  : {df.loc[df['AUC-ROC'].idxmax(),'Modele']} ({df['AUC-ROC'].max():.4f})")
print(f"  Meilleur PR-AUC   : {df.loc[df['PR-AUC'].idxmax(),'Modele']} ({df['PR-AUC'].max():.4f})")
print(f"  Meilleur CV-AUC   : {df.loc[df['CV_AUC'].idxmax(),'Modele']} ({df['CV_AUC'].max():.4f})")
print(f"  Meilleur Recall   : {df.loc[df['Recall'].idxmax(),'Modele']} ({df['Recall'].max():.4f})")
print(f"  Meilleur F1-Score : {df.loc[df['F1-Score'].idxmax(),'Modele']} ({df['F1-Score'].max():.4f})")

print(f"\n  INDICATEURS METIER :")
print(f"{'Modele':<25} {'Detectes':>10} {'Rates':>7}"
      f" {'Refuses':>9} {'Det%':>7} {'Ref%':>7}")
print("─" * 68)
for _, r in df.iterrows():
    print(f"{r['Modele']:<25} {r['TP']:>10,} {r['FN']:>7,}"
          f" {r['FP']:>9,}"
          f" {r['Taux_detection']:>6.1%}"
          f" {r['Taux_refus_abusif']:>7.1%}")

df.to_csv('results/resultats_smote_v6.csv', index=False)
print(f"\n✅ results/resultats_smote_v6.csv sauvegarde")
print(f"\n→ Lancer ensuite : python src/05_lightgbm_smote.py")
print(f"→ Puis           : python src/05_catboost_smote.py")
print("=" * 60)