import pandas as pd
import os

from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix

print("=" * 60)
print("LOGISTIC REGRESSION — AVEC class_weight")
print("=" * 60)

# ============================================================
# 1. CHARGEMENT
# ============================================================
df = pd.read_csv(os.path.join("data", "application_train_eligible.csv"))
print(f"Shape : {df.shape}")

# ============================================================
# 2. FEATURES
# ============================================================
features = [
    "taux_endettement",
    "charge_totale_revenu",
    "reste_a_vivre",
    "ratio_credit_revenu",
    "stabilite_profil",
    "revenu_stable",
    "charge_familiale",
    "fidelite_vs_engagement",
    "age_fin_credit",
    "marge_age",
    "depasse_age_limite",
    "flag_surendette",
    "flag_min_vital",
    "flag_instable",
    "flag_age_ok",
    "flag_no_job"
]

X = df[features].fillna(0)
y = df["TARGET"]

# ============================================================
# 3. SPLIT
# ============================================================
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print(f"\nTrain : {X_train.shape[0]:,}")
print(f"Test  : {X_test.shape[0]:,}")

# ============================================================
# 4. MODÈLE AVEC class_weight
# ============================================================
model = LogisticRegression(
    max_iter=1000,
    class_weight="balanced",
    random_state=42
)

model.fit(X_train, y_train)
print("\n✅ Modèle entraîné")

# ============================================================
# 5. PRÉDICTION
# ============================================================
y_pred  = model.predict(X_test)
y_proba = model.predict_proba(X_test)[:, 1]

# ============================================================
# 6. ÉVALUATION
# ============================================================
print("\nClassification Report :")
print(classification_report(y_test, y_pred, target_names=["Bon payeur", "Défaut"]))

print("\nMatrice de confusion :")
print(confusion_matrix(y_test, y_pred))

roc = roc_auc_score(y_test, y_proba)
print(f"\nROC AUC : {roc:.4f}")

print("=" * 60)