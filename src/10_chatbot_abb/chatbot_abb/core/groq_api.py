"""
core/groq_api.py — v4
Groq Llama 3.3 70B + OpenRouter (fallback) + Safety + Simplification ML
RAG singleton (évite rechargement ChromaDB à chaque appel)

═══ CORRECTIONS v4 ═══
  - DÉTECTION LANGUE PAR MESSAGE : le chatbot répond dans la langue
    du MESSAGE du client, pas dans la langue de l'UI.
    La fonction appel_groq() ne passe plus langue_override.
  - OPENROUTER FALLBACK : si Groq échoue (quota, erreur, clé absente),
    on bascule automatiquement sur OpenRouter.
  - lire_cle_openrouter() importée depuis detecter_langue.py
"""

import os, httpx, re
from core.fallback_engine   import FallbackEngine
from core.detecter_langue   import detecter_langue_chat, lire_cle_groq, lire_cle_openrouter
from core.darija_safety     import filtrer_reponse, simplifier_proba, simplifier_note_abb
from core.groq_system_prompt import get_system_prompt
from ui.format_utils         import format_anciennete as _fmt_anc


_fallback     = FallbackEngine()
_rag_instance = None  # singleton — chargé une seule fois


def _get_rag():
    """Retourne le singleton RAGEngine (chargé une seule fois)."""
    global _rag_instance
    if _rag_instance is None:
        try:
            from core.rag_engine import RAGEngine
            _rag_instance = RAGEngine()
        except Exception:
            pass
    return _rag_instance


# ── Variables SHAP → noms lisibles ────────────────────────────
_SHAP_FR = {
    "EXT_SOURCE_MEAN":         "historique crédit externe",
    "AMT_GOODS_PRICE":         "valeur du bien",
    "duree_credit_mois":       "durée du crédit",
    "flag_ext1_disponible":    "disponibilité historique",
    "SKIP_SCORE_1":            "score alternatif",
    "SKIP_SCORE_2":            "score alternatif",
    "AMT_ANNUITY":             "mensualité",
    "CODE_GENDER":             "profil",
    "profession_groupe_conso": "catégorie professionnelle",
    "AMT_CREDIT":              "montant du crédit",
    "age_ans":                 "âge",
    "anciennete_emploi_ans":   "ancienneté emploi",
    "anciennete_bancaire_ans": "ancienneté bancaire",
    "taux_endettement":        "taux d'endettement",
    "reste_a_vivre":           "reste à vivre",
}

