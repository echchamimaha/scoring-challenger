"""
ui/helpers.py — Session, engines, repondre_chat
Pipeline conversationnel complet ABB
"""
import re as _re
import streamlit as st
from ui.translations import sync_langue
from ui.format_utils import format_anciennete


def _patch_valeurs_vides(rep: str, cli: dict) -> str:
    ted = cli.get("taux_endettement")
    if ted is None:
        return rep
    ted_str = f"{float(ted):.1%}"
    # Nettoyer les **** uniquement si valeur absente
    if "****" in rep and ted_str not in rep:
        rep = rep.replace("****", f"**{ted_str}**")
    # Supprimer les doublons exacts bold+bold
    rep = _re.sub(
        r'(\*\*' + _re.escape(ted_str) + r'\*\*)\s*\*\*'
        + _re.escape(ted_str) + r'\*\*',
        r'\1', rep
    )
    # Supprimer les doublons non-bold consécutifs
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
        "BBB": ("TRÈS BON", "Profil excellent — risque très faible",
                "Profil mmtaz — risque dghiya"),
        "BB":  ("BON",     "Profil favorable — risque modéré",
                "Profil mzyan — risque metwaset"),
        "B+":  ("LIMITE",  "Profil acceptable mais serré — amélioration recommandée",
                "Profil 9bil l-qbul — khassi chwiya d-t7sin"),
        "B":   ("RISQUÉ",  "Profil risqué — des améliorations importantes sont nécessaires",
                "Profil fih risque — khassi t7sen bezzaf"),
        "B-":  ("RISQUÉ",  "Profil très risqué — refus probable sauf amélioration majeure",
                "Profil fih risque 3ali — refus momkin ila ma-t7sench"),
        "CCC": ("ÉLEVÉ",   "Risque très élevé — dossier difficile à accepter",
                "Risque 3ali bzzaf — dossier s3ib y9blo"),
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

    # AUTO — détecter depuis le message courant
    try:
        from core.detecter_langue import detecter_langue_chat
        lang = detecter_langue_chat(msg)
        if lang:
            st.session_state.conversation_lang = lang
            return _map_output_lang(lang)
    except Exception:
        pass

    # Fallback sur la dernière langue connue ou français
    return _map_output_lang(st.session_state.get("conversation_lang", "fr"))


