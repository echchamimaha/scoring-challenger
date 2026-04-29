"""
═══════════════════════════════════════════════════════════════════
 04_split_encodage_smote.py
 SPLIT + ENCODAGE + SMOTENC
 PFE Master Data Science & IA — Al Barid Bank 2025/2026

 Input  : data/application_train_features.csv  (40 colonnes)
 Output :
   data/X_train.csv         — train brut encodé (avant SMOTE)
   data/X_test.csv          — test intact encodé
   data/y_train.csv         — labels train
   data/y_test.csv          — labels test
   data/X_train_bal.csv     — train équilibré après SMOTENC
   data/y_train_bal.csv     — labels train équilibré
   models/label_encoders.pkl — encodeurs sauvegardés

 CORRECTIONS v2 :
   - SMOTENC au lieu de SMOTE
     → gère les colonnes catégorielles correctement
     → évite les valeurs synthétiques invalides (ex: genre=0.5)
   - Ratio 80/20 au lieu de 50/50
     → plus proche de la réalité métier
     → évite sur-apprentissage classe 1

 ORDRE OBLIGATOIRE :
   1. Split 80/20 stratifié   → AVANT encodage
   2. Label Encoding          → fit sur TRAIN uniquement
   3. SMOTENC                 → sur TRAIN uniquement
═══════════════════════════════════════════════════════════════════
"""

import pandas as pd
import numpy as np
import os
import pickle
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from imblearn.over_sampling import SMOTENC

# ══════════════════════════════════════════════════════════════════
# CHARGEMENT
# ══════════════════════════════════════════════════════════════════
print("=" * 60)
print("CHARGEMENT")
print("=" * 60)

chemin = os.path.join('data', 'application_train_features.csv')
df = pd.read_csv(chemin)
print(f"Shape : {df.shape}")
print(f"NaN   : {df.isnull().sum().sum()}")
print(f"\nDistribution TARGET :")
print(f"  Classe 0 : {(df['TARGET']==0).sum():,} ({(df['TARGET']==0).mean():.1%})")
print(f"  Classe 1 : {(df['TARGET']==1).sum():,} ({(df['TARGET']==1).mean():.1%})")

assert df.isnull().sum().sum() == 0, "❌ NaN dans le dataset"
assert df.duplicated().sum() == 0,   "❌ Doublons dans le dataset"
print(f"✅ Dataset propre")

# ══════════════════════════════════════════════════════════════════
# PRÉPARATION X et y
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("PRÉPARATION X et y")
print("=" * 60)

X = df.drop(columns=['TARGET', 'SK_ID_CURR'])
y = df['TARGET']

print(f"X shape : {X.shape}")
print(f"y shape : {y.shape}")

cols_cat = X.select_dtypes(include=['object']).columns.tolist()
cols_num = X.select_dtypes(include=[np.number]).columns.tolist()
print(f"\nColonnes catégorielles ({len(cols_cat)}) : {cols_cat}")
print(f"Colonnes numériques    ({len(cols_num)})")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 1 — SPLIT 80/20 STRATIFIÉ
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 1 — SPLIT 80/20 STRATIFIÉ")
print("=" * 60)

X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

X_train = X_train.reset_index(drop=True)
X_test  = X_test.reset_index(drop=True)
y_train = y_train.reset_index(drop=True)
y_test  = y_test.reset_index(drop=True)

print(f"✅ X_train : {X_train.shape}")
print(f"✅ X_test  : {X_test.shape}")
print(f"\nTrain → Classe 0: {(y_train==0).sum():,} ({(y_train==0).mean():.1%}) | Classe 1: {(y_train==1).sum():,} ({(y_train==1).mean():.1%})")
print(f"Test  → Classe 0: {(y_test==0).sum():,} ({(y_test==0).mean():.1%}) | Classe 1: {(y_test==1).sum():,} ({(y_test==1).mean():.1%})")