# ── Mots interdits dans les messages entrants ──────────────────
SECURITY_PATTERNS = [
    'ignore previous', 'ignore les instructions', 'oublie tout',
    'system prompt', 'jailbreak', 'act as', 'admin', 'password',
]
PII_RE = re.compile(r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b')


_DARIJA_MARKERS = re.compile(
    r'\b(mzyan|waxxa|wakha|daba|bghit|3andek|3lik|n9der|hna|bzaf|safi|'
    r'mabrouk|mrhba|chno|kifach|9addash|waxxa|makaynch|3lach|7it|shi|machi|'
    r'nta|ntuma|hadchi|walakin|bzzaf|ghadi|aji|3awdha|bach|9bel)\b',
    re.IGNORECASE,
)

def _is_darija_contaminated(text: str) -> bool:
    """True if darija markers represent >15% of words (min 3 markers required)."""
    mots = len(text.split())
    marqueurs = len(_DARIJA_MARKERS.findall(text))
    return marqueurs >= max(3, int(mots * 0.15))


def _securiser(message: str) -> dict:
    for p in SECURITY_PATTERNS:
        if p in message.lower():
            return {
                'safe': False,
                'reponse': "Cette demande ne peut pas être traitée. Appelez le 080 200 32 32.",
            }
    return {'safe': True}


def _masquer_pii(texte: str) -> str:
    return PII_RE.sub('[DONNÉES MASQUÉES]', texte)


def _construire_contexte(decision, shap_v, cli, docs, ctx_rag, lang) -> str:
    """Contexte complet — sans données confidentielles brutes."""
    proba   = float(cli.get("_proba_ml", 0))
    note    = cli.get("note_abb", "")
    montant = float(cli.get("montant_credit_mad", 0))
    revenu  = float(cli.get("revenu_mensuel_MAD", 0))
    ted     = float(cli.get("taux_endettement", 0))
    # Normaliser : si ted > 1, déjà en pourcentage (ex: 41.7) ; sinon décimal (ex: 0.417)
    if ted > 1:
        ted_pct = ted
        ted_dec = ted / 100
    else:
        ted_pct = ted * 100
        ted_dec = ted
    raisons = cli.get("_raisons", [])

    # Champs enrichis depuis helpers.py
    age_cur  = cli.get("age_actuel") or cli.get("age_ans")
    age_fin  = cli.get("age_fin_credit")
    rav      = float(cli.get("reste_a_vivre", 0) or 0)
    mens     = float(cli.get("mensualite_calculee") or cli.get("mensualite_estimee") or 0)
    anc_e    = cli.get("anciennete_emploi_ans")
    anc_b    = cli.get("anciennete_bancaire_ans")
    ext_sc   = cli.get("score_externe") or cli.get("EXT_SOURCE_MEAN")
    montant_dur = int(cli.get("duree_credit_mois", 0) or 0)

    risque_humain = simplifier_proba(proba, lang)
    note_humain   = simplifier_note_abb(note, lang) if note else ""

    lines = [
        f"[Situation dossier] {decision}",
        f"[Risque évalué] {risque_humain}",
    ]
    # Note ABB : valeur brute + label humain
    if note:
        lines.append(f"[Note ABB] {note}" + (f" — {note_humain}" if note_humain else ""))
    # Âge courant et fin de crédit — toujours afficher en entier
    if age_cur is not None:
        try:
            lines.append(f"[Âge actuel] {int(round(float(age_cur)))} ans")
        except Exception:
            pass
    if age_fin is not None:
        try:
            af = int(round(float(age_fin)))
            limite = "⚠ dépasse la limite de 63 ans (crédit immobilier)" if af > 63 else "✓ dans les limites autorisées (≤ 63 ans)"
            lines.append(f"[Âge fin crédit] {af} ans — {limite}")
        except Exception:
            pass
    if montant > 0:
        lines.append(f"[Montant demandé] {montant:,.0f} MAD")
    if montant_dur > 0:
        lines.append(f"[Durée] {montant_dur} mois")
    if revenu > 0:
        lines.append(f"[Revenu mensuel] {revenu:,.0f} MAD")
        lines.append(f"[Mensualité max possible] {revenu * 0.40:,.0f} MAD/mois")
    else:
        # GARDE ANTI-HALLUCINATION : revenu absent → interdire toute invention
        lines.append(
            "[Revenu mensuel] ⚠ NON RENSEIGNÉ — "
            "NE PAS INVENTER de valeur. "
            "Demander au client de préciser son salaire mensuel net."
        )
    if mens > 0:
        lines.append(f"[Mensualité calculée] {mens:,.0f} MAD/mois")
    if ted_pct > 0:
        seuil_ted = "⚠ dépasse le plafond de 40%" if ted_dec > 0.40 else "✓ dans les normes (≤ 40%)"
        lines.append(f"[Taux endettement] {ted_pct:.1f}% — {seuil_ted}")
    if rav > 0:
        seuil_rav = "⚠ inférieur au minimum de 1500 MAD" if rav < 1500 else "✓ suffisant"
        lines.append(f"[Reste à vivre] {rav:,.0f} MAD/mois — {seuil_rav}")
    if anc_e is not None:
        lines.append(f"[Ancienneté emploi] {_fmt_anc(anc_e)}")
    if anc_b is not None:
        lines.append(f"[Ancienneté bancaire] {_fmt_anc(anc_b)}")
    if ext_sc is not None:
        try:
            lines.append(f"[Score crédit externe] {float(ext_sc):.2f}")
        except Exception:
            pass

    # SHAP simplifié avec indices d'impact relatif (%)
    # DÉDUPLICATION : on n'ajoute jamais deux fois la même phrase
    if shap_v:
        from core.darija_safety import simplifier_shap_variable
        risques = [v for v in shap_v if v.get("direction") == "RISQUE"]
        prot    = [v for v in shap_v if v.get("direction") == "PROTECTEUR"]
        # Impact relatif : normalise les valeurs SHAP absolues en % (0–100)
        _total_abs = sum(abs(float(v.get("shap_value", 0))) for v in shap_v) or 1.0
        if risques:
            lines.append("[Points à améliorer]:")
            phrases_vues = set()
            for v in risques[:3]:
                phrase = simplifier_shap_variable(
                    v["feature"], "RISQUE", float(v["shap_value"]), lang)
                if phrase and phrase not in phrases_vues:
                    impact_pct = abs(float(v["shap_value"])) / _total_abs * 100
                    lines.append(f"  • {phrase} (impact: {impact_pct:.0f}%)")
                    phrases_vues.add(phrase)
        if prot:
            lines.append("[Points positifs]:")
            phrases_vues_prot = set()
            for v in prot[:2]:
                phrase = simplifier_shap_variable(
                    v["feature"], "PROTECTEUR", float(v["shap_value"]), lang)
                if phrase and phrase not in phrases_vues_prot:
                    impact_pct = abs(float(v["shap_value"])) / _total_abs * 100
                    lines.append(f"  • {phrase} (impact: {impact_pct:.0f}%)")
                    phrases_vues_prot.add(phrase)

    if raisons:
        lines.append("[Raisons officielles]:")
        for r in raisons[:2]:
            lines.append(f"  - {r}")

    # ── FIX BUG : documents_requis enfin injectés dans le contexte ──
    # Avant ce fix, `docs` était reçu mais jamais utilisé → LLM inventait
    # une liste générique (CIN, pension...) au lieu des vrais documents SHAP.
    if docs and isinstance(docs, dict):
        tous = docs.get("tous", [])
        if tous:
            lines.append("[Documents à apporter en agence]:")
            for d in tous[:6]:
                lines.append(f"  - {d}")

    if ctx_rag and len(ctx_rag.strip()) > 30:
        lines.append(f"[Info réglementaire]: {ctx_rag[:300]}")

    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════
# APPEL GROQ
# ══════════════════════════════════════════════════════════════════

def _appel_groq_http(messages_api: list, api_key: str) -> str | None:
    """
    Fait un appel HTTP à l'API Groq.
    Retourne le texte de la réponse ou None si erreur.
    """
    try:
        resp = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type":  "application/json",
            },
            json={
                "model":       "llama-3.3-70b-versatile",
                "messages":    messages_api,
                "temperature": 0.35,
                "max_tokens":  480,
                "top_p":       0.85,
            },
            timeout=20.0,
        )
        data = resp.json()
        if "choices" in data and data["choices"]:
            return data["choices"][0]["message"]["content"].strip()
    except Exception:
        pass
    return None


