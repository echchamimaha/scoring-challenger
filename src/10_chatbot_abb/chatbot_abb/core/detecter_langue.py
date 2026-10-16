"""
core/detecter_langue.py — Détection de langue avancée v3
═══ CORRECTIONS v3 ═══
  - Ajout de lire_cle_openrouter() avec cache LRU (comme lire_cle_groq)
  - Suppression des [DEBUG] répétés via cache
  - Score pondéré au lieu de seuils binaires
  - Darija : support chiffres 2, 4, 5, 7, 8 + variantes orthographiques
  - Arabe mixte (arabe + darija) détecté correctement
  - Messages courts gérés (1-3 mots)
  - Contexte conversationnel (langue du message précédent)
  - Banking-specific : termes ABB/BAM en toutes langues
"""

import re
import os
import functools


# ══════════════════════════════════════════════════════════════
# DARIJA — Marqueurs pondérés
# Poids 3 = très fort (quasi-unique à la darija)
# Poids 2 = fort
# Poids 1 = faible (peut exister en FR ou EN)
# ══════════════════════════════════════════════════════════════

DARIJA_MARKERS = {
    # Poids 3 — marqueurs forts
    "3lach": 3, "wach": 3, "bghit": 3, "kifach": 3,
    "imta": 3, "wein": 3, "fineh": 3, "3ayndk": 3,
    "khasni": 3, "khasek": 3, "khasna": 3,
    "n3awnek": 3, "t9dar": 3, "n9der": 3,
    "waxxa": 3, "wakha": 3, "safi": 3,
    "dyal": 3, "dial": 3, "dyali": 3, "dyalek": 3, "dyalna": 3,
    "kayen": 3, "kayna": 3, "machi": 3, "mach": 3,
    "bzaf": 3, "bezzaf": 3, "chwiya": 3,
    "l-dossier": 3, "l-agence": 3, "l-qist": 3,
    "l-mablagh": 3, "l-mudda": 3, "l-wra9": 3,
    "hdaya": 3, "mn3ak": 3, "m3ak": 3, "m3a": 3,
    "ghadi": 3, "b7al": 3, "wa9t": 3, "daba": 3,
    "labas": 3, "mlih": 3,
    # Arabizi avec chiffres
    "9rib": 3, "9bel": 3, "9uddam": 3, "9al": 3,
    "7al": 3, "7ayyed": 3, "7sab": 3, "7it": 3,
    "2awel": 3, "2a": 3,
    "t9bel": 3, "n9bel": 3, "t7sn": 3, "n7sn": 3,
    # Mots fréquents détectés via signalement
    "chno": 3, "3laxh": 3, "ash kayen": 3, "chno kayen": 3,
    "kifash": 3, "finah": 3, "wach kayen": 3,
    "bghiti": 3, "bghina": 3, "bghito": 3,
    # Variantes signalées absentes (live test) — clés en minuscules (msg_l)
    "3lacch": 3,  # variante graphique de "3lach"
    "3andi": 3, "3andna": 3, "3andkom": 3,
    # Poids 2 — forts
    "nji": 2, "tji": 2, "njib": 2, "tjib": 2,
    "3la": 2, "3lih": 2, "3lik": 2, "3andek": 2,
    "mzyan": 2, "ash": 2, "mnin": 2,
    "na9dar": 2, "salam": 2,
    "ndir": 2, "tdir": 2,
    "b3d": 2, "9bal": 2, "men": 2,
    "kan": 2, "hna": 2, "had": 2, "hadi": 2,
    "chi": 2, "sir": 2,
    "mochkil": 2, "chre7": 2, "mra7ba": 2,
    # Poids 1 — faibles
    "wah": 1, "ih": 1, "la": 1,
    "mra7": 1, "b3id": 1,
    "fhmt": 1, "3rf": 1,
}

