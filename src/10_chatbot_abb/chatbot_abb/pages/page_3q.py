"""
pages/page_3q.py
3 questions rapides pour un client existant identifié
Type crédit + Montant + Durée → scoring direct
"""

import streamlit as st
from ui.translations  import t
from ui.components    import render_header, render_chat_fab
from ui.helpers       import repondre_chat

from core.scoring_pipeline import executer_scoring_complet
from core.shared_store     import sauvegarder_dossier
from ui.format_utils       import format_anciennete


def page_3q(engines: dict):
    render_header()
    champs = st.session_state.get('champs') or {}

    _debug_keys = ['age_ans', 'revenu_mensuel_MAD', 'anciennete_emploi_ans', 'anciennete_bancaire_ans',
                   'csp_abb', 'CODE_GENDER', 'CNT_FAM_MEMBERS', 'EXT_SOURCE_MEAN']
    print("[PAGE_3Q] Profil champs chargé :", {k: champs.get(k) for k in _debug_keys})

    _, col, _ = st.columns([1, 2.2, 1])
    with col:
        st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

        age    = float(champs.get('age_ans', 0))
        revenu = float(champs.get('revenu_mensuel_MAD', 0))
        anc_e  = float(champs.get('anciennete_emploi_ans', 0))
        anc_b  = float(champs.get('anciennete_bancaire_ans', 0))

        # Résumé données client récupérées
        st.markdown(f"""
        <div style="background:#FFF8E7;border:1.5px solid #F3E0B0;
                    border-radius:12px;padding:14px 18px;margin-bottom:16px;">
          <div style="font-weight:700;color:#C9940A;margin-bottom:6px;">
            ✅ {t('data_ok')} — {st.session_state.dossier_id}
          </div>
          <div style="font-size:12px;color:#5A4F3E;display:grid;
                      grid-template-columns:1fr 1fr;gap:4px;">
            <span>{t('f_age')} : <b>{age:.0f} ans</b></span>
            <span>{t('f_revenu')} : <b>{revenu:,.0f} MAD</b></span>
            <span>{t('f_anc')} : <b>{format_anciennete(anc_e)}</b></span>
            <span>{t('f_anc_bancaire')} : <b>{format_anciennete(anc_b)}</b></span>
          </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown(f"### {t('q_title')}")

        # Question 1 — Type de crédit
        tc_options = [t('tc_immo'), t('tc_conso')]
        type_sel   = st.selectbox(t('q1'), tc_options, key="tc_3q")
        tc         = 'immobilier' if tc_options.index(type_sel) == 0 else 'consommation'

        # Question 2 — Montant
        q2_lbl  = t('q2_immo') if tc == 'immobilier' else t('q2_conso')
        max_amt = 2_000_000 if tc == 'immobilier' else 500_000
        montant = st.number_input(q2_lbl, min_value=0, max_value=max_amt,
                                   value=0, step=5_000, key="m_3q")

        # Question 3 — Durée
        lim = (60, 300) if tc == 'immobilier' else (6, 84)
        duree = st.slider(t('q3'), min_value=lim[0], max_value=lim[1],
                           value=lim[0], key="d_3q")

        # Lancer le scoring
        if st.button(t('btn_score'), use_container_width=True, key="bs"):
            if montant <= 0:
                st.warning(t('err_montant'))
            else:
                ch = {**champs,
                      'type_credit':        tc,
                      'montant_credit_mad': float(montant),
                      'duree_credit_mois':  int(duree)}
                with st.spinner(t('spinner')):
                    sc = executer_scoring_complet(ch)
                did = st.session_state.dossier_id
                sauvegarder_dossier(did, sc, ch)
                st.session_state.scoring = sc
                st.session_state.page    = 'resultat'
                st.rerun()

        if st.button(t('btn_back'), key="bb_3q"):
            st.session_state.page = 'auth'
            st.rerun()

    # Chat FAB
    render_chat_fab(lambda msg: repondre_chat(msg, engines))