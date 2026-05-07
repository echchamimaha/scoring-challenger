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
# CONSTANTES MÉTIER ABB
# ============================================================
EPSILON          = 1e-6
LIMITE_AGE       = 60
MIN_VITAL        = 1500
SEUIL_TED_IMMO   = 0.40
SEUIL_TED_CONSO  = 0.50
AGE_MIN_CONSO    = 20
SEUIL_INSTABLE   = 2

# ============================================================
# CHARGEMENT
# ============================================================
print("=" * 60)
print("CHARGEMENT")
print("=" * 60)

df = pd.read_csv(os.path.join("data", "application_train_abb.csv"))
print(f"Shape initiale : {df.shape}")

# ── CORRECTION ECHELLE REVENUS (MAROC) ─────────────
FACTEUR_REVENUE = 10

if "revenu_mensuel_MAD" in df.columns:
    df["revenu_mensuel_MAD"] = (df["revenu_mensuel_MAD"] / FACTEUR_REVENUE).round(2)
    print(f"[FIX] revenu corrigé -> moyenne: {df['revenu_mensuel_MAD'].mean():,.0f} MAD")

# ─────────────────────────────────────────────────

# Assertion réaliste
assert df["AMT_CREDIT"].median() > 50_000, "AMT_CREDIT pas en MAD"

# Protection revenu = 0
df["revenu_mensuel_MAD"] = df["revenu_mensuel_MAD"].replace(0, EPSILON)

# ============================================================
# FEATURES
# ============================================================

df["taux_endettement"] = (
    df["mensualite_reelle_MAD"] / df["revenu_mensuel_MAD"]
).clip(0, 5).round(4)

df["charge_totale_revenu"] = (
    (df["mensualite_reelle_MAD"] + df["charges_en_cours_MAD"])
    / df["revenu_mensuel_MAD"]
).clip(0, 5).round(4)

df["reste_a_vivre"] = (
    df["revenu_mensuel_MAD"]
    - df["mensualite_reelle_MAD"]
    - df["charges_en_cours_MAD"]
).round(0)

df["ratio_credit_revenu"] = (
    df["AMT_CREDIT"]
    / (df["revenu_mensuel_MAD"] * 12 + EPSILON)
).clip(0, 50).round(4)

# ============================================================
# STABILITÉ
# ============================================================

vie_active = (df["age_ans"] - 18).replace(0, 1)

df["stabilite_profil"] = (
    df["anciennete_emploi_ans"] / vie_active
).clip(0, 1).round(4)

df["revenu_stable"] = (
    df["revenu_mensuel_MAD"] * df["stabilite_profil"]
).round(0)

df["charge_familiale"] = (
    (df["CNT_FAM_MEMBERS"] * MIN_VITAL)
    / df["revenu_mensuel_MAD"]
).clip(0, 5).round(4)

df["fidelite_vs_engagement"] = (
    df["anciennete_bancaire_ans"]
    / (df["duree_credit_mois"] / 12 + EPSILON)
).clip(0, 10).round(4)

# ============================================================
# AGE
# ============================================================

df["age_fin_credit"] = (
    df["age_ans"] + (df["duree_credit_mois"] / 12)
).round(1)

df["marge_age"] = (LIMITE_AGE - df["age_fin_credit"]).round(1)

df["depasse_age_limite"] = (df["age_fin_credit"] > LIMITE_AGE).astype(int)

# ============================================================
# FLAGS
# ============================================================

df["flag_surendette"] = (df["taux_endettement"] > SEUIL_TED_IMMO).astype(int)
df["flag_min_vital"]  = (df["reste_a_vivre"] < MIN_VITAL).astype(int)
df["flag_instable"]   = (df["anciennete_emploi_ans"] < SEUIL_INSTABLE).astype(int)
df["flag_age_ok"]     = (df["age_ans"].between(AGE_MIN_CONSO, LIMITE_AGE)).astype(int)

# ============================================================
# VÉRIFICATION
# ============================================================

assert df.isnull().sum().sum() == 0

print("\n✅ Feature engineering terminé")

# ============================================================
# SAVE
# ============================================================

output_path = os.path.join("data", "application_train_features.csv")
df.to_csv(output_path, index=False)

print(f"✅ Sauvegardé : {output_path}")