# ── Termes bancaires darija ────────────────────────────────────
DARIJA_BANKING = {
    "ana saken": 3, "ana kanskon": 3, "ana f ": 2, "f-": 1,
    "bghit rdv": 3, "bghit nakhod rdv": 3, "bghit nshuf": 3,
    "bghit nahdhi": 3, "bghit ndir": 3, "bghit naxod": 3,
    "chre7 liya": 3, "chre7li": 3, "chre7 lia": 3,
    "credit dyali": 3, "dossier dyali": 3, "dossier dyalek": 3,
    "qard dyali": 3, "qist dyali": 3, "agence 9riba": 3,
    "n9les": 3, "nzid": 3, "tqbel": 3, "ma9belouch": 3,
    "ma9belat": 3, "rfduli": 3, "rfd": 2, "qbolu": 3,
    "mablagh": 2, "mudda": 2, "nssba": 3, "taux dyali": 3,
    "wra9": 2, "wra9 khasni": 3, "document khasni": 2,
}

# ── Arabe classique ────────────────────────────────────────────
ARABIC_BANKING = {
    "لماذا": 3, "كيف": 3, "متى": 3, "أين": 3,
    "أريد": 3, "أحتاج": 3, "يمكنني": 3,
    "الملف": 3, "القرض": 3, "الوثيقة": 3, "الفرع": 3,
    "موعد": 3, "مستشار": 3, "رفض": 3, "قبول": 3,
    "الراتب": 3, "الدخل": 3, "السداد": 3,
    "شكرا": 2, "مرحبا": 2, "السلام": 2,
}

# ── Anglais ────────────────────────────────────────────────────
ENGLISH_MARKERS = {
    "what ": 2, "why ": 2, "how ": 2, "when ": 2,
    "where ": 2, "who ": 2, "which ": 2,
    "please": 2, "can you": 3, "could you": 3,
    "hello": 2, "good morning": 3, "thanks ": 2,
    "thank you": 3, "my file": 3, "my credit": 3,
    "i want": 3, "i need": 3, "i have ": 2, "i am ": 2,
    "was refused": 3, "was approved": 3, "was rejected": 3,
    "appointment": 3, "branch": 3,
    "probability": 3, "default risk": 3,
    "explain ": 3, "what does": 3, "what is ": 2,
    "hi there": 3, " hi ": 2,
    # phrases that clearly start an English question
    "what about": 3, "what if ": 3, "what are ": 2,
    "how about": 2, "does it mean": 3, "what does it": 3,
    "if i reduce": 3, "if i change": 3, "can i get": 3,
}

# ── Français ───────────────────────────────────────────────────
FRENCH_MARKERS = {
    "pourquoi": 3, "comment ": 2, "comment?": 2, "quand": 2,
    "quel": 2, "quelle": 2, "qu'est": 2,
    "bonjour": 3, "bonsoir": 2, "merci": 2,
    "mon dossier": 3, "votre": 2, "notre": 2,
    "crédit": 2, "prêt": 2, "taux": 2, "mensualité": 3,
    "agence": 2, "conseiller": 2, "rendez-vous": 3,
    "accepté": 3, "refusé": 3, "validé": 2,
    "je veux": 3, "je voudrais": 3, "je peux": 2,
    "c'est": 2, "il y a": 2, "est-ce que": 3,
    "probabilité": 3, "risque": 2, "note": 2,
    "expliquer": 3, "expliquez": 3,
    "pourriez": 2, "pouvez": 2,
}

