"""ui_c/styles_c.py — CSS Interface Conseiller (thème professionnel navy/blanc)"""
import streamlit as st

def inject_css_conseiller():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500&family=IBM+Plex+Mono:wght@400&display=swap');

/* ── Reset ── */
#MainMenu, footer, .stDeployButton { display:none!important; }
.stApp { background:#F4F5F7!important; font-family:'DM Sans',sans-serif; }
.block-container { padding:0!important; max-width:100%!important; }

/* ── Topbar conseiller ── */
.c-topbar {
  background:#1E2A3A;
  padding:12px 32px;
  display:flex; align-items:center; justify-content:space-between;
  position:sticky; top:0; z-index:999;
  box-shadow: 0 2px 12px rgba(0,0,0,0.15);
}
.c-topbar-logo { color:#C49A2C; font-size:16px; font-weight:500; letter-spacing:0.05em; }
.c-topbar-user { color:#B0BEC5; font-size:13px; display:flex; align-items:center; gap:12px; }
.c-topbar-badge {
  background:#C49A2C; color:#fff; border-radius:12px;
  padding:2px 10px; font-size:11px; font-weight:700;
}

/* ── Cards métriques ── */
.c-metric { background:#fff; border:1px solid #E8ECF0; border-radius:12px; padding:18px 20px; }
.c-metric-val { font-size:2rem; font-weight:700; color:#1E2A3A; line-height:1.1; }
.c-metric-lbl { font-size:12px; color:#7A8899; margin-top:4px; }

/* ── Badges décision ── */
.badge-accord  { background:#E6F9F0; color:#0A7540; border:1px solid #27AE60; padding:4px 12px; border-radius:20px; font-size:12px; font-weight:500; }
.badge-alerte  { background:#FFF8E1; color:#B45309; border:1px solid #F59E0B; padding:4px 12px; border-radius:20px; font-size:12px; font-weight:500; }
.badge-refuse  { background:#FEE2E2; color:#991B1B; border:1px solid #EF4444; padding:4px 12px; border-radius:20px; font-size:12px; font-weight:500; }
.badge-attente { background:#EEF2FF; color:#3730A3; border:1px solid #818CF8; padding:4px 12px; border-radius:20px; font-size:12px; font-weight:500; }

/* ── Tableau dossiers ── */
.c-table { width:100%; border-collapse:collapse; font-size:14px; }
.c-table th { background:#1E2A3A; color:#B0BEC5; padding:10px 14px; text-align:left; font-weight:500; font-size:12px; letter-spacing:0.04em; }
.c-table td { padding:11px 14px; border-bottom:1px solid #EEF1F4; color:#1E2A3A; }
.c-table tr:hover td { background:#F8F9FB; cursor:pointer; }

/* ── Section détail ── */
.c-section { background:#fff; border:1px solid #E8ECF0; border-radius:12px; padding:24px; margin-bottom:16px; }
.c-section-title { font-size:14px; font-weight:500; color:#1E2A3A; margin-bottom:16px; padding-bottom:10px; border-bottom:1px solid #EEF1F4; display:flex; align-items:center; gap:8px; }

/* ── Décision boutons ── */
div[data-testid="stButton"] button[kind="primary"] {
  background:#1E2A3A!important; color:#fff!important; border-radius:8px!important;
}

/* ── Onglets Streamlit ── */
div[data-testid="stTabs"] button {
  font-size:13px!important;
  font-family:'DM Sans',sans-serif!important;
}

/* ── Chat bulles ── */
.cc-bot  { background:#EEF2FF; border-radius:12px 12px 12px 3px; padding:10px 14px; font-size:13px; max-width:85%; margin-bottom:8px; color:#1E2A3A; }
.cc-user { background:#1E2A3A; color:#fff; border-radius:12px 12px 3px 12px; padding:10px 14px; font-size:13px; max-width:85%; margin-bottom:8px; margin-left:auto; }
.cc-time { font-size:10px; color:#9CA3AF; margin-top:3px; }

/* ── SHAP bars ── */
.shap-risque    { background:#FEE2E2; color:#991B1B; border-radius:4px; padding:2px 8px; font-size:11px; font-weight:500; }
.shap-protecteur{ background:#E6F9F0; color:#0A7540; border-radius:4px; padding:2px 8px; font-size:11px; font-weight:500; }
</style>
""", unsafe_allow_html=True)