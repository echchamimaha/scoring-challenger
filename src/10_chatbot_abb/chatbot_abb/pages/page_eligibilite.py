"""
pages/page_eligibilite.py — Formulaire nouveau client + démos
Boutons bien séparés, pas de chevauchement
"""
import random, streamlit as st
from ui.translations  import t
from ui.components    import render_header, render_chat_panel
from ui.helpers       import repondre_chat
from core.scoring_pipeline import executer_scoring_complet
from core.shared_store     import sauvegarder_dossier

DEMOS = {
    "ACCORD": {
        "age_ans":35,"revenu_mensuel_MAD":12000,"anciennete_emploi_ans":6,
        "anciennete_bancaire_ans":4,"CODE_GENDER":"M","csp_abb":"G33_Fonctionnaires",
        "profession_groupe_immo":"G35_Professions_specifiques",
        "profession_groupe_conso":"Groupe_3","activite_groupe_conso":"Groupe_3",
        "CNT_FAM_MEMBERS":3,"EXT_SOURCE_MEAN":0.65,"SKIP_SCORE_1":0.60,
        "SKIP_SCORE_2":0.62,"flag_ext1_disponible":1,
        "type_credit":"consommation","montant_credit_mad":80000,"duree_credit_mois":36,
    },
    "ALERTE": {
        "age_ans":38,"revenu_mensuel_MAD":7000,"anciennete_emploi_ans":2,
        "anciennete_bancaire_ans":0.5,"CODE_GENDER":"M","csp_abb":"G34_Commercants",
        "profession_groupe_immo":"G35_Professions_specifiques",
        "profession_groupe_conso":"Groupe_1","activite_groupe_conso":"Groupe_1",
        "CNT_FAM_MEMBERS":4,"EXT_SOURCE_MEAN":0.40,"SKIP_SCORE_1":0.45,
        "SKIP_SCORE_2":0.43,"flag_ext1_disponible":0,
        "type_credit":"immobilier","montant_credit_mad":280000,"duree_credit_mois":120,
    },
    "REFUSE": {
        "age_ans":45,"revenu_mensuel_MAD":5000,"anciennete_emploi_ans":0.5,
        "anciennete_bancaire_ans":0,"CODE_GENDER":"F","csp_abb":"G34_Commercants",
        "profession_groupe_immo":"G36_Inactifs_Artisans",
        "profession_groupe_conso":"Groupe_1","activite_groupe_conso":"Groupe_1",
        "CNT_FAM_MEMBERS":5,"EXT_SOURCE_MEAN":0.25,"SKIP_SCORE_1":0.30,
        "SKIP_SCORE_2":0.28,"flag_ext1_disponible":0,
        "type_credit":"immobilier","montant_credit_mad":500000,"duree_credit_mois":240,
    },
}


def _lancer_demo(mode):
    with st.spinner(t("spinner")):
        sc = executer_scoring_complet(DEMOS[mode])
    did = f"DEMO-{mode}-{random.randint(1000,9999)}"
    sauvegarder_dossier(did, sc, DEMOS[mode])
    st.session_state.scoring    = sc
    st.session_state.dossier_id = did
    st.session_state.page       = "resultat"
    st.rerun()


