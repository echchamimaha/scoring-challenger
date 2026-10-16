"""
pages/page_eligibilite.py — Dossier de demande de crédit Al Barid Bank
Formulaire complet enrichi — présentation jury bancaire
Refonte visuelle v2 : palette ivoire/doré, navigation multi-étapes (5 étapes)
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
_PROF_CODES  = [code for code, _ in _PROF_OPTIONS]

_SEP_KEYS = {"__SEP_G1": "sep_g1", "__SEP_G2": "sep_g2", "__SEP_G3": "sep_g3"}

def _get_prof_label(code: str) -> str:
    if code == "":
        return t("csp_placeholder")
    if code in _SEP_KEYS:
        return t(_SEP_KEYS[code])
    lang_labels = t("f_prof_labels")
    if isinstance(lang_labels, dict) and code in lang_labels:
        return lang_labels[code]
    return _PROF_LABELS.get(code, code)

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


def _render_progress(step: int, step_names: list) -> str:
    total = len(step_names)
    pct = int(step / total * 100)
    step_lbl = t("step_label").format(step=step, total=total)
    dots = ""
    for i, name in enumerate(step_names, 1):
        if i < step:
            cls, circle = "done", ""
        elif i == step:
            cls, circle = "active", str(i)
        else:
            cls, circle = "", str(i)
        dots += (
            f'<div class="prog-dot {cls}">'
            f'<div class="prog-dot-circle">{circle}</div>'
            f'<div class="prog-dot-label">{name}</div>'
            f'</div>'
        )
    return f"""
<div class="prog-wrap">
  <div class="prog-top">
    <span class="prog-step-label">{step_lbl}</span>
    <span class="prog-step-name">{step_names[step - 1]}</span>
  </div>
  <div class="prog-bar"><div class="prog-bar-fill" style="width:{pct}%"></div></div>
  <div class="prog-dots">{dots}</div>
