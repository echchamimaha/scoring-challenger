"""
formulaire_client.py — FORMULAIRE CLIENT ABB
PFE Master Data Science & IA — Al Barid Bank 2025/2026

2 parcours :
  1. Client existant  → entre son ID → donnees recuperees automatiquement
  2. Nouveau client   → remplit 8 champs → calculs automatiques

Output : dict client pret pour eligibility + ML + scoring ABB
"""

import pandas as pd
import numpy as np
import os
import pickle
import math
from datetime import date, datetime

# ══════════════════════════════════════════════════════════════════
# CHARGEMENT BASE CLIENTS EXISTANTS (simulation)
# En production : connexion NASR/SAB ABB
# ══════════════════════════════════════════════════════════════════
def charger_base_clients():
    """
    Charge la base des clients existants.
    En production : requete API systeme bancaire ABB.
    Ici : on utilise X_test.csv comme simulation.
    """
    try:
        df = pd.read_csv('data/X_test.csv')
        y  = pd.read_csv('data/y_test.csv').squeeze()
        df['TARGET'] = y.values
        # Ajouter un ID client simulé
        df['ID_CLIENT'] = ['ABB' + str(100000 + i) for i in range(len(df))]
        return df
    except FileNotFoundError:
        return None


# ══════════════════════════════════════════════════════════════════
# MAPPINGS CSP ET PROFESSION
# ══════════════════════════════════════════════════════════════════
PROFESSIONS_G33 = [
    "Fonctionnaire", "Agent de l'Etat", "Militaire",
    "Employe secteur public", "Retraite fonctionnaire",
    "Personnel bancaire", "Agent collectivite locale"
]

PROFESSIONS_G34 = [
    "Profession liberale", "Medecin prive", "Avocat",
    "Architecte", "Ingenieur independant", "Commercant",
    "Artisan", "Auto-entrepreneur", "Chef d'entreprise"
]

PROFESSIONS_G35 = [
    "Medecin", "Ingenieur", "Avocat", "Architecte",
    "Cadre superieur", "Professeur", "Pharmacien",
    "Expert comptable", "Informaticien cadre", "Fonctionnaire cadre"
]

PROFESSIONS_G36 = [
    "Commercant", "Artisan", "Agriculteur", "Chauffeur taxi",
    "Femme au foyer", "Sans emploi", "Ouvrier independant"
]

ACTIVITES_GROUPE1 = [
    "Commerce", "Industrie", "Transport", "Hotellerie",
    "Restauration", "Informatique", "Telecom", "Construction"
]

ACTIVITES_GROUPE2 = [
    "Finance", "Immobilier", "Agriculture", "Services",
    "Assurance", "Pharmacie", "Distribution"
]

ACTIVITES_GROUPE3 = [
    "Education", "Sante", "Administration publique",
    "Banque", "Enseignement", "Securite sociale", "Culture"
]


def deduire_csp(profession):
    """Deduit le groupe CSP (G33/G34) depuis la profession."""
    if any(p.lower() in profession.lower() for p in
           ["fonctionnaire", "etat", "militaire", "public",
            "retraite", "bancaire", "collectivite"]):
        return 'G33'
    return 'G34'


def deduire_groupe_immo(profession):
    """Deduit le groupe profession immobilier (G35/G36)."""
    g36_keywords = ["commercant", "artisan", "agriculteur",
                    "taxi", "foyer", "sans emploi", "ouvrier independant"]
    if any(k in profession.lower() for k in g36_keywords):
        return 'G36'
    return 'G35'


def deduire_groupe_conso(profession):
    """Deduit le groupe profession consommation (Groupe 1/2/3)."""
    g3_keywords = ["fonctionnaire", "etat", "retraite",
                   "public", "ministere", "commune", "collectivite"]
    if any(k in profession.lower() for k in g3_keywords):
        return 'Groupe 3'
    return 'Groupe 1'


def deduire_activite(secteur):
    """Deduit le groupe activite (Groupe 1/2/3)."""
    g3_keywords = ["education", "sante", "administration",
                   "banque", "enseignement", "securite", "culture"]
    g2_keywords = ["finance", "immobilier", "agriculture",
                   "assurance", "pharmacie"]
    if any(k in secteur.lower() for k in g3_keywords):
        return 'Groupe 3'
    elif any(k in secteur.lower() for k in g2_keywords):
        return 'Groupe 2'
    return 'Groupe 1'


