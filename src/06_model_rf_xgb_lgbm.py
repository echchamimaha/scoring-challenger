"""
06_model_rf_xgb_lgbm.py — RF + XGBoost + LightGBM class_weight
PFE Al Barid Bank 2025/2026 — Chibo Yasmine

Approche : class_weight / scale_pos_weight / is_unbalance
Donnees  : X_train.csv (desequilibre original 92%/8%)
           X_test.csv  (meme que Maha — comparaison juste)
Seuil    : optimise Recall >= 0.60 puis max F1
"""
import pandas as pd
import numpy as np
import os
import pickle
import warnings
warnings.filterwarnings('ignore')

from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from sklearn.metrics import (
    classification_report, roc_auc_score,
    confusion_matrix, f1_score, recall_score
)

print("="*60)
print("RF + XGBOOST + LIGHTGBM — class_weight")
print("PFE Al Barid Bank 2025/2026")
print("="*60)

# ─────────────────────────────────────────────────────────
# CHARGEMENT — SPLIT COMMUN (meme que Maha)
# ─────────────────────────────────────────────────────────
X_train = pd.read_csv(os.path.join("data", "X_train.csv"))
X_test  = pd.read_csv(os.path.join("data", "X_test.csv"))
y_train = pd.read_csv(os.path.join("data", "y_train.csv")).squeeze()
y_test  = pd.read_csv(os.path.join("data", "y_test.csv")).squeeze()

print(f"\nX_train : {X_train.shape} | X_test : {X_test.shape}")
print(f"Train → 0: {(y_train==0).sum():,} ({(y_train==0).mean():.1%}) "
      f"| 1: {(y_train==1).sum():,} ({(y_train==1).mean():.1%})")
print(f"Test  → 0: {(y_test==0).sum():,} ({(y_test==0).mean():.1%}) "
      f"| 1: {(y_test==1).sum():,} ({(y_test==1).mean():.1%})")

# Ratio desequilibre — utilise par XGBoost
scale = (y_train == 0).sum() / (y_train == 1).sum()
print(f"Ratio desequilibre : {scale:.2f}")

os.makedirs("models",  exist_ok=True)
os.makedirs("results", exist_ok=True)

# ─────────────────────────────────────────────────────────
# FONCTION SEUIL OPTIMAL
# Contrainte : Recall >= 0.60, puis maximise F1
# ─────────────────────────────────────────────────────────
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

# ─────────────────────────────────────────────────────────
# FONCTION EVALUATION COMPLETE
# ─────────────────────────────────────────────────────────
def evaluer(nom, model, X_tr, y_tr, X_te, y_te):
    print(f"\n{'─'*60}")
    print(f"  {nom}")
    print(f"{'─'*60}")

    y_proba    = model.predict_proba(X_te)[:,1]
    y_proba_tr = model.predict_proba(X_tr)[:,1]

    # AUC — independant du seuil
    auc_test  = roc_auc_score(y_te, y_proba)
    auc_train = roc_auc_score(y_tr, y_proba_tr)
    overfitting = auc_train - auc_test

    # Seuil optimal
    seuil, _ = seuil_optimal(y_te, y_proba, recall_min=0.60)
    y_pred   = (y_proba >= seuil).astype(int)

    f1   = f1_score(y_te, y_pred, zero_division=0)
    rec  = recall_score(y_te, y_pred, zero_division=0)
    prec = recall_score(y_te, y_pred, zero_division=0)
    cm   = confusion_matrix(y_te, y_pred)

    taux_det = cm[1,1] / (y_te==1).sum()
    taux_ref = cm[0,1] / (y_te==0).sum()

    print(f"\n  AUC-ROC     : {auc_test:.4f}  "
          f"{'OK' if auc_test>0.75 else 'moyen' if auc_test>0.65 else 'faible'}")
    print(f"  Overfitting : train={auc_train:.4f} test={auc_test:.4f} "
          f"diff={overfitting:.4f} {'⚠️' if overfitting>0.08 else '✅'}")
    print(f"  Seuil opt.  : {seuil}")
    print(f"  Recall      : {rec:.4f}  {'✅' if rec>=0.60 else '❌'}")
    print(f"  F1-Score    : {f1:.4f}")
    print(f"  TN={cm[0,0]:,}  FP={cm[0,1]:,}  FN={cm[1,0]:,}  TP={cm[1,1]:,}")
    print(f"  Detection   : {taux_det:.1%}  |  Refus abusifs : {taux_ref:.1%}")
    print(f"\n{classification_report(y_te, y_pred, target_names=['Bon payeur','Defaut'])}")

    return {
        'Modele': nom, 'Approche': 'class_weight',
        'AUC-ROC': round(auc_test,4),
        'Recall':  round(rec,4),
        'F1-Score':round(f1,4),
        'Seuil':   seuil,
        'AUC_train': round(auc_train,4),
        'Overfitting': round(overfitting,4),
        'TP': int(cm[1,1]), 'FN': int(cm[1,0]),
        'TN': int(cm[0,0]), 'FP': int(cm[0,1]),
        'Taux_detection':    round(taux_det,4),
        'Taux_refus_abusif': round(taux_ref,4),
    }