</div>"""

_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Noto+Naskh+Arabic:wght@400;500;700&display=swap');

:root {
  --gold:        #C9A020;
  --gold-soft:   #D9BE63;
  --gold-2:      #E8C94A;
  --gold-line:   rgba(201,160,32,0.55);
  --gold-tint:   #FBF4DF;
  --cream:       #FAF7F1;
  --cream-2:     #FFFFFF;
  --ivory:       #FCFAF5;
  --beige:       #F4EEE2;
  --champagne:   #EFE7D6;
  --ink:         #2A2418;
  --ink-soft:    #6B5E47;
  --ink-mute:    #9A8E78;
  --line:        #E7E0D1;
  --line-strong: #DAD0BC;
  --line-soft:   #EFE9DC;
  --grad-gold:   linear-gradient(135deg,#E8C94A 0%,#C9A020 55%,#A37E10 100%);
  --grad-header: linear-gradient(135deg,#FCFAF5 0%,#F3EBDA 55%,#ECE0C9 100%);
  --shadow-sm:   0 1px 2px rgba(74,59,30,0.03),0 2px 10px rgba(120,100,50,0.04);
  --shadow-md:   0 6px 24px rgba(74,59,30,0.05),0 2px 8px rgba(120,100,50,0.04);
}

#MainMenu,header[data-testid="stHeader"],footer,
.stDeployButton,div[data-testid="stToolbar"]{display:none!important;}
.block-container{padding-top:48px!important;max-width:1100px!important;margin-left:auto!important;margin-right:auto!important;padding-left:32px!important;padding-right:32px!important;}

.form-wrapper{max-width:920px;margin:0 auto;padding:0 20px 80px;}

/* ── HERO CARD (clair) ── */
.hero-card{
  position:relative;overflow:hidden;border-radius:22px;
  background:var(--grad-header);
  padding:28px 34px;display:flex;align-items:center;
  justify-content:space-between;gap:24px;
  box-shadow:var(--shadow-md);border:1px solid var(--line);margin-bottom:8px;
}
.hero-card::after{content:'';position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--grad-gold);}
.hero-eyebrow{font-size:10.5px;font-weight:600;letter-spacing:.22em;text-transform:uppercase;color:var(--gold);display:flex;align-items:center;gap:10px;}
.hero-eyebrow::before{content:'';width:22px;height:1px;background:var(--gold-line);}
.hero-title{font-family:'Fraunces',serif;font-weight:500;font-size:28px;letter-spacing:-.01em;margin-top:8px;line-height:1.1;color:var(--ink);}
.hero-sub{font-size:12.5px;color:var(--ink-soft);margin-top:6px;letter-spacing:.02em;}
.hero-badge{text-align:right;background:rgba(255,255,255,.6);border:1px solid var(--line);border-radius:14px;padding:14px 20px;backdrop-filter:blur(6px);flex:none;}
.hero-badge .lab{font-size:9.5px;letter-spacing:.18em;text-transform:uppercase;color:var(--ink-mute);}
.hero-badge .num{font-family:'JetBrains Mono',monospace;font-size:20px;font-weight:600;color:var(--ink);margin-top:4px;}
.hero-badge .date{font-size:11px;color:var(--ink-mute);margin-top:6px;}

/* ── PROGRESS BAR ── */
.prog-wrap{background:#fff;border:1px solid var(--line);border-radius:18px;padding:18px 24px;margin-bottom:10px;box-shadow:var(--shadow-sm);}
.prog-top{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;}
.prog-step-label{font-size:11px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--gold);font-family:'Inter',sans-serif;}
.prog-step-name{font-family:'Fraunces',serif;font-size:15px;color:var(--ink-soft);}
.prog-bar{position:relative;height:6px;border-radius:999px;background:var(--beige);overflow:hidden;margin-bottom:14px;}
.prog-bar-fill{position:absolute;left:0;top:0;bottom:0;border-radius:999px;background:var(--grad-gold);}
.prog-dots{display:flex;justify-content:space-between;}
.prog-dot{display:flex;flex-direction:column;align-items:center;gap:6px;flex:1;}
.prog-dot-circle{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700;font-family:'Inter',sans-serif;background:var(--ivory);border:1.5px solid var(--line-strong);color:var(--ink-mute);}
.prog-dot.active .prog-dot-circle{border-color:var(--gold);color:var(--gold);box-shadow:0 0 0 4px rgba(201,160,32,.12);}
.prog-dot.done .prog-dot-circle{background:var(--grad-gold);border-color:transparent;color:#3E3018;}
.prog-dot-label{font-size:10px;font-weight:600;color:var(--ink-mute);text-align:center;max-width:120px;line-height:1.3;}
.prog-dot.active .prog-dot-label,.prog-dot.done .prog-dot-label{color:var(--ink-soft);}

/* ── SECTION HEADER ── */
.sec-head{display:flex;align-items:center;gap:16px;margin-bottom:28px;}
.sec-num{width:38px;height:38px;flex:none;border-radius:12px;background:var(--ivory);border:1.5px solid var(--gold-line);color:var(--gold);font-weight:700;font-size:15px;display:flex;align-items:center;justify-content:center;font-family:'Inter',sans-serif;}
.sec-title{font-family:'Fraunces',serif;font-weight:600;font-size:21px;color:var(--ink);line-height:1.15;}
.sec-sub{font-size:11.5px;color:var(--ink-mute);letter-spacing:.04em;margin-top:4px;}
.sec-line{flex:1;height:1px;background:linear-gradient(90deg,var(--line-strong),transparent);}

/* ── SUBGROUP ── */
.sg-label{font-size:10.5px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:var(--gold);margin-bottom:14px;padding-top:16px;border-top:1px dashed var(--line);}

/* ── NOTICE ── */
.form-notice{display:flex;align-items:center;gap:12px;padding:13px 18px;margin:16px 0;background:var(--gold-tint);border:1px solid var(--line-strong);border-left:3px solid var(--gold-soft);border-radius:13px;font-size:12.5px;font-weight:500;color:var(--ink-soft);}

/* ── LABELS ── */
.stSelectbox label,.stNumberInput label,.stSlider label,
.stDateInput label,.stTextInput label{
  font-size:13.5px!important;font-weight:600!important;
  color:var(--ink-soft)!important;letter-spacing:.01em!important;
  font-family:'Inter',sans-serif!important;
}
.stRadio>label{font-size:13.5px!important;font-weight:600!important;color:var(--ink-soft)!important;}
.stCaption,.stCaption p{font-size:11px!important;color:var(--ink-mute)!important;}

/* ── TEXT + NUMBER INPUTS ── */
.stTextInput>div>div>input,.stNumberInput input{
  background:var(--ivory)!important;border:1px solid var(--line-strong)!important;
  border-radius:13px!important;padding:13px 16px!important;
  font-size:13.5px!important;color:var(--ink)!important;
  box-shadow:var(--shadow-sm)!important;transition:border-color .18s,box-shadow .18s!important;
}
.stTextInput>div>div>input:focus,.stNumberInput input:focus{
  border-color:var(--gold)!important;box-shadow:0 0 0 4px rgba(201,160,32,.12)!important;
  background:#fff!important;outline:none!important;
}
button[data-testid="stNumberInputStepDown"],button[data-testid="stNumberInputStepUp"]{
  background:var(--ivory)!important;border-color:var(--line-strong)!important;
  color:var(--ink-soft)!important;border-radius:8px!important;transition:all .15s!important;
}
button[data-testid="stNumberInputStepDown"]:hover,button[data-testid="stNumberInputStepUp"]:hover{
  background:var(--grad-gold)!important;color:#3E3018!important;border-color:var(--gold)!important;
}

/* ── SELECT ── */
[data-testid="stSelectbox"] [data-baseweb="select"]>div:first-child{
  background:var(--ivory)!important;border:1px solid var(--line-strong)!important;
  border-radius:13px!important;box-shadow:var(--shadow-sm)!important;
}
[data-testid="stSelectbox"] [data-baseweb="select"]>div:first-child:focus-within{
  border-color:var(--gold)!important;box-shadow:0 0 0 4px rgba(201,160,32,.12)!important;
}

/* ── DATE INPUT ── */
[data-testid="stDateInput"] input{
  background:var(--ivory)!important;border:1px solid var(--line-strong)!important;
  border-radius:13px!important;font-size:13.5px!important;padding:13px 16px!important;
}

/* ── RADIO — SEGMENTED CONTROL ── */
[data-testid="stRadio"] div[role="radiogroup"]{
  display:flex!important;flex-direction:row!important;gap:4px!important;
  background:var(--beige)!important;border:1px solid var(--line-strong)!important;
  border-radius:13px!important;padding:5px!important;
  flex-wrap:nowrap!important;width:fit-content!important;
}
[data-testid="stRadio"] div[role="radiogroup"] label{
  padding:10px 18px!important;border-radius:10px!important;
  font-size:13px!important;font-weight:600!important;
  color:var(--ink-soft)!important;cursor:pointer!important;transition:all .18s!important;margin:0!important;
}
[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked){
  background:var(--cream-2)!important;color:var(--ink)!important;
  box-shadow:0 2px 8px rgba(201,160,32,.16)!important;
  border:1px solid var(--gold)!important;font-weight:700!important;
}
[data-testid="stRadio"] div[role="radiogroup"] input[type="radio"]{display:none!important;}

/* ── EXPANDER (démo) ── */
[data-testid="stExpander"] summary{
  background:var(--ivory)!important;border:1px dashed var(--line-strong)!important;
  border-radius:14px!important;font-size:12.5px!important;font-weight:600!important;
  color:var(--ink-soft)!important;transition:all .18s!important;padding:12px 18px!important;
}
[data-testid="stExpander"] summary:hover{border-color:var(--gold-line)!important;background:var(--gold-tint)!important;}

/* ── GHOST BUTTONS (retour, précédent) ── */
div[class*="st-key-bb_elig_top"] button,
div[class*="st-key-btn_prev"] button{
  background:var(--cream-2)!important;border:1px solid var(--line-strong)!important;
  color:var(--ink-soft)!important;font-weight:700!important;font-size:13px!important;
  border-radius:14px!important;box-shadow:var(--shadow-sm)!important;transition:all .18s!important;
}
div[class*="st-key-bb_elig_top"] button:hover,
div[class*="st-key-btn_prev"] button:hover{
  border-color:var(--gold-line)!important;color:var(--ink)!important;transform:translateY(-1px)!important;
}

/* ── PRIMARY BUTTONS (suivant, soumettre) ── */
div[class*="st-key-btn_next"] button,
div[class*="st-key-btn_submit_main"] button{
  background:var(--grad-gold)!important;color:#3E3018!important;border:none!important;
  font-weight:700!important;font-size:13.5px!important;border-radius:14px!important;
  box-shadow:0 8px 22px rgba(201,160,32,.28)!important;letter-spacing:.01em!important;
  transition:transform .2s ease,box-shadow .2s ease!important;
}
div[class*="st-key-btn_next"] button:hover,
div[class*="st-key-btn_submit_main"] button:hover{
  transform:translateY(-1px)!important;box-shadow:0 12px 30px rgba(201,160,32,.38)!important;
}
div[class*="st-key-btn_submit_main"] button:disabled{opacity:.5!important;transform:none!important;}

/* ── DÉMO BUTTONS ── */
div[class*="st-key-da"] button,div[class*="st-key-dalt"] button,div[class*="st-key-dr"] button{
  background:var(--ivory)!important;border:1px solid var(--line-strong)!important;
  color:var(--ink-soft)!important;font-weight:600!important;border-radius:12px!important;
  box-shadow:var(--shadow-sm)!important;transition:all .18s!important;
}
div[class*="st-key-da"] button:hover,div[class*="st-key-dalt"] button:hover,div[class*="st-key-dr"] button:hover{
  border-color:var(--gold-line)!important;color:var(--ink)!important;
}

/* ── SLIDER ── */
.stSlider [data-baseweb="slider"] [data-testid="stSliderThumb"]{
  background:var(--grad-gold)!important;border:3px solid #fff!important;
  box-shadow:0 2px 8px rgba(201,160,32,.35)!important;
}
[data-testid="stSlider"] div[class*="StyledThumb"]{background:var(--grad-gold)!important;}

/* ── NAV SEPARATOR ── */
.step-nav-sep{height:1px;background:var(--line-soft);margin:4px 0 20px;}

.stButton>button{font-family:'Inter',sans-serif!important;}
"""

