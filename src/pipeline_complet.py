"""
pipeline_complet.py — TEST COMPLET SCORING AL BARID BANK
PFE Master Data Science & IA 2025/2026

Pipeline complet en terminal :
  Accueil → Identification → Formulaire → Eligibilité
  → ML (LightGBM) → ABB → SHAP individuel → Décision hybride
  → Recalibrage si refus → Résumé final

Lance : python src/pipeline_complet.py
"""

import pandas as pd
import numpy as np
import pickle
import math
import os
import sys
from datetime import date, datetime

# ══════════════════════════════════════════════════════════════════
# SHAP optionnel
# ══════════════════════════════════════════════════════════════════
try:
    import shap
    SHAP_OK = True
except ImportError:
    SHAP_OK = False

# ══════════════════════════════════════════════════════════════════
# HELPERS AFFICHAGE
# ══════════════════════════════════════════════════════════════════
W = 58

def ligne(c='═'): print(c * W)
def titre(t):
    ligne()
    print(f"  {t}")
    ligne()

def section(t):
    print(f"\n  {'─'*50}")
    print(f"  {t}")
    print(f"  {'─'*50}")

def ok(t):   print(f"  [OK]  {t}")
def err(t):  print(f"  [!!]  {t}")
def info(t): print(f"  [i]   {t}")
def warn(t): print(f"  [>>]  {t}")

# ══════════════════════════════════════════════════════════════════
# CHARGEMENT BASE + MODELE
# ══════════════════════════════════════════════════════════════════
def charger_ressources():
    res = {}

    # Base clients
    try:
        df = pd.read_csv('data/X_test.csv')
        y  = pd.read_csv('data/y_test.csv').squeeze()
        df['TARGET']    = y.values
        df['ID_CLIENT'] = ['ABB' + str(100000 + i) for i in range(len(df))]

        res['base'] = df
        ok(f"Base clients : {len(df):,} clients")
    except FileNotFoundError:
        err("data/X_test.csv introuvable")
        res['base'] = None

    # Modele ML
    try:
        lgbm_data = pickle.load(open('models/lgbm_cw.pkl', 'rb'))
        res['model']  = lgbm_data['model']
        res['seuil']  = lgbm_data['seuil']
        ok(f"Modele ML : LightGBM | seuil {res['seuil']}")
    except Exception as e:
        err(f"Modele ML indisponible : {e}")
        res['model'] = None
        res['seuil'] = 0.55

    # Encodeurs
    try:
        res['encoders'] = pickle.load(open('models/label_encoders.pkl', 'rb'))
        ok("Encodeurs : OK")
    except Exception:
        res['encoders'] = {}

    # SHAP values preCalculees
    try:
        res['shap_df'] = pd.read_csv('results/shap_values.csv')
        ok(f"SHAP values : {res['shap_df'].shape}")
    except Exception:
        res['shap_df'] = None

    return res


# ══════════════════════════════════════════════════════════════════
# IDENTIFICATION CLIENT
# ══════════════════════════════════════════════════════════════════
def identifier_client(base):
    print("\n  Entrez votre identifiant client")
    print("  Exemples : 100024  ou  ABB100024\n")

    while True:
        saisie = input("  Votre identifiant : ").strip()
        if not saisie:
            print("  Saisie vide — reessayez")
            continue

        if saisie.isdigit():
            saisie = 'ABB' + saisie

        saisie = saisie.upper()
        if not saisie.startswith('ABB'):
            err("Format invalide — entrez un ID comme 100024 ou ABB100024")
        else:
            mask = base['ID_CLIENT'] == saisie
            if mask.sum() > 0:
                return base[mask].iloc[0]
            err(f"ID '{saisie}' non trouve dans la base")

        while True:
            retry = input("\n  Reessayer ? (o/n) : ").strip().lower()
            if retry in ('o','n','oui','non'):
                break
        if retry in ('n','non'):
            return None