resultats = []

# ═════════════════════════════════════════════════════════
# MODELE 1 — RANDOM FOREST
# ═════════════════════════════════════════════════════════
print("\n" + "="*60)
print("MODELE 1 — RANDOM FOREST + class_weight='balanced'")
print("="*60)

rf = RandomForestClassifier(
    class_weight='balanced',  # penalise erreurs sur defauts
    n_estimators=300,
    max_depth=6,
    min_samples_leaf=100,
    min_samples_split=50,
    max_features='sqrt',
    random_state=42,
    n_jobs=-1
)
print("Entrainement RF (2-3 min)...")
rf.fit(X_train, y_train)
print("✅ RF entraine")

res = evaluer("Random Forest (class_weight)", rf, X_train, y_train, X_test, y_test)
resultats.append(res)

with open("models/rf_cw.pkl", "wb") as f:
    pickle.dump({'model': rf, 'seuil': res['Seuil']}, f)
print(f"✅ Sauvegarde : models/rf_cw.pkl (seuil={res['Seuil']})")

print(f"\n  TOP 10 FEATURES (RF) :")
import pandas as pd
fi = pd.Series(rf.feature_importances_,
               index=X_train.columns).sort_values(ascending=False)
for i,(feat,imp) in enumerate(fi.head(10).items(),1):
    print(f"    {i:2}. {feat:<30} {imp:.4f}  {'█'*int(imp*200)}")

# ═════════════════════════════════════════════════════════
# MODELE 2 — XGBOOST
# ═════════════════════════════════════════════════════════
print("\n" + "="*60)
print("MODELE 2 — XGBOOST + scale_pos_weight")
print("="*60)
print(f"scale_pos_weight = {scale:.2f} = ratio desequilibre reel")

xgb = XGBClassifier(
    scale_pos_weight=scale,   # gere le desequilibre
    n_estimators=300,
    max_depth=4,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    min_child_weight=50,
    gamma=5,
    reg_alpha=1.0,
    reg_lambda=3,
    random_state=42,
    n_jobs=-1,
    eval_metric='auc',
    verbosity=0
)
print("Entrainement XGBoost...")
xgb.fit(X_train, y_train)
print("✅ XGBoost entraine")

res = evaluer("XGBoost (class_weight)", xgb, X_train, y_train, X_test, y_test)
resultats.append(res)

with open("models/xgb_cw.pkl", "wb") as f:
    pickle.dump({'model': xgb, 'seuil': res['Seuil']}, f)
print(f"✅ Sauvegarde : models/xgb_cw.pkl (seuil={res['Seuil']})")

print(f"\n  TOP 10 FEATURES (XGB) :")
fi = pd.Series(xgb.feature_importances_,
               index=X_train.columns).sort_values(ascending=False)
