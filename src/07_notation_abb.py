"""
07_notation_abb.py — NOTATION ABB OFFICIELLE
PFE Master Data Science & IA — Al Barid Bank 2025/2026

Applique les modeles de scoring officiels ABB extraits des fichiers Excel :
  - ABB_SCORING_RATING_LOT1_V25_10_2023_version_1.xlsx
  - CANEVAS_v1_290523_IMMO_CONSO_TPE_LAB_FT.xlsx

2 modeles implementes :
  - IMMOBILIER (BARID SAKANE) : Score = -1.735932972 + I01 + ... + I08
  - CONSOMMATION              : Score = -2.28528801  + C01 + ... + C09

Input  : data/X_test.csv (ou tout dataset avec les bonnes colonnes)
Output : data/X_test_note_abb.csv (avec colonnes score + note + PD)
         results/exemple_client_abb.txt
"""

import pandas as pd
import numpy as np
import math
import os

print("=" * 60)
print("NOTATION ABB OFFICIELLE")
print("PFE Al Barid Bank 2025/2026")
print("=" * 60)

os.makedirs("results", exist_ok=True)
os.makedirs("data",    exist_ok=True)

# ══════════════════════════════════════════════════════════════════
# PARTIE 1 — FONCTIONS DE NOTATION IMMOBILIER (I-01 a I-08)
# Coefficients exacts extraits du fichier Excel ABB officiel
# ══════════════════════════════════════════════════════════════════

def notation_I01(duree_mois):
    """
    I-01 : Duree du credit en mois
    Tranches : [0,65] → 0 | (65,480] → lineaire | >480 → fixe
    """
    duree = float(duree_mois) if duree_mois is not None else 0
    if pd.isna(duree) or duree <= 0:
        return 0.0
    elif duree <= 65:
        return 0.0
    elif duree <= 480:
        return (duree - 65) * 0.001513536
    else:
        return 0.628117339


def notation_I02(revenu_annuel_mad):
    """
    I-02 : Revenu ANNUEL en MAD
    Attention : revenu ANNUEL pour immo (pas mensuel)
    Tranches : vide→0 | [0,47500]→0 | (47500,72000]→lineaire | >72000→fixe
    """
    if revenu_annuel_mad is None or pd.isna(revenu_annuel_mad):
        return 0.0
    rev = float(revenu_annuel_mad)
    if rev <= 0:
        return 0.0
    elif rev <= 47500:
        return 0.0
    elif rev <= 72000:
        return (rev - 47500) * (-0.000014101)
    else:
        return -0.345481636


def notation_I03(anciennete_bancaire_ans):
    """
    I-03 : Anciennete bancaire en annees
    Prospect/vide → -0.827747391
    Info indispo  → -0.928064651
    0 an          → 0
    (0,18]        → lineaire
    >18           → -1.125060739
    """
    if anciennete_bancaire_ans is None or pd.isna(anciennete_bancaire_ans):
        return -0.827747391   # prospect
    anc = float(anciennete_bancaire_ans)
    if anc < 0:
        return -0.827747391   # aberrant → prospect
    elif anc == 0:
        return 0.0
    elif anc <= 18:
        return anc * (-0.062503374)
    else:
        return -1.125060739


def notation_I04(anciennete_emploi_ans):
    """
    I-04 : Anciennete dans l'emploi en annees
    Vide/aberrant → -0.016536565
    [0,9]         → 0
    (9,19]        → lineaire
    >19           → -0.042302841
    """
    if anciennete_emploi_ans is None or pd.isna(anciennete_emploi_ans):
        return -0.016536565
    anc = float(anciennete_emploi_ans)
    if anc < 0 or anc > 100:
        return -0.016536565   # aberrant
    elif anc <= 9:
        return 0.0
    elif anc <= 19:
        return (anc - 9) * (-0.004230284)
    else:
        return -0.042302841


def notation_I05(cmc_3mois):
    """
    I-05 : Cumul Mouvements Crediteurs 3 mois (MAD)
    Prospect/vide → -0.700851023
    CMC=0         → 0
    (0,21258.838] → lineaire
    >21258.838    → -0.919682306
    PROXY : revenu_mensuel_MAD x 3
    """
    if cmc_3mois is None or pd.isna(cmc_3mois):
        return -0.700851023   # prospect
    cmc = float(cmc_3mois)
    if cmc < 0:
        return -0.700851023
    elif cmc == 0:
        return 0.0
    elif cmc <= 21258.838:
        return cmc * (-0.000043261)
    else:
        return -0.919682306