# ── Page principale ───────────────────────────────────────────────
def page_eligibilite(engines: dict):
    render_header()
    st.markdown(f"<style>{_CSS}</style>", unsafe_allow_html=True)

    # Init step state
    if "form_dossier_num" not in st.session_state:
        st.session_state.form_dossier_num = f"ABB-2026-{random.randint(10000, 99999)}"
        st.session_state.form_step = 1
    elif "form_step" not in st.session_state:
        st.session_state.form_step = 1

    step       = st.session_state.form_step
    dossier_num = st.session_state.form_dossier_num
    today_str  = datetime.date.today().strftime("%d / %m / %Y")
    _today     = datetime.date.today()

    # _form_data is a plain dict (never cleared by Streamlit's widget management)
    # used to persist numeric/date values across step changes.
    if "_form_data" not in st.session_state:
        st.session_state["_form_data"] = {}
    _fd = st.session_state["_form_data"]

    def _fv(key, default=0):
        """Read from _form_data backup first, then session_state, then default."""
        return _fd.get(key, st.session_state.get(key, default))

    st.markdown("<div class='form-wrapper'>", unsafe_allow_html=True)

    # ── HERO CARD (clair) ────────────────────────────────────────
    st.markdown(f"""
<div class="hero-card">
  <div style="position:relative;z-index:2;">
    <div class="hero-eyebrow">{t('hero_eyebrow')}</div>
    <div class="hero-title">{t('hero_title')}</div>
    <div class="hero-sub">{t('hero_sub')}</div>
  </div>
  <div class="hero-badge">
    <div class="lab">{t('hero_dossier')}</div>
    <div class="num">{dossier_num}</div>
    <div class="date">{today_str}</div>
  </div>
</div>""", unsafe_allow_html=True)

    # ── DÉMO + RETOUR ────────────────────────────────────────────
    with st.expander(t("demo_expander"), expanded=False):
        st.caption(t("demo_caption"))
        d1, d2, d3 = st.columns(3)
        with d1:
            if st.button(t("demo_accord_btn"), key="da", use_container_width=True):
                _lancer_demo("ACCORD")
        with d2:
            if st.button(t("demo_alerte_btn"), key="dalt", use_container_width=True):
                _lancer_demo("ALERTE")
        with d3:
            if st.button(t("demo_refuse_btn"), key="dr", use_container_width=True):
                _lancer_demo("REFUSE")

    if st.button(t("btn_back"), key="bb_elig_top"):
        st.session_state.page = "landing"
        st.rerun()

    # ── PROGRESS BAR ─────────────────────────────────────────────
    _step_names = t("step_names")
    if not isinstance(_step_names, list) or len(_step_names) < 5:
        _step_names = ["Projet de Financement", "Identité & Situation", "Activité Professionnelle", "Revenus & Ressources", "Charges & Engagements"]
    st.markdown(_render_progress(step, _step_names), unsafe_allow_html=True)

    # ── Validation CSP (cross-step) ───────────────────────────────
    # _fd["_emploi_saved"] is set explicitly when step 3 renders, so it
    # survives even when the emploi_sel widget is not on screen.
    _type_emploi_cur = _fd.get("_emploi_saved", st.session_state.get("emploi_sel", ""))
    prof_valide = bool(_type_emploi_cur) and not _type_emploi_cur.startswith("__SEP_") and _type_emploi_cur != ""

    # ── CONTENU DE L'ÉTAPE ───────────────────────────────────────
    st.markdown('<div style="background:rgba(255,255,255,0.86);border:1px solid #E7E0D1;border-radius:22px;box-shadow:0 6px 24px rgba(74,59,30,0.05);overflow:hidden;margin-bottom:4px;">', unsafe_allow_html=True)
    st.markdown('<div style="padding:40px 42px 32px;">', unsafe_allow_html=True)

    if step == 1:
        _sn1 = t("step_names")
        _s1_title = _sn1[0] if isinstance(_sn1, list) and _sn1 else "Projet de Financement"
        _section_header(1, _s1_title, t("f_credit") + " & " + t("f_montant"))

        _credits_list = [x for x in t("f_credits") if x]
        _saved_tc = _fv("tc_outer", _credits_list[0] if _credits_list else "")
        if "tc_outer" not in st.session_state:
            st.session_state["tc_outer"] = _saved_tc if _saved_tc in _credits_list else (_credits_list[0] if _credits_list else "")
        tc_sel = st.radio(t("f_credit"), _credits_list, horizontal=True, key="tc_outer")
        _fd["tc_outer"] = tc_sel
        is_immo = (_credits_list.index(tc_sel) == 0) if tc_sel in _credits_list else False
        tc = "immobilier" if is_immo else "consommation"

        s1a, s1b = st.columns(2)
        with s1a:
            _montant_v = int(_fv("montant_inp", 0) or 0)
            _montant_v = st.number_input(t("montant_demande_inp"), 0, 2_000_000 if is_immo else 500_000,
                                          value=_montant_v, step=5_000, key="montant_inp")
            _fd["montant_inp"] = _montant_v
        with s1b:
            _apport_v = int(_fv("apport_inp", 0) or 0)
            _apport_v = st.number_input(t("apport_inp_label"), 0, 5_000_000,
                                         value=_apport_v, step=5_000, key="apport_inp")
            _fd["apport_inp"] = _apport_v

        s1c, s1d = st.columns(2)
        with s1c:
            _duree_default = int(_fv("duree_slider", 60 if is_immo else 36) or 36)
            duree = st.slider(t("duree_inp_label"), 6, 300 if is_immo else 84,
                               value=_duree_default, key="duree_slider")
            _fd["duree_slider"] = duree
            annees = duree // 12
            mois_r = duree % 12
            _lang_now = st.session_state.get("lang", "FR")
            if _lang_now == "AR":
                duree_label = f"{annees} سنة" + (f" {mois_r} شهر" if mois_r else "")
            elif _lang_now == "EN":
                duree_label = f"{annees} yr{'s' if annees != 1 else ''}" + (f" {mois_r} mo." if mois_r else "")
            else:
                duree_label = f"{annees} an{'s' if annees > 1 else ''}" + (f" {mois_r} mois" if mois_r else "")
            st.caption(t("duree_caption").format(label=duree_label))
        with s1d:
            if is_immo:
                _vbien_v = int(_fv("valeur_bien_inp", 0) or 0)
                valeur_bien = st.number_input(t("f_valeur_bien"), 0, 10_000_000,
                                               value=_vbien_v, step=10_000, key="valeur_bien_inp")
                _fd["valeur_bien_inp"] = valeur_bien
                if valeur_bien > 0 and _montant_v > 0:
                    quotite = _montant_v / valeur_bien * 100
                    st.caption(t("ltv_caption").format(pct=quotite))
            else:
                _OBJETS = t("f_objets")
                if not isinstance(_OBJETS, list):
                    _OBJETS = ["— Sélectionner l'objet —"]
                _saved_objet = _fv("objet_conso_idx", 0)
                objet_conso_v = st.selectbox(t("objet_financement"), _OBJETS, index=min(int(_saved_objet), len(_OBJETS)-1), key="objet_conso")
                _fd["objet_conso_idx"] = _OBJETS.index(objet_conso_v) if objet_conso_v in _OBJETS else 0
                _fd["objet_conso"] = objet_conso_v

        if _montant_v <= 0:
            st.markdown(f"""
<div class="form-notice">
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
       stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/>
    <line x1="12" y1="16" x2="12.01" y2="16"/>
  </svg>
  {t('err_montant_inp')}
</div>""", unsafe_allow_html=True)

    elif step == 2:
        _sn2 = t("step_names")
        _s2_title = _sn2[1] if isinstance(_sn2, list) and len(_sn2) > 1 else "Identité & Situation"
        _section_header(2, _s2_title, t("ville_label") + " · " + t("date_naiss_label"))

        s2a, s2b = st.columns(2)
        with s2a:
            _saved_nom = _fv("nom_prenom_inp", "")
            nom_prenom_v = st.text_input(t("nom_prenom_label"), value=_saved_nom, placeholder=t("nom_prenom_ph"), key="nom_prenom_inp")
            _fd["nom_prenom_inp"] = nom_prenom_v
        with s2b:
            _saved_ville = _fv("ville_inp", "")
            ville_v = st.text_input(t("ville_label"), value=_saved_ville, placeholder=t("ville_ph"), key="ville_inp")
            _fd["ville_inp"] = ville_v

        s2c, s2d = st.columns(2)
        with s2c:
            _max_naiss = _today.replace(year=_today.year - 18)
            _min_naiss = _today.replace(year=_today.year - 70)
            _def_naiss = _today.replace(year=_today.year - 35)
            _saved_naiss = _fv("date_naiss_inp", _def_naiss)
            if not isinstance(_saved_naiss, datetime.date):
                _saved_naiss = _def_naiss
            date_naissance = st.date_input(t("date_naiss_label"), value=_saved_naiss,
                                            min_value=_min_naiss, max_value=_max_naiss, key="date_naiss_inp")
            _fd["date_naiss_inp"] = date_naissance
            age_calc = round((_today - date_naissance).days / 365.25, 1)
            st.caption(t("age_calcule").format(n=int(age_calc)))
        with s2d:
            _genres = t("f_genres")
            _saved_genre_idx = int(_fv("genre_radio_idx", 0) or 0)
            _saved_genre = _genres[_saved_genre_idx] if _saved_genre_idx < len(_genres) else _genres[0]
            if "genre_radio" not in st.session_state:
                st.session_state["genre_radio"] = _saved_genre
            genre_v = st.radio(t("f_genre"), _genres, horizontal=True, key="genre_radio")
            _fd["genre_radio"] = genre_v
            _fd["genre_radio_idx"] = _genres.index(genre_v) if genre_v in _genres else 0

        s2h, s2i = st.columns(2)
        with s2h:
            _saved_contact = _fv("contact_inp", "")
            contact_v = st.text_input(
                "Téléphone ou Email *",
                value=_saved_contact,
                placeholder="Ex: 06 12 34 56 78 ou exemple@email.com",
                key="contact_inp",
            )
            _fd["contact_inp"] = contact_v

        if not contact_v.strip():
            st.markdown(f"""
<div class="form-notice">
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
       stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/>
    <line x1="12" y1="16" x2="12.01" y2="16"/>
  </svg>
  Veuillez indiquer un numéro de téléphone ou une adresse email.
</div>""", unsafe_allow_html=True)
        s2e, s2f, s2g = st.columns(3)
        with s2e:
            _SITSF = t("f_sits_form")
            if not isinstance(_SITSF, list) or not _SITSF:
                _SITSF = ["Célibataire", "Marié(e)", "Divorcé(e)", "Veuf / Veuve"]
            _saved_sit_idx = int(_fv("sit_fam_idx", 0) or 0)
            _saved_sit = _SITSF[_saved_sit_idx] if _saved_sit_idx < len(_SITSF) else _SITSF[0]
            if "sit_fam" not in st.session_state:
                st.session_state["sit_fam"] = _saved_sit
            sit_fam_v = st.selectbox(t("sit_fam_label"), _SITSF, key="sit_fam")
            _fd["sit_fam"] = sit_fam_v
            _fd["sit_fam_idx"] = _SITSF.index(sit_fam_v) if sit_fam_v in _SITSF else 0
        with s2f:
            _nb_enf_v = int(_fv("nb_enfants", 0) or 0)
            _nb_enf_v = st.number_input(t("nb_enfants_label"), 0, 15, value=_nb_enf_v, step=1, key="nb_enfants")
            _fd["nb_enfants"] = _nb_enf_v
        with s2g:
            _nb_aut_v = int(_fv("nb_autres_charge", 0) or 0)
            _nb_aut_v = st.number_input(t("nb_autres_label"), 0, 10, value=_nb_aut_v, step=1, key="nb_autres_charge")
            _fd["nb_autres_charge"] = _nb_aut_v

    elif step == 3:
        _sn3 = t("step_names")
        _s3_title = _sn3[2] if isinstance(_sn3, list) and len(_sn3) > 2 else "Activité Professionnelle"
        _section_header(3, _s3_title, t("employeur_label"))

        s3a, s3b = st.columns([3, 2])
        with s3a:
            _saved_emp = _fd.get("_emploi_saved", "")
            if "emploi_sel" not in st.session_state and _saved_emp in _PROF_CODES:
                st.session_state["emploi_sel"] = _saved_emp
            _emp_v = st.selectbox(t("csp_label"), options=_PROF_CODES,
                                   format_func=_get_prof_label, key="emploi_sel")
            _fd["_emploi_saved"] = _emp_v
        with s3b:
            _CONTRATS = t("f_contrats")
            if not isinstance(_CONTRATS, list) or not _CONTRATS:
                _CONTRATS = ["CDI — Contrat à durée indéterminée"]
            _saved_contrat_idx = int(_fv("contrat_sel_idx", 0) or 0)
            _saved_contrat = _CONTRATS[_saved_contrat_idx] if _saved_contrat_idx < len(_CONTRATS) else _CONTRATS[0]
            if "contrat_sel" not in st.session_state:
                st.session_state["contrat_sel"] = _saved_contrat
            contrat_v = st.selectbox(t("contrat_label"), _CONTRATS, key="contrat_sel")
            _fd["contrat_sel"] = contrat_v
            _fd["contrat_sel_idx"] = _CONTRATS.index(contrat_v) if contrat_v in _CONTRATS else 0

        s3c, s3d = st.columns(2)
        with s3c:
            _ancs = t("f_ancs")
            _saved_anc_idx = int(_fv("anc_sel_idx", 0) or 0)
            _saved_anc = _ancs[_saved_anc_idx] if isinstance(_ancs, list) and _saved_anc_idx < len(_ancs) else (_ancs[0] if isinstance(_ancs, list) else "")
            if "anc_sel" not in st.session_state:
                st.session_state["anc_sel"] = _saved_anc
            anc_sel_v = st.selectbox(t("anc_emploi_label"), _ancs, key="anc_sel")
            _fd["anc_sel"] = anc_sel_v
            _fd["anc_sel_idx"] = _ancs.index(anc_sel_v) if isinstance(_ancs, list) and anc_sel_v in _ancs else 0
        with s3d:
            _saved_emp_name = _fv("employeur_inp", "")
            employeur_v = st.text_input(t("employeur_label"), value=_saved_emp_name, placeholder=t("employeur_ph"), key="employeur_inp")
            _fd["employeur_inp"] = employeur_v

        _SECTEURS = t("f_secteurs")
        if not isinstance(_SECTEURS, list) or not _SECTEURS:
            _SECTEURS = ["Administration publique & Collectivités"]
        _saved_sect_idx = int(_fv("secteur_inp_idx", 0) or 0)
        _saved_sect = _SECTEURS[_saved_sect_idx] if _saved_sect_idx < len(_SECTEURS) else _SECTEURS[0]
        if "secteur_inp" not in st.session_state:
            st.session_state["secteur_inp"] = _saved_sect
        secteur_v = st.selectbox(t("secteur_label"), _SECTEURS, key="secteur_inp")
        _fd["secteur_inp"] = secteur_v
        _fd["secteur_inp_idx"] = _SECTEURS.index(secteur_v) if secteur_v in _SECTEURS else 0

        _emp_now = _fd.get("_emploi_saved", st.session_state.get("emploi_sel", ""))
        _pv_now = bool(_emp_now) and not _emp_now.startswith("__SEP_") and _emp_now != ""
        if not _pv_now:
            st.markdown(f"""
<div class="form-notice">
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
       stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/>
    <line x1="12" y1="16" x2="12.01" y2="16"/>
  </svg>
  {t('err_csp_continue')}
</div>""", unsafe_allow_html=True)

    elif step == 4:
        _sn4 = t("step_names")
        _s4_title = _sn4[3] if isinstance(_sn4, list) and len(_sn4) > 3 else "Revenus & Ressources"
        _section_header(4, _s4_title, t("revenu_net_label"))

        s4a, s4b = st.columns(2)
        with s4a:
            _revenu_v = int(_fv("revenu_inp", 0) or 0)
            _revenu_v = st.number_input(
                t("revenu_net_label"), 0, 200_000,
                value=_revenu_v, step=500,
                key="revenu_inp",
                help=t("revenu_help"),
            )
            _fd["revenu_inp"] = _revenu_v
        with s4b:
            _rev_opts = [t("f_non"), t("f_oui")]
            _saved_autres_rev_idx = int(_fv("autres_revenus_radio_idx", 0) or 0)
            _saved_autres_rev = _rev_opts[_saved_autres_rev_idx] if _saved_autres_rev_idx < len(_rev_opts) else _rev_opts[0]
            if "autres_revenus_radio" not in st.session_state:
                st.session_state["autres_revenus_radio"] = _saved_autres_rev
            autres_revenus = st.radio(
                t("autres_revenus_q"),
                _rev_opts, horizontal=True, key="autres_revenus_radio"
            )
            _fd["autres_revenus_radio"] = autres_revenus
            _fd["autres_revenus_radio_idx"] = _rev_opts.index(autres_revenus) if autres_revenus in _rev_opts else 0

        if autres_revenus == t("f_oui"):
            _autres_rev_v = int(_fv("autres_revenus_montant_inp", 0) or 0)
            _autres_rev_v = st.number_input(
                t("autres_revenus_montant"), 0, 100_000,
                value=_autres_rev_v, step=500,
                key="autres_revenus_montant_inp",
                help=t("autres_revenus_help"),
            )
            _fd["autres_revenus_montant_inp"] = _autres_rev_v

        if _revenu_v <= 0:
            st.markdown(f"""
<div class="form-notice">
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
       stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/>
    <line x1="12" y1="16" x2="12.01" y2="16"/>
  </svg>
  {t('err_revenu_inp')}
</div>""", unsafe_allow_html=True)

    elif step == 5:
        _sn5 = t("step_names")
        _s5_title = _sn5[4] if isinstance(_sn5, list) and len(_sn5) > 4 else "Charges & Engagements"
        _section_header(5, _s5_title, t("charges_fixes_label"))

        st.markdown(f'<div class="sg-label">{t("credits_en_cours")}</div>', unsafe_allow_html=True)

        _cred_opts5 = [t("f_non"), t("f_oui")]
        s5a, s5b = st.columns(2)
        with s5a:
            _saved_credits_idx = int(_fv("has_credits_radio_idx", 0) or 0)
            _saved_credits = _cred_opts5[_saved_credits_idx] if _saved_credits_idx < len(_cred_opts5) else _cred_opts5[0]
            if "has_credits_radio" not in st.session_state:
                st.session_state["has_credits_radio"] = _saved_credits
            credits_en_cours = st.radio(t("has_credits_q"), _cred_opts5, horizontal=True, key="has_credits_radio")
            _fd["has_credits_radio"] = credits_en_cours
            _fd["has_credits_radio_idx"] = _cred_opts5.index(credits_en_cours) if credits_en_cours in _cred_opts5 else 0
        with s5b:
            _charges_v = int(_fv("charges_fixes_total_inp", 0) or 0)
            _charges_v = st.number_input(t("charges_fixes_label"), 0, 100_000,
                                          value=_charges_v, step=100, key="charges_fixes_total_inp")
            _fd["charges_fixes_total_inp"] = _charges_v

        if credits_en_cours == t("f_oui"):
            _mens_v = int(_fv("mens_ext_total_inp", 0) or 0)
            _mens_v = st.number_input(t("mens_ext_total_label"), 0, 100_000,
                                       value=_mens_v, step=100, key="mens_ext_total_inp")
            _fd["mens_ext_total_inp"] = _mens_v

        _tc_sel_now = _fd.get("tc_outer", st.session_state.get("tc_outer"))
        _credits_list_now = [x for x in t("f_credits") if x]
        _is_immo_now = (_credits_list_now.index(_tc_sel_now) == 0) if _tc_sel_now in _credits_list_now else False
        if not _is_immo_now:
            _mode_opts = t("f_mode_prel")
            if not isinstance(_mode_opts, list) or not _mode_opts:
                _mode_opts = ["Prélèvement bancaire", "Prélèvement à la source", "Autre"]
            _saved_mode_idx = int(_fv("mode_regl_idx", 0) or 0)
            _saved_mode = _mode_opts[_saved_mode_idx] if _saved_mode_idx < len(_mode_opts) else _mode_opts[0]
            if "mode_regl" not in st.session_state:
                st.session_state["mode_regl"] = _saved_mode
            mode_regl_v = st.radio(t("mode_prel_label"), _mode_opts, horizontal=True, key="mode_regl")
            _fd["mode_regl"] = mode_regl_v
            _fd["mode_regl_idx"] = _mode_opts.index(mode_regl_v) if mode_regl_v in _mode_opts else 0

        if not prof_valide:
            st.markdown(f"""
<div class="form-notice">
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
       stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/>
    <line x1="12" y1="16" x2="12.01" y2="16"/>
  </svg>
  {t('err_csp_submit')}
</div>""", unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)  # close padding div

    # ── NAVIGATION ───────────────────────────────────────────────
    st.markdown('<div style="border-top:1px solid #EFE9DC;background:linear-gradient(180deg,transparent,rgba(244,238,226,.35));padding:22px 42px 30px;">', unsafe_allow_html=True)

    _step_now = st.session_state.form_step
    _emp_step3 = _fd.get("_emploi_saved", st.session_state.get("emploi_sel", ""))
    _pv_step3 = bool(_emp_step3) and not _emp_step3.startswith("__SEP_") and _emp_step3 != ""
    _montant_now = int(_fd.get("montant_inp", st.session_state.get("montant_inp", 0)) or 0)
    _revenu_now  = int(_fd.get("revenu_inp",  st.session_state.get("revenu_inp",  0)) or 0)
    _contact_now = str(_fd.get("contact_inp", st.session_state.get("contact_inp", "")) or "").strip()

    # ── Champs obligatoires additionnels (verrouillage navigation) ──
    _tc_nav = _fd.get("tc_outer", st.session_state.get("tc_outer"))
    _credits_list_nav = [x for x in t("f_credits") if x]
    _is_immo_nav = (_credits_list_nav.index(_tc_nav) == 0) if _tc_nav in _credits_list_nav else False
    _valeur_bien_now = int(_fd.get("valeur_bien_inp", st.session_state.get("valeur_bien_inp", 0)) or 0)

    _nom_prenom_now = str(_fd.get("nom_prenom_inp", st.session_state.get("nom_prenom_inp", "")) or "").strip()
    _ville_now      = str(_fd.get("ville_inp", st.session_state.get("ville_inp", "")) or "").strip()

    _CONTRATS_nav = t("f_contrats")
    _contrat_now  = _fd.get("contrat_sel", st.session_state.get("contrat_sel", ""))
    _contrat_ok   = bool(_contrat_now) and (not isinstance(_CONTRATS_nav, list) or not _CONTRATS_nav or _contrat_now != _CONTRATS_nav[0])

    _anc_now = _fd.get("anc_sel", st.session_state.get("anc_sel", ""))
    _anc_ok  = bool(_anc_now)

    _SECTEURS_nav = t("f_secteurs")
    _secteur_now  = _fd.get("secteur_inp", st.session_state.get("secteur_inp", ""))
    _secteur_ok   = bool(_secteur_now) and (not isinstance(_SECTEURS_nav, list) or not _SECTEURS_nav or _secteur_now != _SECTEURS_nav[0])

    _charges_now = int(_fd.get("charges_fixes_total_inp", st.session_state.get("charges_fixes_total_inp", 0)) or 0)

    nav_col_l, nav_col_r = st.columns([1, 2])
    with nav_col_l:
        if _step_now > 1:
            if st.button(t("btn_prev"), key="btn_prev", use_container_width=True):
                st.session_state.form_step -= 1
                st.rerun()
    with nav_col_r:
        if _step_now < 5:
            _next_disabled = (
                (_step_now == 1 and (_montant_now <= 0 or (_is_immo_nav and _valeur_bien_now <= 0))) or
                (_step_now == 2 and (not _contact_now or not _nom_prenom_now or not _ville_now)) or
                (_step_now == 3 and (not _pv_step3 or not _contrat_ok or not _anc_ok or not _secteur_ok)) or
                (_step_now == 4 and _revenu_now <= 0)
            )
            if st.button(t("btn_next"), key="btn_next", use_container_width=True, disabled=_next_disabled):
                st.session_state.form_step += 1
                st.rerun()
        else:
            if st.button(
                t("btn_soumettre"),
                use_container_width=True, type="primary",
                disabled=(not prof_valide or _charges_now <= 0), key="btn_submit_main"
            ):
                _submit_from_session_state(_today)

    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)  # close form card

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)  # close form-wrapper


