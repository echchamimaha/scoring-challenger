"""
pages/page_eligibilite.py — Dossier de demande de crédit Al Barid Bank
Formulaire complet enrichi — présentation jury bancaire
"""
import random, datetime, streamlit as st
from ui.translations import t
from ui.components import render_header
from core.scoring_pipeline import executer_scoring_complet
from core.shared_store import sauvegarder_dossier

# ══════════════════════════════════════════════════════════════════
# RÉFÉRENTIEL 50 PROFESSIONS — COD_ → (csp_abb, prof_immo, prof_conso, act_conso)
# ══════════════════════════════════════════════════════════════════
_PROF_OPTIONS = [
    ("", "── Choisir une catégorie socioprofessionnelle ──────"),
    ("__SEP_G1", "── Secteur privé (Groupe 1) ────────────────────────"),
    ("COD_0707", "Commerçant"),
    ("COD_0404", "Employé Grandes entreprises"),
    ("COD_0405", "Employé PME / PMI"),
    ("COD_0504", "Agent Grandes entreprises privé"),
    ("COD_0505", "Agent PME / PMI"),
    ("COD_0604", "Ouvrier Grandes entreprises"),
    ("COD_0605", "Ouvrier PME / PMI"),
    ("__SEP_G2", "── Secteur mixte / Indépendants (Groupe 2) ─────────"),
    ("COD_0204", "Cadre Supérieur Grandes entreprises"),
    ("COD_0205", "Cadre Supérieur PME / PMI"),
    ("COD_0201", "Cadre Supérieur Ministères & Admin."),
    ("COD_0203", "Cadre Supérieur Commune & Collectivité"),
    ("COD_0202", "Cadre Supérieur Office & Établissements"),
    ("COD_0304", "Cadre moyen Grandes entreprises"),
    ("COD_0305", "Cadre moyen PME / PMI"),
    ("COD_0303", "Cadre moyen Commune & Collectivité"),
    ("COD_0888", "Militaires (BANK) — taux max 20%"),
    ("COD_0503", "Agent Communes & Collectivités"),
    ("COD_0601", "Ouvrier Ministères & Administration"),
    ("COD_0603", "Ouvrier Communes & Collectivités"),
    ("COD_0600", "Professions libérales"),
    ("COD_0800", "Artisan"),
    ("COD_0900", "Propriétaire & Administrateur"),
    ("COD_1000", "Gérant non propriétaire"),
    ("COD_0700", "Notaire"),
    ("COD_2308", "Agriculteur Indépendant"),
    ("COD_2500", "Sans profession / Rentier"),
    ("COD_2408", "Artiste / Créateur Indépendant"),
    ("COD_0104", "Haut Responsable Grandes entreprises"),
    ("COD_0101", "Haut Responsable Ministères & Admin."),
    ("COD_0102", "Haut Responsable Office & Établissements"),
    ("COD_0105", "Haut Responsable PME / PMI"),
    ("COD_P062", "Financier"),
    ("COD_2208", "Intermédiaire Indépendant"),
    ("COD_P039", "Enseignant (Établissement public)"),
    ("COD_P044", "Agent de police (EP)"),
    ("COD_P057", "Chef de Service"),
    ("COD_P059", "Ressources Humaines"),
    ("COD_P061", "Assistant"),
    ("COD_P10", "Gérant non propriétaire (EP)"),
    ("COD_P054", "Aucune activité (EP)"),
    ("__SEP_G3", "── Secteur public / Retraités (Groupe 3) ───────────"),
    ("COD_0401", "Employé Ministères & Admin. Centrales"),
    ("COD_0403", "Employé Commune & Collectivité"),
    ("COD_0402", "Employé Office / Établissement Public"),
    ("COD_0301", "Cadre moyen Ministères & Admin."),
    ("COD_0302", "Cadre moyen Office & Établissements"),
    ("COD_0501", "Agent Ministères & Administration"),
    ("COD_0502", "Agent Office & Établissements publics"),
    ("COD_0602", "Ouvrier Office & Établissement public"),
    ("COD_2100", "Retraité"),
]

_PROF_LABELS = {code: label for code, label in _PROF_OPTIONS}
_PROF_CODES = [code for code, _ in _PROF_OPTIONS]