def notation_I06(genre):
    """
    I-06 : Genre
    Feminin / F / 0 → 0
    Masculin / M / 1 → +0.31712593
    Vide             → +0.31712593 (traite comme masculin)
    """
    if genre is None or pd.isna(genre):
        return 0.31712593
    g = str(genre).strip().upper()
    if g in ['F', 'FEMININ', '0']:
        return 0.0
    else:
        return 0.31712593


def notation_I07(csp_abb):
    """
    I-07 : Categorie Socioprofessionnelle
    G33 (fonctionnaires, retraites, employes) → 0
    G34 (liberales, artisans, commercants)    → +1.468552441
    """
    if csp_abb is None or pd.isna(csp_abb):
        return 1.468552441   # vide → G34
    csp = str(csp_abb).strip().upper()
    if csp == 'G33':
        return 0.0
    else:
        return 1.468552441


def notation_I08(profession_groupe_immo):
    """
    I-08 : Profession (detail metier)
    G35 (qualifies : medecins, ingenieurs, cadres...) → 0
    G36 (inactifs, artisans, commercants)             → +0.217633685
    """
    if profession_groupe_immo is None or pd.isna(profession_groupe_immo):
        return 0.0   # vide → G35 (favorable)
    grp = str(profession_groupe_immo).strip().upper()
    if grp == 'G35':
        return 0.0
    else:
        return 0.217633685


# ══════════════════════════════════════════════════════════════════
# PARTIE 2 — FONCTIONS DE NOTATION CONSOMMATION (C-01 a C-09)
# ══════════════════════════════════════════════════════════════════

def notation_C01(activite_groupe_conso):
    """
    C-01 : Activite de l'employeur (secteur)
    Groupe 1 (commerce, industrie, transport) → +0.401318443
    Groupe 2 (finance, immobilier, services)  → 0
    Groupe 3 (education, sante, admin)        → 0
    """
    if activite_groupe_conso is None or pd.isna(activite_groupe_conso):
        return 0.0
    grp = str(activite_groupe_conso).strip()
    if grp in ['Groupe 1', 'G1', '1']:
        return 0.401318443
    else:
        return 0.0


def notation_C02(profession_groupe_conso):
    """
    C-02 : Profession du client
    Groupe 1 (commercants, employes PME)       → 0
    Groupe 2 (cadres, liberales, militaires)   → 0
    Groupe 3 (fonctionnaires, retraites)       → -1.030454565
    """
    if profession_groupe_conso is None or pd.isna(profession_groupe_conso):
        return 0.0
    grp = str(profession_groupe_conso).strip()
    if grp in ['Groupe 3', 'G3', '3']:
        return -1.030454565
    else:
        return 0.0


def notation_C03(mode_reglement=None):
    """
    C-03 : Mode de reglement des echeances
    Code 2  (prelevement bancaire) → +1.243753855
    Code 30 (prelevement source)   → 0
    Autre / vide                   → +1.243753855
    PROXY : non disponible dans dataset → valeur par defaut Autre
    """
    if mode_reglement is None or pd.isna(mode_reglement):
        return 1.243753855   # Autre par defaut
    code = str(mode_reglement).strip()
    if code == '30':
        return 0.0
    else:
        return 1.243753855


def notation_C04(anciennete_emploi_ans):
    """
    C-04 : Anciennete professionnelle (annees) — CONSO
    ATTENTION : seuil a 2 ans (pas 9 ans comme immo)
    Vide/prospect → 0
    <=2 ans       → 0
    (2,6]         → lineaire
    >6 ans        → -0.301175384
    """
    if anciennete_emploi_ans is None or pd.isna(anciennete_emploi_ans):
        return 0.0
    anc = float(anciennete_emploi_ans)
    if anc < 0:
        return 0.0
    elif anc <= 2:
        return 0.0
    elif anc <= 6:
        return (anc - 2) * (-0.075293846)
    else:
        return -0.301175384


def notation_C05(anciennete_bancaire_ans):
    """
    C-05 : Anciennete bancaire (annees) — CONSO
    Info indispo  → -0.800299513
    Prospect/vide → -0.193770121
    <=1 an        → 0
    (1,22.22]     → lineaire
    >22.22 ans    → -1.03534582
    """
    if anciennete_bancaire_ans is None or pd.isna(anciennete_bancaire_ans):
        return -0.193770121   # prospect
    anc = float(anciennete_bancaire_ans)
    if anc < 0:
        return -0.193770121
    elif anc <= 1:
        return 0.0
    elif anc <= 22.22:
        return (anc - 1) * (-0.048791038)
    else:
        return -1.03534582


