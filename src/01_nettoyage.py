"""
═══════════════════════════════════════════════════════════════════
 01_nettoyage.py
 NETTOYAGE DATASET — Home Credit Default Risk
 PFE Master Data Science & IA — Al Barid Bank 2025/2026

 Input  : data/application_train.csv     (307 511 × 122)
 Output : data/application_train_clean.csv

 Étapes :
   1. Correction valeur aberrante DAYS_EMPLOYED = 365243
   2. Traitement EXT_SOURCE (flag + imputation + moyenne)
   3. Suppression colonnes NaN > 40%
   4. Suppression FLAG_DOCUMENT (2 à 21)
   5. Suppression colonnes temporelles inutiles
   6. Suppression colonnes non utilisées par ABB
   7. Imputation NaN restants
   8. Vérification finale + sauvegarde
═══════════════════════════════════════════════════════════════════
"""

import pandas as pd
import numpy as np
import os

# ══════════════════════════════════════════════════════════════════
# CHARGEMENT
# ══════════════════════════════════════════════════════════════════
print("=" * 60)
print("CHARGEMENT DU DATASET")
print("=" * 60)

# Chemin du fichier
chemin = os.path.join('data', 'application_train.csv')
df = pd.read_csv(chemin)

shape_initiale = df.shape
print(f"Shape initiale  : {df.shape}")
print(f"SK_ID_CURR      : ✅ Conservé ({df['SK_ID_CURR'].nunique():,} clients)")
print(f"TARGET          : ✅ Conservé")
print(f"  → Bons payeurs (0) : {(df['TARGET']==0).sum():,} ({(df['TARGET']==0).mean():.1%})")
print(f"  → Défauts     (1) : {(df['TARGET']==1).sum():,} ({(df['TARGET']==1).mean():.1%})")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 1 — CORRECTION DAYS_EMPLOYED = 365243
# 365243 = code interne Home Credit = client sans emploi stable
# Remplacer par NaN pour imputation propre à l'étape 7
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 1 — CORRECTION DAYS_EMPLOYED")
print("=" * 60)

nb_aberrants = (df['DAYS_EMPLOYED'] == 365243).sum()
df['DAYS_EMPLOYED'] = df['DAYS_EMPLOYED'].replace(365243, np.nan)
print(f"✅ Valeur aberrante 365243 → NaN")
print(f"   Lignes corrigées : {nb_aberrants:,} ({nb_aberrants/len(df):.1%})")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 2 — TRAITEMENT EXT_SOURCE
# EXT_SOURCE_1 : 56.4% NaN — trop pour supprimer directement
# Solution :
#   a) Créer flag_ext1_disponible AVANT d'imputer
#   b) Imputer EXT_SOURCE_1 par médiane de EXT_SOURCE_2
#   c) Imputer EXT_SOURCE_3 par médiane de EXT_SOURCE_2
#   d) Imputer EXT_SOURCE_2 par médiane de EXT_SOURCE_3
#   e) Créer EXT_SOURCE_MEAN = moyenne des 3
#   f) Supprimer EXT_SOURCE_1 (info capturée dans MEAN et flag)
#   g) Renommer EXT_SOURCE_2 → SKIP_SCORE_1
#      Renommer EXT_SOURCE_3 → SKIP_SCORE_2
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 2 — TRAITEMENT EXT_SOURCE → SKIP_SCORE")
print("=" * 60)

print(f"NaN EXT_SOURCE_1 : {df['EXT_SOURCE_1'].isna().sum():,} ({df['EXT_SOURCE_1'].isna().mean():.1%})")
print(f"NaN EXT_SOURCE_2 : {df['EXT_SOURCE_2'].isna().sum():,} ({df['EXT_SOURCE_2'].isna().mean():.1%})")
print(f"NaN EXT_SOURCE_3 : {df['EXT_SOURCE_3'].isna().sum():,} ({df['EXT_SOURCE_3'].isna().mean():.1%})")

# a) Flag absence EXT_SOURCE_1 AVANT imputation
df['flag_ext1_disponible'] = df['EXT_SOURCE_1'].notna().astype(int)
print(f"\n✅ flag_ext1_disponible créé")
print(f"   Clients AVEC score externe 1    : {df['flag_ext1_disponible'].sum():,} ({df['flag_ext1_disponible'].mean():.1%})")
print(f"   Clients SANS score externe 1    : {(df['flag_ext1_disponible']==0).sum():,} ({(df['flag_ext1_disponible']==0).mean():.1%})")

