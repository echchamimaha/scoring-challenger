"""
═══════════════════════════════════════════════════════════════════
 03_feature_engineering.py
 FEATURE ENGINEERING — VERSION FINALE
 PFE Master Data Science & IA — Al Barid Bank 2025/2026

 INPUT  : data/application_train_abb.csv  (307511 × 25)
 OUTPUT : data/application_train_features.csv (307511 × 41)

 16 features en 4 blocs :
   Bloc 1 — Pression financière     (4 features)
   Bloc 2 — Stabilité du profil     (4 features)
   Bloc 3 — Risque lié à l'âge      (3 features)
   Bloc 4 — Flags d'alerte          (5 flags)

 NOTE ratio_LTV :
   Supprimée — 99% des clients ont LTV = 1.0 après clip
   Variable quasi-constante → inutile pour le modèle ML
   Explication : AMT_CREDIT inclut frais → toujours > AMT_GOODS_PRICE

 Sources :
   - Spécifications Fonctionnelles Barid Bank V3.0
   - Modèles officiels ABB (IMMOBILIER + CONSOMMATION)
   - Responsable Barid Bank (limite âge = 60 ans)
   - Bank Al-Maghrib (seuil TED = 40%)
═══════════════════════════════════════════════════════════════════
"""

import pandas as pd
import numpy as np
import os

EPSILON    = 1e-6
LIMITE_AGE = 60  # confirmé par responsable Barid Bank

# ══════════════════════════════════════════════════════════════════
# CHARGEMENT
# ══════════════════════════════════════════════════════════════════
print("=" * 60)
print("CHARGEMENT")
print("=" * 60)

df = pd.read_csv(os.path.join('data', 'application_train_abb.csv'))
print(f"Shape initiale : {df.shape}")

colonnes_requises = [
    'mensualite_reelle_MAD', 'revenu_mensuel_MAD', 'charges_en_cours_MAD',
    'AMT_CREDIT', 'AMT_ANNUITY', 'AMT_INCOME_TOTAL',
    'anciennete_emploi_ans', 'anciennete_bancaire_ans',
    'age_ans', 'duree_credit_mois', 'CNT_FAM_MEMBERS',
    'flag_no_job', 'TARGET'
]
manquantes = [c for c in colonnes_requises if c not in df.columns]
if manquantes:
    raise ValueError(f"❌ Colonnes manquantes : {manquantes}")
print(f"✅ Toutes les colonnes requises présentes")

assert df['AMT_CREDIT'].median() > 1_000_000, "❌ AMT_CREDIT pas en MAD"
print(f"✅ AMT_CREDIT médiane : {df['AMT_CREDIT'].median():,.0f} MAD — conversion confirmée")

nb_zero = (df['revenu_mensuel_MAD'] == 0).sum()
df['revenu_mensuel_MAD'] = df['revenu_mensuel_MAD'].replace(0, EPSILON)
print(f"✅ Protection revenu=0 : {nb_zero} cas traités")

# ══════════════════════════════════════════════════════════════════
# BLOC 1 — PRESSION FINANCIÈRE (4 features)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("BLOC 1 — PRESSION FINANCIÈRE (4 features)")
print("=" * 60)

# F1 — taux_endettement
# Part du revenu mensuel absorbée par le NOUVEAU crédit seul
# Directive Bank Al-Maghrib : max 40%
df['taux_endettement'] = (
    df['mensualite_reelle_MAD'] / df['revenu_mensuel_MAD']
).clip(0, 5).round(4)
pct_40 = (df['taux_endettement'] > 0.40).sum()
print(f"✅ taux_endettement | Med:{df['taux_endettement'].median():.4f} | > 40%: {pct_40:,} ({pct_40/len(df):.1%})")
assert df['taux_endettement'].isna().sum() == 0
assert df['taux_endettement'].min() >= 0

# F2 — charge_totale_revenu
# Vision GLOBALE : nouveau crédit + charges existantes
df['charge_totale_revenu'] = (
    (df['mensualite_reelle_MAD'] + df['charges_en_cours_MAD'])
    / df['revenu_mensuel_MAD']
).clip(0, 5).round(4)
print(f"✅ charge_totale_revenu | Med:{df['charge_totale_revenu'].median():.4f}")
assert df['charge_totale_revenu'].isna().sum() == 0
assert (df['charge_totale_revenu'] >= df['taux_endettement']).all()