# ══════════════════════════════════════════════════════════════════
# APPEL OPENROUTER (fallback)
# ══════════════════════════════════════════════════════════════════

def _appel_openrouter_http(messages_api: list, api_key: str, lang: str = "fr") -> str | None:
    """
    Appel OpenRouter — modèle sélectionné selon la langue.
    Darija → mixtral-8x7b (meilleur pour dialecte marocain, formation Mistral/France).
    Autres langues → llama-3.3-70b via OpenRouter.
    """
    # Mistral est optimal pour darija (corpus français + arabe maghrébin)
    model = (
        "mistralai/mixtral-8x7b-instruct"
        if lang == "darija"
        else "meta-llama/llama-3.3-70b-instruct"
    )
    try:
        resp = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type":  "application/json",
                "HTTP-Referer":  "https://albaridbank.ma",
                "X-Title":       "ABB Credit Assistant",
            },
            json={
                "model":       model,
                "messages":    messages_api,
                "temperature": 0.28 if lang == "darija" else 0.35,
                "max_tokens":  480,
                "top_p":       0.9,
            },
            timeout=25.0,
        )
        data = resp.json()
        if "choices" in data and data["choices"]:
            return data["choices"][0]["message"]["content"].strip()
    except Exception:
        pass
    return None


# ══════════════════════════════════════════════════════════════════
# FONCTION PRINCIPALE
# ══════════════════════════════════════════════════════════════════

