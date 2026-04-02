"""
================================================================================
  03_feature_engineering.py
  PFE Master Data Science & IA — Al Barid Bank — 2025/2026
================================================================================
  INPUT  : data/application_train_abb.csv  (307511 × 25)
  OUTPUT : data/application_train_features.csv (307511 × 41)

  16 features en 4 blocs :
    Bloc 1 — Pression financière     (4 features)
    Bloc 2 — Stabilité du profil     (4 features)
    Bloc 3 — Risque lié à l'âge     (3 features)
    Bloc 4 — Flags d'alerte          (5 flags)

  Règles officielles Al Barid Bank (Spécifications Fonctionnelles V3.0) :
    - Âge prêt immo      : 25 à 63 ans
    - Âge prêt conso     : 20 à 70 ans
    - Limite remboursement confirmée responsable ABB : 60 ans
    - Taux endettement immo  : 40% (Bank Al-Maghrib)
    - Taux endettement conso : 50% (à confirmer fiche produit)
    - Min vital          : 1500 MAD (Spécifications ABB)
    - flag_no_job        : conservé depuis preprocessing

  Note ratio_LTV :
    Supprimée — 99% des clients ont LTV = 1.0 après clip
    Variable quasi-constante → inutile pour le modèle ML
    Explication : AMT_CREDIT inclut frais → toujours > AMT_GOODS_PRICE
================================================================================
"""

import pandas as pd
import numpy as np
import os

# ============================================================
# CONSTANTES MÉTIER ABB — OFFICIELLES
# ============================================================
EPSILON          = 1e-6
LIMITE_AGE       = 60     # Confirmé responsable Al Barid Bank
MIN_VITAL        = 1500   # MAD — Spécifications Fonctionnelles ABB
SEUIL_TED_IMMO  = 0.40   # Bank Al-Maghrib — prêt immobilier
SEUIL_TED_CONSO = 0.50   # Al Barid Bank — prêt consommation
AGE_MIN_IMMO    = 25     # Éligibilité prêt immo ABB
AGE_MAX_IMMO    = 63     # Éligibilité prêt immo ABB
AGE_MIN_CONSO   = 20     # Éligibilité prêt conso ABB
AGE_MAX_CONSO   = 70     # Éligibilité prêt conso ABB
SEUIL_INSTABLE  = 2      # Ancienneté emploi < 2 ans = instable


# ============================================================
# CHARGEMENT
# ============================================================
print("=" * 60)
print("CHARGEMENT")
print("=" * 60)

df = pd.read_csv(os.path.join("data", "application_train_abb.csv"))
print(f"Shape initiale : {df.shape}")

colonnes_requises = [
    "mensualite_reelle_MAD", "revenu_mensuel_MAD", "charges_en_cours_MAD",
    "AMT_CREDIT", "AMT_ANNUITY", "AMT_INCOME_TOTAL",
    "anciennete_emploi_ans", "anciennete_bancaire_ans",
    "age_ans", "duree_credit_mois", "CNT_FAM_MEMBERS",
    "flag_no_job", "TARGET"
]
manquantes = [c for c in colonnes_requises if c not in df.columns]
if manquantes:
    raise ValueError(f"Colonnes manquantes : {manquantes}")
print("✅ Toutes les colonnes requises présentes")

assert df["AMT_CREDIT"].median() > 1_000_000, "AMT_CREDIT pas en MAD"
print(f"✅ AMT_CREDIT médiane : {df['AMT_CREDIT'].median():,.0f} MAD — conversion confirmée")

nb_zero = (df["revenu_mensuel_MAD"] == 0).sum()
df["revenu_mensuel_MAD"] = df["revenu_mensuel_MAD"].replace(0, EPSILON)
print(f"✅ Protection revenu=0 : {nb_zero} cas traités")

print(f"✅ mensualite_MAD | Min:{df['mensualite_reelle_MAD'].min():,.0f} | Max:{df['mensualite_reelle_MAD'].max():,.0f} | Med:{df['mensualite_reelle_MAD'].median():,.0f}")


# ============================================================
# BLOC 1 — PRESSION FINANCIÈRE (4 features)
# ============================================================
print()
print("=" * 60)
print("BLOC 1 — PRESSION FINANCIÈRE (4 features)")
print("=" * 60)