# F3 — reste_a_vivre
# Ce qui reste après TOUT — seuil Barid Bank > 1500 MAD
df['reste_a_vivre'] = (
    df['revenu_mensuel_MAD']
    - df['mensualite_reelle_MAD']
    - df['charges_en_cours_MAD']
).clip(lower=-df['revenu_mensuel_MAD']).round(0)
pct_1500 = (df['reste_a_vivre'] < 1500).sum()
print(f"✅ reste_a_vivre | Med:{df['reste_a_vivre'].median():,.0f} | < 1500: {pct_1500:,} ({pct_1500/len(df):.1%})")
assert df['reste_a_vivre'].isna().sum() == 0

# F4 — ratio_credit_revenu
# Poids du crédit par rapport au revenu annuel en MAD
# Formule : AMT_CREDIT / (revenu_mensuel_MAD × 12)
# = AMT_CREDIT / revenu_annuel_MAD
df['ratio_credit_revenu'] = (
    df['AMT_CREDIT'] / (df['revenu_mensuel_MAD'] * 12).replace(0, EPSILON)
).clip(0, 50).round(4)
print(f"✅ ratio_credit_revenu | Med:{df['ratio_credit_revenu'].median():.3f}")
print(f"   ℹ️  Médiane 3.27 = crédit = 3.27 années de revenu annuel")
assert df['ratio_credit_revenu'].isna().sum() == 0

# ══════════════════════════════════════════════════════════════════
# BLOC 2 — STABILITÉ DU PROFIL (4 features)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("BLOC 2 — STABILITÉ DU PROFIL (4 features)")
print("=" * 60)

# F5 — stabilite_profil
# Proportion de la vie active passée en emploi — entre 0 et 1
vie_active = (df['age_ans'] - 18).replace(0, 1)
df['stabilite_profil'] = (
    df['anciennete_emploi_ans'] / vie_active
).clip(0, 1).round(4)
print(f"✅ stabilite_profil | Min:{df['stabilite_profil'].min():.4f} | Max:{df['stabilite_profil'].max():.4f} | Med:{df['stabilite_profil'].median():.4f}")
assert df['stabilite_profil'].isna().sum() == 0
assert df['stabilite_profil'].min() >= 0
assert df['stabilite_profil'].max() <= 1

# F6 — revenu_stable
# Revenu pondéré par la stabilité — interaction non linéaire
df['revenu_stable'] = (
    df['revenu_mensuel_MAD'] * df['stabilite_profil']
).round(0)
print(f"✅ revenu_stable | Med:{df['revenu_stable'].median():,.0f} MAD")
assert df['revenu_stable'].isna().sum() == 0

# F7 — charge_familiale
# Part du revenu absorbée par le minimum vital familial
# 1500 MAD = minimum vital Barid Bank par personne
df['charge_familiale'] = (
    (df['CNT_FAM_MEMBERS'] * 1500) / df['revenu_mensuel_MAD']
).clip(0, 5).round(4)
print(f"✅ charge_familiale | Med:{df['charge_familiale'].median():.4f}")
assert df['charge_familiale'].isna().sum() == 0

# F8 — fidelite_vs_engagement
# Fidélité bancaire vs durée du crédit demandé
df['fidelite_vs_engagement'] = (
    df['anciennete_bancaire_ans']
    / (df['duree_credit_mois'] / 12).replace(0, EPSILON)
).clip(0, 10).round(4)
print(f"✅ fidelite_vs_engagement | Med:{df['fidelite_vs_engagement'].median():.4f}")
assert df['fidelite_vs_engagement'].isna().sum() == 0

# ══════════════════════════════════════════════════════════════════
# BLOC 3 — RISQUE LIÉ À L'ÂGE (3 features)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print(f"BLOC 3 — RISQUE LIÉ À L'ÂGE (3 features) — limite {LIMITE_AGE} ans")
print("=" * 60)

# F9 — age_fin_credit
df['age_fin_credit'] = (
    df['age_ans'] + (df['duree_credit_mois'] / 12)
).round(1)
depasse = (df['age_fin_credit'] > LIMITE_AGE).sum()
print(f"✅ age_fin_credit | Med:{df['age_fin_credit'].median():.1f} | > {LIMITE_AGE}: {depasse:,} ({depasse/len(df):.1%})")
print(f"   ℹ️  57% normal — filtré par eligibility.py en production")
assert df['age_fin_credit'].isna().sum() == 0

# F10 — marge_age
df['marge_age'] = (LIMITE_AGE - df['age_fin_credit']).round(1)
negatif = (df['marge_age'] < 0).sum()
print(f"✅ marge_age | Med:{df['marge_age'].median():.1f} | Négatif: {negatif:,} ({negatif/len(df):.1%})")
assert df['marge_age'].isna().sum() == 0

# F11 — depasse_age_limite
df['depasse_age_limite'] = (df['age_fin_credit'] > LIMITE_AGE).astype(int)
print(f"✅ depasse_age_limite | Dépasse (1): {df['depasse_age_limite'].sum():,} ({df['depasse_age_limite'].mean():.1%})")
assert df['depasse_age_limite'].isin([0,1]).all()

