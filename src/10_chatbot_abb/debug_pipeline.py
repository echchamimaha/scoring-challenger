# -*- coding: utf-8 -*-
"""
debug_pipeline.py — Trace bout en bout UNE question
Usage : python debug_pipeline.py  (depuis src/10_chatbot_abb/)

Affiche exactement :
  1. Intent detecte
  2. RAG execute ? top-3 chunks + scores
  3. Contexte injecte dans le prompt
  4. Prompt complet envoye a Groq
  5. Reponse brute Groq
  6. Controle qualite / anti-repetition
  7. Fallback declenche ? pourquoi
  8. Reponse finale
"""

import io, sys, json, time, os, textwrap
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "chatbot_abb"))

# ─── Question a tracer ────────────────────────────────────────────────────────
QUESTION = "Quelles sont les conditions pour avoir un chequier ?"

# ─── Client fictif (simule un dossier ALERTE standard) ────────────────────────
MOCK_CLIENT = {
    "montant_credit_mad":  200_000,
    "revenu_mensuel_MAD":  9_500,
    "taux_endettement":    0.487,
    "reste_a_vivre":       1_150,
    "mensualite_estimee":  3_800,
    "duree_credit_mois":   60,
    "age_ans":             38,
    "age_fin_credit":      43,
    "anciennete_emploi_ans": 2.5,
    "anciennete_bancaire_ans": 1.2,
    "EXT_SOURCE_MEAN":     0.58,
    "type_credit":         "consommation",
    "dossier_id":          "DBG-2026-001",
    "_proba_ml":           0.43,
    "_raisons":            ["taux_endettement", "reste_a_vivre"],
    "_decision":           "ALERTE",
    "note_abb":            "B+",
    "historique_abb":      "profil a surveiller",
    "motifs_decision_human": ["Taux d'endettement depasse 40%", "Reste a vivre insuffisant"],
    "docs_uploades":       [],
}

MOCK_DECISION = "ALERTE"
MOCK_SHAP = [
    {"feature": "taux_endettement",    "shap_value": 0.31, "direction": "RISQUE"},
    {"feature": "reste_a_vivre",       "shap_value": 0.22, "direction": "RISQUE"},
    {"feature": "anciennete_emploi_ans","shap_value": 0.18, "direction": "RISQUE"},
    {"feature": "EXT_SOURCE_MEAN",     "shap_value": -0.15, "direction": "PROTECTEUR"},
]
MOCK_DOCS = {
    "base": ["CIN original", "3 derniers bulletins de salaire", "Attestation de travail"],
    "specifiques": ["Compromis de vente ou devis"],
    "tous": ["CIN original", "3 derniers bulletins de salaire", "Attestation de travail",
             "Compromis de vente ou devis"],
}
MOCK_HIST = []  # premiere question, pas d'historique

# ─────────────────────────────────────────────────────────────────────────────
SEP  = "=" * 72
SEP2 = "-" * 72

def hdr(n, titre):
    print(f"\n{SEP}")
    print(f"  ETAPE {n} : {titre}")
    print(SEP)

def box(label, content, max_chars=2000):
    print(f"\n  [{label}]")
    txt = str(content)
    if len(txt) > max_chars:
        txt = txt[:max_chars] + f"\n  ... [tronque a {max_chars} chars sur {len(str(content))}]"
    for line in txt.splitlines():
        print(f"    {line}")

# =============================================================================
print(f"\n{'#'*72}")
print(f"  DEBUG PIPELINE — question : {QUESTION!r}")
print(f"{'#'*72}")

# ─────────────────────────────────────────────────────────────────────────────
# ETAPE 1 : DETECTION LANGUE + INTENT
# ─────────────────────────────────────────────────────────────────────────────
hdr(1, "INTENT DETECTE (conversation_manager)")

from core.detecter_langue import detecter_langue_chat
lang = detecter_langue_chat(QUESTION)
print(f"  Langue detectee          : {lang!r}")

