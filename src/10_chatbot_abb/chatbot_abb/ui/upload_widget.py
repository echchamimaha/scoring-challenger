"""
ui/upload_widget.py — Upload multi-documents + Confirmation + RDV
=================================================================
FIXES :
  • Chaque document a son propre uploader → l'un n'efface pas l'autre
  • Les fichiers sont sauvegardés en mémoire (session_state) dès l'upload
  • Bouton "Confirmer le dépôt" → ouvre le chat + lance le flow RDV
"""
import os
import streamlit as st
from ui.translations import t


# ══════════════════════════════════════════════════════════════════════
#  MESSAGES RDV — déclenchés à la confirmation
# ══════════════════════════════════════════════════════════════════════
_RDV_MSG = {
    "FR": ("✅ Vos documents sont bien reçus ! "
           "Pour finaliser votre dossier, je vous propose de prendre un rendez-vous en agence. "
           "Dans quelle ville êtes-vous ?"),
    "AR": ("✅ تم استلام وثائقكم بنجاح! "
           "لإتمام ملفكم، أقترح عليكم أخذ موعد في الوكالة. "
           "في أي مدينة أنتم؟"),
    "EN": ("✅ Your documents have been received! "
           "To finalize your file, I suggest booking a branch appointment. "
           "Which city are you in?"),
    "DRJ": ("✅ L-wra9 dyalek wslaw mzyan! "
            "Bach tkammal dossier dyalek, n9trah 3lik ta5od rendez-vous f l-agence. "
            "F ayna mdina nta?"),
}


def _rdv_msg() -> str:
    return _RDV_MSG.get(st.session_state.get("lang", "FR"), _RDV_MSG["FR"])


def _sauvegarder_fichier_local(dossier_id: str, nom: str, contenu: bytes) -> str:
    """Sauvegarde le fichier dans shared/uploads/dossier_id/."""
    try:
        base = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "shared", "uploads", dossier_id,
        )
        os.makedirs(base, exist_ok=True)
        chemin = os.path.join(base, nom)
        with open(chemin, "wb") as f:
            f.write(contenu)
        return chemin
    except Exception:
        return ""


