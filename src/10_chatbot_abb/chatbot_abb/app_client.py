"""
app_client.py — Routeur Al Barid Bank
=====================================
Lance : streamlit run app_client.py

CHANGEMENT : sidebar "Configuration / Groq API Key" SUPPRIMÉE.
La clé API se met maintenant dans  .streamlit/secrets.toml  :

    GROQ_API_KEY = "gsk_xxxxxxxxxxxxxxxxxxxx"

(ou en variable d'environnement GROQ_API_KEY)
"""
import os
import sys
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── Config page ───────────────────────────────────────────────────────
st.set_page_config(
    page_title="Al Barid Bank — Crédit Digital",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from ui.helpers      import init_session, load_engines
from ui.styles       import inject_css
from ui.translations import sync_langue

from pages.page_landing     import page_landing
from pages.page_auth        import page_auth
from pages.page_3q          import page_3q
from pages.page_eligibilite import page_eligibilite
from pages.page_resultat    import page_resultat

# ── Clé API Groq — depuis secrets.toml ou variable d'env ──────────────
def _charger_cle_api() -> str:
    """Récupère la clé API sans sidebar. Priorité : secrets > env."""
    try:
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        pass
    return os.environ.get("GROQ_API_KEY", "")
cle = _charger_cle_api()
print(f"[DEBUG] Clé API chargée : '{cle[:15] if cle else 'VIDE'}...'")

# ── Init session ──────────────────────────────────────────────────────
init_session()
st.session_state.api_key = _charger_cle_api()   # ← plus de sidebar

engines = load_engines()

# ── CSS ───────────────────────────────────────────────────────────────
# La landing a son propre CSS premium ; les autres pages utilisent inject_css()
page = st.session_state.get("page", "landing")
if page != "landing":
    inject_css()

# ── Masquer définitivement la sidebar (sécurité RTL) ──────────────────
st.markdown("""
<style>
section[data-testid="stSidebar"]       { display: none !important; }
div[data-testid="collapsedControl"]    { display: none !important; }
button[data-testid="stBaseButton-headerNoPadding"] { display: none !important; }
</style>
""", unsafe_allow_html=True)

# ── Routeur ───────────────────────────────────────────────────────────
PAGE_MAP = {
    "landing":     page_landing,
    "auth":        page_auth,
    "form_3q":     page_3q,
    "eligibilite": page_eligibilite,
    "resultat":    page_resultat,
}

PAGE_MAP.get(page, page_landing)(engines)