def calculer_variables_auto(champs):
    """
    Calcule automatiquement toutes les variables derivees
    a partir des 8 champs saisis par le client.
    """
    today = date.today()

    # Age
    date_naissance = champs['date_naissance']
    age = (today - date_naissance).days / 365.25

    # Anciennete emploi
    date_embauche = champs['date_embauche']
    anciennete_emploi = (today - date_embauche).days / 365.25

    # Anciennete bancaire
    anciennete_bancaire = champs.get('anciennete_bancaire', 0)

    # Revenu et credit
    revenu = champs['revenu_mensuel_mad']
    montant = champs['montant_credit_mad']
    duree = champs['duree_credit_mois']

    # Mensualite estimee (amortissement simple)
    mensualite = montant / duree if duree > 0 else 0

    # Taux endettement
    taux_endettement = mensualite / revenu if revenu > 0 else 1.0

    # Reste a vivre
    reste_a_vivre = revenu - mensualite

    # Charge familiale
    nb_personnes = champs['nb_personnes_charge']
    charge_familiale = nb_personnes / revenu if revenu > 0 else 0

    # Ratio credit/revenu
    ratio_credit_revenu = montant / (revenu * 12) if revenu > 0 else 99

    # Flags
    flag_no_job     = 1 if anciennete_emploi < 0.1 else 0
    flag_instable   = 1 if anciennete_emploi < 1 else 0
    flag_surendette = 1 if taux_endettement > 0.40 else 0
    flag_min_vital  = 1 if reste_a_vivre < 1500 else 0
    flag_age_ok     = 1 if 20 <= age <= 70 else 0

    # Age fin credit
    age_fin_credit  = age + duree / 12
    depasse_age_limite = 1 if age_fin_credit > 60 else 0
    marge_age       = 60 - age_fin_credit

    # Stabilite profil
    stabilite_profil = min(anciennete_emploi / 5, 1.0)
    revenu_stable    = 1 if champs['csp_abb'] == 'G33' else 0

    # Fidelite vs engagement
    fidelite_vs_engagement = anciennete_bancaire / (duree / 12) if duree > 0 else 0

    # Proxies ABB
    cmc_3mois    = revenu * 3
    soldes_3mois = revenu * 2

    # EXT_SOURCE_MEAN — proxy moyenne dataset (0.50 = neutre)
    ext_source_mean = 0.50

    return {
        # Variables saisies
        'duree_credit_mois':       duree,
        'revenu_mensuel_MAD':      revenu,
        'CODE_GENDER':             champs['genre'],
        'csp_abb':                 champs['csp_abb'],
        'profession_groupe_immo':  champs['profession_groupe_immo'],
        'profession_groupe_conso': champs['profession_groupe_conso'],
        'activite_groupe_conso':   champs['activite_groupe_conso'],

        # Variables calculees automatiquement
        'age_ans':                 round(age, 1),
        'anciennete_emploi_ans':   round(anciennete_emploi, 1),
        'anciennete_bancaire_ans': round(anciennete_bancaire, 1),
        'CNT_FAM_MEMBERS':         nb_personnes,
        'CNT_CHILDREN':            max(0, nb_personnes - 1),
        'AMT_CREDIT':              montant,
        'AMT_ANNUITY':             mensualite,
        'AMT_GOODS_PRICE':         montant,

        # Features metier
        'taux_endettement':        round(taux_endettement, 4),
        'reste_a_vivre':           round(reste_a_vivre, 2),
        'charge_familiale':        round(charge_familiale, 6),
        'ratio_credit_revenu':     round(ratio_credit_revenu, 4),
        'stabilite_profil':        round(stabilite_profil, 4),
        'revenu_stable':           revenu_stable,
        'fidelite_vs_engagement':  round(fidelite_vs_engagement, 4),
        'age_fin_credit':          round(age_fin_credit, 1),
        'marge_age':               round(marge_age, 1),
        'depasse_age_limite':      depasse_age_limite,

        # Flags
        'flag_no_job':             flag_no_job,
        'flag_instable':           flag_instable,
        'flag_surendette':         flag_surendette,
        'flag_min_vital':          flag_min_vital,
        'flag_age_ok':             flag_age_ok,

        # Proxies ABB
        'cmc_3mois_proxy':         round(cmc_3mois, 2),
        'soldes_3mois_proxy':      round(soldes_3mois, 2),
        'EXT_SOURCE_MEAN':         ext_source_mean,

        # Variables scoring
        'type_credit':             champs['type_credit'],
        'montant_credit_mad':      montant,
        'mensualite_estimee':      round(mensualite, 2),

        # Variables additionnelles pour compatibilite ML
        'charges_en_cours_MAD':    round(mensualite * 0.8, 2),
        'charge_totale_revenu':    round(taux_endettement * 1.1, 4),
        'SKIP_SCORE_1':            0.5,
        'SKIP_SCORE_2':            0.5,
        'flag_ext1_disponible':    0,
    }


