import pandas as pd
import os
import pickle

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    classification_report,
    roc_auc_score,
    confusion_matrix,
    average_precision_score
)
from sklearn.model_selection import cross_val_score

print("=" * 60)
print("LOGISTIC REGRESSION — SANS class_weight")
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
# CHARGER LE CV
# ============================================================
cv = pickle.load(open('models/cv_stratified.pkl', 'rb'))

# ============================================================
# MODÈLE SANS class_weight
# ============================================================
model = LogisticRegression(
    max_iter=1000,
    solver="liblinear",
    random_state=42
)

model.fit(X_train, y_train)
print("✅ Modèle entraîné")

# ============================================================
# CROSS-VALIDATION (SUR TRAIN)
# ============================================================
cv_scores = cross_val_score(
    model, X_train, y_train,
    cv=cv, scoring='roc_auc', n_jobs=-1
)

print(f"\nCV AUC : {cv_scores.mean():.4f} +/- {cv_scores.std():.4f}")

# ============================================================
# PRÉDICTION
# ============================================================
y_pred  = model.predict(X_test)
y_proba = model.predict_proba(X_test)[:, 1]

# ============================================================
# PR AUC (important dataset déséquilibré)
# ============================================================
pr_auc = average_precision_score(y_test, y_proba)
print(f"PR AUC : {pr_auc:.4f}")

# ============================================================
# ÉVALUATION
# ============================================================
print("\nClassification Report :")
print(classification_report(y_test, y_pred, target_names=["Bon payeur", "Défaut"]))

print("\nMatrice de confusion :")
print(confusion_matrix(y_test, y_pred))

print(f"\nROC AUC : {roc_auc_score(y_test, y_proba):.4f}")

print("=" * 60)