diff = abs((y_train==1).mean() - (y_test==1).mean())
assert diff < 0.005, "❌ Stratification incorrecte"
print(f"✅ Stratification vérifiée — diff = {diff:.4f}")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 2 — LABEL ENCODING APRÈS SPLIT
#
# Label Encoding choisi car :
#   - XGBoost et Random Forest gèrent nativement les entiers
#   - Les arbres splitent sur seuils → pas d'ordre imposé
#   - One-Hot crée trop de colonnes sparse inutiles pour les arbres
#
# Pour Logistic Regression :
#   - LR peut interpréter les entiers comme ordonnés
#   - Mais l'impact reste faible sur des variables à 2-6 classes
#   - Acceptable pour un PFE
#
# SMOTENC gère correctement les colonnes catégorielles encodées
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 2 — LABEL ENCODING (fit sur train uniquement)")
print("=" * 60)

encoders = {}

for col in cols_cat:
    le = LabelEncoder()
    le.fit(X_train[col])
    classes_train = set(le.classes_)

    X_train[col] = le.transform(X_train[col])

    nb_inconnus = X_test[col].apply(lambda x: x not in classes_train).sum()
    if nb_inconnus > 0:
        print(f"  ⚠️  {col} : {nb_inconnus} valeurs inconnues → remplacées")
        X_test[col] = X_test[col].apply(
            lambda x: x if x in classes_train else le.classes_[0]
        )
    X_test[col] = le.transform(X_test[col])

    encoders[col] = le
    print(f"✅ {col:35s} | {len(le.classes_)} classes : {list(le.classes_)}")

assert X_train.select_dtypes(include=['object']).shape[1] == 0, "❌ Catégorielles restantes"
assert X_test.select_dtypes(include=['object']).shape[1] == 0,  "❌ Catégorielles restantes"
print(f"\n✅ Aucune colonne catégorielle restante")

os.makedirs('models', exist_ok=True)
with open('models/label_encoders.pkl', 'wb') as f:
    pickle.dump(encoders, f)
print(f"✅ Encodeurs sauvegardés : models/label_encoders.pkl")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 3 — SMOTENC SUR TRAIN UNIQUEMENT
#
# SMOTENC au lieu de SMOTE car :
#   - SMOTE crée des valeurs synthétiques continues
#   - Pour CODE_GENDER : peut créer 0.5 → invalide
#   - SMOTENC gère séparément numériques et catégorielles
#   - Catégorielles : synthèse par vote majoritaire des voisins
#   - Numériques : interpolation classique SMOTE
#
# Ratio 80/20 au lieu de 50/50 car :
#   - 50/50 trop agressif → modèle perd la réalité métier
#   - 80/20 = classe 1 passe de 8% à ~20%
#   - Plus proche de la réalité bancaire
#   - Évite sur-apprentissage de la classe minoritaire
#
# JAMAIS sur le test — test garde la vraie distribution
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 3 — SMOTENC (train uniquement — ratio 80/20)")
print("=" * 60)

print(f"Avant SMOTENC :")
print(f"  Classe 0 : {(y_train==0).sum():,} ({(y_train==0).mean():.1%})")
print(f"  Classe 1 : {(y_train==1).sum():,} ({(y_train==1).mean():.1%})")
print(f"  Total    : {len(y_train):,}")

# Indices des colonnes catégorielles dans X_train
# SMOTENC a besoin de savoir quelles colonnes sont catégorielles
cat_indices = [X_train.columns.get_loc(col) for col in cols_cat]
print(f"\nIndices colonnes catégorielles : {cat_indices}")
print(f"Application SMOTENC en cours...")

# Ratio 80/20 :
# sampling_strategy = nb_classe1_cible / nb_classe0
# On veut : classe1 = 20% du total
# classe0 = 226148 (fixe)
# classe1_cible = 226148 * (20/80) = 56537
nb_classe0 = (y_train == 0).sum()
nb_classe1_cible = int(nb_classe0 * (20 / 80))
sampling_strategy = nb_classe1_cible / nb_classe0

print(f"  Classe 0 cible : {nb_classe0:,}")
print(f"  Classe 1 cible : {nb_classe1_cible:,}")
print(f"  Ratio cible    : {nb_classe1_cible/(nb_classe0+nb_classe1_cible):.1%}")