# b) Imputer EXT_SOURCE_1 vide → médiane de EXT_SOURCE_2
mediane_ext2 = df['EXT_SOURCE_2'].median()
df['EXT_SOURCE_1'] = df['EXT_SOURCE_1'].fillna(mediane_ext2)
print(f"\n✅ EXT_SOURCE_1 imputé par médiane EXT_SOURCE_2 ({mediane_ext2:.4f})")

# c) Imputer EXT_SOURCE_3 vide → médiane de EXT_SOURCE_2
mediane_ext2_v2 = df['EXT_SOURCE_2'].median()
df['EXT_SOURCE_3'] = df['EXT_SOURCE_3'].fillna(mediane_ext2_v2)
print(f"✅ EXT_SOURCE_3 imputé par médiane EXT_SOURCE_2 ({mediane_ext2_v2:.4f})")

# d) Imputer EXT_SOURCE_2 vide → médiane de EXT_SOURCE_3
mediane_ext3 = df['EXT_SOURCE_3'].median()
df['EXT_SOURCE_2'] = df['EXT_SOURCE_2'].fillna(mediane_ext3)
print(f"✅ EXT_SOURCE_2 imputé par médiane EXT_SOURCE_3 ({mediane_ext3:.4f})")

# e) Créer la moyenne des 3 sources
df['EXT_SOURCE_MEAN'] = df[['EXT_SOURCE_1',
                              'EXT_SOURCE_2',
                              'EXT_SOURCE_3']].mean(axis=1).round(4)
print(f"✅ EXT_SOURCE_MEAN créé (moyenne des 3 sources)")
print(f"   Moyenne : {df['EXT_SOURCE_MEAN'].mean():.4f} | NaN : {df['EXT_SOURCE_MEAN'].isna().sum()}")

# f) Supprimer EXT_SOURCE_1
df.drop(columns=['EXT_SOURCE_1'], inplace=True)
print(f"✅ EXT_SOURCE_1 supprimée (info capturée dans MEAN et flag)")

# g) Renommer EXT_SOURCE_2 et 3
df.rename(columns={
    'EXT_SOURCE_2': 'SKIP_SCORE_1',
    'EXT_SOURCE_3': 'SKIP_SCORE_2'
}, inplace=True)
print(f"✅ EXT_SOURCE_2 → SKIP_SCORE_1")
print(f"✅ EXT_SOURCE_3 → SKIP_SCORE_2")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 3 — SUPPRESSION COLONNES NaN > 40%
# Principalement les colonnes bâtiment
# OWN_CAR_AGE (65.9% NaN) aussi supprimée ici
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 3 — SUPPRESSION COLONNES NaN > 40%")
print("=" * 60)

# Liste explicite des colonnes bâtiment à supprimer
cols_batiment = [
    # Groupe AVG
    'APARTMENTS_AVG', 'BASEMENTAREA_AVG', 'YEARS_BEGINEXPLUATATION_AVG',
    'YEARS_BUILD_AVG', 'COMMONAREA_AVG', 'ELEVATORS_AVG', 'ENTRANCES_AVG',
    'FLOORSMAX_AVG', 'FLOORSMIN_AVG', 'LANDAREA_AVG', 'LIVINGAPARTMENTS_AVG',
    'LIVINGAREA_AVG', 'NONLIVINGAPARTMENTS_AVG', 'NONLIVINGAREA_AVG',
    # Groupe MODE
    'APARTMENTS_MODE', 'BASEMENTAREA_MODE', 'YEARS_BEGINEXPLUATATION_MODE',
    'YEARS_BUILD_MODE', 'COMMONAREA_MODE', 'ELEVATORS_MODE', 'ENTRANCES_MODE',
    'FLOORSMAX_MODE', 'FLOORSMIN_MODE', 'LANDAREA_MODE', 'LIVINGAPARTMENTS_MODE',
    'LIVINGAREA_MODE', 'NONLIVINGAPARTMENTS_MODE', 'NONLIVINGAREA_MODE',
    # Groupe MEDI
    'APARTMENTS_MEDI', 'BASEMENTAREA_MEDI', 'YEARS_BEGINEXPLUATATION_MEDI',
    'YEARS_BUILD_MEDI', 'COMMONAREA_MEDI', 'ELEVATORS_MEDI', 'ENTRANCES_MEDI',
    'FLOORSMAX_MEDI', 'FLOORSMIN_MEDI', 'LANDAREA_MEDI', 'LIVINGAPARTMENTS_MEDI',
    'LIVINGAREA_MEDI', 'NONLIVINGAPARTMENTS_MEDI', 'NONLIVINGAREA_MEDI',
    # Autres bâtiment
    'FONDKAPREMONT_MODE', 'HOUSETYPE_MODE', 'TOTALAREA_MODE',
    'WALLSMATERIAL_MODE', 'EMERGENCYSTATE_MODE',
    # OWN_CAR_AGE (65.9% NaN)
    'OWN_CAR_AGE',
]

