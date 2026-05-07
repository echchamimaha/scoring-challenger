"""
formulaire_client.py — FORMULAIRE CLIENT ABB + PIPELINE COMPLET
PFE Master Data Science & IA — Al Barid Bank 2025/2026

2 parcours :
  1. Client existant  → entre son ID → donnees recuperees automatiquement
  2. Nouveau client   → remplit 8 champs → calculs automatiques

Pipeline complet :
  Formulaire → Eligibilite → Recalibrage → ML (lgbm_cw) → ABB → Decision hybride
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
    try:
        df = pd.read_csv('data/X_test.csv')
        y  = pd.read_csv('data/y_test.csv').squeeze()
        df['TARGET'] = y.values
        df['ID_CLIENT'] = ['ABB' + str(100000 + i) for i in range(len(df))]
        return df
    except FileNotFoundError:
        return None


# ══════════════════════════════════════════════════════════════════
# MAPPINGS
# ══════════════════════════════════════════════════════════════════
def deduire_csp(profession):
    if any(p.lower() in profession.lower() for p in
           ["fonctionnaire","etat","militaire","public",
            "retraite","bancaire","collectivite"]):
        return 'G33'
    return 'G34'

def deduire_groupe_immo(profession):
    g36 = ["commercant","artisan","agriculteur","taxi",
           "foyer","sans emploi","ouvrier independant"]
    return 'G36' if any(k in profession.lower() for k in g36) else 'G35'

def deduire_groupe_conso(profession):
    g3 = ["fonctionnaire","etat","retraite","public",
          "ministere","commune","collectivite"]
    return 'Groupe 3' if any(k in profession.lower() for k in g3) else 'Groupe 1'

def deduire_activite(secteur):
    g3 = ["education","sante","administration","banque",
          "enseignement","securite","culture"]
    g2 = ["finance","immobilier","agriculture","assurance","pharmacie"]
    if any(k in secteur.lower() for k in g3): return 'Groupe 3'
    elif any(k in secteur.lower() for k in g2): return 'Groupe 2'
    return 'Groupe 1'


# ══════════════════════════════════════════════════════════════════
# CALCUL VARIABLES AUTOMATIQUES
# ══════════════════════════════════════════════════════════════════
def calculer_variables_auto(champs):
    today = date.today()
    age = (today - champs['date_naissance']).days / 365.25
    anciennete_emploi = (today - champs['date_embauche']).days / 365.25
    anciennete_bancaire = champs.get('anciennete_bancaire', 0)
    revenu   = champs['revenu_mensuel_mad']
    montant  = champs['montant_credit_mad']
    duree    = champs['duree_credit_mois']
    mensualite       = montant / duree if duree > 0 else 0
    taux_endettement = mensualite / revenu if revenu > 0 else 1.0
    reste_a_vivre    = revenu - mensualite
    nb_personnes     = champs['nb_personnes_charge']
    charge_familiale = nb_personnes / revenu if revenu > 0 else 0
    ratio_credit_revenu = montant / (revenu * 12) if revenu > 0 else 99
    flag_no_job      = 1 if anciennete_emploi < 0.1 else 0
    flag_instable    = 1 if anciennete_emploi < 1 else 0
    flag_surendette  = 1 if taux_endettement > 0.40 else 0
    flag_min_vital   = 1 if reste_a_vivre < 1500 else 0
    flag_age_ok      = 1 if 20 <= age <= 70 else 0
    age_fin_credit   = age + duree / 12
    depasse_age_limite = 1 if age_fin_credit > 60 else 0
    marge_age        = 60 - age_fin_credit
    stabilite_profil = min(anciennete_emploi / 5, 1.0)
    revenu_stable    = 1 if champs['csp_abb'] == 'G33' else 0
    fidelite_vs_engagement = anciennete_bancaire / (duree/12) if duree > 0 else 0

    return {
        'duree_credit_mois':       duree,
        'revenu_mensuel_MAD':      revenu,
        'CODE_GENDER':             champs['genre'],
        'csp_abb':                 champs['csp_abb'],
        'profession_groupe_immo':  champs['profession_groupe_immo'],
        'profession_groupe_conso': champs['profession_groupe_conso'],
        'activite_groupe_conso':   champs['activite_groupe_conso'],
        'age_ans':                 round(age, 1),
        'anciennete_emploi_ans':   round(anciennete_emploi, 1),
        'anciennete_bancaire_ans': round(anciennete_bancaire, 1),
        'CNT_FAM_MEMBERS':         nb_personnes,
        'CNT_CHILDREN':            max(0, nb_personnes - 1),
        'AMT_CREDIT':              montant,
        'AMT_ANNUITY':             mensualite,
        'AMT_GOODS_PRICE':         montant,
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
        'flag_no_job':             flag_no_job,
        'flag_instable':           flag_instable,
        'flag_surendette':         flag_surendette,
        'flag_min_vital':          flag_min_vital,
        'flag_age_ok':             flag_age_ok,
        'cmc_3mois_proxy':         round(revenu * 3, 2),
        'soldes_3mois_proxy':      round(revenu * 2, 2),
        'EXT_SOURCE_MEAN':         0.50,
        'type_credit':             champs['type_credit'],
        'montant_credit_mad':      montant,
        'mensualite_estimee':      round(mensualite, 2),
        'charges_en_cours_MAD':    round(mensualite * 0.8, 2),
        'charge_totale_revenu':    round(taux_endettement * 1.1, 4),
        'SKIP_SCORE_1':            0.5,
        'SKIP_SCORE_2':            0.5,
        'flag_ext1_disponible':    0,
    }


# ══════════════════════════════════════════════════════════════════
# ELIGIBILITE — 5 REGLES ABB + age fin credit
# ══════════════════════════════════════════════════════════════════
def verifier_eligibilite(client):
    raisons = []

    # R1 — Age client
    age = client.get('age_ans', 0)
    if age < 20 or age > 70:
        raisons.append(f"R1 — Age {age:.0f} ans hors limite (20-70 ans)")

    # R1b — Age fin credit
    age_fin = client.get('age_fin_credit', 0)
    if age_fin > 60:
        raisons.append(
            f"R1b — Age fin credit {age_fin:.0f} ans > limite ABB 60 ans "
            f"(reduire duree ou montant)")

    # R2 — Taux endettement
    ted = client.get('taux_endettement', 0)
    if ted > 0.40:
        raisons.append(f"R2 — Taux endettement {ted:.1%} > 40% reglementaire BAM")

    # R3 — Reste a vivre
    rav = client.get('reste_a_vivre', 0)
    if rav < 1500:
        raisons.append(f"R3 — Reste a vivre {rav:,.0f} MAD < 1 500 MAD minimum")

    # R4 — Sans emploi + instable
    if client.get('flag_no_job', 0) == 1 and client.get('flag_instable', 0) == 1:
        raisons.append("R4 — Sans emploi et situation professionnelle instable")

    # R5 — Anciennete emploi
    anc = client.get('anciennete_emploi_ans', 0)
    if anc < 1 and client.get('flag_no_job', 0) == 0:
        raisons.append(
            f"R5 — Anciennete emploi {anc:.1f} an < 1 an minimum")

    return len(raisons) == 0, raisons


# ══════════════════════════════════════════════════════════════════
# ALERTES BORDERLINE — seuils proches (<5%)
# ══════════════════════════════════════════════════════════════════
def detecter_alertes_borderline(client):
    """
    Detecte les variables proches d'un seuil critique.
    Retourne une liste d'alertes avec marge et conseil.
    """
    alertes = []

    # Taux endettement : seuil 40%, alerte si entre 35% et 40%
    ted = client.get('taux_endettement', 0)
    if 0.35 < ted <= 0.40:
        marge_mad = (0.40 - ted) * client.get('revenu_mensuel_MAD', 0)
        alertes.append(
            f"⚠️  Taux endettement {ted:.1%} — proche du plafond 40% "
            f"(marge : {marge_mad:,.0f} MAD/mois)")

    # Reste a vivre : seuil 1500 MAD, alerte si entre 1500 et 2000
    rav = client.get('reste_a_vivre', 0)
    if 1500 <= rav < 2000:
        alertes.append(
            f"⚠️  Reste a vivre {rav:,.0f} MAD — marge faible (seuil : 1 500 MAD)")

    # Age fin credit : seuil 60 ans, alerte si entre 57 et 60
    age_fin = client.get('age_fin_credit', 0)
    if 57 < age_fin <= 60:
        mois_restants = (60 - age_fin) * 12
        alertes.append(
            f"⚠️  Age fin credit {age_fin:.1f} ans — marge {mois_restants:.0f} mois "
            f"avant limite ABB 60 ans")

    # Anciennete emploi : seuil 1 an, alerte si entre 1 et 2 ans
    anc_emp = client.get('anciennete_emploi_ans', 0)
    if 1.0 <= anc_emp < 2.0:
        alertes.append(
            f"⚠️  Anciennete emploi {anc_emp:.1f} an — profil recemment stabilise")

    return alertes


# ══════════════════════════════════════════════════════════════════
# SUGGESTIONS DE RECALIBRAGE — recalcul automatique
# ══════════════════════════════════════════════════════════════════
def suggerer_recalibrage(client, raisons):
    """
    Analyse les raisons de refus et propose des alternatives chiffrees.
    Retourne un dict avec les suggestions par regle.
    """
    suggestions = []
    age     = client.get('age_ans', 0)
    revenu  = client.get('revenu_mensuel_MAD', 0)
    montant = client.get('montant_credit_mad', 0)
    duree   = client.get('duree_credit_mois', 0)

    for raison in raisons:

        # ── R1b : age fin credit > 60 ──────────────────────────
        if 'R1b' in raison:
            # Duree maximale autorisee
            duree_max = int((60 - age) * 12)
            if duree_max > 0:
                mensualite_new = montant / duree_max
                ted_new = mensualite_new / revenu if revenu > 0 else 1.0
                suggestions.append({
                    'regle': 'R1b — Age fin credit',
                    'probleme': f"Duree actuelle {duree} mois → age fin credit {age + duree/12:.1f} ans",
                    'option_1': {
                        'titre': 'Reduire la duree',
                        'detail': f"Duree max : {duree_max} mois ({duree_max//12} ans {duree_max%12} mois)",
                        'impact': f"Mensualite : {mensualite_new:,.0f} MAD  |  Taux endettement : {ted_new:.1%}",
                        'faisable': ted_new <= 0.40 and (revenu - mensualite_new) >= 1500,
                    },
                    'option_2': {
                        'titre': 'Reduire le montant',
                        'detail': None,
                        'faisable': False,
                        '_calcul': (duree, age, revenu),
                    },
                })

                # Montant max pour garder la duree originale ET respecter les 2 regles
                # => Mensualite max = min(revenu*0.40, revenu-1500)
                mensualite_max = min(revenu * 0.40, revenu - 1500)
                # Mais on doit aussi respecter l'age fin credit avec la duree demandee
                # Si duree > duree_max, on ne peut pas garder la duree → on propose duree_max
                montant_max_duree_max = mensualite_max * duree_max
                if montant_max_duree_max > 0:
                    suggestions[-1]['option_2']['detail'] = (
                        f"Montant max (duree {duree_max} mois) : {montant_max_duree_max:,.0f} MAD")
                    suggestions[-1]['option_2']['impact'] = (
                        f"Mensualite : {mensualite_max:,.0f} MAD  |  Taux endettement : {min(0.40, mensualite_max/revenu):.1%}")
                    suggestions[-1]['option_2']['faisable'] = montant_max_duree_max > 0
            else:
                suggestions.append({
                    'regle': 'R1b — Age fin credit',
                    'probleme': f"Age {age:.0f} ans — aucune duree possible avant 60 ans",
                    'option_1': {
                        'titre': 'Dossier non viable',
                        'detail': "L'age du client ne permet pas de credit immobilier ABB",
                        'impact': '—',
                        'faisable': False,
                    },
                })

        # ── R2 : taux endettement > 40% ────────────────────────
        elif 'R2' in raison:
            ted    = client.get('taux_endettement', 0)
            # Mensualite max pour 40%
            mens_max = revenu * 0.40
            # Option A : reduire la mensualite → reduire le montant
            montant_max = mens_max * duree
            # Option B : allonger la duree (si age le permet)
            duree_etendu = int((60 - age) * 12)
            montant_duree_max = mens_max * duree_etendu if duree_etendu > duree else 0
            suggestions.append({
                'regle': 'R2 — Taux endettement',
                'probleme': f"Taux {ted:.1%} > 40% — mensualite {client.get('mensualite_estimee',0):,.0f} MAD",
                'option_1': {
                    'titre': 'Reduire le montant demande',
                    'detail': f"Montant max (duree {duree} mois) : {montant_max:,.0f} MAD",
                    'impact': f"Mensualite cible : {mens_max:,.0f} MAD  |  Taux : 40.0%",
                    'faisable': montant_max > 0,
                },
                'option_2': {
                    'titre': 'Allonger la duree',
                    'detail': f"Duree max possible : {duree_etendu} mois",
                    'impact': f"Montant max a cette duree : {montant_duree_max:,.0f} MAD",
                    'faisable': duree_etendu > duree and montant_duree_max >= montant,
                } if duree_etendu > duree else {
                    'titre': 'Allongement impossible',
                    'detail': "Age fin credit deja en limite",
                    'impact': '—', 'faisable': False,
                },
            })

        # ── R3 : reste a vivre < 1500 ──────────────────────────
        elif 'R3' in raison:
            rav = client.get('reste_a_vivre', 0)
            deficit = 1500 - rav
            # Mensualite a reduire de 'deficit' MAD
            montant_ajuste = (client.get('mensualite_estimee', 0) - deficit) * duree
            suggestions.append({
                'regle': 'R3 — Reste a vivre',
                'probleme': f"Reste a vivre {rav:,.0f} MAD < 1 500 MAD",
                'option_1': {
                    'titre': 'Reduire le montant de {:.0f} MAD/mois'.format(deficit),
                    'detail': f"Montant ajuste : {montant_ajuste:,.0f} MAD (duree inchangee)",
                    'impact': f"Reste a vivre cible : 1 500 MAD",
                    'faisable': montant_ajuste > 0,
                },
                'option_2': {
                    'titre': 'Augmenter les revenus declares',
                    'detail': f"Revenu minimum requis : {(client.get('mensualite_estimee',0) + 1500):,.0f} MAD",
                    'impact': "Sous reserve de justificatifs (2e emploi, loyers, pensions...)",
                    'faisable': True,
                },
            })

        # ── R5 : anciennete emploi < 1 an ──────────────────────
        elif 'R5' in raison:
            anc = client.get('anciennete_emploi_ans', 0)
            mois_manquants = int((1 - anc) * 12)
            suggestions.append({
                'regle': 'R5 — Anciennete emploi',
                'probleme': f"Anciennete {anc:.1f} an < 1 an minimum",
                'option_1': {
                    'titre': 'Presenter le dossier apres stabilisation',
                    'detail': f"Delai estimatif : {mois_manquants} mois",
                    'impact': "Profil eligible apres validation 1 an d'anciennete",
                    'faisable': True,
                },
            })

    return suggestions


# ══════════════════════════════════════════════════════════════════
# AFFICHAGE RECALIBRAGE
# ══════════════════════════════════════════════════════════════════
def afficher_recalibrage(suggestions):
    if not suggestions:
        return
    print(f"\n  {'─'*55}")
    print(f"  💡 SUGGESTIONS DE RECALIBRAGE DU DOSSIER")
    print(f"  {'─'*55}")
    for s in suggestions:
        print(f"\n  Regle : {s['regle']}")
        print(f"  Probleme : {s['probleme']}")
        for key in ['option_1', 'option_2']:
            if key not in s:
                continue
            opt = s[key]
            statut = "✅" if opt.get('faisable') else "❌"
            print(f"\n    {statut}  {opt['titre']}")
            if opt.get('detail'):
                print(f"       → {opt['detail']}")
            if opt.get('impact') and opt['impact'] != '—':
                print(f"       → {opt['impact']}")
    print(f"\n  {'─'*55}")
    print(f"  ℹ️  Ces simulations sont indicatives.")
    print(f"      Le dossier recalibre doit repasser en validation complete.")
    print(f"  {'─'*55}")


# ══════════════════════════════════════════════════════════════════
# SCORING ABB — FONCTIONS NOTATION
# ══════════════════════════════════════════════════════════════════
def notation_I01(d):
    if not d or d<=65: return 0.0
    elif d<=480: return (d-65)*0.001513536
    return 0.628117339

def notation_I02(r):
    if not r or r<=47500: return 0.0
    elif r<=72000: return (r-47500)*(-0.000014101)
    return -0.345481636

def notation_I03(a):
    if a is None: return -0.827747391
    a=float(a)
    if a<0: return -0.827747391
    elif a==0: return 0.0
    elif a<=18: return a*(-0.062503374)
    return -1.125060739

def notation_I04(a):
    if a is None: return -0.016536565
    a=float(a)
    if a<0 or a>100: return -0.016536565
    elif a<=9: return 0.0
    elif a<=19: return (a-9)*(-0.004230284)
    return -0.042302841

def notation_I05(c):
    if c is None: return -0.700851023
    c=float(c)
    if c<0: return -0.700851023
    elif c==0: return 0.0
    elif c<=21258.838: return c*(-0.000043261)
    return -0.919682306

def notation_I06(g):
    if g is None: return 0.31712593
    return 0.0 if str(g).upper() in ['F','FEMININ','0'] else 0.31712593

def notation_I07(csp):
    if csp is None: return 1.468552441
    return 0.0 if 'G33' in str(csp).upper() else 1.468552441

def notation_I08(prof):
    if prof is None: return 0.0
    return 0.0 if 'G35' in str(prof).upper() else 0.217633685

def notation_C01(act):
    if act is None: return 0.0
    return 0.401318443 if '1' in str(act) else 0.0

def notation_C02(prof):
    if prof is None: return 0.0
    return -1.030454565 if '3' in str(prof) else 0.0

def notation_C03(mode=None):
    return 0.0 if str(mode)=='30' else 1.243753855

def notation_C04(a):
    if a is None: return 0.0
    a=float(a)
    if a<=2: return 0.0
    elif a<=6: return (a-2)*(-0.075293846)
    return -0.301175384

def notation_C05(a):
    if a is None: return -0.193770121
    a=float(a)
    if a<0: return -0.193770121
    elif a<=1: return 0.0
    elif a<=22.22: return (a-1)*(-0.048791038)
    return -1.03534582

def notation_C06(d):
    if not d or d<=6: return 0.0
    elif d<=60: return (d-6)*0.019810477
    return 1.06976577

def notation_C07(r):
    if not r or r<=0: return 0.0
    r=float(r)
    if r<=5521: return r*(-0.000243862)
    return -1.346364629

def notation_C08(c):
    if c is None: return -0.065878696
    c=float(c)
    if c<=9600: return 0.0
    elif c<=16480: return (c-9600)*(-0.000037507)
    return -0.258049996

def notation_C09(s):
    if s is None: return -0.056836459
    s=float(s)
    if s<=85: return 0.0
    elif s<=17090: return (s-85)*(-0.000049659)
    return -0.844449424

GRILLE_IMMO = [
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

def scorer_abb(client, type_credit):
    rev      = client.get('revenu_mensuel_MAD', 0)
    anc_banc = client.get('anciennete_bancaire_ans', None)
    anc_emp  = client.get('anciennete_emploi_ans', None)
    duree    = client.get('duree_credit_mois', 0)
    cmc      = rev * 3
    soldes   = rev * 2

    if type_credit == 'immobilier':
        score = (-1.735932972
            + notation_I01(duree)
            + notation_I02(rev * 12)
            + notation_I03(anc_banc)
            + notation_I04(anc_emp)
            + notation_I05(cmc)
            + notation_I06(client.get('CODE_GENDER','M'))
            + notation_I07(client.get('csp_abb','G34'))
            + notation_I08(client.get('profession_groupe_immo','G35')))
        grille = GRILLE_IMMO
    else:
        score = (-2.28528801
            + notation_C01(client.get('activite_groupe_conso','Groupe 2'))
            + notation_C02(client.get('profession_groupe_conso','Groupe 1'))
            + notation_C03(None)
            + notation_C04(anc_emp)
            + notation_C05(anc_banc)
            + notation_C06(duree)
            + notation_C07(rev)
            + notation_C08(cmc)
            + notation_C09(soldes))
        grille = GRILLE_CONSO

    notf = 1 / (1 + math.exp(-score))
    for seuil, note, pd_pit, pd_ttc in grille:
        if notf <= seuil:
            return {'score':round(score,4),'notation':round(notf,4),
                    'note':note,'pd_pit':pd_pit,'pd_ttc':pd_ttc}
    last = grille[-1]
    return {'score':round(score,4),'notation':round(notf,4),
            'note':last[1],'pd_pit':last[2],'pd_ttc':last[3]}


# ══════════════════════════════════════════════════════════════════
# PIPELINE COMPLET
# ══════════════════════════════════════════════════════════════════
def pipeline_complet(client):
    print("\n" + "="*55)
    print("  ANALYSE DU DOSSIER EN COURS...")
    print("="*55)

    # ── ETAPE 1 : ELIGIBILITE ────────────────────────────────────
    print("\n  [1/4] Verification eligibilite ABB...")
    eligible, raisons = verifier_eligibilite(client)

    if not eligible:
        print(f"\n  {'='*55}")
        print(f"  ❌  DOSSIER REFUSE — Client non eligible")
        print(f"  {'='*55}")
        for r in raisons:
            print(f"    → {r}")
        print(f"  {'='*55}")

        # ── SUGGESTIONS DE RECALIBRAGE ───────────────────────────
        suggestions = suggerer_recalibrage(client, raisons)
        afficher_recalibrage(suggestions)

        return {'eligible': False, 'raisons': raisons, 'suggestions': suggestions}

    print(f"  ✅ Eligible — 5 regles ABB respectees")

    # ── ALERTES BORDERLINE (dossier eligible mais fragile) ───────
    alertes = detecter_alertes_borderline(client)
    if alertes:
        print(f"\n  ┌─ POINTS D'ATTENTION ──────────────────────────────")
        for a in alertes:
            print(f"  │  {a}")
        print(f"  └──────────────────────────────────────────────────")

    # ── ETAPE 2 : MODELE ML ──────────────────────────────────────
    print(f"\n  [2/4] Calcul probabilite de defaut ML (LightGBM class_weight)...")
    proba_ml    = 0.5
    decision_ml = 'INCONNU'
    seuil_ml    = 0.56

    try:
        lgbm_data = pickle.load(open('models/lgbm_cw.pkl', 'rb'))
        model_ml  = lgbm_data['model']
        seuil_ml  = lgbm_data['seuil']

        colonnes_ref = pd.read_csv('data/X_test.csv', nrows=0).columns.tolist()
        encoders = pickle.load(open('models/label_encoders.pkl', 'rb'))

        row = {}
        for col in colonnes_ref:
            val = client.get(col, 0)
            if col in encoders:
                le = encoders[col]
                val_str = str(val)
                if val_str in le.classes_:
                    row[col] = int(le.transform([val_str])[0])
                else:
                    row[col] = 0
            else:
                try:
                    row[col] = float(val) if val is not None else 0.0
                except:
                    row[col] = 0.0

        X_client = pd.DataFrame([row])
        proba_ml    = float(model_ml.predict_proba(X_client)[0, 1])
        decision_ml = 'DEFAUT' if proba_ml >= seuil_ml else 'BON PAYEUR'

        # Marge par rapport au seuil ML
        marge_ml = abs(proba_ml - seuil_ml)
        statut_ml = "BORDERLINE" if marge_ml < 0.05 else ("SOLIDE" if proba_ml < seuil_ml else "RISQUE CONFIRME")

        print(f"  Probabilite de defaut : {proba_ml:.1%}")
        print(f"  Seuil ML              : {seuil_ml}")
        print(f"  Decision ML           : {decision_ml}  [{statut_ml} — marge {marge_ml:.1%}]")

    except Exception as e:
        print(f"  ⚠️  Erreur ML : {e}")
        print(f"  Probabilite par defaut : 50.0% (modele non disponible)")
        marge_ml   = 0.06
        statut_ml  = "INCONNU"

    # ── ETAPE 3 : SCORING ABB ────────────────────────────────────
    print(f"\n  [3/4] Calcul scoring ABB officiel...")
    type_credit = client.get('type_credit', 'immobilier')
    res_abb = scorer_abb(client, type_credit)

    print(f"  Score brut    : {res_abb['score']}")
    print(f"  Notation      : {res_abb['notation']:.4f}")
    print(f"  Note ABB      : {res_abb['note']}")
    print(f"  PD-PIT        : {res_abb['pd_pit']}%")
    print(f"  PD-TTC        : {res_abb['pd_ttc']}%")

    # ── ETAPE 4 : DECISION HYBRIDE ───────────────────────────────
    print(f"\n  [4/4] Decision hybride ML + ABB...")

    notes_risque = ['CCC+', 'B-', 'B']
    abb_risque   = res_abb['note'] in notes_risque
    ml_refuse    = decision_ml == 'DEFAUT'

    if not ml_refuse and not abb_risque:
        decision = 'ACCORD'
        icone    = '✅'
        detail   = 'ML et ABB en accord — profil favorable'
    elif ml_refuse and abb_risque:
        decision = 'REFUSE'
        icone    = '❌'
        detail   = 'ML et ABB en accord — risque eleve confirme'
    elif ml_refuse and not abb_risque:
        decision = 'REFUSE'
        icone    = '❌'
        detail   = 'ML detecte un risque — ABB acceptable — prudence recommandee'
    else:
        decision = 'ALERTE'
        icone    = '⚠️'
        detail   = 'ABB signale un risque — ML acceptable — verifier le dossier'

    # ── AFFICHAGE FINAL ───────────────────────────────────────────
    print(f"\n  {'='*55}")
    print(f"  DECISION FINALE : {icone}  {decision}")
    print(f"  {'='*55}")
    print(f"\n  Resume du dossier :")
    print(f"    Type credit        : {type_credit.upper()}")
    print(f"    Montant            : {client.get('montant_credit_mad',0):,.0f} MAD")
    print(f"    Duree              : {client.get('duree_credit_mois',0)} mois")
    print(f"    Mensualite         : {client.get('mensualite_estimee',0):,.0f} MAD")
    print(f"    Taux endettement   : {client.get('taux_endettement',0):.1%}")
    print(f"    Reste a vivre      : {client.get('reste_a_vivre',0):,.0f} MAD")
    print(f"\n  Scoring :")
    print(f"    Probabilite defaut : {proba_ml:.1%}  (seuil {seuil_ml})")
    print(f"    Decision ML        : {decision_ml}")
    print(f"    Note ABB           : {res_abb['note']}")
    print(f"    PD-PIT officielle  : {res_abb['pd_pit']}%")
    print(f"\n  Justification : {detail}")
    print(f"  {'='*55}")

    # ── ALERTES BORDERLINE POST-SCORING ──────────────────────────
    # Si accord mais ML borderline, signaler
    if decision == 'ACCORD' and marge_ml < 0.05:
        print(f"\n  ┌─ AVERTISSEMENT ACCORD FRAGILE ────────────────────")
        print(f"  │  ⚠️  Probabilite ML a {proba_ml:.1%} — marge seuil : {marge_ml:.1%}")
        print(f"  │  Recommandation : suivi renforcé premier trimestre")
        print(f"  └──────────────────────────────────────────────────")

    return {
        'eligible':     True,
        'alertes':      alertes,
        'proba_ml':     proba_ml,
        'decision_ml':  decision_ml,
        'seuil_ml':     seuil_ml,
        'note_abb':     res_abb['note'],
        'pd_pit':       res_abb['pd_pit'],
        'pd_ttc':       res_abb['pd_ttc'],
        'score_abb':    res_abb['score'],
        'notation_abb': res_abb['notation'],
        'decision':     decision,
        'detail':       detail,
        'type_credit':  type_credit,
    }


# ══════════════════════════════════════════════════════════════════
# PARCOURS 1 — CLIENT EXISTANT
# ══════════════════════════════════════════════════════════════════
def formulaire_client_existant(base_clients=None):
    print("\n" + "="*55)
    print("  ESPACE CLIENT ABB — Deja Client")
    print("="*55)

    id_client = input("\n  Votre identifiant client ABB : ").strip()

    if base_clients is not None and 'ID_CLIENT' in base_clients.columns:
        mask = base_clients['ID_CLIENT'] == id_client
        if mask.sum() == 0:
            print(f"\n  ❌ Client {id_client} non trouve.")
            print("  Redirection vers formulaire nouveau client...\n")
            return formulaire_nouveau_client()
        row = base_clients[mask].iloc[0]
    else:
        print(f"\n  ⚠️  Mode demo — donnees fictives")
        row = pd.Series({
            'age_ans':42,'revenu_mensuel_MAD':9500,
            'anciennete_bancaire_ans':7,'anciennete_emploi_ans':8,
            'CODE_GENDER':'M','csp_abb':'G33_Fonctionnaires',
            'profession_groupe_immo':'G35_Professions_specifiques',
            'profession_groupe_conso':'Groupe_3',
            'activite_groupe_conso':'Groupe_3',
            'CNT_FAM_MEMBERS':4,'EXT_SOURCE_MEAN':0.55,
            'SKIP_SCORE_1':0.6,'SKIP_SCORE_2':0.58,
            'flag_ext1_disponible':1,
        })

    print(f"\n  ✅ Client : {id_client}")
    print(f"\n  Informations recuperees automatiquement :")
    print(f"    Age                 : {row.get('age_ans','N/A')} ans")
    print(f"    Revenu mensuel      : {row.get('revenu_mensuel_MAD','N/A'):,.0f} MAD")
    print(f"    Anciennete bancaire : {row.get('anciennete_bancaire_ans','N/A'):.1f} ans")
    print(f"    Anciennete emploi   : {row.get('anciennete_emploi_ans','N/A'):.1f} ans")
    print(f"    Genre               : {row.get('CODE_GENDER','N/A')}")
    print(f"    CSP                 : {row.get('csp_abb','N/A')}")

    print(f"\n  --- 3 questions complementaires ---")
    print("\n  Type de credit souhaite :")
    print("    1. Immobilier (BARID SAKANE)   2. Consommation")
    choix = input("  Votre choix (1 ou 2) : ").strip()
    type_credit = 'immobilier' if choix == '1' else 'consommation'
    montant = float(input("\n  Montant souhaite (MAD) : ").strip())
    duree   = int(input("  Duree souhaitee (mois)  : ").strip())

    revenu     = float(row.get('revenu_mensuel_MAD', 5000))
    mensualite = montant / duree if duree > 0 else 0
    age        = float(row.get('age_ans', 35))

    client = {
        'age_ans':                 age,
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
        'type_credit':             type_credit,
        'montant_credit_mad':      montant,
        'duree_credit_mois':       duree,
        'AMT_CREDIT':              montant,
        'AMT_ANNUITY':             mensualite,
        'AMT_GOODS_PRICE':         montant,
        'mensualite_estimee':      round(mensualite, 2),
        'taux_endettement':        round(mensualite/revenu,4) if revenu>0 else 1.0,
        'reste_a_vivre':           round(revenu-mensualite, 2),
        'ratio_credit_revenu':     round(montant/(revenu*12),4) if revenu>0 else 99,
        'charge_familiale':        round(int(row.get('CNT_FAM_MEMBERS',2))/revenu,6),
        'age_fin_credit':          round(age+duree/12, 1),
        'marge_age':               round(60-age-duree/12, 1),
        'depasse_age_limite':      1 if age+duree/12>60 else 0,
        'stabilite_profil':        min(float(row.get('anciennete_emploi_ans',0))/5,1.0),
        'revenu_stable':           1 if 'G33' in str(row.get('csp_abb','')) else 0,
        'fidelite_vs_engagement':  float(row.get('anciennete_bancaire_ans',0))/(duree/12) if duree>0 else 0,
        'flag_no_job':             0,
        'flag_instable':           1 if float(row.get('anciennete_emploi_ans',0))<1 else 0,
        'flag_surendette':         1 if mensualite/revenu>0.40 else 0,
        'flag_min_vital':          1 if revenu-mensualite<1500 else 0,
        'flag_age_ok':             1 if 20<=age<=70 else 0,
        'cmc_3mois_proxy':         revenu*3,
        'soldes_3mois_proxy':      revenu*2,
        'charges_en_cours_MAD':    round(mensualite*0.8, 2),
        'charge_totale_revenu':    round((mensualite/revenu)*1.1,4) if revenu>0 else 1.0,
        'CNT_CHILDREN':            max(0, int(row.get('CNT_FAM_MEMBERS',2))-1),
    }
    print(f"\n  ✅ Dossier pret.")
    return client


# ══════════════════════════════════════════════════════════════════
# PARCOURS 2 — NOUVEAU CLIENT
# ══════════════════════════════════════════════════════════════════
def formulaire_nouveau_client():
    print("\n" + "="*55)
    print("  NOUVEAU CLIENT — Formulaire de Demande")
    print("="*55)
    print("  Veuillez remplir les informations suivantes.\n")
    champs = {}

    print("  [1/8] Date de naissance")
    date_str = input("        Format JJ/MM/AAAA : ").strip()
    try:    champs['date_naissance'] = datetime.strptime(date_str,"%d/%m/%Y").date()
    except: champs['date_naissance'] = date(1985,1,1); print("        Demo: 01/01/1985")

    print("\n  [2/8] Genre")
    print("        1. Masculin   2. Feminin")
    choix = input("        Votre choix : ").strip()
    champs['genre'] = 'M' if choix=='1' else 'F'

    print("\n  [3/8] Profession")
    print("        1. Fonctionnaire / Agent public")
    print("        2. Salarie secteur prive")
    print("        3. Profession liberale")
    print("        4. Commercant / Artisan / Independant")
    print("        5. Retraite")
    print("        6. Sans emploi")
    choix = input("        Votre choix (1-6) : ").strip()
    mapping_prof = {
        '1': ('Fonctionnaire','G33',
              'G33_Fonctionnaires','G35_Professions_specifiques',
              'Groupe_3','Groupe_3'),
        '2': ('Salarie prive','G34',
              'G34_Commercants','G35_Professions_specifiques',
              'Groupe_1','Groupe_1'),
        '3': ('Profession liberale','G34',
              'G34_Commercants','G35_Professions_specifiques',
              'Groupe_2','Groupe_2'),
        '4': ('Commercant','G34',
              'G34_Commercants','G36_Inactifs_Artisans',
              'Groupe_1','Groupe_1'),
        '5': ('Retraite','G33',
              'G33_Retraites','G35_Professions_specifiques',
              'Groupe_3','Groupe_3'),
        '6': ('Sans emploi','G34',
              'G34_Commercants','G36_Inactifs_Artisans',
              'Groupe_1','Groupe_1'),
    }
    pd_ = mapping_prof.get(choix, mapping_prof['2'])
    champs['profession']             = pd_[0]
    champs['csp_abb']                = pd_[2]
    champs['profession_groupe_immo'] = pd_[3]
    champs['profession_groupe_conso']= pd_[4]
    champs['activite_groupe_conso']  = pd_[5]

    print("\n  [4/8] Date debut emploi actuel")
    if champs['profession']=='Sans emploi':
        print("        Non applicable");  champs['date_embauche'] = date.today()
    else:
        date_str = input("        Format JJ/MM/AAAA : ").strip()
        try:    champs['date_embauche'] = datetime.strptime(date_str,"%d/%m/%Y").date()
        except: champs['date_embauche'] = date(2018,1,1); print("        Demo: 01/01/2018")

    print("\n  [5/8] Revenu mensuel net (MAD)")
    try:    champs['revenu_mensuel_mad'] = float(input("        Montant : ").strip())
    except: champs['revenu_mensuel_mad'] = 5000.0

    print("\n  [6/8] Nombre de personnes dans le foyer (vous inclus)")
    try:    champs['nb_personnes_charge'] = int(input("        Nombre : ").strip())
    except: champs['nb_personnes_charge'] = 2

    print("\n  [7/8] Type de credit")
    print("        1. Immobilier (BARID SAKANE)   2. Consommation")
    choix = input("        Votre choix (1 ou 2) : ").strip()
    champs['type_credit'] = 'immobilier' if choix=='1' else 'consommation'

    print("\n  [8/8] Details du credit")
    try:    champs['montant_credit_mad'] = float(input("        Montant (MAD)  : ").strip())
    except: champs['montant_credit_mad'] = 300000.0
    try:    champs['duree_credit_mois']  = int(input("        Duree (mois)   : ").strip())
    except: champs['duree_credit_mois']  = 120

    champs['anciennete_bancaire'] = 0
    print("\n  Calcul des variables en cours...")
    client = calculer_variables_auto(champs)
    print(f"  ✅ Dossier pret.")
    return client


# ══════════════════════════════════════════════════════════════════
# AFFICHAGE RECAPITULATIF
# ══════════════════════════════════════════════════════════════════
def afficher_recapitulatif(client):
    print("\n" + "="*55)
    print("  RECAPITULATIF DU DOSSIER")
    print("="*55)
    print(f"\n  Type credit       : {client.get('type_credit','—').upper()}")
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
    print(f"  CSP               : {client.get('csp_abb','—')}")


# ══════════════════════════════════════════════════════════════════
# POINT D'ENTREE PRINCIPAL
# ══════════════════════════════════════════════════════════════════
def accueil():
    print("\n" + "="*55)
    print("  AL BARID BANK — Scoring Credit Intelligent")
    print("  Plateforme ML + Scoring ABB Officiel")
    print("="*55)
    print("\n  Bienvenue. Vous etes :")
    print("    1. Deja client Al Barid Bank")
    print("    2. Nouveau client")
    choix = input("\n  Votre choix (1 ou 2) : ").strip()
    if choix=='1':
        base   = charger_base_clients()
        client = formulaire_client_existant(base)
    else:
        client = formulaire_nouveau_client()
    afficher_recapitulatif(client)
    return client


# ══════════════════════════════════════════════════════════════════
# TEST DEMO COMPLET — 3 profils representatifs
# ══════════════════════════════════════════════════════════════════
if __name__ == "__main__":

    # ── PROFIL 1 : Refus R1b + recalibrage ────────────────────────
    print("\n" + "="*60)
    print("  TEST DEMO — Profil 1 : Refus age fin credit + recalibrage")
    print("="*60)
    champs_p1 = {
        'date_naissance':          date(1985, 3, 15),
        'genre':                   'M',
        'profession':              'Fonctionnaire',
        'csp_abb':                 'G33_Fonctionnaires',
        'profession_groupe_immo':  'G35_Professions_specifiques',
        'profession_groupe_conso': 'Groupe_3',
        'activite_groupe_conso':   'Groupe_3',
        'date_embauche':           date(2010, 9, 1),
        'revenu_mensuel_mad':      9000,
        'nb_personnes_charge':     4,
        'type_credit':             'immobilier',
        'montant_credit_mad':      500000,
        'duree_credit_mois':       240,
        'anciennete_bancaire':     0,
    }
    client_p1 = calculer_variables_auto(champs_p1)
    afficher_recapitulatif(client_p1)
    pipeline_complet(client_p1)

    # ── PROFIL 2 : Eligible borderline — ML proche seuil ──────────
    print("\n\n" + "="*60)
    print("  TEST DEMO — Profil 2 : Eligible borderline (taux endettement 37%)")
    print("="*60)
    champs_p2 = {
        'date_naissance':          date(1990, 6, 20),
        'genre':                   'F',
        'profession':              'Salarie prive',
        'csp_abb':                 'G34_Commercants',
        'profession_groupe_immo':  'G35_Professions_specifiques',
        'profession_groupe_conso': 'Groupe_1',
        'activite_groupe_conso':   'Groupe_1',
        'date_embauche':           date(2019, 3, 1),
        'revenu_mensuel_mad':      8000,
        'nb_personnes_charge':     2,
        'type_credit':             'consommation',
        'montant_credit_mad':      180000,
        'duree_credit_mois':       60,
        'anciennete_bancaire':     2,
    }
    client_p2 = calculer_variables_auto(champs_p2)
    afficher_recapitulatif(client_p2)
    pipeline_complet(client_p2)

    # ── PROFIL 3 : Accord solide ───────────────────────────────────
    print("\n\n" + "="*60)
    print("  TEST DEMO — Profil 3 : Accord solide")
    print("="*60)
    champs_p3 = {
        'date_naissance':          date(1982, 11, 5),
        'genre':                   'M',
        'profession':              'Fonctionnaire',
        'csp_abb':                 'G33_Fonctionnaires',
        'profession_groupe_immo':  'G35_Professions_specifiques',
        'profession_groupe_conso': 'Groupe_3',
        'activite_groupe_conso':   'Groupe_3',
        'date_embauche':           date(2005, 1, 1),
        'revenu_mensuel_mad':      15000,
        'nb_personnes_charge':     3,
        'type_credit':             'immobilier',
        'montant_credit_mad':      400000,
        'duree_credit_mois':       144,
        'anciennete_bancaire':     10,
    }
    client_p3 = calculer_variables_auto(champs_p3)
    afficher_recapitulatif(client_p3)
    pipeline_complet(client_p3)

    print("\n\n" + "="*60)
    print("  DEMO TERMINEE — 3 profils traites")
    print("="*60)