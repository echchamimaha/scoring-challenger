import pandas as pd
import os

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

print("=" * 60)
print("RF + XGBOOST + LIGHTGBM")
print("=" * 60)

# ============================================================
# CHARGEMENT
# ============================================================
df = pd.read_csv(os.path.join("data", "application_train_eligible.csv"))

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
# SPLIT
# ============================================================
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# poids pour XGBoost / LightGBM
scale = (y_train == 0).sum() / (y_train == 1).sum()

resultats = {}

# ============================================================
# RANDOM FOREST
# ============================================================
print("\n=== RANDOM FOREST ===")

rf = RandomForestClassifier(
    n_estimators=100,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1
)

rf.fit(X_train, y_train)

y_pred = rf.predict(X_test)
y_proba = rf.predict_proba(X_test)[:, 1]

auc = roc_auc_score(y_test, y_proba)
print(classification_report(y_test, y_pred))
print(confusion_matrix(y_test, y_pred))
print("ROC AUC:", auc)

resultats["Random Forest"] = auc

# ============================================================
# XGBOOST
# ============================================================
print("\n=== XGBOOST ===")

xgb = XGBClassifier(
    n_estimators=100,
    scale_pos_weight=scale,
    random_state=42,
    eval_metric="auc",
    verbosity=0
)

xgb.fit(X_train, y_train)

y_pred = xgb.predict(X_test)
y_proba = xgb.predict_proba(X_test)[:, 1]

auc = roc_auc_score(y_test, y_proba)
print(classification_report(y_test, y_pred))
print(confusion_matrix(y_test, y_pred))
print("ROC AUC:", auc)

resultats["XGBoost"] = auc

# ============================================================
# LIGHTGBM
# ============================================================
print("\n=== LIGHTGBM ===")

lgbm = LGBMClassifier(
    n_estimators=100,
    scale_pos_weight=scale,
    random_state=42,
    verbosity=-1
)

lgbm.fit(X_train, y_train)

y_pred = lgbm.predict(X_test)
y_proba = lgbm.predict_proba(X_test)[:, 1]

auc = roc_auc_score(y_test, y_proba)
print(classification_report(y_test, y_pred))
print(confusion_matrix(y_test, y_pred))
print("ROC AUC:", auc)

resultats["LightGBM"] = auc

# ============================================================
# COMPARAISON
# ============================================================
print("\n=== COMPARAISON FINALE ===")

resultats["Logistic"] = 0.605

for k, v in sorted(resultats.items(), key=lambda x: x[1], reverse=True):
    print(f"{k:<15} : {v:.4f}")