# ══════════════════════════════════════════════════════════════════════
#  WIDGET PRINCIPAL
# ══════════════════════════════════════════════════════════════════════
def render_upload_section(dossier_id: str, docs_list: list = None):
    """
    Affiche un uploader par document requis.
    docs_list : liste des noms de documents (chaînes FR) depuis scoring.
    Si None : affiche des types génériques.
    """
    # ── Import traduction documents ─────────────────────────────────
    try:
        from ui.helpers import nom_doc
    except ImportError:
        def nom_doc(d): return d

    # ── Init session_state pour persistance ─────────────────────────
    key_store = f"docs_store_{dossier_id}"
    if key_store not in st.session_state:
        st.session_state[key_store] = {}   # {doc_name: {"nom": str, "bytes": bytes}}

    docs_store = st.session_state[key_store]

    # ── Titre section ───────────────────────────────────────────────
    lang = st.session_state.get("lang", "FR")
    titres = {
        "FR": "📎 Déposer vos documents",
        "AR": "📎 إرفاق وثائقك",
        "EN": "📎 Upload your documents",
        "DRJ": "📎 Zid l-wra9 dyalek",
    }
    sous_titres = {
        "FR": "Transmis directement à votre conseiller.",
        "AR": "وثائقك ستصل مباشرة إلى مستشارك.",
        "EN": "Sent directly to your advisor.",
        "DRJ": "L-wra9 dyalek ghay-wslu l-conseiller f-daba.",
    }
    st.markdown(f"""
<div style="border-top:1px solid #F0E8D4;margin:20px 0 14px;padding-top:18px;">
  <div style="font-size:17px;font-weight:700;color:#1E160A;margin-bottom:4px;">
    {titres.get(lang, titres['FR'])}
  </div>
  <div style="font-size:12px;color:#7A6035;margin-bottom:14px;">
    {sous_titres.get(lang, sous_titres['FR'])}
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Liste des documents à uploader ──────────────────────────────
    if not docs_list:
        docs_list = ["CIN original", "3 derniers bulletins de salaire",
                     "Attestation de travail", "Relevés de compte (3 mois)"]

    # ── Un uploader par document ────────────────────────────────────
    for i, doc_fr in enumerate(docs_list):
        doc_label = nom_doc(doc_fr)
        deja_uploade = doc_fr in docs_store

        col_label, col_status = st.columns([4, 1])
        with col_label:
            if deja_uploade:
                # Déjà uploadé → afficher le nom du fichier avec ✅
                nom_fichier = docs_store[doc_fr]["nom"]
                st.markdown(
                    f'<div style="padding:10px 0;font-size:13px;color:#1A7A4A;">'
                    f'✅ <b>{doc_label}</b> — {nom_fichier}</div>',
                    unsafe_allow_html=True,
                )
            else:
                # Pas encore uploadé → afficher l'uploader
                uploaded = st.file_uploader(
                    doc_label,
                    type=["pdf", "png", "jpg", "jpeg"],
                    key=f"up_{dossier_id}_{i}",
                    help=f"Format : PDF, PNG, JPG • Max 20MB",
                )
                if uploaded is not None:
                    # Sauvegarder en session_state immédiatement
                    contenu = uploaded.read()
                    docs_store[doc_fr] = {
                        "nom":    uploaded.name,
                        "bytes":  contenu,
                        "type":   doc_fr,
                    }
                    st.session_state[key_store] = docs_store
                    # Sauvegarder sur disque
                    _sauvegarder_fichier_local(dossier_id, uploaded.name, contenu)
                    st.rerun()   # Rafraîchit pour montrer ✅ au-dessus

        # Séparateur léger
        st.markdown('<div style="height:4px;border-bottom:1px solid #F0E8D4;margin-bottom:4px;"></div>',
                    unsafe_allow_html=True)

    # ── Résumé des uploads ──────────────────────────────────────────
    n_uploade = len(docs_store)
    n_total   = len(docs_list)

    if n_uploade > 0:
        st.markdown(f"""
<div style="background:#e8f8ef;border:1px solid #1A7A4A;border-radius:10px;
            padding:10px 16px;margin:14px 0 6px;font-size:13px;color:#1A7A4A;">
  ✅ {n_uploade} / {n_total} document{"s" if n_uploade > 1 else ""} {"reçus" if lang=="FR" else "received" if lang=="EN" else ""}
</div>
""", unsafe_allow_html=True)

    # ── Bouton de confirmation ──────────────────────────────────────
    if n_uploade > 0:
        btn_labels = {
            "FR": f"✅ Confirmer le dépôt et prendre un rendez-vous",
            "AR": "✅ تأكيد الإيداع وأخذ موعد",
            "EN": "✅ Confirm submission and book an appointment",
            "DRJ": "✅ Aakad l-wra9 u dir rendez-vous",
        }
        if st.button(btn_labels.get(lang, btn_labels["FR"]),
                     key=f"confirm_upload_{dossier_id}",
                     use_container_width=True):
            # Marquer confirmation dans session
            st.session_state["upload_confirme"] = True
            # Ouvrir le chat automatiquement
            st.session_state["chat_open"] = True
            # Ajouter le message RDV dans le chat
            from datetime import datetime
            if "messages" not in st.session_state:
                st.session_state.messages = []
            st.session_state.messages.append({
                "role":    "assistant",
                "content": _rdv_msg(),
                "time":    datetime.now().strftime("%H:%M"),
            })
            st.rerun()

    elif n_total > 0:
        # Aucun doc encore uploadé
        pending_labels = {
            "FR": f"⏳ {n_total} document(s) restent à déposer",
            "AR": f"⏳ {n_total} وثيقة(وثائق) للإرفاق",
            "EN": f"⏳ {n_total} document(s) to upload",
            "DRJ": f"⏳ {n_total} wra9a baqyin",
        }
        st.markdown(
            f'<div style="color:#9B7A35;font-size:12px;padding:8px 0;">'
            f'{pending_labels.get(lang, pending_labels["FR"])}</div>',
            unsafe_allow_html=True,
        )