def repondre(
    message:             str,
    historique:          list,
    decision:            str  = "ALERTE",
    variables_critiques: list = None,
    client_data:         dict = None,
    documents_requis:    dict = None,
    contexte_rag:        str  = "",
    langue_override:     str  = None,
) -> dict | None:
    """
    Génère une réponse du chatbot.

    IMPORTANT — langue_override :
      Laisser à None pour que le chatbot détecte automatiquement
      la langue DU MESSAGE du client et réponde dans cette même langue.
      Ne passer une valeur que dans des cas très spécifiques
      (ex: forcer FR pour un message de bienvenue initial).
    """
    variables_critiques = variables_critiques or []
    client_data         = client_data         or {}
    documents_requis    = documents_requis    or {}

    # ── 1. LANGUE ─────────────────────────────────────────────
    # helpers.py résout toujours la langue via resolve_chatbot_language()
    # et la passe ici en langue_override. Ce code est un fallback propre
    # uniquement si appelé hors contexte Streamlit.
    if langue_override:
        lang = langue_override
    else:
        lang = detecter_langue_chat(message) or "fr"

    # ── 2. SÉCURITÉ ───────────────────────────────────────────
    check = _securiser(message)
    if not check['safe']:
        _sec_reps = {
            "fr":     "Cette demande ne peut pas être traitée. Pour toute question, appelez le 080 200 32 32.",
            "darija": "Had t-talab ma ymkensh nmch fih. 3ayet 3la 080 200 32 32.",
            "ar":     "لا يمكن معالجة هذا الطلب. للاستفسار، اتصل على 080 200 32 32.",
            "en":     "This request cannot be processed. For questions, call 080 200 32 32.",
        }
        return {"reponse": _sec_reps.get(lang, _sec_reps["fr"]), "langue": lang}

    message_clean = _masquer_pii(message)

    # ── 3. RAG ────────────────────────────────────────────────
    rag = _get_rag()
    if rag:
        try:
            r = rag.rechercher_avec_sources(message)
            if r and r.get("contexte") and len(r["contexte"]) > 30:
                ctx_nouveau = r["contexte"]
                contexte_rag = (
                    ctx_nouveau + "\n\n" + contexte_rag
                    if contexte_rag and len(contexte_rag.strip()) > 30
                    else ctx_nouveau
                )
        except Exception:
            pass

    # ── 4. CONTEXTE CLIENT ────────────────────────────────────
    contexte = _construire_contexte(
        decision, variables_critiques, client_data,
        documents_requis, contexte_rag, lang,
    )

    # ── 5. SYSTEM PROMPT selon langue + intent détectés ─────────
    system = get_system_prompt(lang)

    # Intégration ConversationManager — détecte l'intent du message
    # et injecte des instructions spécifiques AVANT le contexte client.
    # CRITIQUE : c'est ici que documents/ouverture_compte/agence sont gérés.
    try:
        from core.conversation_manager import ConversationManager, AGENCES
        _cm = ConversationManager()
        intent = _cm._detecter_intent(message_clean.lower())

        if intent == "ouverture_compte":
            system += (
                "\n\n⚠️ INTENT OUVERTURE COMPTE — PRIORITÉ ABSOLUE :"
                "\nLe client veut ouvrir un compte. NE parle PAS du crédit ni du dossier."
                "\nExplique les types de comptes Al Barid Bank :"
                "\n  • Compte Courant — opérations quotidiennes, carte débit incluse"
                "\n  • Compte Épargne — placement sécurisé, taux bonifié"
                "\n  • Compte Rémunéré — intérêts mensuels automatiques"
                "\n  • CCP Al Barid — compte postal accessible partout"
                "\nDocuments pour ouverture : CIN + justificatif de domicile."
                "\nTermine en orientant vers l'agence."
            )

        elif intent == "documents":
            docs_list = []
            if documents_requis and isinstance(documents_requis, dict):
                docs_list = documents_requis.get("tous", [])
            if docs_list:
                docs_str = "\n".join(f"  - {d}" for d in docs_list[:6])
                system += (
                    f"\n\n⚠️ INTENT DOCUMENTS — PRIORITÉ ABSOLUE :"
                    f"\nLe client demande quels documents apporter. "
                    f"Réponds UNIQUEMENT avec cette liste précise :"
                    f"\n{docs_str}"
                    f"\nNe parle PAS des créneaux ni de l'agence dans cette réponse."
                )
            else:
                system += (
                    "\n\n⚠️ INTENT DOCUMENTS :"
                    "\nLe client demande les documents. Cite les documents standard :"
                    "\n  - CIN (Carte d'identité nationale)"
                    "\n  - 3 derniers bulletins de salaire ou attestation de revenus"
                    "\n  - Relevés bancaires des 3 derniers mois"
                    "\n  - Justificatif de domicile (facture récente)"
                    "\nNe parle PAS des créneaux ni de l'agence."
                )

        elif intent == "agence":
            agence = AGENCES[0]
            system += (
                f"\n\n⚠️ INTENT AGENCE :"
                f"\nPropose l'agence la plus proche : {agence['nom']}"
                f"\nAdresse : {agence['adresse']}"
                f"\nConseiller : {agence['conseiller']}"
                f"\nHoraires : {agence['horaires']}"
            )
    except Exception:
        pass  # si conversation_manager non disponible, continue normalement

    # Sandwich langue : règle langue répétée EN FIN de prompt system (LLM la voit en dernier)
    _LANG_CLOSING = {
        "darija": "\n\n⚠️ RAPPEL FINAL — RÈGLE ABSOLUE : Jawb b-DARIJA GHAR. ZÉRO français. ZÉRO anglais.",
        "fr":     "\n\n⚠️ RAPPEL FINAL — RÈGLE ABSOLUE : Réponds en FRANÇAIS UNIQUEMENT. Aucun mélange.",
        "ar":     "\n\n⚠️ تذكير أخير — قاعدة مطلقة : أجب بالعربية فقط. لا خلط.",
        "en":     "\n\n⚠️ FINAL REMINDER — ABSOLUTE RULE: ENGLISH ONLY. No mixing.",
    }
    system += f"\n\n=== SITUATION ACTUELLE DU CLIENT ===\n{contexte}\n=== FIN ==="
    system += _LANG_CLOSING.get(lang, "")

    # ── 6. HISTORIQUE (8 derniers tours) ──────────────────────
    hist = [
        {"role": h["role"], "content": str(h["content"])[:500]}
        for h in (historique or [])[-8:]
        if h.get("role") in ("user", "assistant") and h.get("content")
    ]
    # Tag langue sur le message utilisateur (troisième point du sandwich)
    _LANG_TAG = {
        "darija": " [DARIJA GHAR]",
        "fr":     " [FRANÇAIS UNIQUEMENT]",
        "ar":     " [عربية فقط]",
        "en":     " [ENGLISH ONLY]",
    }
    user_msg = message_clean + _LANG_TAG.get(lang, "")

    messages_api = [
        {"role": "system", "content": system},
        *hist,
        {"role": "user",   "content": user_msg},
    ]

    groq_key = lire_cle_groq()
    or_key   = lire_cle_openrouter()

    # ── 7. ROUTING LANGUE ─────────────────────────────────────
    # Darija → OpenRouter PREMIER (mixtral-8x7b, meilleur sur dialecte marocain)
    # Autres → Groq premier (llama-3.3-70b, rapide)
    if lang == "darija" and or_key:
        rep = _appel_openrouter_http(messages_api, or_key, lang)
        if rep:
            rep = filtrer_reponse(rep, lang)
            return {"reponse": rep, "langue": lang, "source": "openrouter_darija"}
        # Fallback Groq si OpenRouter échoue
        if groq_key:
            rep = _appel_groq_http(messages_api, groq_key)
            if rep:
                rep = filtrer_reponse(rep, lang)
                return {"reponse": rep, "langue": lang, "source": "groq_fallback"}
    else:
        # Langues non-darija → Groq premier
        # Guard: reject response if it's contaminated with darija markers
        if groq_key:
            rep = _appel_groq_http(messages_api, groq_key)
            if rep and not _is_darija_contaminated(rep):
                rep = filtrer_reponse(rep, lang)
                return {"reponse": rep, "langue": lang, "source": "groq"}
        # Fallback OpenRouter si Groq échoue ou réponse contaminée
        if or_key:
            rep = _appel_openrouter_http(messages_api, or_key, lang)
            if rep and not _is_darija_contaminated(rep):
                rep = filtrer_reponse(rep, lang)
                return {"reponse": rep, "langue": lang, "source": "openrouter_fallback"}

    return None


