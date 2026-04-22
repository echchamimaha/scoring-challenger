import pandas as pd
import os
import numpy as np

from sklearn.metrics import (
    classification_report,
    roc_auc_score,
    confusion_matrix,
    f1_score,
    recall_score
)
from lightgbm import LGBMClassifier

print("=" * 60)
print("LIGHTGBM — SEUIL OPTIMAL AVEC CONTRAINTE MÉTIER")
print("=" * 60)

# ============================================================
# CHARGEMENT — SPLIT COMMUN
# ============================================================
X_train = pd.read_csv(os.path.join("data", "X_train.csv"))
X_test  = pd.read_csv(os.path.join("data", "X_test.csv"))
y_train = pd.read_csv(os.path.join("data", "y_train.csv")).squeeze()
y_test  = pd.read_csv(os.path.join("data", "y_test.csv")).squeeze()

print(f"X_train : {X_train.shape} | X_test : {X_test.shape}")

# ============================================================
# POIDS DÉSÉQUILIBRE
# ============================================================
scale = (y_train == 0).sum() / (y_train == 1).sum()
print(f"Scale pos weight : {scale:.2f}")

# ============================================================
# MODÈLE LIGHTGBM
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

model.fit(X_train, y_train)
print("✅ Modèle entraîné")

# ============================================================
# PROBABILITÉS
# ============================================================
y_proba = model.predict_proba(X_test)[:, 1]

# ============================================================
# 🔥 FONCTION SEUIL OPTIMAL (CONTRAINTE RECALL)
# ============================================================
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

        # fallback si contrainte impossible
        if rec > fallback_rec:
            fallback_rec   = rec
            fallback_seuil = s

        # contrainte métier
        if rec < recall_min:
            continue

        # meilleur F1 sous contrainte
        if f1 > meilleur_f1:
            meilleur_f1    = f1
            meilleur_seuil = s

    if meilleur_f1 == 0.0:
        return round(fallback_seuil, 2), round(fallback_rec, 4)

    return round(meilleur_seuil, 2), round(meilleur_f1, 4)

# ============================================================
# APPLICATION DU SEUIL
# ============================================================
seuil, score = seuil_optimal(y_test, y_proba, recall_min=0.60)

y_pred = (y_proba >= seuil).astype(int)

print(f"\nSeuil optimal : {seuil}")
print(f"Score associé : {score}")

# ============================================================
# ÉVALUATION
# ============================================================
print("\nROC AUC : {:.4f}".format(roc_auc_score(y_test, y_proba)))
print("Recall  : {:.4f}".format(recall_score(y_test, y_pred)))
print("F1      : {:.4f}".format(f1_score(y_test, y_pred)))

print("\nClassification Report :")
print(classification_report(y_test, y_pred, target_names=["Bon payeur", "Défaut"]))

print("\nMatrice de confusion :")
print(confusion_matrix(y_test, y_pred))

print("=" * 60)