# ── Lecture session_state → soumission ───────────────────────────
def _submit_from_session_state(_today: datetime.date):
    _fd_sub = st.session_state.get("_form_data", {})

    def _sv(key, default):
        return _fd_sub.get(key, st.session_state.get(key, default))

    _credits_list = [x for x in t("f_credits") if x]
    _tc_sel = _sv("tc_outer", _credits_list[0] if _credits_list else "")
    _is_immo = (_credits_list.index(_tc_sel) == 0) if _tc_sel in _credits_list else False
    _tc = "immobilier" if _is_immo else "consommation"

    _def_naiss = _today.replace(year=_today.year - 35)
    _date_naiss = _sv("date_naiss_inp", _def_naiss)
    if not isinstance(_date_naiss, datetime.date):
        _date_naiss = _def_naiss
    _age_calc = round((_today - _date_naiss).days / 365.25, 1)

    # _emploi_saved is the non-widget backup for CSP (set when step 3 renders)
    _type_emploi   = _fd_sub.get("_emploi_saved") or st.session_state.get("emploi_sel", "")
    _revenu        = float(_sv("revenu_inp", 0) or 0)
    _anc_sel       = _sv("anc_sel", t("f_ancs")[0] if t("f_ancs") else "")
    _nb_enfants    = int(_sv("nb_enfants", 0) or 0)
    _contact       = str(_sv("contact_inp", "") or "").strip()
    _nb_autres     = int(_sv("nb_autres_charge", 0) or 0)
    _montant       = float(_sv("montant_inp", 0) or 0)
    _duree         = int(_sv("duree_slider", 60) or 60)
    _genre_idx     = int(_fd_sub.get("genre_radio_idx", 0) or 0)
    _genre         = _sv("genre_radio", t("f_genres")[0])
    _sit_idx       = int(_fd_sub.get("sit_fam_idx", 0) or 0)
    _sits_fr       = ["Célibataire", "Marié(e)", "Divorcé(e)", "Veuf / Veuve"]
    _situation_fam = _sits_fr[_sit_idx] if _sit_idx < len(_sits_fr) else "Célibataire"
    _has_credits_idx = int(_fd_sub.get("has_credits_radio_idx", 0) or 0)
    _has_credits   = _sv("has_credits_radio", t("f_non"))
    _mens_ext      = float(_sv("mens_ext_total_inp", 0) or 0) if _has_credits_idx == 1 else 0.0
    _mode_regl_idx = int(_fd_sub.get("mode_regl_idx", 0) or 0)
    _mode_prel_fr  = ["Prélèvement bancaire", "Prélèvement à la source", "Autre"]
    _mode_regl     = _mode_prel_fr[_mode_regl_idx] if not _is_immo and _mode_regl_idx < len(_mode_prel_fr) else "Prélèvement bancaire"

    _soumettre(
        _age_calc, _type_emploi, _revenu, _anc_sel,
        _nb_enfants + _nb_autres + 1, _tc, _montant, _duree, _genre,
        mens_ext=_mens_ext,
        relation="Première demande — Nouveau client",
        anc_bank_indispo=False,
        anc_bank_ans=None,
        cmc_cc=None,
        cmc_ep=None,
        soldes_3m=None,
        mode_regl=_mode_regl,
        is_immo=_is_immo,
        situation_fam=_situation_fam,
        contact=_contact,
    )