def poser_3_questions(row):
    revenu = float(row.get('revenu_mensuel_MAD', 5000))

    # Q1 — Type crédit
    section("[1/3] Type de crédit souhaité")
    print("  1. Crédit Immobilier — BARID SAKANE")
    print("  2. Crédit Consommation")
    while True:
        c = input("  Votre choix (1 ou 2) : ").strip()
        if c in ('1','2'):
            break
        print("  Entrez 1 ou 2")
    type_credit = 'immobilier' if c == '1' else 'consommation'
    ok(f"{type_credit.upper()} selectionne")

    # Q2 — Montant
    section("[2/3] Montant souhaité (MAD)")
    lim = "100 000 – 2 000 000" if type_credit == 'immobilier' else "5 000 – 500 000"
    print(f"  Limites ABB : {lim} MAD")
    while True:
        try:
            montant = float(input("  Montant : ").strip()
                           .replace(' ','').replace(',','').replace('\u202f',''))
            mn, mx = (100_000, 2_000_000) if type_credit == 'immobilier' \
                     else (5_000, 500_000)
            if not (mn <= montant <= mx):
                warn(f"Hors limites ({mn:,} – {mx:,} MAD)")
                continue
            break
        except ValueError:
            print("  Montant invalide")
    ok(f"{montant:,.0f} MAD")

    # Q3 — Durée
    section("[3/3] Durée souhaitée (mois)")
    lim_m = "60 – 300 mois" if type_credit == 'immobilier' else "6 – 84 mois"
    print(f"  Limites ABB : {lim_m}")
    while True:
        try:
            duree = int(input("  Durée (mois) : ").strip())
            mn_d, mx_d = (60, 300) if type_credit == 'immobilier' else (6, 84)
            if not (mn_d <= duree <= mx_d):
                warn(f"Hors limites ({mn_d} – {mx_d} mois)")
                continue
            break
        except ValueError:
            print("  Durée invalide")
    ok(f"{duree} mois ({duree//12} ans {duree%12} mois)")

    mensualite = montant / duree
    return type_credit, montant, duree, mensualite


# ══════════════════════════════════════════════════════════════════
# FORMULAIRE NOUVEAU CLIENT (8 champs)
# ══════════════════════════════════════════════════════════════════
def formulaire_nouveau_client():
    section("NOUVEAU CLIENT — Formulaire complet")

    # Date naissance
    print("\n  [1/8] Date de naissance (JJ/MM/AAAA)")
    while True:
        try:
            d = input("  Date : ").strip()
            date_naiss = datetime.strptime(d, "%d/%m/%Y").date()
            break
        except:
            print("  Format invalide — ex: 15/03/1985")

    # Genre
    print("\n  [2/8] Genre")
    print("  1. Masculin   2. Feminin")
    while True:
        g = input("  Choix (1/2) : ").strip()
        if g in ('1','2'):
            genre = 'M' if g == '1' else 'F'
            break

    # Profession
    print("\n  [3/8] Profession")
    profs = {
        '1': ('Fonctionnaire','G33_Fonctionnaires','G35_Professions_specifiques','Groupe_3'),
        '2': ('Salarie prive','G34_Commercants','G35_Professions_specifiques','Groupe_1'),
        '3': ('Profession liberale','G34_Commercants','G35_Professions_specifiques','Groupe_2'),
        '4': ('Commercant/Artisan','G34_Commercants','G36_Inactifs_Artisans','Groupe_1'),
        '5': ('Retraite','G33_Retraites','G35_Professions_specifiques','Groupe_3'),
        '6': ('Sans emploi','G34_Commercants','G36_Inactifs_Artisans','Groupe_1'),
    }
    for k, v in profs.items():
        print(f"  {k}. {v[0]}")
    while True:
        p = input("  Choix (1-6) : ").strip()
        if p in profs:
            prof_label, csp_abb, prof_immo, prof_conso = profs[p]
            break

    # Date embauche
    print("\n  [4/8] Date début emploi (JJ/MM/AAAA)")
    if p == '6':
        date_embauche = date.today()
        print("  Non applicable — sans emploi")
    else:
        while True:
            try:
                d = input("  Date : ").strip()
                date_embauche = datetime.strptime(d, "%d/%m/%Y").date()
                break
            except:
                print("  Format invalide")

    # Revenu
    print("\n  [5/8] Revenu mensuel net (MAD)")
    while True:
        try:
            revenu = float(input("  Montant : ").strip().replace(' ','').replace(',',''))
            if revenu <= 0:
                print("  Revenu invalide")
                continue
            break
        except:
            print("  Invalide")

    # Foyer
    print("\n  [6/8] Personnes dans le foyer (vous inclus)")
    while True:
        try:
            foyer = int(input("  Nombre : ").strip())
            if foyer < 1:
                print("  Minimum 1")
                continue
            break
        except:
            print("  Invalide")

    # Type crédit
    print("\n  [7/8] Type de crédit")
    print("  1. Immobilier (BARID SAKANE)   2. Consommation")
    while True:
        c = input("  Choix (1/2) : ").strip()
        if c in ('1','2'):
            type_credit = 'immobilier' if c == '1' else 'consommation'
            break

    # Montant + Durée
    print("\n  [8/8] Détails du crédit")
    lim = "100 000 – 2 000 000" if type_credit == 'immobilier' else "5 000 – 500 000"
    print(f"  Montant ({lim} MAD)")
    while True:
        try:
            montant = float(input("  Montant (MAD) : ").strip().replace(' ','').replace(',',''))
            mn, mx = (100_000,2_000_000) if type_credit == 'immobilier' else (5_000,500_000)
            if not (mn <= montant <= mx):
                warn(f"Hors limites")
                continue
            break
        except: print("  Invalide")

    lim_m = "60 – 300" if type_credit == 'immobilier' else "6 – 84"
    print(f"  Durée ({lim_m} mois)")
    while True:
        try:
            duree = int(input("  Durée (mois) : ").strip())
            mn_d,mx_d = (60,300) if type_credit == 'immobilier' else (6,84)
            if not (mn_d <= duree <= mx_d):
                warn("Hors limites")
                continue
            break
        except: print("  Invalide")

    # Calculs
    today = date.today()
    age   = (today - date_naiss).days / 365.25
    anc_emp  = (today - date_embauche).days / 365.25
    anc_banc = 0.0
    mensualite = montant / duree
    ted  = mensualite / revenu
    rav  = revenu - mensualite

    row = pd.Series({
        'age_ans':                  round(age,1),
        'revenu_mensuel_MAD':       revenu,
        'anciennete_emploi_ans':    round(anc_emp,1),
        'anciennete_bancaire_ans':  anc_banc,
        'CODE_GENDER':              genre,
        'csp_abb':                  csp_abb,
        'profession_groupe_immo':   prof_immo,
        'profession_groupe_conso':  prof_conso,
        'activite_groupe_conso':    prof_conso,
        'CNT_FAM_MEMBERS':          foyer,
        'CNT_CHILDREN':             max(0, foyer-1),
        'EXT_SOURCE_MEAN':          0.50,
        'SKIP_SCORE_1':             0.50,
        'SKIP_SCORE_2':             0.50,
        'flag_ext1_disponible':     0,
        'AMT_CREDIT':               montant,
        'AMT_ANNUITY':              mensualite,
        'AMT_GOODS_PRICE':          montant,

        'ID_CLIENT':                'NOUVEAU',
    })

    return row, type_credit, montant, duree, mensualite


