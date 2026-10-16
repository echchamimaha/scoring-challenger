"""
core/shared_store.py — Pont de données entre app_client et app_conseiller
Sauvegarde chaque scoring dans shared/dossiers.json
"""

import json, os
from datetime import datetime

def _shared_dir():
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    d    = os.path.join(base, 'shared')
    os.makedirs(d, exist_ok=True)
    return d

def _fichier():
    return os.path.join(_shared_dir(), 'dossiers.json')

def _lire():
    try:
        with open(_fichier(), 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []

def _ecrire(data):
    # ── FIX : flush + fsync garantit que le fichier est sur disque
    # avant qu'une autre instance le relise (évite les race conditions)
    with open(_fichier(), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())

def sauvegarder_dossier(dossier_id: str, scoring: dict, champs: dict):
    client  = scoring.get('client', {})
    ml      = scoring.get('ml') or {}
    abb     = scoring.get('abb') or {}
    shap_v  = scoring.get('shap', [])
    raisons = scoring.get('raisons', [])
    sugges  = scoring.get('suggestions', [])

    def s(v):
        if isinstance(v, (int, float, str, bool, type(None))): return v
        return str(v)

    nouveau = {
        'id':           dossier_id,
        'timestamp':    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'heure':        datetime.now().strftime('%H:%M'),
        'date':         datetime.now().strftime('%d/%m/%Y'),
        'decision':     scoring.get('decision', ''),
        'type_credit':  champs.get('type_credit', 'N/A'),
        'montant':      s(client.get('montant_credit_mad', 0)),
        'contact':      champs.get('contact', ''),
        'duree':        s(client.get('duree_credit_mois', 0)),
        'mensualite':   s(client.get('mensualite_estimee', 0)),
        'age':          s(client.get('age_ans', 0)),
        'revenu':       s(client.get('revenu_mensuel_MAD', 0)),
        'ted':          s(client.get('taux_endettement', 0)),
        'rav':          s(client.get('reste_a_vivre', 0)),
        'age_fin':      s(client.get('age_fin_credit', 0)),
        'csp':          s(client.get('csp_abb', 'N/A')),
        'anc_emp':      s(client.get('anciennete_emploi_ans', 0)),
        'anc_banc':     s(client.get('anciennete_bancaire_ans', 0)),
        'proba_ml':     s(ml.get('proba', 0)),
        'decision_ml':  ml.get('decision', 'N/A'),
        'seuil_ml':     s(ml.get('seuil', 0.55)),
        'marge_ml':     s(ml.get('marge', 0)),
        'note_abb':     abb.get('note', 'N/A'),
        'pd_pit':       s(abb.get('pd_pit', 0)),
        'pd_ttc':       s(abb.get('pd_ttc', 0)),
        'score_abb':    s(abb.get('score', 0)),
        'notation_abb': s(abb.get('notation', 0)),
        'shap_vars':    [{'feature': v['feature'],
                          'shap_value': s(v['shap_value']),
                          'direction': v['direction']} for v in shap_v],
        'raisons':      raisons,
        'suggestions':  [{'regle': sg.get('regle','') or sg.get('type',''),
                          'options': sg.get('options',[])} for sg in sugges],
        'detail':       scoring.get('detail', ''),
        'alertes':      scoring.get('alertes', []),
        'traite':       False,
        'decision_conseiller': None,
        'note_interne': '',
        'rappel_heure': None,
    }

    dossiers = _lire()
    idx = next((i for i,d in enumerate(dossiers) if d['id']==dossier_id), None)

    if idx is not None:

        ancien = dossiers[idx]

        nouveau["_lock"] = ancien.get("_lock", {})
        nouveau["historique_actions"] = ancien.get(
            "historique_actions",
            []
        )
        nouveau["messages_chat"] = ancien.get(
            "messages_chat",
            []
        )
        nouveau["escalade"] = ancien.get(
            "escalade",
            False
        )
        nouveau["escalade_motif"] = ancien.get(
            "escalade_motif",
            ""
        )
        nouveau["escalade_par"] = ancien.get(
            "escalade_par",
            ""
        )
        nouveau["escalade_date"] = ancien.get(
            "escalade_date",
            ""
        )

        dossiers[idx] = nouveau

    else:
        dossiers.insert(0, nouveau)

    _ecrire(dossiers)

def charger_dossiers() -> list:
    return _lire()

def mettre_a_jour_dossier(dossier_id: str, updates: dict):
    dossiers = _lire()
    for d in dossiers:
        if d['id'] == dossier_id:
            d.update(updates)
            break
    _ecrire(dossiers)

def ajouter_action(dossier_id: str, action: str, conseiller: str, motif: str = ""):
    """Ajoute une entrée dans l'historique des actions d'un dossier."""
    dossiers = _lire()
    for d in dossiers:
        if d['id'] == dossier_id:
            historique = d.get('historique_actions', [])
            historique.append({
                'timestamp':  datetime.now().strftime('%d/%m/%Y %H:%M'),
                'conseiller': conseiller,
                'action':     action,
                'motif':      motif,
            })
            d['historique_actions'] = historique
            break
    _ecrire(dossiers)


def escalader_dossier(dossier_id: str, motif: str, conseiller: str):
    """Escalade un dossier vers le superviseur."""
    dossiers = _lire()
    for d in dossiers:
        if d['id'] == dossier_id:
            d['escalade']       = True
            d['escalade_motif'] = motif
            d['escalade_par']   = conseiller
            d['escalade_date']  = datetime.now().strftime('%d/%m/%Y %H:%M')
            break
    _ecrire(dossiers)

def sauvegarder_conversation(dossier_id: str, messages: list):
    """Sauvegarde l'historique de conversation dans le dossier."""
    dossiers = _lire()
    for d in dossiers:
        if d['id'] == dossier_id:
            d['messages_chat'] = [
                {
                    'role':    m.get('role', ''),
                    'content': m.get('content', ''),
                    'time':    m.get('time', datetime.now().strftime('%H:%M')),
                }
                for m in messages
            ]
            break
    _ecrire(dossiers)

def verrouiller_dossier(dossier_id: str, conseiller_id: str, conseiller_nom: str):
    """Verrouille un dossier lorsqu'un conseiller l'ouvre."""
    dossiers = _lire()

    for d in dossiers:
        if d['id'] == dossier_id:
            lock = d.get('_lock', {})

            if (
                lock.get('conseiller_id')
                and lock['conseiller_id'] != conseiller_id
            ):
                try:
                    ts = datetime.strptime(lock['depuis'], '%Y-%m-%d %H:%M:%S')
                    diff = (datetime.now() - ts).total_seconds()
                    if diff < 1800:
                        return False, lock
                except Exception:
                    pass

            d['_lock'] = {
                'conseiller_id':  conseiller_id,
                'conseiller_nom': conseiller_nom,
                'depuis':         datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
            break

    _ecrire(dossiers)
    return True, {}

def deverrouiller_dossier(dossier_id: str, conseiller_id: str):
    """Libère un verrou."""
    dossiers = _lire()

    for d in dossiers:
        if d['id'] == dossier_id:
            if d.get('_lock', {}).get('conseiller_id') == conseiller_id:
                d['_lock'] = {}
            break

    _ecrire(dossiers)

def lire_verrou(dossier_id: str) -> dict:
    """Retourne le verrou actuel d'un seul dossier."""
    dossiers = _lire()

    for d in dossiers:
        if d['id'] == dossier_id:
            lock = d.get('_lock', {})
            if not lock:
                return {}
            try:
                ts = datetime.strptime(lock['depuis'], '%Y-%m-%d %H:%M:%S')
                if (datetime.now() - ts).total_seconds() > 1800:
                    return {}
            except Exception:
                return {}
            return lock

    return {}

def lire_tous_verrous() -> dict:
    """Retourne {dossier_id: lock} en une seule lecture fichier.
    Utilisé par le dashboard pour éviter N lectures pour N dossiers."""
    dossiers = _lire()
    result = {}
    now = datetime.now()
    for d in dossiers:
        lock = d.get('_lock', {})
        if not lock:
            continue
        try:
            ts = datetime.strptime(lock['depuis'], '%Y-%m-%d %H:%M:%S')
            if (now - ts).total_seconds() < 1800:
                result[d['id']] = lock
        except Exception:
            pass
    return result

def forcer_verrou(dossier_id: str, conseiller_id: str, conseiller_nom: str):
    """Force le verrou même si déjà pris par quelqu'un d'autre (Prendre la main)."""
    dossiers = _lire()
    for d in dossiers:
        if d['id'] == dossier_id:
            d['_lock'] = {
                'conseiller_id':  conseiller_id,
                'conseiller_nom': conseiller_nom,
                'depuis':         datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
            break
    _ecrire(dossiers)