# F1 — taux_endettement
# Part du revenu mensuel absorbée par le NOUVEAU crédit seul
# Réf. : Bank Al-Maghrib — plafond légal 40% immo / 50% conso
df["taux_endettement"] = (
    df["mensualite_reelle_MAD"] / df["revenu_mensuel_MAD"]
).clip(0, 5).round(4)
pct_40 = (df["taux_endettement"] > SEUIL_TED_IMMO).sum()
pct_50 = (df["taux_endettement"] > SEUIL_TED_CONSO).sum()
print(f"✅ taux_endettement | Med:{df['taux_endettement'].median():.4f} | > 40%: {pct_40:,} ({100*pct_40/len(df):.1f}%) | > 50%: {pct_50:,} ({100*pct_50/len(df):.1f}%)")
assert df["taux_endettement"].isna().sum() == 0
assert df["taux_endettement"].min() >= 0

# F2 — charge_totale_revenu
# Vision GLOBALE : nouveau crédit + charges existantes
# Complément de taux_endettement — pression financière totale
df["charge_totale_revenu"] = (
    (df["mensualite_reelle_MAD"] + df["charges_en_cours_MAD"])
    / df["revenu_mensuel_MAD"]
).clip(0, 5).round(4)
print(f"✅ charge_totale_revenu | Med:{df['charge_totale_revenu'].median():.4f}")
assert df["charge_totale_revenu"].isna().sum() == 0
assert (df["charge_totale_revenu"] >= df["taux_endettement"]).all()

# F3 — reste_a_vivre
# Ce qui reste après crédit + charges — solvabilité réelle
# Réf. ABB : seuil minimum vital 1500 MAD
df["reste_a_vivre"] = (
    df["revenu_mensuel_MAD"]
    - df["mensualite_reelle_MAD"]
    - df["charges_en_cours_MAD"]
).clip(lower=-df["revenu_mensuel_MAD"]).round(0)
pct_1500 = (df["reste_a_vivre"] < MIN_VITAL).sum()
print(f"✅ reste_a_vivre | Med:{df['reste_a_vivre'].median():,.0f} MAD | < {MIN_VITAL}: {pct_1500:,} ({100*pct_1500/len(df):.1f}%)")
assert df["reste_a_vivre"].isna().sum() == 0

# F4 — ratio_credit_revenu
# Poids du crédit par rapport au revenu ANNUEL en MAD
# = AMT_CREDIT / (revenu_mensuel_MAD × 12)
df["ratio_credit_revenu"] = (
    df["AMT_CREDIT"]
    / (df["revenu_mensuel_MAD"] * 12).replace(0, EPSILON)
).clip(0, 50).round(4)
print(f"✅ ratio_credit_revenu | Med:{df['ratio_credit_revenu'].median():.3f}")
print(f"   Médiane = crédit représente {df['ratio_credit_revenu'].median():.2f} années de revenu annuel")
assert df["ratio_credit_revenu"].isna().sum() == 0


# ============================================================
# BLOC 2 — STABILITÉ DU PROFIL (4 features)
# ============================================================
print()
print("=" * 60)
print("BLOC 2 — STABILITÉ DU PROFIL (4 features)")
print("=" * 60)

# F5 — stabilite_profil
# Proportion de la vie active passée en emploi — entre 0 et 1
# Protection division par zéro si age = 18 → remplacé par 1
vie_active = (df["age_ans"] - 18).replace(0, 1)
df["stabilite_profil"] = (
    df["anciennete_emploi_ans"] / vie_active
).clip(0, 1).round(4)
print(f"✅ stabilite_profil | Min:{df['stabilite_profil'].min():.4f} | Max:{df['stabilite_profil'].max():.4f} | Med:{df['stabilite_profil'].median():.4f}")
assert df["stabilite_profil"].isna().sum() == 0
assert df["stabilite_profil"].min() >= 0
assert df["stabilite_profil"].max() <= 1

# F6 — revenu_stable
# Revenu mensuel pondéré par la stabilité du profil
# Revenu élevé + instable ≠ revenu moyen + stable
df["revenu_stable"] = (
    df["revenu_mensuel_MAD"] * df["stabilite_profil"]
).round(0)
print(f"✅ revenu_stable | Med:{df['revenu_stable'].median():,.0f} MAD")
assert df["revenu_stable"].isna().sum() == 0

# F7 — charge_familiale
# Part du revenu absorbée par le minimum vital familial
# 1500 MAD = minimum vital ABB par personne (Spécifications V3.0)
df["charge_familiale"] = (
    (df["CNT_FAM_MEMBERS"] * MIN_VITAL)
    / df["revenu_mensuel_MAD"]
).clip(0, 5).round(4)
print(f"✅ charge_familiale | Med:{df['charge_familiale'].median():.4f}")
print(f"   {MIN_VITAL} MAD/personne × CNT_FAM_MEMBERS / revenu_mensuel_MAD")
assert df["charge_familiale"].isna().sum() == 0