# ── Messages courts courants ───────────────────────────────────
SHORT_MSG_MAP = {
    "salam": "darija", "labas": "darija", "la bas": "darija",
    " hi ": "en", "hi there": "en",
    "bghit": "darija", "waxxa": "darija", "wakha": "darija",
    "hello": "en", "bonjour": "fr", "مرحبا": "ar",
    "السلام عليكم": "ar", "السلام": "ar", "اهلا": "ar",
    "oui": "fr", "non": "fr",
    "yes": "en", "no": "en", "okay": "en",
    "safi": "darija", "comment b": "fr", "comment ?": "fr",
    "mzyan": "darija", "merci": "fr", "شكرا": "ar",
    "chno mochkil": "darija", "ash kayen": "darija",
    "3laxh": "darija", "3lach": "darija",
    "wach labas": "darija", "kif dayr": "darija",
    "chno howa": "darija", "chno had": "darija",
    "mrhba": "darija", "bonsoir": "fr", "salut": "fr",
    "hey": "en", "good morning": "en", "good evening": "en",
    "awraq": "darija", "wra9": "darija",
}


def detecter_langue_chat(message: str, langue_precedente: str = None) -> str:
    """
    Détecte la langue du message avec scoring pondéré.
    Retourne : "darija" | "ar" | "en" | "fr"

    Args:
        message          : texte du client
        langue_precedente: langue du message précédent (contexte pour les
                           messages courts ambigus — ex: "oui", "non", "ok")
    """
    if not message or not message.strip():
        return langue_precedente or "fr"

    msg   = message.strip()
    msg_l = msg.lower()

    # ── 1. Message très court (≤ 2 mots) ──────────────────────
    if len(msg_l.split()) <= 2:
        for key, lang in SHORT_MSG_MAP.items():
            if key in msg_l:
                return lang
        # Si 1 seul mot non reconnu → garder langue précédente
        if langue_precedente:
            return langue_precedente

    # ── 2. Arabe Unicode dominant ─────────────────────────────
    arabic_chars = sum(1 for c in msg if '؀' <= c <= 'ۿ')
    total_alpha  = sum(1 for c in msg if c.isalpha())
    if total_alpha > 0:
        ratio_ar = arabic_chars / total_alpha
        if ratio_ar > 0.55:
            return "ar"
        # Arabe mixte (arabe + latin) → vérifier si darija ou arabe classique
        if ratio_ar > 0.2:
            ar_score  = sum(w for k, w in ARABIC_BANKING.items() if k in msg)
            drj_score = sum(w for k, w in DARIJA_MARKERS.items() if k in msg_l)
            if drj_score > ar_score:
                return "darija"
            return "ar"

    # ── 3. Scoring pondéré multi-langue ───────────────────────
    scores = {"darija": 0, "ar": 0, "en": 0, "fr": 0}

    # Darija standard
    for marker, weight in DARIJA_MARKERS.items():
        if marker in msg_l:
            scores["darija"] += weight

    # Darija bancaire (phrases complètes)
    for phrase, weight in DARIJA_BANKING.items():
        if phrase in msg_l:
            scores["darija"] += weight

    # Arabizi digits heuristique (3, 9, 7, 2, 8)
    # CRITIQUE : exiger au moins une LETTRE après le chiffre pour éviter
    # les faux positifs sur les nombres courants (500, 700, 1000, etc.)
    # "3lach" → 3 suivi de 'l' ✓ | "500" → 5 suivi de '0' ✗
    arabizi = len(re.findall(r'\b[3927845][a-zA-Z]\w*', msg_l))
    scores["darija"] += arabizi * 2

    # Arabe classique
    for marker, weight in ARABIC_BANKING.items():
        if marker in msg:
            scores["ar"] += weight

    # Anglais
    for marker, weight in ENGLISH_MARKERS.items():
        if marker in msg_l:
            scores["en"] += weight

    # Français
    for marker, weight in FRENCH_MARKERS.items():
        if marker in msg_l:
            scores["fr"] += weight

    # ── 4. Décision par score maximum ─────────────────────────
    max_score = max(scores.values())
    if max_score == 0:
        # Aucun marqueur → garder langue précédente ou défaut FR
        return langue_precedente or "fr"

    # En cas d'égalité : darija > fr > en > ar (priorité Maroc)
    priority = ["darija", "fr", "en", "ar"]
    for lang in priority:
        if scores[lang] == max_score:
            return lang

    return "fr"