def notation_C06(duree_mois):
    """
    C-06 : Duree initiale du credit (mois) — CONSO
    <=6 mois  → 0
    (6,60]    → lineaire
    >60 mois  → 1.06976577 (plafond)
    """
    if duree_mois is None or pd.isna(duree_mois):
        return 0.0
    duree = float(duree_mois)
    if duree <= 6:
        return 0.0
    elif duree <= 60:
        return (duree - 6) * 0.019810477
    else:
        return 1.06976577


def notation_C07(revenu_mensuel_mad):
    """
    C-07 : Revenu MENSUEL (MAD) — CONSO
    ATTENTION : revenu MENSUEL pour conso (pas annuel)
    Vide       → 0
    (0,5521]   → lineaire
    >5521      → -1.346364629
    """
    if revenu_mensuel_mad is None or pd.isna(revenu_mensuel_mad):
        return 0.0
    rev = float(revenu_mensuel_mad)
    if rev <= 0:
        return 0.0
    elif rev <= 5521:
        return rev * (-0.000243862)
    else:
        return -1.346364629


def notation_C08(cmc_3mois):
    """
    C-08 : CMC 3 mois (MAD) — CONSO
    Prospect/vide    → -0.065878696
    <=9600           → 0
    (9600,16480]     → lineaire
    >16480           → -0.258049996
    PROXY : revenu_mensuel_MAD x 3
    """
    if cmc_3mois is None or pd.isna(cmc_3mois):
        return -0.065878696
    cmc = float(cmc_3mois)
    if cmc < 0:
        return -0.065878696
    elif cmc <= 9600:
        return 0.0
    elif cmc <= 16480:
        return (cmc - 9600) * (-0.000037507)
    else:
        return -0.258049996


def notation_C09(soldes_3mois):
    """
    C-09 : Somme soldes fin de mois 3 derniers mois (MAD)
    Prospect/vide → -0.056836459
    <=85          → 0
    (85,17090]    → lineaire
    >17090        → -0.844449424
    PROXY : revenu_mensuel_MAD x 2
    """
    if soldes_3mois is None or pd.isna(soldes_3mois):
        return -0.056836459
    sol = float(soldes_3mois)
    if sol < 0:
        return -0.056836459
    elif sol <= 85:
        return 0.0
    elif sol <= 17090:
        return (sol - 85) * (-0.000049659)
    else:
        return -0.844449424


# ══════════════════════════════════════════════════════════════════
# PARTIE 3 — GRILLES DE NOTATION
# ══════════════════════════════════════════════════════════════════

GRILLE_IMMO = [
    (0.062362, "BB-",  1.22,  1.27),
    (0.079833, "BB-",  1.54,  1.60),
    (0.13106,  "B+",   2.20,  2.29),
    (0.23279,  "B+",   3.36,  3.49),
    (0.26146,  "B",    4.92,  5.11),
    (0.28058,  "B",    5.41,  5.62),
    (0.33253,  "B-",   7.00,  7.27),
    (0.37398,  "B-",   8.34,  8.65),
    (0.45434,  "B-",   8.84,  9.17),
    (1.00000,  "CCC+", 11.13, 11.53),
]

GRILLE_CONSO = [
    (0.0050656, "BBB",  0.20,  0.22),
    (0.014124,  "BBB-", 0.34,  0.38),
    (0.047079,  "BB+",  0.52,  0.57),
    (0.051275,  "BB",   0.75,  0.83),
    (0.0819,    "BB-",  1.40,  1.54),
    (0.1158,    "B+",   2.37,  2.62),
    (0.15553,   "B+",   3.44,  3.80),
    (0.20965,   "B",    4.33,  4.78),
    (0.24333,   "B",    5.72,  6.30),
    (1.00000,   "B-",   7.74,  8.50),
]

def chercher_grille(notation_finale, grille):
    """Retourne (note, pd_pit, pd_ttc) selon la grille ABB."""
    for seuil, note, pd_pit, pd_ttc in grille:
        if notation_finale <= seuil:
            return note, pd_pit, pd_ttc
    # fallback derniere tranche
    return grille[-1][1], grille[-1][2], grille[-1][3]


# ══════════════════════════════════════════════════════════════════
# PARTIE 4 — FONCTIONS SCORE FINAL
# ══════════════════════════════════════════════════════════════════

