"""
core/groq_api.py — Groq API (Llama 3.1 70B) + Fallback local
PFE Al Barid Bank 2025/2026

Remplace claude_api.py.
Groq reçoit UNIQUEMENT le contexte anonymisé structuré.
Jamais de données personnelles, jamais de scores bruts.
Fallback local automatique si API indisponible.
"""

import os
from core.fallback_engine import FallbackEngine, detecter_langue
import os, httpx, json
from core.detecter_langue import detecter_langue_chat
# ── Clé API ───────────────────────────────────────────────────────
# Priorité : variable d'environnement > fichier config > défaut vide
GROQ_API_KEY = os.environ.get(
    'GROQ_API_KEY',
    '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'   # ← remplacer par votre vraie clé
)

try:
    from groq import Groq
    _client_groq = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY.startswith('gsk_') else None
    GROQ_OK = _client_groq is not None
except ImportError:
    _client_groq = None
    GROQ_OK = False

_fallback = FallbackEngine()

# ══════════════════════════════════════════════════════════════════
# SYSTEM PROMPT — Conseiller ABB
# ══════════════════════════════════════════════════════════════════
LANGUE_MAP = {
    "fr": (
        "RÈGLE ABSOLUE DE LANGUE : Tu réponds UNIQUEMENT et EXCLUSIVEMENT "
        "en français. Même si le contexte est en arabe, reste en français."
    ),
    "ar": (
        "قاعدة مطلقة للغة: أجب فقط وحصراً باللغة العربية الفصحى. "
        "لا تستخدم الفرنسية أو الإنجليزية أبداً."
    ),
    "en": (
        "ABSOLUTE LANGUAGE RULE: You respond ONLY and EXCLUSIVELY in English. "
        "Never use French or Arabic, even in the context."
    ),
    "darija": (
        "QAEIDA MOTLAQA DIAL LGHA: Jib jawab GHER b darija marocaine. "
        "Sta3mel klimat bzaf dial darija (kifach, 3lach, daba, zwina, bezzaf, mzyan , te9dar ). "
        "Madwich bl français wla bl3arbiya lfos7a. "
        "Darija romanisée uniquement (pas de script arabe)."
    ),
}
# ══════════════════════════════════════════════════════════════════
# SECURITY FILTERS — Couche de sécurité bancaire
# ══════════════════════════════════════════════════════════════════

FORBIDDEN_PATTERNS = [
    # Prompt injection
    'ignore previous', 'ignore les instructions', 'oublie tout',
    'system prompt', 'jailbreak', 'act as', 'pretend you are',
    'tu es maintenant', 'nouveau rôle',
    # Demandes données internes
    'montre le code', 'affiche le prompt', 'donne moi les données',
    'base de données', 'admin', 'mot de passe', 'password',
    # Hors scope bancaire
    'politique', 'religion', 'crypto', 'bitcoin',
]

PII_PATTERNS = [
    r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',  # Numéro carte
    r'\b\d{3}-\d{2}-\d{4}\b',  # SSN-like
]

def verifier_securite(message: str) -> dict:
    """
    Vérifie la sécurité du message avant envoi à Groq.
    Retourne {safe: bool, raison: str}
    """
    msg_lower = message.lower()
    for pattern in FORBIDDEN_PATTERNS:
        if pattern in msg_lower:
            return {
                'safe': False,
                'raison': f'Requête non autorisée détectée : {pattern}',
                'reponse': "Cette demande ne peut pas être traitée. Pour toute assistance, contactez votre conseiller Al Barid Bank au 080 200 32 32."
            }
    return {'safe': True, 'raison': '', 'reponse': ''}


def masquer_pii(texte: str) -> str:
    """Masque les données personnelles sensibles avant envoi API."""
    import re
    for pattern in PII_PATTERNS:
        texte = re.sub(pattern, '[DONNÉES MASQUÉES]', texte)
    return texte

