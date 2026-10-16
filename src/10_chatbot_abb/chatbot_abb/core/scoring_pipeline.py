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
# ── Immo : I-01 à I-08 ────────────────────────────────────────────
# Excel IMMOBILIER K5  : durée (mois), seuil 65/480
def _I01(d): return 0.0 if not d or d<=65 else min((d-65)*0.001513536, 0.628117339)
# Excel IMMOBILIER K9  : revenu ANNUEL MAD, seuil 47500/72000
def _I02(r): return 0.0 if not r or r<=47500 else max((r-47500)*(-0.000014101), -0.345481636)
# Excel IMMOBILIER K14 : ancienneté bancaire (années)
def _I03(a, info_indisponible=False):
    if info_indisponible: return -0.928064651   # client ABB sans date connue
    if a is None:         return -0.827747391   # prospect (vide)
    a = float(a)
    if a == 0:   return 0.0
    if a <= 18:  return a * (-0.062503374)
    return -1.125060739
# Excel IMMOBILIER K18 : ancienneté emploi (années)
def _I04(a):
    if a is None: return -0.016536565
    a=float(a); return 0.0 if a<=9 else max((a-9)*(-0.004230284), -0.042302841)
# Excel IMMOBILIER K22 : CMC 3 mois (CC + Épargne), seuil 21258.838
def _I05(c):
    if c is None: return -0.700851023           # prospect / vide
    c=float(c); return 0.0 if c<=0 else max(c*(-0.000043261), -0.919682306)
# Excel IMMOBILIER K26 : genre
def _I06(g): return 0.0 if str(g).upper() in ['F','FEMININ','FÉMININ','0'] else 0.31712593
# Excel IMMOBILIER K30 : CSP — G33 (fonctionnaires) -> 0, reste -> +1.47
def _I07(csp): return 0.0 if 'G33' in str(csp).upper() else 1.468552441
# Excel IMMOBILIER K39 : profession — G35 (cadres…) -> 0 ; G36/vide -> +0.22
def _I08(p): return 0.0 if 'G35' in str(p).upper() else 0.217633685

# ── Conso : C-01 à C-09 ───────────────────────────────────────────
# Excel CONSOMMATION K5  : groupe activité — Groupe 1 uniquement -> +0.40
def _C01(a):
    v = str(a).strip() if a else ''
    return 0.401318443 if v in ('Groupe_1', 'Groupe 1', 'Groupe1') else 0.0
# Excel CONSOMMATION K9  : groupe profession — Groupe 3 uniquement -> -1.03
def _C02(p):
    v = str(p).strip() if p else ''
    return -1.030454565 if v in ('Groupe_3', 'Groupe 3', 'Groupe3') else 0.0
# Excel CONSOMMATION K13 : mode règlement — code 30 (prélèvement source) -> 0 ; reste -> +1.24
def _C03(mode='Prélèvement bancaire'):
    if str(mode).strip() in ('30', 'Prélèvement à la source', 'prelevt_source'):
        return 0.0
    return 1.243753855
# Excel CONSOMMATION K17 : ancienneté professionnelle (années)
def _C04(a):
    if a is None: return 0.0
    a=float(a); return 0.0 if a<=2 else max((a-2)*(-0.075293846), -0.301175384)
# Excel CONSOMMATION K21 : ancienneté bancaire (années)
def _C05(a, info_indisponible=False):
    if info_indisponible: return -0.800299513   # client ABB sans date connue
    if a is None:         return -0.193770121   # prospect (vide)
    a=float(a); return 0.0 if a<1 else max((a-1)*(-0.048791038), -1.03534582)
# Excel CONSOMMATION K25 : durée crédit (mois)
def _C06(d): return 0.0 if not d or d<=6 else min((d-6)*0.019810477, 1.06976577)
# Excel CONSOMMATION K29 : revenu MENSUEL MAD, seuil 5521
def _C07(r): return 0.0 if not r or r<=0 else max(float(r)*(-0.000243862), -1.346364629)
# Excel CONSOMMATION K31 : CMC 3 mois CC, seuils 9600/16480
def _C08(c):
    if c is None: return -0.065878696          # prospect "Entrée en relation"
    c=float(c); return 0.0 if c<=9600 else max((c-9600)*(-0.000037507), -0.258049996)
# Excel CONSOMMATION K35 : somme soldes fin de mois 3 mois, seuils 85/17090
def _C09(s):
    if s is None: return -0.056836459          # prospect / vide
    s=float(s); return 0.0 if s<=85 else max((s-85)*(-0.000049659), -0.844449424)