def score_immo(client):
    """
    Calcule le score immobilier ABB pour un client.

    client : dict avec les cles :
        duree_credit_mois, revenu_mensuel_MAD,
        anciennete_bancaire_ans, anciennete_emploi_ans,
        CODE_GENDER, csp_abb, profession_groupe_immo

    Retourne : dict avec score_brut, notation_finale, note, pd_pit, pd_ttc
    """
    # Variables
    duree     = client.get('duree_credit_mois', 0)
    rev_ann   = client.get('revenu_mensuel_MAD', 0) * 12   # mensuel → annuel
    anc_banc  = client.get('anciennete_bancaire_ans', None)
    anc_empl  = client.get('anciennete_emploi_ans', None)
    cmc       = client.get('revenu_mensuel_MAD', 0) * 3    # proxy CMC
    genre     = client.get('CODE_GENDER', 'M')
    csp       = client.get('csp_abb', 'G34')
    prof_immo = client.get('profession_groupe_immo', 'G35')

    # Calcul de chaque notation
    i01 = notation_I01(duree)
    i02 = notation_I02(rev_ann)
    i03 = notation_I03(anc_banc)
    i04 = notation_I04(anc_empl)
    i05 = notation_I05(cmc)
    i06 = notation_I06(genre)
    i07 = notation_I07(csp)
    i08 = notation_I08(prof_immo)

    # Score brut
    constante = -1.735932972
    score = constante + i01 + i02 + i03 + i04 + i05 + i06 + i07 + i08

    # Notation finale (fonction logistique)
    notation_finale = 1 / (1 + math.exp(-score))

    # Grille ABB
    note, pd_pit, pd_ttc = chercher_grille(notation_finale, GRILLE_IMMO)

    return {
        'type_credit':      'immobilier',
        'score_brut':       round(score, 6),
        'notation_finale':  round(notation_finale, 6),
        'note_abb':         note,
        'pd_pit':           pd_pit,
        'pd_ttc':           pd_ttc,
        'detail': {
            'I01_duree':         round(i01, 6),
            'I02_revenu':        round(i02, 6),
            'I03_anc_bancaire':  round(i03, 6),
            'I04_anc_emploi':    round(i04, 6),
            'I05_cmc':           round(i05, 6),
            'I06_genre':         round(i06, 6),
            'I07_csp':           round(i07, 6),
            'I08_profession':    round(i08, 6),
            'constante':         constante,
        }
    }


def score_conso(client):
    """
    Calcule le score consommation ABB pour un client.

    client : dict avec les cles :
        duree_credit_mois, revenu_mensuel_MAD,
        anciennete_bancaire_ans, anciennete_emploi_ans,
        activite_groupe_conso, profession_groupe_conso,
        mode_reglement (optionnel — defaut Autre)

    Retourne : dict avec score_brut, notation_finale, note, pd_pit, pd_ttc
    """
    # Variables
    duree     = client.get('duree_credit_mois', 0)
    rev_mens  = client.get('revenu_mensuel_MAD', 0)    # MENSUEL pour conso
    anc_banc  = client.get('anciennete_bancaire_ans', None)
    anc_empl  = client.get('anciennete_emploi_ans', None)
    cmc       = rev_mens * 3     # proxy CMC 3 mois
    soldes    = rev_mens * 2     # proxy soldes 3 mois
    mode_reg  = client.get('mode_reglement', None)     # None → Autre
    activite  = client.get('activite_groupe_conso', 'Groupe 2')
    prof_cons = client.get('profession_groupe_conso', 'Groupe 1')

    # Calcul de chaque notation
    c01 = notation_C01(activite)
    c02 = notation_C02(prof_cons)
    c03 = notation_C03(mode_reg)
    c04 = notation_C04(anc_empl)
    c05 = notation_C05(anc_banc)
    c06 = notation_C06(duree)
    c07 = notation_C07(rev_mens)
    c08 = notation_C08(cmc)
    c09 = notation_C09(soldes)

    # Score brut
    constante = -2.28528801
    score = constante + c01 + c02 + c03 + c04 + c05 + c06 + c07 + c08 + c09

    # Notation finale (fonction logistique)
    notation_finale = 1 / (1 + math.exp(-score))

    # Grille ABB
    note, pd_pit, pd_ttc = chercher_grille(notation_finale, GRILLE_CONSO)

    return {
        'type_credit':      'consommation',
        'score_brut':       round(score, 6),
        'notation_finale':  round(notation_finale, 6),
        'note_abb':         note,
        'pd_pit':           pd_pit,
        'pd_ttc':           pd_ttc,
        'detail': {
            'C01_activite':      round(c01, 6),
            'C02_profession':    round(c02, 6),
            'C03_reglement':     round(c03, 6),
            'C04_anc_emploi':    round(c04, 6),
            'C05_anc_bancaire':  round(c05, 6),
            'C06_duree':         round(c06, 6),
            'C07_revenu':        round(c07, 6),
            'C08_cmc':           round(c08, 6),
            'C09_soldes':        round(c09, 6),
            'constante':         constante,
        }
    }