# ══════════════════════════════════════════════════════════════════
# CONSTRUCTION VECTEUR CLIENT POUR ML
# ══════════════════════════════════════════════════════════════════
def construire_vecteur_ml(row, type_credit, montant, duree,
                          mensualite, res):
    revenu   = float(row.get('revenu_mensuel_MAD', 5000))
    age      = float(row.get('age_ans', 35))
    anc_emp  = float(row.get('anciennete_emploi_ans', 0))
    anc_banc = float(row.get('anciennete_bancaire_ans', 0))

    ted        = mensualite / revenu if revenu > 0 else 1.0
    rav        = revenu - mensualite
    age_fin    = age + duree / 12
    foyer      = int(row.get('CNT_FAM_MEMBERS', 2))

    client = {
        'age_ans':                 age,
        'revenu_mensuel_MAD':      revenu,
        'anciennete_emploi_ans':   anc_emp,
        'anciennete_bancaire_ans': anc_banc,
        'CODE_GENDER':             str(row.get('CODE_GENDER','M')),
        'csp_abb':                 str(row.get('csp_abb','G34')),
        'profession_groupe_immo':  str(row.get('profession_groupe_immo','G35')),
        'profession_groupe_conso': str(row.get('profession_groupe_conso','Groupe_1')),
        'activite_groupe_conso':   str(row.get('activite_groupe_conso','Groupe_1')),
        'CNT_FAM_MEMBERS':         foyer,
        'CNT_CHILDREN':            max(0, foyer - 1),
        'AMT_CREDIT':              montant,
        'AMT_ANNUITY':             mensualite,
        'AMT_GOODS_PRICE':         montant,
        'EXT_SOURCE_MEAN':         float(row.get('EXT_SOURCE_MEAN', 0.5)),
        'SKIP_SCORE_1':            float(row.get('SKIP_SCORE_1', 0.5)),
        'SKIP_SCORE_2':            float(row.get('SKIP_SCORE_2', 0.5)),
        'flag_ext1_disponible':    int(row.get('flag_ext1_disponible', 0)),
        'duree_credit_mois':       duree,
        'taux_endettement':        round(ted, 4),
        'reste_a_vivre':           round(rav, 2),
        'charge_familiale':        round(foyer / revenu, 6) if revenu > 0 else 0,
        'ratio_credit_revenu':     round(montant / (revenu * 12), 4) if revenu > 0 else 99,
        'stabilite_profil':        min(anc_emp / 5, 1.0),
        'revenu_stable':           1 if 'G33' in str(row.get('csp_abb','')) else 0,
        'fidelite_vs_engagement':  anc_banc / (duree/12) if duree > 0 else 0,
        'age_fin_credit':          round(age_fin, 1),
        'marge_age':               round(60 - age_fin, 1),
        'depasse_age_limite':      1 if age_fin > 60 else 0,
        'flag_no_job':             1 if anc_emp < 0.1 else 0,
        'flag_instable':           1 if anc_emp < 1 else 0,
        'flag_surendette':         1 if ted > 0.40 else 0,
        'flag_min_vital':          1 if rav < 1500 else 0,
        'flag_age_ok':             1 if 20 <= age <= 70 else 0,
        'cmc_3mois_proxy':         revenu * 3,
        'soldes_3mois_proxy':      revenu * 2,
        'charges_en_cours_MAD':    round(mensualite * 0.8, 2),
        'charge_totale_revenu':    round(ted * 1.1, 4),
        'type_credit':             type_credit,
        'montant_credit_mad':      montant,
        'mensualite_estimee':      round(mensualite, 2),
    }
    return client


