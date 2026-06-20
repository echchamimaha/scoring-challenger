# -*- coding: utf-8 -*-
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.getcwd())

import core.groq_api as api

_orig_groq = api._appel_groq_http
def _debug_groq(msgs, key):
    sys.stdout.write(f"[GROQ] nb_msgs={len(msgs)} sys_len={len(msgs[0]['content'])}\n")
    sys.stdout.flush()
    r = _orig_groq(msgs, key)
    sys.stdout.write(f"[GROQ] retour: {repr(r[:80]) if r else 'None'}\n")
    sys.stdout.flush()
    return r
api._appel_groq_http = _debug_groq

_orig_filter = api.filtrer_reponse
def _debug_filter(rep, lang):
    r = _orig_filter(rep, lang)
    sys.stdout.write(f"[FILTER] in={len(rep)} out={len(r) if r else 'None'}\n")
    sys.stdout.flush()
    return r
api.filtrer_reponse = _debug_filter

_orig_coh = api.verifier_coherence_reponse
def _debug_coh(rep, statut):
    r = _orig_coh(rep, statut)
    sys.stdout.write(f"[COHER] statut={statut} ok={r}\n")
    sys.stdout.flush()
    return r
api.verifier_coherence_reponse = _debug_coh

_orig_lang = api._is_wrong_language
def _debug_lang(text, expected):
    r = _orig_lang(text, expected)
    sys.stdout.write(f"[LANG] expected={expected} wrong={r}\n")
    sys.stdout.flush()
    return r
api._is_wrong_language = _debug_lang

data = {
    "montant_credit_mad": 60000, "revenu_mensuel_MAD": 8000,
    "taux_endettement": 0.285, "mensualite_calculee": 1900,
    "duree_credit_mois": 36, "age_ans": 35, "anciennete_emploi_ans": 4.5,
    "anciennete_bancaire_ans": 3.0, "reste_a_vivre": 4700,
    "note_abb": "BB+", "_proba_ml": 0.72,
    "motifs_decision_human": ["Historique solide"], "_raisons": ["EXT_SOURCE_MEAN"],
}
shap = [{"feature": "EXT_SOURCE_MEAN", "shap_value": 0.45, "direction": "PROTECTEUR"}]

sys.stdout.write("=== TEST C2 : ACCORD / peut-on encore etre refuse ===\n")
try:
    res = api.repondre(
        message="Est-ce que je peux encore etre refuse apres ca ?",
        historique=[], decision="ACCORD",
        variables_critiques=shap, client_data=data,
        langue_override="fr",
    )
    sys.stdout.write(f"RESULTAT: {res}\n")
except Exception as e:
    sys.stdout.write(f"EXCEPTION in repondre: {type(e).__name__}: {e}\n")
    import traceback
    traceback.print_exc(file=sys.stdout)