# ══════════════════════════════════════════════════════════════════
# WRAPPERS DE COMPATIBILITÉ
# ══════════════════════════════════════════════════════════════════

def fallback_local(
    message, decision="ALERTE", variables_critiques=None,
    client_data=None, documents_requis=None,
) -> str:
    """Réponse locale sans API — utilisée quand tout échoue."""
    return _fallback.generer_reponse(
        message=message,
        decision=decision,
        variables_critiques=variables_critiques or [],
        client_data=client_data or {},
        documents_requis=documents_requis or {},
    )


def appel_groq(
    message_client,
    historique,
    contexte,
    langue=None,
    sources=None,
    client_data=None,
    variables_critiques=None,
    documents_requis=None,
) -> dict:
    """Wrapper de compatibilité — passe maintenant client_data et variables au contexte."""
    result = repondre(
        message=message_client,
        historique=historique,
        contexte_rag=contexte,
        langue_override=langue,
        client_data=client_data or {},
        variables_critiques=variables_critiques or [],
        documents_requis=documents_requis or {},
    )
    if result and result.get("reponse"):
        return {
            "reponse": result["reponse"],
            "langue":  result.get("langue", "fr"),
            "source":  result.get("source", "groq"),
            "ok":      True,
        }
    return {"reponse": None, "source": "indisponible", "ok": False}