intent_early = None
try:
    from core.conversation_manager import get_manager, ConversationManager
    _cm = get_manager()
    intent_early = _cm._detecter_intent(QUESTION.lower())
    print(f"  Intent (conversation_mgr): {intent_early!r}")
except Exception as e:
    print(f"  ERREUR conversation_mgr  : {e}")

# Aussi via fallback_engine classifier
try:
    from core.fallback_engine import classifier_intention
    intent_fb = classifier_intention(QUESTION)
    print(f"  Intent (fallback_engine) : {intent_fb!r}")
    _CREDIT_INTENTS = {'upload_confirm','explication','simulation','document',
                       'rappel','delai','accord_docs'}
    print(f"  Dans _CREDIT_INTENTS     : {intent_fb in _CREDIT_INTENTS}")
except Exception as e:
    print(f"  ERREUR fallback intent   : {e}")

# ─────────────────────────────────────────────────────────────────────────────
# ETAPE 2 : RAG EXECUTE
# ─────────────────────────────────────────────────────────────────────────────
hdr(2, "RAG — RECHERCHE VECTORIELLE")

rag_result = None
try:
    from core.rag_engine import RAGEngine
    t0 = time.time()
    print("  Chargement RAGEngine...", end=" ", flush=True)
    rag = RAGEngine()
    print(f"OK ({time.time()-t0:.1f}s) — {rag.collection.count() if rag.collection else 0} chunks")

    # Appel avec n_resultats=5 (ce que groq_api utilise)
    t1 = time.time()
    rag_result = rag.rechercher_avec_sources(QUESTION, n_resultats=5)
    print(f"  Recherche vectorielle    : {time.time()-t1:.3f}s")
    print(f"  Confidence (top-1)       : {rag_result.get('confidence', 0):.3f}")
    print(f"  Low-conf flag            : {rag_result.get('low_conf', True)}")
    print(f"  Sources retournees       : {rag_result.get('sources', [])}")

    # Afficher top-3 chunks avec scores bruts
    print(f"\n  TOP-3 CHUNKS (avec scores bruts) :")
    raw = rag.collection.query(
        query_texts=[QUESTION],
        n_results=min(5, rag.collection.count()),
        include=['documents', 'metadatas', 'distances']
    )
    docs_raw      = raw.get('documents', [[]])[0]
    metas_raw     = raw.get('metadatas',  [[]])[0]
    distances_raw = raw.get('distances',  [[]])[0]

    for i, (doc, meta, dist) in enumerate(zip(docs_raw, metas_raw, distances_raw), 1):
        sim = max(0, 1 - dist / 2)
        src = meta.get('source', '?')
        passed = "PASSE seuil 0.40" if sim >= 0.40 else "BLOQUE seuil 0.40"
        print(f"\n  Chunk #{i} | source={src} | dist={dist:.4f} | sim={sim:.4f} | {passed}")
        snippet = doc[:200].replace('\n', ' ')
        print(f"    Texte : {snippet}...")

except Exception as e:
    import traceback
    print(f"  ERREUR RAG               : {e}")
    traceback.print_exc()

# ─────────────────────────────────────────────────────────────────────────────
# ETAPE 3 : CONTEXTE INJECTE DANS LE PROMPT
# ─────────────────────────────────────────────────────────────────────────────
hdr(3, "CONTEXTE CONSTRUIT POUR LE LLM")

ctx_rag      = rag_result.get('contexte', '') if rag_result else ''
rag_conf     = rag_result.get('confidence', 0) if rag_result else 0
ctx_manager  = ""

try:
    from core.conversation_manager import (
        ConversationManager, AGENCES, construire_system_prompt
    )
    _cm2    = ConversationManager()
    analyse = _cm2.analyser(QUESTION, MOCK_HIST, MOCK_DECISION)
    ctx_manager = construire_system_prompt(analyse, MOCK_DECISION, MOCK_CLIENT, lang, MOCK_DOCS)
    print(f"  Intent analyse()         : {analyse.get('intent')!r}")
    print(f"  RDV state                : {analyse.get('rdv_state')!r}")
    print(f"  Escalade                 : {analyse.get('escalade')!r}")
    print(f"  Already said             : {analyse.get('already_said')}")
    box("ctx_manager (system prompt supplementaire)", ctx_manager, 800)
