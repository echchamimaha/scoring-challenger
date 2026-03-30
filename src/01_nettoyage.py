"""
═══════════════════════════════════════════════════════════════════
 01_nettoyage.py
 NETTOYAGE DATASET — Home Credit Default Risk
 PFE Master Data Science & IA — Al Barid Bank 2025/2026

 Input  : data/application_train.csv        (307 511 × 122)
 Output : data/application_train_clean.csv

 CORRECTIONS v4 :
   - flag_no_job créé avant imputation DAYS_EMPLOYED
   - DAYS_EMPLOYED NaN → 0 (pas médiane)
   - OCCUPATION_TYPE NaN → 'Unknown' (pas mode)
   - Clipping P99 sur AMT_INCOME_TOTAL, AMT_CREDIT, AMT_ANNUITY

 Étapes :
   1. Correction valeur aberrante DAYS_EMPLOYED = 365243
   2. Traitement EXT_SOURCE (flag + imputation + moyenne)
   3. Suppression colonnes NaN > 40%
   4. Suppression FLAG_DOCUMENT (2 à 21)
   5. Suppression colonnes temporelles inutiles
   6. Suppression colonnes non utilisées par ABB
   7. Clipping outliers AMT
   8. Imputation NaN restants
   9. Assertions + vérification finale + sauvegarde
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

chemin = os.path.join('data', 'application_train.csv')
df = pd.read_csv(chemin)
shape_initiale = df.shape

print(f"Shape initiale  : {df.shape}")
print(f"SK_ID_CURR      : ✅ Conservé ({df['SK_ID_CURR'].nunique():,} clients)")
print(f"TARGET          :")
print(f"  Bons payeurs (0) : {(df['TARGET']==0).sum():,} ({(df['TARGET']==0).mean():.1%})")
print(f"  Défauts     (1) : {(df['TARGET']==1).sum():,} ({(df['TARGET']==1).mean():.1%})")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 1 — CORRECTION DAYS_EMPLOYED = 365243
# 365243 = code interne Home Credit = client sans emploi stable
# ≈ 1000 ans d'ancienneté → impossible
# CORRECTION v4 :
#   - flag_no_job AVANT tout traitement
#   - DAYS_EMPLOYED NaN → 0 (pas médiane)
#   - 0 = ancienneté nulle = signal "sans emploi stable"
#   - La médiane diluerait ce signal important
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 1 — CORRECTION DAYS_EMPLOYED + flag_no_job")
print("=" * 60)

# Flag AVANT remplacement
df['flag_no_job'] = (df['DAYS_EMPLOYED'] == 365243).astype(int)
nb_aberrants = df['flag_no_job'].sum()

# Remplacement 365243 → NaN → 0
df['DAYS_EMPLOYED'] = df['DAYS_EMPLOYED'].replace(365243, np.nan)
df['DAYS_EMPLOYED'] = df['DAYS_EMPLOYED'].fillna(0)

print(f"✅ flag_no_job créé AVANT remplacement")
print(f"   Clients sans emploi stable (1) : {nb_aberrants:,} ({nb_aberrants/len(df):.1%})")
print(f"✅ DAYS_EMPLOYED 365243 → 0")
print(f"   NaN restants DAYS_EMPLOYED : {df['DAYS_EMPLOYED'].isna().sum()}")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 2 — TRAITEMENT EXT_SOURCE
# EXT_SOURCE_1 : 56.4% NaN
# EXT_SOURCE_2 : 0.21% NaN — plus prédictive (-0.160)
# EXT_SOURCE_3 : 19.83% NaN — 2ème plus prédictive (-0.179)
#
# a) flag_ext1_disponible AVANT imputation
# b) EXT_SOURCE_1 NaN → médiane EXT_SOURCE_2
# c) EXT_SOURCE_3 NaN → médiane EXT_SOURCE_2
# d) EXT_SOURCE_2 NaN → médiane EXT_SOURCE_3
# e) EXT_SOURCE_MEAN = moyenne des 3
# f) Suppression EXT_SOURCE_1
# g) Renommage EXT_SOURCE_2 → SKIP_SCORE_1
#              EXT_SOURCE_3 → SKIP_SCORE_2
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 2 — TRAITEMENT EXT_SOURCE → SKIP_SCORE")
print("=" * 60)

print(f"NaN EXT_SOURCE_1 : {df['EXT_SOURCE_1'].isna().sum():,} ({df['EXT_SOURCE_1'].isna().mean():.1%})")
print(f"NaN EXT_SOURCE_2 : {df['EXT_SOURCE_2'].isna().sum():,} ({df['EXT_SOURCE_2'].isna().mean():.1%})")
print(f"NaN EXT_SOURCE_3 : {df['EXT_SOURCE_3'].isna().sum():,} ({df['EXT_SOURCE_3'].isna().mean():.1%})")

# a) Flag AVANT imputation
df['flag_ext1_disponible'] = df['EXT_SOURCE_1'].notna().astype(int)
print(f"\n✅ a) flag_ext1_disponible | avec:{df['flag_ext1_disponible'].sum():,} | sans:{(df['flag_ext1_disponible']==0).sum():,}")

# b) EXT_SOURCE_1 NaN → médiane EXT_SOURCE_2
mediane_ext2 = df['EXT_SOURCE_2'].median()
df['EXT_SOURCE_1'] = df['EXT_SOURCE_1'].fillna(mediane_ext2)
print(f"✅ b) EXT_SOURCE_1 → médiane EXT2 ({mediane_ext2:.4f})")

# c) EXT_SOURCE_3 NaN → médiane EXT_SOURCE_2
df['EXT_SOURCE_3'] = df['EXT_SOURCE_3'].fillna(mediane_ext2)
print(f"✅ c) EXT_SOURCE_3 → médiane EXT2 ({mediane_ext2:.4f})")

# d) EXT_SOURCE_2 NaN → médiane EXT_SOURCE_3
mediane_ext3 = df['EXT_SOURCE_3'].median()
df['EXT_SOURCE_2'] = df['EXT_SOURCE_2'].fillna(mediane_ext3)
print(f"✅ d) EXT_SOURCE_2 → médiane EXT3 ({mediane_ext3:.4f})")

# e) Moyenne des 3 sources complètes
df['EXT_SOURCE_MEAN'] = df[['EXT_SOURCE_1',
                              'EXT_SOURCE_2',
                              'EXT_SOURCE_3']].mean(axis=1).round(4)
print(f"✅ e) EXT_SOURCE_MEAN | moy:{df['EXT_SOURCE_MEAN'].mean():.4f} | NaN:{df['EXT_SOURCE_MEAN'].isna().sum()}")

# f) Suppression EXT_SOURCE_1
df.drop(columns=['EXT_SOURCE_1'], inplace=True)
print(f"✅ f) EXT_SOURCE_1 supprimée")

# g) Renommage
df.rename(columns={
    'EXT_SOURCE_2': 'SKIP_SCORE_1',
    'EXT_SOURCE_3': 'SKIP_SCORE_2'
}, inplace=True)
print(f"✅ g) EXT_SOURCE_2 → SKIP_SCORE_1 | EXT_SOURCE_3 → SKIP_SCORE_2")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 3 — SUPPRESSION COLONNES NaN > 40%
# Colonnes bâtiment : 49% à 70% NaN
# OWN_CAR_AGE : 65.9% NaN (FLAG_OWN_CAR binaire suffit)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 3 — SUPPRESSION COLONNES NaN > 40%")
print("=" * 60)

cols_batiment = [
    'APARTMENTS_AVG','BASEMENTAREA_AVG','YEARS_BEGINEXPLUATATION_AVG',
    'YEARS_BUILD_AVG','COMMONAREA_AVG','ELEVATORS_AVG','ENTRANCES_AVG',
    'FLOORSMAX_AVG','FLOORSMIN_AVG','LANDAREA_AVG','LIVINGAPARTMENTS_AVG',
    'LIVINGAREA_AVG','NONLIVINGAPARTMENTS_AVG','NONLIVINGAREA_AVG',
    'APARTMENTS_MODE','BASEMENTAREA_MODE','YEARS_BEGINEXPLUATATION_MODE',
    'YEARS_BUILD_MODE','COMMONAREA_MODE','ELEVATORS_MODE','ENTRANCES_MODE',
    'FLOORSMAX_MODE','FLOORSMIN_MODE','LANDAREA_MODE','LIVINGAPARTMENTS_MODE',
    'LIVINGAREA_MODE','NONLIVINGAPARTMENTS_MODE','NONLIVINGAREA_MODE',
    'APARTMENTS_MEDI','BASEMENTAREA_MEDI','YEARS_BEGINEXPLUATATION_MEDI',
    'YEARS_BUILD_MEDI','COMMONAREA_MEDI','ELEVATORS_MEDI','ENTRANCES_MEDI',
    'FLOORSMAX_MEDI','FLOORSMIN_MEDI','LANDAREA_MEDI','LIVINGAPARTMENTS_MEDI',
    'LIVINGAREA_MEDI','NONLIVINGAPARTMENTS_MEDI','NONLIVINGAREA_MEDI',
    'FONDKAPREMONT_MODE','HOUSETYPE_MODE','TOTALAREA_MODE',
    'WALLSMATERIAL_MODE','EMERGENCYSTATE_MODE',
    'OWN_CAR_AGE',
]

cols_present = [c for c in cols_batiment if c in df.columns]
df.drop(columns=cols_present, inplace=True)
print(f"✅ {len(cols_present)} colonnes bâtiment supprimées")

# Vérification automatique
nan_restant = df.isnull().mean()
cols_nan_restantes = nan_restant[nan_restant > 0.40]
if len(cols_nan_restantes) > 0:
    print(f"⚠️  Autres colonnes > 40% NaN :")
    print(cols_nan_restantes.to_string())
    df.drop(columns=cols_nan_restantes.index.tolist(), inplace=True)
else:
    print(f"✅ Aucune autre colonne > 40% NaN")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 4 — SUPPRESSION FLAG_DOCUMENT (2 à 21)
# Variance quasi nulle — non interprétables
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 4 — SUPPRESSION FLAG_DOCUMENT")
print("=" * 60)

flag_doc_cols = [c for c in df.columns if 'FLAG_DOCUMENT' in c]
df.drop(columns=flag_doc_cols, inplace=True)
print(f"✅ {len(flag_doc_cols)} FLAG_DOCUMENT supprimées")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 5 — SUPPRESSION COLONNES TEMPORELLES INUTILES
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 5 — SUPPRESSION COLONNES TEMPORELLES")
print("=" * 60)

cols_temp = ['WEEKDAY_APPR_PROCESS_START', 'HOUR_APPR_PROCESS_START']
cols_temp_present = [c for c in cols_temp if c in df.columns]
df.drop(columns=cols_temp_present, inplace=True)
print(f"✅ Supprimées : {cols_temp_present}")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 6 — SUPPRESSION COLONNES NON UTILISÉES PAR ABB
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 6 — SUPPRESSION COLONNES NON ABB")
print("=" * 60)

cols_non_abb = [
    'NAME_CONTRACT_TYPE',
    'NAME_TYPE_SUITE', 'NAME_EDUCATION_TYPE',
    'NAME_FAMILY_STATUS', 'NAME_HOUSING_TYPE',
    'REGION_POPULATION_RELATIVE', 'DAYS_ID_PUBLISH',
    'FLAG_MOBIL', 'FLAG_EMP_PHONE', 'FLAG_WORK_PHONE',
    'FLAG_CONT_MOBILE', 'FLAG_PHONE', 'FLAG_EMAIL',
    'FLAG_OWN_CAR', 'FLAG_OWN_REALTY',
    'REGION_RATING_CLIENT', 'REGION_RATING_CLIENT_W_CITY',
    'REG_REGION_NOT_LIVE_REGION', 'REG_REGION_NOT_WORK_REGION',
    'LIVE_REGION_NOT_WORK_REGION', 'REG_CITY_NOT_LIVE_CITY',
    'REG_CITY_NOT_WORK_CITY', 'LIVE_CITY_NOT_WORK_CITY',
    'OBS_30_CNT_SOCIAL_CIRCLE', 'DEF_30_CNT_SOCIAL_CIRCLE',
    'OBS_60_CNT_SOCIAL_CIRCLE', 'DEF_60_CNT_SOCIAL_CIRCLE',
    'DAYS_LAST_PHONE_CHANGE',
    'AMT_REQ_CREDIT_BUREAU_HOUR', 'AMT_REQ_CREDIT_BUREAU_DAY',
    'AMT_REQ_CREDIT_BUREAU_WEEK', 'AMT_REQ_CREDIT_BUREAU_MON',
    'AMT_REQ_CREDIT_BUREAU_QRT', 'AMT_REQ_CREDIT_BUREAU_YEAR',
]

cols_non_abb_present = [c for c in cols_non_abb if c in df.columns]
df.drop(columns=cols_non_abb_present, inplace=True)
print(f"✅ {len(cols_non_abb_present)} colonnes non ABB supprimées")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 7 — CLIPPING OUTLIERS AMT (P99)
# AMT_INCOME_TOTAL, AMT_CREDIT, AMT_ANNUITY
# Ces 3 variables sont critiques pour le calcul du TED
# Les outliers extrêmes biaiseraient le modèle
# P99 = adaptatif — pas de valeur arbitraire fixe
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 7 — CLIPPING OUTLIERS AMT (P99)")
print("=" * 60)

cols_amt = ['AMT_INCOME_TOTAL', 'AMT_CREDIT', 'AMT_ANNUITY']
for col in cols_amt:
    if col in df.columns:
        avant_max = df[col].max()
        seuil_p99 = df[col].quantile(0.99)
        df[col] = df[col].clip(upper=seuil_p99)
        print(f"✅ {col:25s} | avant max: {avant_max:>15,.0f} | P99: {seuil_p99:>15,.0f}")

# ══════════════════════════════════════════════════════════════════
# ÉTAPE 8 — IMPUTATION NaN RESTANTS
# CORRECTION v4 :
#   - OCCUPATION_TYPE NaN → 'Unknown' (pas mode)
#     31% de NaN → forcer en mode = biais massif
#     'Unknown' conserve l'incertitude + géré dans mapping T8/T9
#   - Autres catégorielles → mode
#   - Numériques → médiane (DAYS_EMPLOYED déjà traité étape 1)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ÉTAPE 8 — IMPUTATION NaN RESTANTS")
print("=" * 60)

nan_avant = df.isnull().sum()
nan_avant = nan_avant[nan_avant > 0].sort_values(ascending=False)
print(f"Colonnes avec NaN : {len(nan_avant)}")
for col, nb in nan_avant.items():
    pct = nb / len(df) * 100
    dtype = df[col].dtype
    if col == 'OCCUPATION_TYPE':
        strategie = "'Unknown' (31% NaN — pas mode)')"
    elif dtype in [np.float64, np.int64]:
        strategie = 'médiane'
    else:
        strategie = 'mode'
    print(f"  {col:40s} | {nb:6,} ({pct:.2f}%) | {strategie}")

# OCCUPATION_TYPE → 'Unknown' (traitement spécial)
if 'OCCUPATION_TYPE' in df.columns and df['OCCUPATION_TYPE'].isna().sum() > 0:
    df['OCCUPATION_TYPE'] = df['OCCUPATION_TYPE'].fillna('Unknown')
    print(f"\n✅ OCCUPATION_TYPE NaN → 'Unknown'")

# Numériques → médiane
nb_num = 0
for col in df.select_dtypes(include=[np.number]).columns:
    if df[col].isnull().sum() > 0:
        df[col] = df[col].fillna(df[col].median())
        nb_num += 1

# Autres catégorielles → mode
nb_cat = 0
for col in df.select_dtypes(include=['object']).columns:
    if df[col].isnull().sum() > 0:
        df[col] = df[col].fillna(df[col].mode()[0])
        nb_cat += 1

print(f"✅ Numériques imputées par médiane  : {nb_num}")
print(f"✅ Catégorielles imputées par mode  : {nb_cat}")
print(f"✅ NaN restants : {df.isnull().sum().sum()}")

# ══════════════════════════════════════════════════════════════════
# ASSERTIONS FINALES
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("ASSERTIONS + VÉRIFICATION FINALE")
print("=" * 60)

assert df.isnull().sum().sum() == 0,         "❌ NaN restants"
assert df.duplicated().sum() == 0,           "❌ Doublons"
assert df.shape[0] == 307511,                "❌ Lignes incorrectes"
assert 'TARGET' in df.columns,              "❌ TARGET manquante"
assert 'SK_ID_CURR' in df.columns,          "❌ SK_ID_CURR manquante"
assert 'SKIP_SCORE_1' in df.columns,        "❌ SKIP_SCORE_1 manquante"
assert 'SKIP_SCORE_2' in df.columns,        "❌ SKIP_SCORE_2 manquante"
assert 'EXT_SOURCE_MEAN' in df.columns,     "❌ EXT_SOURCE_MEAN manquante"
assert 'flag_ext1_disponible' in df.columns,"❌ flag_ext1_disponible manquant"
assert 'flag_no_job' in df.columns,         "❌ flag_no_job manquant"
assert 'EXT_SOURCE_1' not in df.columns,    "❌ EXT_SOURCE_1 doit être supprimée"
assert df['DAYS_EMPLOYED'].isna().sum() == 0,"❌ NaN dans DAYS_EMPLOYED"
assert (df['OCCUPATION_TYPE'] == 'Unknown').sum() > 0, "❌ 'Unknown' absent OCCUPATION_TYPE"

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

print(f"\n✅ TOUTES LES ASSERTIONS PASSÉES")

# ══════════════════════════════════════════════════════════════════
# SAUVEGARDE
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("SAUVEGARDE")
print("=" * 60)

output_path = os.path.join('data', 'application_train_clean.csv')
df.to_csv(output_path, index=False)
print(f"✅ Sauvegardé : {output_path}")
print(f"   {df.shape[0]:,} lignes × {df.shape[1]} colonnes")
print(f"   Mémoire : {df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")
