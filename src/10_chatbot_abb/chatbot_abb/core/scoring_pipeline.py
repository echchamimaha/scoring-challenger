"""
core/scoring_pipeline.py — Pont entre app_client et le vrai ML
PFE Al Barid Bank 2025/2026

Encapsule toute la logique de pipeline_complet.py
pour être appelé depuis app_client.py (Streamlit)
"""

import pandas as pd
import numpy as np
import pickle
import math
import os

# ══════════════════════════════════════════════════════════════════
# CHEMINS — relatifs au projet
# ══════════════════════════════════════════════════════════════════
def _find_root():
    """Remonte jusqu a trouver data/X_test.csv."""
    cur = os.path.dirname(os.path.abspath(__file__))
    for _ in range(8):
        if os.path.isfile(os.path.join(cur, 'data', 'X_test.csv')):
            return cur
        cur = os.path.dirname(cur)
    return os.path.dirname(os.path.abspath(__file__))

ROOT_DIR    = _find_root()
BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR    = os.path.join(ROOT_DIR, 'data')
MODELS_DIR  = os.path.join(ROOT_DIR, 'models')
RESULTS_DIR = os.path.join(ROOT_DIR, 'results')

def _path(folder, filename):
    return os.path.join(folder, filename)

# ══════════════════════════════════════════════════════════════════
# GRILLES ABB
# ══════════════════════════════════════════════════════════════════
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

# ══════════════════════════════════════════════════════════════════
# RESSOURCES — chargées une seule fois
# ══════════════════════════════════════════════════════════════════
_cache = {}

def charger_ressources():
    if _cache:
        return _cache
    try:
        d = pickle.load(open(_path(MODELS_DIR,'lgbm_cw.pkl'),'rb'))
        _cache['model']    = d['model']
        _cache['seuil']    = d['seuil']
    except Exception:
        _cache['model']    = None
        _cache['seuil']    = 0.56
    try:
        _cache['encoders'] = pickle.load(
            open(_path(MODELS_DIR,'label_encoders.pkl'),'rb'))
    except Exception:
        _cache['encoders'] = {}
    try:
        _cache['shap_df']  = pd.read_csv(_path(RESULTS_DIR,'shap_values.csv'))
    except Exception:
        _cache['shap_df']  = None
    try:
        _cache['cols_ref'] = pd.read_csv(
            _path(DATA_DIR,'X_test.csv'), nrows=0).columns.tolist()
    except Exception:
        _cache['cols_ref'] = []
    return _cache

# ══════════════════════════════════════════════════════════════════
# SCORING ABB
# ══════════════════════════════════════════════════════════════════
def _I01(d): return 0.0 if not d or d<=65 else min((d-65)*0.001513536,0.628117339)
def _I02(r): return 0.0 if not r or r<=47500 else max((r-47500)*(-0.000014101),-0.345481636)
def _I03(a):
    if a is None: return -0.827747391
    a=float(a); return -0.827747391 if a<0 else(0.0 if a==0 else max(a*(-0.062503374),-1.125060739))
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
    rev=client.get('revenu_mensuel_MAD',0)
    ab=client.get('anciennete_bancaire_ans',None)
    ae=client.get('anciennete_emploi_ans',None)
    d=client.get('duree_credit_mois',0)
    if type_credit=='immobilier':
        score=(-1.735932972+_I01(d)+_I02(rev*12)+_I03(ab)+_I04(ae)
               +_I05(rev*3)+_I06(client.get('CODE_GENDER','M'))
               +_I07(client.get('csp_abb','G34'))
               +_I08(client.get('profession_groupe_immo','G35')))
        grille=GRILLE_IMMO
    else:
        score=(-2.28528801+_C01(client.get('activite_groupe_conso'))
               +_C02(client.get('profession_groupe_conso'))
               +_C03()+_C04(ae)+_C05(ab)+_C06(d)
               +_C07(rev)+_C08(rev*3)+_C09(rev*2))
        grille=GRILLE_CONSO
    notf=1/(1+math.exp(-score))
    for s,note,pp,pt in grille:
        if notf<=s:
            return {'score':round(score,4),'notation':round(notf,4),
                    'note':note,'pd_pit':pp,'pd_ttc':pt}
    last=grille[-1]
    return {'score':round(score,4),'notation':round(notf,4),
            'note':last[1],'pd_pit':last[2],'pd_ttc':last[3]}