cols_present = [c for c in cols_batiment if c in df.columns]
print(f"Colonnes à supprimer : {len(cols_present)}")
nan_rates = df[cols_present].isnull().mean().sort_values(ascending=False)
print(f"\nTaux NaN (Top 5) :")
print(nan_rates.head(5).round(3).to_string())

df.drop(columns=cols_present, inplace=True)
print(f"\n✅ {len(cols_present)} colonnes bâtiment supprimées")
print(f"   Raison : NaN > 40% — décrivent le bâtiment pas la solvabilité")

# Vérification automatique — s'assurer qu'il ne reste pas d'autres > 40%
nan_restant = df.isnull().mean()
cols_nan_restantes = nan_restant[nan_restant > 0.40]
if len(cols_nan_restantes) > 0:
    print(f"\n⚠️  Colonnes restantes avec NaN > 40% :")
    print(cols_nan_restantes.to_string())
    df.drop(columns=cols_nan_restantes.index.tolist(), inplace=True)
    print(f"   → Supprimées automatiquement : {len(cols_nan_restantes)}")
else:
    print(f"\n✅ Aucune autre colonne avec NaN > 40%")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 4 — SUPPRESSION FLAG_DOCUMENT (2 à 21)
# Variance quasi nulle + non interprétables
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 4 — SUPPRESSION FLAG_DOCUMENT")
print("=" * 60)

flag_doc_cols = [c for c in df.columns if 'FLAG_DOCUMENT' in c]
print(f"Colonnes FLAG_DOCUMENT trouvées : {len(flag_doc_cols)}")
print("\nVariance de chaque FLAG_DOCUMENT :")
for col in flag_doc_cols:
    v = df[col].var()
    pct_zeros = (df[col] == 0).mean()
    print(f"  {col:25s} | variance={v:.5f} | {pct_zeros:.1%} de zéros")

df.drop(columns=flag_doc_cols, inplace=True)
print(f"\n✅ {len(flag_doc_cols)} colonnes FLAG_DOCUMENT supprimées")
print(f"   Raison : variance quasi nulle + non interprétables")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 5 — SUPPRESSION COLONNES TEMPORELLES INUTILES
# WEEKDAY et HOUR n'ont aucun lien avec la solvabilité
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 5 — SUPPRESSION COLONNES TEMPORELLES")
print("=" * 60)

cols_temp = ['WEEKDAY_APPR_PROCESS_START', 'HOUR_APPR_PROCESS_START']
cols_temp_present = [c for c in cols_temp if c in df.columns]
df.drop(columns=cols_temp_present, inplace=True)
print(f"✅ Supprimées : {cols_temp_present}")
print(f"   Raison : jour/heure de soumission ≠ solvabilité")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 6 — SUPPRESSION COLONNES NON UTILISÉES PAR ABB
# Basé sur le PDF COLONNE_DECIDE et les modèles ABB officiels
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 6 — SUPPRESSION COLONNES NON ABB")
print("=" * 60)

cols_non_abb = [
    # Non utilisées dans modèles ABB
    'NAME_TYPE_SUITE',
    'NAME_EDUCATION_TYPE',
    'NAME_FAMILY_STATUS',
    'NAME_HOUSING_TYPE',
    'NAME_CONTRACT_TYPE',      # remplacé par type_credit (formulaire)
    'REGION_POPULATION_RELATIVE',
    'DAYS_ID_PUBLISH',

    # Flags contact — non utilisés ABB
    'FLAG_MOBIL',
    'FLAG_EMP_PHONE',
    'FLAG_WORK_PHONE',
    'FLAG_CONT_MOBILE',
    'FLAG_PHONE',
    'FLAG_EMAIL',

    # Patrimoine binaire — non utilisés ABB
    'FLAG_OWN_CAR',
    'FLAG_OWN_REALTY',

    # Ratings région — non utilisés ABB
    'REGION_RATING_CLIENT',
    'REGION_RATING_CLIENT_W_CITY',

    # Colonnes géographiques — non utilisées ABB
    'REG_REGION_NOT_LIVE_REGION',
    'REG_REGION_NOT_WORK_REGION',
    'LIVE_REGION_NOT_WORK_REGION',
    'REG_CITY_NOT_LIVE_CITY',
    'REG_CITY_NOT_WORK_CITY',
    'LIVE_CITY_NOT_WORK_CITY',

    # Cercle social — non utilisé ABB
    'OBS_30_CNT_SOCIAL_CIRCLE',
    'DEF_30_CNT_SOCIAL_CIRCLE',
    'OBS_60_CNT_SOCIAL_CIRCLE',
    'DEF_60_CNT_SOCIAL_CIRCLE',
    'DAYS_LAST_PHONE_CHANGE',

    # Bureau crédit — non utilisé ABB
    'AMT_REQ_CREDIT_BUREAU_HOUR',
    'AMT_REQ_CREDIT_BUREAU_DAY',
    'AMT_REQ_CREDIT_BUREAU_WEEK',
    'AMT_REQ_CREDIT_BUREAU_MON',
    'AMT_REQ_CREDIT_BUREAU_QRT',
    'AMT_REQ_CREDIT_BUREAU_YEAR',
]