# ══════════════════════════════════════════════════════════════════
# PARTIE 5 — DISPATCH : noter_client
# ══════════════════════════════════════════════════════════════════

def noter_client(client, type_credit='immobilier'):
    """
    Fonction principale — dispatch vers immo ou conso.

    Parameters
    ----------
    client : dict — variables du client
    type_credit : 'immobilier' ou 'consommation'

    Returns
    -------
    dict avec note_abb, pd_pit, pd_ttc, score_brut, notation_finale
    """
    if type_credit.lower() in ['immobilier', 'immo', 'i']:
        return score_immo(client)
    elif type_credit.lower() in ['consommation', 'conso', 'c']:
        return score_conso(client)
    else:
        raise ValueError(f"type_credit inconnu : {type_credit}. "
                         f"Valeurs acceptees : 'immobilier' ou 'consommation'")


# ══════════════════════════════════════════════════════════════════
# PARTIE 6 — EXEMPLE CLIENT FICTIF (verification des calculs)
# ══════════════════════════════════════════════════════════════════

print("\n" + "="*60)
print("PARTIE 6 — EXEMPLE CLIENT FICTIF")
print("="*60)

client_exemple = {
    'duree_credit_mois':       240,     # 20 ans
    'revenu_mensuel_MAD':      8000,    # 8 000 MAD/mois
    'anciennete_bancaire_ans': 5,       # 5 ans
    'anciennete_emploi_ans':   3,       # 3 ans
    'CODE_GENDER':             'M',     # Masculin
    'csp_abb':                 'G33',   # Fonctionnaire
    'profession_groupe_immo':  'G35',   # Ingenieur
    'activite_groupe_conso':   'Groupe 3',
    'profession_groupe_conso': 'Groupe 3',
    'mode_reglement':          None,    # Autre (proxy)
}

# ── IMMOBILIER ────────────────────────────────────────────
print("\n--- CREDIT IMMOBILIER ---")
res_immo = noter_client(client_exemple, 'immobilier')

print(f"\nDetail des notations :")
detail = res_immo['detail']
print(f"  Constante          : {detail['constante']}")
print(f"  I-01 Duree         : {detail['I01_duree']:+.6f}")
print(f"  I-02 Revenu annuel : {detail['I02_revenu']:+.6f}")
print(f"  I-03 Anc. bancaire : {detail['I03_anc_bancaire']:+.6f}")
print(f"  I-04 Anc. emploi   : {detail['I04_anc_emploi']:+.6f}")
print(f"  I-05 CMC 3 mois    : {detail['I05_cmc']:+.6f}")
print(f"  I-06 Genre         : {detail['I06_genre']:+.6f}")
print(f"  I-07 CSP           : {detail['I07_csp']:+.6f}")
print(f"  I-08 Profession    : {detail['I08_profession']:+.6f}")

print(f"\n  Score brut         : {res_immo['score_brut']}")
print(f"  Notation finale    : {res_immo['notation_finale']}")
print(f"\n  ┌─ RESULTAT IMMOBILIER ─────────────────────────")
print(f"  │  NOTE ABB : {res_immo['note_abb']}")
print(f"  │  PD-PIT   : {res_immo['pd_pit']}%")
print(f"  │  PD-TTC   : {res_immo['pd_ttc']}%")
print(f"  └──────────────────────────────────────────────")

# ── CONSOMMATION ──────────────────────────────────────────
print("\n--- CREDIT CONSOMMATION ---")
res_conso = noter_client(client_exemple, 'consommation')

