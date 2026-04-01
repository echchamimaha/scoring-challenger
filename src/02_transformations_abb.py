"""
═══════════════════════════════════════════════════════════════════
 02_transformations_abb.py
 TRANSFORMATIONS + ADAPTATIONS ABB — VERSION FINALE v5
 PFE Master Data Science & IA — Al Barid Bank 2025/2026

 Input  : data/application_train_clean.csv  (20 colonnes)
 Output : data/application_train_abb.csv    (24 colonnes)

 CORRECTION MAJEURE v5 :
   Conversion COMPLÈTE en MAD dès le début du fichier
   TOUTES les colonnes AMT sont converties × 10 en MAD
   Comme ça tout le dataset est cohérent — pas de mélange
   unités Home Credit / MAD dans les calculs suivants

   AMT_INCOME_TOTAL × 10 → en MAD
   AMT_CREDIT       × 10 → en MAD
   AMT_ANNUITY      × 10 → en MAD
   AMT_GOODS_PRICE  × 10 → en MAD

 Après conversion, les formules deviennent :
   revenu_mensuel_MAD = AMT_INCOME_TOTAL / 12 (déjà en MAD)
   mensualite_reelle  = AMT_ANNUITY / 12      (déjà en MAD)
   duree_credit_mois  = AMT_CREDIT / mensualite_reelle
   charges_en_cours   = mensualite_reelle × 0.30

 Sources officielles :
   - ABB_SCORING_RATING_LOT1_V25_10_2023.xlsx
   - Chatbot Moustachar-e Barid Bank
   - Spécifications Fonctionnelles Barid Bank V3.0
   - Responsable Barid Bank (durée max = 300 mois)
═══════════════════════════════════════════════════════════════════
"""

import pandas as pd
import numpy as np
import os

# ══════════════════════════════════════════════════════════════════
# CHARGEMENT
# ══════════════════════════════════════════════════════════════════
print("=" * 60)
print("CHARGEMENT")
print("=" * 60)

chemin = os.path.join('data', 'application_train_clean.csv')
df = pd.read_csv(chemin)
print(f"Shape initiale : {df.shape}")
print(f"Colonnes : {df.columns.tolist()}")

cols_requises = [
    'DAYS_BIRTH', 'DAYS_EMPLOYED', 'DAYS_REGISTRATION',
    'AMT_INCOME_TOTAL', 'AMT_CREDIT', 'AMT_ANNUITY', 'AMT_GOODS_PRICE',
    'NAME_INCOME_TYPE', 'OCCUPATION_TYPE', 'ORGANIZATION_TYPE',
    'flag_no_job'
]
manquantes = [c for c in cols_requises if c not in df.columns]
if manquantes:
    raise ValueError(f"❌ Colonnes manquantes : {manquantes}")
print(f"✅ Toutes les colonnes requises présentes")

# ══════════════════════════════════════════════════════════════════
# CONVERSION GLOBALE EN MAD — PREMIÈRE CHOSE
# 1 unité Home Credit ≈ 10 MAD (taux de conversion proxy)
# On convertit TOUTES les colonnes AMT en une seule fois
# Comme ça AUCUN mélange possible dans les calculs suivants
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("CONVERSION GLOBALE EN MAD (× 10)")
print("=" * 60)

cols_amt = ['AMT_INCOME_TOTAL', 'AMT_CREDIT', 'AMT_ANNUITY', 'AMT_GOODS_PRICE']

for col in cols_amt:
    avant = df[col].median()
    df[col] = (df[col] * 10).round(0)
    apres = df[col].median()
    print(f"✅ {col:25s} | médiane avant: {avant:>12,.0f} → après: {apres:>14,.0f} MAD")

print(f"\n✅ Toutes les colonnes AMT sont maintenant en MAD")
print(f"   Aucun mélange possible dans les calculs suivants")

