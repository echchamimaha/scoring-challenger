"""
ui/upload_widget.py
Widget upload de documents client
À insérer dans page_resultat ou page_3q
"""

import streamlit as st
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ocr_handler import sauvegarder_fichier, extraire_texte_ocr
from ui.translations  import t


TYPE_DOCS = {
    'fr':     ['Sélectionner...', 'CIN', 'Bulletin de salaire',
               'Relevé de compte', 'Attestation de travail',
               'Compromis de vente', 'Autre'],
    'ar':     ['اختر...', 'CIN', 'كشف الراتب',
               'كشف الحساب', 'شهادة العمل', 'عقد البيع', 'أخرى'],
    'darija': ['Chtar...', 'CIN', 'Bulletin dyal ujra',
               'Kashf dyal l-hisab', 'Attestation khidma',
               'Compromis dyal l-biy3', 'Okhra'],
    'en':     ['Select...', 'CIN', 'Payslip',
               'Bank statement', 'Work certificate',
               'Purchase agreement', 'Other'],
}


def render_upload_section(dossier_id: str):
    """
    Affiche la section d'upload de documents client.
    Les fichiers sont sauvegardés et visibles depuis app_conseiller.
    """
    langue = st.session_state.get('langue', 'fr')

    st.markdown("---")
    titres = {
        'fr':     "📎 Déposer vos documents",
        'ar':     "📎 إرفاق وثائقك",
        'darija': "📎 Zid l-wra9 dyalek",
        'en':     "📎 Upload your documents",
    }
    st.markdown(f"**{titres.get(langue, titres['fr'])}**")

    subs = {
        'fr':     "Vos documents sont transmis directement à votre conseiller.",
        'ar':     "وثائقك ستصل مباشرة إلى مستشارك.",
        'darija': "L-wra9 dyalek ghay-wslu l-conseiller f-daba.",
        'en':     "Your documents are sent directly to your advisor.",
    }
    st.caption(subs.get(langue, subs['fr']))

    # Sélection type document
    type_options = TYPE_DOCS.get(langue, TYPE_DOCS['fr'])
    type_sel = st.selectbox(
        "Type de document",
        type_options,
        key=f"doc_type_{dossier_id}",
        label_visibility="collapsed",
    )

    # Uploader
    labels = {
        'fr':     "Glissez ou cliquez pour ajouter un fichier",
        'ar':     "اسحب أو انقر لإضافة ملف",
        'darija': "Dir l-fichier wla click bach tzid",
        'en':     "Drag or click to upload a file",
    }
    uploaded = st.file_uploader(
        labels.get(langue, labels['fr']),
        type=['pdf', 'png', 'jpg', 'jpeg'],
        key=f"uploader_{dossier_id}",
        label_visibility="collapsed",
    )

    if uploaded and type_sel and type_sel not in ('Sélectionner...', 'اختر...', 'Chtar...', 'Select...'):
        # Sauvegarder
        chemin = sauvegarder_fichier(
            dossier_id    = dossier_id,
            nom_fichier   = uploaded.name,
            contenu_bytes = uploaded.getvalue(),
            type_doc      = type_sel,
        )

        # Lancer OCR
        with st.spinner("Lecture du document en cours..."):
            ocr_result = extraire_texte_ocr(chemin)

        # Confirmer
        ok_msgs = {
            'fr':     f"✅ **{uploaded.name}** reçu — transmis à votre conseiller.",
            'ar':     f"✅ تم استلام **{uploaded.name}** وإرساله لمستشارك.",
            'darija': f"✅ **{uploaded.name}** wssal — ghat l-conseiller.",
            'en':     f"✅ **{uploaded.name}** received and sent to your advisor.",
        }
        st.success(ok_msgs.get(langue, ok_msgs['fr']))

        # Afficher aperçu OCR si disponible
        if ocr_result['texte']:
            with st.expander("📄 Aperçu du contenu détecté"):
                st.caption(f"Type détecté : **{ocr_result['type_doc']}** "
                           f"| Confiance : {ocr_result['confiance']:.0%}")
                st.code(ocr_result['texte'][:500] + '...' if len(ocr_result['texte']) > 500
                        else ocr_result['texte'], language=None)

        # Afficher image si c'est une image
        if uploaded.type.startswith('image/'):
            with st.expander("🖼️ Aperçu"):
                st.image(uploaded.getvalue(), width=300)