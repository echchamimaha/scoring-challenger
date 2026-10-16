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


def _rdv_msg() -> str:
    return t("upload_rdv_msg")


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
    st.markdown(f"""
<div style="border-top:1px solid #F0E8D4;margin:20px 0 14px;padding-top:18px;">
  <div style="font-size:17px;font-weight:700;color:#1E160A;margin-bottom:4px;">
    {t("upload_title")}
  </div>
  <div style="font-size:12px;color:#7A6035;margin-bottom:14px;">
    {t("upload_sub")}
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
                # Déjà uploadé → afficher le nom du fichier avec 
                nom_fichier = docs_store[doc_fr]["nom"]
                st.markdown(
                    f'<div style="padding:10px 0;font-size:13px;color:#1A7A4A;">'
                    f' <b>{doc_label}</b> — {nom_fichier}</div>',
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
                    st.rerun()   # Rafraîchit pour montrer  au-dessus

        # Séparateur léger
        st.markdown('<div style="height:4px;border-bottom:1px solid #F0E8D4;margin-bottom:4px;"></div>',
                    unsafe_allow_html=True)

    # ── Résumé des uploads ──────────────────────────────────────────
    n_uploade = len(docs_store)
    n_total   = len(docs_list)

    if n_uploade > 0:
        count_txt = t("upload_count").format(n=n_uploade, total=n_total)
        st.markdown(f"""
<div style="background:#e8f8ef;border:1px solid #1A7A4A;border-radius:10px;
            padding:10px 16px;margin:14px 0 6px;font-size:13px;color:#1A7A4A;">
   {count_txt}
</div>
""", unsafe_allow_html=True)

    # ── Bouton de confirmation ──────────────────────────────────────
    if n_uploade > 0:
        if n_uploade < n_total:
            st.markdown(
                f'<div style="color:#9B7A35;font-size:12px;padding:4px 0 8px;">'
                f'{t("upload_pending").format(n=n_total - n_uploade)}</div>',
                unsafe_allow_html=True,
            )
        if st.button(t("upload_confirm_btn"),
                     key=f"confirm_upload_{dossier_id}",
                     use_container_width=True,
                     disabled=(n_uploade < n_total)):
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
        st.markdown(
            f'<div style="color:#9B7A35;font-size:12px;padding:8px 0;">'
            f'{t("upload_pending").format(n=n_total)}</div>',
            unsafe_allow_html=True,
        )