# ══════════════════════════════════════════════════════════════════
# T1 — DAYS_BIRTH → age_ans
# Formule : -DAYS_BIRTH / 365
# Règle éligibilité Barid Bank : 20 à 60 ans
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T1 — DAYS_BIRTH → age_ans")
print("=" * 60)

df['age_ans'] = (-df['DAYS_BIRTH'] / 365).astype(int)
df.drop(columns=['DAYS_BIRTH'], inplace=True)

print(f"✅ age_ans | Min:{df['age_ans'].min()} | Max:{df['age_ans'].max()} | Moy:{df['age_ans'].mean():.1f}")
assert df['age_ans'].isna().sum() == 0
assert df['age_ans'].min() >= 18

# ══════════════════════════════════════════════════════════════════
# T2 — DAYS_EMPLOYED → anciennete_emploi_ans
# 365243 déjà → 0 au nettoyage + flag_no_job créé
# Variable I-04 (immo) et C-04 (conso) ABB
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T2 — DAYS_EMPLOYED → anciennete_emploi_ans")
print("=" * 60)

df['anciennete_emploi_ans'] = (
    (-df['DAYS_EMPLOYED']) / 365
).clip(lower=0).round(2)
df.drop(columns=['DAYS_EMPLOYED'], inplace=True)

print(f"✅ anciennete_emploi_ans | Min:{df['anciennete_emploi_ans'].min()} | Max:{df['anciennete_emploi_ans'].max():.1f} | NaN:{df['anciennete_emploi_ans'].isna().sum()}")
print(f"   flag_no_job : {df['flag_no_job'].sum():,} clients sans emploi stable")
assert df['anciennete_emploi_ans'].min() >= 0

# ══════════════════════════════════════════════════════════════════
# T3 — DAYS_REGISTRATION → anciennete_bancaire_ans
# Variable I-03 (immo) et C-05 (conso) ABB
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T3 — DAYS_REGISTRATION → anciennete_bancaire_ans")
print("=" * 60)

df['anciennete_bancaire_ans'] = (
    (-df['DAYS_REGISTRATION']) / 365
).clip(lower=0).round(2)
df.drop(columns=['DAYS_REGISTRATION'], inplace=True)

print(f"✅ anciennete_bancaire_ans | Min:{df['anciennete_bancaire_ans'].min()} | Max:{df['anciennete_bancaire_ans'].max():.1f} | Moy:{df['anciennete_bancaire_ans'].mean():.2f}")
assert df['anciennete_bancaire_ans'].min() >= 0

# ══════════════════════════════════════════════════════════════════
# T4 — revenu_mensuel_MAD
# AMT_INCOME_TOTAL est déjà en MAD après conversion globale
# Formule : AMT_INCOME_TOTAL / 12 (plus besoin de × 10)
# Clipping P99 pour supprimer outliers extrêmes
# Variable I-02 (immo) et C-07 (conso) ABB
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T4 — revenu_mensuel_MAD")
print("=" * 60)

df['revenu_mensuel_MAD'] = (df['AMT_INCOME_TOTAL'] / 12).round(0)

print(f"Avant clipping → Max : {df['revenu_mensuel_MAD'].max():,.0f} MAD")

seuil_p99 = df['revenu_mensuel_MAD'].quantile(0.99)
df['revenu_mensuel_MAD'] = df['revenu_mensuel_MAD'].clip(upper=seuil_p99).round(0)

print(f"Seuil P99 : {seuil_p99:,.0f} MAD")
print(f"✅ revenu_mensuel_MAD | Min:{df['revenu_mensuel_MAD'].min():,.0f} | Max:{df['revenu_mensuel_MAD'].max():,.0f} | Med:{df['revenu_mensuel_MAD'].median():,.0f}")
assert df['revenu_mensuel_MAD'].min() >= 0
assert df['revenu_mensuel_MAD'].isna().sum() == 0