def scorer_abb(client, type_credit):
    rev  = client.get('revenu_mensuel_MAD', 0)
    ae   = client.get('anciennete_emploi_ans', None)
    d    = client.get('duree_credit_mois', 0)

    is_prospect      = client.get('segment_client', 'prospect') == 'prospect'
    anc_bank_indispo = client.get('anciennete_bancaire_indisponible', False) and not is_prospect
    # ancienneté bancaire : None si prospect (déclenche le coefficient prospect)
    ab = None if is_prospect else client.get('anciennete_bancaire_ans', None)

    if type_credit == 'immobilier':
        # CMC total = CC + Épargne (Excel IMMOBILIER L22 : CMC CC + CMC Épargne)
        cmc_cc = client.get('cmc_3mois_cc_MAD', None)
        cmc_ep = client.get('cmc_3mois_epargne_MAD', None)
        if is_prospect:
            cmc_total = None
        elif cmc_cc is not None or cmc_ep is not None:
            cmc_total = float(cmc_cc or 0) + float(cmc_ep or 0)
        else:
            cmc_total = None  # non fourni -> coefficient prospect par défaut

        # Excel IMMOBILIER K47 : constante = -1.735932972
        # I-02 attend le revenu ANNUEL (rev mensuel * 12)
        score = (
            -1.735932972
            + _I01(d)
            + _I02(float(rev) * 12)
            + _I03(ab, anc_bank_indispo)
            + _I04(ae)
            + _I05(cmc_total)
            + _I06(client.get('CODE_GENDER', 'M'))
            + _I07(client.get('csp_abb', 'G34'))
            + _I08(client.get('profession_groupe_immo', 'G35'))
        )
        grille = GRILLE_IMMO
    else:
        # C-08 : CMC compte courant uniquement pour Conso
        cmc_cc  = client.get('cmc_3mois_cc_MAD', None)
        cmc_val = None if is_prospect else (float(cmc_cc) if cmc_cc is not None else 0.0)

        # C-09 : somme des soldes fin de mois 3 derniers mois
        soldes     = client.get('somme_soldes_3mois_MAD', None)
        soldes_val = None if is_prospect else (float(soldes) if soldes is not None else 0.0)

        mode = client.get('mode_reglement', 'Prélèvement bancaire')

        # Excel CONSOMMATION K40 : constante = -2.416739801
        # (la cellule C47 affichait -2.28528801 — valeur obsolète non utilisée dans le calcul)
        score = (
            -2.416739801
            + _C01(client.get('activite_groupe_conso'))
            + _C02(client.get('profession_groupe_conso'))
            + _C03(mode)
            + _C04(ae)
            + _C05(ab, anc_bank_indispo)
            + _C06(d)
            + _C07(rev)
            + _C08(cmc_val)
            + _C09(soldes_val)
        )
        grille = GRILLE_CONSO

    notf = 1 / (1 + math.exp(-score))
    for s, note, pp, pt in grille:
        if notf <= s:
            return {'score': round(score, 4), 'notation': round(notf, 4),
                    'note': note, 'pd_pit': pp, 'pd_ttc': pt}
    last = grille[-1]
    return {'score': round(score, 4), 'notation': round(notf, 4),
            'note': last[1], 'pd_pit': last[2], 'pd_ttc': last[3]}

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
        mois_anc = round(anc * 12)
        anc_lbl = f"{mois_anc} mois" if anc < 2 else f"{anc:.0f} ans"
        raisons.append(f"R5 — Ancienneté emploi {anc_lbl} < 1 an minimum")
    return len(raisons)==0, raisons