# ══════════════════════════════════════════════════════════════════
# PARCOURS 1 — CLIENT EXISTANT
# ══════════════════════════════════════════════════════════════════
def formulaire_client_existant(base_clients=None):
    """
    Parcours client existant ABB.
    Entre son ID → donnees recuperees automatiquement.
    Saisit juste : type_credit, montant, duree.
    """
    print("\n" + "="*55)
    print("  ESPACE CLIENT ABB — Deja Client")
    print("="*55)

    id_client = input("\n  Votre identifiant client ABB : ").strip()

    # Recuperation depuis la base
    if base_clients is not None and 'ID_CLIENT' in base_clients.columns:
        mask = base_clients['ID_CLIENT'] == id_client
        if mask.sum() == 0:
            print(f"\n  ❌ Client {id_client} non trouve.")
            print("  Redirection vers formulaire nouveau client...\n")
            return formulaire_nouveau_client()
        row = base_clients[mask].iloc[0]
    else:
        print(f"\n  ⚠️  Base clients non disponible — mode demo")
        # Donnees demo pour un client fictif
        row = pd.Series({
            'age_ans': 42,
            'revenu_mensuel_MAD': 9500,
            'anciennete_bancaire_ans': 7,
            'anciennete_emploi_ans': 8,
            'CODE_GENDER': 'M',
            'csp_abb': 'G33',
            'profession_groupe_immo': 'G35',
            'profession_groupe_conso': 'Groupe 3',
            'activite_groupe_conso': 'Groupe 3',
            'CNT_FAM_MEMBERS': 4,
            'EXT_SOURCE_MEAN': 0.55,
            'SKIP_SCORE_1': 0.6,
            'SKIP_SCORE_2': 0.58,
            'flag_ext1_disponible': 1,
        })

    print(f"\n  ✅ Client trouve : {id_client}")
    print(f"\n  Vos informations recuperees automatiquement :")
    print(f"    Age                 : {row.get('age_ans', 'N/A')} ans")
    print(f"    Revenu mensuel      : {row.get('revenu_mensuel_MAD', 'N/A'):,.0f} MAD")
    print(f"    Anciennete bancaire : {row.get('anciennete_bancaire_ans', 'N/A'):.1f} ans")
    print(f"    Anciennete emploi   : {row.get('anciennete_emploi_ans', 'N/A'):.1f} ans")
    print(f"    Genre               : {row.get('CODE_GENDER', 'N/A')}")
    print(f"    CSP                 : {row.get('csp_abb', 'N/A')}")

    print(f"\n  --- Questions complementaires ---")

    # 3 questions pour le client existant
    print("\n  Type de credit souhaite :")
    print("    1. Immobilier (BARID SAKANE)")
    print("    2. Consommation")
    choix = input("  Votre choix (1 ou 2) : ").strip()
    type_credit = 'immobilier' if choix == '1' else 'consommation'

    montant = float(input("\n  Montant souhaite (MAD) : ").strip())
    duree   = int(input("  Duree souhaitee (mois) : ").strip())

    # Assembler les donnees
    revenu = float(row.get('revenu_mensuel_MAD', 5000))
    mensualite = montant / duree if duree > 0 else 0

    client = {
        # Recupere automatiquement
        'age_ans':                 float(row.get('age_ans', 35)),
        'revenu_mensuel_MAD':      revenu,
        'anciennete_bancaire_ans': float(row.get('anciennete_bancaire_ans', 0)),
        'anciennete_emploi_ans':   float(row.get('anciennete_emploi_ans', 0)),
        'CODE_GENDER':             str(row.get('CODE_GENDER', 'M')),
        'csp_abb':                 str(row.get('csp_abb', 'G34')),
        'profession_groupe_immo':  str(row.get('profession_groupe_immo', 'G35')),
        'profession_groupe_conso': str(row.get('profession_groupe_conso', 'Groupe 1')),
        'activite_groupe_conso':   str(row.get('activite_groupe_conso', 'Groupe 2')),
        'CNT_FAM_MEMBERS':         int(row.get('CNT_FAM_MEMBERS', 2)),
        'EXT_SOURCE_MEAN':         float(row.get('EXT_SOURCE_MEAN', 0.5)),
        'SKIP_SCORE_1':            float(row.get('SKIP_SCORE_1', 0.5)),
        'SKIP_SCORE_2':            float(row.get('SKIP_SCORE_2', 0.5)),
        'flag_ext1_disponible':    int(row.get('flag_ext1_disponible', 0)),

        # Saisi par le client
        'type_credit':             type_credit,
        'montant_credit_mad':      montant,
        'duree_credit_mois':       duree,

        # Calcules automatiquement
        'AMT_CREDIT':              montant,
        'AMT_ANNUITY':             mensualite,
        'AMT_GOODS_PRICE':         montant,
        'mensualite_estimee':      round(mensualite, 2),
        'taux_endettement':        round(mensualite / revenu, 4) if revenu > 0 else 1.0,
        'reste_a_vivre':           round(revenu - mensualite, 2),
        'ratio_credit_revenu':     round(montant / (revenu * 12), 4) if revenu > 0 else 99,
        'charge_familiale':        round(int(row.get('CNT_FAM_MEMBERS', 2)) / revenu, 6),
        'age_fin_credit':          round(float(row.get('age_ans', 35)) + duree / 12, 1),
        'marge_age':               round(60 - float(row.get('age_ans', 35)) - duree / 12, 1),
        'depasse_age_limite':      1 if float(row.get('age_ans', 35)) + duree / 12 > 60 else 0,
        'stabilite_profil':        min(float(row.get('anciennete_emploi_ans', 0)) / 5, 1.0),
        'revenu_stable':           1 if str(row.get('csp_abb', 'G34')) == 'G33' else 0,
        'fidelite_vs_engagement':  float(row.get('anciennete_bancaire_ans', 0)) / (duree / 12) if duree > 0 else 0,
        'flag_no_job':             0,
        'flag_instable':           1 if float(row.get('anciennete_emploi_ans', 0)) < 1 else 0,
        'flag_surendette':         1 if mensualite / revenu > 0.40 else 0,
        'flag_min_vital':          1 if revenu - mensualite < 1500 else 0,
        'flag_age_ok':             1 if 20 <= float(row.get('age_ans', 35)) <= 70 else 0,
        'cmc_3mois_proxy':         revenu * 3,
        'soldes_3mois_proxy':      revenu * 2,
        'charges_en_cours_MAD':    round(mensualite * 0.8, 2),
        'charge_totale_revenu':    round((mensualite / revenu) * 1.1, 4) if revenu > 0 else 1.0,
        'CNT_CHILDREN':            max(0, int(row.get('CNT_FAM_MEMBERS', 2)) - 1),
    }

    print(f"\n  ✅ Dossier pret pour analyse.")
    return client


