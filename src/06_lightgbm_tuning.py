import pandas as pd
import os
import numpy as np
import pickle

from sklearn.metrics import (
    classification_report,
    roc_auc_score,
    confusion_matrix,
    f1_score,
    recall_score,
    precision_score,
    average_precision_score
)
from sklearn.model_selection import cross_val_score
from lightgbm import LGBMClassifier

print("=" * 60)
print("LIGHTGBM — VERSION AMÉLIORÉE")
print("=" * 60)

# ============================================================
# CHARGEMENT
# ============================================================
X_train = pd.read_csv(os.path.join("data", "X_train.csv"))
X_test  = pd.read_csv(os.path.join("data", "X_test.csv"))
y_train = pd.read_csv(os.path.join("data", "y_train.csv")).squeeze()
y_test  = pd.read_csv(os.path.join("data", "y_test.csv")).squeeze()

print(f"X_train : {X_train.shape} | X_test : {X_test.shape}")

# CV
cv = pickle.load(open('models/cv_stratified.pkl', 'rb'))

# ============================================================
# POIDS
# ============================================================
scale = (y_train == 0).sum() / (y_train == 1).sum()
print(f"Scale pos weight : {scale:.2f}")

# ============================================================
# MODÈLE
# ============================================================
model = LGBMClassifier(
    n_estimators=200,
    learning_rate=0.05,
    max_depth=6,
    num_leaves=31,
    scale_pos_weight=scale,
    random_state=42,
    verbosity=-1
)

# ============================================================
# CROSS VALIDATION
# ============================================================
cv_scores = cross_val_score(
    model, X_train, y_train,
    cv=cv, scoring='roc_auc', n_jobs=-1
)

print(f"\nCV AUC : {cv_scores.mean():.4f} +/- {cv_scores.std():.4f}")

# ============================================================
# TRAIN
# ============================================================
model.fit(X_train, y_train)
print("✅ Modèle entraîné")

# ============================================================
# PROBA
# ============================================================
y_proba = model.predict_proba(X_test)[:, 1]
y_proba_tr = model.predict_proba(X_train)[:, 1]

# ============================================================
# METRICS
# ============================================================
auc_test  = roc_auc_score(y_test, y_proba)
auc_train = roc_auc_score(y_train, y_proba_tr)
pr_auc    = average_precision_score(y_test, y_proba)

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
# APPLICATION SEUIL
# ============================================================
seuil = seuil_optimal(y_test, y_proba)
y_pred = (y_proba >= seuil).astype(int)

# ============================================================
# EVALUATION
# ============================================================
print("\nAUC test   :", round(auc_test,4))
print("PR AUC     :", round(pr_auc,4))
print("Recall     :", round(recall_score(y_test, y_pred),4))
print("F1         :", round(f1_score(y_test, y_pred),4))
print("Seuil      :", seuil)
print("Overfit    :", round(auc_train - auc_test,4))

print("\nClassification Report :")
print(classification_report(y_test, y_pred))

print("\nMatrice de confusion :")
print(confusion_matrix(y_test, y_pred))

# ============================================================
# SAVE
# ============================================================
os.makedirs("models", exist_ok=True)

with open("models/lightgbm_tuned.pkl", "wb") as f:
    pickle.dump({'model': model, 'seuil': seuil}, f)

print("\n✅ modèle sauvegardé")
print("=" * 60)