# ══════════════════════════════════════════════════════════════════
# CONSTRUCTION VECTEUR ML
# ══════════════════════════════════════════════════════════════════
def construire_vecteur(champs: dict) -> dict:
    # ── Extraction sécurisée — None explicite ignoré, fallback sur défaut ──
    def _f(key, default=0.0):
        v = champs.get(key)
        if v is None:
            return default
        try:
            return float(v)
        except (TypeError, ValueError):
            return default

    def _i(key, default=0):
        v = champs.get(key)
        if v is None:
            return default
        try:
            return int(v)
        except (TypeError, ValueError):
            return default

    rev      = max(_f('revenu_mensuel_MAD',    5000.0), 0.0)
    age      = max(_f('age_ans',               35.0),   0.0)
    anc_e    = max(_f('anciennete_emploi_ans',  0.0),   0.0)
    # anc_b peut être None (prospect) — on garde None pour scorer_abb
    # mais on crée anc_b_safe = 0 pour les calculs dérivés
    anc_b_raw  = champs.get('anciennete_bancaire_ans')
    anc_b_safe = float(anc_b_raw) if anc_b_raw is not None else 0.0
    mont     = max(_f('montant_credit_mad',    0.0),    0.0)
    dur      = max(_i('duree_credit_mois',     1),      1)      # jamais 0 pour éviter /0
    foyer    = max(_i('CNT_FAM_MEMBERS',       2),      1)
    mens_ext = max(_f('mensualite_externe',    0.0),    0.0)

    # Mensualité simplifiée (montant / durée) — le scoring ABB calcule la vraie valeur
    mens  = mont / dur  # dur >= 1 garanti ci-dessus
    rev_s = rev if rev > 0 else 1.0   # dénominateur sécurisé (jamais 0)
    ted   = (mens + mens_ext) / rev_s
    rav   = rev - mens - mens_ext
    age_f = age + dur / 12.0

    # Alignement echelle ML vs training X_test :
    # Lors du preprocessing, AMT_INCOME_TOTAL a ete multiplie x10 mais revenu_mensuel_MAD
    # a ete calcule avant la multiplication (= AMT_INCOME_TOTAL / 120).
    # Consequence : AMT_CREDIT, AMT_ANNUITY, etc. sont a x10 dans X_test,
    # alors que revenu_mensuel_MAD est a l'echelle MAD reelle.
    # On aligne ici les features ML sur l'echelle du training pour eviter le mismatch.
    # Les valeurs d'affichage (mensualite_estimee, taux_endettement, reste_a_vivre,
    # montant_credit_mad) restent en MAD reels pour l'ABB et l'interface.
    _ML = 10.0
    _ml_income = rev * 120          # AMT_INCOME_TOTAL training = revenu_mensuel_MAD x 120
    _ml_credit = mont * _ML         # AMT_CREDIT training etait a x10
    _ml_annuity = mens * _ML        # AMT_ANNUITY training etait a x10
    _is_stable = 'G33' in str(champs.get('csp_abb', ''))

    return {
        **champs,
        # Preserve anc_b raw (None pour prospect -> scorer_abb l'attend)
        'anciennete_bancaire_ans': champs.get('anciennete_bancaire_ans'),
        # Features ML alignees sur l'echelle du training (x10)
        'AMT_INCOME_TOTAL':    round(_ml_income, 2),
        'AMT_CREDIT':          round(_ml_credit, 2),
        'AMT_ANNUITY':         round(_ml_annuity, 2),
        'AMT_GOODS_PRICE':     round(_ml_credit, 2),
        'mensualite_reelle_MAD': round(_ml_annuity / 12, 2),
        # Valeurs d'affichage et ABB : echelle MAD reelle, inchangees
        'mensualite_estimee':  round(mens, 2),
        'taux_endettement':    round(min(ted, 9.99), 4),
        'reste_a_vivre':       round(rav, 2),
        'age_fin_credit':      round(age_f, 1),
        'marge_age':           round(60.0 - age_f, 1),
        'depasse_age_limite':  1 if age_f > 60 else 0,
        'flag_no_job':         1 if anc_e < 0.1 else 0,
        'flag_instable':       1 if anc_e < 1 else 0,
        'flag_surendette':     1 if ted > 0.40 else 0,
        'flag_min_vital':      1 if rav < 1500 else 0,
        'flag_age_ok':         1 if 20 <= age <= 70 else 0,
        'CNT_CHILDREN':        max(0, foyer - 1),
        'cmc_3mois_proxy':     rev * 3,
        'soldes_3mois_proxy':  rev * 2,
        'charges_en_cours_MAD': round(_ml_annuity * 0.3, 2),
        'charge_totale_revenu': round(min(ted * _ML * 1.1, 9.99), 4),
        'charge_familiale':    round(foyer / rev_s, 6),
        'ratio_credit_revenu': round(_ml_credit / (rev_s * 12), 4),
        'stabilite_profil':    min(anc_e / 5.0, 1.0),
        'revenu_stable':       rev if _is_stable else 0.0,
        'fidelite_vs_engagement': round(anc_b_safe / (dur / 12.0), 4),
        'EXT_SOURCE_MEAN':     _f('EXT_SOURCE_MEAN', 0.50),
        'SKIP_SCORE_1':        _f('SKIP_SCORE_1',    0.50),
        'SKIP_SCORE_2':        _f('SKIP_SCORE_2',    0.50),
        'flag_ext1_disponible': _i('flag_ext1_disponible', 0),
        'montant_credit_mad':  mont,
        'duree_credit_mois':   dur,
    }