# ══════════════════════════════════════════════════════════════════
# PARCOURS 2 — NOUVEAU CLIENT
# ══════════════════════════════════════════════════════════════════
def formulaire_nouveau_client():
    """
    Parcours nouveau client.
    8 champs a saisir + calculs automatiques.
    """
    print("\n" + "="*55)
    print("  NOUVEAU CLIENT — Formulaire de Demande")
    print("="*55)
    print("  Veuillez remplir les informations suivantes.\n")

    champs = {}

    # ── CHAMP 1 : Date de naissance ──────────────────────
    print("  [1/8] Date de naissance")
    date_str = input("        Format JJ/MM/AAAA : ").strip()
    try:
        champs['date_naissance'] = datetime.strptime(date_str, "%d/%m/%Y").date()
    except:
        print("        Format invalide — utilisation date demo : 01/01/1985")
        champs['date_naissance'] = date(1985, 1, 1)

    # ── CHAMP 2 : Genre ──────────────────────────────────
    print("\n  [2/8] Genre")
    print("        1. Masculin   2. Feminin")
    choix = input("        Votre choix : ").strip()
    champs['genre'] = 'M' if choix == '1' else 'F'

    # ── CHAMP 3 : Profession ─────────────────────────────
    print("\n  [3/8] Profession / Secteur d'activite")
    print("        1. Fonctionnaire / Agent public")
    print("        2. Salarie secteur prive (employe, cadre)")
    print("        3. Profession liberale (medecin, avocat, ingenieur)")
    print("        4. Commercant / Artisan / Independant")
    print("        5. Retraite")
    print("        6. Sans emploi / Inactif")
    choix = input("        Votre choix (1-6) : ").strip()

    mapping_prof = {
        '1': ('Fonctionnaire', 'G33', 'G35', 'Groupe 3', 'Groupe 3'),
        '2': ('Salarie prive', 'G34', 'G35', 'Groupe 1', 'Groupe 1'),
        '3': ('Profession liberale', 'G34', 'G35', 'Groupe 2', 'Groupe 2'),
        '4': ('Commercant', 'G34', 'G36', 'Groupe 1', 'Groupe 1'),
        '5': ('Retraite', 'G33', 'G35', 'Groupe 3', 'Groupe 3'),
        '6': ('Sans emploi', 'G34', 'G36', 'Groupe 1', 'Groupe 1'),
    }
    prof_data = mapping_prof.get(choix, mapping_prof['2'])
    champs['profession']            = prof_data[0]
    champs['csp_abb']               = prof_data[1]
    champs['profession_groupe_immo']= prof_data[2]
    champs['profession_groupe_conso']= prof_data[3]
    champs['activite_groupe_conso'] = prof_data[4]

    # ── CHAMP 4 : Date d'embauche ─────────────────────────
    print("\n  [4/8] Date de debut d'emploi actuel")
    if champs['profession'] in ['Sans emploi']:
        print("        Non applicable — sans emploi")
        champs['date_embauche'] = date.today()
    else:
        date_str = input("        Format JJ/MM/AAAA : ").strip()
        try:
            champs['date_embauche'] = datetime.strptime(date_str, "%d/%m/%Y").date()
        except:
            print("        Format invalide — utilisation date demo : 01/01/2018")
            champs['date_embauche'] = date(2018, 1, 1)

    # ── CHAMP 5 : Revenu mensuel ──────────────────────────
    print("\n  [5/8] Revenu mensuel net (MAD)")
    try:
        champs['revenu_mensuel_mad'] = float(input("        Montant : ").strip())
    except:
        champs['revenu_mensuel_mad'] = 5000.0

    # ── CHAMP 6 : Personnes a charge ─────────────────────
    print("\n  [6/8] Nombre de personnes dans le foyer")
    print("        (vous inclus)")
    try:
        champs['nb_personnes_charge'] = int(input("        Nombre : ").strip())
    except:
        champs['nb_personnes_charge'] = 2

    # ── CHAMP 7 : Type de credit ──────────────────────────
    print("\n  [7/8] Type de credit souhaite")
    print("        1. Immobilier (BARID SAKANE)")
    print("        2. Consommation")
    choix = input("        Votre choix (1 ou 2) : ").strip()
    champs['type_credit'] = 'immobilier' if choix == '1' else 'consommation'

    # ── CHAMP 8 : Montant et duree ────────────────────────
    print("\n  [8/8] Details du credit")
    try:
        champs['montant_credit_mad'] = float(
            input("        Montant souhaite (MAD) : ").strip())
    except:
        champs['montant_credit_mad'] = 300000.0

    try:
        champs['duree_credit_mois'] = int(
            input("        Duree souhaitee (mois) : ").strip())
    except:
        champs['duree_credit_mois'] = 120

    # Anciennete bancaire = 0 pour nouveau client
    champs['anciennete_bancaire'] = 0

    # Calcul automatique de toutes les variables
    print("\n  Calcul des variables en cours...")
    client = calculer_variables_auto(champs)

    # Variables ML non disponibles → valeurs neutres
    client['EXT_SOURCE_MEAN']      = 0.50  # moyenne dataset
    client['SKIP_SCORE_1']         = 0.50
    client['SKIP_SCORE_2']         = 0.50
    client['flag_ext1_disponible'] = 0     # score externe non disponible

    print(f"\n  ✅ Dossier pret pour analyse.")
    return client


