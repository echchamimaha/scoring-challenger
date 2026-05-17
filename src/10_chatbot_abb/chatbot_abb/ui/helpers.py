"""
ui/helpers.py — Session, engines, chat, noms SHAP MULTILINGUES
==============================================================
CHANGEMENT CLÉ :
  SHAP_NOMS est maintenant multilingue. nom_shap() lit la langue
  courante automatiquement → page_resultat.py affiche les noms
  des variables dans la bonne langue SANS aucune modification.
"""
import streamlit as st
from ui.translations import sync_langue

# ══════════════════════════════════════════════════════════════════════
#  NOMS SHAP — MULTILINGUES (FR / AR / EN / DRJ)
# ══════════════════════════════════════════════════════════════════════
import streamlit as st
 
# ── Dictionnaire des documents — clés = chaînes FR du pipeline ────────
DOCS_NOMS = {
    "CIN original": {
        "FR": "CIN original",
        "AR": "البطاقة الوطنية الأصلية",
        "EN": "Original ID card",
        "DRJ": "CIN original",
    },
    "3 derniers bulletins de salaire": {
        "FR": "3 derniers bulletins de salaire",
        "AR": "آخر 3 كشوف للأجور",
        "EN": "Last 3 payslips",
        "DRJ": "Akher 3 bulletins d salaire",
    },
    "Attestation de travail": {
        "FR": "Attestation de travail",
        "AR": "شهادة العمل",
        "EN": "Employment certificate",
        "DRJ": "Attestation d travail",
    },
    "Relevés de compte (3 mois)": {
        "FR": "Relevés de compte (3 mois)",
        "AR": "كشوف الحساب (3 أشهر)",
        "EN": "Bank statements (3 months)",
        "DRJ": "Relevés d compte (3 chhour)",
    },
    "Justificatif de domicile": {
        "FR": "Justificatif de domicile",
        "AR": "إثبات السكن",
        "EN": "Proof of residence",
        "DRJ": "Justificatif d domicile",
    },
    "Promesse de vente": {
        "FR": "Promesse de vente",
        "AR": "وعد بالبيع",
        "EN": "Sale agreement",
        "DRJ": "Promesse d vente",
    },
    "Titre foncier": {
        "FR": "Titre foncier",
        "AR": "الرسم العقاري",
        "EN": "Land title",
        "DRJ": "Titre foncier",
    },
    "Devis ou facture proforma": {
        "FR": "Devis ou facture proforma",
        "AR": "عرض أسعار أو فاتورة أولية",
        "EN": "Quote or proforma invoice",
        "DRJ": "Devis wla facture proforma",
    },
    "Plan de financement": {
        "FR": "Plan de financement",
        "AR": "خطة التمويل",
        "EN": "Financing plan",
        "DRJ": "Plan d financement",
    },
}
 
 
def nom_doc(document: str) -> str:
    """
    Retourne le nom d'un document dans la langue COURANTE.
    Si le document n'est pas dans le dico, renvoie la chaîne telle quelle.
 
    Usage dans page_resultat.py :
        for doc in docs["tous"]:
            st.markdown(f"→ {nom_doc(doc)}")
    """
    lang = st.session_state.get("lang", "FR")
    d = DOCS_NOMS.get(document.strip())
    if not d:
        return document
    return d.get(lang, d.get("FR", document))
 
 
# ═══════════════════════════════════════════════════════════════════
# ÉTAPE 2 — Utiliser nom_doc() dans page_resultat.py
# ═══════════════════════════════════════════════════════════════════
GUIDE = r"""
Dans pages/page_resultat.py, trouve la boucle qui affiche les documents.
Elle ressemble à :
 
    AVANT :
        for doc in docs.get("tous", []):
            st.markdown(f"→ {doc}")
 
    APRÈS :
        from ui.helpers import nom_doc        # ← ajouter l'import
        for doc in docs.get("tous", []):
            st.markdown(f"→ {nom_doc(doc)}")
 
Et le titre de section "Documents to bring to the branch" /
"Documents à apporter en agence" → remplace par t("res_docs")
(la clé res_docs existe déjà dans translations.py).
 
C'est tout. Les 5 documents s'afficheront dans la bonne langue.
 
NOTE : si le pipeline génère un document dont le texte FR n'est pas
dans DOCS_NOMS, ajoute simplement une entrée. La clé doit être
EXACTEMENT la chaîne française produite par scoring_pipeline.py.
"""
print(GUIDE)

