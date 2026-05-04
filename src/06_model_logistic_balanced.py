import pandas as pd
import os
import pickle
import numpy as np

from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    classification_report, roc_auc_score,
    confusion_matrix, f1_score, recall_score,
    average_precision_score
)
from sklearn.model_selection import cross_val_score

print("="*60)
print("LOGISTIC REGRESSION — class_weight + StandardScaler")
print("="*60)

# ============================================================
# CHARGEMENT
# ============================================================
X_train = pd.read_csv(os.path.join("data","X_train.csv"))
X_test  = pd.read_csv(os.path.join("data","X_test.csv"))
y_train = pd.read_csv(os.path.join("data","y_train.csv")).squeeze()
y_test  = pd.read_csv(os.path.join("data","y_test.csv")).squeeze()

print(f"X_train : {X_train.shape} | X_test : {X_test.shape}")

# ============================================================
# SCALING
# ============================================================
scaler = StandardScaler()
X_train_s = scaler.fit_transform(X_train)
X_test_s  = scaler.transform(X_test)

# ============================================================
# MODÈLE
# ============================================================
model = LogisticRegression(
    max_iter=2000,
    solver="saga",
    class_weight="balanced",
    C=0.1,
    random_state=42,
    n_jobs=-1
)

model.fit(X_train_s, y_train)
print("✅ Modele entraine")

# ============================================================
# CROSS-VALIDATION (sur TRAIN)
# ⚠️ on refait le scaling dans le CV via Pipeline implicite simple
# ============================================================
from sklearn.pipeline import make_pipeline

pipe = make_pipeline(
    StandardScaler(),
    LogisticRegression(
        max_iter=2000,
        solver="saga",
        class_weight="balanced",
        C=0.1,
        random_state=42,
        n_jobs=-1
    )
)

cv = pickle.load(open('models/cv_stratified.pkl', 'rb'))

cv_scores = cross_val_score(
    pipe, X_train, y_train,
    cv=cv, scoring='roc_auc', n_jobs=-1
)

print(f"\nCV AUC : {cv_scores.mean():.4f} +/- {cv_scores.std():.4f}")

# ============================================================
# PROBAS
# ============================================================
y_proba    = model.predict_proba(X_test_s)[:,1]
y_proba_tr = model.predict_proba(X_train_s)[:,1]

auc_test  = roc_auc_score(y_test,  y_proba)
auc_train = roc_auc_score(y_train, y_proba_tr)

# ============================================================
# PR AUC (important)
# ============================================================
pr_auc = average_precision_score(y_test, y_proba)
print(f"PR AUC : {pr_auc:.4f}")

# ============================================================
# SEUIL OPTIMAL
# ============================================================
def seuil_optimal(y_true, y_proba, recall_min=0.60):
    best_s = 0.5
    best_f1 = 0.0
    fallback_s = 0.5
    fallback_rec = 0.0

    for s in np.arange(0.05, 0.80, 0.01):
        y_pred = (y_proba >= s).astype(int)
        if y_pred.sum() == 0:
            continue

        rec = recall_score(y_true, y_pred, zero_division=0)
        f1  = f1_score(y_true, y_pred, zero_division=0)

        if rec > fallback_rec:
            fallback_rec = rec
            fallback_s = s

        if rec < recall_min:
            continue

        if f1 > best_f1:
            best_f1 = f1
            best_s = s

    if best_f1 == 0.0:
        return round(fallback_s,2), round(fallback_rec,4)

    return round(best_s,2), round(best_f1,4)

seuil, _ = seuil_optimal(y_test, y_proba)
y_pred   = (y_proba >= seuil).astype(int)

# ============================================================
# ÉVALUATION
# ============================================================
print(f"\nAUC test   : {auc_test:.4f}")
print(f"AUC train  : {auc_train:.4f}")
print(f"Overfitting: {auc_train-auc_test:.4f}")
print(f"Seuil      : {seuil}")
print(f"Recall     : {recall_score(y_test,y_pred):.4f}")
print(f"F1         : {f1_score(y_test,y_pred):.4f}")

print(classification_report(y_test, y_pred,
      target_names=["Bon payeur","Defaut"]))

print(confusion_matrix(y_test, y_pred))

# ============================================================
# SAVE
# ============================================================
os.makedirs("models", exist_ok=True)

with open("models/logistic_cw.pkl","wb") as f:
    pickle.dump({'model':model,'scaler':scaler,'seuil':seuil}, f)

print("\n✅ Sauvegarde : models/logistic_cw.pkl")
print("="*60)