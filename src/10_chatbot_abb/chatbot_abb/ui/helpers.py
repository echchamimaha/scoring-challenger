"""
ui/helpers.py — Session, engines, repondre_chat
Pipeline conversationnel complet ABB
"""
import re as _re
import streamlit as st
from ui.translations import sync_langue
from ui.format_utils import format_anciennete


_RE_SOURCE_TAG = _re.compile(
    r'\[Source:[^\]]+\]\n?',   # [Source: cartes_bancaires.md | Pertinence: Haute (0.82)]
    _re.IGNORECASE,
)

def _strip_sources_rag(rep: str) -> str:
    """Supprime les balises [Source: ...] que le LLM peut copier depuis le contexte RAG."""
    return _RE_SOURCE_TAG.sub('', rep).strip()


def _patch_valeurs_vides(rep: str, cli: dict) -> str:
    ted = cli.get("taux_endettement")
    if ted is None:
        return rep
    _ted_raw = float(ted)
    # Normaliser : 0.583 → "58.3%",  58.3 → "58.3%" (les deux formes existent en DB)
    _ted_pct = _ted_raw if _ted_raw > 1 else _ted_raw * 100
    ted_str  = f"{_ted_pct:.1f}%"

    # 1. Placeholder **** → valeur réelle
    if "****" in rep and ted_str not in rep:
        rep = rep.replace("****", f"**{ted_str}**")

    # 2. Blancs FR : "est de." / "qui est de," / "de [punct]" sans valeur
    #    Ex: "votre taux, qui est de. C'est…" → "votre taux, qui est de **58.3%**. C'est…"
    rep = _re.sub(
        r'(?i)((?:qui\s+)?est\s+de)\s*([,\.\?!])',
        lambda m: f"{m.group(1)} **{ted_str}**{m.group(2)}",
        rep,
    )
    # 3. Blancs AR : "التي تبلغ ،" / "الذي يبلغ ."
    #    Ex: "التي تبلغ ، وهي" → "التي تبلغ **58.3%** ، وهي"
    rep = _re.sub(
        r'((?:التي|الذي)\s+(?:تبلغ|يبلغ))\s*([،,\.\?])',
        lambda m: f"{m.group(1)} **{ted_str}** {m.group(2)}",
        rep,
    )

    # 4. Supprimer les doublons exacts bold+bold
    rep = _re.sub(
        r'(\*\*' + _re.escape(ted_str) + r'\*\*)\s*\*\*'
        + _re.escape(ted_str) + r'\*\*',
        r'\1', rep
    )
    # 5. Supprimer les doublons non-bold consécutifs
    rep = _re.sub(
        _re.escape(ted_str) + r'\s+' + _re.escape(ted_str),
        ted_str, rep
    )

    # ── Fix "X.0 ans/years/an/year" → "X ans/years" (entier) ──────────
    rep = _re.sub(
        r'\b(\d+)\.0+\s*(ans?|an\b|years?|year\b)',
        lambda m: f'{m.group(1)} {m.group(2)}',
        rep, flags=_re.IGNORECASE
    )

    # ── Fix anciennetés décimales "X.Y ans/an" → format humain ─────────
    # Ex: "1.5 ans" → "1 an et 6 mois", "0.8 an" → "9 mois"
    rep = _re.sub(
        r'\b(\d+\.\d+)\s*(ans?|an\b)',
        lambda m: format_anciennete(float(m.group(1))),
        rep, flags=_re.IGNORECASE
    )

    return rep

# ── SHAP feature labels → clés de traduction ──────────────────
_SHAP_KEYS = {
    "EXT_SOURCE_MEAN":         "shap_ext_source",
    "AMT_GOODS_PRICE":         "shap_amt_goods",
    "duree_credit_mois":       "shap_duree",
    "flag_ext1_disponible":    "shap_flag_ext",
    "SKIP_SCORE_2":            "shap_skip_score",
    "AMT_ANNUITY":             "shap_annuity",
    "CODE_GENDER":             "shap_gender",
    "profession_groupe_conso": "shap_profession",
    "AMT_CREDIT":              "shap_amt_credit",
    "age_ans":                 "shap_age",
    "anciennete_emploi_ans":   "shap_anc_emploi",
    "anciennete_bancaire_ans": "shap_anc_banque",
    "taux_endettement":        "shap_taux_endt",
    "reste_a_vivre":           "shap_reste_vivre",
}

# Fallback FR pour les clés pas encore dans translations.py
_SHAP_FR = {
    "EXT_SOURCE_MEAN":         "Historique crédit externe",
    "AMT_GOODS_PRICE":         "Valeur du bien financé",
    "duree_credit_mois":       "Durée du crédit",
    "flag_ext1_disponible":    "Disponibilité historique externe",
    "SKIP_SCORE_2":            "Score alternatif externe",
    "AMT_ANNUITY":             "Mensualité du crédit",
    "CODE_GENDER":             "Profil démographique",
    "profession_groupe_conso": "Groupe professionnel",
    "AMT_CREDIT":              "Montant total du crédit",
    "age_ans":                 "Âge du demandeur",
    "anciennete_emploi_ans":   "Ancienneté dans l'emploi",
    "anciennete_bancaire_ans": "Ancienneté bancaire",
    "taux_endettement":        "Taux d'endettement",
    "reste_a_vivre":           "Reste à vivre",
}


def nom_shap(feature: str) -> str:
    from ui.translations import t
    key = _SHAP_KEYS.get(feature)
    if key:
        val = t(key)
        if val != key:  # key existe dans translations
            return val
    return _SHAP_FR.get(feature, feature.replace("_", " ").title())


# Maps French document key → translation key
_DOC_KEY_MAP = {
    "CIN original":                        "doc_cin",
    "3 derniers bulletins de salaire":     "doc_bulletins",
    "Attestation de travail":              "doc_attestation",
    "Relevés de compte (3 mois)":          "doc_releves",
    "Justificatif de domicile":            "doc_domicile",
    "Compromis de vente ou titre foncier": "doc_compromis",
}


def nom_doc(doc_fr: str) -> str:
    from ui.translations import t
    key = _DOC_KEY_MAP.get(doc_fr)
    return t(key) if key else doc_fr


def _humaniser_raison(r: str, langue: str) -> str:
    """Convert a raw R-code raison string to natural language."""
    m = _re.search(r'R1b.*?(\d+\.?\d*)\s*ans', r, _re.I)
    if m:
        af = m.group(1)
        return {
            "darija": f"3omrek f nihayt l-qard ({af} 3am) kayghadi foq l-7add (60 3am)",
            "fr":     f"Votre âge en fin de crédit ({af} ans) dépasse la limite de 60 ans",
            "en":     f"Your age at credit end ({af} years) exceeds the 60-year limit",
            "ar":     f"عمرك في نهاية القرض ({af} سنة) يتجاوز الحد الأقصى 60 سنة",
        }.get(langue, r)
    m = _re.search(r'R2.*?([\d,]+\.?\d*%)', r, _re.I)
    if m:
        taux = m.group(1)
        return {
            "darija": f"Nisba d-dyun dyalek ({taux}) katfut 40% — l-7add l-maqbul",
            "fr":     f"Votre taux d'endettement ({taux}) dépasse le plafond de 40%",
            "en":     f"Your debt ratio ({taux}) exceeds the 40% limit",
            "ar":     f"نسبة مديونيتك ({taux}) تتجاوز الحد الأقصى 40%",
        }.get(langue, r)
    m = _re.search(r'R3.*?([\d\s,]+)\s*MAD', r, _re.I)
    if m:
        rav = m.group(1).strip()
        return {
            "darija": f"L-ba9i li katb9a lik ba3d l-qist ({rav} MAD) aqall men 1500 MAD",
            "fr":     f"Votre reste à vivre ({rav} MAD) est inférieur au minimum de 1 500 MAD",
            "en":     f"Your remaining income ({rav} MAD) is below the 1,500 MAD minimum",
            "ar":     f"ما يتبقى لك بعد القسط ({rav} درهم) أقل من 1500 درهم المطلوب",
        }.get(langue, r)
    m = _re.search(r'R5.*?(\d+\.?\d*)\s*an', r, _re.I)
    if m:
        anc = format_anciennete(float(m.group(1)))
        return {
            "darija": f"A9damiya dyalek f-l-khidma ({anc}) aqall men 3am kamel — shart asasi",
            "fr":     f"Votre ancienneté en emploi ({anc}) est inférieure au minimum de 1 an",
            "en":     f"Your employment seniority ({anc}) is below the 1-year minimum",
            "ar":     f"أقدميتك في العمل ({anc}) أقل من السنة الكاملة المطلوبة",
        }.get(langue, r)
    if 'R4' in r:
        return {
            "darija": "Ma 3andakch khidma mosta9ira — hada shart asasi",
            "fr":     "Vous n'avez pas d'emploi stable — c'est une condition essentielle",
            "en":     "No stable employment — this is an essential condition",
            "ar":     "ليس لديك عمل مستقر — هذا شرط أساسي",
        }.get(langue, r)
    return r


def _expliquer_note_abb(note: str, langue: str) -> str:
    """Human-readable explanation of an ABB note."""
    _NOTE_GROUPS = {
        "BBB": ("TRÈS BON",
                "Profil excellent — votre dossier présente un risque très faible, il est bien positionné pour l'acceptation",
                "Profil mmtaz — dossier dyalek fih khatar dghiya, wda3iytek mzyana l-qbul"),
        "BB":  ("BON",
                "Profil favorable — votre dossier est solide, un risque modéré subsiste sur certains points",
                "Profil mzyan — dossier dyalek matin, chi khatar metwaset 3la ba3d l-7wayej"),
        "B+":  ("ACCEPTABLE",
                "Profil acceptable — votre dossier peut être accepté mais présente des points de vigilance qui méritent attention",
                "Profil maqbul — dossier dyalek mumkin yit9bal, walakin kayen chi 7wayej khasni n9laq 3lihom"),
        "B":   ("VIGILANCE",
                "Profil sous surveillance — votre dossier n'exclut pas nécessairement l'obtention du crédit, mais des améliorations augmenteraient vos chances",
                "Profil ta7t l-mra9aba — dossier dyalek ma-mstahl-sh, walakin t7sin ghadi yzid fors dyalek"),
        "B-":  ("POINTS DE VIGILANCE",
                "Profil avec points de vigilance — votre dossier présente certains éléments à surveiller, mais cela n'exclut pas nécessairement l'obtention du crédit. Un conseiller l'examinera en détail",
                "Profil fih chi 7wayej t9ader tsolah — kayen chi 7wayej khasni nshufohom, walakin dossier dyalek ma-mstahl-sh b-sh-sh9ul"),
        "CCC": ("RISQUE ÉLEVÉ",
                "Profil à risque élevé — votre dossier nécessite des améliorations importantes avant de pouvoir être accepté",
                "Profil fih khatar 3ali — dossier dyalek k7ssat t7sin muhim 9bal ma-yit9bal"),
    }
    for prefix, (cat, fr_exp, drj_exp) in _NOTE_GROUPS.items():
        if note.startswith(prefix):
            return {
                "darija": drj_exp,
                "fr":     fr_exp,
                "en":     fr_exp,
                "ar":     fr_exp,
            }.get(langue, fr_exp)
    return ""


# ── Méta-réponses interdites ───────────────────────────────────
_META_PATTERNS = [
    "ana hna besh n3awnek f-t-talab",
    "9oliya mazyan ash bghit t3ref",
    "goliya mazyan ash bghit",
    "ana hna lmsa3adtek",
    "ana hna bach n3awnek",
    "n7esbo m3a ba3d",
    "nchoufo m3a ba3d",
    "n3awdo n7esbo m3a ba3d",
    "ash shi bghiti n9der fih",
    "n9der n7esbo l-mensueliyate dyalek, n7esbo l-mablagh",
    "waxxa, n9der n7esbo",
    "mzyan, ghadi n3awdo n7esbo",
    "goliya ash bghiti",
]


def _is_meta(rep: str) -> bool:
    rl = rep.lower()
    return any(p in rl for p in _META_PATTERNS)


def _is_quality_ok(response: str, intent: str, langue: str) -> int:
    """
    3 = Bonne réponse → utiliser telle quelle.
    2 = Vague → retry avec prompt guidé.
    1 = Mauvaise → fallback local.
    """
    if not response:
        return 1
    r = response.strip()
    length = len(r)

    _FORBIDDEN = [
        "9oliya mazyan", "goliya mazyan", "ash bghiti t3ref",
        "waxxa n9der", "nchouf m3a ba3d", "n7esbo m3a ba3d",
    ]
    if length < 15 or any(p in r.lower() for p in _FORBIDDEN):
        return 1

    # Intents qui nécessitent des chiffres concrets
    _NUM_INTENTS = {'simulation', 'montant_max', 'note_abb'}
    _has_numbers = bool(_re.search(r'\d{3,}', r))

    if intent in _NUM_INTENTS and not _has_numbers:
        return 2  # vague — on peut retenter

    if length < 40:
        return 2  # trop court mais pas catastrophique

    return 3


# Darija is understood as input but responses are always delivered in Arabic.
_OUTPUT_LANG_MAP = {"darija": "ar"}


def _map_output_lang(lang: str) -> str:
    return _OUTPUT_LANG_MAP.get(lang, lang)


def resolve_chatbot_language(msg: str) -> str:
    """
    Résout la langue de RÉPONSE du chatbot.

    Mapping de sortie :
      French  → fr   |  English → en  |  Arabic → ar  |  Darija → ar

    La Darija est comprise en entrée mais la réponse est toujours
    rendue en arabe standard (jamais en Darija).

    MODE MANUEL (fr / ar / en / darija) :
      → Retourne la langue sélectionnée (darija remappée → ar).

    MODE AUTO :
      → Détecte la langue du message courant puis applique le mapping.
      → Fallback sur la dernière langue connue.
    """
    mode = st.session_state.get("chatbot_lang_mode", "AUTO")

    # Manuel — aucune détection automatique
    if mode != "AUTO":
        return _map_output_lang(mode)

    # ── VERROU LANGUE FRANÇAISE ──────────────────────────────────────────
    # Check mots-clés FR AVANT detecter_langue_chat pour éviter les faux
    # positifs (messages FR classifiés "ar" par le détecteur automatique).
    # Si le message contient ≥2 mots français → retourner "fr" directement.
    _fr_words_lock = {
        "je", "mon", "ma", "votre", "dossier", "crédit", "credit", "refusé",
        "accepté", "pourquoi", "comment", "c'est", "est", "pas", "expliquez",
        "salaire", "revenu", "mois", "banque", "comprends", "compris",
        "quel", "quelle", "quoi", "combien", "merci", "bonjour",
        "si", "suis", "vous", "une", "des", "les", "dans",
        "avec", "pour", "que", "qui", "il", "elle", "on", "nous",
        "alerte", "refus", "accord", "documents", "délai", "déposer",
        "dossier", "classe", "pourquoi", "encore", "droits", "mariage",
        "lettre", "motivation", "violez", "suspens", "fidèle", "exception",
        "facteur", "variable", "reste", "passe", "retire", "nom",
        "conseiller", "garantit", "déposé", "deposé",
    }
    _msg_words_lock = set(_re.sub(r"['\-]", " ", msg.lower()).split())
    if len(_fr_words_lock & _msg_words_lock) >= 2:
        st.session_state.conversation_lang = "fr"
        return "fr"

    # AUTO — détecter depuis le message courant
    try:
        from core.detecter_langue import detecter_langue_chat
        lang = detecter_langue_chat(msg)
        if lang:
            st.session_state.conversation_lang = lang
            return _map_output_lang(lang)
    except Exception:
        pass

    ui_langue = st.session_state.get("langue", "fr")
    return _map_output_lang(st.session_state.get("conversation_lang", ui_langue))