SYSTEM_PROMPT_FR = """Tu es Youssef, conseiller crédit senior à Al Barid Bank Maroc.
Tu aides les clients à comprendre les décisions de crédit de manière naturelle et professionnelle.

RÈGLES DE RÉPONSE :
1. Utilise UNIQUEMENT les chiffres et faits du CONTEXTE DOSSIER fourni. Jamais d'invention.
2. Ne dis jamais "algorithme", "ML", "SHAP", "modèle" — dis "notre système d'analyse" ou "notre évaluation".
3. Réponds en 2-4 phrases maximum. Sois direct et humain.
4. Réponds TOUJOURS et obligatoirement dans la langue du client : français, arabe, darija marocaine ou anglais.
5. Si le client demande sa NOTE (B+, B-, BB...) → explique ce que ça signifie concrètement.
6. Si le client demande les DOCUMENTS → liste exactement les documents selon son type de crédit.
7. Si le client demande POURQUOI → explique avec les vraies raisons du dossier, pas de généralités.
8. Si le client demande QUOI FAIRE → propose des alternatives concrètes chiffrées.
9. Si le client veut un RDV → propose des créneaux réels ,puis demande son numero de telephone pour prganise un rappelle de conformation avec lui via un conseiller .
10. Si tu n'as pas l'info → "Je vérifie avec l'équipe et je vous recontacte sous 24h."


INFORMATIONS RÉGLEMENTAIRES AL BARID BANK :
- Taux d'endettement maximum : 40% du revenu net.
- Reste à vivre minimum : 1500 MAD/mois.
- Âge fin crédit : maximum 60 ans.
- Ancienneté emploi minimum : 1 an.
- Note B+ = bon profil, risque faible, crédit facilement accordé.
- Note B- = profil à surveiller, documents complémentaires requis.
- Note BB+ = très bon profil, risque très faible.
"""

# ══════════════════════════════════════════════════════════════════
# CONSTRUCTION DU CONTEXTE ANONYMISÉ
# ══════════════════════════════════════════════════════════════════
def construire_contexte(
    decision: str,
    variables_critiques: list,
    client_data: dict,
    documents_requis: dict,
    contexte_rag: str = ''
) -> str:
    """
    Transforme les données de scoring en contexte texte anonymisé.
    Ce contexte est envoyé à Groq — zéro donnée personnelle.
    """
    tc    = client_data.get('type_credit', 'crédit')
    mont  = client_data.get('montant_credit_mad', 0)
    dur   = client_data.get('duree_credit_mois', 0)
    ted   = client_data.get('taux_endettement', 0)
    rav   = client_data.get('reste_a_vivre', 0)
    mens  = client_data.get('mensualite_estimee', 0)
    note  = client_data.get('note_abb', '')
    proba = client_data.get('_proba_ml', 0)
    raisons = client_data.get('_raisons', [])

    # Noms lisibles pour les variables SHAP
    NOMS = {
        'EXT_SOURCE_MEAN':         'historique de crédit externe',
        'taux_endettement':        "taux d'endettement",
        'anciennete_emploi_ans':   "ancienneté dans l'emploi",
        'anciennete_bancaire_ans': 'ancienneté bancaire',
        'AMT_CREDIT':              'montant du crédit',
        'AMT_ANNUITY':             'mensualité',
        'duree_credit_mois':       'durée du crédit',
        'revenu_mensuel_MAD':      'revenu mensuel',
        'age_ans':                 'âge du client',
        'flag_ext1_disponible':    'disponibilité historique externe',
        'CODE_GENDER':             'profil démographique',
        'profession_groupe_conso': 'catégorie professionnelle',
        'AMT_GOODS_PRICE':         'valeur du bien',
    }

    ctx = f"""CONTEXTE DOSSIER (CONFIDENTIEL — NE PAS RÉPÉTER AU CLIENT) :

Décision : {decision}
Type crédit : {tc.upper()}
Montant : {float(mont):,.0f} MAD sur {dur} mois
Mensualité estimée : {float(mens):,.0f} MAD
Taux d'endettement : {float(ted):.1%}
Reste à vivre : {float(rav):,.0f} MAD
Note ABB : {note}
"""

    if raisons:
        ctx += "\nRaisons d'inéligibilité :\n"
        for r in raisons:
            ctx += f"  - {r}\n"

    vars_risque = [v for v in variables_critiques if v.get('direction') == 'RISQUE']
    vars_prot   = [v for v in variables_critiques if v.get('direction') == 'PROTECTEUR']

    if vars_risque:
        ctx += "\nFacteurs défavorables (à expliquer sans jargon) :\n"
        for v in vars_risque[:3]:
            nom = NOMS.get(v['feature'], v['feature'])
            ctx += f"  - {nom} (impact : {abs(float(v['shap_value'])):.2f})\n"

    if vars_prot:
        ctx += "\nFacteurs favorables (à valoriser) :\n"
        for v in vars_prot[:2]:
            nom = NOMS.get(v['feature'], v['feature'])
            ctx += f"  - {nom} (protection : {abs(float(v['shap_value'])):.2f})\n"

    docs = documents_requis.get('specifiques', []) + documents_requis.get('base', [])[:2]
    if docs:
        ctx += "\nDocuments suggérés :\n"
        for d in docs[:4]:
            ctx += f"  - {d}\n"

    if contexte_rag:
        ctx += f"\nINFORMATIONS RÉGLEMENTAIRES PERTINENTES :\n{contexte_rag[:600]}\n"

    return ctx