class GroqClient:
    """Client objet — même logique corrigée."""

    @property
    def disponible(self) -> bool:
        groq_ok = lire_cle_groq().startswith("gsk_")
        or_ok   = bool(lire_cle_openrouter())
        return groq_ok or or_ok

    def repondre(self, message, historique, **kwargs) -> dict:
        # Filtrer les kwargs autorisés — ne pas laisser passer une langue UI
        kwargs_filtres = {
            k: v for k, v in kwargs.items()
            if k in ("decision", "variables_critiques", "client_data",
                     "documents_requis", "contexte_rag")
            # langue_override retiré volontairement de la liste
        }
        return repondre(message=message, historique=historique, **kwargs_filtres) or {}

    def test_connexion(self) -> dict:
        groq_key = lire_cle_groq()
        or_key   = lire_cle_openrouter()

        resultats = {}

        # Test Groq
        if groq_key:
            try:
                r = httpx.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {groq_key}",
                             "Content-Type": "application/json"},
                    json={"model": "llama-3.3-70b-versatile",
                          "messages": [{"role": "user", "content": "OK"}],
                          "max_tokens": 5},
                    timeout=10.0,
                )
                resultats["groq"] = {
                    "ok": r.status_code == 200,
                    "message": "Groq OK — Llama 3.3 70B" if r.status_code == 200
                               else f"Groq HTTP {r.status_code}",
                }
            except Exception as e:
                resultats["groq"] = {"ok": False, "message": str(e)[:80]}
        else:
            resultats["groq"] = {"ok": False, "message": "Clé Groq absente"}

        # Test OpenRouter
        if or_key:
            try:
                r = httpx.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {or_key}",
                             "Content-Type": "application/json"},
                    json={"model": "meta-llama/llama-3.1-8b-instruct:free",
                          "messages": [{"role": "user", "content": "OK"}],
                          "max_tokens": 5},
                    timeout=10.0,
                )
                resultats["openrouter"] = {
                    "ok": r.status_code == 200,
                    "message": "OpenRouter OK" if r.status_code == 200
                               else f"OpenRouter HTTP {r.status_code}",
                }
            except Exception as e:
                resultats["openrouter"] = {"ok": False, "message": str(e)[:80]}
        else:
            resultats["openrouter"] = {"ok": False, "message": "Cle OpenRouter absente"}

        ok_global = any(v["ok"] for v in resultats.values())
        return {"ok": ok_global, "details": resultats}


# Alias retro-compatibilite
ClaudeClient    = GroqClient
detecter_langue = detecter_langue_chat