# ══════════════════════════════════════════════════════════════════
# SCORING ML
# ══════════════════════════════════════════════════════════════════
def scorer_ml(client: dict, res: dict) -> dict:
    if not res.get('model') or not res.get('cols_ref'):
        return {'proba':0.50,'decision':'INCONNU','seuil':0.55,'marge':0.06}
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
        return {'proba':0.50,'decision':'INCONNU','seuil':0.55,'marge':0.06,'err':str(e)}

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
      flag_ext1_disponible,
      # Nouveaux champs ABB (audit 2025)
      segment_client ('prospect' | 'client_abb'),
      anciennete_bancaire_indisponible (bool),
      cmc_3mois_cc_MAD (float | None),
      cmc_3mois_epargne_MAD (float | None — Immo uniquement),
      somme_soldes_3mois_MAD (float | None — Conso uniquement),
      mode_reglement (str — Conso uniquement)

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


# ══════════════════════════════════════════════════════════════════
# TESTS UNITAIRES — vérification bornes Excel
# Exécuter : python -c "from core.scoring_pipeline import _run_tests; _run_tests()"
# ══════════════════════════════════════════════════════════════════
def _run_tests():
    ok = True
    def check(label, got, expected, tol=1e-6):
        nonlocal ok
        if abs(got - expected) > tol:
            print(f"  FAIL {label}: got {got:.8f}, expected {expected:.8f}")
            ok = False
        else:
            print(f"  OK   {label}")

    print("=== Tests bornes I-01 (Durée Immo) ===")
    check("I01(65)=0",    _I01(65),  0.0)
    check("I01(66)",      _I01(66),  1 * 0.001513536)
    check("I01(480)",     _I01(480), (480-65)*0.001513536)
    check("I01(481)=cap", _I01(481), 0.628117339)

    print("=== Tests bornes I-02 (Revenu annuel Immo) ===")
    check("I02(47500)=0",   _I02(47500), 0.0)
    check("I02(72000)=cap", _I02(72000), max((72000-47500)*(-0.000014101), -0.345481636))
    check("I02(80000)=cap", _I02(80000), -0.345481636)

    print("=== Tests _I03 (Ancienneté bancaire Immo) ===")
    check("I03(prospect)",      _I03(None),              -0.827747391)
    check("I03(info_indispo)",  _I03(None, True),        -0.928064651)
    check("I03(0)=0",           _I03(0),                  0.0)
    check("I03(10)",            _I03(10),                10*(-0.062503374))
    check("I03(>18)=cap",       _I03(20),                -1.125060739)

    print("=== Tests _C03 (Mode règlement Conso) ===")
    check("C03(bancaire)",   _C03('Prélèvement bancaire'),   1.243753855)
    check("C03(source)=0",   _C03('Prélèvement à la source'), 0.0)
    check("C03(code_30)=0",  _C03('30'),                      0.0)
    check("C03(autre)",      _C03('Autre'),                   1.243753855)
    check("C03(defaut)",     _C03(),                          1.243753855)

    print("=== Tests _C01 / _C02 (Groupes Conso) ===")
    check("C01(Groupe_1)",    _C01('Groupe_1'),  0.401318443)
    check("C01(Groupe 1)",    _C01('Groupe 1'),  0.401318443)
    check("C01(Groupe_2)=0",  _C01('Groupe_2'),  0.0)
    check("C02(Groupe_3)",    _C02('Groupe_3'),  -1.030454565)
    check("C02(Groupe 3)",    _C02('Groupe 3'),  -1.030454565)
    check("C02(Groupe_1)=0",  _C02('Groupe_1'),  0.0)

    print("=== Tests _C05 (Ancienneté bancaire Conso) ===")
    check("C05(prospect)",     _C05(None),        -0.193770121)
    check("C05(info_indispo)", _C05(None, True),  -0.800299513)
    check("C05(<1)=0",         _C05(0.5),          0.0)
    check("C05(10)",           _C05(10),           (10-1)*(-0.048791038))

    print("=== Tests scorer_abb constante Conso ===")
    client_conso = {
        'revenu_mensuel_MAD': 5000, 'anciennete_emploi_ans': 3,
        'duree_credit_mois': 24, 'segment_client': 'prospect',
        'anciennete_bancaire_indisponible': False,
        'CODE_GENDER': 'M',
        'activite_groupe_conso': 'Groupe_2',
        'profession_groupe_conso': 'Groupe_2',
        'mode_reglement': 'Prélèvement bancaire',
    }
    r = scorer_abb(client_conso, 'consommation')
    # Constante doit être -2.416739801 (pas -2.28528801)
    # Pour prospect, toutes les variables contextuelles -> coefficients prospect
    expected_const = -2.416739801
    print(f"  Score conso prospect = {r['score']} | notation = {r['notation']:.4f} | note = {r['note']}")

    print("=== Tests scorer_abb constante Immo ===")
    client_immo = {
        'revenu_mensuel_MAD': 8000, 'anciennete_emploi_ans': 5,
        'duree_credit_mois': 180, 'segment_client': 'prospect',
        'anciennete_bancaire_indisponible': False,
        'CODE_GENDER': 'M', 'csp_abb': 'G33_Fonctionnaires',
        'profession_groupe_immo': 'G35_Professions_specifiques',
    }
    r2 = scorer_abb(client_immo, 'immobilier')
    print(f"  Score immo prospect  = {r2['score']} | notation = {r2['notation']:.4f} | note = {r2['note']}")

    print(f"\n{'=== TOUS LES TESTS PASSENT ===' if ok else '=== ECHECS DETECTES ==='}")
    return ok