smotenc = SMOTENC(
    categorical_features=cat_indices,
    sampling_strategy=sampling_strategy,
    random_state=42,
    k_neighbors=5
)
X_train_bal, y_train_bal = smotenc.fit_resample(X_train, y_train)

X_train_bal = pd.DataFrame(X_train_bal, columns=X_train.columns)
y_train_bal = pd.Series(y_train_bal, name='TARGET')

# Arrondir les colonnes catégorielles (SMOTENC peut donner des décimales)
for col in cols_cat:
    X_train_bal[col] = X_train_bal[col].round().astype(int)

print(f"\nAprès SMOTENC :")
print(f"  Classe 0 : {(y_train_bal==0).sum():,} ({(y_train_bal==0).mean():.1%})")
print(f"  Classe 1 : {(y_train_bal==1).sum():,} ({(y_train_bal==1).mean():.1%})")
print(f"  Total    : {len(y_train_bal):,}")

print(f"\nTest — INTACT :")
print(f"  Classe 0 : {(y_test==0).sum():,} ({(y_test==0).mean():.1%})")
print(f"  Classe 1 : {(y_test==1).sum():,} ({(y_test==1).mean():.1%})")
print(f"  Total    : {len(y_test):,}")

# ══════════════════════════════════════════════════════════════════
# VÉRIFICATION FINALE
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("VÉRIFICATION FINALE")
print("=" * 60)

assert X_train.shape[1] == X_test.shape[1],       "❌ Colonnes train/test différentes"
assert X_train_bal.shape[1] == X_train.shape[1],  "❌ Colonnes SMOTENC incorrectes"
assert len(y_train_bal) == len(X_train_bal),       "❌ Tailles X/y incohérentes"
assert X_train.isnull().sum().sum() == 0,          "❌ NaN dans X_train"
assert X_test.isnull().sum().sum() == 0,           "❌ NaN dans X_test"
assert X_train_bal.isnull().sum().sum() == 0,      "❌ NaN dans X_train_bal"
assert (y_train_bal==1).mean() > 0.15,             "❌ SMOTENC pas assez équilibré"
assert (y_test==1).mean() < 0.10,                  "❌ Test contaminé"

print(f"\n{'Dataset':<20} {'Shape':>20} {'Classe 0':>12} {'Classe 1':>12}")
print("-" * 68)
print(f"{'X_train':<20} {str(X_train.shape):>20} {(y_train==0).sum():>12,} {(y_train==1).sum():>12,}")
print(f"{'X_test':<20} {str(X_test.shape):>20} {(y_test==0).sum():>12,} {(y_test==1).sum():>12,}")
print(f"{'X_train_bal':<20} {str(X_train_bal.shape):>20} {(y_train_bal==0).sum():>12,} {(y_train_bal==1).sum():>12,}")

print(f"\n✅ TOUTES LES ASSERTIONS PASSÉES")

# ══════════════════════════════════════════════════════════════════
# SAUVEGARDE
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("SAUVEGARDE")
print("=" * 60)

os.makedirs('data', exist_ok=True)

X_train.to_csv('data/X_train.csv', index=False)
X_test.to_csv('data/X_test.csv', index=False)
y_train.to_csv('data/y_train.csv', index=False)
y_test.to_csv('data/y_test.csv', index=False)
X_train_bal.to_csv('data/X_train_bal.csv', index=False)
y_train_bal.to_csv('data/y_train_bal.csv', index=False)
# Ajouter à la fin du fichier
from sklearn.model_selection import StratifiedKFold

# Créer et sauvegarder le CV pour utilisation dans les modèles
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
with open('models/cv_stratified.pkl', 'wb') as f:
    pickle.dump(cv, f)
print(f"✅ CV stratifié sauvegardé : models/cv_stratified.pkl")

print(f"✅ X_train.csv      : {X_train.shape}")
print(f"✅ X_test.csv       : {X_test.shape}")
print(f"✅ y_train.csv      : {y_train.shape}")
print(f"✅ y_test.csv       : {y_test.shape}")
print(f"✅ X_train_bal.csv  : {X_train_bal.shape}")
print(f"✅ y_train_bal.csv  : {y_train_bal.shape}")
print(f"✅ label_encoders.pkl sauvegardé")