except Exception as e:
    print(f"  ERREUR ctx_manager       : {e}")

try:
    from core.groq_api import _construire_contexte
    ctx_client = _construire_contexte(
        MOCK_DECISION, MOCK_SHAP, MOCK_CLIENT, MOCK_DOCS, ctx_rag, lang
    )
    box("ctx_client (dossier client injecte)", ctx_client, 1000)
except Exception as e:
    print(f"  ERREUR _construire_contexte: {e}")

print(f"\n  RAG confidence           : {rag_conf:.3f}")
print(f"  Seuil injection RAG      : 0.35")
print(f"  RAG injecte dans prompt  : {'OUI' if rag_conf >= 0.35 else 'NON (sous seuil)'}")
print(f"  Len ctx_rag              : {len(ctx_rag)} chars")

# ─────────────────────────────────────────────────────────────────────────────
# ETAPE 4 : PROMPT COMPLET ENVOYE A GROQ (interception)
# ─────────────────────────────────────────────────────────────────────────────
hdr(4, "PROMPT COMPLET ENVOYE A GROQ (interception httpx)")

captured_request  = {}
captured_response = {}

import httpx as _httpx_orig
_original_post = _httpx_orig.post

def _intercepting_post(url, **kwargs):
    """Capture la requete avant envoi, puis laisse passer."""
    if 'groq.com' in url or 'openrouter.ai' in url:
        body = kwargs.get('json', {})
        captured_request['url']      = url
        captured_request['messages'] = body.get('messages', [])
        captured_request['model']    = body.get('model', '?')
        captured_request['max_tokens'] = body.get('max_tokens', '?')
        captured_request['temp']     = body.get('temperature', '?')

    resp = _original_post(url, **kwargs)

    if 'groq.com' in url or 'openrouter.ai' in url:
        try:
            data = resp.json()
            captured_response['status'] = resp.status_code
            if 'choices' in data and data['choices']:
                captured_response['text'] = data['choices'][0]['message']['content']
            elif 'error' in data:
                captured_response['error'] = data['error']
        except Exception:
            captured_response['raw_status'] = resp.status_code
    return resp

_httpx_orig.post = _intercepting_post

# Appel reel au pipeline groq_api.repondre()
groq_result = None
try:
    from core.groq_api import repondre as groq_rep
    print("  Appel groq_api.repondre()...")
    t_groq = time.time()
    groq_result = groq_rep(
        message             = QUESTION,
        historique          = MOCK_HIST,
        decision            = MOCK_DECISION,
        variables_critiques = MOCK_SHAP,
        client_data         = MOCK_CLIENT,
        documents_requis    = MOCK_DOCS,
        contexte_rag        = ctx_rag,
        langue_override     = lang,
    )
    print(f"  Duree appel              : {time.time()-t_groq:.2f}s")
    print(f"  Source reponse           : {groq_result.get('source', '?') if groq_result else 'None'}")
except Exception as e:
    import traceback
    print(f"  ERREUR groq_rep          : {e}")
    traceback.print_exc()

_httpx_orig.post = _original_post  # restaurer

# Afficher la requete interceptee
if captured_request:
    msgs = captured_request.get('messages', [])
    print(f"\n  API endpoint             : {captured_request.get('url', '?')}")
    print(f"  Modele                   : {captured_request.get('model', '?')}")
    print(f"  max_tokens               : {captured_request.get('max_tokens', '?')}")
    print(f"  temperature              : {captured_request.get('temp', '?')}")
    print(f"  Nombre de messages       : {len(msgs)}")
    for i, m in enumerate(msgs):
        role = m.get('role', '?')
        content = m.get('content', '')
        print(f"\n  MESSAGE #{i} role={role!r} ({len(content)} chars)")
        # Afficher le system prompt complet
        if role == 'system':
            box(f"SYSTEM PROMPT COMPLET", content, 3000)
        else:
            box(f"content", content, 400)