# ══════════════════════════════════════════════════════════════════
# BLOC 4 — FLAGS D'ALERTE (5 flags)
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("BLOC 4 — FLAGS D'ALERTE (5 flags)")
print("=" * 60)

# F12 — flag_surendette (TED > 40%)
df['flag_surendette'] = (df['taux_endettement'] > 0.40).astype(int)
print(f"✅ flag_surendette (TED > 40%)      : {df['flag_surendette'].sum():,} ({df['flag_surendette'].mean():.1%})")

# F13 — flag_min_vital (reste < 1500 MAD)
df['flag_min_vital'] = (df['reste_a_vivre'] < 1500).astype(int)
print(f"✅ flag_min_vital (< 1500 MAD)      : {df['flag_min_vital'].sum():,} ({df['flag_min_vital'].mean():.1%})")

# F14 — flag_instable (< 2 ans emploi)
df['flag_instable'] = (df['anciennete_emploi_ans'] < 2).astype(int)
print(f"✅ flag_instable (< 2 ans emploi)   : {df['flag_instable'].sum():,} ({df['flag_instable'].mean():.1%})")

# F15 — flag_age_ok (20-60 ans)
df['flag_age_ok'] = (df['age_ans'].between(20, LIMITE_AGE)).astype(int)
print(f"✅ flag_age_ok (20-{LIMITE_AGE} ans)          : {df['flag_age_ok'].sum():,} ({df['flag_age_ok'].mean():.1%})")

# F16 — flag_no_job (déjà dans le dataset)
print(f"✅ flag_no_job (sans emploi stable) : {df['flag_no_job'].sum():,} ({df['flag_no_job'].mean():.1%})")
assert df['flag_no_job'].isin([0,1]).all()

# ══════════════════════════════════════════════════════════════════
# CORRÉLATION AVEC TARGET
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("CORRÉLATION DES 16 FEATURES AVEC TARGET")
print("=" * 60)

nouvelles_features = [
    'taux_endettement', 'charge_totale_revenu', 'reste_a_vivre',
    'ratio_credit_revenu',
    'stabilite_profil', 'revenu_stable', 'charge_familiale',
    'fidelite_vs_engagement',
    'age_fin_credit', 'marge_age', 'depasse_age_limite',
    'flag_surendette', 'flag_min_vital', 'flag_instable',
    'flag_age_ok', 'flag_no_job'
]

corr = df[nouvelles_features + ['TARGET']].corr()['TARGET'].drop('TARGET')
corr_sorted = corr.abs().sort_values(ascending=False)

print(f"\n{'Feature':<30} {'Corrélation':>12} {'Direction':>10}")
print("-" * 58)
for col, val in corr_sorted.items():
    direction = "↑ risque" if corr[col] > 0 else "↓ risque"
    barre = "█" * int(val * 30)
    print(f"  {col:<28} {corr[col]:>+.4f}    {direction}  {barre}")

# ══════════════════════════════════════════════════════════════════
# VÉRIFICATION FINALE
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("VÉRIFICATION FINALE")
print("=" * 60)

assert df.isnull().sum().sum() == 0
assert df.duplicated().sum() == 0
assert df.shape[0] == 307511
assert df['taux_endettement'].min() >= 0
assert df['stabilite_profil'].max() <= 1
assert df['stabilite_profil'].min() >= 0
assert df['ratio_credit_revenu'].isna().sum() == 0
assert df['flag_no_job'].isin([0,1]).all()
assert df['depasse_age_limite'].isin([0,1]).all()
assert df['flag_surendette'].isin([0,1]).all()
assert df['flag_min_vital'].isin([0,1]).all()
assert df['flag_instable'].isin([0,1]).all()
assert df['flag_age_ok'].isin([0,1]).all()
assert len(nouvelles_features) == 16

print(f"\nShape finale       : {df.shape}")
print(f"NaN restants       : {df.isnull().sum().sum()}")
print(f"Doublons           : {df.duplicated().sum()}")
print(f"Nouvelles features : {len(nouvelles_features)}")

print(f"\nColonnes finales ({df.shape[1]}) :")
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

output_path = os.path.join('data', 'application_train_features.csv')
df.to_csv(output_path, index=False)
print(f"✅ Sauvegardé : {output_path}")
print(f"   {df.shape[0]:,} lignes × {df.shape[1]} colonnes")
print(f"   Mémoire : {df.memory_usage(deep=True).sum() / 1e6:.1f} MB")
print(f"\n→ Prochaine étape : src/04_split_encodage_smote.py")
print("=" * 60)