# ══════════════════════════════════════════════════════════════════
# T5 — duree_credit_mois
# AMT_CREDIT et AMT_ANNUITY sont déjà en MAD après conversion
# AMT_ANNUITY = annuité ANNUELLE → mensualité = AMT_ANNUITY / 12
# Formule : AMT_CREDIT / (AMT_ANNUITY / 12)
# Max = 300 mois confirmé par responsable Barid Bank
# Variable I-01 (immo) et C-06 (conso) ABB
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T5 — duree_credit_mois")
print("=" * 60)

# Mensualité réelle en MAD = annuité annuelle MAD / 12
# Conservée pour T6
mensualite_reelle_MAD = df['AMT_ANNUITY'] / 12

df['duree_credit_mois'] = (
    df['AMT_CREDIT'] / mensualite_reelle_MAD
).round(0).clip(lower=6, upper=300).astype(int)

print(f"✅ duree_credit_mois | Min:{df['duree_credit_mois'].min()} | Max:{df['duree_credit_mois'].max()} | Med:{df['duree_credit_mois'].median():.0f}")
print(f"\nVérification 5 lignes (tout en MAD) :")
verif = pd.DataFrame({
    'AMT_CREDIT_MAD'       : df['AMT_CREDIT'].head().values,
    'AMT_ANNUITY_MAD'      : df['AMT_ANNUITY'].head().values,
    'mensualite_reelle_MAD': mensualite_reelle_MAD.head().round(1).values,
    'duree_mois'           : df['duree_credit_mois'].head().values
})
print(verif.to_string())
assert df['duree_credit_mois'].min() >= 6
assert df['duree_credit_mois'].max() <= 300

# ══════════════════════════════════════════════════════════════════
# T6 — charges_en_cours_MAD
# AMT_ANNUITY déjà en MAD après conversion globale
# Formule : mensualite_reelle_MAD × 0.30
# (plus besoin de × 10 — déjà en MAD)
# × 0.30 = proxy 30% charges existantes
# ⚠️ Proxy — en production : données SKIP BKAM
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T6 — charges_en_cours_MAD")
print("=" * 60)

df['charges_en_cours_MAD'] = (
    mensualite_reelle_MAD * 0.30
).round(0)

print(f"✅ charges_en_cours_MAD | Min:{df['charges_en_cours_MAD'].min():,.0f} | Max:{df['charges_en_cours_MAD'].max():,.0f} | Med:{df['charges_en_cours_MAD'].median():,.0f}")
print(f"   ⚠️  Proxy — en production : données SKIP BKAM")
assert df['charges_en_cours_MAD'].min() >= 0

# ══════════════════════════════════════════════════════════════════
# T7 — csp_abb (Variable I-07 ABB)
# G33 = revenus stables | G34 = revenus variables
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T7 — csp_abb (Variable I-07 ABB)")
print("=" * 60)

G33_income = {
    'State servant'  : 'G33_Fonctionnaires',
    'Pensioner'      : 'G33_Retraites',
    'Working'        : 'G33_Employes_Ouvriers',
    'Unemployed'     : 'G33_Autres',
    'Student'        : 'G33_Autres',
    'Maternity leave': 'G33_Autres',
}
G34_income = {
    'Commercial associate': 'G34_Commercants',
    'Businessman'         : 'G34_Commercants',
    'Self-employed'       : 'G34_Professions_liberales',
}
MILITAIRES = {'Security staff', 'Police', 'Military', 'Guard'}

def assign_csp_abb(row):
    income = str(row.get('NAME_INCOME_TYPE', ''))
    occup  = str(row.get('OCCUPATION_TYPE',  '')).strip()
    if income in G34_income:
        return G34_income[income]
    if income == 'Working':
        return 'G33_Militaires' if occup in MILITAIRES else 'G33_Employes_Ouvriers'
    if income in G33_income:
        return G33_income[income]
    return 'G33_Autres'