# ══════════════════════════════════════════════════════════════════
# AFFICHAGE RECAPITULATIF CLIENT
# ══════════════════════════════════════════════════════════════════
def afficher_recapitulatif(client):
    """Affiche le recapitulatif des informations client."""
    print("\n" + "="*55)
    print("  RECAPITULATIF DU DOSSIER")
    print("="*55)
    print(f"\n  Type de credit    : {client.get('type_credit','—').upper()}")
    print(f"  Montant           : {client.get('montant_credit_mad',0):,.0f} MAD")
    print(f"  Duree             : {client.get('duree_credit_mois',0)} mois")
    print(f"  Mensualite est.   : {client.get('mensualite_estimee',0):,.0f} MAD")
    print(f"\n  Age               : {client.get('age_ans',0):.0f} ans")
    print(f"  Revenu mensuel    : {client.get('revenu_mensuel_MAD',0):,.0f} MAD")
    print(f"  Anc. emploi       : {client.get('anciennete_emploi_ans',0):.1f} ans")
    print(f"  Anc. bancaire     : {client.get('anciennete_bancaire_ans',0):.1f} ans")
    print(f"  Personnes foyer   : {client.get('CNT_FAM_MEMBERS',0)}")
    print(f"\n  Taux endettement  : {client.get('taux_endettement',0):.1%}")
    print(f"  Reste a vivre     : {client.get('reste_a_vivre',0):,.0f} MAD")
    print(f"  Age fin credit    : {client.get('age_fin_credit',0):.0f} ans")
    print(f"\n  CSP               : {client.get('csp_abb','—')}")
    print(f"  Groupe profession : {client.get('profession_groupe_immo','—')} (immo)")