# ══════════════════════════════════════════════════════════════════
# ELIGIBILITE
# ══════════════════════════════════════════════════════════════════
def verifier_eligibilite(client):
    raisons=[]
    age=client.get('age_ans',0)
    age_fin=client.get('age_fin_credit',0)
    ted=client.get('taux_endettement',0)
    rav=client.get('reste_a_vivre',0)
    anc=client.get('anciennete_emploi_ans',0)
    if age<20 or age>70:
        raisons.append(f"R1 — Âge {age:.0f} ans hors limite (20-70 ans)")
    if age_fin>60:
        raisons.append(f"R1b — Âge fin crédit {age_fin:.1f} ans > 60 ans (limite ABB)")
    if ted>0.40:
        raisons.append(f"R2 — Taux d'endettement {ted:.1%} > 40% (BAM)")
    if rav<1500:
        raisons.append(f"R3 — Reste à vivre {rav:,.0f} MAD < 1 500 MAD")
    if client.get('flag_no_job',0)==1:
        raisons.append("R4 — Sans emploi stable")
    if anc<1 and client.get('flag_no_job',0)==0:
        raisons.append(f"R5 — Ancienneté emploi {anc:.1f} an < 1 an minimum")
    return len(raisons)==0, raisons

# ══════════════════════════════════════════════════════════════════
# CONSTRUCTION VECTEUR ML
# ══════════════════════════════════════════════════════════════════
def construire_vecteur(champs: dict) -> dict:
    rev      = champs.get('revenu_mensuel_MAD',5000)
    age      = champs.get('age_ans',35)
    anc_e    = champs.get('anciennete_emploi_ans',0)
    anc_b    = champs.get('anciennete_bancaire_ans',0)
    mont     = champs.get('montant_credit_mad',0)
    dur      = champs.get('duree_credit_mois',1)
    foyer    = int(champs.get('CNT_FAM_MEMBERS',2))
    mens_ext = float(champs.get('mensualite_externe',0))
    mens     = mont/dur if dur>0 else 0
    ted      = (mens + mens_ext)/rev if rev>0 else 1.0
    rav      = rev - mens - mens_ext
    age_f = age+dur/12
    return {
        **champs,
        'AMT_CREDIT':          mont,
        'AMT_ANNUITY':         mens,
        'AMT_GOODS_PRICE':     mont,
        'mensualite_estimee':  round(mens,2),
        'taux_endettement':    round(ted,4),
        'reste_a_vivre':       round(rav,2),
        'age_fin_credit':      round(age_f,1),
        'marge_age':           round(60-age_f,1),
        'depasse_age_limite':  1 if age_f>60 else 0,
        'flag_no_job':         1 if anc_e<0.1 else 0,
        'flag_instable':       1 if anc_e<1 else 0,
        'flag_surendette':     1 if ted>0.40 else 0,
        'flag_min_vital':      1 if rav<1500 else 0,
        'flag_age_ok':         1 if 20<=age<=70 else 0,
        'CNT_CHILDREN':        max(0,foyer-1),
        'cmc_3mois_proxy':     rev*3,
        'soldes_3mois_proxy':  rev*2,
        'charges_en_cours_MAD':round(mens*0.8,2),
        'charge_totale_revenu':round(ted*1.1,4),
        'charge_familiale':    round(foyer/rev,6) if rev>0 else 0,
        'ratio_credit_revenu': round(mont/(rev*12),4) if rev>0 else 99,
        'stabilite_profil':    min(anc_e/5,1.0),
        'revenu_stable':       1 if 'G33' in str(champs.get('csp_abb','')) else 0,
        'fidelite_vs_engagement': anc_b/(dur/12) if dur>0 else 0,
        'EXT_SOURCE_MEAN':     champs.get('EXT_SOURCE_MEAN',0.50),
        'SKIP_SCORE_1':        champs.get('SKIP_SCORE_1',0.50),
        'SKIP_SCORE_2':        champs.get('SKIP_SCORE_2',0.50),
        'flag_ext1_disponible':champs.get('flag_ext1_disponible',0),
        'montant_credit_mad':  mont,
        'duree_credit_mois':   dur,
    }