_COD_TO_GROUPS = {
    "COD_0707": ("G34_Commercants", "G36_Inactifs_Artisans", "Groupe_1", "Groupe_1"),
    "COD_0404": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    "COD_0405": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    "COD_0504": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    "COD_0505": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    "COD_0604": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    "COD_0605": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    "COD_0204": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0205": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0201": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0203": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0202": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0304": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0305": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0303": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0888": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0503": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0601": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0603": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0600": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0800": ("G34_Commercants", "G36_Inactifs_Artisans", "Groupe_2", "Groupe_2"),
    "COD_0900": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_1000": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0700": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_2308": ("G34_Commercants", "G36_Inactifs_Artisans", "Groupe_2", "Groupe_2"),
    "COD_2500": ("G34_Commercants", "G36_Inactifs_Artisans", "Groupe_2", "Groupe_2"),
    "COD_2408": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0104": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0101": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0102": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0105": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P062": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_2208": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P039": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P044": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P057": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P059": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P061": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P10": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P054": ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0401": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0403": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0402": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0301": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0302": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0501": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0502": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0602": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_2100": ("G33_Retraites", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
}

DEMOS = {
    "ACCORD": {
        "age_ans":35,"revenu_mensuel_MAD":12000,"anciennete_emploi_ans":6,
        "anciennete_bancaire_ans":4,"CODE_GENDER":"M","csp_abb":"G33_Fonctionnaires",
        "profession_groupe_immo":"G35_Professions_specifiques",
        "profession_groupe_conso":"Groupe_3","activite_groupe_conso":"Groupe_3",
        "CNT_FAM_MEMBERS":3,"EXT_SOURCE_MEAN":0.65,"SKIP_SCORE_1":0.60,
        "SKIP_SCORE_2":0.62,"flag_ext1_disponible":1,
        "type_credit":"consommation","montant_credit_mad":80000,"duree_credit_mois":36,
        "segment_client":"client_abb","anciennete_bancaire_indisponible":False,
        "cmc_3mois_cc_MAD":18000.0,"cmc_3mois_epargne_MAD":None,
        "somme_soldes_3mois_MAD":9000.0,"mode_reglement":"Prélèvement à la source",
    },
    "ALERTE": {
        "age_ans":40,"revenu_mensuel_MAD":12000,"anciennete_emploi_ans":2.5,
        "anciennete_bancaire_ans":1,"CODE_GENDER":"M","csp_abb":"G34_Commercants",
        "profession_groupe_immo":"G36_Inactifs_Artisans",
        "profession_groupe_conso":"Groupe_1","activite_groupe_conso":"Groupe_1",
        "CNT_FAM_MEMBERS":3,"EXT_SOURCE_MEAN":0.75,"SKIP_SCORE_1":0.72,
        "SKIP_SCORE_2":0.70,"flag_ext1_disponible":1,
        "type_credit":"immobilier","montant_credit_mad":320000,"duree_credit_mois":180,
        "segment_client":"client_abb","anciennete_bancaire_indisponible":False,
        "cmc_3mois_cc_MAD":14000.0,"cmc_3mois_epargne_MAD":4000.0,
        "somme_soldes_3mois_MAD":None,"mode_reglement":"Prélèvement bancaire",
    },
    "REFUSE": {
        "age_ans":45,"revenu_mensuel_MAD":5000,"anciennete_emploi_ans":0.5,
        "anciennete_bancaire_ans":0.5,"CODE_GENDER":"F","csp_abb":"G34_Commercants",
        "profession_groupe_immo":"G36_Inactifs_Artisans",
        "profession_groupe_conso":"Groupe_1","activite_groupe_conso":"Groupe_1",
        "CNT_FAM_MEMBERS":5,"EXT_SOURCE_MEAN":0.25,"SKIP_SCORE_1":0.30,
        "SKIP_SCORE_2":0.28,"flag_ext1_disponible":0,
        "type_credit":"immobilier","montant_credit_mad":500000,"duree_credit_mois":240,
        "segment_client":"client_abb","anciennete_bancaire_indisponible":False,
        "cmc_3mois_cc_MAD":5000.0,"cmc_3mois_epargne_MAD":0.0,
        "somme_soldes_3mois_MAD":None,"mode_reglement":"Prélèvement bancaire",
    },
}

def _lancer_demo(mode):
    with st.spinner(t("spinner")):
        sc = executer_scoring_complet(DEMOS[mode])
    did = f"DEMO-{mode}-{random.randint(1000,9999)}"
    sauvegarder_dossier(did, sc, DEMOS[mode])
    st.session_state.champs = dict(DEMOS[mode])
    st.session_state.scoring = sc
    st.session_state.dossier_id = did
    st.session_state.page = "resultat"
    st.rerun()

# ── Helpers visuels ───────────────────────────────────────────────
def _section_header(numero, label, subtitle=""):
    sub_html = (f'<div class="sec-sub">{subtitle}</div>') if subtitle else ""
    st.markdown(f"""
<div class="sec-head">
  <div class="sec-num">{numero}</div>
  <div>
    <div class="sec-title">{label}</div>
    {sub_html}
  </div>
  <div class="sec-line"></div>
</div>""", unsafe_allow_html=True)

def _section_sep():
    st.markdown(
        '<div style="height:1px;background:linear-gradient(90deg,transparent,'
        'rgba(201,160,32,0.32),transparent);margin:10px 0 4px;"></div>',
        unsafe_allow_html=True,
    )

def _kpi_row(kpis: list):
    cols_html = ""
    for lbl, val, color, border in kpis:
        cols_html += f"""
<div style="flex:1;padding:14px 10px;background:#fff;border-radius:12px;
            border:1px solid rgba(0,0,0,0.06);border-top:3px solid {border};
            text-align:center;box-shadow:0 2px 6px rgba(0,0,0,0.04);">
  <div style="font-size:9px;font-weight:700;color:#7A5E0E;text-transform:uppercase;
              letter-spacing:0.15em;margin-bottom:8px;">{lbl}</div>
  <div style="font-size:19px;font-weight:700;color:{color};
              font-family:'Fraunces',serif;line-height:1.1;">{val}</div>
</div>"""
    st.markdown(
        f'<div style="display:flex;gap:10px;margin:10px 0;">{cols_html}</div>',
        unsafe_allow_html=True,
    )


# ── Page principale ───────────────────────────────────────────────
def page_eligibilite(engines: dict):
    render_header()
    st.markdown("""
<style>
/* ═══ RESET ═══ */
.main .block-container,
[data-testid="stAppViewBlockContainer"],
.block-container { padding-top: 0 !important; }
div[data-testid="stVerticalBlock"] { gap: 0 !important; }

/* ═══ FORM WRAPPER ═══ */
.form-wrapper {
  max-width: 900px;
  margin: 0 auto;
  padding: 0 20px 60px;
}

/* ═══ SECTION HEADER ═══ */
.sec-head {
  display: flex; align-items: center; gap: 14px;
  margin: 28px 0 16px;
}
.sec-num {
  width: 34px; height: 34px; flex: none;
  border-radius: 11px;
  background: linear-gradient(135deg,#E8C94A 0%,#C9A020 50%,#8B6D00 100%);
  color: #2A1B00; font-weight: 700; font-size: 14px;
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 4px 12px rgba(201,160,32,.35);
  font-family: 'Inter', sans-serif;
}
.sec-title {
  font-family: 'Fraunces', serif;
  font-weight: 600; font-size: 18px;
  color: #1A1200; line-height: 1.1;
}
.sec-sub {
  font-size: 11px; color: #A8895A;
  letter-spacing: .04em; margin-top: 2px;
}
.sec-line {
  flex: 1; height: 1px;
  background: linear-gradient(90deg, rgba(201,160,32,0.45), transparent);
}

/* ═══ SUBGROUP LABEL ═══ */
.sg-label {
  font-size: 10.5px; font-weight: 700;
  letter-spacing: .16em; text-transform: uppercase;
  color: #C0392B; margin-bottom: 8px; padding-top: 12px;
  border-top: 1px dashed rgba(201,160,32,0.28);
}

/* ═══ NOTICE ═══ */
.form-notice {
  display: flex; align-items: center; gap: 11px;
  padding: 13px 18px; margin: 12px 0;
  background: linear-gradient(135deg,rgba(245,200,0,.14),rgba(255,243,196,.6));
  border: 1px solid rgba(201,160,32,0.45);
  border-left: 4px solid #F5C800;
  border-radius: 12px;
  font-size: 12.5px; font-weight: 500; color: #7A5E0E;
}

/* ═══ LABELS ═══ */
.stCheckbox label { font-size: 13px !important; font-weight: 500 !important; }
.stSelectbox label, .stNumberInput label, .stSlider label,
.stDateInput label, .stTextInput label {
  font-size: 12px !important; font-weight: 600 !important;
  color: #7A5E0E !important; letter-spacing: .01em !important;
}
.stRadio > label {
  font-size: 12px !important; font-weight: 600 !important;
  color: #7A5E0E !important;
}
.stCaption, .stCaption p {
  font-size: 11px !important; color: #A8895A !important;
}

/* ═══ TEXT + NUMBER INPUTS ═══ */
.stTextInput > div > div > input,
.stNumberInput input {
  background: #FFFCF2 !important;
  border: 1.5px solid rgba(201,160,32,0.28) !important;
  border-radius: 12px !important;
  padding: 11px 14px !important;
  font-size: 13.5px !important;
  color: #1A1200 !important;
  box-shadow: 0 1px 2px rgba(58,39,0,.04),0 2px 8px rgba(201,160,32,.06) !important;
  transition: border-color .18s, box-shadow .18s !important;
}
.stTextInput > div > div > input:focus,
.stNumberInput input:focus {
  border-color: #C9A020 !important;
  box-shadow: 0 0 0 4px rgba(201,160,32,.14),0 1px 2px rgba(58,39,0,.04) !important;
  background: #fff !important;
  outline: none !important;
}

/* Number input +/- stepper buttons */
button[data-testid="stNumberInputStepDown"],
button[data-testid="stNumberInputStepUp"] {
  background: rgba(201,160,32,0.07) !important;
  border-color: rgba(201,160,32,0.22) !important;
  color: #7A5E0E !important;
  border-radius: 8px !important;
  transition: all .15s !important;
}
button[data-testid="stNumberInputStepDown"]:hover,
button[data-testid="stNumberInputStepUp"]:hover {
  background: linear-gradient(135deg,#E8C94A,#C9A020) !important;
  color: #2A1B00 !important;
  border-color: #C9A020 !important;
}

/* ═══ SELECT ═══ */
[data-testid="stSelectbox"] [data-baseweb="select"] > div:first-child {
  background: #FFFCF2 !important;
  border: 1.5px solid rgba(201,160,32,0.28) !important;
  border-radius: 12px !important;
  box-shadow: 0 1px 2px rgba(58,39,0,.04),0 2px 8px rgba(201,160,32,.06) !important;
  transition: border-color .18s !important;
}
[data-testid="stSelectbox"] [data-baseweb="select"] > div:first-child:focus-within {
  border-color: #C9A020 !important;
  box-shadow: 0 0 0 4px rgba(201,160,32,.14) !important;
}

/* ═══ DATE INPUT ═══ */
[data-testid="stDateInput"] input {
  background: #FFFCF2 !important;
  border: 1.5px solid rgba(201,160,32,0.28) !important;
  border-radius: 12px !important;
  font-size: 13.5px !important;
  padding: 11px 14px !important;
}

/* ═══ RADIO — SEGMENTED CONTROL ═══ */
[data-testid="stRadio"] div[role="radiogroup"] {
  display: flex !important; flex-direction: row !important;
  gap: 4px !important;
  background: #FFFCF2 !important;
  border: 1.5px solid rgba(201,160,32,0.28) !important;
  border-radius: 12px !important;
  padding: 4px !important;
  box-shadow: 0 1px 2px rgba(58,39,0,.04),0 2px 8px rgba(201,160,32,.06) !important;
  flex-wrap: nowrap !important;
  width: fit-content !important;
}
[data-testid="stRadio"] div[role="radiogroup"] label {
  padding: 8px 18px !important;
  border-radius: 9px !important;
  font-size: 13px !important; font-weight: 600 !important;
  color: #7A5E0E !important;
  cursor: pointer !important;
  transition: all .18s !important;
  margin: 0 !important;
}
[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {
  background: linear-gradient(135deg,#E8C94A 0%,#C9A020 50%,#8B6D00 100%) !important;
  color: #2A1B00 !important;
  box-shadow: 0 4px 12px rgba(201,160,32,.3) !important;
}
[data-testid="stRadio"] div[role="radiogroup"] input[type="radio"] {
  display: none !important;
}

/* ═══ EXPANDER (démo) ═══ */
[data-testid="stExpander"] summary {
  background: #FFFCF2 !important;
  border: 1px dashed rgba(201,160,32,0.45) !important;
  border-radius: 12px !important;
  font-size: 12.5px !important; font-weight: 600 !important;
  color: #7A5E0E !important;
  transition: all .18s !important;
  padding: 11px 16px !important;
}
[data-testid="stExpander"] summary:hover {
  border-color: #C9A020 !important;
  background: #FFF3C4 !important;
}

/* ═══ BACK BUTTON — GHOST STYLE ═══ */
div[class*="st-key-bb_elig_top"] button,
div[class*="st-key-bb_elig_bot"] button {
  background: #FFFCF2 !important;
  border: 1.5px solid rgba(201,160,32,0.35) !important;
  color: #7A5E0E !important;
  font-weight: 600 !important; font-size: 12.5px !important;
  border-radius: 12px !important;
  box-shadow: 0 1px 2px rgba(58,39,0,.04),0 2px 8px rgba(201,160,32,.06) !important;
  transition: all .18s !important;
}
div[class*="st-key-bb_elig_top"] button:hover,
div[class*="st-key-bb_elig_bot"] button:hover {
  border-color: #C9A020 !important;
  color: #1A1200 !important;
  transform: translateY(-1px) !important;
}

/* ═══ PRIMARY SUBMIT BUTTON ═══ */
div[class*="st-key-btn_submit_main"] button {
  background: linear-gradient(135deg,#E8C94A 0%,#C9A020 50%,#8B6D00 100%) !important;
  color: #2A1B00 !important;
  font-weight: 700 !important; font-size: 14px !important;
  border-radius: 14px !important;
  border: none !important;
  box-shadow: 0 10px 28px rgba(201,160,32,.4) !important;
  letter-spacing: .01em !important;
  transition: transform .2s ease, box-shadow .2s ease !important;
}
div[class*="st-key-btn_submit_main"] button:hover {
  transform: translateY(-2px) !important;
  box-shadow: 0 16px 38px rgba(201,160,32,.5) !important;
}
div[class*="st-key-btn_submit_main"] button:disabled {
  opacity: 0.5 !important;
  transform: none !important;
}
</style>""", unsafe_allow_html=True)

    st.markdown("<div class='form-wrapper'>", unsafe_allow_html=True)

    if "form_dossier_num" not in st.session_state:
        st.session_state.form_dossier_num = f"ABB-2026-{random.randint(10000, 99999)}"
    dossier_num = st.session_state.form_dossier_num
    today_str = datetime.date.today().strftime("%d/%m/%Y")

    st.markdown(f"""
<div style="position:relative;overflow:hidden;border-radius:20px;color:#fff;
            background:linear-gradient(135deg,#3A2700 0%,#5A3D08 60%,#2A1B00 100%);
            padding:26px 32px;display:flex;align-items:center;
            justify-content:space-between;gap:24px;
            box-shadow:0 20px 60px rgba(58,39,0,0.18),0 6px 20px rgba(201,160,32,0.12);
            border:1px solid rgba(232,201,74,.28);margin-bottom:14px;">
  <div style="position:absolute;inset:0;background:
    radial-gradient(600px 300px at 100% -40%,rgba(245,200,0,.20),transparent 60%),
    radial-gradient(500px 260px at -5% 130%,rgba(201,160,32,.15),transparent 60%);
    pointer-events:none;"></div>
  <div style="position:absolute;left:0;top:0;bottom:0;width:5px;
              background:linear-gradient(135deg,#E8C94A 0%,#C9A020 50%,#8B6D00 100%);"></div>
  <div style="position:relative;z-index:2;">
    <div style="font-size:10.5px;font-weight:600;letter-spacing:.22em;text-transform:uppercase;
                color:#E8C94A;display:flex;align-items:center;gap:10px;">
      <span style="display:inline-block;width:22px;height:1px;background:#E8C94A;flex:none;"></span>
      Al Barid Bank &middot; Étude de dossier de crédit
    </div>
    <div style="font-family:'Fraunces',serif;font-weight:500;font-size:28px;
                letter-spacing:-.01em;margin-top:8px;line-height:1.08;color:#fff;">
      Demande de Financement
    </div>
    <div style="font-size:12.5px;color:rgba(245,231,176,.78);margin-top:6px;letter-spacing:.03em;">
      Saisie sécurisée &middot; Décision automatisée par intelligence artificielle
    </div>
  </div>
  <div style="position:relative;z-index:2;text-align:right;flex:none;
              background:rgba(0,0,0,.22);border:1px solid rgba(232,201,74,.28);
              border-radius:14px;padding:14px 20px;backdrop-filter:blur(8px);">
    <div style="font-size:9.5px;letter-spacing:.18em;text-transform:uppercase;
                color:#F5E7B0;opacity:.8;">N&deg; Dossier</div>
    <div style="font-family:'JetBrains Mono',monospace;font-size:20px;
                font-weight:600;color:#fff;margin-top:3px;">{dossier_num}</div>
    <div style="font-size:11px;color:rgba(245,231,176,.7);margin-top:6px;">{today_str}</div>
  </div>
</div>""", unsafe_allow_html=True)

    with st.expander("Charger un scénario de démonstration (jury)", expanded=False):
        st.caption("Ces scénarios permettent de tester les trois décisions du moteur de scoring sans saisir manuellement un dossier complet.")
        d1, d2, d3 = st.columns(3)
        with d1:
            if st.button("Dossier Accord — Fonctionnaire", key="da", use_container_width=True):
                _lancer_demo("ACCORD")
        with d2:
            if st.button("Dossier Alerte — Commerçant", key="dalt", use_container_width=True):
                _lancer_demo("ALERTE")
        with d3:
            if st.button("Dossier Refus — Profil risqué", key="dr", use_container_width=True):
                _lancer_demo("REFUSE")

    if st.button(t("btn_back"), key="bb_elig_top"):
        st.session_state.page = "landing"
        st.rerun()

    _today = datetime.date.today()

    # ══════════════════════════════════════════════════════════════
    # SECTION 1 — PROJET DE FINANCEMENT
    # ══════════════════════════════════════════════════════════════
    _section_header(1, "Projet de Financement", "Type de crédit & paramètres du dossier")

    _credits_list = [x for x in t("f_credits") if x]
    tc_sel = st.radio(t("f_credit"), _credits_list, horizontal=True, key="tc_outer")
    is_immo = (_credits_list.index(tc_sel) == 0) if tc_sel in _credits_list else False
    tc = "immobilier" if is_immo else "consommation"

    s1a, s1b = st.columns(2)
    with s1a:
        montant = st.number_input("Montant demandé (MAD)", 0, 2_000_000 if is_immo else 500_000, 0, 5_000, key="montant_inp")
    with s1b:
        apport = st.number_input("Apport personnel (MAD)", 0, 5_000_000, 0, 5_000, key="apport_inp")

    s1c, s1d = st.columns(2)
    with s1c:
        duree = st.slider("Durée souhaitée (mois)", 6, 300 if is_immo else 84, 60 if is_immo else 36, key="duree_slider")
        annees = duree // 12
        mois_r = duree % 12
        duree_label = f"{annees} an{'s' if annees > 1 else ''}" + (f" {mois_r} mois" if mois_r else "")
        st.caption(f"Durée : **{duree_label}**")
    with s1d:
        if is_immo:
            valeur_bien = st.number_input("Valeur du bien financé (MAD)", 0, 10_000_000, 0, 10_000, key="valeur_bien_inp")
            if valeur_bien > 0 and montant > 0:
                quotite = montant / valeur_bien * 100
                st.caption(f"Quotité de financement (LTV) : **{quotite:.1f}%**")
        else:
            _OBJETS = ["— Sélectionner l'objet —", "Véhicule automobile", "Travaux de rénovation / aménagement", "Équipement électroménager & high-tech", "Voyage & tourisme", "Mariage / Événement familial", "Santé & frais médicaux", "Études & formation professionnelle", "Rachat de crédit", "Autre projet personnel"]
            st.selectbox("Objet du financement", _OBJETS, key="objet_conso")

    # ══════════════════════════════════════════════════════════════
    # SECTION 2 — IDENTITÉ & SITUATION PERSONNELLE
    # ══════════════════════════════════════════════════════════════
    _section_sep()
    _section_header(2, "Identité & Situation Personnelle", "Coordonnées et profil du demandeur")

    s2a, s2b = st.columns(2)
    with s2a:
        st.text_input("Nom et prénom du demandeur", placeholder="Prénom NOM", key="nom_prenom_inp")
    with s2b:
        st.text_input("Ville de résidence", placeholder="Casablanca, Rabat, Marrakech...", key="ville_inp")

    s2c, s2d = st.columns(2)
    with s2c:
        _max_naiss = _today.replace(year=_today.year - 18)
        _min_naiss = _today.replace(year=_today.year - 70)
        _def_naiss = _today.replace(year=_today.year - 35)
        date_naissance = st.date_input("Date de naissance", value=_def_naiss, min_value=_min_naiss, max_value=_max_naiss, key="date_naiss_inp")
        age_calc = (_today - date_naissance).days / 365.25
        st.caption(f"Âge calculé : **{int(age_calc)} ans**")
    with s2d:
        genre = st.radio(t("f_genre"), t("f_genres"), horizontal=True, key="genre_radio")

    s2e, s2f, s2g = st.columns(3)
    with s2e:
        situation_fam = st.selectbox("Situation familiale", ["Célibataire", "Marié(e)", "Divorcé(e)", "Veuf / Veuve"], key="sit_fam")
    with s2f:
        nb_enfants = st.number_input("Enfants à charge", 0, 15, 0, 1, key="nb_enfants")
    with s2g:
        nb_autres = st.number_input("Autres personnes à charge", 0, 10, 0, 1, key="nb_autres_charge")
    nb_charge_total = nb_enfants + nb_autres

    # ══════════════════════════════════════════════════════════════
    # SECTION 3 — ACTIVITÉ PROFESSIONNELLE
    # ══════════════════════════════════════════════════════════════
    _section_sep()
    _section_header(3, "Activité Professionnelle", "Emploi, contrat et secteur d'activité")

    s3a, s3b = st.columns([3, 2])
    with s3a:
        type_emploi = st.selectbox("Catégorie socioprofessionnelle (CSP)", options=_PROF_CODES, format_func=lambda c: _PROF_LABELS.get(c, c), key="emploi_sel")
    with s3b:
        _CONTRATS = ["CDI — Contrat à durée indéterminée", "CDD — Contrat à durée déterminée", "Fonctionnaire titularisé", "Indépendant / Auto-entrepreneur", "Militaire / Forces de l'ordre", "Retraité — Pension mensuelle", "Sans emploi / Autre situation"]
        st.selectbox("Type de contrat / statut", _CONTRATS, key="contrat_sel")

    s3c, s3d = st.columns(2)
    with s3c:
        anc_sel = st.selectbox("Ancienneté dans l'emploi actuel", t("f_ancs"), key="anc_sel")
    with s3d:
        st.text_input("Nom de l'employeur / Organisme", placeholder="Ministère, entreprise, raison sociale...", key="employeur_inp")

    s3e, s3f = st.columns(2)
    with s3e:
        _SECTEURS = ["Administration publique & Collectivités", "Banque, Finance & Assurance", "Commerce & Distribution", "Éducation & Formation", "Santé & Action sociale", "Industrie & Production", "Bâtiment & Travaux publics (BTP)", "Agriculture & Agro-alimentaire", "Transport & Logistique", "Télécommunications & IT", "Professions libérales", "Autre secteur"]
        st.selectbox("Secteur d'activité", _SECTEURS, key="secteur_inp")

    # ══════════════════════════════════════════════════════════════
    # SECTION 4 — REVENUS & RESSOURCES
    # ══════════════════════════════════════════════════════════════
    _section_sep()
    _section_header(4, "Revenus & Ressources", "Revenus mensuels du demandeur")

    s4a, s4b = st.columns(2)
    with s4a:
        revenu = st.number_input(
            "Revenu mensuel net (MAD)",
            0, 200_000, 0, 500,
            key="revenu_inp",
            help="Salaire net mensuel après charges sociales et impôts",
        )
    with s4b:
        autres_revenus = st.radio(
            "Avez-vous d'autres revenus à côté du salaire net ?",
            ["Non", "Oui"],
            horizontal=True,
            key="autres_revenus_radio"
        )

    autres_revenus_montant = 0
    if autres_revenus == "Oui":
        autres_revenus_montant = st.number_input(
            "Montant des autres revenus mensuels (MAD)",
            0, 100_000, 0, 500,
            key="autres_revenus_montant_inp",
            help="Loyers, pensions, commissions, revenus locatifs, freelance, etc.",
        )

    # ══════════════════════════════════════════════════════════════
    # SECTION 5 — CHARGES & ENGAGEMENTS
    # ══════════════════════════════════════════════════════════════
    _section_sep()
    _section_header(5, "Charges & Engagements", "Crédits en cours et charges fixes mensuelles")

    st.markdown('<div class="sg-label">Crédits en cours</div>', unsafe_allow_html=True)

    s5a, s5b = st.columns(2)
    with s5a:
        credits_en_cours = st.radio("Avez-vous des crédits en cours ?", ["Non", "Oui"], horizontal=True, key="has_credits_radio")
    with s5b:
        charges_fixes_total = st.number_input("Charges fixes mensuelles (MAD)", 0, 100_000, 0, 100, key="charges_fixes_total_inp")

    mens_ext_total = 0
    if credits_en_cours == "Oui":
        mens_ext_total = st.number_input("Montant total des charges mensuelles pour ces crédits (MAD)", 0, 100_000, 0, 100, key="mens_ext_total_inp")

    if not is_immo:
        mode_regl = st.radio("Mode de prélèvement des échéances", ["Prélèvement bancaire", "Prélèvement à la source", "Autre"], horizontal=True, key="mode_regl")
    else:
        mode_regl = "Prélèvement bancaire"

    # ══════════════════════════════════════════════════════════════
    # SOUMISSION
    # ══════════════════════════════════════════════════════════════
    _section_sep()
    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    prof_valide = bool(type_emploi) and not type_emploi.startswith("__SEP_") and type_emploi != ""

    if not prof_valide:
        st.markdown("""
<div class="form-notice">
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
       stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/>
    <line x1="12" y1="16" x2="12.01" y2="16"/>
  </svg>
  Veuillez sélectionner une catégorie socioprofessionnelle (Section 3) pour continuer.
</div>""", unsafe_allow_html=True)

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    col_back, col_submit = st.columns([1, 3])
    with col_back:
        if st.button("← Retour à l'accueil", key="bb_elig_bot", use_container_width=True):
            st.session_state.page = "landing"
            st.rerun()

    with col_submit:
        if st.button("Soumettre le dossier pour analyse →", use_container_width=True, type="primary", disabled=not prof_valide, key="btn_submit_main"):
            _soumettre(
                age_calc, type_emploi, revenu, anc_sel,
                nb_charge_total + 1, tc, montant, duree, genre,
                mens_ext=float(mens_ext_total),
                relation="Première demande — Nouveau client",
                anc_bank_indispo=False,
                anc_bank_ans=None,
                cmc_cc=None,
                cmc_ep=None,
                soldes_3m=None,
                mode_regl=mode_regl,
                is_immo=is_immo,
                situation_fam=situation_fam,
            )

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)


