"""
═══════════════════════════════════════════════════════════════════
 02_transformations_abb.py
 TRANSFORMATIONS + ADAPTATIONS ABB — VERSION FINALE v4
 PFE Master Data Science & IA — Al Barid Bank 2025/2026

 Input  : data/application_train_clean.csv  (21 colonnes)
 Output : data/application_train_abb.csv    (25 colonnes)

 CORRECTIONS v4 :
   T4 — revenu_mensuel_MAD : clipping P99
   T5 — duree_credit_mois : AMT_ANNUITY/12 + max 300 mois
   T7 — csp_abb : dictionnaire exact match
   T8 — profession_groupe_immo : exact match (sets)
        else → G36 (classe prudente)
        'Unknown' → G36
   T9 — profession_groupe_conso : exact match
        'Unknown' → Groupe_1 (classe prudente)
   T10 — activite_groupe_conso : exact match
        XNA + Self-employed + Other → Groupe_2 explicite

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

# Vérification colonnes requises
cols_requises = [
    'DAYS_BIRTH', 'DAYS_EMPLOYED', 'DAYS_REGISTRATION',
    'AMT_INCOME_TOTAL', 'AMT_CREDIT', 'AMT_ANNUITY',
    'NAME_INCOME_TYPE', 'OCCUPATION_TYPE', 'ORGANIZATION_TYPE',
    'flag_no_job'
]
manquantes = [c for c in cols_requises if c not in df.columns]
if manquantes:
    raise ValueError(f"❌ Colonnes manquantes : {manquantes}")
print(f"✅ Toutes les colonnes requises présentes")

# ══════════════════════════════════════════════════════════════════
# T1 — DAYS_BIRTH → age_ans
# Formule : -DAYS_BIRTH / 365
# Règle éligibilité Barid Bank : 20 à 70 ans
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T1 — DAYS_BIRTH → age_ans")
print("=" * 60)

df['age_ans'] = (-df['DAYS_BIRTH'] / 365).astype(int)
df.drop(columns=['DAYS_BIRTH'], inplace=True)

print(f"✅ age_ans | Min:{df['age_ans'].min()} | Max:{df['age_ans'].max()} | Moy:{df['age_ans'].mean():.1f}")
assert df['age_ans'].isna().sum() == 0, "❌ NaN dans age_ans"
assert df['age_ans'].min() >= 18, "❌ Âge minimum suspect"

# ══════════════════════════════════════════════════════════════════
# T2 — DAYS_EMPLOYED → anciennete_emploi_ans
# Formule : -DAYS_EMPLOYED / 365 avec clip(0)
# 365243 déjà → 0 au nettoyage (clients sans emploi stable)
# flag_no_job déjà créé au nettoyage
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
print(f"   flag_no_job conservé : {df['flag_no_job'].sum():,} clients sans emploi stable")
assert df['anciennete_emploi_ans'].min() >= 0, "❌ Ancienneté négative"

# ══════════════════════════════════════════════════════════════════
# T3 — DAYS_REGISTRATION → anciennete_bancaire_ans
# Formule ABB : (Date dossier - Date ouverture compte) / 365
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
assert df['anciennete_bancaire_ans'].min() >= 0, "❌ Ancienneté bancaire négative"

# ══════════════════════════════════════════════════════════════════
# T4 — revenu_mensuel_MAD  ← CORRIGÉ v4
# Formule : (AMT_INCOME_TOTAL / 12) × 10  (conversion MAD)
# AMT_INCOME_TOTAL déjà clippé au P99 dans le nettoyage
# On applique aussi un clip P99 sur le résultat final
# pour éliminer tout outlier résiduel après conversion
# Variable I-02 (immo) et C-07 (conso) ABB
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T4 — revenu_mensuel_MAD (clipping P99)")
print("=" * 60)

df['revenu_mensuel_MAD'] = (
    (df['AMT_INCOME_TOTAL'] / 12) * 10
).round(0)

print(f"Avant clipping → Max : {df['revenu_mensuel_MAD'].max():,.0f} MAD")

seuil_p99 = df['revenu_mensuel_MAD'].quantile(0.99)
df['revenu_mensuel_MAD'] = df['revenu_mensuel_MAD'].clip(
    upper=seuil_p99
).round(0)

print(f"Seuil P99 : {seuil_p99:,.0f} MAD")
print(f"✅ revenu_mensuel_MAD | Min:{df['revenu_mensuel_MAD'].min():,.0f} | Max:{df['revenu_mensuel_MAD'].max():,.0f} | Med:{df['revenu_mensuel_MAD'].median():,.0f}")
assert df['revenu_mensuel_MAD'].min() >= 0, "❌ Revenu négatif"
assert df['revenu_mensuel_MAD'].isna().sum() == 0, "❌ NaN dans revenu"

# ══════════════════════════════════════════════════════════════════
# T5 — duree_credit_mois  ← CORRIGÉ v4
# AMT_ANNUITY est ANNUELLE dans Home Credit (pas mensuelle)
# Preuve : AMT_CREDIT=1 293 502 / AMT_ANNUITY=35 698 = 36 mois
# → irréaliste pour 1.3M MAD → c'est annuel
# Formule corrigée : AMT_CREDIT / (AMT_ANNUITY / 12)
# Max = 300 mois confirmé par responsable Barid Bank
# Variable I-01 (immo) et C-06 (conso) ABB
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T5 — duree_credit_mois (AMT_ANNUITY/12 + max 300)")
print("=" * 60)

# Mensualité réelle = annuité annuelle / 12
# Conservée pour T6
mensualite_reelle = df['AMT_ANNUITY'] / 12

df['duree_credit_mois'] = (
    df['AMT_CREDIT'] / mensualite_reelle
).round(0).clip(lower=6, upper=300).astype(int)

print(f"✅ duree_credit_mois | Min:{df['duree_credit_mois'].min()} | Max:{df['duree_credit_mois'].max()} | Med:{df['duree_credit_mois'].median():.0f} | Moy:{df['duree_credit_mois'].mean():.1f}")
print(f"\nVérification 5 lignes :")
verif = pd.DataFrame({
    'AMT_CREDIT'        : df['AMT_CREDIT'].head().values,
    'AMT_ANNUITY'       : df['AMT_ANNUITY'].head().values,
    'mensualite_reelle' : mensualite_reelle.head().round(1).values,
    'duree_mois'        : df['duree_credit_mois'].head().values
})
print(verif.to_string())
assert df['duree_credit_mois'].min() >= 6,   "❌ Durée < 6 mois"
assert df['duree_credit_mois'].max() <= 300, "❌ Durée > 300 mois"

# ══════════════════════════════════════════════════════════════════
# T6 — charges_en_cours_MAD
# Formule : mensualite_reelle × 10 × 0.30
# mensualite_reelle = AMT_ANNUITY / 12 (correction v4)
# × 10 = conversion MAD
# × 0.30 = proxy 30% charges existantes
# ⚠️ Proxy simplifié — en production : données SKIP BKAM
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T6 — charges_en_cours_MAD")
print("=" * 60)

df['charges_en_cours_MAD'] = (
    mensualite_reelle * 10 * 0.30
).round(0)

print(f"✅ charges_en_cours_MAD | Min:{df['charges_en_cours_MAD'].min():,.0f} | Max:{df['charges_en_cours_MAD'].max():,.0f} | Med:{df['charges_en_cours_MAD'].median():,.0f}")
print(f"   ⚠️  Proxy — en production : données SKIP BKAM")
assert df['charges_en_cours_MAD'].min() >= 0, "❌ Charges négatives"

# ══════════════════════════════════════════════════════════════════
# T7 — csp_abb (Variable I-07 ABB)
# Source : Chatbot Moustachar-e Barid Bank + fichier ABB officiel
# G33 = revenus stables : Fonctionnaires, Militaires, Retraités, Employés
# G34 = revenus variables : Professions libérales, Artisans, Commerçants
#
# Valeurs NAME_INCOME_TYPE vérifiées dans le dataset :
# Working(158774), Commercial associate(71617), Pensioner(55362),
# State servant(21703), Unemployed(22), Student(18),
# Businessman(10), Maternity leave(5)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T7 — csp_abb (Variable I-07 ABB)")
print("=" * 60)

# Mapping exact par dictionnaire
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

# Professions militaires — exact match
MILITAIRES = {'Security staff', 'Police', 'Military', 'Guard'}

def assign_csp_abb(row):
    income = str(row.get('NAME_INCOME_TYPE', ''))
    occup  = str(row.get('OCCUPATION_TYPE',  '')).strip()

    # G34 en premier — revenus variables
    if income in G34_income:
        return G34_income[income]

    # Working → détecter militaires par exact match
    if income == 'Working':
        if occup in MILITAIRES:
            return 'G33_Militaires'
        return 'G33_Employes_Ouvriers'

    # Autres G33
    if income in G33_income:
        return G33_income[income]

    # Défaut conservateur
    return 'G33_Autres'

df['csp_abb'] = df.apply(assign_csp_abb, axis=1)
print(f"✅ csp_abb")
print(df['csp_abb'].value_counts().to_string())
assert df['csp_abb'].isna().sum() == 0, "❌ NaN dans csp_abb"

# ══════════════════════════════════════════════════════════════════
# T8 — profession_groupe_immo (Variable I-08 ABB)
# Source : Feuille Feuil5 + G35 + G36 fichier ABB
#
# G35 = professions qualifiées spécifiques
# G36 = professions moins qualifiées + inconnus
#
# CORRECTIONS v4 :
# - Sets Python → exact match (pas contains)
#   Évite "Low-skill Laborers" → G35 via "Laborers"
# - else → G36 (classe prudente, pas G35)
# - 'Unknown' (31% NaN OCCUPATION_TYPE) → G36
#
# 18 valeurs OCCUPATION_TYPE vérifiées dans le dataset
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
    'Waiters/barmen staff',
    'Unknown'   # 31% NaN → classe prudente
}

def assign_profession_immo(occup):
    occup = str(occup).strip()
    if occup in G35:
        return 'G35_Professions_specifiques'
    elif occup in G36:
        return 'G36_Inactifs_Artisans'
    else:
        # Inconnu résiduel → classe prudente
        return 'G36_Inactifs_Artisans'

df['profession_groupe_immo'] = df['OCCUPATION_TYPE'].apply(
    assign_profession_immo
)
print(f"✅ profession_groupe_immo")
print(df['profession_groupe_immo'].value_counts().to_string())

# Vérification couverture
occup_uniques = set(df['OCCUPATION_TYPE'].dropna().unique())
non_mappes = occup_uniques - G35 - G36
if non_mappes:
    print(f"⚠️  Valeurs → G36 par défaut : {non_mappes}")
assert df['profession_groupe_immo'].isna().sum() == 0

# ══════════════════════════════════════════════════════════════════
# T9 — profession_groupe_conso (Variable C-02 ABB)
# Source : Feuille Profession Conso fichier ABB
#
# Groupe 1 = Commerçants, Employés PME, Ouvriers
# Groupe 2 = Cadres, Militaires, Professions libérales
# Groupe 3 = Retraités, Fonctionnaires (plus stables)
#
# CORRECTIONS v4 :
# - Exact match sur OCCUPATION_TYPE (sets)
# - 'Unknown' → Groupe_1 (classe prudente pour conso)
# - Ordre priorité : income_type d'abord puis occupation
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T9 — profession_groupe_conso (Variable C-02 ABB)")
print("=" * 60)

GROUPE2_occup = {
    'Managers', 'Core staff', 'Accountants',
    'Medicine staff', 'IT staff', 'HR staff',
    'High skill tech staff', 'Realty agents',
    'Private service staff', 'Secretaries'
}

def assign_profession_conso(row):
    income = str(row.get('NAME_INCOME_TYPE', ''))
    occup  = str(row.get('OCCUPATION_TYPE',  '')).strip()

    # Groupe 3 — revenus stables garantis
    if income in ('State servant', 'Pensioner'):
        return 'Groupe_3'

    # Groupe 2 — revenus variables élevés
    if income in ('Commercial associate', 'Businessman', 'Self-employed'):
        return 'Groupe_2'

    # Working → regarder profession exacte
    if income == 'Working':
        if occup in GROUPE2_occup:
            return 'Groupe_2'
        return 'Groupe_1'

    # Unknown + cas rares → Groupe_1 (prudent)
    return 'Groupe_1'

df['profession_groupe_conso'] = df.apply(
    assign_profession_conso, axis=1
)
print(f"✅ profession_groupe_conso")
print(df['profession_groupe_conso'].value_counts().to_string())
assert df['profession_groupe_conso'].isna().sum() == 0

# ══════════════════════════════════════════════════════════════════
# T10 — activite_groupe_conso (Variable C-01 ABB)
# Source : Feuille Activités Conso fichier ABB (104 secteurs)
#
# Groupe 1 = Commerce, Transport, Industrie, Hôtellerie
# Groupe 2 = Finance, Services, Inconnus (neutre)
# Groupe 3 = Education, Santé, Administration, Banque
#
# CORRECTIONS v4 :
# - Sets Python → exact match
# - XNA (55 374) traité explicitement → Groupe_2
# - Self-employed (38 412) → Groupe_2
# - Other (16 683) → Groupe_2
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T10 — activite_groupe_conso (Variable C-01 ABB)")
print("=" * 60)

GROUPE1_orgs = {
    'Business Entity Type 3', 'Business Entity Type 2',
    'Business Entity Type 1',
    'Trade: type 1', 'Trade: type 2', 'Trade: type 3',
    'Trade: type 4', 'Trade: type 5', 'Trade: type 6', 'Trade: type 7',
    'Transport: type 1', 'Transport: type 2',
    'Transport: type 3', 'Transport: type 4',
    'Industry: type 1', 'Industry: type 2', 'Industry: type 3',
    'Industry: type 4', 'Industry: type 5', 'Industry: type 6',
    'Industry: type 7', 'Industry: type 8', 'Industry: type 9',
    'Industry: type 10', 'Industry: type 11', 'Industry: type 12',
    'Industry: type 13',
    'Telecom', 'Construction', 'Hotel', 'Restaurant',
    'Housing', 'Agriculture', 'Electricity', 'Advertising',
    'Realtor', 'Culture', 'Mobile', 'Cleaning',
}

GROUPE3_orgs = {
    'School', 'University', 'Kindergarten', 'Medicine',
    'Government', 'Military', 'Police', 'Bank', 'Insurance',
    'Legal Services', 'Religion', 'Security Ministries',
    'Emergency', 'Postal', 'Security',
}

# Inconnus explicites → Groupe_2 (neutre)
GROUPE2_explicite = {
    'XNA',           # 55 374 clients — valeur inconnue
    'Self-employed', # 38 412 clients
    'Other',         # 16 683 clients
    'Services',      # 1 575 clients
}

def assign_activite_conso(org):
    org = str(org).strip()
    if org in GROUPE2_explicite:
        return 'Groupe_2'
    if org in GROUPE1_orgs:
        return 'Groupe_1'
    elif org in GROUPE3_orgs:
        return 'Groupe_3'
    else:
        return 'Groupe_2'

df['activite_groupe_conso'] = df['ORGANIZATION_TYPE'].apply(
    assign_activite_conso
)
print(f"✅ activite_groupe_conso")
print(df['activite_groupe_conso'].value_counts().to_string())

# Vérification couverture
org_uniques = set(df['ORGANIZATION_TYPE'].dropna().unique())
tous_mappes = GROUPE1_orgs | GROUPE3_orgs | GROUPE2_explicite
non_mappes_org = org_uniques - tous_mappes
if non_mappes_org:
    print(f"⚠️  Valeurs → Groupe_2 par défaut : {non_mappes_org}")
assert df['activite_groupe_conso'].isna().sum() == 0

# ══════════════════════════════════════════════════════════════════
# SUPPRESSION COLONNES SOURCES REMPLACÉES
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("SUPPRESSION COLONNES SOURCES")
print("=" * 60)

cols_suppr = ['NAME_INCOME_TYPE', 'OCCUPATION_TYPE', 'ORGANIZATION_TYPE']
cols_present = [c for c in cols_suppr if c in df.columns]
df.drop(columns=cols_present, inplace=True)
print(f"✅ Supprimées : {cols_present}")
print(f"   Conservées pour feature engineering :")
print(f"   AMT_INCOME_TOTAL, AMT_CREDIT, AMT_ANNUITY, AMT_GOODS_PRICE")

# ══════════════════════════════════════════════════════════════════
# VÉRIFICATION FINALE
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("VÉRIFICATION FINALE")
print("=" * 60)

assert df.isnull().sum().sum() == 0,   "❌ NaN restants"
assert df.duplicated().sum() == 0,     "❌ Doublons"
assert df.shape[0] == 307511,           "❌ Lignes incorrectes"
assert 'TARGET' in df.columns,         "❌ TARGET manquante"
assert 'flag_no_job' in df.columns,    "❌ flag_no_job manquant"
assert df['duree_credit_mois'].max() <= 300, "❌ Durée > 300 mois"
assert df['anciennete_emploi_ans'].min() >= 0

print(f"\nShape finale    : {df.shape}")
print(f"NaN restants    : {df.isnull().sum().sum()}")
print(f"Doublons        : {df.duplicated().sum()}")

print(f"\nColonnes finales ({df.shape[1]}) :")
for i, col in enumerate(df.columns, 1):
    print(f"  {i:2}. {col:35s} | {str(df[col].dtype):10s} | NaN:{df[col].isna().sum()}")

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

output_path = os.path.join('data', 'application_train_abb.csv')
df.to_csv(output_path, index=False)
print(f"✅ Sauvegardé : {output_path}")
print(f"   {df.shape[0]:,} lignes × {df.shape[1]} colonnes")
print(f"   Mémoire : {df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")
print(f"\n→ Prochaine étape : src/03_feature_engineering.py")
print("=" * 60)