# ══════════════════════════════════════════════════════════════════
# SCORING ML
# ══════════════════════════════════════════════════════════════════
def scorer_ml(client: dict, res: dict) -> dict:
    if not res.get('model') or not res.get('cols_ref'):
        return {'proba':0.50,'decision':'INCONNU','seuil':0.56,'marge':0.06}
    try:
        enc = res.get('encoders',{})
        vec = {}
        for col in res['cols_ref']:
            val=client.get(col,0)
            if col in enc:
                le=enc[col]; vs=str(val)
                vec[col]=int(le.transform([vs])[0]) if vs in le.classes_ else 0
            else:
                try: vec[col]=float(val) if val is not None else 0.0
                except: vec[col]=0.0
        proba=float(res['model'].predict_proba(pd.DataFrame([vec]))[0,1])
        seuil=res['seuil']
        return {
            'proba':   round(proba,4),
            'decision':'DEFAUT' if proba>=seuil else 'BON PAYEUR',
            'seuil':   seuil,
            'marge':   round(abs(proba-seuil),4),
        }
    except Exception as e:
        return {'proba':0.50,'decision':'INCONNU','seuil':0.56,'marge':0.06,'err':str(e)}

# ══════════════════════════════════════════════════════════════════
# SHAP INDIVIDUEL
# ══════════════════════════════════════════════════════════════════
def shap_individuel(proba_ref: float, res: dict, n: int=5) -> list:
    if res.get('shap_df') is None:
        return []
    df  = res['shap_df']
    # Garder uniquement les colonnes numeriques SHAP
    excl = ('proba_ml', 'target', 'decision')
    feat_cols = [c for c in df.columns
                 if c not in excl and pd.api.types.is_numeric_dtype(df[c])]
    if not feat_cols:
        return []
    idx = (df['proba_ml'] - proba_ref).abs().idxmin()
    row = df.iloc[idx][feat_cols].astype(float)
    top = row.abs().nlargest(n)
    return [{'feature': f, 'shap_value': round(float(row[f]), 4),
             'direction': 'RISQUE' if row[f] > 0 else 'PROTECTEUR'}
            for f in top.index]

# ══════════════════════════════════════════════════════════════════
# DECISION HYBRIDE
# ══════════════════════════════════════════════════════════════════
def decision_hybride(ml_result: dict, abb_result: dict) -> dict:
    notes_risque=['CCC+','B-','B']
    abb_risque=abb_result['note'] in notes_risque
    ml_refuse=ml_result['decision']=='DEFAUT'
    if not ml_refuse and not abb_risque:
        return {'decision':'ACCORD',
                'detail':'ML et ABB en accord — profil favorable'}
    elif ml_refuse and abb_risque:
        return {'decision':'REFUSE',
                'detail':'ML et ABB en accord — risque élevé confirmé'}
    elif ml_refuse and not abb_risque:
        return {'decision':'REFUSE',
                'detail':'ML détecte un risque — ABB acceptable — prudence recommandée'}
    else:
        return {'decision':'ALERTE',
                'detail':'ABB signale un risque — ML OK — vérification requise'}