SHAP_NOMS = {
    "EXT_SOURCE_MEAN": {
        "FR": "Historique crédit externe",
        "AR": "تاريخ الائتمان الخارجي",
        "EN": "External credit history",
        "DRJ": "Historique d crédit men barra",
    },
    "AMT_GOODS_PRICE": {
        "FR": "Valeur du bien financé",
        "AR": "قيمة العقار الممول",
        "EN": "Financed asset value",
        "DRJ": "Valeur d bien lmmoul",
    },
    "duree_credit_mois": {
        "FR": "Durée du crédit",
        "AR": "مدة القرض",
        "EN": "Loan duration",
        "DRJ": "Mouddat d crédit",
    },
    "flag_ext1_disponible": {
        "FR": "Disponibilité historique externe",
        "AR": "توفر البيانات الائتمانية الخارجية",
        "EN": "External history availability",
        "DRJ": "Wach kayn historique men barra",
    },
    "SKIP_SCORE_1": {
        "FR": "Score alternatif 1",
        "AR": "درجة ائتمانية بديلة 1",
        "EN": "Alternative score 1",
        "DRJ": "Score alternatif 1",
    },
    "SKIP_SCORE_2": {
        "FR": "Score alternatif externe",
        "AR": "درجة ائتمانية بديلة",
        "EN": "Alternative external score",
        "DRJ": "Score alternatif men barra",
    },
    "AMT_ANNUITY": {
        "FR": "Mensualité du crédit",
        "AR": "القسط الشهري للقرض",
        "EN": "Loan monthly payment",
        "DRJ": "Mensualité d crédit",
    },
    "CODE_GENDER": {
        "FR": "Profil démographique",
        "AR": "الملف الديموغرافي",
        "EN": "Demographic profile",
        "DRJ": "Profil démographique",
    },
    "profession_groupe_conso": {
        "FR": "Groupe professionnel",
        "AR": "الفئة المهنية",
        "EN": "Professional group",
        "DRJ": "Groupe d khedma",
    },
    "AMT_CREDIT": {
        "FR": "Montant total du crédit",
        "AR": "المبلغ الإجمالي للقرض",
        "EN": "Total loan amount",
        "DRJ": "Montant total d crédit",
    },
    "age_ans": {
        "FR": "Âge du demandeur",
        "AR": "عمر المتقدم",
        "EN": "Applicant age",
        "DRJ": "L3omr d demandeur",
    },
    "anciennete_emploi_ans": {
        "FR": "Ancienneté dans l'emploi",
        "AR": "الأقدمية في العمل",
        "EN": "Employment seniority",
        "DRJ": "Ancienneté f l khedma",
    },
    "anciennete_bancaire_ans": {
        "FR": "Ancienneté bancaire",
        "AR": "الأقدمية البنكية",
        "EN": "Banking seniority",
        "DRJ": "Ancienneté bancaire",
    },
    "taux_endettement": {
        "FR": "Taux d'endettement",
        "AR": "نسبة المديونية",
        "EN": "Debt ratio",
        "DRJ": "Taux d l'endettement",
    },
    "reste_a_vivre": {
        "FR": "Reste à vivre",
        "AR": "الدخل المتبقي للمعيشة",
        "EN": "Living remainder",
        "DRJ": "Li kaybqa bach t3ich",
    },
}


def nom_shap(feature: str) -> str:
    """
    Retourne le nom lisible d'une variable SHAP dans la langue COURANTE.
    page_resultat.py appelle nom_shap(feat) → traduction automatique.
    """
    lang = st.session_state.get("lang", "FR")
    d = SHAP_NOMS.get(feature)
    if not d:
        return feature.replace("_", " ").title()
    return d.get(lang, d.get("FR", feature))


# ══════════════════════════════════════════════════════════════════════
#  SESSION
# ══════════════════════════════════════════════════════════════════════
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
        "api_key":    "",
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


# ══════════════════════════════════════════════════════════════════════
#  CHAT — détecte la langue du MESSAGE (indépendant du bouton UI)
# ══════════════════════════════════════════════════════════════════════
def repondre_chat(msg: str, engines: dict) -> str:
    from core.detecter_langue import detecter_langue_chat

    sc     = st.session_state.scoring or {}
    dec    = sc.get("decision", "ALERTE")
    shap_v = sc.get("shap",     [])
    cli    = sc.get("client",   {}).copy()
    docs   = sc.get("docs_requis", {"base": [], "specifiques": [], "tous": []})

    cli["_raisons"]  = sc.get("raisons", [])
    cli["_decision"] = dec

    # ── Langue du MESSAGE (pas du bouton UI) ─────────────────────────
    langue_msg = detecter_langue_chat(msg)          # darija|ar|en|fr
    st.session_state["langue"] = langue_msg

    hist = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.get("messages", [])[:-1]
    ]

    rag_e = engines.get("rag_e")
    fb_e  = engines.get("fb_e")

    # ── Escalade conseiller ──────────────────────────────────────────
    if fb_e:
        try:
            esc = fb_e.verifier_escalade(hist, msg, dec)
            if esc.get("escalade"):
                msgs = esc.get("message", {})
                return msgs.get(langue_msg, msgs.get("fr", ""))
        except Exception:
            pass

    # ── RAG ──────────────────────────────────────────────────────────
    ctx, low_conf = "", False
    if rag_e:
        try:
            r        = rag_e.rechercher_avec_sources(msg, n_resultats=3)
            ctx      = r.get("contexte", "")
            low_conf = r.get("low_conf", False)
        except Exception:
            try:
                ctx = rag_e.rechercher(msg)
            except Exception:
                pass

    # ── Groq ─────────────────────────────────────────────────────────
    try:
        from core.groq_api import repondre as groq_rep
        result = groq_rep(
            message=msg, historique=hist,
            decision=dec, variables_critiques=shap_v,
            client_data=cli, documents_requis=docs,
            contexte_rag=ctx,
        )
        if result and result.get("reponse"):
            return result["reponse"]
    except Exception:
        pass

    # ── Fallback local ───────────────────────────────────────────────
    if fb_e:
        try:
            return fb_e.generer_reponse(
                message=msg, decision=dec,
                variables_critiques=shap_v,
                client_data=cli, documents_requis=docs,
                langue_override=langue_msg,
            )
        except Exception:
            pass

    # ── Défaut absolu ────────────────────────────────────────────────
    fb = {
        "fr":     "Service temporairement indisponible. Appelez le 080 200 32 32.",
        "ar":     "الخدمة غير متاحة مؤقتاً. اتصل على 080 200 32 32.",
        "darija": "Service machi disponible daba. 3ayet 080 200 32 32.",
        "en":     "Service temporarily unavailable. Call 080 200 32 32.",
    }
    return fb.get(langue_msg, fb["fr"])