# ── Logique de soumission ─────────────────────────────────────────
def _soumettre(age, type_emploi, revenu, anc_sel, foyer,
               tc, montant, duree, genre, mens_ext=0.0,
               relation="Première demande — Nouveau client",
               anc_bank_indispo=False, anc_bank_ans=None,
               cmc_cc=None, cmc_ep=None, soldes_3m=None,
               mode_regl="Prélèvement bancaire", is_immo=False,
               situation_fam="Célibataire"):

    if not (revenu > 0 and montant > 0):
        st.error(t("err_fields"))
        return

    pm_tuple = _COD_TO_GROUPS.get(type_emploi, ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"))
    csp_abb, prof_immo, prof_conso, act_conso = pm_tuple

    anc_map = {0: 0.5, 1: 2.0, 2: 4.0, 3: 8.0}
    aidx = t("f_ancs").index(anc_sel) - 1 if anc_sel in t("f_ancs") else 0
    anc = anc_map.get(max(0, aidx), 2.0)

    g = "M" if t("f_genres").index(genre) == 0 else "F"
    segment_val = "client_abb" if str(relation).startswith("Déjà") else "prospect"

    champs = {
        "age_ans": float(age),
        "revenu_mensuel_MAD": float(revenu),
        "anciennete_emploi_ans": anc,
        "anciennete_bancaire_ans": anc_bank_ans,
        "anciennete_bancaire_indisponible": anc_bank_indispo,
        "segment_client": segment_val,
        "CODE_GENDER": g,
        "csp_abb": csp_abb,
        "profession_groupe_immo": prof_immo,
        "profession_groupe_conso": prof_conso,
        "activite_groupe_conso": act_conso,
        "CNT_FAM_MEMBERS": int(foyer),
        "EXT_SOURCE_MEAN": 0.50,
        "SKIP_SCORE_1": 0.50,
        "SKIP_SCORE_2": 0.50,
        "flag_ext1_disponible": 0,
        "type_credit": tc,
        "montant_credit_mad": float(montant),
        "duree_credit_mois": int(duree),
        "mensualite_externe": float(mens_ext),
        "profession_cod": type_emploi,
        "situation_familiale": situation_fam,
        "cmc_3mois_cc_MAD": cmc_cc,
        "cmc_3mois_epargne_MAD": cmc_ep,
        "somme_soldes_3mois_MAD": soldes_3m,
        "mode_reglement": mode_regl,
    }

    with st.spinner(t("spinner")):
        sc = executer_scoring_complet(champs)

    did = st.session_state.get("form_dossier_num", f"ABB-2026-{random.randint(10000, 99999)}")
    sauvegarder_dossier(did, sc, champs)
    st.session_state.champs = champs
    st.session_state.scoring = sc
    st.session_state.dossier_id = did

    if "form_dossier_num" in st.session_state:
        del st.session_state["form_dossier_num"]

    st.session_state.page = "resultat"
    st.rerun()