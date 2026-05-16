"""
app_client.py — Routeur Al Barid Bank
Lance : streamlit run app_client.py
"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

st.set_page_config(
    page_title="Al Barid Bank — Crédit Digital",
    page_icon="🛡️", layout="wide",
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

# Sidebar optionnel
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    ak = st.text_input("Groq API Key", type="password",
                       value=st.session_state.get("api_key",""),
                       placeholder="gsk_...")
    if ak != st.session_state.get("api_key",""):
        st.session_state.api_key = ak

init_session()
engines = load_engines()

# La page landing a son propre CSS (design premium)
# Les autres pages utilisent inject_css()
p = st.session_state.get("page","landing")
if p != "landing":
    inject_css()

PAGE_MAP = {
    "landing":    page_landing,
    "auth":       page_auth,
    "form_3q":    page_3q,
    "eligibilite":page_eligibilite,
    "resultat":   page_resultat,
}

PAGE_MAP.get(p, page_landing)(engines)