# ══════════════════════════════════════════════════════════════════
# ELIGIBILITE ABB
# ══════════════════════════════════════════════════════════════════
def verifier_eligibilite(client):
    raisons = []
    age     = client.get('age_ans', 0)
    age_fin = client.get('age_fin_credit', 0)
    ted     = client.get('taux_endettement', 0)
    rav     = client.get('reste_a_vivre', 0)
    anc_emp = client.get('anciennete_emploi_ans', 0)

    if age < 20 or age > 70:
        raisons.append(f"R1 — Age {age:.0f} ans hors limite (20-70 ans)")
    if age_fin > 60:
        raisons.append(f"R1b — Age fin credit {age_fin:.1f} ans > 60 ans limite ABB")
    if ted > 0.40:
        raisons.append(f"R2 — Taux endettement {ted:.1%} > 40% (BAM)")
    if rav < 1500:
        raisons.append(f"R3 — Reste a vivre {rav:,.0f} MAD < 1 500 MAD")
    if client.get('flag_no_job',0) == 1:
        raisons.append("R4 — Sans emploi")
    if anc_emp < 1 and client.get('flag_no_job',0) == 0:
        raisons.append(f"R5 — Anciennete emploi {anc_emp:.1f} an < 1 an")

    return len(raisons) == 0, raisons


# ══════════════════════════════════════════════════════════════════
# SUGGESTIONS RECALIBRAGE
# ══════════════════════════════════════════════════════════════════
def suggerer_recalibrage(client, raisons):
    age    = client.get('age_ans', 0)
    revenu = client.get('revenu_mensuel_MAD', 0)
    montant= client.get('montant_credit_mad', 0)
    duree  = client.get('duree_credit_mois', 0)

    print(f"\n  {'─'*50}")
    print(f"  SUGGESTIONS DE RECALIBRAGE")
    print(f"  {'─'*50}")

    for r in raisons:
        if 'R1b' in r:
            duree_max = int((60 - age) * 12)
            if duree_max > 0:
                mens_max   = min(revenu * 0.40, revenu - 1500)
                montant_max= mens_max * duree_max
                print(f"\n  Regle R1b — Age fin credit :")
                print(f"    Option A : Reduire la duree")
                print(f"              Duree max : {duree_max} mois")
                mens_new = montant / duree_max
                ted_new  = mens_new / revenu
                faisable = ted_new <= 0.40 and (revenu - mens_new) >= 1500
                print(f"              Mensualite : {mens_new:,.0f} MAD | "
                      f"Taux : {ted_new:.1%} "
                      f"| {'[OK]' if faisable else '[KO] depasse 40%'}")
                print(f"    Option B : Reduire le montant")
                print(f"              Montant max : {montant_max:,.0f} MAD "
                      f"(sur {duree_max} mois)")

        if 'R2' in r:
            mens_max   = revenu * 0.40
            montant_max= mens_max * duree
            print(f"\n  Regle R2 — Taux endettement :")
            print(f"    Montant max (duree {duree} mois) : {montant_max:,.0f} MAD")
            print(f"    Mensualite cible : {mens_max:,.0f} MAD | Taux : 40.0%")

        if 'R3' in r:
            deficit   = 1500 - client.get('reste_a_vivre', 0)
            mens_cible= client.get('mensualite_estimee', 0) - deficit
            mont_cible= mens_cible * duree
            print(f"\n  Regle R3 — Reste a vivre :")
            print(f"    Reduire la mensualite de {deficit:,.0f} MAD")
            print(f"    Montant ajuste : {mont_cible:,.0f} MAD")

        if 'R5' in r:
            anc   = client.get('anciennete_emploi_ans', 0)
            mois_m= int((1 - anc) * 12)
            print(f"\n  Regle R5 — Anciennete emploi :")
            print(f"    Presenter le dossier dans {mois_m} mois")
    print(f"\n  {'─'*50}")