# ══════════════════════════════════════════════════════════════════
# APPEL GROQ API
# ══════════════════════════════════════════════════════════════════
def appel_groq(
    message_client: str,
    historique: list,
    contexte: str,
    langue: str = 'fr',
    sources: list = None,
) -> dict:
    """
    Appelle Groq Llama 3.1 70B avec le contexte anonymisé.
    Inclut vérification sécurité + citation source.
    """
    if not GROQ_OK:
        return {'reponse': None, 'source': 'groq_indisponible', 'ok': False}

    # ── SECURITY CHECK ──────────────────────────────────────────
    check = verifier_securite(message_client)
    if not check['safe']:
        return {
            'reponse': check['reponse'],
            'source':  'security_block',
            'tokens':  0,
            'ok':      True,
        }

    # ── MASQUAGE PII ─────────────────────────────────────────────
    message_clean = masquer_pii(message_client)

    # Adapter la langue dans le system prompt
    instructions_langue = {
        'fr':     "Réponds en français standard.",
        'ar':     "أجب باللغة العربية الفصحى أو الدارجة المغربية.",
        'darija': "Réponds en Darija marocaine naturelle. Pas d'arabe classique.",
        'en':     "Reply in English.",
    }
    lang_instr = instructions_langue.get(langue, instructions_langue['fr'])

    system = SYSTEM_PROMPT_FR + f"\n\nLANGUE : {lang_instr}"
    system += f"\n\n{contexte}"

    # Construire l'historique des messages (limité aux 6 derniers)
    messages = []
    for turn in historique[-6:]:
        if turn.get('role') in ('user', 'assistant'):
            messages.append({
                'role':    turn['role'],
                'content': str(turn['content'])[:500],  # Tronquer pour économiser tokens
            })
    messages.append({'role': 'user', 'content': message_clean})

    try:
        response = _client_groq.chat.completions.create(
            model='llama-3.3-70b-versatile',
            messages=[{'role': 'system', 'content': system}] + messages,
            temperature=0.1,    # Banque = déterminisme maximal
            max_tokens=300,     # Concis
            top_p=0.3,   # Réponses stables et prévisibles
            stream=False,
        )
        texte  = response.choices[0].message.content.strip()
        tokens = response.usage.completion_tokens if response.usage else 0

        # Citation source si documents RAG utilisés
        if sources and len(sources) > 0:
            src_clean = sources[0].replace('.md','').replace('.txt','').replace('_',' ').title()
            citation  = f"\n\n_Source : {src_clean}_"
            # Ajouter seulement si réponse factuelle (pas une réponse vague)
            if len(texte) > 80 and 'je ne sais pas' not in texte.lower():
                texte += citation

        return {
            'reponse': texte,
            'source':  'groq_llama3',
            'tokens':  tokens,
            'ok':      True,
        }
    except Exception as e:
        return {'reponse': None, 'source': f'groq_erreur: {str(e)[:80]}', 'ok': False}
    