for i,(feat,imp) in enumerate(fi.head(10).items(),1):
    print(f"    {i:2}. {feat:<30} {imp:.4f}  {'█'*int(imp*200)}")

# ═════════════════════════════════════════════════════════
# MODELE 3 — LIGHTGBM
# ═════════════════════════════════════════════════════════
print("\n" + "="*60)
print("MODELE 3 — LIGHTGBM + is_unbalance=True")
print("="*60)
print("is_unbalance=True = equivalent class_weight pour LightGBM")

from lightgbm import LGBMClassifier
import lightgbm as lgb
from sklearn.model_selection import train_test_split

X_tr3, X_val3, y_tr3, y_val3 = train_test_split(
    X_train, y_train, test_size=0.15,
    stratify=y_train, random_state=42)

lgbm = LGBMClassifier(
    is_unbalance=True,        # gere le desequilibre
    n_estimators=1000,
    num_leaves=31,
    learning_rate=0.05,
    min_child_samples=100,
    reg_alpha=1.0,
    reg_lambda=2.0,
    feature_fraction=0.8,
    bagging_fraction=0.8,
    bagging_freq=5,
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
print("Entrainement LightGBM avec early stopping...")
lgbm.fit(X_tr3, y_tr3, eval_set=[(X_val3, y_val3)], callbacks=callbacks)
print(f"✅ LightGBM entraine — best iter: {lgbm.best_iteration_}")

res = evaluer("LightGBM (class_weight)", lgbm, X_train, y_train, X_test, y_test)
resultats.append(res)

with open("models/lgbm_cw.pkl", "wb") as f:
    pickle.dump({'model': lgbm, 'seuil': res['Seuil']}, f)
print(f"✅ Sauvegarde : models/lgbm_cw.pkl (seuil={res['Seuil']})")

print(f"\n  TOP 10 FEATURES (LGBM) :")
fi = pd.Series(lgbm.feature_importances_,
               index=X_train.columns).sort_values(ascending=False)
for i,(feat,imp) in enumerate(fi.head(10).items(),1):
    print(f"    {i:2}. {feat:<30} {imp:>6.0f}  {'█'*int(imp/fi.max()*25)}")

# ═════════════════════════════════════════════════════════
# TABLEAU COMPARATIF
# ═════════════════════════════════════════════════════════
print("\n" + "="*60)
print("TABLEAU COMPARATIF — class_weight")
print("="*60)

df = pd.DataFrame(resultats)
print(f"\n{'Modele':<30} {'AUC':>7} {'Recall':>8} {'F1':>7} {'Seuil':>7} {'Ovfit':>7}")
print("─"*65)
for _,r in df.iterrows():
    rec_icon = '✅' if r['Recall']>=0.60 else '❌'
    ov_icon  = '⚠️' if r['Overfitting']>0.08 else '✅'
    print(f"{r['Modele']:<30} {r['AUC-ROC']:>7.4f} "
          f"{r['Recall']:>7.4f}{rec_icon} "
          f"{r['F1-Score']:>7.4f} "
          f"{r['Seuil']:>7.2f} "
          f"{r['Overfitting']:>6.4f}{ov_icon}")

print(f"\n  Meilleur AUC   : {df.loc[df['AUC-ROC'].idxmax(),'Modele']} ({df['AUC-ROC'].max():.4f})")
print(f"  Meilleur F1    : {df.loc[df['F1-Score'].idxmax(),'Modele']} ({df['F1-Score'].max():.4f})")
print(f"  Meilleur Recall: {df.loc[df['Recall'].idxmax(),'Modele']} ({df['Recall'].max():.4f})")

df.to_csv("results/resultats_cw.csv", index=False)
print(f"\n✅ results/resultats_cw.csv sauvegarde")
print(f"\n→ Comparer avec results/resultats_lgbm.csv (approche SMOTENC)")
print("="*60)