"""
ui/helpers.py — Session, engines, repondre_chat
"""
import streamlit as st
from ui.translations import sync_langue

SHAP_NOMS = {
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
    return SHAP_NOMS.get(feature, feature.replace("_"," ").title())


def init_session():
    defaults = {
        "page":       "landing",
        "lang":       "FR",
        "langue":     "fr",
        "messages":   [],
        "scoring":    None,
        "dossier_id": "",
        "champs":     {},
        "chat_open":  False,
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

def _detecter_langue_msg(msg: str) -> str:
    """
    Détecte la langue du MESSAGE du client (pas l'interface UI).
    Retourne : "darija" | "ar" | "en" | "fr"
    """
    m = msg.lower().strip()
 
    # ── Darija (arabe marocain romanisé) ──────────────────────────────
    darija_markers = [
        "wa9t", "wach", "kifach", "3lach", "chno","kifach", "daba", "ndir",
        "bach", "ghadi", "imta", "zwina", "bezzaf", "mzyan", "smah",
        "3ndek", "liya", "fiha", "had", "dyal", "khdma", "9al",
        "ma9bel", "ma9betouch", "kayn", "mkaynch", "hta", "bzzaf",
        "3lik", "nta", "nti", "hna", "lhih", "l99", "l99", "niq",
        "walakin", "ila", "kif", "fin", "imta", "bash","imta",
    ]
    if any(d in m for d in darija_markers):
        return "darija"
 
    # ── Arabe script (caractères Unicode 0600-06FF) ───────────────────
    arabic_chars = sum(1 for c in msg if '\u0600' <= c <= '\u06ff')
    if len(msg) > 0 and arabic_chars / len(msg) > 0.25:
        return "ar"
 
    # ── Anglais ───────────────────────────────────────────────────────
    en_words = {
        "what", "why", "how", "when", "where", "can", "you", "please",
        "help", "want", "is", "are", "was", "will", "would", "could",
        "should", "my", "your", "the", "and", "this", "that", "for",
        "with", "about", "more", "file", "refused", "approved", "rate",
    }
    words = set(m.split())
    if len(words & en_words) >= 1:
        return "en"
 
    # ── Défaut : français ─────────────────────────────────────────────
    return "fr"

def repondre_chat(msg: str, engines: dict) -> str:
    sc     = st.session_state.scoring or {}
    dec    = sc.get("decision", "ALERTE")
    shap_v = sc.get("shap",     [])
    cli    = sc.get("client",   {}).copy()
    docs   = sc.get("docs_requis", {"base":[],"specifiques":[],"tous":[]})
    langue = _detecter_langue_msg(msg)
    st.session_state["langue"] = langue

    cli["_raisons"]  = sc.get("raisons", [])
    cli["_decision"] = dec

    hist = [{"role":m["role"],"content":m["content"]}
            for m in st.session_state.get("messages",[])[:-1]]

    rag_e = engines.get("rag_e")
    fb_e  = engines.get("fb_e")

    # Escalade
    if fb_e:
        try:
            esc = fb_e.verifier_escalade(hist, msg, dec)
            if esc.get("escalade"):
                msgs = esc.get("message", {})
                return msgs.get(langue, msgs.get("fr",""))
        except Exception:
            pass

    # RAG
    ctx, low_conf = "", False
    if rag_e:
        try:
            r        = rag_e.rechercher_avec_sources(msg, n_resultats=3)
            ctx      = r.get("contexte","")
            low_conf = r.get("low_conf", False)
        except Exception:
            try: ctx = rag_e.rechercher(msg)
            except Exception: pass

    if low_conf and not ctx:
        lm = {
            "fr":     "Je ne dispose pas d'information précise. Appelez le 080 200 32 32.",
            "ar":     "لا أملك معلومات كافية. اتصل على 080 200 32 32.",
            "darija": "Ma3ndich ma3lumat. 3ayet 080 200 32 32.",
            "en":     "I don't have precise information. Call 080 200 32 32.",
        }
        return lm.get(langue, lm["fr"])

    # Groq
    try:
        from core.groq_api import repondre as groq_rep
        result = groq_rep(
            message=msg, historique=hist,
            decision=dec, variables_critiques=shap_v,
            client_data=cli, documents_requis=docs,
            contexte_rag=ctx, langue_override=langue,
        )
        if result and result.get("reponse"):
            return result["reponse"]
    except Exception:
        pass

    # Fallback
    if fb_e:
        return fb_e.generer_reponse(
            message=msg, decision=dec,
            variables_critiques=shap_v,
            client_data=cli, documents_requis=docs,
            langue_override=langue,
        )
    return "Service temporairement indisponible. Appelez le 080 200 32 32."