cols_non_abb_present = [c for c in cols_non_abb if c in df.columns]
df.drop(columns=cols_non_abb_present, inplace=True)
print(f"✅ {len(cols_non_abb_present)} colonnes non ABB supprimées")
print(f"   Basé sur PDF COLONNE_DECIDE et modèles officiels ABB")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 7 — IMPUTATION NaN RESTANTS
# Numériques  → médiane
# Catégorielles → mode
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 7 — IMPUTATION NaN RESTANTS")
print("=" * 60)

nan_avant = df.isnull().sum()
nan_avant = nan_avant[nan_avant > 0].sort_values(ascending=False)
print(f"Colonnes avec NaN restants : {len(nan_avant)}")

if len(nan_avant) > 0:
    print("\nDétail :")
    for col, nb in nan_avant.items():
        pct = nb / len(df) * 100
        dtype = df[col].dtype
        strategie = 'médiane' if dtype in [np.float64, np.int64] else 'mode'
        print(f"  {col:35s} | {nb:6,} NaN ({pct:.2f}%) | {strategie}")

# Imputation numériques → médiane
nb_imp_num = 0
for col in df.select_dtypes(include=[np.number]).columns:
    if df[col].isnull().sum() > 0:
        df[col] = df[col].fillna(df[col].median())
        nb_imp_num += 1

# Imputation catégorielles → mode
nb_imp_cat = 0
for col in df.select_dtypes(include=['object']).columns:
    if df[col].isnull().sum() > 0:
        df[col] = df[col].fillna(df[col].mode()[0])
        nb_imp_cat += 1

print(f"\n✅ Variables numériques imputées par médiane : {nb_imp_num}")
print(f"✅ Variables catégorielles imputées par mode  : {nb_imp_cat}")
print(f"✅ NaN restants après imputation : {df.isnull().sum().sum()}")

# ══════════════════════════════════════════════════════════════════
# VÉRIFICATION FINALE
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("RÉSUMÉ FINAL DU NETTOYAGE")
print("=" * 60)

print(f"\n{'Critère':<40} {'Avant':>10} {'Après':>10}")
print("-" * 62)
print(f"{'Nombre de lignes':<40} {shape_initiale[0]:>10,} {df.shape[0]:>10,}")
print(f"{'Nombre de colonnes':<40} {shape_initiale[1]:>10} {df.shape[1]:>10}")
print(f"{'Colonnes supprimées':<40} {shape_initiale[1]-df.shape[1]:>10}")
print(f"{'NaN restants':<40} {'—':>10} {df.isnull().sum().sum():>10}")
print(f"{'Doublons':<40} {'—':>10} {df.duplicated().sum():>10}")

print(f"\nColonnes conservées ({df.shape[1]}) :")
for i, col in enumerate(df.columns, 1):
    print(f"  {i:2}. {col}")

print(f"\nDistribution TARGET :")
print(f"  Bons payeurs (0) : {(df['TARGET']==0).sum():,} ({(df['TARGET']==0).mean():.1%})")
print(f"  Défauts     (1) : {(df['TARGET']==1).sum():,} ({(df['TARGET']==1).mean():.1%})")

# ══════════════════════════════════════════════════════════════════
# SAUVEGARDE
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("SAUVEGARDE")
print("=" * 60)

output_path = os.path.join('data', 'application_train_clean.csv')
df.to_csv(output_path, index=False)
print(f"✅ Fichier sauvegardé : {output_path}")
print(f"   {df.shape[0]:,} lignes × {df.shape[1]} colonnes")
print(f"   Mémoire : {df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")