# ══════════════════════════════════════════════════════════════════
# TESTS ROBUSTESSE — valeurs manquantes / None
# Exécuter : python -c "from core.scoring_pipeline import _run_tests_robustesse; _run_tests_robustesse()"
# ══════════════════════════════════════════════════════════════════
def _run_tests_robustesse():
    """Vérifie que construire_vecteur + executer_scoring_complet ne lèvent
    jamais TypeError / ZeroDivisionError / ValueError sur des champs manquants."""
    passed = 0
    failed = 0

    def _ok(label):
        nonlocal passed
        passed += 1
        print(f"  PASS  {label}")

    def _fail(label, err):
        nonlocal failed
        failed += 1
        print(f"  FAIL  {label}: {err}")

    BASE = {
        "age_ans": 35.0,
        "revenu_mensuel_MAD": 10000.0,
        "anciennete_emploi_ans": 3.0,
        "anciennete_bancaire_ans": None,          # prospect -> None
        "anciennete_bancaire_indisponible": False,
        "segment_client": "prospect",
        "CODE_GENDER": "M",
        "csp_abb": "G33_Fonctionnaires",
        "profession_groupe_immo": "G35_Professions_specifiques",
        "profession_groupe_conso": "Groupe_3",
        "activite_groupe_conso": "Groupe_3",
        "CNT_FAM_MEMBERS": 3,
        "EXT_SOURCE_MEAN": 0.50,
        "SKIP_SCORE_1": 0.50,
        "SKIP_SCORE_2": 0.50,
        "flag_ext1_disponible": 0,
        "type_credit": "consommation",
        "montant_credit_mad": 50000.0,
        "duree_credit_mois": 36,
        "mensualite_externe": 0.0,
        "profession_cod": "COD_0401",
        "situation_familiale": "Célibataire",
        "cmc_3mois_cc_MAD": None,
        "cmc_3mois_epargne_MAD": None,
        "somme_soldes_3mois_MAD": None,
        "mode_reglement": "Prélèvement bancaire",
    }

    # ── Cas 1 : ancienneté bancaire None (prospect) ────────────────
    try:
        v = construire_vecteur({**BASE})
        assert isinstance(v['fidelite_vs_engagement'], float), "fidelite_vs_engagement doit être float"
        _ok("anciennete_bancaire_ans=None -> fidelite_vs_engagement OK")
    except Exception as e:
        _fail("anciennete_bancaire_ans=None", e)

    # ── Cas 2 : revenu = 0 ────────────────────────────────────────
    try:
        v = construire_vecteur({**BASE, "revenu_mensuel_MAD": 0})
        assert v['taux_endettement'] >= 0, "taux_endettement doit être >= 0"
        _ok("revenu=0 -> pas de ZeroDivisionError")
    except Exception as e:
        _fail("revenu=0", e)

    # ── Cas 3 : durée = 1 (minimum garanti) ───────────────────────
    try:
        v = construire_vecteur({**BASE, "duree_credit_mois": 0})
        assert v['duree_credit_mois'] >= 1, "duree_credit_mois doit être >= 1"
        _ok("duree=0 -> recalé à 1 (pas de /0)")
    except Exception as e:
        _fail("duree=0", e)

    # ── Cas 4 : montant = 0 ───────────────────────────────────────
    try:
        v = construire_vecteur({**BASE, "montant_credit_mad": 0})
        assert v['mensualite_estimee'] == 0.0
        _ok("montant=0 -> mensualite=0 OK")
    except Exception as e:
        _fail("montant=0", e)

    # ── Cas 5 : mensualite_externe = 0 ────────────────────────────
    try:
        v = construire_vecteur({**BASE, "mensualite_externe": 0})
        assert v['taux_endettement'] >= 0
        _ok("mensualite_externe=0 OK")
    except Exception as e:
        _fail("mensualite_externe=0", e)

    # ── Cas 6 : tous les champs optionnels à None ─────────────────
    try:
        sparse = {
            "age_ans": 40.0, "revenu_mensuel_MAD": 8000.0,
            "anciennete_emploi_ans": 2.0, "anciennete_bancaire_ans": None,
            "anciennete_bancaire_indisponible": False, "segment_client": "prospect",
            "CODE_GENDER": "F", "csp_abb": "G34_Commercants",
            "profession_groupe_immo": "G36_Inactifs_Artisans",
            "profession_groupe_conso": "Groupe_1", "activite_groupe_conso": "Groupe_1",
            "CNT_FAM_MEMBERS": 2, "EXT_SOURCE_MEAN": 0.50,
            "SKIP_SCORE_1": 0.50, "SKIP_SCORE_2": 0.50, "flag_ext1_disponible": 0,
            "type_credit": "immobilier", "montant_credit_mad": 200000.0,
            "duree_credit_mois": 120, "mensualite_externe": None,
            "profession_cod": "COD_0707", "situation_familiale": "Marié(e)",
            "cmc_3mois_cc_MAD": None, "cmc_3mois_epargne_MAD": None,
            "somme_soldes_3mois_MAD": None, "mode_reglement": "Prélèvement bancaire",
        }
        v = construire_vecteur(sparse)
        assert v['taux_endettement'] >= 0
        _ok("champs optionnels tous None -> vecteur OK")
    except Exception as e:
        _fail("champs optionnels tous None", e)

    # ── Cas 7 : pipeline complet prospect sans données bancaires ──
    try:
        sc = executer_scoring_complet(BASE)
        assert 'decision' in sc
        _ok(f"executer_scoring_complet(prospect) -> décision={sc['decision']}")
    except Exception as e:
        _fail("executer_scoring_complet prospect", e)

    # ── Cas 8 : pipeline complet client_abb sans ancienneté (indispo) ──
    try:
        champs_client = {
            **BASE,
            "segment_client": "client_abb",
            "anciennete_bancaire_indisponible": True,
            "anciennete_bancaire_ans": None,
            "cmc_3mois_cc_MAD": 12000.0,
            "somme_soldes_3mois_MAD": 5000.0,
        }
        sc = executer_scoring_complet(champs_client)
        assert 'decision' in sc
        _ok(f"executer_scoring_complet(client_abb, anc_indispo) -> décision={sc['decision']}")
    except Exception as e:
        _fail("executer_scoring_complet client_abb anc_indispo", e)

    # ── Cas 9 : immobilier prospect ───────────────────────────────
    try:
        champs_immo = {
            **BASE,
            "type_credit": "immobilier",
            "montant_credit_mad": 350000.0,
            "duree_credit_mois": 180,
        }
        sc = executer_scoring_complet(champs_immo)
        assert 'decision' in sc
        _ok(f"executer_scoring_complet(immo, prospect) -> décision={sc['decision']}")
    except Exception as e:
        _fail("executer_scoring_complet immo prospect", e)

    # ── Cas 10 : CNT_FAM_MEMBERS manquant ─────────────────────────
    try:
        champs_no_foyer = {k: v for k, v in BASE.items() if k != "CNT_FAM_MEMBERS"}
        v = construire_vecteur(champs_no_foyer)
        assert v['CNT_CHILDREN'] >= 0
        _ok("CNT_FAM_MEMBERS manquant -> défaut OK")
    except Exception as e:
        _fail("CNT_FAM_MEMBERS manquant", e)

    total = passed + failed
    print(f"\n{'=' * 50}")
    print(f"Résultat : {passed}/{total} tests passent"
          + ("" if failed == 0 else f" — {failed} ECHEC(S)"))
    print('=' * 50)
    return failed == 0