# ══════════════════════════════════════════════════════════════════
# SCORING ABB
# ══════════════════════════════════════════════════════════════════
GRILLE_IMMO  = [
    (0.062362,"BB-",1.22,1.27),(0.079833,"BB-",1.54,1.60),
    (0.13106,"B+",2.20,2.29),(0.23279,"B+",3.36,3.49),
    (0.26146,"B",4.92,5.11),(0.28058,"B",5.41,5.62),
    (0.33253,"B-",7.00,7.27),(0.37398,"B-",8.34,8.65),
    (0.45434,"B-",8.84,9.17),(1.0,"CCC+",11.13,11.53),
]
GRILLE_CONSO = [
    (0.0050656,"BBB",0.20,0.22),(0.014124,"BBB-",0.34,0.38),
    (0.047079,"BB+",0.52,0.57),(0.051275,"BB",0.75,0.83),
    (0.0819,"BB-",1.40,1.54),(0.1158,"B+",2.37,2.62),
    (0.15553,"B+",3.44,3.80),(0.20965,"B",4.33,4.78),
    (0.24333,"B",5.72,6.30),(1.0,"B-",7.74,8.50),
]

def _I01(d): return 0.0 if not d or d<=65 else min((d-65)*0.001513536, 0.628117339)
def _I02(r): return 0.0 if not r or r<=47500 else max((r-47500)*(-0.000014101),-0.345481636)
def _I03(a):
    if a is None: return -0.827747391
    a=float(a); return -0.827747391 if a<0 else 0.0 if a==0 else max(a*(-0.062503374),-1.125060739)
def _I04(a):
    if a is None: return -0.016536565
    a=float(a); return 0.0 if a<=9 else max((a-9)*(-0.004230284),-0.042302841)
def _I05(c):
    if c is None: return -0.700851023
    c=float(c); return 0.0 if c<=0 else max(c*(-0.000043261),-0.919682306)
def _I06(g): return 0.0 if str(g).upper() in ['F','FEMININ','0'] else 0.31712593
def _I07(csp): return 0.0 if 'G33' in str(csp).upper() else 1.468552441
def _I08(p): return 0.0 if 'G35' in str(p).upper() else 0.217633685
def _C01(a): return 0.401318443 if a and '1' in str(a) else 0.0
def _C02(p): return -1.030454565 if p and '3' in str(p) else 0.0
def _C03(): return 1.243753855
def _C04(a):
    if a is None: return 0.0
    a=float(a); return 0.0 if a<=2 else max((a-2)*(-0.075293846),-0.301175384)
def _C05(a):
    if a is None: return -0.193770121
    a=float(a); return 0.0 if a<=1 else max((a-1)*(-0.048791038),-1.03534582)
def _C06(d): return 0.0 if not d or d<=6 else min((d-6)*0.019810477,1.06976577)
def _C07(r): return 0.0 if not r or r<=0 else max(float(r)*(-0.000243862),-1.346364629)
def _C08(c):
    if c is None: return -0.065878696
    c=float(c); return 0.0 if c<=9600 else max((c-9600)*(-0.000037507),-0.258049996)
def _C09(s):
    if s is None: return -0.056836459
    s=float(s); return 0.0 if s<=85 else max((s-85)*(-0.000049659),-0.844449424)

