import pandas as pd
import os
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, classification_report, confusion_matrix
from lightgbm import LGBMClassifier

print("=" * 60)
print("LIGHTGBM — TUNING HYPERPARAMÈTRES")
print("=" * 60)

# CHARGEMENT
df = pd.read_csv(os.path.join("data", "application_train_eligible.csv"))

features = [
    "taux_endettement", "charge_totale_revenu", "reste_a_vivre",
    "ratio_credit_revenu", "stabilite_profil", "revenu_stable",
    "charge_familiale", "fidelite_vs_engagement", "age_fin_credit",
    "marge_age", "depasse_age_limite", "flag_surendette",
    "flag_min_vital", "flag_instable", "flag_age_ok", "flag_no_job"
]

X = df[features].fillna(0)
y = df["TARGET"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

scale = (y_train == 0).sum() / (y_train == 1).sum()
print(f"Scale pos weight : {scale:.2f}")

# ============================================================
# LIGHTGBM TUNÉ
# ============================================================
lgbm = LGBMClassifier(
    n_estimators=500,
    scale_pos_weight=scale,
    learning_rate=0.05,
    max_depth=6,
    num_leaves=31,
    min_child_samples=50,
    subsample=0.8,
    colsample_bytree=0.8,
    reg_alpha=0.1,
    reg_lambda=0.1,
    random_state=42,
    verbosity=-1
)

lgbm.fit(
    X_train, y_train,
    eval_set=[(X_test, y_test)],
)

y_pred  = lgbm.predict(X_test)
y_proba = lgbm.predict_proba(X_test)[:, 1]
auc     = roc_auc_score(y_test, y_proba)

print(classification_report(y_test, y_pred, target_names=["Bon payeur", "Défaut"]))
print(f"Matrice de confusion :\n{confusion_matrix(y_test, y_pred)}")
print(f"\nROC AUC baseline  : 0.6247")
print(f"ROC AUC tuné      : {auc:.4f}")
print(f"Amélioration      : +{(auc - 0.6247):.4f}")

# IMPORTANCE FEATURES
print("\n" + "=" * 60)
print("IMPORTANCE DES FEATURES")
print("=" * 60)
importance = pd.Series(
    lgbm.feature_importances_,
    index=features
).sort_values(ascending=False)

for feat, imp in importance.items():
    barre = "█" * int(imp / importance.max() * 30)
    print(f"  {feat:<30} | {imp:>6} | {barre}")

print("=" * 60)