# F8 — fidelite_vs_engagement
# Ancienneté bancaire vs durée du crédit demandé
# Client fidèle depuis longtemps + crédit court = profil rassurant
df["fidelite_vs_engagement"] = (
    df["anciennete_bancaire_ans"]
    / (df["duree_credit_mois"] / 12).replace(0, EPSILON)
).clip(0, 10).round(4)
print(f"✅ fidelite_vs_engagement | Med:{df['fidelite_vs_engagement'].median():.4f}")
assert df["fidelite_vs_engagement"].isna().sum() == 0


# ============================================================
# BLOC 3 — RISQUE LIÉ À L'ÂGE (3 features)
# ============================================================
print()
print("=" * 60)
print(f"BLOC 3 — RISQUE LIÉ À L'ÂGE (3 features) — limite {LIMITE_AGE} ans")
print("=" * 60)
print(f"   Règle ABB : limite remboursement confirmée à {LIMITE_AGE} ans")
print(f"   Éligibilité immo : {AGE_MIN_IMMO}-{AGE_MAX_IMMO} ans | conso : {AGE_MIN_CONSO}-{AGE_MAX_CONSO} ans")

# F9 — age_fin_credit
# Âge du client à l'échéance du crédit
df["age_fin_credit"] = (
    df["age_ans"] + (df["duree_credit_mois"] / 12)
).round(1)
depasse = (df["age_fin_credit"] > LIMITE_AGE).sum()
print(f"✅ age_fin_credit | Med:{df['age_fin_credit'].median():.1f} | > {LIMITE_AGE}: {depasse:,} ({100*depasse/len(df):.1f}%)")
assert df["age_fin_credit"].isna().sum() == 0

# F10 — marge_age
# Distance entre fin du crédit et limite de 60 ans
# Positif = ok / Négatif = dépasse la limite
df["marge_age"] = (LIMITE_AGE - df["age_fin_credit"]).round(1)
negatif = (df["marge_age"] < 0).sum()
print(f"✅ marge_age | Med:{df['marge_age'].median():.1f} | Négatif: {negatif:,} ({100*negatif/len(df):.1f}%)")
assert df["marge_age"].isna().sum() == 0

# F11 — depasse_age_limite
# Flag binaire — crédit dépasse la limite de 60 ans
# Règle confirmée par responsable Al Barid Bank
df["depasse_age_limite"] = (df["age_fin_credit"] > LIMITE_AGE).astype(int)
depasse = df["depasse_age_limite"].sum()
print(f"✅ depasse_age_limite | Dépasse (1): {depasse:,} ({100*depasse/len(df):.1f}%)")
assert df["depasse_age_limite"].isin([0, 1]).all()


# ============================================================
# BLOC 4 — FLAGS D'ALERTE (5 flags)
# ============================================================
print()
print("=" * 60)
print("BLOC 4 — FLAGS D'ALERTE (5 flags)")
print("=" * 60)

# F12 — flag_surendette
# Taux d'endettement dépasse le plafond légal BAM de 40%
# Réf. : Bank Al-Maghrib — Instruction n°01/2019
df["flag_surendette"] = (df["taux_endettement"] > SEUIL_TED_IMMO).astype(int)
n = df["flag_surendette"].sum()
print(f"✅ flag_surendette (TED > {int(SEUIL_TED_IMMO*100)}%)     : {n:,} ({100*n/len(df):.1f}%)")
assert df["flag_surendette"].isin([0, 1]).all()

# F13 — flag_min_vital
# Reste à vivre insuffisant — seuil interne ABB 1500 MAD
# Réf. : Spécifications Fonctionnelles ABB V3.0
df["flag_min_vital"] = (df["reste_a_vivre"] < MIN_VITAL).astype(int)
n = df["flag_min_vital"].sum()
print(f"✅ flag_min_vital (< {MIN_VITAL} MAD)    : {n:,} ({100*n/len(df):.1f}%)")
assert df["flag_min_vital"].isin([0, 1]).all()

# F14 — flag_instable
# Moins de 2 ans d'ancienneté dans l'emploi actuel
# Seuil à 2 ans — plus défendable que 1 an en soutenance
df["flag_instable"] = (df["anciennete_emploi_ans"] < SEUIL_INSTABLE).astype(int)
n = df["flag_instable"].sum()
print(f"✅ flag_instable (< {SEUIL_INSTABLE} ans emploi)  : {n:,} ({100*n/len(df):.1f}%)")
assert df["flag_instable"].isin([0, 1]).all()