print(f"\nDetail des notations :")
detail = res_conso['detail']
print(f"  Constante          : {detail['constante']}")
print(f"  C-01 Activite      : {detail['C01_activite']:+.6f}")
print(f"  C-02 Profession    : {detail['C02_profession']:+.6f}")
print(f"  C-03 Reglement     : {detail['C03_reglement']:+.6f}")
print(f"  C-04 Anc. emploi   : {detail['C04_anc_emploi']:+.6f}")
print(f"  C-05 Anc. bancaire : {detail['C05_anc_bancaire']:+.6f}")
print(f"  C-06 Duree         : {detail['C06_duree']:+.6f}")
print(f"  C-07 Revenu mens.  : {detail['C07_revenu']:+.6f}")
print(f"  C-08 CMC 3 mois    : {detail['C08_cmc']:+.6f}")
print(f"  C-09 Soldes 3 mois : {detail['C09_soldes']:+.6f}")

print(f"\n  Score brut         : {res_conso['score_brut']}")
print(f"  Notation finale    : {res_conso['notation_finale']}")
print(f"\n  ┌─ RESULTAT CONSOMMATION ────────────────────────")
print(f"  │  NOTE ABB : {res_conso['note_abb']}")
print(f"  │  PD-PIT   : {res_conso['pd_pit']}%")
print(f"  │  PD-TTC   : {res_conso['pd_ttc']}%")
print(f"  └──────────────────────────────────────────────")

# ══════════════════════════════════════════════════════════════════
# PARTIE 7 — APPLICATION SUR X_TEST ENTIER
# ══════════════════════════════════════════════════════════════════

print("\n" + "="*60)
print("PARTIE 7 — APPLICATION SUR X_TEST")
print("="*60)

try:
    X_test  = pd.read_csv('data/X_test.csv')
    y_test  = pd.read_csv('data/y_test.csv').squeeze()
    print(f"X_test charge : {X_test.shape}")

    def noter_ligne(row, type_credit='immobilier'):
        """Applique la notation ABB sur une ligne du dataframe."""
        client = {
            'duree_credit_mois':       row.get('duree_credit_mois', 0),
            'revenu_mensuel_MAD':      row.get('revenu_mensuel_MAD', 0),
            'anciennete_bancaire_ans': row.get('anciennete_bancaire_ans', None),
            'anciennete_emploi_ans':   row.get('anciennete_emploi_ans', None),
            'CODE_GENDER':             row.get('CODE_GENDER', 'M'),
            'csp_abb':                 row.get('csp_abb', 'G34'),
            'profession_groupe_immo':  row.get('profession_groupe_immo', 'G35'),
            'activite_groupe_conso':   row.get('activite_groupe_conso', 'Groupe 2'),
            'profession_groupe_conso': row.get('profession_groupe_conso', 'Groupe 1'),
            'mode_reglement':          None,
        }
        res = noter_client(client, type_credit)
        return pd.Series({
            'score_abb':         res['score_brut'],
            'notation_abb':      res['notation_finale'],
            'note_abb':          res['note_abb'],
            'pd_pit_pct':        res['pd_pit'],
            'pd_ttc_pct':        res['pd_ttc'],
        })

    print("\nCalcul scoring ABB immobilier sur X_test...")
    notes_immo = X_test.apply(noter_ligne, axis=1,
                               type_credit='immobilier')
    notes_immo.columns = [c+'_immo' for c in notes_immo.columns]

    print("Calcul scoring ABB consommation sur X_test...")
    notes_conso = X_test.apply(noter_ligne, axis=1,
                                type_credit='consommation')
    notes_conso.columns = [c+'_conso' for c in notes_conso.columns]

    # Assembler le resultat
    X_test_note = pd.concat([X_test, notes_immo, notes_conso], axis=1)
    X_test_note['TARGET'] = y_test.values

    # Sauvegarder
    X_test_note.to_csv('data/X_test_note_abb.csv', index=False)
    print(f"\n✅ data/X_test_note_abb.csv sauvegarde : {X_test_note.shape}")

    # Distribution des notes
    print(f"\nDistribution notes ABB IMMOBILIER :")
    print(X_test_note['note_abb_immo'].value_counts().sort_index())

    print(f"\nDistribution notes ABB CONSOMMATION :")
    print(X_test_note['note_abb_conso'].value_counts().sort_index())

    # Analyse : note vs defaut reel
    print(f"\nTaux de defaut reel par note IMMOBILIER :")
    taux = X_test_note.groupby('note_abb_immo')['TARGET'].mean()
    for note, tx in taux.sort_values(ascending=False).items():
        print(f"  {note:<6} : {tx:.1%} de defauts reels")

    print(f"\nTaux de defaut reel par note CONSOMMATION :")
    taux = X_test_note.groupby('note_abb_conso')['TARGET'].mean()
    for note, tx in taux.sort_values(ascending=False).items():
        print(f"  {note:<6} : {tx:.1%} de defauts reels")