df['csp_abb'] = df.apply(assign_csp_abb, axis=1)
print(f"✅ csp_abb")
print(df['csp_abb'].value_counts().to_string())
assert df['csp_abb'].isna().sum() == 0

# ══════════════════════════════════════════════════════════════════
# T8 — profession_groupe_immo (Variable I-08 ABB)
# G35 = qualifiées | G36 = moins qualifiées + Unknown
# Exact match — pas contains
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T8 — profession_groupe_immo (Variable I-08 ABB)")
print("=" * 60)

G35 = {
    'Managers', 'Core staff', 'High skill tech staff',
    'Medicine staff', 'Accountants', 'HR staff',
    'IT staff', 'Secretaries', 'Realty agents',
    'Private service staff'
}
G36 = {
    'Laborers', 'Drivers', 'Sales staff', 'Cooking staff',
    'Security staff', 'Cleaning staff', 'Low-skill Laborers',
    'Waiters/barmen staff', 'Unknown'
}

def assign_profession_immo(occup):
    occup = str(occup).strip()
    if occup in G35:
        return 'G35_Professions_specifiques'
    return 'G36_Inactifs_Artisans'

df['profession_groupe_immo'] = df['OCCUPATION_TYPE'].apply(assign_profession_immo)
print(f"✅ profession_groupe_immo")
print(df['profession_groupe_immo'].value_counts().to_string())
assert df['profession_groupe_immo'].isna().sum() == 0

# ══════════════════════════════════════════════════════════════════
# T9 — profession_groupe_conso (Variable C-02 ABB)
# Groupe 1/2/3 — exact match
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T9 — profession_groupe_conso (Variable C-02 ABB)")
print("=" * 60)

GROUPE2_occup = {
    'Managers', 'Core staff', 'Accountants', 'Medicine staff',
    'IT staff', 'HR staff', 'High skill tech staff',
    'Realty agents', 'Private service staff', 'Secretaries'
}

def assign_profession_conso(row):
    income = str(row.get('NAME_INCOME_TYPE', ''))
    occup  = str(row.get('OCCUPATION_TYPE',  '')).strip()
    if income in ('State servant', 'Pensioner'):
        return 'Groupe_3'
    if income in ('Commercial associate', 'Businessman', 'Self-employed'):
        return 'Groupe_2'
    if income == 'Working':
        return 'Groupe_2' if occup in GROUPE2_occup else 'Groupe_1'
    return 'Groupe_1'

df['profession_groupe_conso'] = df.apply(assign_profession_conso, axis=1)
print(f"✅ profession_groupe_conso")
print(df['profession_groupe_conso'].value_counts().to_string())
assert df['profession_groupe_conso'].isna().sum() == 0

# ══════════════════════════════════════════════════════════════════
# T10 — activite_groupe_conso (Variable C-01 ABB)
# Groupe 1/2/3 — exact match — XNA explicite
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T10 — activite_groupe_conso (Variable C-01 ABB)")
print("=" * 60)

GROUPE1_orgs = {
    'Business Entity Type 3','Business Entity Type 2','Business Entity Type 1',
    'Trade: type 1','Trade: type 2','Trade: type 3','Trade: type 4',
    'Trade: type 5','Trade: type 6','Trade: type 7',
    'Transport: type 1','Transport: type 2','Transport: type 3','Transport: type 4',
    'Industry: type 1','Industry: type 2','Industry: type 3','Industry: type 4',
    'Industry: type 5','Industry: type 6','Industry: type 7','Industry: type 8',
    'Industry: type 9','Industry: type 10','Industry: type 11','Industry: type 12',
    'Industry: type 13','Telecom','Construction','Hotel','Restaurant',
    'Housing','Agriculture','Electricity','Advertising',
    'Realtor','Culture','Mobile','Cleaning',
}
GROUPE3_orgs = {
    'School','University','Kindergarten','Medicine','Government',
    'Military','Police','Bank','Insurance','Legal Services',
    'Religion','Security Ministries','Emergency','Postal','Security',
}
GROUPE2_explicite = {'XNA','Self-employed','Other','Services'}