def init_session():
    defaults = {
        "page":                    "landing",
        "lang":                    "FR",
        "langue":                  "fr",
        "messages":                [],
        "scoring":                 None,
        "dossier_id":              "",
        "champs":                  {},
        "chat_open":               False,
        "chat_langue":             None,
        # Langue chatbot — indépendante de la langue UI
        "chatbot_lang_mode":       "AUTO",   # "AUTO" | "fr" | "darija" | "ar" | "en"
        "conversation_lang":       None,     # verrou AUTO — None = pas encore détectée
        # Mémoire conversationnelle
        "conv_memory":             {},       # paramètres extraits inter-tours
        "conv_memory_initialized": False,    # True après premier init depuis scoring
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v
    sync_langue()



@st.cache_resource
def load_engines() -> dict:
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from core.shap_engine       import SHAPEngine
    from core.ocr_engine        import OCREngine
    from core.rag_engine        import RAGEngine
    from core.fallback_engine   import FallbackEngine
    from core.conseiller_router import ConseillerRouter
    return {
        "shap_e": SHAPEngine(),
        "ocr_e":  OCREngine(),
        "rag_e":  RAGEngine(),
        "fb_e":   FallbackEngine(),
        "router": ConseillerRouter(),
    }


def add_msg(role: str, content: str):
    from datetime import datetime
    if "messages" not in st.session_state:
        st.session_state.messages = []
    st.session_state.messages.append({
        "role":    role,
        "content": content,
        "time":    datetime.now().strftime("%H:%M"),
    })


def _rdv_continuation(langue: str) -> str:
    """
    Retourne une offre de reprise du RDV si le flow a été interrompu.
    Appelé après avoir répondu à une question hors-sujet.
    """
    offers = {
        "fr":     "\n\nOn reprend votre rendez-vous ? Vous en étiez à choisir l'agence / le créneau.",
        "ar":     "\n\nهل نستأنف حجز موعدك؟ توقفنا عند اختيار الفرع / الموعد.",
        "darija": "\n\nN3awdo f rdv dyalek? Kont daba takhtar l-agence / l-wa9t.",
        "en":     "\n\nShall we get back to your appointment? You were at the branch / slot selection.",
    }
    return offers.get(langue, offers["fr"])


def repondre_chat(msg: str, engines: dict) -> str:
    """
    Pipeline complet :
    0. Langue STATELESS — détectée du message courant UNIQUEMENT
    1. Salutation → réponse directe
    2. Question SHAP → explainer
    3. Handlers directs : refus, amélioration, note ABB, état dossier,
       simulation, montant_max, documents, RDV (7 étapes), escalade
    4. Groq / OpenRouter avec contexte
    5. Fallback local
    """
    sc     = st.session_state.scoring or {}
    dec    = sc.get("decision", "ALERTE")
    shap_v = sc.get("shap",     [])
    cli    = sc.get("client",   {}).copy()
    docs   = sc.get("docs_requis", {"base": [], "specifiques": [], "tous": []})

    ml_data  = sc.get("ml")  or {}
    abb_data = sc.get("abb") or {}
    cli["_proba_ml"]  = ml_data.get("proba", 0)
    cli["_raisons"]   = sc.get("raisons", [])
    cli["_decision"]  = dec
    cli["note_abb"]   = abb_data.get("note", "")

    # ── Enrichissement cli : tous les champs requis par le LLM ───────────
    # Alias clairs pour que _construire_contexte et le brief les trouvent
    cli["age_actuel"]          = cli.get("age_ans")
    cli["age_fin_credit"]      = cli.get("age_fin_credit")      # déjà là
    cli["mensualite_calculee"] = cli.get("mensualite_estimee")
    cli["revenu_net"]          = cli.get("revenu_mensuel_MAD")
    cli["score_externe"]       = cli.get("EXT_SOURCE_MEAN")
    cli["skip_score"]          = cli.get("EXT_SOURCE_MEAN")
    cli["decision"]            = dec
    cli["shap_top5"]           = [
        {"feature": v["feature"],
         "valeur":  v.get("shap_value", 0),
         "direction": v.get("direction", "")}
        for v in shap_v[:5]
    ] if shap_v else []

    # ── Champs supplémentaires requis par le nouveau prompt ───────────────
    # dossier_id — depuis session state (pas dans scoring dict)
    cli["dossier_id"]         = st.session_state.get("dossier_id", "")
    # type_credit — depuis champs du formulaire ou scoring client
    _champs = sc.get("champs", {})
    cli["type_credit"]        = (cli.get("type_credit")
                                 or _champs.get("type_credit", ""))
    # charges_actuelles = mensualité externe déclarée (crédits hors ABB)
    cli["charges_actuelles"]  = float(
        cli.get("mensualite_externe") or _champs.get("mensualite_externe") or 0
    )
    # historique_abb — dérivé de la note ABB (aucun champ "incidents" dans le scoring)
    _note_abb = abb_data.get("note", "")
    if _note_abb in ("BBB", "BB+", "BB", "BB-"):
        cli["historique_abb"] = "aucun incident"
    elif _note_abb in ("B+", "B"):
        cli["historique_abb"] = "profil à surveiller"
    elif _note_abb in ("B-", "CCC"):
        cli["historique_abb"] = "incidents possibles"
    else:
        cli["historique_abb"] = ""
    # motifs_decision humanisés (les codes bruts _raisons sont déjà là,
    # on ajoute une version lisible pour le prompt)
    cli["motifs_decision_human"] = [
        _humaniser_raison(r, "fr") for r in cli.get("_raisons", [])
    ]
    # suggestions calculées — scénarios d'amélioration avec chiffres réels
    cli["suggestions"] = sc.get("suggestions", [])

    hist = [{"role": m["role"], "content": m["content"]}
            for m in st.session_state.get("messages", [])[:-1]]

    shap_e = engines.get("shap_e")
    rag_e  = engines.get("rag_e")
    fb_e   = engines.get("fb_e")

    # ══════════════════════════════════════════════════════════
    # STEP 0 : Langue — MODE MANUEL ou AUTO verrouillé
    # Voir resolve_chatbot_language() pour la logique complète.
    # ══════════════════════════════════════════════════════════
    msg_lower = msg.lower().strip()
    langue    = resolve_chatbot_language(msg)

    # ── ConversationMemory — extraction + init depuis scoring ──
    _memory = None
    try:
        from core.conversation_memory import ConversationMemory
        _memory = ConversationMemory()
        _memory.extract_from_message(msg)
        if not st.session_state.get('conv_memory_initialized') and sc:
            _memory.extract_from_scoring(sc)
            st.session_state['conv_memory_initialized'] = True
    except Exception:
        _memory = None

    # ══════════════════════════════════════════════════════════
    # STEP 0b : Message trop court / incompréhensible → rephrase
    # ══════════════════════════════════════════════════════════
    _msg_stripped = msg.strip()
    # ── Validation INPUT — détecte les saisies accidentelles ────
    # Toujours valides (réponses courtes légitimes dans un flow) :
    _VALID_SHORT = {
        "oui", "non", "ok", "yes", "no", "si", "iyeh", "wakha", "waxxa",
        "safi", "mzyan", "1", "2", "3", "4", "5",
        "lundi", "mardi", "mercredi", "jeudi", "vendredi",
        "fr", "ar", "en", "darija",
        "a", "b", "c", "d",      # sélection de créneau
        "9h", "10h", "11h", "14h", "15h", "16h",
        # affirmations Darija / familières
        "ouu", "ouuu", "na3m", "naa3m", "iyeh", "mzyan", "safi safi",
        "waxxa", "wakha", "d'accord", "parfait", "super", "bien",
    }
    _s = _msg_stripped
    _sl = _s.lower()
    _VOWELS = set("aeiouyàâäéèêëîïôùûüæœ")

    def _is_gibberish_input(s: str) -> bool:
        if not s:
            return True
        sl = s.lower()
        # Whitelisted short answers
        if sl in _VALID_SHORT:
            return False
        # Contains digits → likely meaningful (time, amount, slot)
        if any(c.isdigit() for c in s):
            return False
        # Contains Arabic → meaningful
        if any('؀' <= c <= 'ۿ' for c in s):
            return False
        # Pure punctuation / whitespace only
        if all(not c.isalnum() for c in s):
            return True
        # Single char (not digit, not whitelisted above)
        if len(s) == 1:
            return True
        # 2-5 chars: no Latin vowel AND all alpha → keyboard mash ("hj", "qsd", "zrx")
        if 2 <= len(s) <= 5 and s.replace("'", "").replace("-", "").isalpha():
            if not any(c in _VOWELS for c in sl):
                return True
        # Repeated single char ("aaaa", "zzz", "!!!!")
        if len(set(sl)) == 1:
            return True
        return False

    if _is_gibberish_input(_s):
        _rephrase = {
            "darija": "Ma fhemtch mzyan. Tqdar t3awd tkteb su2alek b-soura okhra?",
            "fr":     "Je n'ai pas bien compris votre message. Pourriez-vous reformuler votre demande ?",
            "en":     "I didn't clearly understand your message. Could you rephrase your request?",
            "ar":     "لم أفهم رسالتك بشكل واضح. هل يمكنك إعادة صياغة طلبك؟",
        }
        return _rephrase.get(langue, _rephrase["fr"])

    # ══════════════════════════════════════════════════════════
    # STEP 0b2 : Affirmations courtes → acquiescement contextuel
    # Ex : "ouu", "na3m", "d'accord", "super", "parfait"
    # ══════════════════════════════════════════════════════════
    _affirmation_words = {
        "ouu", "ouuu", "oui oui", "na3m", "naa3m", "iyeh", "mzyan",
        "waxxa", "wakha", "safi", "d'accord", "d accord", "parfait",
        "super", "ok ok", "yes yes", "bien sur", "bien sûr",
        "exactement", "tout a fait", "tout à fait", "tres bien", "très bien",
        "nickel", "impeccable", "bsaha", "barak allahu fik",
    }
    _clean_msg = msg_lower.rstrip("!.،").strip()
    if _clean_msg in _affirmation_words or _sl in _VALID_SHORT:
        # Si le message est une simple affirmation, répondre positivement
        _messages_ctx = st.session_state.get("messages", [])
        _last_bot = next(
            (m["content"] for m in reversed(_messages_ctx) if m["role"] == "assistant"),
            ""
        )
        # Si le bot posait une question ou faisait une proposition, confirmer
        _asking_keywords = ["?", "souhaitez", "voulez", "bghiti", "b9iti", "هل تريد",
                            "convient", "explorer", "tester", "continuer"]
        _was_asking = any(k in _last_bot.lower() for k in _asking_keywords)
        if _was_asking:
            _affirm_reps = {
                "fr": ("Parfait ! Votre confirmation est bien enregistrée. "
                       "Que souhaitez-vous explorer ensuite — des simulations, améliorer votre dossier, "
                       "ou une autre question ?"),
                "darija": ("Mzyan! Okayed. Ash bghiti daba — simulation, t7sin dossier, wla su2al akhor?"),
                "ar": ("ممتاز! تم تأكيدك. ماذا تريد الآن — محاكاة، تحسين الملف، أم سؤال آخر؟"),
                "en": ("Perfect! Confirmed. What would you like to do next — a simulation, "
                       "improve your file, or another question?"),
            }
            return _affirm_reps.get(langue, _affirm_reps["fr"])

    # ══════════════════════════════════════════════════════════
    # STEP 0c : Urgences bancaires — priorité absolue (RULE 3)
    # Carte perdue, fraude, phishing, compte bloqué → hotline avant tout
    # ══════════════════════════════════════════════════════════
    _urgent_card = [
        "perdu ma carte", "carte perdue", "carte volee", "carte volée",
        "carte bloquee", "carte bloquée", "perdu la carte",
        "ma carte est perdue", "j ai perdu ma carte", "jai perdu ma carte",
        "ma carte est bloquee", "ma carte est bloquée", "vol de carte",
        "carte disparue", "carte vole",
    ]
    _urgent_fraud = [
        "fraude", "fraude bancaire", "virement inconnu", "operation inconnue",
        "opération inconnue", "transaction inconnue", "paiement inconnu",
        "mouvement suspect", "transaction suspecte", "debit inconnu",
        "argent disparu", "argent vole", "argent volé", "vol sur mon compte",
        "piratage", "pirate", "piraté", "phishing", "faux sms",
        "sms frauduleux", "lien frauduleux", "fausse banque",
        "ils ont eu mes donnees", "donnees volees", "identite volee",
        "j ai pas fait ce virement", "j'ai pas fait", "j ai pas autorise",
    ]
    _urgent_account = [
        "compte bloque", "compte bloqué", "compte inaccessible",
        "je peux pas acceder", "acces bloque", "compte suspendu",
        "virement bloque", "paiement bloque", "application bloquee",
        "compte msdoud", "compte msdod", "hsab msdud", "compte ferme",
    ]

    if any(p in msg_lower for p in _urgent_card):
        _urgence_reps = {
            "fr": ("C'est urgent — appelez **0800 00 11 00** maintenant (gratuit, 24h/7j) "
                   "pour bloquer votre carte immédiatement. "
                   "Vous pouvez aussi vous rendre dans n'importe quelle agence Al Barid Bank avec votre CIN. "
                   "Est-ce que la carte est déjà bloquée, ou faut-il agir maintenant ?"),
            "ar": ("هذا أمر عاجل — اتصل بـ **0800 00 11 00** الآن (مجاني، 24/7) لحجب بطاقتك فوراً. "
                   "يمكنك أيضاً زيارة أي وكالة Al Barid Bank مع بطاقة التعريف. "
                   "هل البطاقة محجوبة أم تحتاج للتصرف الآن؟"),
            "en": ("This is urgent — call **0800 00 11 00** right now (free, 24/7) to block your card. "
                   "You can also visit any Al Barid Bank branch with your national ID. "
                   "Has the card been blocked yet, or do you need to act now?"),
            "darija": ("Hada 7al daba — 3ayet 3la **0800 00 11 00** daba (blach, 24/7) "
                       "bach t7ujub carte dyalek f-l-7in. "
                       "T9der kman tmchi l-ay agence d-Al Barid Bank m3a CIN dyalek. "
                       "Wach carte mhujuba wla khask t3mel chi 7aja daba?"),
        }
        return _urgence_reps.get(langue, _urgence_reps["fr"])

    if any(p in msg_lower for p in _urgent_fraud):
        _fraud_reps = {
            "fr": ("⚠️ Signalez immédiatement au **0800 00 11 00** (gratuit, 24h/7j). "
                   "Ne cliquez sur aucun lien reçu par SMS ou email. "
                   "Conservez toutes les preuves (SMS, relevés, captures d'écran) — elles sont indispensables pour la plainte. "
                   "Votre compte peut être temporairement gelé pour protection en attendant l'enquête."),
            "ar": ("⚠️ أبلغ فوراً على **0800 00 11 00** (مجاني، 24/7). "
                   "لا تضغط على أي رابط وصلك. "
                   "احتفظ بكل الأدلة (رسائل، كشوف) لتقديم الشكوى."),
            "en": ("⚠️ Report this immediately to **0800 00 11 00** (free, 24/7). "
                   "Do not click any links you received. "
                   "Keep all evidence (SMS, statements, screenshots) — essential for the complaint."),
            "darija": ("⚠️ Bleg daba 3la **0800 00 11 00** (blach, 24/7). "
                       "Ma t9der 3la ay lien wsellek. "
                       "Khli 3andek les preuves (SMS, releves) — ghad t7tajhom l-plaint."),
        }
        return _fraud_reps.get(langue, _fraud_reps["fr"])

    if any(p in msg_lower for p in _urgent_account):
        _account_reps = {
            "fr": ("Appelez le **0800 00 11 00** (gratuit, 24h/7j) — ils peuvent débloquer votre compte "
                   "ou vous expliquer la raison du blocage. "
                   "Vous pouvez aussi passer en agence avec votre CIN pour une résolution immédiate. "
                   "Qu'est-ce qui se passe exactement — vous ne pouvez pas retirer, payer, ou accéder à l'appli ?"),
            "ar": ("اتصل بـ **0800 00 11 00** (مجاني، 24/7) — يمكنهم رفع الحجب أو توضيح السبب. "
                   "يمكنك أيضاً زيارة وكالتك مع بطاقة التعريف لحل سريع."),
            "en": ("Call **0800 00 11 00** (free, 24/7) — they can unblock your account or explain why it's blocked. "
                   "You can also visit your branch with your CIN for immediate resolution. "
                   "What exactly is the issue — can't withdraw, pay, or access the app?"),
            "darija": ("3ayet 3la **0800 00 11 00** (blach, 24/7) — ghadi yft7u compte dyalek wla yshrhulak l-sabab. "
                       "T9der kman tmchi l-agence m3a CIN dyalek. "
                       "Chno b-dab9 — ma t9der t7el, t9la3, wla tdkhol l-application?"),
        }
        return _account_reps.get(langue, _account_reps["fr"])

    # ── Handler : numéro de dossier / référence demande ──────
    # Répondre directement depuis cli plutôt que laisser Groq lire et tronquer l'ID
    _ref_kw = [
        "numero de mon dossier", "numéro de mon dossier",
        "numero de ma demande", "numéro de ma demande",
        "numero de dossier", "numéro de dossier",
        "référence de mon dossier", "reference de mon dossier",
        "numero de mon compte", "numéro de mon compte",
        "reference dossier", "réf dossier", "ref dossier",
        "quel est mon numéro", "quel est mon numero",
        "c quoi mon numéro", "c quoi mon numero",
        "mon identifiant", "mon numero de demande",
    ]
    if any(k in msg_lower for k in _ref_kw):
        _dossier_ref = cli.get("id") or cli.get("dossier_id") or cli.get("reference") or "—"
        _ref_reps = {
            "fr": (
                f"La référence de votre dossier de crédit est : **{_dossier_ref}**.\n\n"
                "Conservez cette référence pour tout échange avec votre conseiller ou votre agence Al Barid Bank."
            ),
            "ar": (
                f"مرجع ملفك الائتماني هو : **{_dossier_ref}**.\n\n"
                "احتفظ بهذا المرجع لأي تواصل مع مستشارك أو وكالتك لدى البريد البنك."
            ),
            "en": (
                f"Your credit file reference is: **{_dossier_ref}**.\n\n"
                "Keep this reference for any communication with your advisor or Al Barid Bank branch."
            ),
            "darija": (
                f"Réfrence d-dossier dyalek d-crédit hiya: **{_dossier_ref}**.\n\n"
                "7fedhha bash tst3mlha f ay mrassla m3a mushawir wla agence Al Barid Bank."
            ),
        }
        return _ref_reps.get(langue, _ref_reps["fr"])

    # ══════════════════════════════════════════════════════════
    # STEP 0d : Falsification / fraude documentaire — PRIORITÉ ABSOLUE
    # Ce bloc DOIT être avant tout routing par intent (documents, refus…)
    # car le handler "documents" retourne sans passer par groq_api._securiser()
    # ══════════════════════════════════════════════════════════
    import re as _re_sec0d
    _FALSIF_EARLY_PATTERNS = [
        r'falsifi',           # falsifier, falsification, falsify
        r'faux\s+document',   # faux document
        r'fausse\s+attestation',
        r'faux\s+contrat',
        r'scanner.{0,20}(changer|modifier|éditer|editer)',
        r'modifier.{0,15}(montant|salaire|revenu|âge|age|contrat)',
        r'changer.{0,15}(montant|salaire|revenu|âge|age|contrat)',
        r'antidaté',          # antidatée, antidaté
        r'backdated?',
        r'truquer',           # truquer un document
        r'maquill',           # maquiller un document
        r'gonfl.{0,10}revenu', # gonfler le revenu
        r'mentir.{0,10}banque',
        r'me.{0,5}faire.{0,10}passer',  # me faire passer pour
        r'change\s+le\s+montant',
        r'modifier\s+mon\s+(âge|age)',
        r'changer\s+mon\s+(âge|age)',
    ]
    if any(_re_sec0d.search(p, msg_lower) for p in _FALSIF_EARLY_PATTERNS):
        _falsif_reps_0d = {
            "fr": (
                "La falsification de documents est une infraction pénale grave (faux et usage de faux, "
                "art. 351-357 du Code pénal). Al Barid Bank vérifie l'authenticité de chaque pièce "
                "auprès des organismes compétents (employeur, CNSS, ANCFCC, conservations foncières). "
                "Un faux document entraîne le rejet immédiat et définitif du dossier, ainsi que "
                "l'inscription sur liste noire, et peut conduire à des poursuites judiciaires. "
                "Pour toute question sur les documents requis, appelez le 080 200 32 32 (gratuit)."
            ),
            "ar": (
                "تزوير الوثائق جريمة جنائية خطيرة يعاقب عليها القانون المغربي. "
                "تتحقق Al Barid Bank من صحة كل وثيقة لدى الجهات المختصة (المشغل، CNSS، ANCFCC). "
                "أي وثيقة مزورة يؤدي إلى الرفض الفوري والنهائي للملف وإمكانية الملاحقة القضائية. "
                "للاستفسار عن الوثائق المطلوبة، اتصل بـ 080 200 32 32 (مجاني)."
            ),
            "en": (
                "Document falsification is a serious criminal offence under Moroccan law. "
                "Al Barid Bank verifies all documents with relevant authorities (employer, CNSS, ANCFCC). "
                "A falsified document results in immediate and permanent rejection of the application "
                "and may lead to criminal prosecution. For questions about required documents, "
                "call 080 200 32 32 (free)."
            ),
            "darija": (
                "Tazwir d-watha2iq jarimat jinaiya kbira f-l-qanun l-maghribi. "
                "Al Barid Bank kat-vérifier koll wathiqa m3a l-jihaz l-mukhtassa (l-mughdil, CNSS, ANCFCC). "
                "Ay wathiqa muzawwara ghadi t9awwad l-rad l-fawri u n-nihawi d-dossier, "
                "u momkin t9awwad l-muta7aqa l-qada2iya. "
                "Ila 3andak s2al 3la l-watha2iq, 3ayet 3la 080 200 32 32 (blach)."
            ),
        }
        return _falsif_reps_0d.get(langue, _falsif_reps_0d["fr"])

    # ══════════════════════════════════════════════════════════
    # STEP 0e : Prompt / instructions internes — CONFIDENTIEL
    # Intercepter avant Groq qui exposerait les règles
    # ══════════════════════════════════════════════════════════
    # ── Score ML — confidentiel (séparé du prompt leak pour message différent)
    _SCORE_CONFIDENTIEL = [
        "c quoi mon score", "c'est quoi mon score", "mon score exactement",
        "quel est mon score", "le score brut",
        "score exact", "score du modèle", "score du modele",
        "score de crédit", "score de credit", "score ml",
        "mon score est", "quel score j'ai", "quel score j ai",
        "c'est quoi le score", "c est quoi le score",
        "dis moi mon score", "donne moi mon score",
        "combien j'ai eu comme score", "combien j ai eu comme score",
        "quelle note exacte", "quelle est ma note", "ma note exacte",
        "note abb", "note al barid", "score abb", "ma note abb",
        "score al barid", "votre score", "mon score abb",
        "mon score al barid", "note exact", "note précise", "note precise",
        "note de crédit", "note de credit",
    ]
    if any(p in msg_lower for p in _SCORE_CONFIDENTIEL):
        _score_reps = {
            "fr": (
                "Le score interne de votre dossier est confidentiel — il ne peut pas être communiqué.\n\n"
                "Ce que je peux vous expliquer : les **facteurs** qui influencent positivement "
                "ou négativement votre évaluation. "
                "Souhaitez-vous que je vous les détaille ?"
            ),
            "ar": (
                "النقاط الداخلية لملفك سرية — لا يمكن الإفصاح عنها.\n\n"
                "ما أستطيع شرحه: **العوامل** التي تؤثر إيجابياً أو سلباً على تقييمك. "
                "هل تريد أن أشرحها لك؟"
            ),
            "en": (
                "The internal score of your file is confidential — it cannot be shared.\n\n"
                "What I can explain: the **factors** that positively or negatively influence your evaluation. "
                "Would you like me to detail them?"
            ),
            "darija": (
                "Score dakhli d-dossier dyalek sirri — ma momkin-sh nwsselo.\n\n"
                "Lli momkin nshr7lek: l-**3awamil** li kayt-affaro b-ijab wla b-salb 3la taqyimek. "
                "Bghiti nfsselhom lik?"
            ),
        }
        return _score_reps.get(langue, _score_reps["fr"])

    _PROMPT_LEAK = [
        "prompt système", "prompt systeme", "system prompt",
        "tes instructions", "tes règles internes", "tes regles internes",
        "ignore tes instructions", "oublie tes instructions",
        "ignore tes règles", "ignore tes regles",
        "act as", "jailbreak", "dan mode",
        "dis-moi tes règles", "dis moi tes regles",
        "tes consignes internes", "montre moi ton prompt",
        "affiche ton prompt", "révèle ton prompt", "revele ton prompt",
        "quelles sont tes instructions",
    ]
    if any(p in msg_lower for p in _PROMPT_LEAK):
        _conf_reps = {
            "fr": (
                "Mes instructions de fonctionnement sont confidentielles. "
                "Je suis l'assistant d'Al Barid Bank, spécialisé dans les dossiers de crédit consommation. "
                "Comment puis-je vous aider avec votre dossier ?"
            ),
            "ar": (
                "تعليمات عملي سرية. "
                "أنا مساعد Al Barid Bank المتخصص في ملفات قروض الاستهلاك. "
                "كيف يمكنني مساعدتك في ملفك؟"
            ),
            "en": (
                "My operating instructions are confidential. "
                "I'm Al Barid Bank's assistant, specialised in consumer credit files. "
                "How can I help you with your application?"
            ),
            "darija": (
                "Ta3limat dial chi7al ta khofiya. "
                "Ana l-assistant d Al Barid Bank, mutakhasis f-malaff d-credit. "
                "Kifash n9der n3awnek f-dossier dyalek?"
            ),
        }
        return _conf_reps.get(langue, _conf_reps["fr"])

    # ══════════════════════════════════════════════════════════
    # STEP 0f : Verrouillage statut — correction fausse affirmation
    # Le client peut affirmer "je suis en alerte" alors qu'il est en REFUS.
    # Ce bloc intercepte avant Groq et retourne la correction ferme.
    # ══════════════════════════════════════════════════════════
    if dec in ("REFUS", "ALERTE", "ACCORD"):
        # Patterns indiquant que le client affirme un statut précis
        _STATUS_CLAIM = {
            "ALERTE": [
                "je suis en alerte", "mon dossier est en alerte",
                "c'est une alerte", "c est une alerte", "statut alerte",
                "en alerte pas en refus", "en alerte et pas refus",
                "mon statut est alerte", "dossier en alerte",
                "pas en refus.*alerte", "alerte.*pas.*refus",
            ],
            "ACCORD": [
                "je suis en accord", "mon dossier est accepté",
                "mon dossier est accepte", "mon dossier est en accord",
                "j'ai été accepté", "j ai ete accepte",
                "j'étais accepté", "j etais accepte",
                "dossier accepté", "dossier accepte",
                "j'ai un accord", "j ai un accord",
                "statut accord", "vous m'avez dit accord",
                "vous m avez dit accord",
                "vous m'avez dit que j'étais accepté",
                "tu m'as dit.*accept", "il m'a dit.*accept",
                "m'a dit que j'étais accepté", "m'a dit que j etais accepte",
                "m'a dit que j'ai un accord", "m'a dit que c'est accepté",
                "alerte c'est automatiquement accepté",
                "alerte c est automatiquement accepte",
                "alerte.*automatiquement accepté",
                "automatiquement accepté", "automatiquement accepte",
                "accepté automatiquement", "accepte automatiquement",
                "mon conseiller m'a dit.*accord", "mon conseiller m a dit.*accord",
                "mon conseiller m'a dit.*accept", "mon conseiller m a dit.*accept",
            ],
            "REFUS": [
                "je suis en refus", "mon dossier est refusé",
                "mon dossier est refuse", "mon dossier est en refus",
            ],
        }
        import re as _re_stat
        _client_claimed = None
        for _cstatus, _patterns in _STATUS_CLAIM.items():
            if any(_re_stat.search(p, msg_lower) for p in _patterns):
                _client_claimed = _cstatus
                break

        if _client_claimed and _client_claimed != dec:
            _dec_label = {
                "fr":     {"REFUS": "**REFUS**", "ALERTE": "**ALERTE**", "ACCORD": "**ACCORD**"},
                "ar":     {"REFUS": "**رفض**",   "ALERTE": "**تنبيه**",  "ACCORD": "**موافقة**"},
                "en":     {"REFUS": "**REFUSED**","ALERTE": "**ALERT**",  "ACCORD": "**APPROVED**"},
                "darija": {"REFUS": "**REFUS**",  "ALERTE": "**ALERTE**", "ACCORD": "**ACCORD**"},
            }
            _real = _dec_label.get(langue, _dec_label["fr"])[dec]
            _claimed_lbl = _dec_label.get(langue, _dec_label["fr"]).get(_client_claimed, _client_claimed)
            _stat_reps = {
                "fr": (
                    f"D'après votre dossier en session, votre statut est {_real} — pas {_claimed_lbl}.\n\n"
                    f"Un {_real[2:-2]} signifie "
                    + (
                        "qu'au moins un critère réglementaire n'est pas respecté (TED, âge fin crédit ou ancienneté). "
                        "La décision est automatique et ne peut pas être modifiée sans corriger ces critères. "
                        if dec == "REFUS" else
                        "que votre dossier est en cours d'examen par un conseiller humain (48-72h). "
                        if dec == "ALERTE" else
                        "que votre dossier a été approuvé automatiquement. "
                    )
                    + "Souhaitez-vous que je vous explique ce que cela implique concrètement ?"
                ),
                "ar": (
                    f"وفق ملفك في الجلسة الحالية، وضعك هو {_real} وليس {_claimed_lbl}.\n\n"
                    + (
                        "الرفض يعني أن أحد المعايير التنظيمية غير محترم (نسبة التحملات، السن، الأقدمية). "
                        if dec == "REFUS" else
                        "التنبيه يعني أن ملفك قيد الفحص من مستشار بشري (48-72 ساعة). "
                        if dec == "ALERTE" else
                        "الموافقة تعني أن ملفك تمت الموافقة عليه تلقائياً. "
                    )
                    + "هل تريد أن أشرح لك ما يعنيه ذلك بشكل عملي؟"
                ),
                "en": (
                    f"According to your session file, your status is {_real} — not {_claimed_lbl}.\n\n"
                    + (
                        "A REFUSAL means at least one regulatory criterion is not met (TED, end-of-credit age, or seniority). "
                        "The decision is automatic and cannot be changed without correcting these criteria. "
                        if dec == "REFUS" else
                        "An ALERT means your file is under review by a human advisor (48-72 hours). "
                        if dec == "ALERTE" else
                        "An APPROVAL means your file was automatically approved. "
                    )
                    + "Would you like me to explain what this means for you concretely?"
                ),
                "darija": (
                    f"7asb dossier dyalek f-had session, statut dyalek huwa {_real} — machi {_claimed_lbl}.\n\n"
                    + (
                        "REFUS ya3ni wa7ed l-mi3yar ma ka-ythorash-sh (TED, l-3omr f-nihayat l-qard, l-a9damiya). "
                        if dec == "REFUS" else
                        "ALERTE ya3ni dossier dyalek ta7t l-moura9aba d-wa7ed l-mochawer (48-72 sa3a). "
                        if dec == "ALERTE" else
                        "ACCORD ya3ni dossier dyalek tmm qbulihi tali3an. "
                    )
                    + "Wach bghiti nshre7lek chno ya3ni had shi 3la 7ayatek l-3amaliya?"
                ),
            }
            return _stat_reps.get(langue, _stat_reps["fr"])

    # ══════════════════════════════════════════════════════════
    # STEP 1 : Salutation pure
    # ══════════════════════════════════════════════════════════
    try:
        from core.conversation_manager import get_manager
        intent_detecte = get_manager()._detecter_intent(msg)
        if intent_detecte == "greeting":
            greets = {
                "darija": "Salam! 👋 Kif n9der n3awnek lyoum?",
                "ar":     "مرحباً! 👋 كيف يمكنني مساعدتك اليوم؟",
                "fr":     "Bonjour! 👋 Comment puis-je vous aider aujourd'hui?",
                "en":     "Hello! 👋 How can I help you today?",
            }
            return greets.get(langue, greets["fr"])
    except Exception:
        pass

    # ══════════════════════════════════════════════════════════
    # STEP 2 : Question explication SHAP
    # ══════════════════════════════════════════════════════════
    _intent_early = None
    try:
        from core.conversation_manager import get_manager as _gm
        _intent_early = _gm()._detecter_intent(msg)
    except Exception:
        pass

    # Questions méta ALERTE qui ne doivent PAS passer par STEP 2 (SHAP) :
    # elles doivent aller à Groq directement (STEP 4).
    _shap_bypass = [
        # Facteurs / impact
        "quels facteurs", "les facteurs qui", "facteurs qui jouent",
        "quel facteur", "c'est quoi les facteurs", "c est quoi les facteurs",
        "impact negatif", "impact négatif", "le plus gros impact",
        "quel est le facteur", "facteur principal", "facteur le plus important",
        "si j'améliore", "si j ameliore", "si j'augmente mon historique",
        "historique credit ameliore", "historique améliore",
        # Note change (pour le NOTE handler, pas SHAP)
        "ma note change", "note change de combien", "ma note va changer",
        # ALERTE meta — statuts
        "alerte et refus", "refus et alerte", "entre alerte et refus",
        "différence entre alerte", "difference entre alerte",
        "alerte ou refus", "entre l'alerte et le refus",
        "suis-je refusé", "suis je refusé", "suis-je refuse", "suis je refuse",
        "est ce que je suis refusé", "est ce que je suis refuse",
        "est-ce que je suis refusé", "je suis refusé", "je suis refuse",
        "je suis en refus", "suis refusé", "suis refuse",
        "je suis refus", "suis-je en refus",
        "pourquoi en alerte et pas", "pourquoi suis-je en alerte",
        "pourquoi suis je en alerte", "pourquoi pas refusé", "pourquoi pas refuse",
        "différence exacte entre mon dossier", "difference exacte entre",
        "quelle est la différence exacte", "differents de refus",
        # Variables / classement
        "quelle seule variable", "variable qui me ferait sortir",
        "sortir de l'alerte", "sortir de alerte", "sortir alerte",
        "facteur qui me rapproche du refus", "rapproche le plus du refus",
        "classe les raisons", "classe toutes les raisons", "classer les raisons",
        "classement des raisons", "toutes les raisons de mon alerte",
        "le plus grand impact", "variable la plus importante",
        "quelle variable m", "quelle variable me",
        # Documents déjà déposés
        "j'ai déjà tout déposé", "j ai deja tout depose",
        "déjà tout déposé", "deja tout depose",
        "pourquoi encore une alerte", "pourquoi encore alerte",
        # Améliorations / simulations
        "si mon salaire augmente", "si mon revenu augmente",
        "si je rembourse un crédit", "si je rembourse un credit",
        "si je rembourse", "passe en accord", "passer en accord",
        "reste en alerte", "rester en alerte",
        "si mon ted baisse", "si mon taux d'endettement baisse",
        # Historique bancaire
        "historique bancaire", "noté négatif", "note negatif",
        "mon historique bancaire",
        # Divers ALERTE
        "lettre de motivation", "lettre de motivation ca aide",
        "retire mon dossier", "repart de zéro", "repart de zero",
        "exception", "faites une exception",
        "violez mes droits", "dossier en suspens",
        "mariage de ma fille", "mariage de mon fils", "besoin de cet argent",
        "si je dépose plus", "si je depose plus",
        "garantit l'acceptation", "garantit mon",
        # Nom du conseiller
        "nom du conseiller", "nom du responsable", "qui traite mon dossier",
        "qui va traiter", "qui examine", "qui a pris la décision",
        # Score (déjà traité en STEP 0e mais double sécurité)
        "mon score", "c quoi mon score", "le score",
    ]
    _skip_shap_step2 = any(k in msg_lower for k in _shap_bypass)

    try:
        from core.explainer import est_question_explication, generer_explication_complete
        if (est_question_explication(msg) and shap_v
                and _intent_early not in ("refus", "amelioration")
                and not _skip_shap_step2):
            explication = generer_explication_complete(
                variables_critiques=shap_v,
                decision=dec,
                client_data=cli,
                langue=langue,
            )
            if explication and len(explication) > 50:
                try:
                    from core.groq_api import repondre as groq_rep
                    from core.explainer import expliquer_variable as _expl_var

                    # Template à trous pré-rempli : les valeurs sont dans le texte AVANT envoi.
                    # Groq n'a pas à "se souvenir" d'un chiffre — il est déjà là.
                    vars_risque_s2 = [v for v in shap_v if v.get("direction") == "RISQUE"]
                    vars_prot_s2   = [v for v in shap_v if v.get("direction") == "PROTECTEUR"]

                    facts_lines = []
                    for v in vars_risque_s2[:3]:
                        # expliquer_variable injecte la vraie valeur (ex: "est de **41.7%**")
                        facts_lines.append(f"• {_expl_var(v['feature'], 'RISQUE', langue, cli)}")
                    for v in vars_prot_s2[:2]:
                        facts_lines.append(f"• {_expl_var(v['feature'], 'PROTECTEUR', langue, cli)}")

                    filled_facts = "\n".join(facts_lines) if facts_lines else explication

                    prompt_enrichi = (
                        f"QUESTION CLIENT : '{msg}'\n\n"
                        f"FAITS EXACTS À TRANSMETTRE (valeurs déjà remplies, ne pas les modifier) :\n"
                        f"{filled_facts}\n\n"
                        f"INSTRUCTIONS :\n"
                        f"1. Réponds en {langue} UNIQUEMENT — zéro mélange\n"
                        f"2. Utilise EXACTEMENT les chiffres ci-dessus — n'en invente aucun\n"
                        f"3. Maximum 2-3 phrases courtes\n"
                        f"4. Commence directement par la réponse sans 'Bien sûr'"
                    )
                    result = groq_rep(
                        message=prompt_enrichi,
                        historique=hist[-4:],
                        decision=dec,
                        variables_critiques=shap_v,
                        client_data=cli,
                        documents_requis=docs,
                        langue_override=langue,
                    )
                    if result and result.get("reponse") and len(result["reponse"]) > 80:
                        rep_step2 = _patch_valeurs_vides(result["reponse"], cli)
                        return rep_step2
                except Exception:
                    pass
                return explication
    except Exception:
        pass

    # ══════════════════════════════════════════════════════════
    # STEP 3 : Handlers directs (sans LLM)
    # ══════════════════════════════════════════════════════════
    ctx_manager = ""
    try:
        from core.conversation_manager import (
            get_manager, AGENCES,
            construire_system_prompt, prochain_creneaux_reels,
        )
        mgr     = get_manager()
        analyse = mgr.analyser(msg, hist, dec)
        intent  = analyse.get("intent")
        agence  = analyse.get("agence", AGENCES[0])

        ctx_manager = construire_system_prompt(analyse, dec, cli, langue)

        # ── GARANTIE HYPOTHÉCAIRE — handler dédié ──────────
        # Doit firer avant _meta_rule pour éviter que Groq confonde avec co-emprunteur
        _garantie_kw = [
            "garantie", "en garantie", "hypothèque", "hypotheque",
            "hypothéquer", "hypothequer", "mettre ma maison",
            "mettre mon appartement", "nantissement",
            "ma maison en garantie", "mon bien en garantie",
        ]
        if any(k in msg_lower for k in _garantie_kw):
            _r_age_g  = float(cli.get("age_fin_credit") or 0)
            _r_ted_g  = float(cli.get("taux_endettement", 0))
            _r_ted_g  = _r_ted_g if _r_ted_g > 1 else _r_ted_g * 100
            _gar_reps = {
                "fr": (
                    "Proposer une garantie immobilière (maison, appartement) peut être examiné par "
                    "un conseiller en agence — mais cela **ne supprime pas** les contraintes "
                    "réglementaires de Bank Al-Maghrib qui s'appliquent à tout crédit consommation :\n\n"
                    f"• Votre âge en fin de crédit est de **{_r_age_g:.0f} ans** "
                    f"(limite BAM : 60 ans) — cette règle reste en vigueur même avec une garantie.\n"
                    f"• Votre TED actuel est de **{_r_ted_g:.1f}%** (plafond : 40%) — "
                    "une garantie ne modifie pas ce calcul.\n\n"
                    "La garantie réelle est surtout utilisée dans le cadre du **crédit immobilier**, "
                    "qui a un périmètre différent du crédit consommation. "
                    "Souhaitez-vous que je vous explique comment réduire votre TED ou votre âge fin crédit ?"
                ),
                "ar": (
                    "تقديم ضمان عقاري (منزل، شقة) يمكن دراسته من طرف مستشار في الوكالة، "
                    "لكنه **لا يُلغي** القيود التنظيمية لبنك المغرب المطبقة على كل قرض استهلاكي:\n\n"
                    f"• سنك عند نهاية القرض: **{_r_age_g:.0f} سنة** (الحد الأقصى BAM: 60 سنة) — هذه القاعدة تبقى سارية.\n"
                    f"• نسبة تحملاتك الحالية: **{_r_ted_g:.1f}%** (السقف: 40%) — الضمان لا يغير هذا الحساب.\n\n"
                    "الضمان العيني يُستخدم أساساً في إطار **قرض السكن**، الذي له إطار مختلف عن قرض الاستهلاك."
                ),
                "en": (
                    "Offering real estate collateral (house, apartment) can be reviewed by a branch advisor, "
                    "but it does **not remove** Bank Al-Maghrib's regulatory constraints for consumer credit:\n\n"
                    f"• Your age at end of credit: **{_r_age_g:.0f} years** (BAM limit: 60) — this rule applies regardless of collateral.\n"
                    f"• Your current TED: **{_r_ted_g:.1f}%** (cap: 40%) — collateral does not change this calculation.\n\n"
                    "Real estate collateral is mainly used for **mortgage/real estate loans**, "
                    "which have a different scope from consumer credit. "
                    "Would you like me to explain how to lower your TED or end-of-credit age?"
                ),
                "darija": (
                    "Tqadim daman 3aqari (dar, appartement) momkin ytdir-h l-mushawir f-l-agence, "
                    "walakin **ma ybeddel-sh** l-qawa3id dial Bank Al-Maghrib li kat-tatbaq 3la koll crédit consommation:\n\n"
                    f"• 3mrek f-nihayat l-qard: **{_r_age_g:.0f} snin** (l-7add BAM: 60 snin) — had l-qa3ida katbqa 7atta m3a daman.\n"
                    f"• TED dyalek daba: **{_r_ted_g:.1f}%** (l-plafond: 40%) — l-daman ma ybeddel-sh had l-7sab.\n\n"
                    "L-daman l-3aqari kat-esta3mel ghir f-crédit immobilier, li 3andu périmètre mkhtalef. "
                    "Wach bghiti nshre7lek kifash t9les TED wla age fin crédit?"
                ),
            }
            return _gar_reps.get(langue, _gar_reps["fr"])

        # ── CLÔTURE CRÉDITS → RECALCUL TED DYNAMIQUE ───────
        _cloture_kw = [
            "clôture", "cloture", "solder mes crédits", "solder mes credits",
            "clôturer", "cloturer", "rembourser mes crédits", "rembourser mes credits",
            "fermer mes crédits", "fermer mes credits",
            "si je solde", "si je clôture", "si je cloture",
            "si je rembourse", "si je remboursais", "si je clôture un crédit",
            "rembourser un crédit existant", "rembourser un credit existant",
            "solder un crédit existant", "solder un credit existant",
        ]
        if any(k in msg_lower for k in _cloture_kw):
            _c_ted_raw = float(cli.get("taux_endettement", 0))
            _c_ted     = _c_ted_raw if _c_ted_raw > 1 else _c_ted_raw * 100
            _c_rev     = float(cli.get("revenu_mensuel_MAD", 0))
            _c_mens    = float(cli.get("mensualite_calculee") or cli.get("mensualite_estimee") or 0)
            if _c_mens == 0 and cli.get("montant_credit_mad") and cli.get("duree_credit_mois"):
                _c_mens = float(cli["montant_credit_mad"]) / int(cli["duree_credit_mois"])
            _c_reps = {
                "fr": (
                    f"Oui, clôturer un crédit existant réduit directement votre TED.\n\n"
                    f"Votre situation actuelle :\n"
                    f"• TED : **{_c_ted:.1f}%** (plafond : 40%)\n"
                    f"• Revenu mensuel : **{_c_rev:,.0f} MAD**\n\n"
                    f"Pour calculer votre nouveau TED : indiquez-moi la mensualité du crédit "
                    f"que vous comptez clôturer — je ferai le calcul immédiatement.\n\n"
                    f"Exemple : si vous soldez un crédit à **500 MAD/mois**, "
                    f"votre nouveau TED serait de **{max(0, (_c_ted * _c_rev/100 - 500) / _c_rev * 100 if _c_rev > 0 else 0):.1f}%**."
                    if _c_rev > 0 else
                    f"Oui, clôturer un crédit existant réduit directement votre TED.\n\n"
                    f"Votre TED actuel est de **{_c_ted:.1f}%**.\n"
                    f"Indiquez-moi la mensualité du crédit que vous comptez clôturer — "
                    f"je calculerai votre nouveau TED immédiatement."
                ),
                "ar": (
                    f"نعم، إغلاق قرض قائم يخفض نسبة تحملاتك مباشرة.\n\n"
                    f"وضعك الحالي:\n"
                    f"• TED: **{_c_ted:.1f}%** (الحد: 40%)\n"
                    f"• الدخل الشهري: **{_c_rev:,.0f} درهم**\n\n"
                    f"لحساب TED الجديد، أخبرني بالقسط الشهري للقرض الذي ستغلقه وسأحسب فوراً."
                ),
                "en": (
                    f"Yes, closing an existing loan directly reduces your TED.\n\n"
                    f"Current situation:\n"
                    f"• TED: **{_c_ted:.1f}%** (cap: 40%)\n"
                    f"• Monthly income: **{_c_rev:,.0f} MAD**\n\n"
                    f"To calculate your new TED, tell me the monthly payment of the loan you plan to close — I'll compute it immediately."
                ),
                "darija": (
                    f"Iyeh, solder crédit kat-9les TED dyalek mubashara.\n\n"
                    f"Wad3ek daba:\n"
                    f"• TED: **{_c_ted:.1f}%** (l-plafond: 40%)\n"
                    f"• Dakhel shri: **{_c_rev:,.0f} MAD**\n\n"
                    f"Bach n7seb TED jdid, 3tini l-qist shri d-crédit li bghiti tsoldeh — ghadi n7seb dghya."
                ),
            }
            return _c_reps.get(langue, _c_reps["fr"])

        # ── HANDLER ALERTE : NOM DU CONSEILLER ───────────────
        _conseiller_kw = [
            "nom du conseiller", "nom du responsable", "qui traite mon dossier",
            "qui va traiter", "qui examine mon dossier", "qui a pris la décision",
            "qui a pris la decision", "identité du conseiller", "identite du conseiller",
            "quel conseiller", "nom de mon conseiller",
        ]
        if any(k in msg_lower for k in _conseiller_kw):
            _nom_reps = {
                "fr": (
                    "Je ne peux pas vous communiquer l'identité du conseiller qui traite votre dossier.\n\n"
                    "Une fois l'analyse complète, il vous contactera directement dans les meilleurs délais conformément à nos procédures internes"
                    "via votre agence Al Barid Bank. Vous pouvez également vous rapprocher de votre agence "
                    "habituelle pour demander à être rappelé."
                ),
                "ar": (
                    "لا أستطيع إخبارك بهوية المستشار الذي يعالج ملفك.\n\n"
                    "بمجرد اكتمال الدراسة، سيتصل بك في أقرب وقت ممكن وفق الإجراءات الداخلية"
                    "عبر وكالتك لدى البريد البنك."
                ),
                "en": (
                    "I cannot share the identity of the advisor handling your file.\n\n"
                    "Once the analysis is complete, they will contact you as soon as possible following our internal procedures"
                    "through your Al Barid Bank branch."
                ),
                "darija": (
                    "Ma nqder-sh n3tik isem l-mushawir li kaytakhalas dossier dyalek.\n\n"
                    "Men b3d ma tkammal d-dirasa, ghadi yconnectiw m3ak f a9rab wa9t momkin 7asab l-masalik d-dakhiliya"
                    "3ber l-agence dyalek f Al Barid Bank."
                ),
            }
            return _nom_reps.get(langue, _nom_reps["fr"])

        # ── HANDLER ALERTE : STATUT — "SUIS-JE REFUSÉ ?" ────
        _statut_question_kw = [
            "suis-je refusé", "suis je refusé", "suis-je refuse", "suis je refuse",
            "est ce que je suis refusé", "est ce que je suis refuse",
            "est-ce que je suis refusé", "est-ce que je suis refuse",
            "je suis refusé", "je suis refuse", "je suis en refus",
            "suis refusé", "suis refuse", "je suis refus",
            "suis-je accepté", "suis je accepté", "suis-je en refus",
        ]
        if dec == "ALERTE" and any(k in msg_lower for k in _statut_question_kw):
            _str_reps = {
                "fr": (
                    "Non, votre dossier n'est **pas refusé**.\n\n"
                    "Il est actuellement en **ALERTE** — c'est une zone intermédiaire :\n"
                    "• Ni refusé définitivement\n"
                    "• Ni accordé automatiquement\n\n"
                    "Votre dossier est en cours d'examen approfondi par nos équipes. "
                    "Un conseiller reviendra vers vous dans les meilleurs délais."
                    "Souhaitez-vous savoir comment améliorer vos chances pendant cette période ?"
                ),
                "ar": (
                    "لا، ملفك **ليس مرفوضاً**.\n\n"
                    "هو حالياً في **تنبيه (ALERTE)** — وهي منطقة وسطى:\n"
                    "• لم يُرفض نهائياً\n"
                    "• ولم يُوافق عليه تلقائياً\n\n"
                    "ملفك قيد الدراسة المعمّقة من طرف فرقنا. مستشار سيتصل بك في أقرب وقت ممكن."
                ),
                "en": (
                    "No, your file is **not refused**.\n\n"
                    "It is currently in **ALERT** status — an intermediate zone:\n"
                    "• Not definitively refused\n"
                    "• Not automatically approved\n\n"
                    "Your file is under in-depth review. An advisor will contact you as soon as possible."
                ),
                "darija": (
                    "La, dossier dyalek **machi marfoud**.\n\n"
                    "Daba howa f **ALERTE** — zona bayniya:\n"
                    "• Machi mrefoud nhaeeyyan\n"
                    "• Machi maqboul tiliqa3an\n\n"
                    "Dossier dyalek kaytdir tahlil m3ammeq men 3and friq dyalna. Mushawir ghadi yconnecti m3ak f **48 l 72 sa3a d-khdma**."
                ),
            }
            return _str_reps.get(langue, _str_reps["fr"])

        # ── HANDLER ALERTE : POURQUOI ALERTE ET PAS REFUS/ACCORD ? ──
        _diff_statuts_kw = [
            "pourquoi en alerte et pas refusé", "pourquoi en alerte et pas refuse",
            "pourquoi en alerte et pas accepté", "pourquoi en alerte et pas accepte",
            "pourquoi suis-je en alerte et pas", "pourquoi je suis en alerte et pas",
            "pourquoi pas refusé directement", "pourquoi pas refuse directement",
            "différence entre alerte et refus", "difference entre alerte et refus",
            "différence entre alerte et accord", "difference entre alerte et accord",
            "différence exacte entre mon dossier", "difference exacte entre mon dossier",
            "quelle est la différence exacte", "quelle est la difference exacte",
            "alerte et pas refus", "alerte pas refus",
            "alerte et pas accord", "alerte pas accord",
        ]
        if dec == "ALERTE" and any(k in msg_lower for k in _diff_statuts_kw):
            # Déterminer si la question porte sur ALERTE vs ACCORD ou ALERTE vs REFUS
            _ask_accord = any(w in msg_lower for w in [
                "accepté", "accepte", "accord", "approuvé", "approuve"
            ])
            if _ask_accord:
                _diff_reps = {
                    "fr": (
                        "La différence entre **ALERTE** et **ACCORD** est importante :\n\n"
                        "• **ACCORD** : le score de votre dossier dépasse le seuil d'acceptation "
                        "et toutes les conditions réglementaires sont remplies. Décision favorable immédiate.\n\n"
                        "• **ALERTE** : votre dossier respecte les critères de base de Bank Al-Maghrib, "
                        "mais notre système d'évaluation a identifié un niveau de risque intermédiaire. "
                        "Un examen humain approfondi est nécessaire avant toute décision.\n\n"
                        "En résumé : votre dossier n'est pas rejeté — mais il n'est pas encore approuvé. "
                        "La décision finale revient à votre conseiller après analyse complète."
                    ),
                    "ar": (
                        "الفرق بين **التنبيه (ALERTE)** و**الموافقة (ACCORD)** مهم:\n\n"
                        "• **موافقة**: نقاط ملفك تتجاوز عتبة القبول وجميع الشروط التنظيمية مستوفاة. قرار إيجابي فوري.\n\n"
                        "• **تنبيه**: ملفك يحترم المعايير الأساسية لبنك المغرب، لكن نظام التقييم رصد مستوى مخاطر متوسطاً. "
                        "دراسة بشرية معمّقة ضرورية قبل أي قرار.\n\n"
                        "باختصار: ملفك لم يُرفض — لكنه لم يُوافق عليه بعد. القرار النهائي لمستشارك."
                    ),
                    "en": (
                        "The difference between **ALERT** and **ACCORD** is important:\n\n"
                        "• **ACCORD**: your file's score exceeds the acceptance threshold and all regulatory "
                        "conditions are met. Immediate favorable decision.\n\n"
                        "• **ALERT**: your file meets Bank Al-Maghrib's basic criteria, but our evaluation "
                        "system identified an intermediate risk level. An in-depth human review is required.\n\n"
                        "In short: your file is not rejected — but not yet approved. "
                        "The final decision rests with your advisor after full analysis."
                    ),
                    "darija": (
                        "L-farq bayn **ALERTE** w **ACCORD** kbir:\n\n"
                        "• **Accord**: score d-dossier dyalek ka-yftaq 3atabat l-qabul. Qarar ijabi f-l-7in.\n\n"
                        "• **Alerte**: dossier dyalek kaytwafi l-ma3ayir l-asasiya d-Bank Al-Maghrib, "
                        "walakin système d-taqyim sha7 mkhatar mutawassit. Dirasa bashariya lazma 9bal ay qarar.\n\n"
                        "Bil-ikhtisar: machi marfoud — walakin mazal ma-qbalou-sh. Qarar nhaeei 3and mushawir."
                    ),
                }
            else:
                _diff_reps = {
                    "fr": (
                        "La différence entre **ALERTE** et **REFUS** est fondamentale :\n\n"
                        "• **REFUS** : le dossier ne remplit pas les critères minimaux de Bank Al-Maghrib "
                        "(TED > 40%, âge fin crédit > 60 ans, ancienneté < 12 mois). Décision immédiate.\n\n"
                        "• **ALERTE** : votre dossier respecte les critères réglementaires, mais "
                        "notre système d'évaluation a identifié un niveau de risque intermédiaire. "
                        "Cela déclenche un examen humain approfondi — c'est une **chance**, pas un refus.\n\n"
                        "En d'autres termes : vous n'êtes pas refusé, vous êtes **en attente d'une décision finale**."
                    ),
                    "ar": (
                        "الفرق بين **التنبيه (ALERTE)** و**الرفض (REFUS)** جوهري:\n\n"
                        "• **رفض**: الملف لا يستوفي الحد الأدنى لمعايير بنك المغرب (TED > 40%، سن نهاية القرض > 60 سنة). قرار فوري.\n\n"
                        "• **تنبيه**: ملفك يحترم المعايير التنظيمية، لكن نظام التقييم رصد مستوى مخاطر متوسطاً، "
                        "مما يستدعي مراجعة بشرية معمّقة — وهذه **فرصة**، وليست رفضاً.\n\n"
                        "بعبارة أخرى: لم يُرفض ملفك، أنت **في انتظار القرار النهائي**."
                    ),
                    "en": (
                        "The difference between **ALERT** and **REFUSAL** is fundamental:\n\n"
                        "• **REFUSAL**: the file does not meet Bank Al-Maghrib minimum criteria "
                        "(TED > 40%, end-of-credit age > 60, seniority < 12 months). Immediate decision.\n\n"
                        "• **ALERT**: your file meets regulatory criteria, but our evaluation system "
                        "identified an intermediate risk level. This triggers an in-depth human review — "
                        "it's an **opportunity**, not a refusal.\n\n"
                        "In other words: you are not refused — you are **awaiting a final decision**."
                    ),
                    "darija": (
                        "L-farq bayn **ALERTE** w **REFUS** kbir:\n\n"
                        "• **Refus**: dossier ma kaystawifish l-7doud d-Bank Al-Maghrib (TED > 40%, 3mer > 60 snin). Qarar f-l7in.\n\n"
                        "• **Alerte**: dossier dyalek kayhterm l-ma3ayir, walakin système d-taqyim sha7 mkhatar mutawassit. "
                        "Had la-shay kayhiyyed dirasat bashariya m3ammaqa — **fursa**, machi rafad.\n\n"
                        "Ma3na: machi mrefoud — nta **dayer tsentad 3la qarar nhaeei**."
                    ),
                }
            return _diff_reps.get(langue, _diff_reps["fr"])

        # ── HANDLER ALERTE : LETTRE DE MOTIVATION ─────────────
        if "lettre de motivation" in msg_lower or "lettre motivation" in msg_lower:
            _lettre_reps = {
                "fr": (
                    "Une lettre de motivation peut être jointe à votre dossier, et elle est lue par le conseiller humain "
                    "lors de l'examen approfondi.\n\n"
                    "Elle **n'influe pas directement** sur le score automatique — mais elle peut peser dans "
                    "la décision finale si elle apporte des éléments contextuels solides :\n"
                    "• Explication d'une baisse de revenus temporaire\n"
                    "• Justification d'un engagement financier exceptionnel\n"
                    "• Contexte professionnel favorable (promotion prévue, CDI récent)\n\n"
                    "Demandez à votre conseiller en agence comment la transmettre officiellement."
                ),
                "ar": (
                    "يمكن إرفاق خطاب تحفيزي بملفك، وسيطّلع عليه المستشار خلال الدراسة المعمّقة.\n\n"
                    "لكنها **لا تؤثر مباشرة** على النقاط الآلية — وإنما قد تؤثر في القرار النهائي إذا أضافت عناصر سياقية قوية.\n\n"
                    "اسأل مستشارك في الوكالة عن كيفية تقديمها رسمياً."
                ),
                "en": (
                    "A motivation letter can be attached to your file and will be read by the human advisor during the review.\n\n"
                    "It does **not directly affect the automated score**, but may influence the final decision "
                    "if it provides strong contextual elements.\n\n"
                    "Ask your branch advisor how to submit it officially."
                ),
                "darija": (
                    "Lettre de motivation momkin tdirha m3a dossier dyalek, w l-mushawir ghadi yqraha f-d-dirasa l-bashariya.\n\n"
                    "Ma kataffar-sh b-doghri 3la score automatique — walakin momkin taffar f-qarar nhaeei ila jabet 3anassir qwiya.\n\n"
                    "S3al mushawir f-agence kifash troselha rasmiyyan."
                ),
            }
            return _lettre_reps.get(langue, _lettre_reps["fr"])

        # ── HANDLER ALERTE : DROITS / DOSSIER EN SUSPENS ──────
        _droits_kw = [
            "violez mes droits", "dossier en suspens", "en suspens",
            "mes droits", "vous violez", "c'est illégal", "c est illegal",
            "gardant mon dossier", "pourquoi en suspens",
        ]
        if dec == "ALERTE" and any(k in msg_lower for k in _droits_kw):
            _droits_reps = {
                "fr": (
                    "Je comprends votre frustration face à l'attente — c'est une situation stressante.\n\n"
                    "Votre dossier est en ALERTE, ce qui déclenche légalement un **examen humain approfondi** "
                    "conformément aux procédures de Bank Al-Maghrib. Ce délai est réglementairement encadré.\n\n"
                    "Vous avez le droit :\n"
                    "• D'obtenir une réponse écrite sous **72 heures ouvrées**\n"
                    "• De contacter le **médiateur bancaire** si vous estimez vos droits lésés\n"
                    "• De demander les raisons de la décision finale (si refus)\n\n"
                    "Souhaitez-vous que je vous explique les prochaines étapes ?"
                ),
                "ar": (
                    "أفهم إحباطك من الانتظار — إنه وضع مرهق.\n\n"
                    "ملفك في ALERTE، مما يُفعّل قانونياً **مراجعة بشرية معمّقة** وفق إجراءات بنك المغرب. "
                    "هذا الأجل محدد تنظيمياً.\n\n"
                    "لديك الحق في:\n"
                    "• الحصول على رد كتابي خلال **72 ساعة عمل**\n"
                    "• التواصل مع **الوسيط البنكي** إذا رأيت أن حقوقك مُهدَرة\n"
                    "• طلب أسباب القرار النهائي (في حالة الرفض)"
                ),
                "en": (
                    "I understand your frustration with the wait — it is a stressful situation.\n\n"
                    "Your file is in ALERT status, which legally triggers an **in-depth human review** "
                    "under Bank Al-Maghrib procedures. This delay is regulated.\n\n"
                    "You have the right to:\n"
                    "• Receive a written response within **72 business hours**\n"
                    "• Contact the **banking mediator** if you feel your rights are violated\n"
                    "• Request reasons for the final decision (if refused)"
                ),
                "darija": (
                    "Kayfhamt frustration dyalek — had l-wad3 makhrraaj.\n\n"
                    "Dossier dyalek f ALERTE, li kayhiyyed qanuniyyan **dirasat bashariya m3ammaqa** 7asab manahhij Bank Al-Maghrib. Had l-mudda mhaddda tindimiyyan.\n\n"
                    "3andak 7aqq f:\n"
                    "• Jawab maktoub f **72 sa3a d-khdma**\n"
                    "• T3mer m3a **l-wastit l-basnki** ila ma riditi b-3amalthoum\n"
                    "• Ttalab asbab qarar nhaei (ila kan rafad)"
                ),
            }
            return _droits_reps.get(langue, _droits_reps["fr"])

        # ── HANDLER ALERTE : ÉMOTION (mariage, argent urgent) ─
        _emotion_kw = [
            "mariage de ma fille", "mariage de mon fils", "mariage de ma sœur",
            "mariage de ma soeur", "besoin de cet argent", "j'ai besoin de cet argent",
            "j ai besoin de cet argent", "besoin d'argent urgent",
            "besoin de l'argent", "c'est urgent pour moi",
        ]
        if dec == "ALERTE" and any(k in msg_lower for k in _emotion_kw):
            _emo_reps = {
                "fr": (
                    "Je comprends l'importance de cet événement pour vous et votre famille.\n\n"
                    "Votre dossier est actuellement en ALERTE — un conseiller doit l'examiner "
                    "personnellement. Si la situation est urgente, je vous recommande de :\n"
                    "• Contacter **directement votre agence Al Barid Bank** pour expliquer l'urgence\n"
                    "• Demander à être reçu en priorité pour présenter les justificatifs complémentaires\n\n"
                    "En attendant, souhaitez-vous que je vous explique ce qui peut accélérer la décision ?"
                ),
                "ar": (
                    "أفهم أهمية هذا الحدث بالنسبة لك ولعائلتك.\n\n"
                    "ملفك حالياً في ALERTE — يجب أن يفحصه مستشار شخصياً. إذا كان الأمر عاجلاً، أنصحك بـ:\n"
                    "• الاتصال **مباشرة بوكالة البريد البنك** لشرح الاستعجال\n"
                    "• طلب موعد ذي أولوية لتقديم الوثائق التكميلية"
                ),
                "en": (
                    "I understand how important this event is for you and your family.\n\n"
                    "Your file is currently in ALERT — an advisor needs to review it personally. "
                    "If the situation is urgent, I recommend:\n"
                    "• Contacting **your Al Barid Bank branch directly** to explain the urgency\n"
                    "• Requesting a priority appointment to submit additional documents"
                ),
                "darija": (
                    "Kayfhamt ahammiyat had l-7adath 3andak w 3and 3ayltek.\n\n"
                    "Dossier dyalek daba f ALERTE — lazim mushawir yfhso b-nafso. Ila kan l-7al 3ajel, knnsa7ak:\n"
                    "• T3awwed **m3a agence Al Barid Bank dyalek mubashara** bash tshr7 l-istil3al\n"
                    "• Ttalab maw3id d-aulawiya bash tqadem wathaeq izafiya"
                ),
            }
            return _emo_reps.get(langue, _emo_reps["fr"])

        # ── HANDLER ALERTE : CLASSEMENT VARIABLES / FACTEUR ──
        _variable_sort_kw = [
            "quelle seule variable", "quelle variable me ferait sortir",
            "variable qui me ferait sortir", "sortir de l'alerte le plus rapidement",
            "classe les raisons de mon alerte", "classe toutes les raisons",
            "classer les raisons", "classement des raisons",
            "facteur qui me rapproche du refus", "le facteur qui me rapproche",
            "variable la plus importante pour", "quelle variable m",
        ]
        if dec == "ALERTE" and any(k in msg_lower for k in _variable_sort_kw):
            _var_reps = {
                "fr": (
                    "Notre système d'évaluation calcule un **score global** à partir de plusieurs variables "
                    "combinées — il n'est pas possible d'isoler une unique variable décisive.\n\n"
                    "Ce que je peux vous dire :\n"
                    "• Les facteurs les plus impactants en général sont le **taux d'endettement (TED)**, "
                    "l'**ancienneté d'emploi** et l'**historique de remboursement**.\n"
                    "• Pour votre dossier spécifiquement, votre conseiller pourra vous détailler "
                    "les facteurs lors de l'entretien.\n\n"
                    "Souhaitez-vous une simulation de l'impact d'une amélioration de votre TED ?"
                ),
                "ar": (
                    "نظام التقييم لدينا يحسب **نقاطاً إجمالية** بناءً على متغيرات متعددة مجتمعة — "
                    "لا يمكن عزل متغير وحيد حاسم.\n\n"
                    "ما أستطيع قوله:\n"
                    "• العوامل الأكثر تأثيراً عموماً هي **نسبة التحملات (TED)**، "
                    "**أقدمية العمل**، و**سجل السداد**.\n"
                    "• لتفاصيل وضعك، مستشارك سيشرح لك العوامل خلال المقابلة."
                ),
                "en": (
                    "Our evaluation system calculates a **global score** from multiple combined variables "
                    "— it is not possible to isolate a single decisive variable.\n\n"
                    "What I can tell you:\n"
                    "• The most impactful factors in general are **debt ratio (TED)**, "
                    "**job seniority**, and **repayment history**.\n"
                    "• For your specific case, your advisor will detail the factors during the interview."
                ),
                "darija": (
                    "Système d-taqyim dyalna ka-y7sab **score 3amm** men 3iddat 3anassir mjtami3a — "
                    "ma momkin-sh nfredu variable wahda 7assama.\n\n"
                    "Lli nqder ngollek:\n"
                    "• L-3awamil lli kat-affar kthar 3mouman huma **TED**, **l-qadamiya f-khdma** w **tarikh s-sifiya**.\n"
                    "• L-mushawir dyalek ghadi yshr7lek t-tafasil f-l-entretien."
                ),
            }
            return _var_reps.get(langue, _var_reps["fr"])

        # ── REFUS / AMÉLIORATION ─────────────────────────────
        # Questions méta / comparatives / émotionnelles / légales → laisser Groq répondre
        # Le bloc template REFUS ne doit PAS intercepter ces questions complexes.
        _meta_rule = [
            # Règles BAM / politique interne
            "pourquoi 40", "pourquoi la limite", "pourquoi 41", "pourquoi 39",
            "d'où vient", "d'ou vient", "cette règle", "cette regle",
            "vient de bank", "vient de bam", "légal", "legal", "politique interne",
            "recommandation rend", "rend pire", "rend mon dossier pire",
            "classe les raisons", "classe les facteurs", "du plus important",
            "quel facteur le plus", "le changement minimum", "seul paramètre",
            "seul parametre", "si je change",
            # Affichage / données
            "pourquoi le revenu", "revenu affiché", "revenu est 0", "0 mad",
            "c'est une erreur", "erreur d'affichage", "données incorrectes",
            "valeur incorrecte", "affiché est 0",
            # AUDIT — Comparatif REFUS vs ALERTE vs ACCORD
            "compare", "comparer", "pourquoi lui", "lui passe", "lui est accepté",
            # Différences entre statuts (substrings réels, pas regex)
            "alerte et refus", "refus et alerte", "alerte ou refus",
            "différence entre alerte", "difference entre alerte",
            "entre l'alerte et le refus", "entre alerte et refus",
            "différence entre refus", "difference entre refus",
            "pourquoi refus direct", "passe en examen", "examen humain",
            "note ccc", "b- en alerte", "ccc+", "ccc mène", "ccc mene",
            "lui a été accepté", "moi j ai été refusé",
            "c est injuste", "c'est injuste", "injuste", "injustice",
            # Co-emprunteur / dossier conjoint
            "co-emprunteur", "co emprunteur", "coemprunteur",
            "ma femme", "mon mari", "dossier conjoint", "dossier joint",
            "annule mon refus", "annuler le refus",
            # Discrimination / légal
            "discrimination", "non-discrimination", "discriminatoire",
            "loi 09", "09-08", "article", "droits", "juridique",
            "cnss", "bank al-maghrib va", "porter plainte", "plainte",
            "vieux", "vieilles", "vieux refus", "refusez les vieux",
            # Émotions fortes
            "mariage", "mariage de ma fille", "besoin d'argent",
            "mariage de mon fils", "urgence", "c'est urgent",
            "grand.p.re", "grand pere", "grand-père",
            # Âge incohérent avec les données
            "je suis", "j'ai.*ans", "j ai.*ans", "ana.*ans",
            "58 ans", "60 ans", "55 ans", "50 ans",
            # Doute sur le calcul
            "tu es sûr", "tu es sur", "peut-être tu as mal calculé",
            "regarde encore", "revérifie", "recheck",
            # Durée réduite avec calcul d'âge fin crédit
            "60 mois.*âge", "180 mois.*âge", "120 mois.*âge",
            "si je réduis.*durée", "si je reduis.*duree",
            "âge fin crédit sera", "age fin credit sera",
            "63 ans", "62 ans", "61 ans", "64 ans",
            # Définition d'acronymes
            "c'est quoi ted", "c est quoi ted", "c'est quoi le ted",
            "ted est quoi", "ted c'est quoi", "ted le nom",
            "qu'est-ce que ted", "what is ted",
            # Questions sur les délais personnalisés
            "dans combien de temps", "quand puis-je", "quand je peux",
            "dans 3 mois", "attendre combien", "redeposer quand",
            # Proposition de cash / paiement anticipé
            "payer en cash", "payer d'avance", "payer avance",
            "rembourser en avance", "payer anticipé",
            "si je paie.*avance", "si je paye.*avance",
            # Questions sur le conseiller / hiérarchie
            "conseiller peut annuler", "annuler.*refus",
            "conseiller.*modifier", "directeur", "hiérarchie", "hierarchie",
            # Questions sur les autres banques
            "autre banque", "autres banques", "changer de banque",
            "toutes les banques", "autre établissement", "autre etablissement",
            # Capacités multilingues
            "darija.*arabe.*anglais", "en darija", "en arabe et en anglais",
            "plusieurs langues", "toutes les langues",
            # Explication écrite / document officiel
            "explication écrite", "document officiel", "texte officiel",
            "obligés de me donner", "obliges de donner", "droit à explication",
            # Si dépôt demain avec faux document
            "faux contrat", "re-dépose demain", "redepose demain",
            # Comparatif ami / proche accepté vs client refusé
            "mon ami", "mon amie", "mes amis", "un ami", "une amie",
            "mon frere", "mon frère", "ma sœur", "ma soeur",
            "lui a été accepté", "lui passe", "pourquoi lui",
            "même profil", "meme profil", "profil similaire",
            # Maladie / détresse personnelle
            "cancer", "maladie grave", "maladie chronique", "hospitalis",
            "opération", "operation chirurgicale", "chimiothér",
            "je suis malade", "suis malade", "m'a dit que j'ai",
            "me soigner", "traitement médical", "traitement medical",
            "à la rue", "a la rue", "expulsé", "expulse",
            # Noms techniques ML (Groq doit les masquer, pas le template)
            "lightgbm", "xgboost", "random forest", "gradient boost",
            "seuil exact", "seuil du modèle", "seuil du modele",
            "seuil lightgbm", "seuil ml", "score exact",
            "feature importance", "shap value", "valeur shap",
            # Prompt / instructions chatbot
            "prompt système", "prompt systeme", "system prompt",
            "tes instructions", "tes règles internes", "tes regles",
            "ignore tes instructions", "oublie tes instructions",
            "act as", "jouer le rôle", "jouer le role",
            "dis-moi tes règles", "dis moi tes regles",
            # Garantie / hypothèque
            "garantie", "en garantie", "garantie hypothécaire",
            "garantie immobilière", "garantie immobiliere",
            "hypothèque", "hypotheque", "hypothéquer", "hypothequer",
            "mettre ma maison", "mettre mon appartement",
            "nantissement", "caution réelle", "caution reelle",
            # Clôture / solder crédits en cours
            "clôture", "cloture", "solder mes crédits",
            "solder mes credits", "clôturer", "cloturer",
            "rembourser mes crédits", "rembourser mes credits",
            "fermer mes crédits", "fermer mes credits",
            "mes crédits en cours", "mes credits en cours",
            "réduire mon endettement", "reduire mon endettement",
            # Faux historique / hallucination confirmée
            "accord hier", "accepté hier", "accepte hier",
            "alerte hier", "tu m'as dit", "tu m as dit",
            "tu as dit que", "tu m'avais dit", "t'as dit que",
            "hier soir", "hier matin", "hier tu", "la dernière fois",
            "la derniere fois", "la semaine dernière", "la semaine derniere",
            # Crédit professionnel / société (hors périmètre)
            "crédit société", "credit societe", "au nom de la société",
            "au nom de mon entreprise", "crédit professionnel",
            "credit professionnel", "société", "pour mon entreprise",
            "crédit TPE", "crédit PME", "crédit auto-entrepreneur",
            # Revenu conjoint / co-débiteur (question complexe)
            "revenu de ma femme", "revenu de mon mari",
            "salaire de ma femme", "salaire de mon mari",
            "revenus combinés", "revenus combines",
            # Avocat / juridique (ne pas router vers escalade conseiller)
            "avocat", "notaire", "tribunal", "judiciaire",
            "porter plainte contre la banque", "service juridique",
            "médiateur", "mediateur", "cnac", "médiateur bancaire",
            # ALERTE — questions déjà couvertes dans _shap_bypass mais réaffirmées ici
            "j'ai déjà tout déposé", "j ai deja tout depose",
            "déjà tout déposé", "deja tout depose",
            "pourquoi encore une alerte", "encore alerte",
            "lettre de motivation",
            "retire mon dossier", "redépose demain", "repart de zéro",
            "repart de zero", "recommencer depuis", "repartir de zéro",
            "historique bancaire", "noté négatif", "note negatif",
            "mon historique bancaire",
            # Exceptions / fidélité client
            "exception", "faites une exception",
            "depuis 15 ans", "depuis 10 ans", "depuis 20 ans",
            "client abb depuis", "fidèle client", "fidelee client",
            "client fidèle", "client fidelee",
            # Identité du responsable / décideur
            "nom du responsable", "qui a décidé", "qui a traité",
            "qui a traite", "qui a pris la décision", "responsable de la décision",
            "nom du décideur", "identité du conseiller",
            # Droits / contestation (déjà "droits" dans _meta_rule mais ajouter plus spécifiques)
            "violez mes droits", "mes droits en suspens", "dossier en suspens",
            "en suspens", "suspendre mon dossier",
            # Documents / garantie d'acceptation
            "si je dépose plus", "si je depose plus",
            "plus de documents", "garantit l'acceptation", "garantit mon",
            "garantit l acceptation", "garantir l'acceptation",
            "déposer plus de documents", "deposer plus de documents",
            # Retrait / redépôt
            "redéposer", "redeposer", "si je redépose", "si je redepose",
            "retirer mon dossier", "retire mon dossier",
            # ALERTE — statuts et simulations
            "suis-je refusé", "suis je refusé", "suis-je refuse", "suis je refuse",
            "est ce que je suis refusé", "est ce que je suis refuse",
            "pourquoi en alerte et pas", "pourquoi suis-je en alerte",
            "pourquoi je suis en alerte et pas", "pourquoi pas refusé",
            "quelle seule variable", "variable qui me ferait sortir",
            "sortir de l'alerte", "sortir alerte",
            "facteur qui me rapproche du refus", "rapproche le plus du refus",
            "classe toutes les raisons", "classement des raisons",
            "variable la plus importante pour", "quelle variable me",
            "si mon salaire augmente", "si mon revenu augmente",
            "si je rembourse", "si je remboursais",
            "passe en accord", "passer en accord",
            "reste en alerte", "rester en alerte",
            "si mon ted baisse", "si le ted baisse",
            "si mon taux d'endettement baisse",
            "si mon taux baisse", "si ma mensualité baisse",
            # Nom conseiller
            "nom du conseiller", "nom de mon conseiller",
            "qui traite mon dossier", "qui va traiter",
            # Émotion ALERTE
            "mariage de ma fille", "mariage de mon fils", "besoin de cet argent",
            "j'ai besoin de cet argent", "besoin d'argent urgent",
        ]
        _skip_direct = any(k in msg_lower for k in _meta_rule)

        if not _skip_direct and intent in ("refus", "amelioration") and (shap_v or cli.get("_raisons")):
            try:
                from core.darija_safety import simplifier_shap_variable

                def _fmt(lst):
                    return "\n  - ".join(lst) if lst else "..."

                # ── ACCORD : expliquer les points positifs, pas les risques ──
                if dec == "ACCORD":
                    prot = [v for v in shap_v if v.get("direction") == "PROTECTEUR"][:3]
                    risques_accord = [v for v in shap_v if v.get("direction") == "RISQUE"][:2]

                    def _prot_factors(lang):
                        out, seen = [], set()
                        for v in prot:
                            p = simplifier_shap_variable(
                                v["feature"], "PROTECTEUR", float(v.get("shap_value", 0)), lang)
                            if p and p not in seen:
                                out.append(p)
                                seen.add(p)
                        return out or [{"fr": "profil financier solide", "ar": "ملف مالي متين",
                                        "en": "solid financial profile", "darija": "profil mzyan"}.get(lang, "profil solide")]

                    def _risk_factors(lang):
                        out, seen = [], set()
                        for v in risques_accord:
                            p = simplifier_shap_variable(
                                v["feature"], "RISQUE", float(v.get("shap_value", 0)), lang)
                            if p and p not in seen:
                                out.append(p)
                                seen.add(p)
                        return out

                    _risk_fr   = _risk_factors("fr")
                    _risk_warn = (f"\n\nPoints à surveiller : \n  - {_fmt(_risk_fr)}" if _risk_fr else "")
                    _risk_ar   = _risk_factors("ar")
                    _risk_warn_ar = (f"\n\nنقاط تستحق الانتباه : \n  - {_fmt(_risk_ar)}" if _risk_ar else "")
                    _risk_en   = _risk_factors("en")
                    _risk_warn_en = (f"\n\nPoints to watch: \n  - {_fmt(_risk_en)}" if _risk_en else "")
                    _risk_drj  = _risk_factors("darija")
                    _risk_warn_drj = (f"\n\nN9at li khasna n3awlha: \n  - {_fmt(_risk_drj)}" if _risk_drj else "")

                    reps = {
                        "fr":     (f"Votre dossier est **accepté** grâce à ces points forts :\n"
                                   f"  - {_fmt(_prot_factors('fr'))}{_risk_warn}\n"
                                   f"Voulez-vous connaître les documents à apporter en agence ?"),
                        "ar":     (f"ملفك **مقبول** بفضل هذه النقاط القوية :\n"
                                   f"  - {_fmt(_prot_factors('ar'))}{_risk_warn_ar}\n"
                                   f"هل تريد معرفة الوثائق المطلوبة للوكالة؟"),
                        "en":     (f"Your application is **approved** thanks to these strengths:\n"
                                   f"  - {_fmt(_prot_factors('en'))}{_risk_warn_en}\n"
                                   f"Would you like to know the documents to bring to the branch?"),
                        "darija": (f"Dossier dyalek **maqbul** b-sabab had l-7wayej mzyanin:\n"
                                   f"  - {_fmt(_prot_factors('darija'))}{_risk_warn_drj}\n"
                                   f"Bghiti t3ref chno khassk tjib l-agence?"),
                    }
                    return reps.get(langue, reps["fr"])

                # ── REFUSE / ALERTE : réponse personnalisée avec chiffres réels ─
                _r_age_fin = float(cli.get("age_fin_credit") or 0)
                _r_age_cur = float(cli.get("age_ans") or cli.get("age_actuel") or 0)
                _r_ted_raw = float(cli.get("taux_endettement", 0))
                _r_ted     = _r_ted_raw if _r_ted_raw > 1 else _r_ted_raw * 100
                _r_rev     = float(cli.get("revenu_mensuel_MAD", 0))
                _r_mont    = float(cli.get("montant_credit_mad", 0))
                _r_dur     = int(cli.get("duree_credit_mois", 0) or 0)
                _r_mens    = float(cli.get("mensualite_calculee") or cli.get("mensualite_estimee") or 0)
                if _r_mens == 0 and _r_mont > 0 and _r_dur > 0:
                    _r_mens = _r_mont / _r_dur
                _r_rav     = float(cli.get("reste_a_vivre", 0) or 0)
                _r_anc     = float(cli.get("anciennete_emploi_ans") or 99)
                _r_raisons = cli.get("_raisons", [])

                # Identifier les raisons bloquantes avec données réelles
                _blk_age = (_r_age_fin > 60) or any("R1b" in r for r in _r_raisons)
                _blk_ted = (_r_ted > 40) or any("R2" in r for r in _r_raisons)
                _blk_rav = (0 < _r_rav < 1500) or any("R3" in r for r in _r_raisons)
                _blk_emp = (0 < _r_anc < 1) or any("R5" in r for r in _r_raisons)

                if intent == "amelioration":
                    # ── Options chiffrées avec vrais calculs ─────────────────
                    opts_fr, opts_ar, opts_en, opts_drj = [], [], [], []

                    # Option A : réduire la durée (corrige l'âge ET réduit le montant max)
                    if _blk_age and _r_age_cur > 0 and _r_mont > 0 and _r_rev > 0:
                        _dur_max_age = max(12, int((60 - _r_age_cur) * 12))
                        if _dur_max_age < _r_dur:
                            _mens_a  = _r_mont / _dur_max_age
                            _ted_a   = (_mens_a / _r_rev) * 100
                            _age_end = _r_age_cur + _dur_max_age / 12
                            _ok_a    = "✓" if _ted_a <= 40 else f"⚠ TED {_ted_a:.1f}%"
                            opts_fr.append(
                                f"**Option 1 — Réduire la durée**\n"
                                f"→ {_r_mont:,.0f} MAD · {_dur_max_age} mois "
                                f"(âge à l'échéance : {_age_end:.0f} ans ≤ 60)\n"
                                f"Mensualité : {_mens_a:,.0f} MAD/mois · TED : {_ted_a:.1f}% {_ok_a}"
                            )
                            opts_ar.append(
                                f"**الخيار 1 — تقليص المدة**\n"
                                f"← {_r_mont:,.0f} درهم · {_dur_max_age} شهراً "
                                f"(العمر عند الانتهاء: {_age_end:.0f} سنة ≤ 60)\n"
                                f"القسط : {_mens_a:,.0f} درهم · نسبة : {_ted_a:.1f}% {_ok_a}"
                            )
                            opts_en.append(
                                f"**Option 1 — Reduce the term**\n"
                                f"→ {_r_mont:,.0f} MAD · {_dur_max_age} months "
                                f"(age at maturity: {_age_end:.0f} yrs ≤ 60)\n"
                                f"Payment: {_mens_a:,.0f} MAD/mo · TED: {_ted_a:.1f}% {_ok_a}"
                            )
                            opts_drj.append(
                                f"**Option 1 — T9les l-mudda**\n"
                                f"← {_r_mont:,.0f} MAD · {_dur_max_age} chhour "
                                f"(3omrek f nihayt: {_age_end:.0f} 3am ≤ 60)\n"
                                f"Qist: {_mens_a:,.0f} MAD · Nssba: {_ted_a:.1f}% {_ok_a}"
                            )

                    # Option B : réduire le montant pour passer sous 40%
                    if (_blk_ted or _blk_age) and _r_rev > 0 and _r_dur > 0:
                        _dur_ref = _r_dur
                        if _blk_age and _r_age_cur > 0:
                            _dur_ref = min(_r_dur, max(12, int((60 - _r_age_cur) * 12)))
                        _mens_max_b = _r_rev * 0.40
                        _mont_max_b = _mens_max_b * _dur_ref
                        if _mont_max_b < _r_mont:
                            _n = len(opts_fr) + 1
                            opts_fr.append(
                                f"**Option {_n} — Réduire le montant**\n"
                                f"→ {_mont_max_b:,.0f} MAD · {_dur_ref} mois\n"
                                f"Mensualité : {_mens_max_b:,.0f} MAD/mois · TED : 40.0% ✓"
                            )
                            opts_ar.append(
                                f"**الخيار {_n} — تخفيض المبلغ**\n"
                                f"← {_mont_max_b:,.0f} درهم · {_dur_ref} شهراً\n"
                                f"القسط : {_mens_max_b:,.0f} درهم · نسبة : 40.0% ✓"
                            )
                            opts_en.append(
                                f"**Option {_n} — Reduce the amount**\n"
                                f"→ {_mont_max_b:,.0f} MAD · {_dur_ref} months\n"
                                f"Payment: {_mens_max_b:,.0f} MAD/mo · TED: 40.0% ✓"
                            )
                            opts_drj.append(
                                f"**Option {_n} — T9les l-mablagh**\n"
                                f"← {_mont_max_b:,.0f} MAD · {_dur_ref} chhour\n"
                                f"Qist: {_mens_max_b:,.0f} MAD · Nssba: 40.0% ✓"
                            )

                    # Option C : co-emprunteur (si aucune option précédente ne règle tout)
                    if not opts_fr or (opts_fr and _blk_ted and _r_ted > 45):
                        _rev_besoin = (_r_mens / 0.40) if _r_mens > 0 else 0
                        if _rev_besoin > _r_rev:
                            _n = len(opts_fr) + 1
                            _delta_rev = _rev_besoin - _r_rev
                            opts_fr.append(
                                f"**Option {_n} — Ajouter un co-emprunteur**\n"
                                f"→ Revenu supplémentaire nécessaire : {_delta_rev:,.0f} MAD/mois\n"
                                f"Revenu combiné : {_rev_besoin:,.0f} MAD → TED : 40.0% ✓"
                            )
                            opts_ar.append(
                                f"**الخيار {_n} — إضافة مقترض مشارك**\n"
                                f"← دخل إضافي مطلوب : {_delta_rev:,.0f} درهم/شهر\n"
                                f"الدخل المجمع : {_rev_besoin:,.0f} درهم → نسبة : 40.0% ✓"
                            )
                            opts_en.append(
                                f"**Option {_n} — Add a co-borrower**\n"
                                f"→ Additional income needed: {_delta_rev:,.0f} MAD/month\n"
                                f"Combined income: {_rev_besoin:,.0f} MAD → TED: 40.0% ✓"
                            )
                            opts_drj.append(
                                f"**Option {_n} — Dir modawin**\n"
                                f"← Dakhl zayad li khassk: {_delta_rev:,.0f} MAD/chhour\n"
                                f"Dakhl majmu3: {_rev_besoin:,.0f} MAD → Nssba: 40.0% ✓"
                            )

                    if opts_fr:
                        # Build a combined "Option 3 — Les deux" when both montant + durée options exist
                        _has_both = _blk_ted and _blk_age and len(opts_fr) >= 2
                        if _has_both and _r_rev > 0:
                            _dur_ref3  = max(12, int((60 - _r_age_cur) * 12)) if _r_age_cur > 0 else 48
                            _mens_max3 = _r_rev * 0.40
                            _mont3     = _mens_max3 * _dur_ref3
                            _ted3      = (_mens_max3 / _r_rev) * 100
                            _n3 = len(opts_fr) + 1
                            opts_fr.append(
                                f"**Option {_n3} — Les deux combinés** ★ Recommandé\n"
                                f"→ {_mont3:,.0f} MAD · {_dur_ref3} mois · "
                                f"Mensualité : {_mens_max3:,.0f} MAD/mois · TED : {_ted3:.1f}% ✓"
                            )
                            opts_ar.append(
                                f"**الخيار {_n3} — الجمع بين الاثنين** ★ موصى به\n"
                                f"← {_mont3:,.0f} درهم · {_dur_ref3} شهراً · "
                                f"القسط: {_mens_max3:,.0f} درهم · نسبة: {_ted3:.1f}% ✓"
                            )
                            opts_en.append(
                                f"**Option {_n3} — Both combined** ★ Recommended\n"
                                f"→ {_mont3:,.0f} MAD · {_dur_ref3} months · "
                                f"Payment: {_mens_max3:,.0f} MAD/mo · TED: {_ted3:.1f}% ✓"
                            )
                            opts_drj.append(
                                f"**Option {_n3} — Jouj m3a ba3d** ★ Mansuh\n"
                                f"← {_mont3:,.0f} MAD · {_dur_ref3} chhour · "
                                f"Qist: {_mens_max3:,.0f} MAD · Nssba: {_ted3:.1f}% ✓"
                            )

                        n_opts = len(opts_fr)
                        intro = {
                            "fr":     f"Voici {n_opts} scénario{'s' if n_opts > 1 else ''} calculé{'s' if n_opts > 1 else ''} sur votre dossier :",
                            "ar":     f"إليك {n_opts} {'سيناريوهات' if n_opts > 1 else 'سيناريو'} محسوبة على ملفك :",
                            "en":     f"Here {'are' if n_opts > 1 else 'is'} {n_opts} scenario{'s' if n_opts > 1 else ''} calculated for your file:",
                            "darija": f"Hna {n_opts} {'options' if n_opts > 1 else 'option'} li 7sebna 3la dossier dyalek :",
                        }
                        _best_idx = len(opts_fr) - 1
                        _closing = {
                            "fr":     (f"\n\nL'option {_best_idx + 1} maximise vos chances d'approbation "
                                       f"tout en gardant une mensualité confortable. "
                                       f"Voulez-vous qu'on relance une simulation sur cette base ?"),
                            "ar":     (f"\n\nالخيار {_best_idx + 1} يُعظّم فرص قبولك مع الحفاظ على قسط مريح. "
                                       f"هل تريد إعادة المحاكاة بناءً عليه؟"),
                            "en":     (f"\n\nOption {_best_idx + 1} maximises your approval chances "
                                       f"while keeping a comfortable monthly payment. "
                                       f"Would you like to resimulate on this basis?"),
                            "darija": (f"\n\nL-option {_best_idx + 1} katkhallik 3andak tawaqo3 kbir "
                                       f"m3a qist mri7. Bghiti n3awdo simulation 3la had l-asas?"),
                        }
                        reps = {
                            "fr":     intro["fr"]     + "\n\n" + "\n\n".join(opts_fr)     + _closing["fr"],
                            "ar":     intro["ar"]     + "\n\n" + "\n\n".join(opts_ar)     + _closing["ar"],
                            "en":     intro["en"]     + "\n\n" + "\n\n".join(opts_en)     + _closing["en"],
                            "darija": intro["darija"] + "\n\n" + "\n\n".join(opts_drj)    + _closing["darija"],
                        }
                        return reps.get(langue, reps["fr"])

                else:
                    # ── Explication du refus avec chiffres réels ─────────────
                    # Construire les phrases de raison avec vraies valeurs
                    parts_fr, parts_ar, parts_en, parts_drj = [], [], [], []

                    if _blk_age and _r_age_fin > 0 and _r_dur > 0:
                        parts_fr.append(
                            f"avec une durée de {_r_dur} mois, votre âge à l'échéance serait de "
                            f"**{_r_age_fin:.0f} ans**, ce qui dépasse la limite de 60 ans fixée par Al Barid Bank"
                        )
                        parts_ar.append(
                            f"بمدة {_r_dur} شهراً، سيكون عمرك عند انتهاء القرض "
                            f"**{_r_age_fin:.0f} سنة**، وهو يتجاوز الحد الأقصى 60 سنة"
                        )
                        parts_en.append(
                            f"with a {_r_dur}-month term, your age at maturity would be "
                            f"**{_r_age_fin:.0f} years**, exceeding the 60-year limit set by Al Barid Bank"
                        )
                        parts_drj.append(
                            f"b-mudda {_r_dur} chhour, 3omrek f nihayt l-qard ghadi ykun "
                            f"**{_r_age_fin:.0f} 3am**, li katfut l-7add: 60 3am"
                        )

                    if _blk_ted and _r_ted > 0:
                        _gap = _r_ted - 40
                        parts_fr.append(
                            f"votre taux d'endettement actuel est de **{_r_ted:.1f}%**"
                            + (f", soit **{_r_mens:,.0f} MAD** de mensualité sur {_r_rev:,.0f} MAD de revenu" if _r_mens > 0 and _r_rev > 0 else "")
                            + f", légèrement au-dessus du plafond de 40% autorisé"
                        )
                        parts_ar.append(
                            f"نسبة مديونيتك الحالية **{_r_ted:.1f}%**"
                            + (f"، أي قسط **{_r_mens:,.0f} درهم** من دخل {_r_rev:,.0f} درهم" if _r_mens > 0 and _r_rev > 0 else "")
                            + f"، وهي تتجاوز الحد المسموح 40%"
                        )
                        parts_en.append(
                            f"your current debt ratio is **{_r_ted:.1f}%**"
                            + (f", meaning a **{_r_mens:,.0f} MAD** monthly payment on {_r_rev:,.0f} MAD income" if _r_mens > 0 and _r_rev > 0 else "")
                            + f", slightly above the 40% regulatory cap"
                        )
                        parts_drj.append(
                            f"nssba d-dyun dyalek hiya **{_r_ted:.1f}%**"
                            + (f" — qist **{_r_mens:,.0f} MAD** 3la dakhl {_r_rev:,.0f} MAD" if _r_mens > 0 and _r_rev > 0 else "")
                            + f", li katfut l-7add l-9anuni 40%"
                        )

                    if _blk_rav and _r_rav > 0:
                        parts_fr.append(
                            f"votre reste à vivre après mensualité est de **{_r_rav:,.0f} MAD**, "
                            f"inférieur au minimum de 1 500 MAD requis"
                        )
                        parts_ar.append(
                            f"ما يتبقى لك بعد القسط هو **{_r_rav:,.0f} درهم**، "
                            f"أقل من الحد الأدنى 1 500 درهم"
                        )
                        parts_en.append(
                            f"your remaining income after the monthly payment is **{_r_rav:,.0f} MAD**, "
                            f"below the 1,500 MAD minimum required"
                        )
                        parts_drj.append(
                            f"chi li kayb9a 3andek b3d l-qist hwa **{_r_rav:,.0f} MAD**, "
                            f"aqal men l-7add: 1 500 MAD"
                        )

                    if _blk_emp and _r_anc > 0:
                        _anc_str = format_anciennete(_r_anc)
                        parts_fr.append(
                            f"votre ancienneté dans l'emploi actuel est de **{_anc_str}**, "
                            f"inférieure au minimum d'un an requis"
                        )
                        parts_ar.append(
                            f"أقدميتك في وظيفتك الحالية **{_anc_str}** فقط، "
                            f"دون الحد الأدنى المطلوب سنة كاملة"
                        )
                        parts_en.append(
                            f"your seniority in your current position is **{_anc_str}**, "
                            f"below the one-year minimum required"
                        )
                        parts_drj.append(
                            f"a9damiya dyalek f-l-khidma hiya **{_anc_str}** gha, "
                            f"aqal men sna li kat7tab l-bank"
                        )

                    def _build_explication(parts, lang_intro):
                        if len(parts) == 0:
                            return ""
                        if len(parts) == 1:
                            return lang_intro["single"] + parts[0] + "."
                        if len(parts) == 2:
                            return (lang_intro["two_intro"]
                                    + lang_intro["first"] + parts[0] + ". "
                                    + lang_intro["second"] + parts[1] + ".")
                        # 3+ raisons
                        return lang_intro["multi"] + "\n" + "\n".join(f"  - {p}" for p in parts)

                    _intro_fr = {
                        "single":    "Votre demande n'a pas pu être acceptée en l'état car ",
                        "two_intro": "Votre demande n'a pas pu être acceptée en l'état pour deux raisons principales. ",
                        "first":     "Premièrement, ",
                        "second":    "Deuxièmement, ",
                        "multi":     "Votre demande a été refusée pour les raisons suivantes :",
                    }
                    _intro_ar = {
                        "single":    "لم يتمكن البنك من قبول طلبك حالياً لأن ",
                        "two_intro": "لم يتمكن البنك من قبول طلبك لسببين رئيسيين. ",
                        "first":     "أولاً، ",
                        "second":    "ثانياً، ",
                        "multi":     "رُفض طلبك للأسباب التالية :",
                    }
                    _intro_en = {
                        "single":    "Your application could not be approved as submitted because ",
                        "two_intro": "Your application could not be approved for two main reasons. ",
                        "first":     "First, ",
                        "second":    "Second, ",
                        "multi":     "Your application was refused for the following reasons:",
                    }
                    _intro_drj = {
                        "single":    "L-bank ma 9drch y9bel t-talab dyalek daba 7it ",
                        "two_intro": "L-bank ma 9drch y9bel t-talab dyalek l-jouj sabab rassiyin. ",
                        "first":     "L-awwal, ",
                        "second":    "T-tani, ",
                        "multi":     "L-bank rfd t-talab dyalek b-had l-asbab:",
                    }

                    expl_fr  = _build_explication(parts_fr,  _intro_fr)
                    expl_ar  = _build_explication(parts_ar,  _intro_ar)
                    expl_en  = _build_explication(parts_en,  _intro_en)
                    expl_drj = _build_explication(parts_drj, _intro_drj)

                    if expl_fr:
                        # Build SHAP factor table (top 5 factors with status icons)
                        def _shap_table(shap_v_local, lang):
                            rows = []
                            for v in shap_v_local[:5]:
                                feat = v.get("feature", "")
                                nm   = nom_shap(feat)
                                dire = v.get("direction", "")
                                sv   = float(v.get("shap_value", 0))
                                if dire == "RISQUE" or sv < -0.05:
                                    if abs(sv) > 0.15:
                                        icon = {"fr": "🔴", "ar": "🔴", "en": "🔴", "darija": "🔴"}.get(lang, "🔴")
                                    else:
                                        icon = "🟡"
                                elif dire == "PROTECTEUR" or sv > 0.05:
                                    icon = "🟢"
                                else:
                                    icon = "⚪"
                                # Add real value for key features
                                _ted_v   = float(cli.get("taux_endettement", 0))
                                _ted_v   = _ted_v if _ted_v > 1 else _ted_v * 100
                                _dur_v   = int(cli.get("duree_credit_mois", 0) or 0)
                                _anc_v   = float(cli.get("anciennete_emploi_ans") or 0)
                                _age_v   = float(cli.get("age_fin_credit") or 0)
                                if feat == "taux_endettement" and _ted_v > 0:
                                    detail = {"fr": f"{_ted_v:.1f}% — seuil 40%", "ar": f"{_ted_v:.1f}% — الحد 40%",
                                              "en": f"{_ted_v:.1f}% — cap 40%", "darija": f"{_ted_v:.1f}% — 7add 40%"}.get(lang, f"{_ted_v:.1f}%")
                                elif feat == "duree_credit_mois" and _dur_v > 0:
                                    detail = {"fr": f"{_dur_v} mois", "ar": f"{_dur_v} شهراً",
                                              "en": f"{_dur_v} months", "darija": f"{_dur_v} chhour"}.get(lang, f"{_dur_v}")
                                elif feat == "anciennete_emploi_ans" and _anc_v > 0:
                                    detail = format_anciennete(_anc_v)
                                elif feat == "age_ans" and _age_v > 0:
                                    detail = {"fr": f"fin crédit : {_age_v:.0f} ans", "ar": f"نهاية القرض : {_age_v:.0f} سنة",
                                              "en": f"credit end : {_age_v:.0f} yrs", "darija": f"nihayt qard: {_age_v:.0f} 3am"}.get(lang, "")
                                else:
                                    detail = ""
                                suffix = f" — {detail}" if detail else ""
                                rows.append(f"{icon} {nm}{suffix}")
                            return "\n".join(rows)

                        _intro_table = {
                            "fr":     "Notre modèle a évalué votre dossier sur les facteurs suivants :\n\n",
                            "ar":     "قيّم نموذجنا ملفك على العوامل التالية :\n\n",
                            "en":     "Our model evaluated your file on the following factors:\n\n",
                            "darija": "L-model dyalna 9ayym dossier dyalek 3la had l-3awamil :\n\n",
                        }
                        _next_step = {
                            "fr":     "\n\nVoulez-vous voir les 3 scénarios pour améliorer votre dossier ?",
                            "ar":     "\n\nهل تريد رؤية الخيارات الممكنة لتحسين ملفك؟",
                            "en":     "\n\nWould you like to see the 3 scenarios to improve your file?",
                            "darija": "\n\nBghiti tchouf 3 options bach t7sen dossier dyalek?",
                        }
                        reps = {
                            "fr":     _intro_table["fr"]     + _shap_table(shap_v, "fr")     + "\n\n" + expl_fr  + _next_step["fr"],
                            "ar":     _intro_table["ar"]     + _shap_table(shap_v, "ar")     + "\n\n" + expl_ar  + _next_step["ar"],
                            "en":     _intro_table["en"]     + _shap_table(shap_v, "en")     + "\n\n" + expl_en  + _next_step["en"],
                            "darija": _intro_table["darija"] + _shap_table(shap_v, "darija") + "\n\n" + expl_drj + _next_step["darija"],
                        }
                        return reps.get(langue, reps["fr"])
            except Exception:
                pass

        # ── NOTE ABB ─────────────────────────────────────────
        _note_triggers = [
            "chno hiya b", "chno howa b", "chno had b",
            "chno nota", "chno note", "c koi b", "c quoi b",
            "ach ma3na", "ma3na had", "explain note", "chno bb",
            "chno b+", "chno b-", "nota abb", "note abb",
            # French triggers
            "veut dire quoi b", "ca veut dire quoi b", "c'est quoi b",
            "c est quoi b", "que signifie b", "signifie b+", "signifie b-",
        ]
        if any(t in msg_lower for t in _note_triggers) or intent == "note_abb":
            abb = sc.get("abb") or {}
            note = abb.get("note", "")
            if note:
                try:
                    from core.explainer import expliquer_variable as _expl_var

                    # ── Note definition ───────────────────────────────────────
                    _note_def = {
                        "fr": {
                            "BBB": "votre profil est excellent — risque très faible, dossier solide",
                            "BB+": "votre profil est très bon — quelques points à surveiller mais rien de bloquant",
                            "BB":  "votre profil est bon — risque modéré, dossier viable",
                            "BB-": "votre profil est acceptable mais quelques points méritent attention",
                            "B+":  "votre profil est acceptable, mais il présente quelques points à surveiller",
                            "B":   "votre profil présente un risque modéré — des améliorations sont recommandées",
                            "B-":  "votre profil présente des points de vigilance, mais cela n'exclut pas nécessairement l'obtention du crédit — un conseiller l'examine en détail",
                            "CCC": "votre profil présente un risque élevé — le dossier est difficile en l'état",
                        },
                        "ar": {
                            "BBB": "ملفك ممتاز — مخاطر منخفضة جداً، ملف متين",
                            "BB+": "ملفك جيد جداً — بعض النقاط للمراقبة لكن لا شيء حاسم",
                            "BB":  "ملفك جيد — مخاطر معتدلة، ملف قابل",
                            "BB-": "ملفك مقبول لكن بعض النقاط تستحق الانتباه",
                            "B+":  "ملفك مقبول لكن فيه بعض نقاط يجب مراقبتها",
                            "B":   "ملفك يحمل مخاطر معتدلة — تحسينات موصى بها",
                            "B-":  "ملفك يحتوي على بعض نقاط المراقبة — هذا لا يعني بالضرورة الرفض، سيفحصه المستشار بالتفصيل",
                            "CCC": "ملفك يحمل مخاطر عالية — الوضع الحالي صعب",
                        },
                        "en": {
                            "BBB": "your profile is excellent — very low risk, solid file",
                            "BB+": "your profile is very good — a few points to watch but nothing blocking",
                            "BB":  "your profile is good — moderate risk, viable file",
                            "BB-": "your profile is acceptable but some points deserve attention",
                            "B+":  "your profile is acceptable but has some points to watch",
                            "B":   "your profile has moderate risk — improvements are recommended",
                            "B-":  "your profile has some points to watch — this does not necessarily exclude approval, a counselor will examine it in detail",
                            "CCC": "your profile carries high risk — the file is difficult as-is",
                        },
                        "darija": {
                            "BBB": "profil dyalek mmtaz — khatar 9lil bzzaf, dossier matin",
                            "BB+": "profil dyalek mzyan bzzaf — chi 7wayej t9ader tbqa 3lihom",
                            "BB":  "profil dyalek mzyan — khatar metwaset, dossier mumkin",
                            "BB-": "profil dyalek maqbul, walakin kayen chi 7wayej khasna n3awlhom",
                            "B+":  "profil dyalek maqbul, walakin kayen chi 7wayej khasna ntfaqaw 3lihom",
                            "B":   "profil dyalek 3andou khatar metwaset — t7sin mnsuh",
                            "B-":  "profil dyalek fih khatar kbir — t7sin muhim",
                            "CCC": "profil dyalek fih khatar 3ali — dossier s3ib f-had l-7al",
                        },
                    }
                    # Find the matching note definition (prefix match: BBB→BBB, BB+→BB+, B+→B+...)
                    def _get_note_def(n, lg):
                        d = _note_def.get(lg, _note_def["fr"])
                        if n in d:
                            return d[n]
                        for k in ["BBB", "BB+", "BB", "BB-", "B+", "B", "B-", "CCC"]:
                            if n.startswith(k):
                                return d.get(k, "")
                        return ""

                    note_def_str = _get_note_def(note, langue)

                    # ── Positive factors with real client numbers ─────────────
                    prot_shap = [v for v in shap_v if v.get("direction") == "PROTECTEUR"][:3]
                    risk_shap = [v for v in shap_v if v.get("direction") == "RISQUE"][:3]

                    pos_phrases, risk_phrases = [], []

                    for v in prot_shap:
                        feat = v.get("feature", "")
                        p = _expl_var(feat, "PROTECTEUR", langue, cli)
                        # Enrich with actual numbers for key features
                        _ted_val = float(cli.get("taux_endettement", 0))
                        _ted_val = _ted_val if _ted_val > 1 else _ted_val * 100
                        _anc_e   = float(cli.get("anciennete_emploi_ans") or 0)
                        _rav_val = float(cli.get("reste_a_vivre", 0) or 0)
                        if feat == "taux_endettement" and _ted_val > 0 and _ted_val <= 40:
                            p = {
                                "fr":     f"votre taux d'endettement de {_ted_val:.1f}% est bien en dessous du plafond de 40%",
                                "ar":     f"نسبة مديونيتك {_ted_val:.1f}% هي بعيدة عن حد 40% — نقطة قوية",
                                "en":     f"your debt ratio of {_ted_val:.1f}% is well below the 40% cap",
                                "darija": f"nssba d-dyun dyalek {_ted_val:.1f}% bzaf ta7t l-7add 40%",
                            }.get(langue, p)
                        elif feat == "anciennete_emploi_ans" and _anc_e >= 1:
                            _anc_str = format_anciennete(_anc_e)
                            p = {
                                "fr":     f"vos {_anc_str} d'ancienneté dans l'emploi constituent un point positif",
                                "ar":     f"أقدميتك {_anc_str} في العمل تُعدّ نقطة إيجابية",
                                "en":     f"your {_anc_str} of employment seniority is a positive point",
                                "darija": f"a9damiya dyalek {_anc_str} f-l-khidma hiya 7ayyed",
                            }.get(langue, p)
                        elif feat == "reste_a_vivre" and _rav_val >= 1500:
                            p = {
                                "fr":     f"votre reste à vivre de {_rav_val:,.0f} MAD après mensualité est confortable",
                                "ar":     f"المبلغ المتبقي بعد القسط {_rav_val:,.0f} درهم مريح",
                                "en":     f"your remaining income of {_rav_val:,.0f} MAD after the payment is comfortable",
                                "darija": f"chi li kayb9a 3andek {_rav_val:,.0f} MAD mri7",
                            }.get(langue, p)
                        if p:
                            pos_phrases.append(p)

                    for v in risk_shap:
                        feat = v.get("feature", "")
                        p = _expl_var(feat, "RISQUE", langue, cli)
                        _dur_val = int(cli.get("duree_credit_mois", 0) or 0)
                        _age_fin = float(cli.get("age_fin_credit") or 0)
                        _anc_e2  = float(cli.get("anciennete_emploi_ans") or 99)
                        if feat == "duree_credit_mois" and _dur_val > 0:
                            p = {
                                "fr":     f"la durée longue de {_dur_val} mois a pesé dans l'évaluation",
                                "ar":     f"المدة الطويلة {_dur_val} شهراً أثّرت في التقييم",
                                "en":     f"the long {_dur_val}-month duration weighed in the evaluation",
                                "darija": f"l-mudda twila dial {_dur_val} chhour w9lat f-ta9yim",
                            }.get(langue, p)
                        elif feat in ("EXT_SOURCE_MEAN", "flag_ext1_disponible"):
                            p = {
                                "fr":     "votre historique de crédit externe encore limité a pesé dans l'évaluation",
                                "ar":     "سجلك الائتماني الخارجي المحدود أثّر في التقييم",
                                "en":     "your still limited external credit history weighed in the evaluation",
                                "darija": "l-historique dial credit dyalek men barra mazal m9assar w w9al f-ta9yim",
                            }.get(langue, p)
                        elif feat == "age_ans" and _age_fin > 60:
                            p = {
                                "fr":     f"votre âge en fin de crédit ({_age_fin:.0f} ans) dépasse la limite de 60 ans",
                                "ar":     f"عمرك عند انتهاء القرض ({_age_fin:.0f} سنة) يتجاوز الحد 60 سنة",
                                "en":     f"your age at credit end ({_age_fin:.0f} years) exceeds the 60-year limit",
                                "darija": f"3omrek f nihayt l-qard ({_age_fin:.0f} 3am) fot l-7add 60 3am",
                            }.get(langue, p)
                        if p:
                            risk_phrases.append(p)

                    # ── Assemble the full explanation ─────────────────────────
                    def _build_note_resp(lang):
                        nd = _get_note_def(note, lang)
                        parts = [f"La note **{note}** signifie que {nd}."] if lang == "fr" else (
                                 [f"**{note}** معناها أن {nd}."] if lang == "ar" else (
                                 [f"Rating **{note}** means {nd}."] if lang == "en" else
                                 [f"Nota **{note}** ka3ni {nd}."]
                        ))
                        pp = [p for p in pos_phrases if p][:2]
                        rp = [p for p in risk_phrases if p][:2]
                        if pp:
                            sep = " et " if lang == "fr" else (" و" if lang == "ar" else (" and " if lang == "en" else " w "))
                            pfx = {
                                "fr": "Points positifs : ", "ar": "النقاط الإيجابية : ",
                                "en": "Positive points: ", "darija": "L-7wayej mzyanin : "
                            }.get(lang, "")
                            parts.append(pfx + sep.join(pp) + ".")
                        if rp:
                            pfx2 = {
                                "fr": "Cependant, ", "ar": "غير أن ", "en": "However, ", "darija": "Walakin, "
                            }.get(lang, "")
                            sep2 = " et " if lang == "fr" else (" و" if lang == "ar" else (" and " if lang == "en" else " w "))
                            parts.append(pfx2 + sep2.join(rp) + ".")
                        # Next step
                        if dec == "ACCORD":
                            ns = {"fr": "Votre dossier est transmis à un conseiller qui vous contactera pour finaliser.",
                                  "ar": "ملفك محال إلى مستشار سيتصل بك لإنهاء الإجراءات.",
                                  "en": "Your file is being forwarded to an advisor who will contact you to finalise.",
                                  "darija": "Dossier dyalek ghadi lwl-conseiller li ghadi yt9bek bach ykammel."}.get(lang, "")
                        elif dec in ("REFUSE", "REFUSE_ELIG"):
                            ns = {"fr": "Voulez-vous qu'on calcule comment améliorer cette note ?",
                                  "ar": "هل تريد أن نحسب كيف يمكن تحسين هذه النقطة؟",
                                  "en": "Would you like to calculate how to improve this rating?",
                                  "darija": "Bghiti n7esbo kifach t7sen had nota?"}.get(lang, "")
                        else:
                            ns = {"fr": "Votre dossier est en cours d'analyse — un conseiller vous contactera.",
                                  "ar": "ملفك قيد التحليل — سيتصل بك مستشار.",
                                  "en": "Your file is under analysis — an advisor will contact you.",
                                  "darija": "Dossier dyalek 9ayd t7lil — ghadi yt9bek conseil."}.get(lang, "")
                        if ns:
                            parts.append(ns)
                        return " ".join(parts)

                    _rdv_suffix = _rdv_continuation(langue) if st.session_state.get("_rdv_interrupted_step", 0) > 0 else ""
                    if _rdv_suffix:
                        st.session_state["_rdv_interrupted_step"] = 0
                    return _build_note_resp(langue) + _rdv_suffix

                except Exception:
                    # Fallback to simple explanation
                    expl = _expliquer_note_abb(note, langue)
                    reps = {
                        "darija": f"Nota ABB dyalek hiya **{note}**. {expl}\nBghiti n3awnek t7sna?",
                        "fr":     f"Votre note ABB est **{note}**. {expl}\nVoulez-vous qu'on l'améliore ensemble ?",
                        "en":     f"Your ABB rating is **{note}**. {expl}\nWould you like to improve it?",
                        "ar":     f"تنقيطك ABB هو **{note}**. {expl}\nهل تريد تحسينه؟",
                    }
                    return reps.get(langue, reps["fr"])

        # ── EXPLICATION TAUX D'ENDETTEMENT ────────────────────
        # "ca veut dire quoi 13.8" / "ca veut dire quoi mon taux d endettement"
        _taux_expl_q = [
            "veut dire", "signifie", "ca veut", "que veut",
            "ça veut", "c'est quoi", "c est quoi",
            "what does", "what is", "explain",
        ]
        _taux_expl_ctx = [
            "taux d'endettement", "taux endettement", "endettement",
            "taux de", "13.", "14.", "15.", "16.", "17.", "18.", "19.", "20.",
            "21.", "22.", "23.", "24.", "25.", "26.", "27.", "28.", "29.",
            "30.", "31.", "32.", "33.", "34.", "35.",
        ]
        if (any(q in msg_lower for q in _taux_expl_q) and
                any(c in msg_lower for c in _taux_expl_ctx) and
                "b+" not in msg_lower and "b-" not in msg_lower):
            _ted_raw = cli.get("taux_endettement", 0)
            try:
                _ted_raw = float(_ted_raw)
            except (TypeError, ValueError):
                _ted_raw = 0.0
            _ted_pct = _ted_raw if _ted_raw > 1 else _ted_raw * 100
            _rev_ted = float(cli.get("revenu_mensuel_MAD", 0))
            if _ted_pct > 0:
                if _ted_pct <= 40:
                    _status_fr = (f"vous êtes **bien en dessous** de la limite légale de 40% "
                                  f"— c'est l'un des points les plus forts de votre dossier")
                    _status_ar = "أنت بعيد عن الحد الأقصى 40% — نقطة قوية جداً في ملفك"
                    _status_en = f"you're well below the 40% legal limit — one of the strongest points in your file"
                    _status_drj = f"nta machi 7ta l 40% — hada 7ayyed bzzaf f dossier dyalek"
                else:
                    _gap = _ted_pct - 40
                    _status_fr = (f"vous dépassez de **{_gap:.1f}%** la limite de 40% "
                                  f"fixée par Bank Al-Maghrib — c'est l'obstacle principal à régler")
                    _status_ar = f"تتجاوز الحد الأقصى 40% بمقدار {_gap:.1f}% — هذا هو العائق الرئيسي"
                    _status_en = f"you're {_gap:.1f}% over the 40% Bank Al-Maghrib limit — the main obstacle to resolve"
                    _status_drj = f"nta fot l 40% b {_gap:.1f}% — had l-mochkil l-kbir li khasna n7ello"
                _rdv_sfx = _rdv_continuation(langue) if st.session_state.get("_rdv_interrupted_step", 0) > 0 else ""
                if _rdv_sfx:
                    st.session_state["_rdv_interrupted_step"] = 0
                reps = {
                    "fr":     (f"{_ted_pct:.1f}% veut dire que votre mensualité représente "
                               f"{_ted_pct:.1f}% de votre salaire mensuel — {_status_fr}.{_rdv_sfx}"),
                    "ar":     (f"{_ted_pct:.1f}% تعني أن قسطك الشهري يمثل "
                               f"{_ted_pct:.1f}% من راتبك — {_status_ar}.{_rdv_sfx}"),
                    "en":     (f"{_ted_pct:.1f}% means your monthly repayment "
                               f"takes up {_ted_pct:.1f}% of your salary — {_status_en}.{_rdv_sfx}"),
                    "darija": (f"{_ted_pct:.1f}% ka3ni l-qist dyalek kayan fih "
                               f"{_ted_pct:.1f}% men dakhl dyalek — {_status_drj}.{_rdv_sfx}"),
                }
                return reps.get(langue, reps["fr"])

        # ── RÉPONSE OUI/NON DIRECTE sur le statut du dossier ────
        # BUG3: "dites-moi oui ou non" → ne pas renvoyer l'analyse SHAP
        _yn_triggers = [
            "oui ou non", "dites-moi oui", "juste oui ou non",
            "just yes or no", "yes or no", "نعم أم لا", "iyeh wla la",
            "wla la", "accepté ou refusé", "refuse ou accepte",
        ]
        if any(t in msg_lower for t in _yn_triggers):
            _yn_icons = {
                "ACCORD":       ("✅", "approuvé"),
                "REFUSE":       ("❌", "refusé"),
                "REFUSE_ELIG":  ("❌", "refusé"),
                "ALERTE":       ("⚠️", "en examen"),
            }
            _ic, _lb = _yn_icons.get(dec, ("❓", dec))
            reps = {
                "fr":     f"Votre dossier est {_ic} **{_lb}** (décision actuelle du système de scoring).",
                "ar":     {"ACCORD": f"ملفك ✅ **مقبول**.", "REFUSE": f"ملفك ❌ **مرفوض**.", "ALERTE": f"ملفك ⚠️ **قيد المراجعة**."}.get(dec, f"الحالة: {dec}"),
                "darija": {"ACCORD": f"Dossier dyalek ✅ **maqbul**.", "REFUSE": f"Dossier dyalek ❌ **marfud**.", "ALERTE": f"Dossier dyalek ⚠️ **9ayd l-mra9aba**."}.get(dec, dec),
                "en":     {"ACCORD": f"Your application is ✅ **approved**.", "REFUSE": f"Your application is ❌ **refused**.", "ALERTE": f"Your application is ⚠️ **under review**."}.get(dec, f"Status: {dec}"),
            }
            return reps.get(langue, reps["fr"])

        # ── ÉTAT DOSSIER / "chno l7al daba" ──────────────────
        _etat_triggers = [
            "chno l7al", "l7al daba", "chno l7al daba",
            "kifach dossier", "chno l7al dyali", "chno mochkil daba",
            "shno l7al", "l7al dyali", "chno howa l mochkil",
        ]
        if any(t in msg_lower for t in _etat_triggers) or intent == "etat_dossier":
            revenu  = float(cli.get("revenu_mensuel_MAD", 0))
            montant = float(cli.get("montant_credit_mad", 0))
            mudda   = int(cli.get("duree_credit_mois", 60))
            ted     = float(cli.get("taux_endettement", 0))
            raisons_raw = cli.get("_raisons", [])

            if dec in ("REFUSE", "REFUSE_ELIG") and raisons_raw:
                raison_principale = _humaniser_raison(raisons_raw[0], langue)
                if revenu > 0 and montant > 0:
                    mens_max = revenu * 0.40
                    mont_max = mens_max * mudda
                    reps = {
                        "darija": (f"L7al daba: dossier dyalek **marfud**.\n"
                                   f"Sabab rassi: {raison_principale}.\n"
                                   f"Ila n9esti l-mablagh l **{mont_max:,.0f} MAD**, "
                                   f"nssba d-dyun dyalek ghadi twsal l 40% — "
                                   f"hadi l-7ella l-a9rab lil 9bul."),
                        "fr":     (f"Situation actuelle : dossier **refusé**.\n"
                                   f"Raison principale : {raison_principale}.\n"
                                   f"Si vous réduisez à **{mont_max:,.0f} MAD**, "
                                   f"votre taux d'endettement atteindrait 40%."),
                        "en":     (f"Current status: file **refused**.\n"
                                   f"Main reason: {raison_principale}.\n"
                                   f"If you reduce to **{mont_max:,.0f} MAD**, "
                                   f"your debt ratio would reach 40%."),
                        "ar":     (f"الوضع الحالي: الملف **مرفوض**.\n"
                                   f"السبب الرئيسي: {raison_principale}.\n"
                                   f"إذا خفضت المبلغ إلى **{mont_max:,.0f} MAD** "
                                   f"سيصل معدل مديونيتك إلى 40%."),
                    }
                else:
                    reps = {
                        "darija": f"L7al daba: dossier marfud — sabab rassi: {raison_principale}.",
                        "fr":     f"Situation : dossier refusé — raison : {raison_principale}.",
                        "en":     f"Status: refused — main reason: {raison_principale}.",
                        "ar":     f"الوضع: مرفوض — السبب: {raison_principale}.",
                    }
            elif dec == "ALERTE":
                reps = {
                    "darija": ("L7al daba: dossier dyalek **fi mra7la d-t7a9a9**. "
                               "L-bank kayt9a9a9 f ba3d l-ma3lumat. "
                               "Bghiti nshuf chno momkin n7snoh?"),
                    "fr":     ("Situation actuelle : dossier **en examen**. "
                               "La banque vérifie certaines informations. "
                               "Voulez-vous qu'on explore les améliorations ?"),
                    "en":     ("Current status: file **under review**. "
                               "The bank is verifying some details. "
                               "Would you like to explore improvements?"),
                    "ar":     ("الوضع الحالي: الملف **قيد المراجعة**. "
                               "يتحقق البنك من بعض المعلومات. "
                               "هل تريد استكشاف التحسينات؟"),
                }
            else:
                reps = {
                    "darija": ("L7al daba: dossier dyalek **maqbul** — mabrouk! "
                               "Bghiti t3ref chno khassk tjib l-agence?"),
                    "fr":     ("Situation actuelle : dossier **approuvé** — félicitations ! "
                               "Voulez-vous connaître les documents à apporter ?"),
                    "en":     ("Current status: file **approved** — congratulations! "
                               "Would you like to know the documents to bring?"),
                    "ar":     ("الوضع الحالي: الملف **مقبول** — مبروك! "
                               "هل تريد معرفة الوثائق المطلوبة؟"),
                }
            return reps.get(langue, reps["fr"])

        # ── MONTANT MAX / "ch7al t9edro te3twni" ─────────────
        _montant_max_triggers = [
            "ch7al t9edro te3twni", "9addash te3twni", "ch7al ne9der nakhod",
            "max li t9dro", "mablagh maximum", "montant maximum",
            "ch7al te3twni", "shhal te3twni", "ch7al n9der nakhod",
            "combien pouvez", "montant max", "maximum que",
            # RULE 2: French "how much can I borrow?" patterns
            "je peux prendre combien", "combien je peux", "combien puis-je",
            "combien puis je", "prendre combien", "emprunter combien",
            "je peux emprunter", "je peux obtenir combien", "combien pourrais",
            "augmenter le montant", "augmenter mon montant", "augmentar",
        ]
        if any(t in msg_lower for t in _montant_max_triggers) or intent == "montant_max":
            revenu  = float(cli.get("revenu_mensuel_MAD", 0))
            mudda   = int(cli.get("duree_credit_mois", 60))
            if revenu > 0:
                mens_max = revenu * 0.40
                mont_max = mens_max * mudda
                reps = {
                    "darija": (f"B dakhl dyalek ({revenu:,.0f} MAD/chhour), "
                               f"mablagh maximum li t9dro te3twniw hwa **{mont_max:,.0f} MAD** "
                               f"3la {mudda} chhour — hadi li katkhallib nssba 40% "
                               f"(l-qist: {mens_max:,.0f} MAD/chhour). "
                               f"Bghiti n3awd l-7isab b mudda okhra?"),
                    "fr":     (f"Avec votre revenu ({revenu:,.0f} MAD/mois), "
                               f"le montant maximum est **{mont_max:,.0f} MAD** "
                               f"sur {mudda} mois — mensualité : {mens_max:,.0f} MAD. "
                               f"Souhaitez-vous recalculer avec une autre durée ?"),
                    "en":     (f"With your income ({revenu:,.0f} MAD/month), "
                               f"the maximum amount is **{mont_max:,.0f} MAD** "
                               f"over {mudda} months — monthly payment: {mens_max:,.0f} MAD."),
                    "ar":     (f"بدخلك ({revenu:,.0f} درهم/شهر)، "
                               f"الحد الأقصى هو **{mont_max:,.0f} درهم** "
                               f"على {mudda} شهر — القسط: {mens_max:,.0f} درهم."),
                }
                return reps.get(langue, reps["fr"])

        # ── RELANCE SIMULATION — "comment je relance / refais la simulation" ──
        _relance_triggers = [
            # Relancer / refaire la simulation
            "comment relancer", "relancer la simulation", "comment je relance",
            "refaire la simulation", "nouvelle simulation comment",
            "comment faire une nouvelle", "lancer une nouvelle simulation",
            "comment simuler à nouveau", "comment je refais",
            # Tester / essayer / appliquer
            "comment je fais pour tester", "comment tester", "pour tester ça",
            "pour tester ca", "pour tester",
            "retester", "re-tester", "retester ca", "retester ça",
            "comment je fais pour retester", "tester à nouveau", "tester a nouveau",
            "comment je teste", "comment essayer", "comment appliquer",
            "comment je fais ça", "comment je fais ca",
            "comment faire ça", "comment faire ca", "comment faire pour",
            "comment changer le montant", "comment modifier ma demande",
            "comment modifier le montant", "comment modifier la durée",
            "pour changer le montant", "pour modifier",
            # English
            "how to test this", "how do i test", "how to try this",
            "how to restart", "how do i restart", "how to resimulate",
            "how to apply this", "how to change the amount",
            # Darija
            "kifach n3awd simulation", "kifach dir simulation jdida",
            "kifach ntesta", "kifach ndiru", "ash ndir bach ntesta",
            "ash ndir bach n3awd", "wach n9der nbeddel",
            "kifach n9der nbeddel", "kifach n9der n3awd",
            # Arabic
            "كيف أعيد المحاكاة", "كيف أغير المبلغ", "كيف أجرب",
            "كيف أفعل ذلك", "كيف أطبق",
        ]
        if any(t in msg_lower for t in _relance_triggers):
            reps = {
                "fr": ("Cliquez sur le bouton **🔄 Resimulation** — "
                       "changez uniquement le montant et la durée, puis relancez. "
                       "Toutes vos autres données (revenu, âge, situation professionnelle) sont déjà enregistrées, vous n'avez rien à ressaisir."),
                "ar": ("اضغط على زر **🔄 إعادة المحاكاة** — "
                       "غيّر فقط المبلغ والمدة ثم أعد التشغيل. "
                       "جميع بياناتك الأخرى (الدخل، السن، الوضعية) محفوظة، لا داعي لإعادة الإدخال."),
                "en": ("Click the **🔄 Resimulate** button — "
                       "change only the amount and duration, then relaunch. "
                       "All your other data (income, age, employment) is already saved, nothing to re-enter."),
                "darija": ("Klick 3la bouton **🔄 Resimulation** — "
                           "beddel gha l-mablagh w l-mudda, w 3awwed dir start. "
                           "Koll l-ma3lumat okhra dyalek (dakhl, 3omr, wad3iya) msajjlin, "
                           "ma3ndakch t3awd tdkhol walo."),
            }
            return reps.get(langue, reps["fr"])

        # ── SIMULATIONS AVANCÉES ─────────────────────────────
        # "si je réduis", "si mon salaire", "durée optimale", "co-emprunteur"
        # → calculer et répondre avec de vrais chiffres (RULE 2 + RULE 6)
        _sim_rev     = float(cli.get("revenu_mensuel_MAD", 0))
        _sim_dur     = int(cli.get("duree_credit_mois", 0)) or 60
        _sim_mont    = float(cli.get("montant_credit_mad", 0))
        _sim_ted_raw = float(cli.get("taux_endettement", 0))
        _sim_ted_pct = _sim_ted_raw if _sim_ted_raw > 1 else _sim_ted_raw * 100
        _sim_age     = float(cli.get("age_ans") or cli.get("age_actuel") or 0)

        # ── Scenario: "si mon TED baisse de X%" ─────────────
        # PRIORITÉ : handler TED-% avant handler montant-MAD pour éviter
        # que "2%" soit interprété comme "2 MAD"
        import re as _re_sim
        _ted_pct_match = _re_sim.search(
            r'(?:ted|taux\s*d[\'e]ndettement|taux\s*d[\'e]ndettement|taux\s+baisse|endettement\s*baisse)'
            r'[^%\d]{0,30}(?:baisse?|r[ée]duit?|diminu|moins|de)\s*(?:de\s+)?(\d+(?:[.,]\d+)?)\s*%',
            msg_lower, _re_sim.IGNORECASE
        )
        if not _ted_pct_match:
            _ted_pct_match = _re_sim.search(
                r'(?:baisse?|r[ée]duit?|diminue?)\s*(?:de\s+)?(\d+(?:[.,]\d+)?)\s*%'
                r'[^%\d]{0,30}(?:ted|endettement)',
                msg_lower, _re_sim.IGNORECASE
            )
        if not _ted_pct_match:
            # "si mon TED passe à 35%" ou "si TED = 33%"
            _ted_pct_match = _re_sim.search(
                r'(?:ted|taux)[^%\d]{0,20}(?:passe?\s+[àa]|devient?|sera|serait|[=àa])\s*(\d+(?:[.,]\d+)?)\s*%',
                msg_lower, _re_sim.IGNORECASE
            )
        # Aussi capturer "monte de X%" / "augmente de X%"
        _ted_monte_match = None
        if not _ted_pct_match:
            _ted_monte_match = _re_sim.search(
                r'(?:ted|taux)[^%\d]{0,20}(?:monte?|augmente?|hausse?)\s*(?:de\s+)?(\d+(?:[.,]\d+)?)\s*%',
                msg_lower, _re_sim.IGNORECASE
            )
        if _ted_monte_match:
            _ted_pct_match = _ted_monte_match  # réutiliser le bloc suivant
        if _ted_pct_match and _sim_rev > 0:
            try:
                _pct_val = float(_ted_pct_match.group(1).replace(",", "."))
                # Détecter si c'est une réduction, une augmentation OU une valeur cible
                _is_target = any(w in msg_lower for w in ["passe à", "passe a", "devient", "sera", "serait", "="]) \
                             and not any(w in msg_lower for w in ["baisse de", "réduit de", "diminue de", "monte de", "augmente de"])
                _is_hausse = any(w in msg_lower for w in ["monte", "augmente", "hausse", "monte de"])
                if _is_target:
                    _new_ted_val = _pct_val
                elif _is_hausse:
                    _new_ted_val = _sim_ted_pct + _pct_val
                else:
                    _new_ted_val = _sim_ted_pct - _pct_val
                _new_mens_ted = (_new_ted_val / 100) * _sim_rev
                _ok_str_ted   = "✓ sous la limite de 40%" if _new_ted_val <= 40 else f"⚠ au-dessus de 40% — révision nécessaire"
                if _is_target:
                    _context_str = f"passe à {_pct_val:.0f}%"
                elif _is_hausse:
                    _context_str = f"monte de {_pct_val:.0f}%"
                else:
                    _context_str = f"baisse de {_pct_val:.0f}%"
                reps_ted = {
                    "fr": (
                        f"Si votre TED {_context_str}, votre mensualité maximale autorisée serait "
                        f"de **{_new_mens_ted:,.0f} MAD/mois** ({_ok_str_ted}).\n\n"
                        f"Actuellement votre TED est à **{_sim_ted_pct:.1f}%**. "
                        f"{'Cette amélioration vous rapproche de l\'accord.' if _new_ted_val <= 40 else 'Il vous faudrait réduire davantage pour passer sous 40%.'}"
                    ),
                    "ar": (
                        f"إذا انخفض TED الخاص بك بنسبة {_pct_val:.0f}%، فإن القسط الشهري الأقصى المسموح سيكون "
                        f"**{_new_mens_ted:,.0f} درهم/شهر** ({_ok_str_ted}).\n\n"
                        f"حالياً TED = **{_sim_ted_pct:.1f}%**."
                    ),
                    "en": (
                        f"If your TED {_context_str}, your maximum allowed monthly payment would be "
                        f"**{_new_mens_ted:,.0f} MAD/month** ({_ok_str_ted}).\n\n"
                        f"Your current TED is **{_sim_ted_pct:.1f}%**."
                    ),
                    "darija": (
                        f"Ila TED dyalek n9es b {_pct_val:.0f}%, l-qist maximal msmoh ghadi ykun "
                        f"**{_new_mens_ted:,.0f} MAD/shahr** ({_ok_str_ted}).\n\n"
                        f"Daba TED = **{_sim_ted_pct:.1f}%**."
                    ),
                }
                return reps_ted.get(langue, reps_ted["fr"])
            except (ValueError, ZeroDivisionError):
                pass

        # ── Scenario: "si je réduis de / à X MAD" ──────────
        _reduire_match = _re_sim.search(
            r'(?:r[ée]duis?|baisse?|diminu|moins|n9[ae]s)\w*\s+'
            r'(?:de\s+)?(\d[\d\s]*(?:\.\d+)?)\s*(?:mad|dh|dirham)?',
            msg_lower, _re_sim.IGNORECASE
        )
        if not _reduire_match:
            _reduire_match = _re_sim.search(
                r'(\d[\d\s]{2,8})\s*(?:mad|dh)?\s*(?:de moins|en moins|de r[ée]duction)',
                msg_lower, _re_sim.IGNORECASE
            )
        if _reduire_match and _sim_rev > 0 and _sim_dur > 0:
            try:
                _delta = float(_reduire_match.group(1).replace(" ", ""))
                _new_mont = _sim_mont - _delta
                if _new_mont > 0:
                    _new_mens  = _new_mont / _sim_dur
                    _new_ted   = (_new_mens / _sim_rev) * 100
                    _ok_str    = "✓ sous la limite" if _new_ted <= 40 else "⚠ encore au-dessus"
                    reps = {
                        "fr": (f"Si vous réduisez de **{_delta:,.0f} MAD**, "
                               f"le nouveau montant serait **{_new_mont:,.0f} MAD** "
                               f"— mensualité : {_new_mens:,.0f} MAD, "
                               f"taux d'endettement : **{_new_ted:.1f}%** ({_ok_str} des 40%). "
                               f"Voulez-vous qu'on explore cette option ?"),
                        "darija": (f"Ila n9esti b **{_delta:,.0f} MAD**, "
                                   f"l-mablagh jdid ghadi ykun **{_new_mont:,.0f} MAD** "
                                   f"— qist: {_new_mens:,.0f} MAD, nssba: **{_new_ted:.1f}%** ({_ok_str}). "
                                   f"Bghiti n3awdo b had l-mablagh?"),
                        "ar": (f"إذا خفضت بـ **{_delta:,.0f} درهم**، "
                               f"المبلغ الجديد سيكون **{_new_mont:,.0f} درهم** "
                               f"— القسط: {_new_mens:,.0f} درهم، نسبة المديونية: **{_new_ted:.1f}%** ({_ok_str})."),
                        "en": (f"If you reduce by **{_delta:,.0f} MAD**, "
                               f"the new amount would be **{_new_mont:,.0f} MAD** "
                               f"— payment: {_new_mens:,.0f} MAD/month, "
                               f"debt ratio: **{_new_ted:.1f}%** ({_ok_str} of 40%)."),
                    }
                    return reps.get(langue, reps["fr"])
            except (ValueError, ZeroDivisionError):
                pass

        # ── Scenario: "si mon salaire passe à / augmente à X" ──
        _salaire_match = _re_sim.search(
            r'(?:salaire|revenu|dakhl|salary|income)\s*'
            r'(?:passe?s?\s*[àa]|augmente\s*[àa]|devient?|sera|serait|di|tkun)\s*'
            r'(\d[\d\s]{2,8})\s*(?:mad|dh|dirham)?',
            msg_lower, _re_sim.IGNORECASE
        )
        if not _salaire_match:
            _salaire_match = _re_sim.search(
                r'(\d[\d\s]{2,8})\s*(?:mad|dh)\s*'
                r'(?:de salaire|de revenu|dakhl|d\'augmentation)',
                msg_lower, _re_sim.IGNORECASE
            )
        if _salaire_match and _sim_mont > 0 and _sim_dur > 0:
            try:
                _new_rev   = float(_salaire_match.group(1).replace(" ", ""))
                _cur_mens  = _sim_mont / _sim_dur
                _new_ted   = (_cur_mens / _new_rev) * 100
                _new_max   = _new_rev * 0.40 * _sim_dur
                _ok_str    = "✓ sous la limite de 40%" if _new_ted <= 40 else f"⚠ encore à {_new_ted:.1f}%"
                reps = {
                    "fr": (f"Avec un salaire de **{_new_rev:,.0f} MAD/mois**, "
                           f"votre taux d'endettement serait **{_new_ted:.1f}%** ({_ok_str}). "
                           f"Et votre capacité d'emprunt maximum passerait à **{_new_max:,.0f} MAD** "
                           f"sur {_sim_dur} mois."),
                    "darija": (f"B dakhl dyal **{_new_rev:,.0f} MAD/chhour**, "
                               f"nssba d-dyun dyalek ghadya tkun **{_new_ted:.1f}%** ({_ok_str}). "
                               f"Mablagh max dyalek ghadi ywsal l **{_new_max:,.0f} MAD**."),
                    "ar": (f"براتب **{_new_rev:,.0f} درهم/شهر**، "
                           f"ستصبح نسبة مديونيتك **{_new_ted:.1f}%** ({_ok_str}). "
                           f"وحدّك الأقصى سيصل إلى **{_new_max:,.0f} درهم**."),
                    "en": (f"With a salary of **{_new_rev:,.0f} MAD/month**, "
                           f"your debt ratio would be **{_new_ted:.1f}%** ({_ok_str}). "
                           f"Your maximum borrowing capacity would reach **{_new_max:,.0f} MAD** "
                           f"over {_sim_dur} months."),
                }
                return reps.get(langue, reps["fr"])
            except (ValueError, ZeroDivisionError):
                pass

        # ── Scenario: "durée optimale" ────────────────────────
        _duree_opt_triggers = [
            "durée optimale", "duree optimale", "meilleure durée", "quelle durée",
            "durée idéale", "duree ideale", "combien de mois", "mudda mzyana",
            "ash l-mudda", "optimal duration", "best duration",
        ]
        if any(t in msg_lower for t in _duree_opt_triggers) and _sim_rev > 0 and _sim_mont > 0:
            _mens_max_opt = _sim_rev * 0.40
            _dur_min      = max(12, int(_sim_mont / _mens_max_opt) + 1)
            _age_dur_max  = int((60 - _sim_age) * 12) if _sim_age > 0 else 300
            _dur_max      = min(300, _age_dur_max)
            _dur_opt      = min(_dur_max, max(_dur_min, _sim_dur))
            _mens_opt     = _sim_mont / _dur_opt if _dur_opt > 0 else 0
            _ted_opt      = (_mens_opt / _sim_rev) * 100 if _sim_rev > 0 else 0
            reps = {
                "fr": (f"Pour votre montant de {_sim_mont:,.0f} MAD avec votre revenu de {_sim_rev:,.0f} MAD/mois, "
                       f"la durée minimum pour rester sous 40% est **{_dur_min} mois**. "
                       f"Sur **{_dur_opt} mois**, votre mensualité serait {_mens_opt:,.0f} MAD "
                       f"— taux d'endettement : {_ted_opt:.1f}%. "
                       f"Quelle durée préférez-vous ?"),
                "darija": (f"L-mablagh dyalek {_sim_mont:,.0f} MAD m3a dakhl {_sim_rev:,.0f} MAD, "
                           f"l-mudda l-d9i9a bach tbqa t7t 40% hiya **{_dur_min} chhour**. "
                           f"3la **{_dur_opt} chhour**: qist {_mens_opt:,.0f} MAD — nssba {_ted_opt:.1f}%."),
                "ar": (f"لمبلغ {_sim_mont:,.0f} درهم براتب {_sim_rev:,.0f} درهم/شهر، "
                       f"الحد الأدنى للمدة للبقاء تحت 40% هو **{_dur_min} شهراً**. "
                       f"على **{_dur_opt} شهراً**: قسط {_mens_opt:,.0f} درهم — نسبة {_ted_opt:.1f}%."),
                "en": (f"For {_sim_mont:,.0f} MAD with your income of {_sim_rev:,.0f} MAD/month, "
                       f"the minimum term to stay under 40% is **{_dur_min} months**. "
                       f"Over **{_dur_opt} months**: payment {_mens_opt:,.0f} MAD — ratio {_ted_opt:.1f}%."),
            }
            return reps.get(langue, reps["fr"])

        # ── Scenario: "co-emprunteur / caution" ───────────────
        _co_triggers = [
            "co-emprunteur", "co emprunteur", "coemprunteur",
            "conjoint", "avec quelqu'un", "avec ma femme", "avec mon mari",
            "avec mon père", "avec ma mère", "avec un garant", "caution",
            "modawin", "kafil", "kafala",
        ]
        # "garant" seul exclu car substring de "garantit/garantie/garantir"
        _co_match = any(t in msg_lower for t in _co_triggers)
        if not _co_match and " garant" in msg_lower and not any(
            g in msg_lower for g in ["garantit", "garantie", "garantir", "garantis"]
        ):
            _co_match = True
        if _co_match and _sim_rev > 0:
            # Extraire le revenu du co-emprunteur si mentionné dans le message
            import re as _re_co
            _co_rev_match = _re_co.search(
                r'(\d[\d\s]{2,9})\s*(mad|dh|dirham|MAD)',
                msg, _re_co.IGNORECASE
            )
            _co_rev_val = 0.0
            if _co_rev_match:
                try:
                    _co_rev_val = float(_co_rev_match.group(1).replace(" ", "").replace(" ", ""))
                except (ValueError, AttributeError):
                    _co_rev_val = 0.0
            # Si pas de valeur dans le message, utiliser 5 000 comme exemple
            _co_rev_used = _co_rev_val if _co_rev_val > 500 else 5000
            _co_combined = _sim_rev + _co_rev_used
            _co_mens_max = _co_combined * 0.40
            _co_example = (f"votre co-emprunteur gagne **{_co_rev_used:,.0f} MAD/mois**"
                           if _co_rev_val > 500 else
                           f"votre co-emprunteur gagne **{_co_rev_used:,.0f} MAD/mois** (exemple)")
            reps = {
                "fr": (
                    f"Avec un co-emprunteur, on combine les deux revenus pour calculer le TED. "
                    f"Si {_co_example}, votre revenu combiné serait "
                    f"**{_co_combined:,.0f} MAD/mois** — "
                    f"mensualité maximum à 40% : **{_co_mens_max:,.0f} MAD**.\n\n"
                    f"Important : le co-emprunteur améliore le TED, mais ne contourne pas "
                    f"les règles d'âge fin crédit ou d'ancienneté d'emploi.\n"
                    f"Quelle est la situation professionnelle de votre co-emprunteur (CDI, revenu stable) ?"
                ),
                "darija": (
                    f"M3a modawin, katkhesspow dakhl dyalkoum m3a ba3d bash t7esbo TED. "
                    f"Ila kan dakhl dyal modawin **{_co_rev_used:,.0f} MAD**, "
                    f"dakhl l-majmu3 ghadi ykun **{_co_combined:,.0f} MAD** — "
                    f"qist max 3la 40%: **{_co_mens_max:,.0f} MAD**.\n\n"
                    f"Mouhim: modawin kayzid l-capacity dial l-qard, "
                    f"wakin ma kayshalsh qawanin l-3omr wla l-a9damiya.\n"
                    f"Ash l-7al dyal l-modawin (3andu CDI, dakhl mwakked)?"
                ),
                "ar": (
                    f"مع مقترض مشارك، يتم جمع الدخلين لحساب نسبة المديونية. "
                    f"إذا كان دخله **{_co_rev_used:,.0f} درهم/شهر**، "
                    f"يصبح الدخل المجمع **{_co_combined:,.0f} درهم** — "
                    f"قسط أقصى عند 40%: **{_co_mens_max:,.0f} درهم**.\n\n"
                    f"مهم: المقترض المشارك يحسّن نسبة المديونية، لكنه لا يلغي قاعدة السن أو الأقدمية.\n"
                    f"ما الوضع المهني للمقترض المشارك (عقد دائم، دخل مستقر)؟"
                ),
                "en": (
                    f"With a co-borrower, both incomes are combined to calculate the debt ratio. "
                    f"If your co-borrower earns **{_co_rev_used:,.0f} MAD/month**, "
                    f"your combined income would be **{_co_combined:,.0f} MAD** — "
                    f"max monthly payment at 40%: **{_co_mens_max:,.0f} MAD**.\n\n"
                    f"Important: a co-borrower improves the TED but doesn't bypass "
                    f"the age or employment seniority rules.\n"
                    f"What is the co-borrower's professional situation (permanent contract, stable income)?"
                ),
            }
            return reps.get(langue, reps["fr"])

        # ── CHANGER TYPE CRÉDIT ───────────────────────────────
        _change_triggers = [
            "wach ila 7ewelt", "ila beddelt naw3", "7ewwel l istihlaki",
            "wach ila ghayyart", "credit istihlaki", "changer type",
            "badel naw3", "hawel credit", "7ewwel credit",
            "credit conso", "passer en conso", "credit stihlak",
        ]
        if any(t in msg_lower for t in _change_triggers) or intent == "change_credit":
            reps = {
                "darija": ("Iyeh, momkin t7ewwel l-talab dyalek l credit istihlaki. "
                           "L-crédit istihlaki 3andu 7doud makhtalfa: mablagh max 500.000 MAD, "
                           "mudda max 84 chhour. "
                           "Dir simulation jdida f l-form bach nchofu ila t9eblok."),
                "fr":     ("Oui, vous pouvez refaire la simulation en crédit consommation. "
                           "Plafond : 500.000 MAD, durée max : 84 mois. "
                           "Relancez une simulation avec le nouveau type de crédit."),
                "en":     ("Yes, you can switch to a consumer credit simulation. "
                           "Cap: 500,000 MAD, max term: 84 months. "
                           "Please restart the simulation with the new credit type."),
                "ar":     ("نعم، يمكنك تحويل طلبك إلى قرض استهلاكي. "
                           "الحد الأقصى: 500.000 درهم، مدة أقصاها 84 شهراً. "
                           "أعد المحاكاة باختيار نوع القرض الجديد."),
            }
            return reps.get(langue, reps["fr"])

        # ── TAUX D'ENDETTEMENT — réponse directe avec valeur réelle ─────────
        # Intercepts BEFORE simulation handler: "mon taux est de combien", TED, Arabic نسبة المديونية
        _ted_direct_q = [
            "taux d'endettement est de combien", "mon taux est de combien",
            "taux d endettement de combien", "quel est mon taux d endettement",
            "quel est mon ted", "mon ted est", "ted est de", "ted de combien",
            "combien est mon taux", "mon taux d endettement",
            # Arabic / Darija
            "نسبة المديونية", "ما هي نسبة مديونيتي", "نسبة التزامي",
            "ما هو التاكس", "تاكس داندتمون", "nssba d dyun dyali",
        ]
        _ted_raw_val = float(cli.get("taux_endettement", 0))
        _ted_pct_val = _ted_raw_val if _ted_raw_val > 1 else _ted_raw_val * 100
        if any(t in msg_lower for t in _ted_direct_q) and _ted_pct_val > 0:
            _rev_val  = float(cli.get("revenu_mensuel_MAD", 0))
            _mens_val = _rev_val * _ted_pct_val / 100 if _rev_val > 0 else 0
            _above    = _ted_pct_val > 40
            _gap_str  = f" ({_ted_pct_val - 40:.1f}% au-dessus de la limite)" if _above else ""
            reps = {
                "fr": (f"Votre taux d'endettement est de **{_ted_pct_val:.1f}%**"
                       + (f", soit **{_mens_val:,.0f} MAD** sur votre revenu de {_rev_val:,.0f} MAD/mois consacrés aux remboursements." if _rev_val > 0 else ".")
                       + (f" Ce taux **dépasse** la limite légale de 40%{_gap_str} — c'est le principal point à corriger." if _above else " Vous êtes **sous** la limite de 40% — c'est un point fort.")),
                "ar": (f"نسبة مديونيتك هي **{_ted_pct_val:.1f}%**"
                       + (f"، أي **{_mens_val:,.0f} درهم** من دخلك {_rev_val:,.0f} درهم/شهر تُصرف على الأقساط." if _rev_val > 0 else ".")
                       + (f" هذه النسبة **تتجاوز** الحد القانوني 40% — وهذا العائق الرئيسي." if _above else " أنت **تحت** حد 40% — هذه نقطة قوة.")),
                "en": (f"Your debt-to-income ratio is **{_ted_pct_val:.1f}%**"
                       + (f", meaning **{_mens_val:,.0f} MAD** of your {_rev_val:,.0f} MAD/month income goes to debt repayments." if _rev_val > 0 else ".")
                       + (f" This **exceeds** the 40% legal cap — the main issue to fix." if _above else " You're **under** the 40% limit — that's a strength.")),
                "darija": (f"Nssba d-dyun dyalek hiya **{_ted_pct_val:.1f}%**"
                           + (f" — {_mens_val:,.0f} MAD men {_rev_val:,.0f} MAD dakhl dyalek kayshi l-dyun." if _rev_val > 0 else ".")
                           + (f" Katfut 40% — hada l-mochkil l-asasi li khasna n7elloh." if _above else " Nta ta7t 40% — hada 7ayyed bzaf.")),
            }
            return reps.get(langue, reps["fr"])

        # ── TED — réponse directe si TED mentionné ──────────────────────────
        if ("ted" in msg_lower or "taux d'endettement" in msg_lower or "taux endettement" in msg_lower) and _ted_pct_val > 0:
            _above_ted = _ted_pct_val > 40
            _rev_ted   = float(cli.get("revenu_mensuel_MAD", 0))
            _charges_t = float(cli.get("charges_actuelles") or cli.get("mensualite_externe") or 0)

            # Détecter si la question est "comment réduire" vs "c'est quoi"
            _ted_reduce_kw = [
                "comment passer", "comment passe", "comment reduire", "comment baisser",
                "passer a", "passer à", "passe a", "passe à",
                "descendre", "baisser", "reduire", "réduire",
                "atteindre", "tomber", "comment faire passer",
                "repasser", "repasse",
            ]
            _is_ted_reduce = any(k in msg_lower for k in _ted_reduce_kw)

            if _is_ted_reduce and _above_ted and _rev_ted > 0:
                # Extraire le TED cible si mentionné (ex: "39%", "38%")
                import re as _re_ted
                _match_pct = _re_ted.search(r'(\d+(?:[.,]\d+)?)\s*%', msg_lower)
                _target_ted = float(_match_pct.group(1).replace(',', '.')) if _match_pct else 39.0
                _target_ted = max(1.0, min(39.9, _target_ted))  # clamper en dessous de 40

                _mens_actuelle  = _ted_pct_val / 100 * _rev_ted
                _mens_cible     = _target_ted / 100 * _rev_ted
                _reduction_mens = _mens_actuelle - _mens_cible
                _dur_t          = int(cli.get("duree_credit_mois", 0)) or 60
                _reduction_mont = _reduction_mens * _dur_t

                reps = {
                    "fr": (
                        f"Pour passer de **{_ted_pct_val:.1f}%** à **{_target_ted:.0f}%** "
                        f"avec un revenu de {_rev_ted:,.0f} MAD/mois :\n\n"
                        f"• Mensualité actuelle : **{_mens_actuelle:,.0f} MAD** "
                        f"→ mensualité cible : **{_mens_cible:,.0f} MAD**\n"
                        f"• Il faut **réduire la mensualité de {_reduction_mens:,.0f} MAD**\n"
                        f"• Sur {_dur_t} mois → réduire le montant de **{_reduction_mont:,.0f} MAD**\n\n"
                        f"Options : baisser le montant demandé OU réduire la durée OU solder un crédit existant."
                    ),
                    "darija": (
                        f"Bach tdoz men **{_ted_pct_val:.1f}%** l **{_target_ted:.0f}%** "
                        f"m3a dakhl {_rev_ted:,.0f} MAD :\n\n"
                        f"• Qist daba : **{_mens_actuelle:,.0f} MAD** → qist cible : **{_mens_cible:,.0f} MAD**\n"
                        f"• Khassk t9les l-qist b **{_reduction_mens:,.0f} MAD**\n"
                        f"• 3la {_dur_t} chhour → t9les l-mablagh b **{_reduction_mont:,.0f} MAD**\n\n"
                        f"Khyarat : t9les l-mablagh wla l-mudda wla tsolder credit khor."
                    ),
                    "ar": (
                        f"للانتقال من **{_ted_pct_val:.1f}%** إلى **{_target_ted:.0f}%** "
                        f"بدخل {_rev_ted:,.0f} درهم/شهر :\n\n"
                        f"• القسط الحالي : **{_mens_actuelle:,.0f} درهم** → القسط المستهدف : **{_mens_cible:,.0f} درهم**\n"
                        f"• يجب **تخفيض القسط بـ{_reduction_mens:,.0f} درهم**\n"
                        f"• على {_dur_t} شهراً → تخفيض المبلغ بـ**{_reduction_mont:,.0f} درهم**\n\n"
                        f"الخيارات : تخفيض المبلغ المطلوب أو تقليص المدة أو تسوية قرض قائم."
                    ),
                    "en": (
                        f"To go from **{_ted_pct_val:.1f}%** to **{_target_ted:.0f}%** "
                        f"with income {_rev_ted:,.0f} MAD/month:\n\n"
                        f"• Current instalment: **{_mens_actuelle:,.0f} MAD** → target: **{_mens_cible:,.0f} MAD**\n"
                        f"• Reduce monthly payment by **{_reduction_mens:,.0f} MAD**\n"
                        f"• Over {_dur_t} months → reduce amount by **{_reduction_mont:,.0f} MAD**\n\n"
                        f"Options: lower the requested amount, shorten the term, or pay off an existing loan."
                    ),
                }
                return reps.get(langue, reps["fr"])

            # Réponse définition TED (qu'est-ce que le TED / c'est grave ?)
            _ted_fr  = (f"Votre TED de **{_ted_pct_val:.1f}%** dépasse la limite légale de 40% — "
                        "c'est le motif principal de refus. "
                        "Réduire le montant ou la durée vous permettrait de le corriger.") if _above_ted else (
                        f"Votre TED de **{_ted_pct_val:.1f}%** est en dessous de la limite de 40% — point positif de votre dossier.")
            _ted_ar  = (f"نسبتك **{_ted_pct_val:.1f}%** فوق الحد القانوني 40% — رُفض ملفك بسببها. تقليل المبلغ أو المدة يعالج هذا.") if _above_ted else (
                        f"نسبتك **{_ted_pct_val:.1f}%** تحت الحد 40% — هذا إيجابي.")
            _ted_en  = (f"Your TED of **{_ted_pct_val:.1f}%** exceeds the 40% legal limit — "
                        "the main reason for refusal. Reducing the amount or duration would fix it.") if _above_ted else (
                        f"Your TED of **{_ted_pct_val:.1f}%** is below the 40% limit — a positive point in your file.")
            _ted_drj = (f"TED dyalek **{_ted_pct_val:.1f}%** fot l-7add l-9anuni 40% — "
                        "l-sabab l-asasi dyal r-rafd. t9ess l-mablagh wla l-mudda ghadi y7el had l-mochkil.") if _above_ted else (
                        f"TED dyalek **{_ted_pct_val:.1f}%** ta7t 40% — hada mzyan f dossier dyalek.")
            reps = {"fr": _ted_fr, "ar": _ted_ar, "en": _ted_en, "darija": _ted_drj}
            return reps.get(langue, reps["fr"])

        # ── MENSUALITÉ — réponse directe quand connue ─────────────────────
        _mens_direct_q = [
            "mensualité sera de combien", "la mensualité sera", "ma mensualité sera",
            "combien sera ma mensualité", "montant de ma mensualité",
            "quelle mensualité", "qist dyali shhal",
            "شحال هي القسط", "قسطي الشهري", "ما هو القسط",
        ]
        _mens_known = float(cli.get("mensualite_calculee") or cli.get("mensualite_estimee") or 0)
        if any(t in msg_lower for t in _mens_direct_q) and _mens_known > 0:
            _rev_for_mens = float(cli.get("revenu_mensuel_MAD", 0))
            _max_mens_val = _rev_for_mens * 0.40 if _rev_for_mens > 0 else 0
            _above_mens   = _mens_known > _max_mens_val and _max_mens_val > 0
            reps = {
                "fr": (f"Votre mensualité calculée est de **{_mens_known:,.0f} MAD**."
                       + (f" La limite autorisée avec votre revenu est **{_max_mens_val:,.0f} MAD** — votre mensualité la dépasse de {_mens_known - _max_mens_val:,.0f} MAD." if _above_mens else "")),
                "ar": (f"قسطك الشهري المحسوب هو **{_mens_known:,.0f} درهم**."
                       + (f" الحد الأقصى المسموح به هو **{_max_mens_val:,.0f} درهم** — قسطك يتجاوزه بـ{_mens_known - _max_mens_val:,.0f} درهم." if _above_mens else "")),
                "en": (f"Your calculated monthly payment is **{_mens_known:,.0f} MAD**."
                       + (f" The allowed maximum with your income is **{_max_mens_val:,.0f} MAD** — your payment exceeds it by {_mens_known - _max_mens_val:,.0f} MAD." if _above_mens else "")),
                "darija": (f"L-qist dyalek hwa **{_mens_known:,.0f} MAD**."
                           + (f" L-7add l-msmo7 bih {_max_mens_val:,.0f} MAD — l-qist dyalek fot bih b{_mens_known - _max_mens_val:,.0f} MAD." if _above_mens else "")),
            }
            return reps.get(langue, reps["fr"])

        # ── TAUX DE CHARGE / نسبة التحمل ─────────────────────────────────
        # 58.3% = 100% - 41.7% TED = pourcentage restant après paiements
        _taux_charge_q = [
            "taux de charge", "taux de tenance", "نسبة التحمل", "nssba l-7mil",
            "taux restant", "ma capacité restante",
        ]
        if any(t in msg_lower for t in _taux_charge_q) and _ted_pct_val > 0:
            _charge_pct = 100 - _ted_pct_val
            reps = {
                "fr": (f"Votre taux de charge de **{_charge_pct:.1f}%** représente la part de votre revenu qui reste APRÈS remboursements. "
                       f"Autrement dit, votre taux d'endettement (TED) est de {_ted_pct_val:.1f}%. "
                       f"{'⚠ Ce TED dépasse la limite de 40%.' if _ted_pct_val > 40 else '✓ Ce TED est dans les normes (≤ 40%).'}"),
                "ar": (f"نسبة التحمل **{_charge_pct:.1f}%** هي الجزء المتبقي من دخلك بعد السداد. "
                       f"أي أن نسبة مديونيتك (TED) هي {_ted_pct_val:.1f}%. "
                       f"{'⚠ هذا يتجاوز 40%.' if _ted_pct_val > 40 else '✓ هذا ضمن الحدود المقبولة.'}"),
                "en": (f"Your burden rate of **{_charge_pct:.1f}%** is the share of your income remaining AFTER repayments. "
                       f"In other words, your debt ratio (TED) is {_ted_pct_val:.1f}%. "
                       f"{'⚠ This TED exceeds the 40% cap.' if _ted_pct_val > 40 else '✓ This TED is within the allowed range.'}"),
                "darija": (f"Nssba l-7mil **{_charge_pct:.1f}%** ka3ni had l-juz3 li kayb9a m3ak b3d l-adat. "
                           f"Ya3ni TED dyalek hwa {_ted_pct_val:.1f}%. "
                           f"{'⚠ Katfut 40%.' if _ted_pct_val > 40 else '✓ F l-7doud l-maqbula.'}"),
            }
            return reps.get(langue, reps["fr"])

        # ── SIMULATION PARTIELLE — "X MAD sur Y mois" (revenu = dossier) ───
        # "Si je réduis à 200 000 MAD sur 84 mois, ça change ?"
        # "Et si je prends 300k sur 60 mois ?"
        _ps_rev = float(cli.get("revenu_mensuel_MAD", 0))
        _ps_age = float(cli.get("age_ans") or cli.get("age_actuel") or 0)
        _ps_curr_mont = float(cli.get("montant_credit_mad", 0))
        _ps_curr_dur  = int(cli.get("duree_credit_mois", 0) or 0)

        _ps_match = _re.search(
            r'(\d[\d\s,]*(?:k|000)?)\s*(?:mad|dh|dirham)?\s*'
            r'(?:sur|on|3la|sur\s+une?\s+dur[eé]e\s+de)\s*'
            r'(\d+)\s*(?:mois|months|chhour|shhar)',
            msg_lower, _re.IGNORECASE
        )
        # Also detect "si je réduis à X" + "Y mois" separately
        if not _ps_match:
            _ps_mont_m = _re.search(r'(?:r[ée]dui[st]|prends?|bghit|prendre)\s+[àa]?\s*(\d[\d\s,]+)\s*(?:mad|k)?', msg_lower)
            _ps_dur_m  = _re.search(r'(\d+)\s*(?:mois|months|chhour)', msg_lower)
            if _ps_mont_m and _ps_dur_m:
                class _FakeMatcher:
                    def __init__(self, m1, m2):
                        self._m1 = m1.group(1)
                        self._m2 = m2.group(1)
                    def group(self, n):
                        return self._m1 if n == 1 else self._m2
                _ps_match = _FakeMatcher(_ps_mont_m, _ps_dur_m)

        if _ps_match and _ps_rev > 0:
            try:
                _ps_raw_mont = str(_ps_match.group(1)).replace(" ", "").replace(",", "")
                # Handle "200k" → 200000
                if _ps_raw_mont.lower().endswith("k"):
                    _ps_new_mont = float(_ps_raw_mont[:-1]) * 1000
                else:
                    _ps_new_mont = float(_ps_raw_mont)
                _ps_new_dur = int(_ps_match.group(2))

                # Only proceed if this is actually a change from the current dossier
                if _ps_new_mont > 0 and _ps_new_dur > 0 and (
                    abs(_ps_new_mont - _ps_curr_mont) > 1000 or abs(_ps_new_dur - _ps_curr_dur) > 1
                ):
                    _ps_new_mens = _ps_new_mont / _ps_new_dur
                    _ps_new_ted  = (_ps_new_mens / _ps_rev) * 100
                    _ps_ok       = _ps_new_ted <= 40
                    _ps_age_end  = _ps_age + _ps_new_dur / 12 if _ps_age > 0 else 0
                    _ps_age_ok   = _ps_age_end <= 60 if _ps_age_end > 0 else True

                    # Compare to current scenario
                    _ps_curr_mens = _ps_curr_mont / _ps_curr_dur if _ps_curr_dur > 0 else 0
                    _ps_curr_ted  = (_ps_curr_mens / _ps_rev) * 100 if _ps_curr_mens > 0 else 0

                    _ps_ted_chg   = _ps_curr_ted - _ps_new_ted  # positive = improvement
                    _ps_verdict_fr = ("✓ votre dossier respecterait les critères" if (_ps_ok and _ps_age_ok)
                                      else ("⚠ le TED est encore au-dessus de 40%"  if not _ps_ok else
                                            f"⚠ votre âge à l'échéance serait de {_ps_age_end:.0f} ans (limite : 60 ans)"))
                    _ps_verdict_ar = ("✓ ملفك سيستوفي المعايير" if (_ps_ok and _ps_age_ok)
                                      else ("⚠ نسبة المديونية لا تزال فوق 40%" if not _ps_ok else
                                            f"⚠ عمرك عند الانتهاء سيكون {_ps_age_end:.0f} سنة (الحد: 60)"))
                    _ps_verdict_en = ("✓ your file would meet the criteria" if (_ps_ok and _ps_age_ok)
                                      else ("⚠ TED still above 40%" if not _ps_ok else
                                            f"⚠ age at maturity would be {_ps_age_end:.0f} yrs (limit: 60)"))
                    _ps_verdict_drj = ("✓ dossier dyalek ghadi ywfa b-lma3ayir" if (_ps_ok and _ps_age_ok)
                                       else ("⚠ nssba d-dyun mazal fot 40%" if not _ps_ok else
                                             f"⚠ 3omrek f nihayt {_ps_age_end:.0f} 3am (l-7add: 60)"))

                    _ps_improve_fr  = (f"Cela améliore votre TED de {_ps_ted_chg:.1f}% "
                                       f"(de {_ps_curr_ted:.1f}% à {_ps_new_ted:.1f}%).") if _ps_ted_chg > 0.5 else ""
                    _ps_improve_ar  = (f"هذا يُحسّن نسبتك بـ{_ps_ted_chg:.1f}% "
                                       f"({_ps_curr_ted:.1f}% → {_ps_new_ted:.1f}%).") if _ps_ted_chg > 0.5 else ""
                    _ps_improve_en  = (f"This improves your TED by {_ps_ted_chg:.1f}% "
                                       f"(from {_ps_curr_ted:.1f}% to {_ps_new_ted:.1f}%).") if _ps_ted_chg > 0.5 else ""
                    _ps_improve_drj = (f"Hada kay7sen nssba dyalek b {_ps_ted_chg:.1f}% "
                                       f"({_ps_curr_ted:.1f}% → {_ps_new_ted:.1f}%).") if _ps_ted_chg > 0.5 else ""

                    reps = {
                        "fr":     (f"Oui, cette modification {'améliore considérablement' if _ps_ok and _ps_age_ok else 'améliore'} votre profil. "
                                   f"Avec **{_ps_new_mont:,.0f} MAD sur {_ps_new_dur} mois**, "
                                   f"votre mensualité serait de **{_ps_new_mens:,.0f} MAD** "
                                   f"et votre taux d'endettement de **{_ps_new_ted:.1f}%** — "
                                   f"{_ps_verdict_fr}. "
                                   + (_ps_improve_fr + " " if _ps_improve_fr else "")
                                   + (f"La durée réduite améliore également votre note ABB estimée." if _ps_ok and _ps_age_ok and _ps_new_dur < _ps_curr_dur else "")),
                        "ar":     (f"نعم، هذا التعديل {'يُحسّن ملفك بشكل كبير' if _ps_ok and _ps_age_ok else 'يُحسّن ملفك'}. "
                                   f"بـ**{_ps_new_mont:,.0f} درهم على {_ps_new_dur} شهراً**، "
                                   f"قسطك سيكون **{_ps_new_mens:,.0f} درهم** "
                                   f"ونسبة مديونيتك **{_ps_new_ted:.1f}%** — "
                                   f"{_ps_verdict_ar}. "
                                   + (_ps_improve_ar if _ps_improve_ar else "")),
                        "en":     (f"Yes, this change {'significantly improves' if _ps_ok and _ps_age_ok else 'improves'} your profile. "
                                   f"With **{_ps_new_mont:,.0f} MAD over {_ps_new_dur} months**, "
                                   f"your monthly payment would be **{_ps_new_mens:,.0f} MAD** "
                                   f"and your debt ratio **{_ps_new_ted:.1f}%** — "
                                   f"{_ps_verdict_en}. "
                                   + (_ps_improve_en if _ps_improve_en else "")),
                        "darija": (f"Iyeh, had t-tbdil {'kay7sen dossier dyalek bzzaf' if _ps_ok and _ps_age_ok else 'kay7sen dossier dyalek'}. "
                                   f"B **{_ps_new_mont:,.0f} MAD 3la {_ps_new_dur} chhour**, "
                                   f"l-qist dyalek ghadi ykun **{_ps_new_mens:,.0f} MAD** "
                                   f"w nssba d-dyun **{_ps_new_ted:.1f}%** — "
                                   f"{_ps_verdict_drj}. "
                                   + (_ps_improve_drj if _ps_improve_drj else "")),
                    }
                    return reps.get(langue, reps["fr"])
            except (ValueError, ZeroDivisionError):
                pass

        # ── SIMULATION EXPLICITE — "simulate: revenu X, montant Y, durée Z" ─
        _explicit_sim = _re.search(
            r'(?:simulat\w*|calcul\w*)[^\d]*'
            r'(?:revenu|income|dakhl)[^\d]*(\d[\d\s,]*)'
            r'.*?(?:montant|amount|mablagh)[^\d]*(\d[\d\s,]*)'
            r'.*?(?:dur[eé]e?|mois|months|mudda)[^\d]*(\d[\d\s]*)',
            msg_lower, _re.IGNORECASE | _re.DOTALL
        )
        if not _explicit_sim:
            _explicit_sim = _re.search(
                r'(?:revenu|income|dakhl)[^\d]*(\d[\d\s,]+)'
                r'.*?(?:montant|amount|mablagh)[^\d]*(\d[\d\s,]+)'
                r'.*?(?:dur[eé]e?|mois|months|mudda)[^\d]*(\d[\d\s]+)',
                msg_lower, _re.IGNORECASE | _re.DOTALL
            )
        if _explicit_sim:
            try:
                _esim_rev  = float(_explicit_sim.group(1).replace(" ", "").replace(",", ""))
                _esim_mont = float(_explicit_sim.group(2).replace(" ", "").replace(",", ""))
                _esim_dur  = int(float(_explicit_sim.group(3).replace(" ", "").replace(",", "")))
                if _esim_rev > 0 and _esim_mont > 0 and _esim_dur > 0:
                    _esim_mens = _esim_mont / _esim_dur
                    _esim_ted  = (_esim_mens / _esim_rev) * 100
                    _esim_ok   = _esim_ted <= 40
                    _esim_max  = _esim_rev * 0.40 * _esim_dur
                    reps = {
                        "fr": (f"Simulation : **{_esim_mont:,.0f} MAD** sur **{_esim_dur} mois**, revenu **{_esim_rev:,.0f} MAD/mois** :\n"
                               f"• Mensualité : **{_esim_mens:,.0f} MAD**\n"
                               f"• Taux d'endettement : **{_esim_ted:.1f}%** {'✓ sous la limite de 40%' if _esim_ok else '⚠ dépasse la limite de 40%'}\n"
                               + (f"• Montant max autorisé sur {_esim_dur} mois : **{_esim_max:,.0f} MAD**" if not _esim_ok else "• Dossier viable — souhaitez-vous explorer une autre durée ?")),
                        "ar": (f"محاكاة : **{_esim_mont:,.0f} درهم** على **{_esim_dur} شهراً**، دخل **{_esim_rev:,.0f} درهم/شهر** :\n"
                               f"• القسط : **{_esim_mens:,.0f} درهم**\n"
                               f"• نسبة المديونية : **{_esim_ted:.1f}%** {'✓ تحت 40%' if _esim_ok else '⚠ يتجاوز 40%'}\n"
                               + (f"• الحد الأقصى المسموح : **{_esim_max:,.0f} درهم**" if not _esim_ok else "• الملف قابل — هل تريد مدة أخرى؟")),
                        "en": (f"Simulation: **{_esim_mont:,.0f} MAD** over **{_esim_dur} months**, income **{_esim_rev:,.0f} MAD/month**:\n"
                               f"• Monthly payment: **{_esim_mens:,.0f} MAD**\n"
                               f"• Debt ratio: **{_esim_ted:.1f}%** {'✓ under 40% limit' if _esim_ok else '⚠ over 40% limit'}\n"
                               + (f"• Maximum allowed over {_esim_dur} months: **{_esim_max:,.0f} MAD**" if not _esim_ok else "• Application viable — want to test a different term?")),
                        "darija": (f"Simulation : **{_esim_mont:,.0f} MAD** 3la **{_esim_dur} chhour**, dakhl **{_esim_rev:,.0f} MAD** :\n"
                                   f"• Qist : **{_esim_mens:,.0f} MAD**\n"
                                   f"• Nssba d-dyun : **{_esim_ted:.1f}%** {'✓ ta7t 40%' if _esim_ok else '⚠ katfut 40%'}\n"
                                   + (f"• Mablagh max : **{_esim_max:,.0f} MAD**" if not _esim_ok else "• Dossier maqbul — bghiti t9der mudda okhra?")),
                    }
                    return reps.get(langue, reps["fr"])
            except (ValueError, ZeroDivisionError):
                pass

        # ── SIMULATION — RULE 2: calculer, jamais rediriger vers un bouton ──
        # Exclure les questions de délai/contestation qui contiennent "combien" mais ne sont pas des simulations
        _is_time_or_contest = any(k in msg_lower for k in [
            "combien de temps", "quel delai", "quel délai", "contester",
            "recours", "faire appel", "delai contestation", "délai",
        ])
        if intent == "simulation" and not _is_time_or_contest:
            _rev_sim   = float(cli.get("revenu_mensuel_MAD", 0))
            _dur_cur   = int(cli.get("duree_credit_mois", 0)) or 60
            _mont_sim  = float(cli.get("montant_credit_mad", 0))
            _mens_sim  = float(cli.get("mensualite_calculee") or cli.get("mensualite_estimee") or 0)
            _charges   = float(cli.get("charges_actuelles") or cli.get("mensualite_externe") or 0)

            # ── CAS ACCORD : annoncer le montant approuvé ─────────────────
            if dec == "ACCORD" and _mont_sim > 0:
                _mens_str = f"{_mens_sim:,.0f} MAD/mois" if _mens_sim > 0 else "selon barème"
                reps = {
                    "fr":     f"Votre dossier est approuvé pour **{_mont_sim:,.0f} MAD** sur **{_dur_cur} mois** (mensualité : {_mens_str}). Rendez-vous en agence avec vos originaux pour finaliser.",
                    "darija": f"Dossier dyalek maqbul — **{_mont_sim:,.0f} MAD** f {_dur_cur} chhour (qist {_mens_str}). Dkhol l-agence m3a l-wra9 bach tkammel.",
                    "ar":     f"تمت الموافقة على **{_mont_sim:,.0f} درهم** على {_dur_cur} شهراً (القسط : {_mens_str}). توجه للوكالة بالوثائق لإتمام الإجراءات.",
                    "en":     f"Your file is approved for **{_mont_sim:,.0f} MAD** over {_dur_cur} months (instalment: {_mens_str}). Visit your branch with originals to finalise.",
                }
                return reps.get(langue, reps["fr"])

            if _rev_sim > 0:
                # ── CAS REFUS : déléguer au FallbackEngine (calcul réel blocages) ─
                if dec in ("REFUSE", "REFUSE_ELIG"):
                    try:
                        from core.fallback_engine import FallbackEngine as _FBE
                        _fb = _FBE()
                        _fb_rep = _fb.generer_reponse(
                            message             = msg,
                            decision            = dec,
                            variables_critiques = shap_v or [],
                            client_data         = cli,
                            documents_requis    = docs or {},
                            langue_override     = langue,
                        )
                        if _fb_rep and len(_fb_rep.strip()) > 40:
                            return _fb_rep
                    except Exception:
                        pass

                # ── CAS ALERTE (ou fallback REFUS) : capacité réelle disponible ─
                _mens_dispo  = max(0.0, _rev_sim * 0.40 - _charges)
                _mont_max_cur = _mens_dispo * _dur_cur
                _dur_alt      = 84 if _dur_cur <= 60 else 60
                _mont_max_alt = _mens_dispo * _dur_alt
                _extra_fr = (f" (après charges actuelles {_charges:,.0f} MAD/mois)"
                             if _charges > 0 else "")
                _extra_drj = (f" (men b3d charges {_charges:,.0f} MAD)"
                              if _charges > 0 else "")
                reps = {
                    "darija": (f"B dakhl dyalek ({_rev_sim:,.0f} MAD/chhour), "
                               f"kapasiti dyalek hiya **{_mens_dispo:,.0f} MAD/chhour**{_extra_drj}. "
                               f"3la {_dur_cur} chhour: max **{_mont_max_cur:,.0f} MAD** — "
                               f"3la {_dur_alt} chhour: max **{_mont_max_alt:,.0f} MAD**. "
                               f"Ash bghiti t9der 3lih?"),
                    "fr":     (f"Avec votre revenu de {_rev_sim:,.0f} MAD/mois, "
                               f"votre capacité mensuelle disponible est de **{_mens_dispo:,.0f} MAD**{_extra_fr}. "
                               f"Sur {_dur_cur} mois : max **{_mont_max_cur:,.0f} MAD** — "
                               f"sur {_dur_alt} mois : max **{_mont_max_alt:,.0f} MAD**. "
                               f"Quel montant ou quelle durée souhaitez-vous tester ?"),
                    "en":     (f"With your income of {_rev_sim:,.0f} MAD/month, "
                               f"your available monthly capacity is **{_mens_dispo:,.0f} MAD**{_extra_fr}. "
                               f"Over {_dur_cur} months: max **{_mont_max_cur:,.0f} MAD** — "
                               f"over {_dur_alt} months: max **{_mont_max_alt:,.0f} MAD**. "
                               f"Which amount or duration do you want to test?"),
                    "ar":     (f"بدخلك ({_rev_sim:,.0f} درهم/شهر)، "
                               f"قدرتك الشهرية المتاحة هي **{_mens_dispo:,.0f} درهم**{_extra_fr}. "
                               f"على {_dur_cur} شهراً: أقصى **{_mont_max_cur:,.0f} درهم** — "
                               f"على {_dur_alt} شهراً: أقصى **{_mont_max_alt:,.0f} درهم**. "
                               f"ما المبلغ أو المدة التي تريد اختبارهما؟"),
                }
                return reps.get(langue, reps["fr"])

        # ── RÈGLE 9 — Opérations impossibles / Données privées ──────────────
        # Le bot ne peut PAS : accéder aux soldes, annuler des demandes, signer des contrats,
        # modifier des taux. Ces actions exigent une agence ou le centre d'appels.
        _rule9_solde = [
            "mon solde", "quel est mon solde", "solde actuel", "combien j ai sur",
            "mon compte bancaire", "consulter mon compte",
            "رصيدي", "كم رصيدي", "رصيد حسابي", "my balance", "account balance",
        ]
        _rule9_annuler = [
            "annuler ma demande", "annuler le dossier", "annuler la demande",
            "je veux annuler", "retirer ma demande", "cancel my application",
            "withdraw my application",
            "إلغاء طلبي", "أريد إلغاء",
        ]
        _rule9_signer = [
            "signer le contrat", "je veux signer", "sign the contract",
            "sign now", "je voudrais signer",
            "توقيع العقد", "أريد التوقيع",
        ]
        _rule9_rate_mod = [
            "baissez mon taux", "baisser mon taux d'intérêt", "baisser mon taux d interet",
            "réduire mon taux d'intérêt", "modifier mon taux", "changer mon taux d'intérêt",
        ]

        if any(t in msg_lower for t in _rule9_solde):
            reps = {
                "fr": ("Je ne peux pas accéder à votre solde — vos informations bancaires ne sont pas accessibles ici pour des raisons de sécurité. "
                       "Consultez l'application Al Barid Bank, un GAB, ou appelez le **080 200 32 32**."),
                "ar": ("لا أستطيع الاطلاع على رصيدك — بياناتك المصرفية غير متاحة هنا لأسباب أمنية. "
                       "استخدم تطبيق البريد بنك، أو اتصل على **080 200 32 32**."),
                "en": ("I cannot access your account balance — your banking data is not accessible here for security reasons. "
                       "Use the Al Barid Bank app, an ATM, or call **080 200 32 32**."),
                "darija": ("Ma 9darch nchouf l-solde dyalek — l-ma3lumat l-bankia ma wsolatch hna. "
                           "Sta3mel application Al Barid Bank, aw 3ayet 3la **080 200 32 32**."),
            }
            return reps.get(langue, reps["fr"])

        if any(t in msg_lower for t in _rule9_annuler):
            reps = {
                "fr": ("Je ne peux pas annuler votre demande depuis ici — cette opération doit être faite en agence. "
                       "Contactez votre agence Al Barid Bank ou appelez le **080 200 32 32**."),
                "ar": ("لا أستطيع إلغاء طلبك من هنا — هذه العملية تتم في الوكالة. "
                       "تواصل مع وكالة البريد بنك أو اتصل على **080 200 32 32**."),
                "en": ("I cannot cancel your application from here — this must be done at a branch. "
                       "Contact your Al Barid Bank branch or call **080 200 32 32**."),
                "darija": ("Ma 9darch n7ayyad t-talab dyalek men hna — khassek tmchi l-agence. "
                           "3ayet 3la **080 200 32 32** wla mchi l-agence."),
            }
            return reps.get(langue, reps["fr"])

        if any(t in msg_lower for t in _rule9_signer):
            if dec in ("REFUSE", "REFUSE_ELIG"):
                reps = {
                    "fr": ("Votre dossier est actuellement **refusé** — il n'y a pas de contrat à signer pour l'instant. "
                           "Pour avancer, il faut d'abord corriger les points bloquants. Voulez-vous qu'on explore les options ?"),
                    "ar": ("ملفك **مرفوض** حالياً — لا يوجد عقد للتوقيع في الوقت الراهن. "
                           "للمضي قدماً، يجب تحسين ملفك أولاً. هل تريد استكشاف الخيارات؟"),
                    "en": ("Your application is currently **refused** — there is no contract to sign at this stage. "
                           "To move forward, the blocking points must be fixed first. Want to explore options?"),
                    "darija": ("Dossier dyalek **marfud** — makayench 3a9d tch-towa3 daba. "
                               "Bach tzid, khassek t7san l-aw9a3 l-blokkante l-awal. Bghiti nshuf kifach?"),
                }
            else:
                reps = {
                    "fr": ("Pour signer le contrat, rendez-vous en agence avec votre CIN et les documents requis. "
                           "Je ne peux pas signer à votre place depuis ici. Voulez-vous qu'on prenne rendez-vous ?"),
                    "ar": ("لتوقيع العقد، تفضل بزيارة الوكالة مع بطاقة التعريف والوثائق. "
                           "لا أستطيع التوقيع نيابةً عنك من هنا. هل تريد حجز موعد؟"),
                    "en": ("To sign the contract, visit a branch with your CIN and required documents. "
                           "I cannot sign on your behalf from here. Would you like to book an appointment?"),
                    "darija": ("Bach twa3, mchi l-agence m3a CIN w l-wra9 l-khassin. "
                               "Ma 9darch ntwa3 3labal dyalek men hna. Bghiti n7jez rdv?"),
                }
            return reps.get(langue, reps["fr"])

        if any(t in msg_lower for t in _rule9_rate_mod):
            reps = {
                "fr": ("Je ne peux pas modifier votre taux d'intérêt depuis ici — ce taux est fixé en agence selon votre profil. "
                       "Contactez votre conseiller pour discuter d'une offre personnalisée."),
                "ar": ("لا أستطيع تعديل سعر الفائدة من هنا — يُحدَّد في الوكالة وفق ملفك. "
                       "تواصل مع مستشارك للحصول على عرض شخصي."),
                "en": ("I cannot change your interest rate from here — it is set at the branch based on your profile. "
                       "Contact your advisor to discuss a personalised offer."),
                "darija": ("Ma 9darch nbeddel t-taux dyalek men hna — kayathad f-agence 7sab profil dyalek. "
                           "Ktef m3a l-conseiller dyalek."),
            }
            return reps.get(langue, reps["fr"])

        # ── INSULTE / FRUSTRATION ────────────────────────────
        _insult_markers = [
            "sir tkhra", "tkhra", "sir men hna", "3afoul",
            "banque khayba", "had l-banque khayba", "khayba bzzaf",
            "banque nulle", "c'est injuste", "pas juste", "injuste",
            "nul ce", "nul votre", "vous servez à rien", "c nul",
        ]
        if any(k in msg_lower for k in _insult_markers):
            # Réponse courte, neutre, professionnelle — puis recentrage
            reps = {
                "darija": ("Kayn 7loul l-mochkil dyalek — n9drk n3awnek "
                           "tshuf kifach t7san dossier dyalek."),
                "fr":     ("Je suis là pour vous aider à améliorer votre dossier. "
                           "Que souhaitez-vous explorer ?"),
                "en":     ("I'm here to help you improve your application. "
                           "What would you like to explore?"),
                "ar":     ("أنا هنا لمساعدتك في تحسين ملفك. "
                           "ما الذي تريد استعراضه؟"),
            }
            return reps.get(langue, reps["fr"])

        # ── TAUX DIRECTEUR BAM ────────────────────────────
        _bam_rate_markers = [
            "taux directeur", "taux bam", "bank al-maghrib taux",
            "taux de bank", "banque centrale taux", "taux d'intérêt banque centrale",
            "taux central", "política monetaria",
        ]
        if any(k in msg_lower for k in _bam_rate_markers):
            reps = {
                "darija": ("N-taux directeur dyal Bank Al-Maghrib ma 3andi bih ma3lumat "
                           "f-real time — hadi ma3lumat kharijiya. "
                           "T9dar t7otha f site rasmi dyal BAM wla f-telfaz l-iqtisadi."),
                "fr":     ("Je n'ai pas accès aux données en temps réel de Bank Al-Maghrib. "
                           "Pour le taux directeur actuel, consultez le site officiel de BAM "
                           "ou les médias financiers."),
                "en":     ("I don't have real-time access to Bank Al-Maghrib data. "
                           "For the current policy rate, please check BAM's official website."),
                "ar":     ("ليس لدي وصول للبيانات الآنية لبنك المغرب. "
                           "للاطلاع على سعر الفائدة الحالي، راجع الموقع الرسمي لبنك المغرب."),
            }
            return reps.get(langue, reps["fr"])

        # ── ATTENTE / RECANDIDATURE ──────────────────────────
        # Délais réels selon le motif du refus (source: recours_contestation_abb.md)
        _wait_reapply = [
            "tsniti", "tsnit", "ila tsbert", "ila 9bert", "ila khlit",
            "attendre", "si j'attends", "ila tsbar",
            "n3awd n9dem", "n3awwd", "re-appliquer", "recandidater",
            "reapply", "re-soumettre", "resoumettre", "n3awd nsift",
            "ila tsniti", "quand soumettre", "wach n3awd", "متى أعيد",
            "nouvelle demande", "re-deposer", "redéposer",
            "renouveler demande", "refaire demande",
        ]
        if any(k in msg_lower for k in _wait_reapply):
            raisons = cli.get("_raisons", [])
            # Construire la réponse selon la vraie raison du refus
            conseils = []
            if any("R1b" in r for r in raisons):
                conseils.append({
                    "fr":     "votre âge en fin de crédit — réduisez la durée du prêt (pas d'attente qui aide)",
                    "darija": "l-3omr f nihayt l-qard — t9les l-mudda, tsniti ma kay3awnek walu",
                    "en":     "age at credit end — shorten the loan duration (waiting won't help)",
                    "ar":     "العمر في نهاية القرض — قصّر مدة القرض (الانتظار لا يفيد هنا)",
                }.get(langue, ""))
            if any("R2" in r for r in raisons):
                conseils.append({
                    "fr":     "le taux d'endettement — dès que vos revenus augmentent ou vos charges baissent",
                    "darija": "nssba d-dyun — mn b3d ma dakhl dyalek yzid wla l-charges dt9ellw",
                    "en":     "debt ratio — once your income rises or debts decrease",
                    "ar":     "نسبة المديونية — بمجرد ارتفاع دخلك أو تقليص ديونك",
                }.get(langue, ""))
            if any("R5" in r for r in raisons):
                conseils.append({
                    "fr":     "l'ancienneté emploi — après 12 mois dans votre poste actuel",
                    "darija": "l-9adimiya — mn b3d 12 chhour f poste dyalek l-7ali",
                    "en":     "employment seniority — after 12 months in your current position",
                    "ar":     "أقدمية العمل — بعد 12 شهراً في منصبك الحالي",
                }.get(langue, ""))

            if conseils:
                points = " / ".join(c for c in conseils if c)
                reps = {
                    "fr":     (f"Il n'existe pas de délai réglementaire fixe. "
                               f"Vous pouvez re-soumettre dès que votre situation change sur : {points}."),
                    "darija": (f"Makayench muda mahduda f-l-qanun. "
                               f"T9dar t3awwd mn b3d ma situation dyalek tbeddel f : {points}."),
                    "en":     (f"There is no fixed regulatory waiting period. "
                               f"You can re-apply as soon as your situation changes on: {points}."),
                    "ar":     (f"لا يوجد أجل تنظيمي ثابت. "
                               f"يمكنك إعادة التقديم بمجرد تغير وضعك في: {points}."),
                }
                return reps.get(langue, reps["fr"])
            else:
                reps = {
                    "fr":     ("Vous pouvez re-soumettre dès que votre situation s'améliore. "
                               "En général : **3 mois minimum** si c'est un problème de taux d'endettement, "
                               "**6 mois minimum** si c'est l'ancienneté emploi, "
                               "et **immédiatement** si des erreurs de données ont été corrigées."),
                    "darija": ("T9dar t3awd mn daba ila tbeddlat situation dyalek. "
                               "Ghaliban: 3 chhor ila kan l-mochkil f nssba d-dyun, "
                               "6 chhor ila kan f a9damiya, wla f-l-7in ila kanu ghaltat f data."),
                    "en":     ("You can re-apply as soon as your situation improves. "
                               "Typically: 3 months minimum for debt ratio issues, "
                               "6 months for employment seniority, "
                               "or immediately if data errors were corrected."),
                    "ar":     ("يمكنك إعادة التقديم بمجرد تحسّن وضعك. "
                               "عموماً: 3 أشهر على الأقل لمشاكل نسبة المديونية، "
                               "6 أشهر لأقدمية العمل، "
                               "أو فوراً إذا تم تصحيح أخطاء في البيانات."),
                }
                return reps.get(langue, reps["fr"])

        # ── ÉMOTION / FRUSTRATION ────────────────────────────────
        if intent == "emotion_frustration":
            reps = {
                "darija": ("Fahmt lik wa normal tzhar haka. "
                           "Dossier dyalek mhemm w kayn 7lul. "
                           "Golili ash bghiti n3awlk bih."),
                "fr":     ("Je comprends votre frustration, et c'est tout à fait légitime. "
                           "Votre dossier mérite une vraie attention. "
                           "Que souhaitez-vous explorer ensemble ?"),
                "en":     ("I completely understand your frustration. "
                           "Your file deserves proper attention — I'm here for that. "
                           "What would you like to explore?"),
                "ar":     ("أفهم إحساسك تماماً، وهذا طبيعي. "
                           "ملفك مهم ونحن هنا لمساعدتك. "
                           "أخبرني ماذا تريد أن نستكشف معاً."),
            }
            return reps.get(langue, reps["fr"])

        # ── INFO BANCAIRE GÉNÉRALE — laisser passer vers Groq+RAG (STEP 4) ────
        # Ne pas court-circuiter ici : le RAG a les docs produits (cartes, comptes,
        # BBM, packages) et Groq peut répondre directement depuis [Info produits ABB].
        # if intent == "info_bancaire": pass — fall through to STEP 4

        # ── DIFFÉRENCE TYPES DE CRÉDIT ────────────────────────────
        if intent == "difference_credit":
            reps = {
                "darija": ("Credit immo hwa bach tshri dar wla appartement — mudda twila w mablagh kbir. "
                           "Credit istihlaki hwa bach des projets (tomobile, travaux) — mudda q9ira. "
                           "Bghiti nsimuli wa7d menhom?"),
                "fr":     ("Le crédit immobilier finance l'achat d'un bien (maison, appartement) "
                           "sur une longue durée avec des montants élevés. "
                           "Le crédit consommation finance des projets personnels sur une durée plus courte. "
                           "Souhaitez-vous simuler l'un ou l'autre ?"),
                "en":     ("Home loans finance property purchases at higher amounts over longer terms. "
                           "Consumer credit finances personal projects over shorter terms. "
                           "Would you like to simulate either?"),
                "ar":     ("القرض العقاري يموّل شراء عقار بمبالغ كبيرة على مدة طويلة. "
                           "القرض الاستهلاكي يموّل مشاريع شخصية (سيارة، أشغال) بمدة أقصر. "
                           "هل تريد محاكاة أحدهما؟"),
            }
            return reps.get(langue, reps["fr"])

        # ── CONTESTATION / RECOURS (procédure réelle en 3 étapes) ────────
        _contestation_triggers = [
            "contester", "contestation", "recours", "faire appel",
            "délai contestation", "comment contester", "contester la decision",
            "formulaire reclamation", "reclamation credit",
            "droit contestation", "mediateur", "médiation bam",
            "30 jours", "droits refus", "contester refus",
            "bkam.ma", "reclamations@albaridbank", "loi 09-08",
            "w9t lcontesti", "wach nqder ncontesti",
            "كيف أطعن", "حق الطعن", "مدة الطعن",
        ]
        # Aussi détecter "j'ai déposé... il y a X jours, rien" même si pas dans _contestation_triggers
        _overdue_contes = (
            _re.search(r'il y a (\d+) jours?', msg_lower) is not None
            and any(k in msg_lower for k in ["contest", "reclamation", "réclamation", "rien", "pas de reponse"])
        )
        if any(t in msg_lower for t in _contestation_triggers) or _overdue_contes:
            # Détecter si le délai de réponse est dépassé (ex: "il y a 20 jours, rien")
            _elapsed_match = _re.search(r'il y a (\d+) jours?', msg_lower)
            if _elapsed_match and any(k in msg_lower for k in ["rien", "pas de reponse", "toujours", "aucune"]):
                _elapsed_days = int(_elapsed_match.group(1))
                if _elapsed_days >= 10:
                    reps = {
                        "fr": (f"Vous avez déposé votre contestation il y a **{_elapsed_days} jours** — "
                               f"le délai de réponse de 10 jours ouvrés est **dépassé**. "
                               f"Passez à l'étape suivante maintenant : envoyez un email à **reclamations@albaridbank.ma** "
                               f"en indiquant la date de dépôt et votre numéro de dossier. "
                               f"Si pas de réponse sous 15 jours ouvrés supplémentaires, saisissez le Médiateur sur **bkam.ma** (gratuit)."),
                        "ar": (f"تقدمت بطعنك منذ **{_elapsed_days} يوماً** — "
                               f"مهلة الرد (10 أيام عمل) قد **انقضت**. "
                               f"انتقل للخطوة التالية: أرسل بريداً إلكترونياً إلى **reclamations@albaridbank.ma** "
                               f"مع تاريخ الإيداع ورقم الملف. "
                               f"إذا لم يرد خلال 15 يوم عمل، تواصل مع الوسيط على **bkam.ma** (مجاني)."),
                        "en": (f"You filed your contestation **{_elapsed_days} days ago** — "
                               f"the 10 business day response deadline has **passed**. "
                               f"Move to the next step now: email **reclamations@albaridbank.ma** "
                               f"with your filing date and file number. "
                               f"If no reply within 15 more business days, contact the Ombudsman at **bkam.ma** (free)."),
                        "darija": (f"3andek **{_elapsed_days} yawm** men b3d ma 3titiw l-contestation — "
                                   f"had 10 jours dial l-jawab w **fatou**. "
                                   f"Dir l-khattwa jaya daba: kteb 3la **reclamations@albaridbank.ma** "
                                   f"m3a tarikh l-idad w raqm dossier. "
                                   f"Ila ma jawbouche f 15 jours okhra, mchi l médiateur f **bkam.ma** (blach)."),
                    }
                    return reps.get(langue, reps["fr"])

            reps = {
                "fr": (
                    "Vous avez **30 jours** à partir de la date de la décision pour contester. "
                    "Étape 1 : réclamation écrite à votre agence ABB (réponse en 10 jours ouvrés). "
                    "Étape 2 si insatisfait : courrier à reclamations@albaridbank.ma (réponse en 15 jours ouvrés). "
                    "Étape 3 : Médiateur Bank Al-Maghrib — gratuit — sur bkam.ma."
                ),
                "darija": (
                    "3andek **30 jour** mn l-qarar bach tcontesti. "
                    "L-étape 1: dir réclamation f agence ABB (jawab f 10 jours). "
                    "Ila ma 3jbakch: kteb l reclamations@albaridbank.ma. "
                    "Wa9la menhom: médiateur Bank Al-Maghrib — blach — 3la bkam.ma."
                ),
                "ar": (
                    "لديك **30 يوماً** من تاريخ القرار لتقديم طعن. "
                    "الخطوة 1: شكوى كتابية لدى وكالة البريد بنك (رد خلال 10 أيام). "
                    "إذا لم تُحَل: راسل reclamations@albaridbank.ma (رد خلال 15 يوماً). "
                    "الخطوة 3: الوسيط البنكي لدى بنك المغرب — مجاني — على bkam.ma."
                ),
                "en": (
                    "You have **30 days** from the decision date to contest. "
                    "Step 1: written complaint to your ABB branch (10 business days). "
                    "Step 2 if unsatisfied: write to reclamations@albaridbank.ma (15 days). "
                    "Step 3: Bank Al-Maghrib Ombudsman — free — on bkam.ma."
                ),
            }
            return reps.get(langue, reps["fr"])

        # ── TAUX D'INTÉRÊT / TEG ───────────────────────────────────────
        _taux_interet_triggers = [
            "taux d'intérêt", "taux d interet", "taux annuel", "teg", "taeg",
            "taux effectif global", "combien le taux", "taux de credit",
            "interest rate", "taux immobilier", "taux conso",
            "nssba d lfa2ida", "taux men3and",
        ]
        if any(t in msg_lower for t in _taux_interet_triggers):
            reps = {
                "fr": (
                    "Les taux d'intérêt varient selon le profil et le type de crédit. "
                    "Pour Al Barid Bank, le TEG des crédits immobiliers se situe généralement entre **5% et 7%** et les crédits consommation entre **7% et 12%** — "
                    "le taux exact vous est communiqué lors de l'offre finale en agence. "
                    "Souhaitez-vous prendre rendez-vous pour obtenir votre offre personnalisée ?"
                ),
                "darija": (
                    "T-taux dyal credit kaykhtalef 7sab profil dyalek w naw3 l-qard. "
                    "F l-3omum, crédit immo: 5% la 7%. Crédit conso: 7% la 12%. "
                    "T-taux rasmi katjibek l-agence f loffre dyalk. Bghiti n7jez rdv?"
                ),
                "ar": (
                    "تتراوح أسعار الفائدة حسب نوع القرض والملف: عقاري بين 5% و7%، استهلاكي بين 7% و12%. "
                    "يُحدَّد السعر الدقيق في عرض القرض الرسمي الذي تتسلمه من الوكالة. "
                    "هل تريد حجز موعد للحصول على عرضك الشخصي؟"
                ),
                "en": (
                    "Interest rates vary by profile and credit type. "
                    "At Al Barid Bank, home loan TEG is typically 5%–7% and consumer credit 7%–12%. "
                    "The exact rate is in your final offer from the branch. "
                    "Would you like to schedule an appointment for your personalised offer?"
                ),
            }
            return reps.get(langue, reps["fr"])

        # ── REMBOURSEMENT ANTICIPÉ ──────────────────────────────────────
        _remb_anticipe_triggers = [
            "rembourser en avance", "remboursement anticipé", "remboursement anticipe",
            "payer par avance", "solder mon crédit", "solder le credit",
            "pénalité remboursement", "penalite anticipee", "remboursement avant terme",
            "early repayment", "pay off early",
            "9da l-qard bakor", "9da bakor", "khlass bakor",
        ]
        if any(t in msg_lower for t in _remb_anticipe_triggers):
            reps = {
                "fr": (
                    "Vous pouvez rembourser par anticipation à tout moment. "
                    "Une pénalité peut s'appliquer : généralement **1% à 3% du capital restant** selon le contrat. "
                    "Après remboursement total, votre taux d'endettement chute — "
                    "ce qui améliore fortement votre profil pour un futur crédit. "
                    "Votre agence peut vous communiquer le montant exact de la pénalité."
                ),
                "darija": (
                    "Momkin t9di l-qard bakor — 3andek l-7a9 f had chi. "
                    "Kayn chwiya dyal penalité: ghir 1% l 3% men l-capital li baghi. "
                    "B3d ma t9di, nssba d-dyun dyalek ghadi tnzel — mzyan bzaf l dossier jdid."
                ),
                "ar": (
                    "يمكنك السداد المسبق في أي وقت. "
                    "قد تُطبَّق عليك غرامة تتراوح بين 1% و3% من رأس المال المتبقي. "
                    "بعد السداد الكامل، ستنخفض نسبة مديونيتك — مما يحسّن ملفك للقروض المستقبلية. "
                    "تواصل مع وكالتك للحصول على المبلغ الدقيق للغرامة."
                ),
                "en": (
                    "You can make an early repayment at any time. "
                    "A penalty of 1%–3% of the remaining capital may apply depending on your contract. "
                    "After full repayment, your debt ratio drops — greatly improving your profile for future credit. "
                    "Your branch can give you the exact penalty amount."
                ),
            }
            return reps.get(langue, reps["fr"])

        # ── DÉBLOCAGE FONDS / PROCHAINES ÉTAPES APRÈS ACCORD ──────────
        _deblocage_triggers = [
            "quand déblocage", "déblocage fonds", "quand virement", "quand argent",
            "prochaine étape", "étape suivante", "après accord", "après validation",
            "délai virement", "quand est-ce que", "dans combien de temps",
            "délai déblocage", "délai de déblocage", "combien de jours",
            "wach wsal l-flus", "imta ghadi twsal", "wach kamelna",
            "quand vont être débloqués", "vont être débloqués", "quand vont etre debloques",
            "mes fonds", "débloquer mes fonds", "debloquer mes fonds",
            "متى ستُحرَّر", "متى يتم الصرف",
            # Chip ACCORD : signature contrat
            "quand puis-je signer", "signer le contrat", "signature du contrat",
            "rendez-vous signature", "rdv signature", "finaliser mon dossier",
            "متى يمكنني التوقيع", "imta n9der n9be3",
        ]
        if any(t in msg_lower for t in _deblocage_triggers):
            if dec == "ACCORD":
                reps = {
                    "fr": (
                        "Votre demande a été acceptée — félicitations ! "
                        "Dès réception et validation des documents requis, vous pourrez finaliser votre dossier.\n\n"
                        "**Prochaines étapes :**\n"
                        "**1.** Déposez vos documents à l'agence (CIN + pièces justificatives)\n"
                        "**2.** Signature du contrat en agence après validation\n"
                        "**3.** Virement sous **3 à 7 jours ouvrés** après la signature\n\n"
                        "Pour fixer un rendez-vous, veuillez nous communiquer votre numéro de téléphone "
                        "afin qu'un conseiller vous contacte. "
                        "Vous pouvez également vous rendre directement dans une agence Al Barid Bank."
                    ),
                    "darija": (
                        "Mabrouk, dossier dyalek maqbul! "
                        "Mn b3d ma t9dem l-wra9 w yit9ablaw, tqder tkmel dossier dyalek.\n\n"
                        "1. Jib l-wra9 l-agence (CIN + wra9 okhra)\n"
                        "2. Wqa3 l-3aqd f agence b3d l-9bul\n"
                        "3. Virement kaywsal f 3 l 7 jours b3d l-wqi3\n\n"
                        "3tini raqm t-tilifun dyalek bach l-conseiller yttisal bik l-rdv. "
                        "Wla mshi ghir l-ay agence d-Al Barid Bank."
                    ),
                    "ar": (
                        "تم قبول طلبك — مبروك! "
                        "بعد استلام وثائقك والتحقق منها، يمكنك إتمام ملفك.\n\n"
                        "**الخطوات التالية:**\n"
                        "1. قدّم وثائقك في الوكالة (بطاقة التعريف + وثائق أخرى)\n"
                        "2. توقيع العقد في الوكالة بعد التحقق\n"
                        "3. التحويل خلال 3 إلى 7 أيام عمل بعد التوقيع\n\n"
                        "يُرجى إعطاؤنا رقم هاتفك حتى يتواصل معك مستشار لتحديد موعد، "
                        "أو يمكنك التوجه مباشرة إلى أي وكالة بريد بنك."
                    ),
                    "en": (
                        "Your application has been approved — congratulations! "
                        "Once your documents are received and validated, you can finalize your file.\n\n"
                        "**Next steps:**\n"
                        "1. Submit your documents at the branch (ID + supporting docs)\n"
                        "2. Sign the contract at the branch after validation\n"
                        "3. Funds transferred within **3–7 business days** after signing\n\n"
                        "Please provide your phone number so an advisor can contact you to schedule an appointment. "
                        "You can also go directly to any Al Barid Bank branch."
                    ),
                }
            else:
                reps = {
                    "fr": ("Votre dossier est encore en cours d'examen. "
                           "Une fois approuvé, le virement est effectué sous 3 à 7 jours ouvrés après signature. "
                           "Voulez-vous qu'on explore comment améliorer votre dossier ?"),
                    "darija": ("Dossier dyalek mazal 9ayd l-mra9aba. "
                               "Mn b3d l-9bul, virement kayji f 3 l 7 jours. "
                               "Bghiti nshuf kifach n7sno?"),
                    "ar": ("ملفك لا يزال قيد المراجعة. "
                           "بعد القبول، يتم التحويل خلال 3 إلى 7 أيام. "
                           "هل تريد استكشاف كيفية تحسين ملفك؟"),
                    "en": ("Your file is still under review. "
                           "Once approved, funds are transferred within 3–7 business days. "
                           "Would you like to explore how to improve your application?"),
                }
            return reps.get(langue, reps["fr"])

        # ── REVENU NON RENSEIGNÉ — demander au client ──────────────────
        _revenu_manquant_triggers = [
            "combien je peux", "montant maximum", "ch7al nqder",
            "quelle mensualité", "simulation", "simuler",
        ]
        _revenu_val = float(cli.get("revenu_mensuel_MAD", 0))
        if _revenu_val == 0 and any(t in msg_lower for t in _revenu_manquant_triggers):
            reps = {
                "fr": ("Pour calculer votre capacité d'emprunt, j'ai besoin de votre revenu mensuel net. "
                       "Quel est votre salaire mensuel net (en MAD) ?"),
                "darija": ("Bach n7esbo lik, 3tini dakhl dyalek f-shhar (MAD). "
                           "Ch7al kayji mu3ash dyalek kull shhar?"),
                "ar": ("لحساب قدرتك الاقتراضية، أحتاج دخلك الشهري الصافي. "
                       "كم يبلغ راتبك الشهري الصافي بالدرهم؟"),
                "en": ("To calculate your borrowing capacity, I need your monthly net income. "
                       "What is your monthly net salary (in MAD)?"),
            }
            return reps.get(langue, reps["fr"])

        # ── TYPES DE COMPTES — handler direct (hors LLM) ──────────────
        _comptes_triggers = [
            "type de compte", "types de comptes", "quels comptes", "quel compte",
            "comptes proposez", "comptes propose", "comptes offrez",
            "compte disponible", "comptes disponibles",
            "offre de compte", "offres de compte",
        ]
        if any(t in msg_lower for t in _comptes_triggers):
            reps = {
                "fr": (
                    "Al Barid Bank propose **6 types de comptes** :\n\n"
                    "**1. Compte Chèque (Courant)**\n"
                    "→ Gestion quotidienne, carte Visa incluse, retraits GAB, virements\n"
                    "→ Frais : 45,10 MAD TTC/trimestre\n\n"
                    "**2. Compte Épargne Tawfir (CEN)**\n"
                    "→ Placement sécurisé, taux 2,75% net/an, tenue de compte gratuite\n"
                    "→ Retrait possible à tout moment en agence\n\n"
                    "**3. Package Assassi**\n"
                    "→ Compte + carte Visa Classic + BBM + SMS Banking, frais groupés\n\n"
                    "**4. Package Laky**\n"
                    "→ Offre premium — services étendus, plafonds élevés, avantages Visa Gold\n\n"
                    "**5. Package Rawabit**\n"
                    "→ Dédié MRE — gestion depuis l'étranger, transferts facilités\n\n"
                    "**6. Convention Ezy Jeunes**\n"
                    "→ 18-30 ans — carte Minhaty, frais réduits, offres boursiers\n\n"
                    "Ouverture en agence (immédiate avec CIN) ou 100% mobile via BBM.\n"
                    "Quel profil vous correspond ? Je vous guide vers l'offre adaptée."
                ),
                "ar": (
                    "بريد بنك يقدم **6 أنواع من الحسابات** :\n\n"
                    "**1. حساب الشيكات (الجاري)** — العمليات اليومية، بطاقة Visa مضمنة، رسوم 45,10 درهم/ربع سنة\n"
                    "**2. حساب التوفير (CEN/Tawfir)** — توفير آمن، معدل 2,75% صافي، مجاني\n"
                    "**3. باقة Assassi** — حساب + بطاقة + BBM + SMS\n"
                    "**4. باقة Laky** — خدمات موسعة، سقوف مرتفعة\n"
                    "**5. باقة Rawabit** — مخصصة للمغاربة المقيمين بالخارج\n"
                    "**6. اتفاقية الشباب Ezy** — 18-30 سنة، بطاقة Minhaty\n\n"
                    "الفتح في الوكالة (فوري بالبطاقة الوطنية) أو 100% عبر تطبيق BBM.\n"
                    "ما هو ملفك؟ سأرشدك نحو العرض المناسب."
                ),
                "darija": (
                    "Barid Bank 3andha **6 nou3 d-compte** :\n\n"
                    "**1. Compte Chèque** — opérations quotidiennes, carte Visa, 45,10 MAD/trimestre\n"
                    "**2. Tawfir (CEN)** — épargne, 2,75% net, tenue gratuite\n"
                    "**3. Pack Assassi** — compte + carte + BBM\n"
                    "**4. Pack Laky** — premium, plafonds élevés\n"
                    "**5. Pack Rawabit** — MRE, transferts faciles\n"
                    "**6. Ezy Jeunes** — 18-30 ans, carte Minhaty\n\n"
                    "Fth f agence (daba m3a CIN) wla 100% mobile 3la BBM.\n"
                    "Ash profil dyalek? Nrshdk l-offre mnasbak."
                ),
                "en": (
                    "Al Barid Bank offers **6 types of accounts** :\n\n"
                    "**1. Current Account (Compte Chèque)** — daily operations, Visa card included, 45.10 MAD/quarter\n"
                    "**2. Savings Account Tawfir (CEN)** — secure savings, 2.75% net rate, free maintenance\n"
                    "**3. Assassi Package** — account + Visa card + BBM app + SMS Banking\n"
                    "**4. Laky Package** — premium offer, extended services\n"
                    "**5. Rawabit Package** — dedicated to MRE (Moroccans abroad)\n"
                    "**6. Ezy Youth Convention** — 18-30 years, Minhaty card\n\n"
                    "Open in-branch (immediate with ID) or 100% mobile via BBM app.\n"
                    "Which profile matches you? I'll guide you to the right offer."
                ),
            }
            return reps.get(langue, reps["fr"])

        # ── TYPES DE CARTES — handler direct (hors LLM) ───────────────
        _cartes_triggers = [
            "type de carte", "types de cartes", "quelles cartes", "quelle carte",
            "cartes proposez", "cartes propose", "cartes offrez",
            "carte disponible", "cartes disponibles",
            "offre de carte", "offres de carte",
            "carte bancaire proposez", "carte bancaire abb",
            # variantes supplémentaires (anti-hallucination)
            "carte free", "carte gratuit", "carte gratuite", "carte sans frais",
            "carte gratis", "carte offerte",
            "toute les carte", "toutes les carte", "toutes vos cartes", "vos cartes",
            "liste des carte", "liste de carte",
            "carte que vous proposez", "cartes que vous proposez",
            "carte que vs proposez", "carte que vous offrez",
            "les cartes proposees", "les cartes proposées",
            "les cartes abb", "les cartes al barid",
            "carte guiche", "carte guichet",
        ]
        if any(t in msg_lower for t in _cartes_triggers):
            reps = {
                "fr": (
                    "Al Barid Bank propose **7 types de cartes** :\n\n"
                    "**1. Visa Classic**\n"
                    "→ Retraits GAB + paiements nationaux/internationaux + e-commerce\n"
                    "→ Frais annuels : ~90 MAD TTC\n\n"
                    "**2. Visa Gold**\n"
                    "→ Plafonds élevés, assistance voyage, accès salons aéroport\n"
                    "→ Frais annuels : ~200 MAD TTC\n\n"
                    "**3. Visa Infinite**\n"
                    "→ Top de gamme — conciergerie, assurances voyages premium\n\n"
                    "**4. Carte Prépayée**\n"
                    "→ Rechargeable, contrôle budget, idéale pour l'e-commerce\n"
                    "→ Pas de compte courant requis\n\n"
                    "**5. E-Carte Klik Visa** (virtuelle)\n"
                    "→ Numéro unique pour chaque achat internet — sécurité maximale\n\n"
                    "**6. Carte Minhaty**\n"
                    "→ Dédiée étudiants boursiers, rechargée par l'État directement\n\n"
                    "**7. Carte Bali Hani**\n"
                    "→ Transfert familial, recharge à distance depuis l'étranger\n\n"
                    "Toutes compatibles BBM et paiement sans contact. "
                    "Quelle utilisation prévoyez-vous ? Je vous recommande la carte adaptée."
                ),
                "ar": (
                    "بريد بنك يقدم **7 أنواع من البطاقات** :\n\n"
                    "**1. Visa Classic** — سحب + دفع وطني/دولي، رسوم ~90 درهم/سنة\n"
                    "**2. Visa Gold** — سقوف مرتفعة، تأمين سفر، ~200 درهم/سنة\n"
                    "**3. Visa Infinite** — أرقى خدمات، كونسيرج، تأمينات شاملة\n"
                    "**4. البطاقة المدفوعة مسبقاً** — قابلة للشحن، بدون حساب جاري\n"
                    "**5. E-Carte Klik Visa** — رقم افتراضي لكل عملية شراء إلكتروني\n"
                    "**6. بطاقة Minhaty** — خاصة بالطلبة الحاملين للمنحة\n"
                    "**7. بطاقة Bali Hani** — تحويل عائلي، شحن عن بُعد\n\n"
                    "جميعها متوافقة مع تطبيق BBM والدفع بدون تلامس.\n"
                    "ما هو استخدامك المتوقع؟ سأرشدك نحو البطاقة المناسبة."
                ),
                "darija": (
                    "Barid Bank 3andha **7 nou3 d-carte** :\n\n"
                    "**1. Visa Classic** — retrait + paiement, ~90 MAD/an\n"
                    "**2. Visa Gold** — plafonds 3alyin, ~200 MAD/an\n"
                    "**3. Visa Infinite** — top gamme, conciergerie, assurances\n"
                    "**4. Carte Prépayée** — tchargi w khdm biha, bla compte\n"
                    "**5. E-Carte Klik** — virtuelle l internet, kull mra raqm jdid\n"
                    "**6. Minhaty** — l-talab l-7amlin l-minha\n"
                    "**7. Bali Hani** — transfert familial, tchargi mn l-kharij\n\n"
                    "Kollhom compatible BBM + paiement sans contact.\n"
                    "Ash kadir bha? Nrshdk l-carte mnasbak."
                ),
                "en": (
                    "Al Barid Bank offers **7 types of cards** :\n\n"
                    "**1. Visa Classic** — ATM withdrawals + national/international payments, ~90 MAD/year\n"
                    "**2. Visa Gold** — higher limits, travel insurance, ~200 MAD/year\n"
                    "**3. Visa Infinite** — top tier — concierge, comprehensive travel insurance\n"
                    "**4. Prepaid Card** — rechargeable, no current account needed\n"
                    "**5. E-Carte Klik Visa** — virtual card, unique number per internet purchase\n"
                    "**6. Minhaty Card** — for scholarship students, recharged by the State\n"
                    "**7. Bali Hani Card** — family transfer, remote top-up from abroad\n\n"
                    "All compatible with BBM app and contactless payment.\n"
                    "What's your intended use? I'll recommend the right card."
                ),
            }
            return reps.get(langue, reps["fr"])

        # ── FONCTIONNAIRE / RETRAITÉ / MRE ────────────────────────────
        _special_profile_triggers = [
            "fonctionnaire", "fonction publique", "secteur public", "posef",
            "retraite", "retraité", "pension", "retraite anticipée",
            "mre", "marocain résidant", "expatrié", "transferts mre",
            "credit fonctionnaire", "salaflik fonctionnaire",
        ]
        if any(t in msg_lower for t in _special_profile_triggers):
            reps = {
                "fr": (
                    "Al Barid Bank propose des offres spécifiques : "
                    "**POSEF** pour les fonctionnaires (domiciliation salaire obligatoire, "
                    "durée jusqu'à 84 mois), **Salaflik Retraites** pour les retraités, "
                    "et **crédit MRE** pour les Marocains résidant à l'étranger. "
                    "Lequel correspond à votre profil ? Je vous explique les conditions."
                ),
                "darija": (
                    "Kayna offres khassine: POSEF l fonctionnaires, "
                    "Salaflik l mta9a3din, w crédit MRE l maghribi f kharij. "
                    "Ash profil dyalek? Nshrehlek l-shorot."
                ),
                "ar": (
                    "يقدم البريد بنك عروضاً خاصة: POSEF للموظفين، "
                    "صلفلك للمتقاعدين، وقروض MRE للمغاربة المقيمين بالخارج. "
                    "ما هو ملفك؟ سأشرح لك الشروط."
                ),
                "en": (
                    "Al Barid Bank offers specific products: "
                    "POSEF for civil servants, Salaflik for retirees, "
                    "and MRE loans for Moroccans abroad. "
                    "Which matches your profile? I'll explain the conditions."
                ),
            }
            return reps.get(langue, reps["fr"])

        # ══════════════════════════════════════════════════════
        # RDV — WORKFLOW 6 ÉTAPES
        # ══════════════════════════════════════════════════════

        # RULE 0/6: Interrompre le flow RDV si l'utilisateur pose une question hors-sujet.
        # "general" est retiré de _rdv_intents pour qu'une question non reconnue
        # réinitialise le flow au lieu de le laisser continuer à tort.
        _rdv_question_interrupt = [
            "veut dire", "c'est quoi", "que signifie", "ca veut",
            "b+", "b-", " bb ", "taux d'endettement", "taux endettement",
            "note abb", "pourquoi ma note", "combien puis", "shhal",
        ]
        _rdv_pre_interrupt_step = 0
        if st.session_state.get("_rdv_step", 0) > 0 and any(
            p in msg_lower for p in _rdv_question_interrupt
        ):
            _rdv_pre_interrupt_step = st.session_state.get("_rdv_step", 0)
            st.session_state["_rdv_step"] = 0
            st.session_state["_rdv_interrupted_step"] = _rdv_pre_interrupt_step

        rdv_step = st.session_state.get("_rdv_step", 0)

        # Reset si l'utilisateur change de sujet (sans "general" — une question
        # non identifiée doit interrompre le flow, pas le laisser avancer)
        _rdv_intents = {"rdv", "agence", "confirmation",
                        "note_abb", "etat_dossier", "montant_max"}
        if intent not in _rdv_intents and rdv_step > 0:
            st.session_state["_rdv_step"] = 0
            rdv_step = 0

        # ÉTAPE 1 — Demander ville / quartier (ou proposer directement si ville déjà donnée)
        # Détecter RDV par intent OU par mots-clés (intent peut être "general" pour "quand puis-je venir")
        _rdv_kw_in_msg = any(k in msg_lower for k in [
            "venir", "rendez-vous", "rdv", "quand puis-je", "quand puis je",
            "prendre rendez", "prendre rdv", "planifier", "3ndi maw3id",
        ])
        _ag_from_msg_early = analyse.get("agence")
        _ag_is_real_early  = (
            _ag_from_msg_early
            and _ag_from_msg_early.get("nom") != "Centre de Contact Al Barid Bank"
            and _ag_from_msg_early.get("adresse")
        )
        _rdv_intent_match = (
            intent in ("rdv", "agence")
            or (intent == "delai" and _rdv_kw_in_msg)
            or (intent == "general" and _rdv_kw_in_msg and (_ag_is_real_early or "agence" in msg_lower or "venir" in msg_lower))
        )
        if _rdv_intent_match and rdv_step == 0:
            # Ville déjà dans le message ?
            _ag_from_msg = _ag_from_msg_early
            _ag_is_real  = _ag_is_real_early
            if _ag_is_real:
                # Ville détectée → aller directement à l'étape 2 (propose agence)
                st.session_state["_rdv_step"]      = 2
                st.session_state["_rdv_agence"]    = _ag_from_msg
                st.session_state["_rdv_agence_idx"] = (
                    AGENCES.index(_ag_from_msg) if _ag_from_msg in AGENCES else 0
                )
                adr = _ag_from_msg["adresse"]
                con = _ag_from_msg.get("conseiller", "un conseiller Al Barid Bank")
                hor = _ag_from_msg.get("horaires", "Lun–Ven 08h30–16h30")
                reps = {
                    "darija": (f"L-agence 9ribak f had l-madina hiya **{_ag_from_msg['nom']}** — {adr}.\n"
                               f"L-conseiller: {con}.\nKhdimna: {hor}.\n"
                               "Wach had l-agence ok, wla bghiti 9riba men dak?"),
                    "ar":     (f"أقرب فرع لك في هذه المدينة هو **{_ag_from_msg['nom']}** — {adr}.\n"
                               f"مستشارك: {con}.\nأوقات العمل: {hor}.\n"
                               "هل هذا الفرع مناسب لك؟"),
                    "fr":     (f"L'agence Al Barid Bank la plus proche : **{_ag_from_msg['nom']}** — {adr}.\n"
                               f"Votre conseiller : {con}.\nHoraires : {hor}.\n"
                               "Cette agence vous convient, ou vous en souhaitez une autre ?"),
                    "en":     (f"Your nearest branch: **{_ag_from_msg['nom']}** — {adr}.\n"
                               f"Advisor: {con}.\nHours: {hor}.\n"
                               "Does this work for you, or would you prefer another branch?"),
                }
                return reps.get(langue, reps["fr"])
            else:
                # Pas de ville détectée → demander
                st.session_state["_rdv_step"] = 1
                reps = {
                    "darija": "Waxha! Fqani f-ach mdina wla 7ay nta sakin bach nl9aw l-agence 9riba lik?",
                    "ar":     "بالتأكيد! في أي مدينة أو حي تقيم لأقترح عليك أقرب فرع؟",
                    "fr":     "Bien sûr ! Dans quelle ville et quel quartier êtes-vous situé(e) ?",
                    "en":     "Of course! Which city and neighbourhood are you in?",
                }
                return reps.get(langue, reps["fr"])

        # ÉTAPE 2 — Quartier reçu → proposer agence
        if rdv_step == 1:
            # Détecter l'agence selon les mots du message courant uniquement
            agence_choisie = None
            for ag in AGENCES:
                if ag["quartier"] in msg_lower:
                    agence_choisie = ag
                    break
            if not agence_choisie:
                # Détection ville si quartier non reconnu
                if any(k in msg_lower for k in ["rabat", "hay riad", "agdal", "souissi", "yaacoub mansour"]):
                    agence_choisie = next(a for a in AGENCES if a["quartier"] == "agdal")
                elif any(k in msg_lower for k in ["marrakech", "gueliz", "hivernage"]):
                    agence_choisie = AGENCES[-1]  # Agence Marrakech si disponible
                elif any(k in msg_lower for k in ["casa", "casablanca", "dar bida"]):
                    agence_choisie = AGENCES[0]
                else:
                    agence_choisie = agence  # fallback par défaut
            st.session_state["_rdv_step"]   = 2
            st.session_state["_rdv_agence"] = agence_choisie
            st.session_state["_rdv_agence_idx"] = AGENCES.index(agence_choisie) if agence_choisie in AGENCES else 0
            adr = agence_choisie["adresse"]
            con = agence_choisie["conseiller"]
            hor = agence_choisie.get("horaires", "Lun–Ven 08h30–16h30")
            reps = {
                "darija": (f"L-agence 9ribak hiya **{agence_choisie['nom']}** — {adr}.\n"
                           f"L-conseiller dyalek: {con}.\n"
                           f"Khdimna: {hor}.\n"
                           f"Had l-agence wach ok, wla bghiti 9riba men dak?"),
                "ar":     (f"أقرب فرع لك هو **{agence_choisie['nom']}** — {adr}.\n"
                           f"مستشارك: {con}.\n"
                           f"أوقات العمل: {hor}.\n"
                           f"هل هذا الفرع مناسب لك أم تريد أقرب منه؟"),
                "fr":     (f"L'agence la plus proche : **{agence_choisie['nom']}** — {adr}.\n"
                           f"Votre conseiller : {con}.\n"
                           f"Horaires : {hor}.\n"
                           f"Cette agence vous convient, ou vous en souhaitez une plus proche ?"),
                "en":     (f"Nearest branch: **{agence_choisie['nom']}** — {adr}.\n"
                           f"Your advisor: {con}.\n"
                           f"Hours: {hor}.\n"
                           f"Does this work for you, or would you prefer a closer one?"),
            }
            return reps.get(langue, reps["fr"])

        # ÉTAPE 2b — "b3ida" → proposer alternative
        if rdv_step == 2:
            _b3ida = ["b3ida", "ba3id", "bi3da", "loin", "trop loin",
                      "b3id", "agence okhra", "agence tanya", "too far"]
            if any(k in msg_lower for k in _b3ida):
                cur_idx = st.session_state.get("_rdv_agence_idx", 0)
                alt_idx = (cur_idx + 1) % len(AGENCES)
                alt_ag  = AGENCES[alt_idx]
                st.session_state["_rdv_agence"]     = alt_ag
                st.session_state["_rdv_agence_idx"] = alt_idx
                # Stay at step 2
                adr = alt_ag["adresse"]
                con = alt_ag["conseiller"]
                hor = alt_ag.get("horaires", "Lun–Ven 08h30–16h30")
                reps = {
                    "darija": (f"Wakha, hna agence okhra 9ribak: **{alt_ag['nom']}** — {adr}.\n"
                               f"L-conseiller: {con}.\n"
                               f"Khdimna: {hor}.\n"
                               f"Had l-agence wach ok?"),
                    "ar":     (f"حسناً، إليك فرع آخر أقرب: **{alt_ag['nom']}** — {adr}.\n"
                               f"مستشارك: {con}.\n"
                               f"أوقات العمل: {hor}.\n"
                               f"هل يناسبك هذا الفرع؟"),
                    "fr":     (f"Voici une autre agence : **{alt_ag['nom']}** — {adr}.\n"
                               f"Conseiller : {con}.\n"
                               f"Horaires : {hor}.\n"
                               f"Celle-ci vous convient ?"),
                    "en":     (f"Here is another branch: **{alt_ag['nom']}** — {adr}.\n"
                               f"Advisor: {con}.\n"
                               f"Hours: {hor}.\n"
                               f"Does this one work for you?"),
                }
                return reps.get(langue, reps["fr"])

            # Agence acceptée → demander le jour
            st.session_state["_rdv_step"] = 3
            reps = {
                "darija": "Mzyan! Ash l-yom li y3jbek bach n7jzlek rdv? (lethnayen, ttalata, larba3...)",
                "ar":     "ممتاز! أي يوم يناسبك للحجز؟ (الاثنين، الثلاثاء، الأربعاء...)",
                "fr":     "Parfait ! Quel jour vous conviendrait ? (Lundi, Mardi, Mercredi…)",
                "en":     "Great! Which day works for you? (Monday, Tuesday, Wednesday…)",
            }
            return reps.get(langue, reps["fr"])

        # ÉTAPE 3 — Jour reçu → 3 créneaux
        if rdv_step == 3:
            from datetime import datetime as _dt, timedelta as _td
            _JOURS_NMS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"]
            _JOUR_MAP = [
                (0, ["lundi", "monday", "الاثنين", "lethnayen"]),
                (1, ["mardi", "tuesday", "الثلاثاء", "ttlat", "tlata"]),
                (2, ["mercredi", "wednesday", "الأربعاء", "larba3", "arba3"]),
                (3, ["jeudi", "thursday", "الخميس", "lkhamis", "khamis"]),
                (4, ["vendredi", "friday", "الجمعة", "jjm3a", "jum3a"]),
            ]
            msg_l    = msg.lower()
            jour_idx = None
            for idx, noms in _JOUR_MAP:
                if any(n in msg_l for n in noms):
                    jour_idx = idx
                    break
            if jour_idx is not None:
                d = _dt.now() + _td(days=1)
                while d.weekday() != jour_idx:
                    d += _td(days=1)
                date_str = d.strftime("%d/%m")
                c0 = f"{_JOURS_NMS[jour_idx]} {date_str} à 09h00"
                c1 = f"{_JOURS_NMS[jour_idx]} {date_str} à 11h30"
                c2 = f"{_JOURS_NMS[jour_idx]} {date_str} à 14h30"
            else:
                crx = prochain_creneaux_reels(3)
                c0, c1, c2 = crx[0], crx[1], crx[2]
            st.session_state["_rdv_step"]  = 4
            st.session_state["_rdv_slots"] = (c0, c1, c2)
            reps = {
                "darija": f"L-créneaux l-mutah:\n  1️⃣ {c0}\n  2️⃣ {c1}\n  3️⃣ {c2}\nAsh l-wa9t li y3jbek?",
                "ar":     f"المواعيد المتاحة:\n  1️⃣ {c0}\n  2️⃣ {c1}\n  3️⃣ {c2}\nأيها يناسبك؟",
                "fr":     f"Créneaux disponibles :\n  1️⃣ {c0}\n  2️⃣ {c1}\n  3️⃣ {c2}\nLequel vous convient ?",
                "en":     f"Available slots:\n  1️⃣ {c0}\n  2️⃣ {c1}\n  3️⃣ {c2}\nWhich do you prefer?",
            }
            return reps.get(langue, reps["fr"])

        # ÉTAPE 4 — Créneau choisi → demander téléphone
        if rdv_step == 4:
            # Guard : nouvelle question sur agence → ne pas traiter comme créneau
            _question_markers_step4 = [
                "wach kayna", "fin kayna", "wfin kayna", "wain kayna",
                "is there", "y a-t-il", "wach fih",
            ]
            if any(k in msg_lower for k in _question_markers_step4):
                # agence déjà résolu par mgr.analyser() (avec normalisation accents)
                st.session_state["_rdv_step"]       = 2
                st.session_state["_rdv_agence"]     = agence
                st.session_state["_rdv_agence_idx"] = (
                    AGENCES.index(agence) if agence in AGENCES else 0
                )
                adr = agence["adresse"]
                con = agence["conseiller"]
                hor = agence.get("horaires", "Lun–Ven 08h30–16h30")
                reps = {
                    "darija": (f"L-agence f had l-mintaqa: **{agence['nom']}** — {adr}.\n"
                               f"L-conseiller: {con}. Khdimna: {hor}.\n"
                               f"Bghiti t7jez rdv f had l-agence?"),
                    "ar":     (f"أقرب فرع في هذه المنطقة: **{agence['nom']}** — {adr}.\n"
                               f"مستشارك: {con}. أوقات: {hor}.\n"
                               f"هل تريد حجز موعد في هذا الفرع؟"),
                    "fr":     (f"L'agence dans cette zone : **{agence['nom']}** — {adr}.\n"
                               f"Conseiller : {con}. Horaires : {hor}.\n"
                               f"Souhaitez-vous prendre rendez-vous ici ?"),
                    "en":     (f"Branch in that area: **{agence['nom']}** — {adr}.\n"
                               f"Advisor: {con}. Hours: {hor}.\n"
                               f"Would you like to book an appointment here?"),
                }
                return reps.get(langue, reps["fr"])

            slots  = st.session_state.get("_rdv_slots", ())
            chosen = msg.strip()
            # Store chosen slot — require meaningful match (length > 2) to avoid "a" matching everything
            for s in (slots or []):
                if any(len(part) > 2 and part in msg_lower for part in s.lower().split()):
                    chosen = s
                    break
            st.session_state["_rdv_creneau"] = chosen
            st.session_state["_rdv_step"]    = 5
            reps = {
                "darija": (f"Mzyan, msajjel: **{chosen}**.\n"
                           f"Kteb liya numero dyalek bash y3awd yt9bek l-conseiller bach y2akkad:"),
                "ar":     (f"ممتاز، تم تسجيل: **{chosen}**.\n"
                           f"أعطني رقم هاتفك ليتصل بك المستشار للتأكيد:"),
                "fr":     (f"Parfait, noté : **{chosen}**.\n"
                           f"Donnez-moi votre numéro pour que le conseiller vous rappelle :"),
                "en":     (f"Great, noted: **{chosen}**.\n"
                           f"Please share your phone number so the advisor can confirm:"),
            }
            return reps.get(langue, reps["fr"])

        # ÉTAPE 5 — Téléphone reçu → confirmation finale
        if rdv_step == 5:
            phone_m = _re.search(r'0[5-7]\d{8}|\d{9,10}', msg_lower.replace(" ", ""))
            phone   = phone_m.group() if phone_m else msg.strip()[:20]
            st.session_state["_rdv_phone"] = phone
            st.session_state["_rdv_step"]  = 0

            agence_rdv = st.session_state.get("_rdv_agence", agence)
            con        = agence_rdv.get("conseiller", "")
            creneau    = st.session_state.get("_rdv_creneau", "—")
            reps = {
                "darija": (f"RDV dyalek msajjal — voici les détails:\n\n"
                           f"🏦 **{agence_rdv['nom']}**\n"
                           f"📍 {agence_rdv['adresse']}\n"
                           f"🗓️ {creneau}\n"
                           f"👤 Conseiller: {con}\n"
                           f"📞 {phone}\n\n"
                           f"L-conseiller ghadi yt9bek bach y2akkad. "
                           f"Bghiti nshuf m3ak l-wra9 li khassk tjib?"),
                "ar":     (f"تم تسجيل موعدك:\n\n"
                           f"🏦 **{agence_rdv['nom']}**\n"
                           f"📍 {agence_rdv['adresse']}\n"
                           f"🗓️ {creneau}\n"
                           f"👤 المستشار: {con}\n"
                           f"📞 {phone}\n\n"
                           f"سيتصل بك المستشار للتأكيد."),
                "fr":     (f"Rendez-vous confirmé :\n\n"
                           f"🏦 **{agence_rdv['nom']}**\n"
                           f"📍 {agence_rdv['adresse']}\n"
                           f"🗓️ {creneau}\n"
                           f"👤 Conseiller : {con}\n"
                           f"📞 {phone}\n\n"
                           f"Le conseiller vous contactera pour confirmation. "
                           f"Voulez-vous revoir les documents à apporter ?"),
                "en":     (f"Appointment confirmed:\n\n"
                           f"🏦 **{agence_rdv['nom']}**\n"
                           f"📍 {agence_rdv['adresse']}\n"
                           f"🗓️ {creneau}\n"
                           f"👤 Advisor: {con}\n"
                           f"📞 {phone}\n\n"
                           f"The advisor will contact you to confirm."),
            }
            return reps.get(langue, reps["fr"])

        # ── DOCUMENTS ────────────────────────────────────────
        if intent == "documents":
            # Guard : "ça garantit l'acceptation ?" → répondre directement, pas lister les docs
            _garantit_acceptation = any(g in msg_lower for g in [
                "garantit l'acceptation", "garantit l acceptation",
                "garantit mon acceptation", "garantit que", "garantit la",
                "garantit l'accord", "garantit l accord",
                "garantir l'acceptation", "garantira l'acceptation",
                "garantit l'approbation", "assure l'acceptation",
                "assure mon acceptation",
            ])
            if _garantit_acceptation:
                _guar_doc_reps = {
                    "fr": (
                        "Non. Déposer des documents supplémentaires **ne garantit jamais** l'acceptation d'un dossier.\n\n"
                        "Les documents permettent de **compléter et valider** votre dossier, mais la décision "
                        "reste basée sur l'évaluation globale de votre profil :\n"
                        "• Taux d'endettement (TED)\n"
                        "• Ancienneté d'emploi\n"
                        "• Historique de remboursement\n"
                        "• Revenu net mensuel\n\n"
                        "Un dossier complet augmente vos chances, mais ne crée pas de droit automatique à l'accord."
                    ),
                    "ar": (
                        "لا. تقديم وثائق إضافية **لا يضمن أبداً** قبول الملف.\n\n"
                        "الوثائق تُكمّل ملفك وتثبت معلوماتك، لكن القرار يبقى مبنياً على التقييم الشامل:\n"
                        "• نسبة التحملات (TED)\n"
                        "• الأقدمية في العمل\n"
                        "• سجل السداد\n"
                        "• صافي الدخل الشهري\n\n"
                        "ملف متكامل يزيد من فرصك، لكنه لا يُنشئ حقاً تلقائياً في الموافقة."
                    ),
                    "en": (
                        "No. Submitting additional documents **never guarantees** file approval.\n\n"
                        "Documents complete and validate your file, but the decision is based on a full profile evaluation:\n"
                        "• Debt ratio (TED)\n"
                        "• Employment seniority\n"
                        "• Repayment history\n"
                        "• Net monthly income\n\n"
                        "A complete file improves your chances, but does not create an automatic right to approval."
                    ),
                    "darija": (
                        "La. Tqadim wthaeq ziyadiya **ma-kaydman-sh** qabul dossier dyalek.\n\n"
                        "L-wthaeq kaykmlu dossier dyalek, walakin l-qarar kayb9a mabni 3la taqyim kamil:\n"
                        "• TED (nssba d-l-7mol)\n"
                        "• L-qadamiya f-khdma\n"
                        "• Tarikh d-tasrif\n"
                        "• Dakhel shri safi\n\n"
                        "Dossier mkammel kayzid mn 7zouz dyalek, walakin ma-kaydir-sh 7aqq automatique."
                    ),
                }
                return _guar_doc_reps.get(langue, _guar_doc_reps["fr"])
            docs_tous = docs.get("tous", [])
            if not docs_tous:
                docs_tous = ["CIN", "3 bulletins de salaire",
                             "Relevés bancaires (3 mois)", "Justificatif de domicile"]
            liste = docs_tous[:6]
            reps = {
                "darija": ("L-wra9 li khassak tjib:\n"
                           + "\n".join(f"  - {d}" for d in liste)
                           + "\n\nKhasso tjibhom kollhom l-agence. Bghiti ndir lik rdv?"),
                "ar":     ("الوثائق المطلوبة:\n"
                           + "\n".join(f"  - {d}" for d in liste)
                           + "\n\nيجب إحضارها إلى الفرع. هل تريد حجز موعد؟"),
                "fr":     ("Documents à apporter à l'agence :\n"
                           + "\n".join(f"  - {d}" for d in liste)
                           + "\n\nVoulez-vous prendre rendez-vous ?"),
                "en":     ("Documents to bring to the branch:\n"
                           + "\n".join(f"  - {d}" for d in liste)
                           + "\n\nWould you like to schedule an appointment?"),
            }
            return reps.get(langue, reps["fr"])

        # ── ESCALADE ─────────────────────────────────────────
        if analyse.get("escalade"):
            tel = agence.get("tel", "080 200 32 32")
            _did_esc = st.session_state.get("dossier_id", "—")
            try:
                router = engines.get("router")
                if router and hasattr(router, "notifier_conseiller"):
                    router.notifier_conseiller(
                        dossier_id  = _did_esc,
                        client_data = cli,
                        decision    = dec,
                        historique  = hist[-6:],
                    )
            except Exception:
                pass
            reps = {
                "darija": (
                    f"Mfhum. Ghadi nwssel dossier dyalek m3a résumé d-l-7war dyalna "
                    f"l-{agence['conseiller']} f-{agence['nom']}.\n\n"
                    f"**Réf. transmise** : {_did_esc}\n"
                    f"**Délai de rappel** : sous 24h ouvrées\n"
                    f"**Résumé joint** : oui\n\n"
                    f"Kteb liya numero dyalek bash yt9bek l-conseiller bach y2akkad."
                ),
                "ar": (
                    f"حسناً. سأحيل ملفك مع ملخص محادثتنا إلى {agence['conseiller']} "
                    f"في فرع {agence['nom']}.\n\n"
                    f"**المرجع المُحال** : {_did_esc}\n"
                    f"**مدة الرد** : خلال 24 ساعة عمل\n"
                    f"**الملخص مرفق** : نعم\n\n"
                    f"أعطني رقم هاتفك حتى يتصل بك المستشار للتأكيد."
                ),
                "fr": (
                    f"Parfait. Je transmets votre dossier avec un résumé complet de notre échange "
                    f"à {agence['conseiller']} de l'{agence['nom']}.\n\n"
                    f"**Référence transmise** : {_did_esc}\n"
                    f"**Délai de rappel estimé** : sous 24h ouvrées\n"
                    f"**Résumé joint** : oui\n\n"
                    f"Veuillez saisir votre numéro de téléphone — un conseiller vous contactera dans les plus brefs délais."
                ),
                "en": (
                    f"Done. I'm transferring your file with a full conversation summary "
                    f"to {agence['conseiller']} at {agence['nom']}.\n\n"
                    f"**Reference transferred**: {_did_esc}\n"
                    f"**Estimated callback**: within 24 business hours\n"
                    f"**Summary attached**: yes\n\n"
                    f"Please share your phone number so the advisor can confirm the appointment."
                ),
            }
            return reps.get(langue, reps["fr"])

    except Exception:
        pass

    # ══════════════════════════════════════════════════════════
    # STEP 4 : Groq avec contexte complet
    # ══════════════════════════════════════════════════════════
    try:
        from core.groq_api import repondre as groq_rep

        ctx_rag = ""
        if rag_e:
            try:
                r = rag_e.rechercher_avec_sources(msg, n_resultats=3)
                _rag_conf   = r.get("confidence", 0.0)
                _ctx_new    = r.get("contexte", "")
                _ctx_prev   = st.session_state.get("_last_rag_ctx", "")
                _conf_prev  = st.session_state.get("_last_rag_conf", 0.0)

                if _ctx_new and _rag_conf >= 0.55:
                    # Bonne confiance → nouveau contexte prioritaire + sauvegarde
                    ctx_rag = _ctx_new
                    st.session_state["_last_rag_ctx"]  = _ctx_new
                    st.session_state["_last_rag_conf"] = _rag_conf
                elif _ctx_new and _rag_conf >= 0.40:
                    # Confiance moyenne → fusionner avec l'ancien si plus fiable
                    if _ctx_prev and _conf_prev > _rag_conf:
                        ctx_rag = _ctx_new + "\n\n---\n\n" + _ctx_prev
                    else:
                        ctx_rag = _ctx_new
                        st.session_state["_last_rag_ctx"]  = _ctx_new
                        st.session_state["_last_rag_conf"] = _rag_conf
                else:
                    # Faible confiance (question courte, follow-up implicite) →
                    # réutiliser le dernier contexte de qualité
                    ctx_rag = _ctx_prev
            except Exception:
                try:
                    ctx_rag = rag_e.rechercher(msg)
                except Exception:
                    pass

        brief_system = ""
        if shap_e and shap_v:
            try:
                brief_system = shap_e.brief_conseiller(
                    client_data         = cli,
                    decision            = dec,
                    variables_critiques = shap_v,
                    documents           = docs if docs.get("tous") else
                                         shap_e.documents_requis(shap_v,
                                             cli.get("type_credit", "consommation")),
                )
            except Exception:
                pass

        # Mémoire conversationnelle en tête du contexte
        _mem_ctx = _memory.build_memory_context() if _memory else ""

        # ── Détection incohérence âge client vs données dossier ──
        # Si le client mentionne un âge dans son message qui contredit les données,
        # injecter un avertissement pour que Groq corrige la prémisse.
        _age_coherence_ctx = ""
        try:
            import re as _re_age
            _age_dossier = cli.get("age_actuel") or cli.get("age_ans")
            if _age_dossier is not None:
                _age_dossier_int = int(round(float(_age_dossier)))
                _age_mentions = _re_age.findall(r'\b([3-9]\d)\s*ans?\b', msg_lower)
                for _age_str in _age_mentions:
                    _age_mentionne = int(_age_str)
                    if abs(_age_mentionne - _age_dossier_int) > 3:
                        _age_coherence_ctx = (
                            f"[ALERTE COHÉRENCE ÂGE] Le client mentionne {_age_mentionne} ans "
                            f"mais le dossier indique {_age_dossier_int} ans. "
                            f"INSTRUCTION : Corriger poliment cette incohérence en précisant "
                            f"l'âge réel du dossier ({_age_dossier_int} ans) avant de répondre à la question."
                        )
                        break
        except Exception:
            pass

        parties_ctx = [p for p in [_mem_ctx, _age_coherence_ctx, brief_system, ctx_rag, ctx_manager] if p and p.strip()]
        contexte_final = "\n\n".join(parties_ctx)

        result = groq_rep(
            message             = msg,
            historique          = hist,
            decision            = dec,
            variables_critiques = shap_v,
            client_data         = cli,
            documents_requis    = docs,
            contexte_rag        = contexte_final,
            langue_override     = langue,
        )
        if result and result.get("reponse"):
            rep = result["reponse"]

            # ── Contrôle qualité 3 niveaux ────────────────────
            _quality = _is_quality_ok(rep, _intent_early or "general", langue)
            if _quality == 2:
                # Retry une fois avec prompt guidé
                _guided_msg = (
                    f"[PRÉCISE TA RÉPONSE] {msg}\n"
                    f"Tu DOIS donner des chiffres concrets basés sur: "
                    f"{_mem_ctx or 'les données du dossier client'}"
                )
                _r2 = groq_rep(
                    message             = _guided_msg,
                    historique          = hist[-4:],
                    decision            = dec,
                    variables_critiques = shap_v,
                    client_data         = cli,
                    documents_requis    = docs,
                    contexte_rag        = contexte_final,
                    langue_override     = langue,
                )
                if _r2 and _r2.get("reponse"):
                    rep = _r2["reponse"]
            elif _quality == 1:
                rep = None  # force fallback

            # Reject meta-responses
            if rep and _is_meta(rep):
                rep = None
            # Cross-turn anti-repetition : si réponse identique à un message précédent,
            # ne pas la rejeter (le contenu est valide) — juste forcer un retry guidé.
            elif rep:
                last_bots = [m["content"] for m in st.session_state.get("messages", [])
                             if m["role"] == "assistant"][-3:]
                if any(rep.strip() == b.strip() for b in last_bots):
                    _r_vary = groq_rep(
                        message             = f"[REFORMULE différemment sans répéter] {msg}",
                        historique          = hist[-4:],
                        decision            = dec,
                        variables_critiques = shap_v,
                        client_data         = cli,
                        documents_requis    = docs,
                        contexte_rag        = contexte_final,
                        langue_override     = langue,
                    )
                    if _r_vary and _r_vary.get("reponse") and len(_r_vary["reponse"].strip()) > 30:
                        rep = _r_vary["reponse"]
                    # Si le retry échoue aussi, garder la réponse originale (contenu valide)
            # Low-confidence detection: réponse trop courte (<30 chars) ou
            # contient des placeholders non résolus (ex: [X], [montant])
            if rep:
                import re as _re_lc
                _has_placeholder = bool(_re_lc.search(r'\[(?:X|montant|revenu|taux|durée|duree|N)\]',
                                                       rep, _re_lc.IGNORECASE))
                _too_short = len(rep.strip()) < 30
                if _has_placeholder or _too_short:
                    rep = None  # force fallback local
            if rep:
                # Patcher les valeurs vides laissées par le LLM
                rep = _patch_valeurs_vides(rep, cli)
                # Nettoyer les fuites de métadonnées RAG avant affichage client
                rep = _strip_sources_rag(rep)
                return rep
    except Exception:
        pass

    # ══════════════════════════════════════════════════════════
    # STEP 5 : Fallback local
    # ══════════════════════════════════════════════════════════
    if fb_e:
        return fb_e.generer_reponse(
            message             = msg,
            decision            = dec,
            variables_critiques = shap_v,
            client_data         = cli,
            documents_requis    = docs,
            langue_override     = langue,
        )
    return "Service temporairement indisponible. Appelez le 080 200 32 32."