def scorer_abb(client, type_credit):
    rev = client.get('revenu_mensuel_MAD', 0)
    ab  = client.get('anciennete_bancaire_ans', None)
    ae  = client.get('anciennete_emploi_ans', None)
    d   = client.get('duree_credit_mois', 0)
    cmc = rev * 3
    sol = rev * 2

    if type_credit == 'immobilier':
        score = (-1.735932972 + _I01(d) + _I02(rev*12) + _I03(ab)
                 + _I04(ae) + _I05(cmc) + _I06(client.get('CODE_GENDER','M'))
                 + _I07(client.get('csp_abb','G34'))
                 + _I08(client.get('profession_groupe_immo','G35')))
        grille = GRILLE_IMMO
    else:
        score = (-2.28528801 + _C01(client.get('activite_groupe_conso'))
                 + _C02(client.get('profession_groupe_conso'))
                 + _C03() + _C04(ae) + _C05(ab) + _C06(d)
                 + _C07(rev) + _C08(cmc) + _C09(sol))
        grille = GRILLE_CONSO

    notf = 1 / (1 + math.exp(-score))
    for s, note, pp, pt in grille:
        if notf <= s:
            return {'score':round(score,4),'notation':round(notf,4),
                    'note':note,'pd_pit':pp,'pd_ttc':pt}
    last = grille[-1]
    return {'score':round(score,4),'notation':round(notf,4),
            'note':last[1],'pd_pit':last[2],'pd_ttc':last[3]}


# ══════════════════════════════════════════════════════════════════
# SHAP INDIVIDUEL
# ══════════════════════════════════════════════════════════════════
def afficher_shap_individuel(client, res):
    """Affiche les top 5 features SHAP pour ce client."""
    section("ANALYSE SHAP — Explicabilite de la decision")

    if res.get('shap_df') is None:
        warn("SHAP values non disponibles (lancez 09_shap.py)")
        return

    shap_df  = res['shap_df']
    feat_cols= [c for c in shap_df.columns
                if c not in ('proba_ml','target','decision')]

    # Trouver le client le plus proche par proba_ml
    proba_ref = client.get('_proba_ml', 0.5)
    diffs     = (shap_df['proba_ml'] - proba_ref).abs()
    idx_proche= diffs.idxmin()
    row_shap  = shap_df.iloc[idx_proche][feat_cols]

    top_idx   = row_shap.abs().nlargest(7)

    print(f"\n  Les 7 variables qui ont le plus influence la decision :\n")
    print(f"  {'Variable':<35} {'Contribution':>12}  Impact")
    print(f"  {'─'*58}")

    for feat, val in top_idx.items():
        shap_v = float(row_shap[feat])
        barre  = '▲ RISQUE+' if shap_v > 0 else '▼ RISQUE-'
        n_bar  = min(int(abs(shap_v) * 30), 12)
        bar    = ('█' * n_bar).ljust(12)
        print(f"  {feat:<35} {shap_v:>+12.4f}  {barre}")

    print(f"\n  Interpretation :")
    print(f"  [▲ RISQUE+] = cette variable augmente la probabilite de defaut")
    print(f"  [▼ RISQUE-] = cette variable reduit la probabilite de defaut")