def detecter_depuis_session(message: str) -> str:
    """
    Détecte la langue en tenant compte du contexte session Streamlit.
    Utilise la langue précédente du CHAT comme indice si le message est ambigu.
    Note : utilise _chat_langue_precedente, PAS session_state.langue (UI).
    """
    try:
        import streamlit as st
        # On lit la langue du CHAT (indépendante de la langue UI)
        langue_prec = st.session_state.get("_chat_langue_precedente", None)
        return detecter_langue_chat(message, langue_prec)
    except Exception:
        return detecter_langue_chat(message)


def mapper_code_langue(lang_code: str) -> str:
    """Convertit entre les deux systèmes de codes langue."""
    mapping = {
        "FR": "fr", "AR": "ar", "EN": "en", "DRJ": "darija",
        "fr": "fr", "ar": "ar", "en": "en", "darija": "darija",
    }
    return mapping.get(lang_code, "fr")


def mapper_vers_session(langue: str) -> str:
    """Convertit darija/fr/ar/en → FR/AR/EN/DRJ pour session_state.lang"""
    mapping = {"fr": "FR", "ar": "AR", "en": "EN", "darija": "DRJ"}
    return mapping.get(langue, "FR")


# ── Alias rétro-compatibilité ──────────────────────────────────
def detecter_langue(message: str) -> str:
    return detecter_langue_chat(message)


# ══════════════════════════════════════════════════════════════
# CACHE CLÉS API — évite les [DEBUG] répétés à chaque message
# ══════════════════════════════════════════════════════════════

@functools.lru_cache(maxsize=1)
def _lire_cle_groq_cached() -> str:
    """Lit la clé Groq une seule fois depuis secrets.toml ou env."""
    try:
        import streamlit as st
        key = st.secrets.get("GROQ_API_KEY", "") or os.environ.get("GROQ_API_KEY", "")
    except Exception:
        key = os.environ.get("GROQ_API_KEY", "")
    return key or ""


@functools.lru_cache(maxsize=1)
def _lire_cle_openrouter_cached() -> str:
    """
    Lit la clé OpenRouter une seule fois depuis secrets.toml ou env.
    Ajoute dans .streamlit/secrets.toml :
        OPENROUTER_API_KEY = "sk-or-v1-xxxxxxxxxxxx"
    """
    try:
        import streamlit as st
        # Supporte les deux noms possibles dans secrets.toml
        key = (st.secrets.get("OPENROUTER_KEY", "")
               or st.secrets.get("OPENROUTER_API_KEY", "")
               or os.environ.get("OPENROUTER_KEY", "")
               or os.environ.get("OPENROUTER_API_KEY", ""))
    except Exception:
        key = os.environ.get("OPENROUTER_KEY", "") or os.environ.get("OPENROUTER_API_KEY", "")
    return key or ""


def lire_cle_groq() -> str:
    """Retourne la clé Groq principale (depuis cache)."""
    return _lire_cle_groq_cached()


@functools.lru_cache(maxsize=1)
def _lire_cle_groq_2_cached() -> str:
    """Lit la clé Groq secondaire (binôme) depuis secrets.toml ou env."""
    try:
        import streamlit as st
        key = st.secrets.get("GROQ_API_KEY_2", "") or os.environ.get("GROQ_API_KEY_2", "")
    except Exception:
        key = os.environ.get("GROQ_API_KEY_2", "")
    return key or ""


def lire_cle_groq_2() -> str:
    """Retourne la clé Groq secondaire (binôme, depuis cache)."""
    return _lire_cle_groq_2_cached()


def lire_cle_openrouter() -> str:
    """
    Retourne la clé OpenRouter (depuis cache).
    Utilisée comme fallback quand Groq est indisponible.
    """
    return _lire_cle_openrouter_cached()