else:
    print("  AUCUNE requete HTTP capturee (Groq non appele ou erreur avant HTTP)")

# ─────────────────────────────────────────────────────────────────────────────
# ETAPE 5 : REPONSE BRUTE GROQ
# ─────────────────────────────────────────────────────────────────────────────
hdr(5, "REPONSE BRUTE GROQ / OPENROUTER")

if captured_response:
    print(f"  HTTP status              : {captured_response.get('status', '?')}")
    if 'error' in captured_response:
        print(f"  ERREUR API               : {captured_response['error']}")
    elif 'text' in captured_response:
        box("REPONSE BRUTE LLM", captured_response['text'], 1500)
    else:
        print(f"  raw_status               : {captured_response.get('raw_status', '?')}")
else:
    print("  Aucune reponse HTTP capturee")

if groq_result:
    box("groq_result dict", json.dumps({k: str(v)[:200] for k,v in groq_result.items()}, ensure_ascii=False), 600)

# ─────────────────────────────────────────────────────────────────────────────
# ETAPE 6 : CONTROLE QUALITE / ANTI-REPETITION
# ─────────────────────────────────────────────────────────────────────────────
hdr(6, "CONTROLE QUALITE + ANTI-REPETITION")

rep = groq_result.get('reponse') if groq_result else None
print(f"  groq_result['reponse']   : {repr(rep[:100]) if rep else 'None'}")

if rep:
    # Verifier _is_meta
    try:
        from ui.helpers import _is_quality_ok, _is_meta
        quality = _is_quality_ok(rep, intent_early or "general", lang)
        is_meta = _is_meta(rep)
        print(f"  _is_quality_ok()         : {quality} (3=OK, 2=vague, 1=mauvais)")
        print(f"  _is_meta()               : {is_meta}")
    except Exception as e:
        # helpers requires streamlit — tenter sans
        print(f"  _is_quality_ok/meta      : non testable ({e})")

    # Placeholder check
    import re as _re_lc
    has_placeholder = bool(_re_lc.search(r'\[(?:X|montant|revenu|taux|duree)\]', rep, _re_lc.IGNORECASE))
    too_short = len(rep.strip()) < 30
    print(f"  Placeholder non resolu   : {has_placeholder}")
    print(f"  Trop courte (<30 chars)  : {too_short}")
    print(f"  Force fallback           : {has_placeholder or too_short}")

    # darija_safety filtrer_reponse
    try:
        from core.darija_safety import filtrer_reponse
        rep_filtered = filtrer_reponse(rep, lang)
        if rep_filtered != rep:
            print(f"  darija_safety modifie la reponse !")
            box("Reponse apres filtrer_reponse()", rep_filtered, 600)
        else:
            print(f"  darija_safety             : aucune modification")
    except Exception as e:
        print(f"  darija_safety            : {e}")
else:
    print("  Pas de reponse LLM -> force fallback")

# ─────────────────────────────────────────────────────────────────────────────
# ETAPE 7 : FALLBACK - POURQUOI ?
# ─────────────────────────────────────────────────────────────────────────────
hdr(7, "FALLBACK — ANALYSE")

if rep:
    print("  Fallback declenche       : NON (reponse LLM valide)")
else:
    print("  Fallback declenche       : OUI")
    print()
    print("  Raisons possibles :")

    if not captured_request:
        print("    [A] Groq jamais appele — erreur Python avant HTTP")
    if captured_response.get('status', 200) != 200:
        print(f"    [B] HTTP {captured_response.get('status')} — quota depasse ou cle invalide")
    if captured_response.get('error'):
        print(f"    [C] Erreur API : {captured_response.get('error')}")
    if rep is None and groq_result is not None:
        print(f"    [D] groq_result existe mais reponse=None ou filtree")
    if not groq_result:
        print(f"    [E] groq_result=None — exception dans groq_api.repondre()")

    print()
    print("  Simulation fallback_engine.generer_reponse() :")
    try:
        from core.fallback_engine import FallbackEngine
        fb = FallbackEngine()
        fb_rep = fb.generer_reponse(
            message             = QUESTION,
            decision            = MOCK_DECISION,
            variables_critiques = MOCK_SHAP,
            client_data         = MOCK_CLIENT,
            documents_requis    = MOCK_DOCS,
            langue_override     = lang,
        )
        box("Reponse fallback_engine", fb_rep, 600)
    except Exception as e:
        print(f"  ERREUR fallback_engine   : {e}")