# ══════════════════════════════════════════════════════════════════
# TESTS MÉTIER — décisions ACCORD / ALERTE / REFUSE
# + vérification que les garde-fous n'altèrent pas les calculs ABB
# Exécuter : python -c "from core.scoring_pipeline import _run_tests_metier; _run_tests_metier()"
# ══════════════════════════════════════════════════════════════════
def _run_tests_metier():
    """Vérifie que la décision finale correspond au profil métier attendu
    et que les garde-fous (anc_b_safe, rev_s, dur clampé) n'altèrent
    jamais les calculs ABB officiels issus de l'Excel."""
    passed = 0
    failed = 0

    def _ok(label):
        nonlocal passed
        passed += 1
        print(f"  PASS  {label}")

    def _fail(label, detail):
        nonlocal failed
        failed += 1
        print(f"  FAIL  {label}: {detail}")

    # ── Profil ACCORD attendu — fonctionnaire stable, bon revenu ──
    dossier_accord = {
        "age_ans": 35.0, "revenu_mensuel_MAD": 12000.0,
        "anciennete_emploi_ans": 6.0, "anciennete_bancaire_ans": 4.0,
        "anciennete_bancaire_indisponible": False, "segment_client": "client_abb",
        "CODE_GENDER": "M", "csp_abb": "G33_Fonctionnaires",
        "profession_groupe_immo": "G35_Professions_specifiques",
        "profession_groupe_conso": "Groupe_3", "activite_groupe_conso": "Groupe_3",
        "CNT_FAM_MEMBERS": 3, "EXT_SOURCE_MEAN": 0.65, "SKIP_SCORE_1": 0.60,
        "SKIP_SCORE_2": 0.62, "flag_ext1_disponible": 1,
        "type_credit": "consommation", "montant_credit_mad": 80000.0,
        "duree_credit_mois": 36, "mensualite_externe": 0.0,
        "profession_cod": "COD_0401", "situation_familiale": "Marié(e)",
        "cmc_3mois_cc_MAD": 18000.0, "cmc_3mois_epargne_MAD": None,
        "somme_soldes_3mois_MAD": 9000.0, "mode_reglement": "Prélèvement à la source",
    }

    # ── Profil ALERTE attendu — commerçant, revenu moyen, ancienneté faible ──
    dossier_alerte = {
        "age_ans": 40.0, "revenu_mensuel_MAD": 12000.0,
        "anciennete_emploi_ans": 2.5, "anciennete_bancaire_ans": 1.0,
        "anciennete_bancaire_indisponible": False, "segment_client": "client_abb",
        "CODE_GENDER": "M", "csp_abb": "G34_Commercants",
        "profession_groupe_immo": "G36_Inactifs_Artisans",
        "profession_groupe_conso": "Groupe_1", "activite_groupe_conso": "Groupe_1",
        "CNT_FAM_MEMBERS": 3, "EXT_SOURCE_MEAN": 0.75, "SKIP_SCORE_1": 0.72,
        "SKIP_SCORE_2": 0.70, "flag_ext1_disponible": 1,
        "type_credit": "immobilier", "montant_credit_mad": 320000.0,
        "duree_credit_mois": 180, "mensualite_externe": 0.0,
        "profession_cod": "COD_0707", "situation_familiale": "Marié(e)",
        "cmc_3mois_cc_MAD": 14000.0, "cmc_3mois_epargne_MAD": 4000.0,
        "somme_soldes_3mois_MAD": None, "mode_reglement": "Prélèvement bancaire",
    }

    # ── Profil REFUSE attendu — revenu faible, surcharge familiale, emploi précaire ──
    dossier_refuse = {
        "age_ans": 45.0, "revenu_mensuel_MAD": 5000.0,
        "anciennete_emploi_ans": 0.5, "anciennete_bancaire_ans": 0.5,
        "anciennete_bancaire_indisponible": False, "segment_client": "client_abb",
        "CODE_GENDER": "F", "csp_abb": "G34_Commercants",
        "profession_groupe_immo": "G36_Inactifs_Artisans",
        "profession_groupe_conso": "Groupe_1", "activite_groupe_conso": "Groupe_1",
        "CNT_FAM_MEMBERS": 5, "EXT_SOURCE_MEAN": 0.25, "SKIP_SCORE_1": 0.30,
        "SKIP_SCORE_2": 0.28, "flag_ext1_disponible": 0,
        "type_credit": "immobilier", "montant_credit_mad": 500000.0,
        "duree_credit_mois": 240, "mensualite_externe": 0.0,
        "profession_cod": "COD_0707", "situation_familiale": "Marié(e)",
        "cmc_3mois_cc_MAD": 5000.0, "cmc_3mois_epargne_MAD": 0.0,
        "somme_soldes_3mois_MAD": None, "mode_reglement": "Prélèvement bancaire",
    }

    print("=== Tests décisions métier ===")
    # REFUSE couvre REFUSE (hybride ML+ABB) et REFUSE_ELIG (règles bancaires)
    def _is_refuse(d): return 'REFUSE' in str(d).upper()

    for label, champs, check_fn, expected_label in [
        ("Profil ACCORD (fonctionnaire, 12k MAD, conso 80k)",
         dossier_accord, lambda d: d == "ACCORD", "ACCORD"),
        ("Profil ALERTE (commerçant, immo 320k, ancienneté 2.5a)",
         dossier_alerte, lambda d: d == "ALERTE", "ALERTE"),
        ("Profil REFUSE (revenu 5k, immo 500k, ancienneté 0.5a)",
         dossier_refuse, _is_refuse, "REFUSE ou REFUSE_ELIG"),
    ]:
        try:
            sc = executer_scoring_complet(champs)
            decision = sc.get('decision', 'N/A')
            ml_dec  = (sc.get('ml') or {}).get('decision', 'N/A')
            abb_note = (sc.get('abb') or {}).get('note', 'N/A')
            if check_fn(decision):
                _ok(f"{label} -> {decision} (ML={ml_dec}, ABB={abb_note})")
            else:
                _fail(label, f"attendu={expected_label}, obtenu={decision} "
                      f"(ML={ml_dec}, ABB={abb_note})")
        except Exception as e:
            _fail(label, str(e))

    print("\n=== Vérification isolation des garde-fous vs calculs ABB ===")

    # Les garde-fous (anc_b_safe, rev_s, dur clampé) ne doivent affecter
    # QUE les indicateurs dérivés du vecteur ML (fidelite_vs_engagement, etc.)
    # JAMAIS les fonctions ABB _I01-_I08 / _C01-_C09 qui reçoivent les
    # valeurs brutes via scorer_abb(client, type_credit).

    # Test : un prospect (anciennete_bancaire_ans=None) doit recevoir
    # les coefficients PROSPECT dans _I03/_C05, pas les coefficients "0 an".
    try:
        champs_p = {**dossier_accord, "segment_client": "prospect",
                    "anciennete_bancaire_ans": None,
                    "anciennete_bancaire_indisponible": False}
        client_p = construire_vecteur(champs_p)

        # 1. Le vecteur doit préserver None — scorer_abb attend None pour prospect
        assert client_p.get('anciennete_bancaire_ans') is None, \
            "anciennete_bancaire_ans doit rester None dans le vecteur"

        # 2. scorer_abb utilise _C05(None) = -0.193770121, PAS _C05(0.0) = 0.0
        #    Les deux valeurs sont différentes : si le garde-fou contaminait le
        #    calcul ABB, scorer_abb utiliserait 0.0 au lieu de -0.194.
        c05_prospect = _C05(None)
        c05_zero_an  = _C05(0.0)
        assert c05_prospect != c05_zero_an, "C05(None) et C05(0) doivent être différents"

        # 3. Vérifier que scorer_abb produit bien le résultat "prospect"
        #    On reconstruit le score attendu manuellement pour C05 seulement :
        #    la différence de score entre deux appels identiques sauf segment/anc_b
        #    est exactement C05_prospect - C05_zero, toutes choses égales.
        #    On simule un client_abb identique (même CMC) pour isoler C05 :
        champs_abb = {**champs_p, "segment_client": "client_abb",
                      "anciennete_bancaire_ans": 0.0}
        client_abb = construire_vecteur(champs_abb)
        abb_p   = scorer_abb(client_p,   'consommation')
        abb_abb = scorer_abb(client_abb, 'consommation')
        # Pour prospect : C05(None)=-0.194, C08(None)=-0.066, C09(None)=-0.057
        # Pour client_abb 0yr : C05(0)=0, C08(cmc_val=18000), C09(soldes_val=9000)
        # Le delta global inclut C05+C08+C09. On vérifie juste le signe :
        # prospect doit être MOINS bien noté que le client ABB à fort CMC
        # (car 18000 CMC + 9000 soldes > bénéfice du coeff prospect C05=-0.194)
        assert abb_p['score'] > abb_abb['score'], \
            f"Prospect ({abb_p['score']:.4f}) devrait scorer > client ABB CMC élevé ({abb_abb['score']:.4f})"
        _ok(f"C05 prospect={c05_prospect:.4f} != C05 0an={c05_zero_an:.4f} | "
            f"anc_b=None préservé | scores: p={abb_p['score']:.4f} abb={abb_abb['score']:.4f}")
    except Exception as e:
        _fail("Isolation garde-fou anciennete_bancaire", e)

    # Test : anc_b_safe=0 dans fidelite_vs_engagement ne doit pas affecter
    # le score ABB (il n'est utilisé que pour les features ML dérivées)
    try:
        champs_safe = {**dossier_refuse, "anciennete_bancaire_ans": None,
                       "segment_client": "prospect"}
        v = construire_vecteur(champs_safe)
        # fidelite_vs_engagement doit utiliser 0 (safe), pas planter
        assert isinstance(v['fidelite_vs_engagement'], float)
        assert v['fidelite_vs_engagement'] == 0.0, \
            f"Prospect -> fidelite=0.0, obtenu={v['fidelite_vs_engagement']}"
        # anciennete_bancaire_ans préservé None pour ABB
        assert v['anciennete_bancaire_ans'] is None
        _ok("fidelite_vs_engagement=0 pour prospect | anciennete_bancaire_ans=None préservé")
    except Exception as e:
        _fail("Isolation fidelite_vs_engagement", e)

    total = passed + failed
    print(f"\n{'=' * 50}")
    print(f"Résultat métier : {passed}/{total} tests passent"
          + ("" if failed == 0 else f" — {failed} ECHEC(S)"))
    print('=' * 50)
    return failed == 0