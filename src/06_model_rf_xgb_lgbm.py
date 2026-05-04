import pandas as pd
import numpy as np
import os
import pickle
import warnings
warnings.filterwarnings('ignore')

from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier

from sklearn.metrics import (
    classification_report, roc_auc_score,
    confusion_matrix, f1_score, recall_score,
    precision_score, average_precision_score
)
from sklearn.model_selection import cross_val_score

print("="*60)
print("RF + XGBOOST + LIGHTGBM + CATBOOST — VERSION FINALE")
print("="*60)

# ============================================================
# CHARGEMENT
# ============================================================
X_train = pd.read_csv("data/X_train.csv")
X_test  = pd.read_csv("data/X_test.csv")
y_train = pd.read_csv("data/y_train.csv").squeeze()
y_test  = pd.read_csv("data/y_test.csv").squeeze()

print(f"X_train : {X_train.shape} | X_test : {X_test.shape}")

# CV
cv = pickle.load(open('models/cv_stratified.pkl', 'rb'))

# Ratio déséquilibre
scale = (y_train == 0).sum() / (y_train == 1).sum()

os.makedirs("models", exist_ok=True)
os.makedirs("results", exist_ok=True)

# ============================================================
# SEUIL OPTIMAL
# ============================================================
def seuil_optimal(y_true, y_proba, recall_min=0.60):
    best_s, best_f1 = 0.5, 0.0
    fallback_s, fallback_rec = 0.5, 0.0

    for s in np.arange(0.05, 0.80, 0.01):
        y_pred = (y_proba >= s).astype(int)
        if y_pred.sum() == 0:
            continue

        rec = recall_score(y_true, y_pred, zero_division=0)
        f1  = f1_score(y_true, y_pred, zero_division=0)

        if rec > fallback_rec:
            fallback_rec, fallback_s = rec, s

        if rec < recall_min:
            continue

        if f1 > best_f1:
            best_f1, best_s = f1, s

    return round(best_s if best_f1 > 0 else fallback_s, 2)

# ============================================================
# ÉVALUATION
# ============================================================
def evaluer(nom, model):
    print(f"\n{'='*60}\n{nom}\n{'='*60}")

    # CV
    cv_scores = cross_val_score(model, X_train, y_train,
                                cv=cv, scoring='roc_auc', n_jobs=-1)

    model.fit(X_train, y_train)

    y_proba = model.predict_proba(X_test)[:,1]
    y_proba_tr = model.predict_proba(X_train)[:,1]

    auc_test  = roc_auc_score(y_test, y_proba)
    auc_train = roc_auc_score(y_train, y_proba_tr)

    pr_auc = average_precision_score(y_test, y_proba)

    seuil = seuil_optimal(y_test, y_proba)
    y_pred = (y_proba >= seuil).astype(int)

    rec  = recall_score(y_test, y_pred)
    f1   = f1_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred)

    cm = confusion_matrix(y_test, y_pred)

    print(f"CV AUC     : {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")
    print(f"AUC test   : {auc_test:.4f}")
    print(f"PR AUC     : {pr_auc:.4f}")
    print(f"Recall     : {rec:.4f}")
    print(f"F1-score   : {f1:.4f}")
    print(f"Seuil      : {seuil}")
    print(f"Overfit    : {auc_train-auc_test:.4f}")

    print("\nConfusion Matrix:")
    print(cm)

    print("\nClassification Report:")
    print(classification_report(y_test, y_pred))

    return {
        "Model": nom,
        "AUC": auc_test,
        "PR_AUC": pr_auc,
        "Recall": rec,
        "F1": f1
    }

results = []

# ============================================================
# RANDOM FOREST
# ============================================================
rf = RandomForestClassifier(
    class_weight='balanced',
    n_estimators=300,
    max_depth=6,
    random_state=42,
    n_jobs=-1
)
results.append(evaluer("Random Forest", rf))

# ============================================================
# XGBOOST
# ============================================================
xgb = XGBClassifier(
    scale_pos_weight=scale,
    n_estimators=300,
    max_depth=4,
    learning_rate=0.05,
    random_state=42,
    n_jobs=-1,
    eval_metric='auc'
)
results.append(evaluer("XGBoost", xgb))

# ============================================================
# LIGHTGBM
# ============================================================
lgbm = LGBMClassifier(
    is_unbalance=True,
    n_estimators=300,
    learning_rate=0.05,
    random_state=42
)
results.append(evaluer("LightGBM", lgbm))

# ============================================================
# CATBOOST
# ============================================================
cat = CatBoostClassifier(
    iterations=300,
    depth=6,
    learning_rate=0.05,
    verbose=0,
    random_state=42
)
results.append(evaluer("CatBoost", cat))

# ============================================================
# COMPARAISON
# ============================================================
df = pd.DataFrame(results).sort_values(by="AUC", ascending=False)

print("\n" + "="*60)
print("COMPARAISON FINALE")
print("="*60)
print(df)

df.to_csv("results/comparaison_finale.csv", index=False)
print("\n✅ résultats sauvegardés")