# ══════════════════════════════════════════════════════════════════
# PIPELINE PRINCIPAL
# ══════════════════════════════════════════════════════════════════
def pipeline_principal(res, client, row, type_credit, montant,
                        duree, mensualite, id_client):
    revenu = float(row.get('revenu_mensuel_MAD', 5000))

    # ── RECAPITULATIF ──────────────────────────────────────────────
    titre("RECAPITULATIF DU DOSSIER")
    print(f"  Client          : {id_client}")
    print(f"  Type credit     : {type_credit.upper()}")
    print(f"  Montant         : {montant:,.0f} MAD")
    print(f"  Duree           : {duree} mois ({duree//12}a {duree%12}m)")
    print(f"  Mensualite est. : {mensualite:,.0f} MAD")
    print(f"  Age             : {float(row.get('age_ans',0)):.0f} ans")
    print(f"  Revenu mensuel  : {revenu:,.0f} MAD")
    print(f"  Anc. emploi     : {float(row.get('anciennete_emploi_ans',0)):.1f} ans")
    print(f"  Anc. bancaire   : {float(row.get('anciennete_bancaire_ans',0)):.1f} ans")
    print(f"  CSP             : {row.get('csp_abb','N/A')}")
    print(f"  Taux endettement: {mensualite/revenu:.1%}")
    print(f"  Reste a vivre   : {revenu-mensualite:,.0f} MAD")
    print(f"  Age fin credit  : {float(row.get('age_ans',0))+duree/12:.1f} ans")

    input("\n  Appuyez sur ENTREE pour lancer l'analyse...")

    # ── [1/4] ELIGIBILITE ─────────────────────────────────────────
    section("[1/4] Verification eligibilite ABB")
    eligible, raisons = verifier_eligibilite(client)

    if not eligible:
        print(f"\n  DOSSIER REFUSE — Client non eligible")
        for r in raisons:
            err(r)
        suggerer_recalibrage(client, raisons)
        return 'REFUSE_ELIG'

    ok("Eligible — 5 regles ABB respectees")

    # Alertes borderline
    ted     = client['taux_endettement']
    rav     = client['reste_a_vivre']
    age_fin = client['age_fin_credit']
    if 0.35 < ted <= 0.40:
        warn(f"Taux endettement {ted:.1%} — proche du plafond 40%")
    if 1500 <= rav < 2000:
        warn(f"Reste a vivre {rav:,.0f} MAD — marge faible")
    if 57 < age_fin <= 60:
        warn(f"Age fin credit {age_fin:.1f} ans — proche limite 60 ans")

    # ── [2/4] MODELE ML ──────────────────────────────────────────
    section("[2/4] Scoring ML — LightGBM")
    proba_ml    = 0.50
    decision_ml = 'INCONNU'
    seuil_ml    = res.get('seuil', 0.55)

    if res.get('model') is not None:
        try:
            cols_ref  = pd.read_csv('data/X_test.csv', nrows=0).columns.tolist()
            encoders  = res.get('encoders', {})
            vec = {}
            for col in cols_ref:
                val = client.get(col, 0)
                if col in encoders:
                    le      = encoders[col]
                    val_str = str(val)
                    vec[col]= int(le.transform([val_str])[0]) \
                              if val_str in le.classes_ else 0
                else:
                    try:    vec[col] = float(val) if val is not None else 0.0
                    except: vec[col] = 0.0

            X_client = pd.DataFrame([vec])
            proba_ml = float(res['model'].predict_proba(X_client)[0, 1])
            decision_ml = 'DEFAUT' if proba_ml >= seuil_ml else 'BON PAYEUR'

            marge  = abs(proba_ml - seuil_ml)
            statut = ('BORDERLINE' if marge < 0.05
                      else 'SOLIDE' if proba_ml < seuil_ml
                      else 'RISQUE CONFIRME')

            print(f"  Probabilite defaut : {proba_ml:.1%}")
            print(f"  Seuil              : {seuil_ml}")
            print(f"  Decision ML        : {decision_ml}  [{statut} — marge {marge:.1%}]")
            client['_proba_ml'] = proba_ml

        except Exception as e:
            warn(f"Erreur ML : {e} — proba par defaut 50%")
    else:
        warn("Modele ML non disponible — proba par defaut 50%")

    # ── [3/4] SCORING ABB ────────────────────────────────────────
    section("[3/4] Notation ABB officielle")
    res_abb = scorer_abb(client, type_credit)

    print(f"  Score brut     : {res_abb['score']}")
    print(f"  Notation       : {res_abb['notation']:.4f}")
    print(f"  Note ABB       : {res_abb['note']}")
    print(f"  PD-PIT         : {res_abb['pd_pit']}%")
    print(f"  PD-TTC         : {res_abb['pd_ttc']}%")

    # ── SHAP INDIVIDUEL ───────────────────────────────────────────
    afficher_shap_individuel(client, res)

    # ── [4/4] DECISION HYBRIDE ────────────────────────────────────
    section("[4/4] Decision hybride ML + ABB")

    notes_risque = ['CCC+','B-','B']
    abb_risque   = res_abb['note'] in notes_risque
    ml_refuse    = decision_ml == 'DEFAUT'

    if not ml_refuse and not abb_risque:
        decision = 'ACCORD'
        detail   = 'ML et ABB en accord — profil favorable'
    elif ml_refuse and abb_risque:
        decision = 'REFUSE'
        detail   = 'ML et ABB en accord — risque eleve confirme'
    elif ml_refuse and not abb_risque:
        decision = 'REFUSE'
        detail   = 'ML detecte un risque — ABB acceptable — prudence'
    else:
        decision = 'ALERTE'
        detail   = 'ABB signale un risque — ML OK — verification requise'

    # ── AFFICHAGE FINAL ───────────────────────────────────────────
    ligne('═')
    icons = {'ACCORD':'[OK]', 'REFUSE':'[!!]', 'ALERTE':'[>>]'}
    print(f"  DECISION FINALE : {icons.get(decision,'')}  {decision}")
    ligne('═')
    print(f"\n  Client          : {id_client}")
    print(f"  Type credit     : {type_credit.upper()}")
    print(f"  Montant         : {montant:,.0f} MAD | Duree : {duree} mois")
    print(f"  Mensualite      : {mensualite:,.0f} MAD")
    print(f"  Taux endettement: {ted:.1%} | Reste a vivre : {rav:,.0f} MAD")
    print(f"\n  Scoring ML      : {proba_ml:.1%}  (seuil {seuil_ml})")
    print(f"  Decision ML     : {decision_ml}")
    print(f"  Note ABB        : {res_abb['note']}")
    print(f"  PD-PIT          : {res_abb['pd_pit']}%")
    print(f"\n  Justification   : {detail}")

    if decision == 'ACCORD':
        print(f"\n  Documents a apporter en agence pour signer :")
        docs = (['CIN original','3 derniers bulletins de salaire',
                 'Attestation de travail','Relevés de compte (3 mois)',
                 'Compromis de vente ou titre foncier',
                 'Justificatif de domicile']
                if type_credit == 'immobilier'
                else ['CIN original','3 derniers bulletins de salaire',
                      'Attestation de travail','Relevés de compte (3 mois)',
                      'Justificatif de domicile'])
        for d in docs:
            print(f"    - {d}")

    if decision == 'REFUSE':
        suggerer_recalibrage(client, [detail])

    ligne('═')
    return decision