def assign_activite_conso(org):
    org = str(org).strip()
    if org in GROUPE2_explicite:
        return 'Groupe_2'
    if org in GROUPE1_orgs:
        return 'Groupe_1'
    if org in GROUPE3_orgs:
        return 'Groupe_3'
    return 'Groupe_2'

df['activite_groupe_conso'] = df['ORGANIZATION_TYPE'].apply(assign_activite_conso)
print(f"✅ activite_groupe_conso")
print(df['activite_groupe_conso'].value_counts().to_string())
assert df['activite_groupe_conso'].isna().sum() == 0

# ══════════════════════════════════════════════════════════════════
# SUPPRESSION COLONNES SOURCES
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("SUPPRESSION COLONNES SOURCES")
print("=" * 60)

cols_suppr = ['NAME_INCOME_TYPE', 'OCCUPATION_TYPE', 'ORGANIZATION_TYPE']
cols_present = [c for c in cols_suppr if c in df.columns]
df.drop(columns=cols_present, inplace=True)
print(f"✅ Supprimées : {cols_present}")
print(f"   Conservées (en MAD) : AMT_INCOME_TOTAL, AMT_CREDIT, AMT_ANNUITY, AMT_GOODS_PRICE")

# ══════════════════════════════════════════════════════════════════
# VÉRIFICATION FINALE
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("VÉRIFICATION FINALE")
print("=" * 60)

assert df.isnull().sum().sum() == 0
assert df.duplicated().sum() == 0
assert df.shape[0] == 307511
assert 'TARGET' in df.columns
assert 'flag_no_job' in df.columns
assert df['duree_credit_mois'].max() <= 300
assert df['anciennete_emploi_ans'].min() >= 0
assert df['AMT_CREDIT'].min() > 0, "❌ AMT_CREDIT non converti"
assert df['AMT_GOODS_PRICE'].min() > 0, "❌ AMT_GOODS_PRICE non converti"

print(f"\nShape finale    : {df.shape}")
print(f"NaN restants    : {df.isnull().sum().sum()}")
print(f"Doublons        : {df.duplicated().sum()}")

print(f"\nColonnes AMT en MAD :")
for col in ['AMT_INCOME_TOTAL','AMT_CREDIT','AMT_ANNUITY','AMT_GOODS_PRICE']:
    print(f"  {col:25s} | Med: {df[col].median():>15,.0f} MAD")

print(f"\nColonnes finales ({df.shape[1]}) :")
for i, col in enumerate(df.columns, 1):
    print(f"  {i:2}. {col:35s} | {str(df[col].dtype):10s} | NaN:{df[col].isna().sum()}")

print(f"\nDistribution TARGET :")
print(f"  Bons payeurs (0) : {(df['TARGET']==0).sum():,} ({(df['TARGET']==0).mean():.1%})")
print(f"  Défauts     (1) : {(df['TARGET']==1).sum():,} ({(df['TARGET']==1).mean():.1%})")

print(f"\n✅ TOUTES LES ASSERTIONS PASSÉES — TOUT EN MAD")

# ══════════════════════════════════════════════════════════════════
# SAUVEGARDE
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("SAUVEGARDE")
print("=" * 60)

output_path = os.path.join('data', 'application_train_abb.csv')
# Mensualité réelle en MAD
df['mensualite_reelle_MAD'] = mensualite_reelle_MAD.round(0)
print(f"✅ mensualite_reelle_MAD ajoutée | Med:{df['mensualite_reelle_MAD'].median():,.0f} MAD")
df.to_csv(output_path, index=False)
print(f"✅ Sauvegardé : {output_path}")
print(f"   {df.shape[0]:,} lignes × {df.shape[1]} colonnes")
print(f"   Mémoire : {df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")
