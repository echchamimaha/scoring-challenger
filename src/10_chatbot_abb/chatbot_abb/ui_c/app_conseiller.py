"""
app_conseiller.py — Routeur Interface Conseiller Al Barid Bank
==============================================================
Lance : streamlit run app_conseiller.py --server.port 8502
URL   : http://localhost:8502

Séparation identique à app_client.py :
  pages_c/login.py       → authentification
  pages_c/dashboard.py   → liste des dossiers
  pages_c/dossier.py     → vue complète d'un dossier
  ui_c/styles_c.py       → CSS conseiller
"""
import os, sys
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── Config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Al Barid Bank — Espace Conseiller",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from ui_c.styles_c import inject_css_conseiller
from pages_c.login     import page_login
from pages_c.dashboard import page_dashboard
from pages_c.dossier   import page_dossier

# ── Masquer la sidebar Streamlit (toutes pages) ───────────────────────
st.markdown("""<style>
section[data-testid="stSidebar"]    { display:none!important; }
div[data-testid="collapsedControl"] { display:none!important; }
</style>""", unsafe_allow_html=True)

# ── Init session ──────────────────────────────────────────────────────
for k, v in {
    "conseiller_id":   None,
    "conseiller_nom":  None,
    "conseiller_role": None,
    "page_c":          "dashboard",
    "dossier_ouvert":  None,
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Routeur ───────────────────────────────────────────────────────────
# FIX : le CSS navy (inject_css_conseiller) n'est chargé QUE pour les pages
# authentifiées. Avant, il se chargeait aussi sur l'écran de login et entrait
# en concurrence avec le CSS doré de page_login() (les deux ciblent .stApp).
if not st.session_state.conseiller_id:
    page_login()
else:
    inject_css_conseiller()
    page = st.session_state.get("page_c", "dashboard")
    if page == "dashboard":
        page_dashboard()
    elif page == "dossier":
        page_dossier()
    else:
        page_dashboard()