# ══════════════════════════════════════════════════════════════════
# POINT D'ENTREE
# ══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    titre("AL BARID BANK — SCORING CREDIT INTELLIGENT")
    print("  PFE Master Data Science & IA 2025/2026")
    info("Pipeline complet : ML + ABB + SHAP + Decision hybride")

    # Chargement
    section("Chargement des ressources...")
    res = charger_ressources()
    ligne()

    # Accueil
    print("\n  Bienvenue. Vous etes :")
    print("  1. Deja client Al Barid Bank")
    print("  2. Nouveau client")
    while True:
        choix = input("\n  Votre choix (1 ou 2) : ").strip()
        if choix in ('1','2'): break
        print("  Entrez 1 ou 2")

    if choix == '1':
        # ── Client existant ───────────────────────────────────────
        if res['base'] is None:
            err("Base clients non disponible")
            sys.exit(1)

        titre("IDENTIFICATION CLIENT")
        row = identifier_client(res['base'])
        if row is None:
            print("\n  Fin — aucun client identifie.")
            sys.exit(0)

        id_client = str(row.get('ID_CLIENT',''))
        
        print(f"\n  Bonjour, client {row.get('ID_CLIENT','')} !")

        section("Informations recuperees automatiquement")
        for col, lbl in [
            ('age_ans','Age'),
            ('revenu_mensuel_MAD','Revenu mensuel'),
            ('anciennete_bancaire_ans','Anc. bancaire'),
            ('anciennete_emploi_ans','Anc. emploi'),
            ('csp_abb','CSP'),
        ]:
            if col in row.index:
                v = row[col]
                if col == 'revenu_mensuel_MAD':
                    print(f"  {lbl:<22} : {float(v):,.0f} MAD")
                elif col in ('age_ans','anciennete_bancaire_ans','anciennete_emploi_ans'):
                    print(f"  {lbl:<22} : {float(v):.1f} ans")
                else:
                    print(f"  {lbl:<22} : {v}")

        type_credit, montant, duree, mensualite = poser_3_questions(row)

    else:
        # ── Nouveau client ────────────────────────────────────────
        row, type_credit, montant, duree, mensualite = formulaire_nouveau_client()
        id_client = "NOUVEAU"

    # Construction vecteur ML
    client = construire_vecteur_ml(row, type_credit, montant,
                                    duree, mensualite, res)

    # Pipeline complet
    decision = pipeline_principal(res, client, row, type_credit,
                                   montant, duree, mensualite,
                                   id_client)

    print(f"\n  Analyse terminee. Decision : {decision}")
    print(f"  {'═'*W}\n")