def page_eligibilite(engines: dict):
    render_header()
    col_form, col_chat = st.columns([1.6, 1])

    with col_form:
        st.markdown("<div style='padding:20px 28px;'>", unsafe_allow_html=True)

        st.markdown(f"""
<div style="font-family:'Cormorant Garamond',serif;font-size:26px;
            font-weight:700;color:#1E160A;margin-bottom:4px;">
  {t('elig_title')}
</div>
<div style="font-size:12px;color:#7A6035;margin-bottom:20px;">{t('elig_sub')}</div>
""", unsafe_allow_html=True)

        # ── Boutons démo — bien séparés visuellement ───────────
        st.markdown("**Tester avec un scénario :**")
        d1, d2, d3 = st.columns(3)
        with d1:
            if st.button(t("demo_acc"), key="da", use_container_width=True):
                _lancer_demo("ACCORD")
        with d2:
            if st.button(t("demo_alt"), key="dalt", use_container_width=True):
                _lancer_demo("ALERTE")
        with d3:
            if st.button(t("demo_ref"), key="dr", use_container_width=True):
                _lancer_demo("REFUSE")

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

        # Bouton retour — séparé des démos
        st.markdown("""
<style>
/* Style secondaire pour le bouton retour uniquement */
div[data-testid="stButton"]:has(button[data-testid="baseButton-secondary"]) button {
  background: white !important;
  color: #C49A2C !important;
  border: 1.5px solid #C49A2C !important;
  box-shadow: none !important;
}
</style>""", unsafe_allow_html=True)

        if st.button(t("btn_back"), key="bb_elig"):
            st.session_state.page = "landing"
            st.rerun()

        st.markdown("<hr style='border:none;border-top:1px solid #F0E8D4;margin:16px 0;'>",
                    unsafe_allow_html=True)

        # ── Formulaire ─────────────────────────────────────────
        with st.form("form_elig", clear_on_submit=False):
            c1, c2 = st.columns(2)
            with c1:
                age         = st.number_input(t("f_age"), 18, 70, 30)
                type_emploi = st.selectbox(t("f_emploi"), t("f_emplois"))
                revenu      = st.number_input(t("f_revenu"), 0, 200000, 0, 500)
                anc_sel     = st.selectbox(t("f_anc"), t("f_ancs"))
                foyer       = st.number_input(t("f_foyer"), 1, 15, 2)
            with c2:
                tc_sel   = st.selectbox(t("f_credit"), t("f_credits"))
                montant  = st.number_input(t("f_montant"), 0, 2000000, 0, 5000)
                is_immo  = (t("f_credits").index(tc_sel) == 1
                            if tc_sel in t("f_credits") else False)
                duree    = st.slider(t("f_duree"), 6, 300 if is_immo else 84, 36)
                genre    = st.selectbox(t("f_genre"), t("f_genres"))

            submitted = st.form_submit_button(
                t("btn_submit"), use_container_width=True
            )

        if submitted:
            _soumettre(age, type_emploi, revenu, anc_sel,
                       foyer, tc_sel, montant, duree, genre)

        st.markdown("</div>", unsafe_allow_html=True)

    with col_chat:
        render_chat_panel(
            repondre_fn=lambda msg: repondre_chat(msg, engines),
            init_msg=t("chat_welcome"),
        )


def _soumettre(age, type_emploi, revenu, anc_sel, foyer,
               tc_sel, montant, duree, genre):
    empls = t("f_emplois")
    if not (revenu > 0 and montant > 0
            and type_emploi and type_emploi != empls[0]
            and tc_sel and tc_sel != t("f_credits")[0]):
        st.error(t("err_fields"))
        return

    prof_map = {
        0: ("G33_Fonctionnaires","G35_Professions_specifiques","Groupe_3"),
        1: ("G34_Commercants",   "G35_Professions_specifiques","Groupe_1"),
        2: ("G34_Commercants",   "G35_Professions_specifiques","Groupe_2"),
        3: ("G34_Commercants",   "G36_Inactifs_Artisans",      "Groupe_1"),
        4: ("G33_Retraites",     "G35_Professions_specifiques","Groupe_3"),
        5: ("G34_Commercants",   "G36_Inactifs_Artisans",      "Groupe_1"),
    }
    anc_map = {0:0.5, 1:2.0, 2:4.0, 3:8.0}
    eidx = empls.index(type_emploi)-1 if type_emploi in empls else 0
    aidx = t("f_ancs").index(anc_sel)-1 if anc_sel in t("f_ancs") else 0
    pm   = prof_map.get(max(0,eidx), prof_map[0])
    anc  = anc_map.get(max(0,aidx), 2.0)
    tc_l = t("f_credits")
    tc   = "immobilier" if tc_l.index(tc_sel)==1 else "consommation"
    g    = "M" if t("f_genres").index(genre)==0 else "F"

    champs = {
        "age_ans":float(age),"revenu_mensuel_MAD":float(revenu),
        "anciennete_emploi_ans":anc,"anciennete_bancaire_ans":0.0,
        "CODE_GENDER":g,"csp_abb":pm[0],
        "profession_groupe_immo":pm[1],"profession_groupe_conso":pm[2],
        "activite_groupe_conso":pm[2],"CNT_FAM_MEMBERS":int(foyer),
        "EXT_SOURCE_MEAN":0.50,"SKIP_SCORE_1":0.50,"SKIP_SCORE_2":0.50,
        "flag_ext1_disponible":0,
        "type_credit":tc,"montant_credit_mad":float(montant),
        "duree_credit_mois":int(duree),
    }
    with st.spinner(t("spinner")):
        sc = executer_scoring_complet(champs)
    did = f"ABB-2026-{random.randint(10000,99999)}"
    sauvegarder_dossier(did, sc, champs)
    st.session_state.scoring    = sc
    st.session_state.dossier_id = did
    st.session_state.page       = "resultat"
    st.rerun()