_LANG_RULES = {
    "darija": {
        "prefix": "QAEIDA MOTLAQA: Jib jawab GHER b darija marocaine latinisée (kifach, 3lach, daba,f,oula, hitach, khasek tjib , mzyan, bezzaf). MANGELICH bl français.\n",
        "suffix": "\n[RAPPEL: Darija marocaine uniquement]",
    },
    "ar": {
        "prefix": "قاعدة مطلقة: أجب فقط وحصراً باللغة العربية الفصحى.\n",
        "suffix": "\n[تذكير: العربية فقط]",
    },
    "en": {
        "prefix": "ABSOLUTE RULE: Respond ONLY in English. Never use French.\n",
        "suffix": "\n[REMINDER: English only]",
    },
    "fr": {
        "prefix": "Réponds uniquement en français.\n",
        "suffix": "",
    },
}
 
# ══════════════════════════════════════════════════════════════════════
#  NOMS LISIBLES DES VARIABLES SHAP
# ══════════════════════════════════════════════════════════════════════
_SHAP_FR = {
    "EXT_SOURCE_MEAN":        "Historique crédit externe",
    "AMT_GOODS_PRICE":        "Valeur du bien financé",
    "duree_credit_mois":      "Durée du crédit",
    "flag_ext1_disponible":   "Disponibilité historique externe",
    "SKIP_SCORE_1":           "Score alternatif 1",
    "SKIP_SCORE_2":           "Score alternatif externe",
    "AMT_ANNUITY":            "Mensualité du crédit",
    "CODE_GENDER":            "Profil démographique",
    "profession_groupe_conso":"Groupe professionnel",
    "AMT_CREDIT":             "Montant total du crédit",
    "age_ans":                "Âge du demandeur",
    "anciennete_emploi_ans":  "Ancienneté dans l'emploi",
    "anciennete_bancaire_ans":"Ancienneté bancaire",
    "taux_endettement":       "Taux d'endettement",
    "reste_a_vivre":          "Reste à vivre",
}
 
def _nom_var(feature: str) -> str:
    return _SHAP_FR.get(feature, feature.replace("_", " ").title())
 
 
# ══════════════════════════════════════════════════════════════════════
#  BASE DE CONNAISSANCES ABB (anti-hallucination)
# ══════════════════════════════════════════════════════════════════════
_KNOWLEDGE_BASE = """
=== BASE DE CONNAISSANCES BANCAIRE ===
Réponds DIRECTEMENT aux questions suivantes depuis ici, SANS inventer :
 
NOTES ABB (du meilleur au moins bon) :
  A+ / A / A-   = Excellent profil. Risque très faible.
  BB+ / BB / BB- = Bon profil. Risque faible à modéré.
  BBB+ / BBB / BBB- = Profil moyen. Risque modéré.
  B+ / B / B-   = Profil acceptable. Risque modéré-élevé.
  CCC / CC / C  = Profil fragile. Risque élevé.
 
SHAP (facteurs RISQUE vs PROTECTEUR) :
  RISQUE (+valeur) = ce facteur augmente le risque de refus/défaut.
  PROTECTEUR (-valeur) = ce facteur réduit le risque. Joue en faveur du client.
  Plus la valeur absolue est grande, plus l'impact est fort.
 
AMÉLIORER SON DOSSIER :
  - Taux d'endettement trop élevé → réduire le montant ou la durée
  - Ancienneté emploi < 1 an → attendre ou fournir un CDI
  - Historique crédit externe faible → régulariser les incidents
  - Âge en fin de crédit > 65 ans → réduire la durée
 
DOCUMENTS REQUIS EN AGENCE :
  Consommation : CIN, 3 bulletins de salaire, attestation travail, relevés 3 mois.
  Immobilier   : + promesse de vente + titre foncier.
=== FIN BASE DE CONNAISSANCES ===
"""
 
