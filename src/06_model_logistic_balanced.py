import pandas as pd
import os
import pickle

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    classification_report,
    roc_auc_score,
    confusion_matrix
)

print("=" * 60)
print("LOGISTIC REGRESSION — AVEC class_weight (FINAL)")
print("=" * 60)

# ============================================================
# 1. CHARGEMENT — SPLIT COMMUN
# ============================================================
X_train = pd.read_csv(os.path.join("data", "X_train.csv"))
X_test  = pd.read_csv(os.path.join("data", "X_test.csv"))
y_train = pd.read_csv(os.path.join("data", "y_train.csv")).squeeze()
y_test  = pd.read_csv(os.path.join("data", "y_test.csv")).squeeze()

print(f"X_train : {X_train.shape} | X_test : {X_test.shape}")

# ============================================================
# 2. MODÈLE — VERSION OPTIMISÉE
# ============================================================
model = LogisticRegression(
    max_iter=2000,
    solver="saga",              # 🔥 meilleure convergence
    class_weight="balanced",
    random_state=42,
    n_jobs=-1
)

model.fit(X_train, y_train)
print("✅ Modèle entraîné")

# ============================================================
# 3. PRÉDICTION
# ============================================================
y_pred  = model.predict(X_test)
y_proba = model.predict_proba(X_test)[:, 1]

# ============================================================
# 4. ÉVALUATION
# ============================================================
print("\nClassification Report :")
print(classification_report(y_test, y_pred, target_names=["Bon payeur", "Défaut"]))

print("\nMatrice de confusion :")
print(confusion_matrix(y_test, y_pred))

auc_test = roc_auc_score(y_test, y_proba)
print(f"\nROC AUC (test) : {auc_test:.4f}")

# ============================================================
# 5. OVERFITTING CHECK
# ============================================================
y_proba_train = model.predict_proba(X_train)[:, 1]
auc_train = roc_auc_score(y_train, y_proba_train)

print(f"ROC AUC (train) : {auc_train:.4f}")
print(f"Différence (overfitting) : {auc_train - auc_test:.4f}")

# ============================================================
# 6. SAUVEGARDE MODÈLE
# ============================================================
os.makedirs("models", exist_ok=True)

with open("models/logistic_balanced.pkl", "wb") as f:
    pickle.dump(model, f)

print("\n✅ Modèle sauvegardé dans models/logistic_balanced.pkl")

print("=" * 60)