# ── Logique de soumission ─────────────────────────────────────────
def _soumettre(age, type_emploi, revenu, anc_sel, foyer,
               tc, montant, duree, genre, mens_ext=0.0,
               relation="Première demande — Nouveau client",
               anc_bank_indispo=False, anc_bank_ans=None,
               cmc_cc=None, cmc_ep=None, soldes_3m=None,
               mode_regl="Prélèvement bancaire", is_immo=False,
               situation_fam="Célibataire", contact=""):

    if not (revenu > 0 and montant > 0):
        st.error(t("err_fields"))
        return

    pm_tuple = _COD_TO_GROUPS.get(type_emploi, ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"))
    csp_abb, prof_immo, prof_conso, act_conso = pm_tuple

    anc_map = {0: 0.5, 1: 2.0, 2: 4.0, 3: 8.0}
    aidx = t("f_ancs").index(anc_sel) - 1 if anc_sel in t("f_ancs") else 0
    anc = anc_map.get(max(0, aidx), 2.0)

    _glist = t("f_genres")
    g = "M" if (genre not in _glist or _glist.index(genre) == 0) else "F"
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
        "contact": contact,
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

    # Snapshot des valeurs saisies pour restauration via Resimuler
    st.session_state["_submitted_form_data"] = dict(st.session_state.get("_form_data", {}))

    if "form_dossier_num" in st.session_state:
        del st.session_state["form_dossier_num"]
    if "form_step" in st.session_state:
        del st.session_state["form_step"]

    st.session_state.page = "resultat"
    st.rerun()