except FileNotFoundError:
    print("  X_test.csv non trouve — verifier le dossier data/")

print("\n" + "="*60)
print("NOTATION ABB TERMINEE")
print("Prochaine etape : 06_shap.py")
print("="*60)


# ══════════════════════════════════════════════════════════════════
# PARTIE 8 — LIEN ML + ABB : DECISION HYBRIDE FINALE
# Combine la probabilite ML et la note ABB
# pour une decision bancaire complete et coherente
# ══════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("PARTIE 8 — DECISION HYBRIDE ML + ABB")
print("="*60)

try:
    import pickle
    import pandas as pd

    # Charger X_test_note_abb et y_test
    df_note = pd.read_csv('data/X_test_note_abb.csv')
    y_test  = pd.read_csv('data/y_test.csv').squeeze()

    # Charger le meilleur modele ML — LightGBM 
    lgbm_data = pickle.load(open('models/lgbm_cw.pkl', 'rb'))
    model_ml  = lgbm_data['model']
    seuil_ml  = lgbm_data['seuil']

    # Charger X_test pour prediction ML
    X_test_ml = pd.read_csv('data/X_test.csv')

    # Probabilite et decision ML
    proba_ml    = model_ml.predict_proba(X_test_ml)[:, 1]
    decision_ml = (proba_ml >= seuil_ml).astype(int)

    # Ajouter au dataframe
    df_note['proba_ml']    = proba_ml
    df_note['seuil_ml']    = seuil_ml
    df_note['decision_ml'] = decision_ml  # 1=defaut 0=bon payeur
    df_note['TARGET']      = y_test.values

    # ── REGLE DE DECISION HYBRIDE ─────────────────────────────────
    # Basee sur ML + note ABB immobilier et consommation
    # Logique :
    #   REFUSE si ML dit defaut (decision_ml=1)
    #   REFUSE si note ABB = CCC+ ou B- (risque eleve)
    #   ALERTE si ML et ABB divergent
    #   ACCEPTE sinon

    notes_risque_eleve_immo  = ['CCC+', 'B-']
    notes_risque_eleve_conso = ['B-']

    def decision_hybride(row):
        ml_refuse  = row['decision_ml'] == 1
        abb_risque_immo  = row['note_abb_immo']  in notes_risque_eleve_immo
        abb_risque_conso = row['note_abb_conso'] in notes_risque_eleve_conso

        if ml_refuse and (abb_risque_immo or abb_risque_conso):
            return 'REFUSE — accord ML+ABB'
        elif ml_refuse and not abb_risque_immo and not abb_risque_conso:
            return 'REFUSE — ML alerte (ABB OK)'
        elif not ml_refuse and (abb_risque_immo or abb_risque_conso):
            return 'ALERTE — ABB risque (ML OK)'
        else:
            return 'ACCEPTE'

    df_note['decision_hybride'] = df_note.apply(decision_hybride, axis=1)

    # ── CONCORDANCE ML vs ABB ─────────────────────────────────────
    df_note['accord_ml_abb'] = (
        (df_note['decision_ml'] == 1) ==
        (df_note['note_abb_immo'].isin(notes_risque_eleve_immo))
    ).astype(int)

    # ── AFFICHAGE ─────────────────────────────────────────────────
    print(f"\nDistribution decisions hybrides ML + ABB :")
    dist = df_note['decision_hybride'].value_counts()
    for decision, count in dist.items():
        pct = count / len(df_note) * 100
        print(f"  {decision:<35} : {count:,} ({pct:.1f}%)")

    print(f"\nTaux de concordance ML vs ABB : "
          f"{df_note['accord_ml_abb'].mean():.1%}")

    # ── ANALYSE PAR NOTE ABB ──────────────────────────────────────
    print(f"\nAnalyse IMMOBILIER — taux defaut reel par note :")
    analyse_immo = df_note.groupby('note_abb_immo').agg(
        nb_clients=('TARGET', 'count'),
        defauts_reels=('TARGET', 'sum'),
        proba_ml_moy=('proba_ml', 'mean'),
        refuses_ml=('decision_ml', 'sum')
    ).reset_index()
    analyse_immo['taux_defaut_reel'] = (
        analyse_immo['defauts_reels'] / analyse_immo['nb_clients'])
    analyse_immo['taux_refuse_ml'] = (
        analyse_immo['refuses_ml'] / analyse_immo['nb_clients'])

    print(f"\n  {'Note':<8} {'Clients':>8} {'Defauts%':>10} "
          f"{'ProbaML moy':>12} {'Refuses ML%':>12}")
    print("  " + "─"*55)
    for _, r in analyse_immo.sort_values(
            'taux_defaut_reel', ascending=False).iterrows():
        print(f"  {r['note_abb_immo']:<8} {r['nb_clients']:>8,} "
              f"{r['taux_defaut_reel']:>9.1%} "
              f"{r['proba_ml_moy']:>11.3f} "
              f"{r['taux_refuse_ml']:>11.1%}")

    print(f"\nAnalyse CONSOMMATION — taux defaut reel par note :")
    analyse_conso = df_note.groupby('note_abb_conso').agg(
        nb_clients=('TARGET', 'count'),
        defauts_reels=('TARGET', 'sum'),
        proba_ml_moy=('proba_ml', 'mean'),
        refuses_ml=('decision_ml', 'sum')
    ).reset_index()
    analyse_conso['taux_defaut_reel'] = (
        analyse_conso['defauts_reels'] / analyse_conso['nb_clients'])
    analyse_conso['taux_refuse_ml'] = (
        analyse_conso['refuses_ml'] / analyse_conso['nb_clients'])

    print(f"\n  {'Note':<8} {'Clients':>8} {'Defauts%':>10} "
          f"{'ProbaML moy':>12} {'Refuses ML%':>12}")
    print("  " + "─"*55)
    for _, r in analyse_conso.sort_values(
            'taux_defaut_reel', ascending=False).iterrows():
        print(f"  {r['note_abb_conso']:<8} {r['nb_clients']:>8,} "
              f"{r['taux_defaut_reel']:>9.1%} "
              f"{r['proba_ml_moy']:>11.3f} "
              f"{r['taux_refuse_ml']:>11.1%}")

    # ── EXEMPLE 3 CLIENTS ─────────────────────────────────────────
    print(f"\nExemple de 3 clients — decision hybride :")
    print(f"  {'Client':>8} {'ProbaML':>9} {'Decision ML':>14} "
          f"{'Note immo':>10} {'Note conso':>11} {'Decision finale'}")
    print("  " + "─"*75)

    # 1 accepte accord, 1 refuse accord, 1 divergence
    ex_accepte  = df_note[df_note['decision_hybride']=='ACCEPTE'].iloc[0]
    ex_refuse   = df_note[df_note['decision_hybride'].str.startswith('REFUSE — accord')].iloc[0]
    ex_alerte   = df_note[df_note['decision_hybride'].str.startswith('ALERTE')].iloc[0] \
                  if (df_note['decision_hybride'].str.startswith('ALERTE')).sum() > 0 \
                  else None

    for nom, row in [('Client A', ex_accepte),
                     ('Client B', ex_refuse),
                     ('Client C', ex_alerte if ex_alerte is not None else ex_accepte)]:
        print(f"  {nom:>8} {row['proba_ml']:>9.3f} "
              f"{'DEFAUT' if row['decision_ml']==1 else 'BON PAYEUR':>14} "
              f"{row['note_abb_immo']:>10} "
              f"{row['note_abb_conso']:>11} "
              f"{row['decision_hybride']}")

    # ── SAUVEGARDE FINALE ─────────────────────────────────────────
    df_note.to_csv('data/X_test_note_abb.csv', index=False)
    print(f"\n✅ data/X_test_note_abb.csv mis a jour : {df_note.shape}")
    print(f"   Nouvelles colonnes : proba_ml | decision_ml | "
          f"decision_hybride | accord_ml_abb")

    # Export analyse
    analyse_immo.to_csv('results/analyse_note_immo.csv',  index=False)
    analyse_conso.to_csv('results/analyse_note_conso.csv', index=False)
    print(f"✅ results/analyse_note_immo.csv + analyse_note_conso.csv")

    print(f"\n{'='*60}")
    print(f"SYSTEME HYBRIDE ML + ABB COMPLET")
    print(f"  ML  : LightGBM class_weight — AUC 0.7619 — seuil {seuil_ml}")
    print(f"  ABB : 2 modeles (immo + conso) — grilles officielles")
    print(f"  Decision : 4 categories (Accepte/Refuse accord/Alerte/Refuse ML)")
    print(f"{'='*60}")

except FileNotFoundError as e:
    print(f"  Fichier manquant : {e}")
    print(f"  Lancer d abord : python src/05_lightgbm_smote.py")