# ══════════════════════════════════════════════════════════════════
# SUGGESTIONS RECALIBRAGE
# ══════════════════════════════════════════════════════════════════
def suggestions_recalibrage(client: dict, raisons: list) -> list:
    """Returns structured suggestion data (language-agnostic). Formatted by page_resultat.py."""
    suggestions = []
    age  = client.get('age_ans', 0)
    rev  = client.get('revenu_mensuel_MAD', 0)
    mont = client.get('montant_credit_mad', 0)
    dur  = client.get('duree_credit_mois', 1)
    mens = client.get('mensualite_estimee', 0)

    for r in raisons:
        if 'R1b' in r:
            dmax = int((60 - age) * 12)
            if dmax > 0:
                mens_max = min(rev * 0.40, rev - 1500)
                mont_max = mens_max * dmax
                mens_new = mont / dmax if dmax > 0 else 0
                ted_new  = mens_new / rev if rev > 0 else 1
                suggestions.append({
                    'type': 'R1b',
                    'options': [
                        {
                            'type':       'reduire_duree',
                            'dmax':       dmax,
                            'mensualite': round(mens_new, 2),
                            'taux':       round(ted_new, 4),
                            'ok':         ted_new <= 0.40 and (rev - mens_new) >= 1500,
                        },
                        {
                            'type':       'reduire_montant',
                            'mont_max':   round(mont_max, 2),
                            'dmax':       dmax,
                            'mensualite': round(mens_max, 2),
                            'ok':         mont_max > 0,
                        },
                    ]
                })
        if 'R2' in r:
            mens_max = rev * 0.40
            mont_max = mens_max * dur
            suggestions.append({
                'type': 'R2',
                'options': [
                    {
                        'type':       'reduire_montant',
                        'mont_max':   round(mont_max, 2),
                        'dmax':       dur,
                        'mensualite': round(mens_max, 2),
                        'ok':         mont_max > 0,
                    },
                ]
            })
        if 'R3' in r:
            deficit    = 1500 - client.get('reste_a_vivre', 0)
            mont_cible = (mens - deficit) * dur
            suggestions.append({
                'type': 'R3',
                'options': [
                    {
                        'type':       'reduire_mensualite',
                        'deficit':    round(deficit, 2),
                        'mont_cible': round(mont_cible, 2),
                        'ok':         mont_cible > 0,
                    },
                ]
            })
        if 'R5' in r:
            anc    = client.get('anciennete_emploi_ans', 0)
            mois_m = max(0, int((1 - anc) * 12))
            suggestions.append({
                'type': 'R5',
                'options': [
                    {
                        'type': 'redeposer',
                        'mois': mois_m,
                        'ok':   True,
                    },
                ]
            })
    return suggestions

# ══════════════════════════════════════════════════════════════════
# FONCTION PRINCIPALE — appelée depuis app_client.py
# ══════════════════════════════════════════════════════════════════
def executer_scoring_complet(champs: dict) -> dict:
    """
    Point d'entrée unique depuis app_client.py

    champs doit contenir :
      revenu_mensuel_MAD, age_ans, anciennete_emploi_ans,
      anciennete_bancaire_ans, montant_credit_mad,
      duree_credit_mois, type_credit, CODE_GENDER,
      csp_abb, profession_groupe_immo, profession_groupe_conso,
      activite_groupe_conso, CNT_FAM_MEMBERS,
      EXT_SOURCE_MEAN, SKIP_SCORE_1, SKIP_SCORE_2,
      flag_ext1_disponible

    Retourne un dict complet avec toutes les décisions.
    """
    res = charger_ressources()

    # 1. Construction vecteur complet
    client = construire_vecteur(champs)

    # 2. Éligibilité ABB
    eligible, raisons = verifier_eligibilite(client)

    if not eligible:
        suggestions = suggestions_recalibrage(client, raisons)
        # Calcul ABB même pour REFUSE_ELIG — la note s'affiche dans la jauge
        try:
            abb_elig = scorer_abb(client, champs.get('type_credit', 'consommation'))
        except Exception:
            abb_elig = None
        return {
            'eligible':    False,
            'raisons':     raisons,
            'suggestions': suggestions,
            'decision':    'REFUSE_ELIG',
            'client':      client,
            'ml':          None,
            'abb':         abb_elig,
            'shap':        [],
        }

    # 3. ML
    ml  = scorer_ml(client, res)
    client['_proba_ml'] = ml['proba']

    # 4. ABB
    abb = scorer_abb(client, champs.get('type_credit','immobilier'))

    # 5. SHAP individuel
    shap_vars = shap_individuel(ml['proba'], res, n=5)

    # 6. Décision hybride
    dec = decision_hybride(ml, abb)

    # 7. Alertes borderline
    alertes = []
    ted = client['taux_endettement']
    rav = client['reste_a_vivre']
    age_f = client['age_fin_credit']
    if 0.35<ted<=0.40:
        alertes.append(f"Taux d'endettement {ted:.1%} — proche du plafond 40%")
    if 1500<=rav<2000:
        alertes.append(f"Reste à vivre {rav:,.0f} MAD — marge faible")
    if 57<age_f<=60:
        alertes.append(f"Âge fin crédit {age_f:.1f} ans — proche limite ABB")

    return {
        'eligible':    True,
        'raisons':     [],
        'suggestions': [],
        'decision':    dec['decision'],
        'detail':      dec['detail'],
        'alertes':     alertes,
        'client':      client,
        'ml':          ml,
        'abb':         abb,
        'shap':        shap_vars,
    }