# ─────────────────────────────────────────────────────────────────────────────
# ETAPE 8 : REPONSE ANTI-REPETITION (darija_safety)
# ─────────────────────────────────────────────────────────────────────────────
hdr(8, "ANTI-REPETITION (darija_safety)")

try:
    from core.darija_safety import filtrer_reponse, simplifier_proba, simplifier_note_abb
    # Test avec une reponse contenant des elements bloques
    _test_rep = groq_result.get('reponse', '') if groq_result else ''
    if _test_rep:
        _filtered = filtrer_reponse(_test_rep, lang)
        if _filtered == _test_rep:
            print("  Anti-repetition          : aucun element tue")
        else:
            print("  Anti-repetition          : des elements ont ete supprimes/modifies")
            box("Avant", _test_rep[:400], 400)
            box("Apres", _filtered[:400], 400)
    else:
        print("  Pas de reponse a analyser")
except Exception as e:
    print(f"  ERREUR darija_safety     : {e}")

# ─────────────────────────────────────────────────────────────────────────────
# ETAPE 9 : REPONSE FINALE
# ─────────────────────────────────────────────────────────────────────────────
hdr(9, "REPONSE FINALE (ce que voit l'utilisateur)")

final_rep = None
if groq_result and groq_result.get('reponse'):
    from core.darija_safety import filtrer_reponse as _fr
    final_rep = _fr(groq_result['reponse'], lang)
    source    = groq_result.get('source', '?')
    print(f"  Source                   : {source}")
else:
    # Fallback
    try:
        from core.fallback_engine import FallbackEngine
        fb = FallbackEngine()
        final_rep = fb.generer_reponse(
            message             = QUESTION,
            decision            = MOCK_DECISION,
            variables_critiques = MOCK_SHAP,
            client_data         = MOCK_CLIENT,
            documents_requis    = MOCK_DOCS,
            langue_override     = lang,
        )
        source = "fallback_local"
        print(f"  Source                   : {source}")
    except Exception as e:
        final_rep = f"[ERREUR fallback: {e}]"
        source = "erreur"

if final_rep:
    print(f"  Longueur reponse         : {len(final_rep)} chars")
    box("REPONSE FINALE", final_rep, 2000)
else:
    print("  REPONSE VIDE — rien a afficher")

# ─────────────────────────────────────────────────────────────────────────────
# RECAPITULATIF
# ─────────────────────────────────────────────────────────────────────────────
print(f"\n{'#'*72}")
print("  RECAP PIPELINE")
print(f"{'#'*72}")
print(f"  Question                 : {QUESTION!r}")
print(f"  Langue detectee          : {lang}")
print(f"  Intent (conv_manager)    : {intent_early}")
print(f"  RAG confidence           : {rag_result.get('confidence', 0):.3f}" if rag_result else "  RAG                      : ERREUR")
print(f"  RAG sources              : {rag_result.get('sources', [])}" if rag_result else "")
print(f"  Handler special fire     : {'OUI -> info_chequier' if intent_early == 'info_chequier' else ('OUI -> ' + str(intent_early)) if intent_early else 'NON'}")
print(f"  Groq appele              : {'OUI' if captured_request else 'NON'}")
print(f"  Reponse LLM              : {'OUI (' + str(len(groq_result.get('reponse',''))) + ' chars)' if groq_result and groq_result.get('reponse') else 'NON'}")
print(f"  Fallback utilise         : {'NON' if groq_result and groq_result.get('reponse') else 'OUI'}")
print(f"  Source finale            : {groq_result.get('source', 'fallback') if groq_result else 'fallback'}")
print()