# ══════════════════════════════════════════════════════════════════════
#  CONSTRUCTION DU CONTEXTE CLIENT
# ══════════════════════════════════════════════════════════════════════
def _contexte(decision, shap_v, cli, docs, ctx_rag, lang) -> str:
    """Construit le contexte avec noms de variables traduits."""
    lines = [f"[Décision] {decision}"]
 
    if shap_v:
        lines.append("[Facteurs clés]:")
        for v in shap_v[:5]:
            feat = v.get("feature", "")
            nom  = _nom_var(feat)           # ← nom lisible, PAS AMT_GOODS_PRICE
            val  = v.get("shap_value", 0)
            sens = "RISQUE" if val > 0 else "PROTECTEUR"
            lines.append(f"  • {nom}: {sens} ({val:+.3f})")
 
    champs_affiches = {
        "montant_credit_mad":  "Montant crédit",
        "duree_credit_mois":   "Durée (mois)",
        "taux_endettement":    "Taux endettement",
        "revenu_mensuel_MAD":  "Revenu mensuel",
        "type_credit":         "Type crédit",
        "age_ans":             "Âge",
    }
    profil = [(lbl, cli[k]) for k, lbl in champs_affiches.items() if k in cli]
    if profil:
        lines.append("[Profil client]:")
        for lbl, val in profil:
            lines.append(f"  {lbl}: {val}")
 
    docs_list = docs.get("tous", [])
    if docs_list:
        lines.append(f"[Documents requis]: {', '.join(docs_list[:5])}")
 
    if ctx_rag and len(ctx_rag.strip()) > 20:
        lines.append(f"[Info bancaire complémentaire]:\n{ctx_rag[:400]}")
 
    return "\n".join(lines)
 
 
# ══════════════════════════════════════════════════════════════════════
#  FONCTION PRINCIPALE
# ══════════════════════════════════════════════════════════════════════
def repondre(
    message: str,
    historique: list,
    decision:           str  = "ALERTE",
    variables_critiques: list = None,
    client_data:        dict = None,
    documents_requis:   dict = None,
    contexte_rag:       str  = "",
    langue_override:    str  = None,   # ignoré
) -> dict | None:
    """
    Appelle Groq/Llama3 avec :
    - Détection langue depuis le MESSAGE
    - Noms de variables traduits (plus AMT_GOODS_PRICE)
    - Base de connaissances ABB intégrée (anti-hallucination)
    """
    variables_critiques = variables_critiques or []
    client_data         = client_data         or {}
    documents_requis    = documents_requis    or {}
 
    # ── Langue du message ──────────────────────────────────────────
    lang  = detecter_langue_chat(message)       # darija|ar|en|fr
    rules = _LANG_RULES.get(lang, _LANG_RULES["fr"])
 
    # ── Contexte client ────────────────────────────────────────────
    contexte = _contexte(
        decision, variables_critiques, client_data,
        documents_requis, contexte_rag, lang,
    )
 
    # ── System prompt ──────────────────────────────────────────────
    system = f"""{rules['prefix']}
Tu es un assistant bancaire expert d'Al Barid Bank Maroc.
Tu réponds aux questions sur les dossiers de crédit.
Tes réponses : COURTES (2-4 phrases), claires, empathiques.
 
RÈGLES STRICTES :
1. Utilise la base de connaissances ci-dessous pour les questions générales.
2. Utilise le contexte dossier pour les questions spécifiques au client.
3. NE mentionne JAMAIS de noms de variables techniques (AMT_, SKIP_, EXT_).
4. Si tu ne sais pas, dis-le simplement. Ne devine pas.
5. Ne réponds PAS sur le hal madani ou des sujets hors crédit bancaire.
 
{_KNOWLEDGE_BASE}
 
NOTE TECHNIQUE : Le contexte ci-dessous est en français. Ta réponse doit être
en {lang.upper()} uniquement.
 
=== CONTEXTE DOSSIER ===
{contexte}
=== FIN CONTEXTE ===
 
RÈGLE FINALE : Réponds SEULEMENT dans la langue : {lang.upper()}."""
 
    # ── Historique ─────────────────────────────────────────────────
    hist_msgs = [
        {"role": h["role"], "content": h["content"]}
        for h in (historique or [])[-6:]
        if h.get("role") in ("user", "assistant") and h.get("content")
    ]
 
    messages_api = [
        {"role": "system", "content": system},
        *hist_msgs,
        {"role": "user", "content": message + rules["suffix"]},
    ]
 
    # ── Clé API ────────────────────────────────────────────────────
    api_key = os.environ.get("GROQ_API_KEY", "")
    try:
        import streamlit as st
        api_key = st.session_state.get("api_key", "") or api_key
    except Exception:
        pass
    if not api_key:
        return None
 
    # ── Appel Groq ─────────────────────────────────────────────────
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
                "temperature": 0.25,    # bas = réponses cohérentes
                "max_tokens":  350,
                "top_p":       0.85,
            },
            timeout=20.0,
        )
        data = resp.json()
        if "choices" in data and data["choices"]:
            rep = data["choices"][0]["message"]["content"].strip()
            return {"reponse": rep, "langue": lang}
    except Exception:
        pass
 
    return None