def init_session():
    defaults = {
        "page":               "landing",
        "lang":               "FR",
        "langue":             "fr",
        "messages":           [],
        "scoring":            None,
        "dossier_id":         "",
        "champs":             {},
        "chat_open":          False,
        "chat_langue":        None,
        # Langue chatbot — indépendante de la langue UI
        "chatbot_lang_mode":  "AUTO",   # "AUTO" | "fr" | "darija" | "ar" | "en"
        "conversation_lang":  None,     # verrou AUTO — None = pas encore détectée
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

    # ── Debug : signaler les champs critiques absents ─────────────────────
    import streamlit as _st
    _champs_critiques = [
        "age_actuel", "age_fin_credit", "note_abb",
        "taux_endettement", "reste_a_vivre",
        "mensualite_calculee", "revenu_net", "decision",
    ]
    for _champ in _champs_critiques:
        if cli.get(_champ) is None:
            _st.warning(f"[DEBUG] Champ manquant dans cli: {_champ}")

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

    # ══════════════════════════════════════════════════════════
    # STEP 0b : Message trop court / incompréhensible → rephrase
    # ══════════════════════════════════════════════════════════
    _msg_stripped = msg.strip()
    _is_gibberish = (
        len(_msg_stripped) <= 2
        and _msg_stripped.isalpha()
        and _msg_stripped.lower() not in {"si", "no", "ok", "ar", "fr", "en"}
    )
    if _is_gibberish or len(_msg_stripped) == 0:
        _rephrase = {
            "darija": "Ma fhemtch mzyan. Tqdar t3awd tkteb su2alek b-soura okhra?",
            "fr":     "Je n'ai pas bien compris. Pourriez-vous reformuler votre question ?",
            "en":     "I didn't quite understand that. Could you rephrase your question?",
            "ar":     "لم أفهم جيداً. هل يمكنك إعادة صياغة سؤالك؟",
        }
        return _rephrase.get(langue, _rephrase["fr"])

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

    try:
        from core.explainer import est_question_explication, generer_explication_complete
        if (est_question_explication(msg) and shap_v
                and _intent_early not in ("refus", "amelioration")):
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

        # ── REFUS / AMÉLIORATION ─────────────────────────────
        # Questions méta sur la RÈGLE elle-même → laisser Groq répondre
        # (ex: "pourquoi 40%?", "d'où vient cette règle?", "vos recommandations rendent pire")
        _meta_rule = [
            "pourquoi 40", "pourquoi la limite", "pourquoi 41", "pourquoi 39",
            "d'où vient", "d'ou vient", "cette règle", "cette regle",
            "vient de bank", "vient de bam", "légal", "legal", "politique interne",
            "recommandation rend", "rend pire", "rend mon dossier pire",
            "classe les raisons", "classe les facteurs", "du plus important",
            "quel facteur le plus", "le changement minimum", "seul paramètre",
            "seul parametre", "si je change",
        ]
        _skip_direct = any(k in msg_lower for k in _meta_rule)

        if not _skip_direct and intent in ("refus", "amelioration") and (shap_v or cli.get("_raisons")):
            try:
                from core.darija_safety import simplifier_shap_variable
                raisons_raw = cli.get("_raisons", [])
                risques = [v for v in shap_v if v.get("direction") == "RISQUE"][:2]

                def _factors(lang):
                    out, seen = [], set()
                    for v in risques:
                        p = simplifier_shap_variable(
                            v["feature"], "RISQUE", float(v.get("shap_value", 0)), lang)
                        if p and p not in seen:
                            out.append(p)
                            seen.add(p)
                    if out:
                        return out
                    return [_humaniser_raison(r, lang) for r in raisons_raw[:2]] or raisons_raw[:2]

                def _fmt(lst):
                    return "\n  - ".join(lst) if lst else "..."

                if intent == "amelioration":
                    reps = {
                        "darija": f"Bach t7sen dossier dyalek:\n  - {_fmt(_factors('darija'))}\nBghiti n7seb lik simulation jdida?",
                        "fr":     f"Pour améliorer votre dossier :\n  - {_fmt(_factors('fr'))}\nVoulez-vous une nouvelle simulation ?",
                        "en":     f"To improve your file:\n  - {_fmt(_factors('en'))}\nWould you like a new simulation?",
                        "ar":     f"لتحسين ملفك:\n  - {_fmt(_factors('ar'))}\nهل تريد محاكاة جديدة؟",
                    }
                else:
                    reps = {
                        "darija": f"L-mochkil l-kbir hiya:\n  - {_fmt(_factors('darija'))}\nBghiti nshuf kifach n7snoh?",
                        "fr":     f"Les principaux facteurs dans votre dossier :\n  - {_fmt(_factors('fr'))}\nVoulez-vous explorer les solutions ?",
                        "en":     f"The main factors in your file:\n  - {_fmt(_factors('en'))}\nWould you like to explore solutions?",
                        "ar":     f"الأسباب الرئيسية في ملفك:\n  - {_fmt(_factors('ar'))}\nهل تريد استكشاف الحلول؟",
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
        ]
        if any(t in msg_lower for t in _note_triggers) or intent == "note_abb":
            abb = sc.get("abb") or {}
            note = abb.get("note", "")
            if note:
                expl = _expliquer_note_abb(note, langue)
                reps = {
                    "darija": (f"Nota ABB dyalek hiya **{note}**. {expl}\n"
                               f"Bghiti n3awnek t7sna?"),
                    "fr":     (f"Votre note ABB est **{note}**. {expl}\n"
                               f"Voulez-vous qu'on l'améliore ensemble ?"),
                    "en":     (f"Your ABB rating is **{note}**. {expl}\n"
                               f"Would you like to improve it?"),
                    "ar":     (f"تنقيطك ABB هو **{note}**. {expl}\n"
                               f"هل تريد تحسينه؟"),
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

        # ── SIMULATION ───────────────────────────────────────
        # Toute demande de simulation (changer montant, durée, salaire) →
        # inviter à utiliser le bouton "Nouvelle simulation" déjà présent dans l'interface.
        if intent == "simulation":
            reps = {
                "darija": ("Wakha! Bach tsimuli b-mablagh wla mudda jdida, "
                           "n9der l-bouton **Simulation Jdida** l-li kayn f-l-bas — "
                           "l-conseiller dyalek ghadi yra dossier dyalek l-jdid u y3tik jawab dqiq."),
                "fr":     ("Bien sûr ! Pour tester un nouveau montant ou une nouvelle durée, "
                           "utilisez le bouton **Nouvelle simulation** ci-dessous — "
                           "votre conseiller examinera ensuite la demande mise à jour."),
                "en":     ("Sure! To test a new amount or duration, "
                           "use the **New Simulation** button below — "
                           "your advisor will review the updated request."),
                "ar":     ("بالطبع! لاختبار مبلغ أو مدة جديدة، "
                           "استخدم زر **محاكاة جديدة** أدناه — "
                           "سيراجع مستشارك الطلب المحدث ويعطيك إجابة دقيقة."),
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
        # Aucun délai réglementaire fixe n'existe — ne jamais inventer "3 mois" ou "6 mois".
        _wait_reapply = [
            "tsniti", "tsnit", "ila tsbert", "ila 9bert", "ila khlit",
            "attendre", "si j'attends", "ila tsbar",
            "n3awd n9dem", "n3awwd", "re-appliquer", "recandidater",
            "reapply", "re-soumettre", "resoumettre", "n3awd nsift",
            "6 chhor", "6 mois", "ila tsniti", "quand soumettre",
            "wach n3awd", "متى أعيد",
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
                    "fr":     ("Il n'y a pas de délai fixe. Re-soumettez dès que "
                               "votre situation financière s'améliore."),
                    "darija": ("Makayench muda mahduda. 3awwd mn b3d ma situation dyalek tbeddel."),
                    "en":     ("There is no fixed period. Re-apply once your financial "
                               "situation improves."),
                    "ar":     ("لا يوجد أجل محدد. أعد التقديم بمجرد تحسّن وضعك المالي."),
                }
                return reps.get(langue, reps["fr"])

        # ══════════════════════════════════════════════════════
        # RDV — WORKFLOW 6 ÉTAPES
        # ══════════════════════════════════════════════════════
        rdv_step = st.session_state.get("_rdv_step", 0)

        # Reset si l'utilisateur change de sujet
        _rdv_intents = {"rdv", "agence", "general", "confirmation",
                        "note_abb", "etat_dossier", "montant_max"}
        if intent not in _rdv_intents and rdv_step > 0:
            st.session_state["_rdv_step"] = 0
            rdv_step = 0

        # ÉTAPE 1 — Demander ville / quartier
        if intent in ("rdv", "agence") and rdv_step == 0:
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
            slots  = st.session_state.get("_rdv_slots", ())
            chosen = msg.strip()
            # Store chosen slot
            for s in (slots or []):
                if any(part in msg_lower for part in s.lower().split()):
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
            try:
                router = engines.get("router")
                if router and hasattr(router, "notifier_conseiller"):
                    router.notifier_conseiller(
                        dossier_id  = st.session_state.get("dossier_id", ""),
                        client_data = cli,
                        decision    = dec,
                        historique  = hist[-6:],
                    )
            except Exception:
                pass
            reps = {
                "darija": (f"Mfhum, ghadi nwssel dossier dyalek l-{agence['conseiller']} "
                           f"f-{agence['nom']}. Kat9dr t3ayet 3lih 3la {tel}. "
                           f"Ghadi yttisal bik f-aqrab wa9t."),
                "ar":     (f"حسناً، سأحيل ملفك إلى {agence['conseiller']} "
                           f"في فرع {agence['nom']}. يمكنك الاتصال على {tel}."),
                "fr":     (f"Je transmets votre dossier à {agence['conseiller']} "
                           f"de l'{agence['nom']}. Vous pouvez l'appeler au {tel}."),
                "en":     (f"Transferring your file to {agence['conseiller']} "
                           f"at {agence['nom']}. Reach them at {tel}."),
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
                r = rag_e.rechercher_avec_sources(msg, n_resultats=2)
                ctx_rag = r.get("contexte", "")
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

        parties_ctx = [p for p in [brief_system, ctx_rag, ctx_manager] if p and p.strip()]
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
            # Reject meta-responses
            if _is_meta(rep):
                rep = None
            # Cross-turn anti-repetition
            elif rep:
                last_bots = [m["content"] for m in st.session_state.get("messages", [])
                             if m["role"] == "assistant"]
                if last_bots and rep.strip() == last_bots[-1].strip():
                    rep = None
            if rep:
                # Patcher les valeurs vides laissées par le LLM
                rep = _patch_valeurs_vides(rep, cli)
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
