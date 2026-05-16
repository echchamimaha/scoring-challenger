"""
pages/page_resultat.py
Affichage complet du résultat de scoring :
badge décision + métriques + SHAP + suggestions + chat panel
"""

import streamlit as st
from ui.translations  import t
from ui.components    import render_header, render_chat_panel
from ui.helpers       import repondre_chat, nom_shap
from ui.upload_widget import render_upload_section



def page_resultat(engines: dict):
    render_header()

    sc = st.session_state.scoring
    if not sc:
        st.session_state.page = 'landing'
        st.rerun()
        return

    dec    = sc.get('decision', '')
    client = sc.get('client',   {})
    ml     = sc.get('ml')    or {}
    abb    = sc.get('abb')    or {}
    shap_v = sc.get('shap',    [])
    raisons= sc.get('raisons', [])
    sugges = sc.get('suggestions', [])
    alertes= sc.get('alertes', [])

    col_res, col_chat = st.columns([1.6, 1])

    with col_res:
        st.markdown("<div style='padding:24px 28px;'>", unsafe_allow_html=True)

        # ── Badge décision ─────────────────────────────────────
        badge_map = {
            'ACCORD':      ('badge-accord', t('badge_accord')),
            'ALERTE':      ('badge-alerte', t('badge_alerte')),
            'REFUSE':      ('badge-refuse', t('badge_refuse')),
            'REFUSE_ELIG': ('badge-refuse', t('badge_elig')),
        }
        cls, lbl = badge_map.get(dec, ('badge-alerte', dec))
        st.markdown(f'<div class="{cls}">{lbl}</div>', unsafe_allow_html=True)

        for a in alertes:
            st.warning(f"⚠️ {a}")

        # ── Métriques résumé ───────────────────────────────────
        st.markdown(f"**{t('res_resume')}**")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Montant",
                      f"{float(client.get('montant_credit_mad', 0)):,.0f} MAD")
        with c2:
            st.metric("Durée",
                      f"{client.get('duree_credit_mois', 0)} mois")
        with c3:
            st.metric("Mensualité",
                      f"{float(client.get('mensualite_estimee', 0)):,.0f} MAD")
        with c4:
            ted = float(client.get('taux_endettement', 0))
            st.metric("Taux endt.", f"{ted:.1%}",
                      delta  ="⚠️>40%" if ted > 0.4 else "✅OK",
                      delta_color="inverse" if ted > 0.4 else "normal")

        st.markdown("---")

        # ── Scoring ML + ABB ───────────────────────────────────
        if dec not in ('REFUSE_ELIG',) and ml:
            st.markdown(f"**{t('res_scoring')}**")
            cm, ca = st.columns(2)

            with cm:
                proba = float(ml.get('proba', 0))
                cp    = ("#D63031" if proba >= 0.56
                         else "#E8A000" if proba >= 0.38
                         else "#1A9E5A")
                st.markdown(f"""
                <div class="card">
                  <div class="metric-lbl">{t('res_proba')}</div>
                  <div style="font-size:28px;font-weight:800;color:{cp};">
                    {proba:.1%}
                  </div>
                  <div style="background:#E8ECF2;border-radius:6px;
                              height:8px;margin:8px 0;">
                    <div style="width:{proba*100:.1f}%;height:8px;
                                background:{cp};border-radius:6px;"></div>
                  </div>
                  <div style="font-size:11px;color:#8A7F6E;">
                    Seuil: {ml.get('seuil', 0.56)} |
                    Marge: {float(ml.get('marge', 0)):.1%}
                  </div>
                </div>""", unsafe_allow_html=True)

            with ca:
                if abb:
                    note = abb.get('note', 'N/A')
                    cn   = ('#1A9E5A' if 'BB' in note and '-' not in note
                            else '#E8A000' if '+' in note
                            else '#D63031')
                    st.markdown(f"""
                    <div class="card">
                      <div class="metric-lbl">{t('res_note')}</div>
                      <div style="font-size:36px;font-weight:900;color:{cn};">
                        {note}
                      </div>
                      <div style="font-size:12px;margin-top:6px;">
                        PD-PIT: <b>{abb.get('pd_pit', 0)}%</b> |
                        PD-TTC: <b>{abb.get('pd_ttc', 0)}%</b>
                      </div>
                    </div>""", unsafe_allow_html=True)

        # ── Variables SHAP ─────────────────────────────────────
        if shap_v:
            st.markdown(f"**{t('res_shap')}**")
            for v in shap_v:
                sv   = float(v['shap_value'])
                nom  = nom_shap(v['feature'])
                dir_ = v['direction']
                col_ = '#D63031' if sv > 0 else '#1A9E5A'
                arr  = '▲' if sv > 0 else '▼'
                larg = min(int(abs(sv) * 250), 180)
                st.markdown(f"""
                <div class="shap-row">
                  <div style="flex:0 0 180px;font-size:12px;color:#333;">
                    <b>{nom}</b>
                  </div>
                  <div style="width:{larg}px;height:12px;background:{col_};
                              border-radius:4px;opacity:0.82;flex-shrink:0;"></div>
                  <div style="font-size:12px;color:{col_};font-weight:700;">
                    {arr} {sv:+.4f}
                  </div>
                  <div style="font-size:10px;padding:2px 8px;border-radius:10px;
                              background:{'#fdecea' if dir_=='RISQUE' else '#e8f8ef'};
                              color:{col_};font-weight:600;">{dir_}</div>
                </div>""", unsafe_allow_html=True)

        # ── Raisons du refus ───────────────────────────────────
        if raisons:
            st.markdown(f"**{t('res_raisons')}**")
            for r in raisons:
                st.error(f"→ {r}")

        # ── Suggestions ────────────────────────────────────────
        if sugges:
            st.markdown(f"**{t('res_sugges')}**")
            for s in sugges:
                st.markdown(f"**{s.get('regle', '')}**")
                for opt in s.get('options', []):
                    ic = "✅" if opt.get('ok') else "❌"
                    st.markdown(f"""
                    <div style="background:{'#e8f8ef' if opt.get('ok') else '#fdecea'};
                                border-radius:8px;padding:9px 14px;
                                margin-bottom:5px;font-size:13px;">
                      {ic} <b>{opt.get('label','')}</b><br>
                      <span style="color:#8A7F6E;font-size:11px;">
                        {opt.get('detail','')}
                      </span>
                    </div>""", unsafe_allow_html=True)

        # ── Documents accord ───────────────────────────────────
        if dec == 'ACCORD':
            tc = client.get('type_credit', '')
            st.markdown(f"**{t('res_docs')}**")
            docs_list = [
                'CIN original',
                '3 derniers bulletins de salaire',
                'Attestation de travail',
                'Relevés de compte (3 mois)',
                'Justificatif de domicile',
            ]
            if 'immo' in tc.lower():
                docs_list.append('Compromis de vente ou titre foncier')
            for d in docs_list:
                st.markdown(f"→ {d}")

        st.markdown("</div>", unsafe_allow_html=True)
        render_upload_section(st.session_state.dossier_id)

        # Bouton retour
       
        col_b, _ = st.columns([1, 4])
        with col_b:
            if st.button(t('btn_home'), key="retour_home"):
               st.session_state.page    = 'landing'
               st.session_state.scoring = None
               st.rerun()   

    # ── Chat panel latéral ─────────────────────────────────────
    init_msgs = {
        'ACCORD':      "Félicitations ! Votre dossier est approuvé. "
                       "Des questions sur les prochaines étapes ?",
        'ALERTE':      "Votre dossier est en examen. Je suis là pour vous expliquer.",
        'REFUSE':      "Je peux vous expliquer les raisons du refus et les alternatives.",
        'REFUSE_ELIG': "Je peux vous aider à comprendre les critères non remplis.",
    }

    with col_chat:
        render_chat_panel(
            repondre_fn=lambda msg: repondre_chat(msg, engines),
            init_msg=init_msgs.get(dec, t('chat_welcome')),
        )