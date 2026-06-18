"""
pages/page_3q.py — Formulaire simplifié client ABB identifié
Parcours : Récap dossier → Situation changée ? → Nouvelle demande
"""
import streamlit as st
from ui.translations import t
from ui.components import render_header, render_chat_fab
from ui.helpers import repondre_chat
from core.scoring_pipeline import executer_scoring_complet
from core.shared_store import sauvegarder_dossier
from ui.format_utils import format_anciennete

# ── Mapping CSP simplifié pour la mise à jour ────────────────────────
_CSP_MAP = [
    ("G33", {
        "csp_abb":                 "G33_Fonctionnaires",
        "profession_groupe_immo":  "G35_Professions_specifiques",
        "profession_groupe_conso": "Groupe_3",
        "activite_groupe_conso":   "Groupe_3",
    }),
    ("G34_CADRE", {
        "csp_abb":                 "G34_Commercants",
        "profession_groupe_immo":  "G35_Professions_specifiques",
        "profession_groupe_conso": "Groupe_2",
        "activite_groupe_conso":   "Groupe_2",
    }),
    ("G34_IND", {
        "csp_abb":                 "G34_Commercants",
        "profession_groupe_immo":  "G36_Inactifs_Artisans",
        "profession_groupe_conso": "Groupe_1",
        "activite_groupe_conso":   "Groupe_1",
    }),
]

_CSP_KEYS   = [key for key, _ in _CSP_MAP]
_CSP_FIELDS = {key: fields for key, fields in _CSP_MAP}

_ANC_VALS = [0.25, 0.75, 2.0, 4.0, 7.0]

_MODE_PREL_FR = ["Prélèvement bancaire", "Prélèvement à la source", "Autre"]
_SITS_FR      = ["Célibataire", "Marié(e)", "Divorcé(e)", "Veuf / Veuve"]


def _detect_csp_index(champs: dict) -> int:
    csp      = str(champs.get("csp_abb", "")).upper()
    prof_imm = str(champs.get("profession_groupe_immo", "")).upper()
    if "G33" in csp:
        return 0
    if "G35" in prof_imm:
        return 1
    return 2


def _csp_label_display(champs: dict) -> str:
    idx = _detect_csp_index(champs)
    labels = t("f_csp_3q_labels")
    if isinstance(labels, list) and len(labels) > idx:
        return labels[idx]
    return ["Fonctionnaire / Secteur public", "Salarié / Cadre — Secteur privé", "Commerçant / Artisan / Indépendant / Retraité"][idx]


def _foyer_display(cnt: int) -> str:
    word = t("f_person_singular") if cnt <= 1 else t("f_person_plural")
    return f"{cnt} {word}"


def _anc_index(val: float) -> int:
    if val < 0.5:  return 0
    if val < 1.0:  return 1
    if val < 3.0:  return 2
    if val < 5.0:  return 3
    return 4


def _divider(title: str) -> str:
    return (
        f'<div style="display:flex;align-items:center;gap:10px;margin:28px 0 8px;">'
        f'<div style="flex:1;height:1px;background:#E8DCC8;"></div>'
        f'<span style="font-size:10px;font-weight:700;color:#9A7A3A;'
        f'letter-spacing:1.5px;text-transform:uppercase;white-space:nowrap;">{title}</span>'
        f'<div style="flex:1;height:1px;background:#E8DCC8;"></div>'
        f'</div>'
    )