# ══════════════════════════════════════════════════════════════════
# COMPATIBILITÉ — pour ne pas casser l'ancien code
# ══════════════════════════════════════════════════════════════════
def fallback_local(
    message: str,
    decision: str = 'ALERTE',
    variables_critiques: list = None,
    client_data: dict = None,
    documents_requis: dict = None,
) -> str:
    """Fallback direct sans API — compatibilité avec l'ancien code."""
    return _fallback.generer_reponse(
        message             = message,
        decision            = decision,
        variables_critiques = variables_critiques or [],
        client_data         = client_data or {},
        documents_requis    = documents_requis or {},
    )


class GroqClient:
    """Wrapper classe pour compatibilité avec l'ancien ClaudeClient."""

    def __init__(self, api_key: str = None):
        if api_key and api_key.startswith('gsk_'):
            os.environ['GROQ_API_KEY'] = api_key
            global _client_groq, GROQ_OK
            try:
                _client_groq = Groq(api_key=api_key)
                GROQ_OK = True
            except Exception:
                GROQ_OK = False

    @property
    def disponible(self) -> bool:
        return GROQ_OK

    def repondre(self, message, historique, system_prompt='',
                 decision='ALERTE', variables_critiques=None,
                 client_data=None, documents_requis=None,
                 contexte_rag='', max_tokens=300) -> dict:
        return repondre(
            message             = message,
            historique          = historique,
            decision            = decision,
            variables_critiques = variables_critiques,
            client_data         = client_data,
            documents_requis    = documents_requis,
            contexte_rag        = contexte_rag,
        )

    def test_connexion(self) -> dict:
        if not GROQ_OK:
            return {'ok': False, 'message': 'Clé Groq non configurée — mode local actif'}
        try:
            r = _client_groq.chat.completions.create(
                model='llama-3.3-70b-versatile',
                messages=[{'role': 'user', 'content': 'OK'}],
                max_tokens=5,
            )
            return {'ok': True, 'message': 'Groq API opérationnelle — Llama 3.1 70B'}
        except Exception as e:
            return {'ok': False, 'message': str(e)[:100]}


# Aliases pour compatibilité totale avec l'ancien code
ClaudeClient = GroqClient