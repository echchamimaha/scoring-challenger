import pandas as pd
import os

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

print("=" * 60)
print("RF + XGBOOST + LIGHTGBM")
print("=" * 60)

# ============================================================
# CHARGEMENT — SPLIT COMMUN
# ============================================================
X_train = pd.read_csv(os.path.join("data", "X_train.csv"))
X_test  = pd.read_csv(os.path.join("data", "X_test.csv"))
y_train = pd.read_csv(os.path.join("data", "y_train.csv")).squeeze()
y_test  = pd.read_csv(os.path.join("data", "y_test.csv")).squeeze()

# poids déséquilibre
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

resultats["Logistic"] = 0.6054

for k, v in sorted(resultats.items(), key=lambda x: x[1], reverse=True):
    print(f"{k:<15} : {v:.4f}")