# F15 — flag_age_ok
# Client dans la tranche d'âge éligible ABB
# Limite conservative : 20 à 60 ans (limite remboursement ABB)
df["flag_age_ok"] = (
    df["age_ans"].between(AGE_MIN_CONSO, LIMITE_AGE)
).astype(int)
n = df["flag_age_ok"].sum()
print(f"✅ flag_age_ok ({AGE_MIN_CONSO}-{LIMITE_AGE} ans)         : {n:,} ({100*n/len(df):.1f}%)")
assert df["flag_age_ok"].isin([0, 1]).all()

# F16 — flag_no_job
# Déjà créé dans preprocessing — conservé comme feature d'alerte
# 1 = client sans emploi stable (DAYS_EMPLOYED = 365243)
n = df["flag_no_job"].sum()
print(f"✅ flag_no_job (sans emploi stable) : {n:,} ({100*n/len(df):.1f}%)")
assert df["flag_no_job"].isin([0, 1]).all()


# ============================================================
# CORRÉLATION AVEC TARGET
# ============================================================
print()
print("=" * 60)
print("CORRÉLATION DES 16 FEATURES AVEC TARGET")
print("=" * 60)

nouvelles_features = [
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
    "flag_no_job",
]

corr = df[nouvelles_features + ["TARGET"]].corr()["TARGET"].drop("TARGET")
corr_sorted = corr.abs().sort_values(ascending=False)

print(f"\n{'Feature':<30} {'Corrélation':>12} {'Direction':>10}")
print("-" * 58)
for col in corr_sorted.index:
    direction = "↑ risque" if corr[col] > 0 else "↓ risque"
    barre = "█" * int(corr[col].abs() * 30)
    print(f"  {col:<28} {corr[col]:>+.4f}    {direction}  {barre}")


# ============================================================
# VÉRIFICATION FINALE
# ============================================================
print()
print("=" * 60)
print("VÉRIFICATION FINALE")
print("=" * 60)

assert df.shape[0] == 307511,           "Nombre de lignes incorrect"
assert df.isnull().sum().sum() == 0,    "NaN restants"
assert df.duplicated().sum() == 0,      "Doublons détectés"
assert len(nouvelles_features) == 16,   "Nombre de features incorrect"
assert df["taux_endettement"].min() >= 0
assert df["stabilite_profil"].min() >= 0
assert df["stabilite_profil"].max() <= 1
assert df["ratio_credit_revenu"].isna().sum() == 0
assert df["flag_no_job"].isin([0, 1]).all()
assert df["depasse_age_limite"].isin([0, 1]).all()
assert df["flag_surendette"].isin([0, 1]).all()
assert df["flag_min_vital"].isin([0, 1]).all()
assert df["flag_instable"].isin([0, 1]).all()
assert df["flag_age_ok"].isin([0, 1]).all()

print(f"\nShape finale       : {df.shape}")
print(f"NaN restants       : {df.isnull().sum().sum()}")
print(f"Doublons           : {df.duplicated().sum()}")
print(f"Nouvelles features : {len(nouvelles_features)}")

print(f"\nColonnes finales ({df.shape[1]}) :")
for i, col in enumerate(df.columns, 1):
    nan = df[col].isna().sum()
    statut = "✅" if nan == 0 else "⚠️ "
    print(f"  {statut} {i:2}. {col:<35} | NaN:{nan}")

print(f"\nDistribution TARGET :")
print(f"  Bons payeurs (0) : {(df['TARGET']==0).sum():,} ({(df['TARGET']==0).mean():.1%})")
print(f"  Défauts     (1) : {(df['TARGET']==1).sum():,} ({(df['TARGET']==1).mean():.1%})")

print(f"\n✅ TOUTES LES ASSERTIONS PASSÉES")


# ============================================================
# SAUVEGARDE
# ============================================================
print()
print("=" * 60)
print("SAUVEGARDE")
print("=" * 60)

output_path = os.path.join("data", "application_train_features.csv")
df.to_csv(output_path, index=False)
print(f"✅ Sauvegardé : {output_path}")
print(f"   {df.shape[0]:,} lignes × {df.shape[1]} colonnes")
print(f"   Mémoire : {df.memory_usage(deep=True).sum() / 1e6:.1f} MB")
print(f"\n→ Prochaine étape : src/04_split_encodage_smote.py")
print("=" * 60)