def page_3q(engines: dict):
    render_header()
    champs     = st.session_state.get("champs") or {}
    dossier_id = st.session_state.get("dossier_id", "")

    age    = float(champs.get("age_ans",               0))
    revenu = float(champs.get("revenu_mensuel_MAD",    0))
    anc_e  = float(champs.get("anciennete_emploi_ans", 0))
    anc_b  = champs.get("anciennete_bancaire_ans")
    foyer  = int(champs.get("CNT_FAM_MEMBERS",         2))

    _, col, _ = st.columns([1, 2.2, 1])
    with col:
        st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

        # ── SECTION 1 : DOSSIER CLIENT ABB ───────────────────────────────
        anc_b_str = format_anciennete(anc_b) if anc_b is not None else "—"
        csp_lbl   = _csp_label_display(champs)

        st.markdown(f"""
<div style="background:#FFF8E7;border:1.5px solid #F3E0B0;border-radius:12px;
            padding:18px 22px;">
  <div style="font-weight:700;color:#C9940A;margin-bottom:12px;font-size:13px;
              letter-spacing:.5px;text-transform:uppercase;">
    {t('dossier_client_title')} — {dossier_id}
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px 20px;
              font-size:13px;color:#5A4F3E;line-height:1.5;">
    <span>{t('f_age')} : <b>{age:.0f} ans</b></span>
    <span>{t('f_revenu')} : <b>{revenu:,.0f} MAD</b></span>
    <span>{t('f_anc')} : <b>{format_anciennete(anc_e)}</b></span>
    <span>{t('f_anc_bancaire')} : <b>{anc_b_str}</b></span>
    <span>{t('f_foyer')} : <b>{_foyer_display(foyer)}</b></span>
    <span>CSP : <b>{csp_lbl}</b></span>
  </div>
</div>
""", unsafe_allow_html=True)

        # ── SECTION 2 : VOTRE SITUATION ───────────────────────────────────
        st.markdown(_divider(t("votre_situation")), unsafe_allow_html=True)

        _opts_sit = [t("sit_non"), t("sit_oui")]
        with st.container(border=True):
            sit_changed = st.radio(
                t("sit_chgmt_title"),
                options=_opts_sit,
                index=0,
                key="sit_changee",
            )

        situation_updated = (sit_changed == _opts_sit[1])

        revenu_eff = revenu
        anc_e_eff  = anc_e
        foyer_eff  = foyer
        csp_key    = None

        if situation_updated:
            st.markdown(f"""
<div style="background:#EEF4FF;border-left:3px solid #5B8DEE;padding:10px 14px;
            border-radius:6px;margin:8px 0 4px;font-size:13px;color:#2A3C6E;">
  {t('situation_info')}
</div>""", unsafe_allow_html=True)

            with st.expander(t("mettre_a_jour"), expanded=True):
                revenu_eff = float(st.number_input(
                    t("f_revenu_new"),
                    min_value=0, max_value=500_000,
                    value=int(revenu), step=500,
                    key="rev_upd",
                ))

                _anc_opts = t("f_ancs_3q")
                if not isinstance(_anc_opts, list) or len(_anc_opts) < 5:
                    _anc_opts = ["Moins de 6 mois", "6 mois – 1 an", "1 – 3 ans", "3 – 5 ans", "5 ans et plus"]
                anc_sel   = st.selectbox(
                    t("f_anc_emploi_new"),
                    _anc_opts,
                    index=_anc_index(anc_e),
                    key="anc_upd",
                )
                anc_e_eff = _ANC_VALS[_anc_opts.index(anc_sel)]

                foyer_eff = int(st.number_input(
                    t("f_foyer_new"),
                    min_value=1, max_value=15,
                    value=foyer, step=1,
                    key="foyer_upd",
                ))

                _csp_labels = t("f_csp_3q_labels")
                if not isinstance(_csp_labels, list) or len(_csp_labels) < 3:
                    _csp_labels = ["Fonctionnaire / Secteur public", "Salarié / Cadre — Secteur privé", "Commerçant / Artisan / Indépendant / Retraité"]
                csp_sel = st.selectbox(
                    t("f_csp_new"),
                    _csp_labels,
                    index=_detect_csp_index(champs),
                    key="csp_upd",
                )
                csp_key = _CSP_KEYS[_csp_labels.index(csp_sel)]

        # ── SECTION 3 : NOUVELLE DEMANDE DE FINANCEMENT ──────────────────
        st.markdown(_divider(t("nouvelle_demande_title")), unsafe_allow_html=True)

        with st.container(border=True):
            tc_opts = [t("tc_immo"), t("tc_conso")]
            tc_sel  = st.selectbox(t("q1"), tc_opts, key="tc_3q")
            tc      = "immobilier" if tc_opts.index(tc_sel) == 0 else "consommation"

            max_amt = 2_000_000 if tc == "immobilier" else 500_000
            montant = st.number_input(
                t("q2_immo") if tc == "immobilier" else t("q2_conso"),
                min_value=0, max_value=max_amt,
                value=0, step=5_000, key="m_3q",
            )

            d_min, d_max = (60, 300) if tc == "immobilier" else (6, 84)
            duree = st.slider(t("q3"), min_value=d_min, max_value=d_max,
                              value=d_min, key="d_3q")

            apport      = 0.0
            valeur_bien = 0.0
            mode_regl   = _MODE_PREL_FR[0]

            if tc == "immobilier":
                st.markdown(
                    "<div style='font-size:12px;font-weight:600;color:#9A7A3A;"
                    "letter-spacing:.5px;margin:14px 0 4px;text-transform:uppercase;'>"
                    f"{t('immo_complement_title')}</div>",
                    unsafe_allow_html=True,
                )
                apport = float(st.number_input(
                    t("f_apport"),
                    min_value=0, max_value=2_000_000,
                    value=0, step=5_000, key="apport_3q",
                ))
                valeur_bien = float(st.number_input(
                    t("f_valeur_bien"),
                    min_value=0, max_value=10_000_000,
                    value=0, step=10_000, key="bien_3q",
                ))
            else:
                _mode_prel = t("f_mode_prel")
                if not isinstance(_mode_prel, list) or len(_mode_prel) < 3:
                    _mode_prel = _MODE_PREL_FR
                mode_sel = st.selectbox(
                    t("f_mode_reglement"),
                    _mode_prel,
                    key="mode_3q",
                )
                mode_regl = _MODE_PREL_FR[_mode_prel.index(mode_sel)]

        # ── SECTION 4 : CHARGES EXISTANTES ───────────────────────────────
        st.markdown(_divider(t("charges_existantes")), unsafe_allow_html=True)

        mens_ext = 0.0
        with st.container(border=True):
            credits_ext = st.radio(
                t("f_credit_ext_q"),
                options=[t("f_non"), t("f_oui")],
                index=0,
                horizontal=True,
                key="credits_ext_r",
            )
            if credits_ext == t("f_oui"):
                st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
                mens_ext = float(st.number_input(
                    t("f_credit_ext_mens"),
                    min_value=0, max_value=100_000,
                    value=0, step=100, key="mens_ext_3q",
                ))

        # ── ACTION ───────────────────────────────────────────────────────
        st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

        if st.button(t("btn_score"), use_container_width=True, key="bs"):
            if montant <= 0:
                st.warning(t("err_montant"))
            else:
                ch = dict(champs)
                ch["revenu_mensuel_MAD"]    = float(revenu_eff)
                ch["anciennete_emploi_ans"] = float(anc_e_eff)
                ch["CNT_FAM_MEMBERS"]       = int(foyer_eff)
                if csp_key:
                    ch.update(_CSP_FIELDS[csp_key])
                ch.update({
                    "type_credit":          tc,
                    "montant_credit_mad":   float(montant),
                    "duree_credit_mois":    int(duree),
                    "mensualite_externe":   float(mens_ext),
                    "mode_reglement":       mode_regl,
                    "segment_client":       "client_abb",
                    "apport_personnel_mad": float(apport),
                    "valeur_bien_mad":      float(valeur_bien),
                })
                with st.spinner(t("spinner")):
                    sc = executer_scoring_complet(ch)
                sauvegarder_dossier(st.session_state.dossier_id, sc, ch)
                st.session_state.scoring = sc
                st.session_state.page    = "resultat"
                st.rerun()

        if st.button(t("btn_back"), key="bb_3q"):
            st.session_state.page = "auth"
            st.rerun()

    render_chat_fab(lambda msg: repondre_chat(msg, engines))