# ══════════════════════════════════════════════════════════════════
# POINT D'ENTREE PRINCIPAL
# ══════════════════════════════════════════════════════════════════
def accueil():
    """
    Page d'accueil — choix du parcours client.
    Retourne le dict client pret pour eligibility + ML + ABB.
    """
    print("\n" + "="*55)
    print("  AL BARID BANK — Simulateur Credit Scoring")
    print("  Plateforme Intelligente de Credit Scoring")
    print("="*55)
    print("\n  Bienvenue. Vous etes :")
    print("    1. Deja client Al Barid Bank")
    print("    2. Nouveau client")

    choix = input("\n  Votre choix (1 ou 2) : ").strip()

    if choix == '1':
        base = charger_base_clients()
        client = formulaire_client_existant(base)
    else:
        client = formulaire_nouveau_client()

    afficher_recapitulatif(client)
    return client


# ══════════════════════════════════════════════════════════════════
# TEST — DEMO SANS SAISIE (pour verifier que le code fonctionne)
# ══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("\n" + "="*55)
    print("  TEST DEMO — Client fictif sans saisie")
    print("="*55)

    # Simulation nouveau client
    champs_demo = {
        'date_naissance':   date(1985, 3, 15),
        'genre':            'M',
        'profession':       'Fonctionnaire',
        'csp_abb':          'G33',
        'profession_groupe_immo':  'G35',
        'profession_groupe_conso': 'Groupe 3',
        'activite_groupe_conso':   'Groupe 3',
        'date_embauche':    date(2010, 9, 1),
        'revenu_mensuel_mad': 9000,
        'nb_personnes_charge': 4,
        'type_credit':      'immobilier',
        'montant_credit_mad': 500000,
        'duree_credit_mois':  240,
        'anciennete_bancaire': 0,
    }

    client_demo = calculer_variables_auto(champs_demo)
    client_demo['EXT_SOURCE_MEAN']      = 0.50
    client_demo['SKIP_SCORE_1']         = 0.50
    client_demo['SKIP_SCORE_2']         = 0.50
    client_demo['flag_ext1_disponible'] = 0

    afficher_recapitulatif(client_demo)

    print("\n  Variables calculees automatiquement :")
    variables_affichees = [
        'age_ans', 'anciennete_emploi_ans', 'anciennete_bancaire_ans',
        'taux_endettement', 'reste_a_vivre', 'mensualite_estimee',
        'ratio_credit_revenu', 'depasse_age_limite', 'marge_age',
        'flag_surendette', 'flag_min_vital', 'flag_instable',
        'flag_no_job', 'flag_age_ok', 'cmc_3mois_proxy',
    ]
    for var in variables_affichees:
        print(f"    {var:<30} : {client_demo.get(var, 'N/A')}")

    print(f"\n Client pret pour eligibility + ML + scoring ABB")
    print(f"   → eligibility.py   : verifier les 5 regles")
    print(f"   → ML model         : predire probabilite defaut")
    print(f"   → 07_notation_abb  : calculer note bancaire")