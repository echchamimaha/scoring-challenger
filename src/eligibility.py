
import pandas as pd
import os

# ============================================================
# CONSTANTES MÉTIER ABB
# ============================================================
AGE_MIN_CONSO   = 20
AGE_MAX_CONSO   = 70

SEUIL_TED       = 0.40   # règle stricte (sécurité)
MIN_VITAL       = 1500


# ============================================================
# CHARGEMENT
# ============================================================
print("=" * 60)
print("ELIGIBILITY CHECK")
print("=" * 60)

df = pd.read_csv(os.path.join("data", "application_train_features.csv"))
print(f"Shape initiale : {df.shape}")


# ============================================================
# INITIALISATION
# ============================================================
df["eligible"] = 1
df["raison_refus"] = "OK"


# ============================================================
# 1. ÂGE (ABB)
# ============================================================
df.loc[
    (df["age_ans"] < AGE_MIN_CONSO) |
    (df["age_ans"] > AGE_MAX_CONSO),
    ["eligible", "raison_refus"]
] = [0, "age"]


# ============================================================
# 2. TAUX ENDETTEMENT (BAM)
# ============================================================
df.loc[
    (df["taux_endettement"] > SEUIL_TED) & (df["eligible"] == 1),
    ["eligible", "raison_refus"]
] = [0, "endettement"]


# ============================================================
# 3. RESTE À VIVRE (ABB)
# ============================================================
df.loc[
    (df["reste_a_vivre"] < MIN_VITAL) & (df["eligible"] == 1),
    ["eligible", "raison_refus"]
] = [0, "min_vital"]


# ============================================================
# 4. PROFIL CRITIQUE
# ============================================================
df.loc[
    (df["flag_no_job"] == 1) &
    (df["flag_instable"] == 1) &
    (df["eligible"] == 1),
    ["eligible", "raison_refus"]
] = [0, "profil_risque"]


# ============================================================
# 5. ANCIENNETÉ EMPLOI (AJOUT IMPORTANT)
# ============================================================
df.loc[
    (df["anciennete_emploi_ans"] < 1) &
    (df["flag_no_job"] == 0) &
    (df["eligible"] == 1),
    ["eligible", "raison_refus"]
] = [0, "anciennete_emploi"]


# ============================================================
# STATISTIQUES
# ============================================================
print("\nRÉSULTATS")

nb_ok = (df["eligible"] == 1).sum()
nb_ko = (df["eligible"] == 0).sum()

print(f"Clients éligibles     : {nb_ok:,} ({100*nb_ok/len(df):.1f}%)")
print(f"Clients NON éligibles : {nb_ko:,} ({100*nb_ko/len(df):.1f}%)")


# ============================================================
# VÉRIFICATION
# ============================================================
assert df["eligible"].isin([0, 1]).all()
assert df.isnull().sum().sum() == 0


# ============================================================
# SAUVEGARDE
# ============================================================
output_path = os.path.join("data", "application_train_eligible.csv")
df.to_csv(output_path, index=False)

print(f"\nSauvegardé : {output_path}")
print("=" * 60)
