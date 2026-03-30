"""
═══════════════════════════════════════════════════════════════════
 02_transformations_abb.py
 TRANSFORMATIONS + ADAPTATIONS ABB — VERSION FINALE
 PFE Master Data Science & IA — Al Barid Bank 2025/2026

 Input  : data/application_train_clean.csv  (19 colonnes)
 Output : data/application_train_abb.csv    (23 colonnes)

 CORRECTIONS APPLIQUÉES :
   T4 — revenu_mensuel_MAD : clipping au percentile 99
        (supprime outliers extrêmes ex: 97M MAD)
   T5 — duree_credit_mois : AMT_ANNUITY est ANNUELLE dans HC
        formule corrigée : AMT_CREDIT / (AMT_ANNUITY / 12)
        max = 300 mois (confirmé par responsable Barid Bank)

 Sources :
   - ABB_SCORING_RATING_LOT1_V25_10_2023.xlsx (modèles officiels)
   - Chatbot Moustachar-e Barid Bank (CSP officielles)
   - PDF COLONNE_DECIDE (décisions finales)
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

# ══════════════════════════════════════════════════════════════════
# T1 — DAYS_BIRTH → age_ans
# Formule : -DAYS_BIRTH / 365
# Règle éligibilité Barid Bank : 20-70 ans
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T1 — DAYS_BIRTH → age_ans")
print("=" * 60)

df['age_ans'] = (-df['DAYS_BIRTH'] / 365).astype(int)
df.drop(columns=['DAYS_BIRTH'], inplace=True)

print(f"✅ age_ans | Min:{df['age_ans'].min()} | Max:{df['age_ans'].max()} | Moy:{df['age_ans'].mean():.1f}")

# ══════════════════════════════════════════════════════════════════
# T2 — DAYS_EMPLOYED → anciennete_emploi_ans
# Formule : -DAYS_EMPLOYED / 365 avec clip(0)
# 365243 déjà corrigé au nettoyage → NaN → médiane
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

# ══════════════════════════════════════════════════════════════════
# T4 — revenu_mensuel_MAD  ← CORRIGÉ v2
# Formule : (AMT_INCOME_TOTAL / 12) × 10  (conversion MAD)
# CORRECTION : clipping au percentile 99
#   → supprime outliers extrêmes (ex: 97 500 000 MAD)
#   → sans valeur arbitraire — s'adapte aux vraies données
# Variable I-02 (immo) et C-07 (conso) ABB
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T4 — revenu_mensuel_MAD (CORRIGÉ v2 — clipping P99)")
print("=" * 60)

df['revenu_mensuel_MAD'] = (
    (df['AMT_INCOME_TOTAL'] / 12) * 10
).round(0)

print(f"Avant clipping → Max : {df['revenu_mensuel_MAD'].max():,.0f} MAD")

seuil_p99 = df['revenu_mensuel_MAD'].quantile(0.99)
df['revenu_mensuel_MAD'] = df['revenu_mensuel_MAD'].clip(
    upper=seuil_p99
).round(0)

print(f"Seuil P99      : {seuil_p99:,.0f} MAD")
print(f"✅ revenu_mensuel_MAD | Min:{df['revenu_mensuel_MAD'].min():,.0f} | Max:{df['revenu_mensuel_MAD'].max():,.0f} | Med:{df['revenu_mensuel_MAD'].median():,.0f}")

# ══════════════════════════════════════════════════════════════════
# T5 — duree_credit_mois  ← CORRIGÉ v2
# PROBLÈME IDENTIFIÉ : AMT_ANNUITY est ANNUELLE dans Home Credit
#   Preuve : AMT_CREDIT=1 293 502 / AMT_ANNUITY=35 698 = 36 mois
#   Irréaliste pour un crédit de 1.3M MAD → c'est annuel
#   Correction : AMT_ANNUITY / 12 = mensualité réelle
#   Résultat   : 1 293 502 / (35 698/12) = 435 → 300 mois ✅
# Max = 300 mois — confirmé par responsable Barid Bank
# Variable I-01 (immo) et C-06 (conso) ABB
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T5 — duree_credit_mois (CORRIGÉ v2 — AMT_ANNUITY/12 + max 300)")
print("=" * 60)

# Mensualité réelle = annuité annuelle / 12
mensualite_reelle = df['AMT_ANNUITY'] / 12

df['duree_credit_mois'] = (
    df['AMT_CREDIT'] / mensualite_reelle
).round(0).clip(lower=6, upper=300).astype(int)

print(f"✅ duree_credit_mois | Min:{df['duree_credit_mois'].min()} | Max:{df['duree_credit_mois'].max()} | Med:{df['duree_credit_mois'].median():.0f} | Moy:{df['duree_credit_mois'].mean():.1f}")

print(f"\nVérification 5 lignes :")
verif = pd.DataFrame({
    'AMT_CREDIT'       : df['AMT_CREDIT'].head().values,
    'AMT_ANNUITY'      : df['AMT_ANNUITY'].head().values,
    'mensualite_reelle': mensualite_reelle.head().round(1).values,
    'duree_mois'       : df['duree_credit_mois'].head().values
})
print(verif.to_string())

# ══════════════════════════════════════════════════════════════════
# T6 — charges_en_cours_MAD
# Formule : mensualite_reelle × 10 × 0.30
# mensualite_reelle = AMT_ANNUITY / 12  (correction v2)
# × 10 = conversion MAD
# × 0.30 = proxy 30% — en production : données SKIP BKAM
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T6 — charges_en_cours_MAD")
print("=" * 60)

df['charges_en_cours_MAD'] = (
    mensualite_reelle * 10 * 0.30
).round(0)

print(f"✅ charges_en_cours_MAD | Min:{df['charges_en_cours_MAD'].min():,.0f} | Max:{df['charges_en_cours_MAD'].max():,.0f} | Med:{df['charges_en_cours_MAD'].median():,.0f}")
print(f"   ⚠️  Proxy — en production : données SKIP BKAM")

# ══════════════════════════════════════════════════════════════════
# T7 — csp_abb (Variable I-07 ABB)
# Source : Chatbot Moustachar-e Barid Bank + fichier ABB
# G33 = Fonctionnaires, Militaires, Retraités, Employés
# G34 = Professions libérales, Artisans, Commerçants
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T7 — csp_abb (Variable I-07 ABB)")
print("=" * 60)

def assign_csp_abb(row):
    income = str(row.get('NAME_INCOME_TYPE', ''))
    occup  = str(row.get('OCCUPATION_TYPE',  ''))
    if income == 'State servant':
        return 'G33_Fonctionnaires'
    elif income == 'Pensioner':
        return 'G33_Retraites'
    elif income == 'Working':
        if any(x in occup for x in ['Security','Police','Military','Guard']):
            return 'G33_Militaires'
        else:
            return 'G33_Employes_Ouvriers'
    elif income in ['Commercial associate','Businessman']:
        return 'G34_Commercants'
    elif income == 'Self-employed':
        return 'G34_Professions_liberales'
    elif income == 'Student':
        return 'G33_Employes_Ouvriers'
    else:
        return 'G33_Autres'

df['csp_abb'] = df.apply(assign_csp_abb, axis=1)
print(f"✅ csp_abb")
print(df['csp_abb'].value_counts().to_string())

# ══════════════════════════════════════════════════════════════════
# T8 — profession_groupe_immo (Variable I-08 ABB)
# Source : Feuille Feuil5 + G35 + G36 fichier ABB
# G35 = professions spécifiques (cadres, médecins, ingénieurs...)
# G36 = inactifs, artisans, commerçants
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T8 — profession_groupe_immo (Variable I-08 ABB)")
print("=" * 60)

G35 = ['Managers','Core staff','High skill tech staff','Medicine staff',
       'Accountants','HR staff','IT staff','Secretaries',
       'Realty agents','Private service staff']
G36 = ['Laborers','Drivers','Sales staff','Cooking staff',
       'Security staff','Cleaning staff','Low-skill Laborers',
       'Waiters/barmen staff']

def assign_profession_immo(occup):
    occup = str(occup)
    if any(x in occup for x in G35):
        return 'G35_Professions_specifiques'
    elif any(x in occup for x in G36):
        return 'G36_Inactifs_Artisans'
    else:
        return 'G35_Professions_specifiques'

df['profession_groupe_immo'] = df['OCCUPATION_TYPE'].apply(assign_profession_immo)
print(f"✅ profession_groupe_immo")
print(df['profession_groupe_immo'].value_counts().to_string())

# ══════════════════════════════════════════════════════════════════
# T9 — profession_groupe_conso (Variable C-02 ABB)
# Source : Feuille Profession Conso fichier ABB
# Groupe 1 = Commerçants, Employés PME, Ouvriers
# Groupe 2 = Cadres, Militaires, Professions libérales
# Groupe 3 = Retraités, Fonctionnaires
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T9 — profession_groupe_conso (Variable C-02 ABB)")
print("=" * 60)

def assign_profession_conso(row):
    income = str(row.get('NAME_INCOME_TYPE', ''))
    occup  = str(row.get('OCCUPATION_TYPE',  ''))
    if income in ['State servant','Pensioner']:
        return 'Groupe_3'
    elif income in ['Commercial associate','Businessman','Self-employed']:
        return 'Groupe_2'
    elif any(x in occup for x in ['Security','Police','Military','Guard',
                                   'Managers','Core staff','Accountants',
                                   'Medicine staff','IT staff']):
        return 'Groupe_2'
    else:
        return 'Groupe_1'

df['profession_groupe_conso'] = df.apply(assign_profession_conso, axis=1)
print(f"✅ profession_groupe_conso")
print(df['profession_groupe_conso'].value_counts().to_string())

# ══════════════════════════════════════════════════════════════════
# T10 — activite_groupe_conso (Variable C-01 ABB)
# Source : Feuille Activités Conso fichier ABB (104 secteurs)
# Groupe 1 = Commerce, Transport, Industrie
# Groupe 2 = Finance, Services
# Groupe 3 = Education, Santé, Administration
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("T10 — activite_groupe_conso (Variable C-01 ABB)")
print("=" * 60)

GROUPE1 = ['Business Entity Type 3','Business Entity Type 2',
           'Business Entity Type 1',
           'Trade: type 1','Trade: type 2','Trade: type 3',
           'Trade: type 4','Trade: type 5','Trade: type 6','Trade: type 7',
           'Transport: type 1','Transport: type 2',
           'Transport: type 3','Transport: type 4',
           'Industry: type 1','Industry: type 2','Industry: type 3',
           'Industry: type 4','Industry: type 5','Industry: type 6',
           'Industry: type 7','Industry: type 8','Industry: type 9',
           'Industry: type 10','Industry: type 11','Industry: type 12',
           'Telecom','Construction','Hotel','Restaurant']

GROUPE3 = ['School','University','Kindergarten','Medicine',
           'Government','Military','Police','Bank','Insurance',
           'Legal Services','Religion','Security Ministries',
           'Emergency','Postal']

def assign_activite_conso(org):
    org = str(org)
    if any(x in org for x in GROUPE1):
        return 'Groupe_1'
    elif any(x in org for x in GROUPE3):
        return 'Groupe_3'
    else:
        return 'Groupe_2'

df['activite_groupe_conso'] = df['ORGANIZATION_TYPE'].apply(assign_activite_conso)
print(f"✅ activite_groupe_conso")
print(df['activite_groupe_conso'].value_counts().to_string())

# ══════════════════════════════════════════════════════════════════
# SUPPRESSION COLONNES SOURCES REMPLACÉES
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("SUPPRESSION COLONNES SOURCES")
print("=" * 60)

cols_suppr = ['NAME_INCOME_TYPE','OCCUPATION_TYPE','ORGANIZATION_TYPE']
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

print(f"\nShape finale : {df.shape}")
print(f"NaN restants : {df.isnull().sum().sum()}")
print(f"Doublons     : {df.duplicated().sum()}")

print(f"\nColonnes finales ({df.shape[1]}) :")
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

output_path = os.path.join('data', 'application_train_abb.csv')
df.to_csv(output_path, index=False)
print(f"✅ Sauvegardé : {output_path}")
print(f"   {df.shape[0]:,} lignes × {df.shape[1]} colonnes")
print(f"   Mémoire : {df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")
print(f"\n→ Prochaine étape : src/03_feature_engineering.py")
print("=" * 60)