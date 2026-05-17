"""pages_c/login.py — Page de connexion conseiller"""
import streamlit as st

# ── Comptes (suffisant pour la soutenance) ────────────────────────────
COMPTES = {
    "karim":       {"mdp": "abb123",   "role": "conseiller",   "nom": "Karim Benali"},
    "sara":        {"mdp": "abb456",   "role": "conseiller",   "nom": "Sara Alami"},
    "superviseur": {"mdp": "abbadmin", "role": "superviseur",  "nom": "Superviseur ABB"},
}


def page_login():
    # Centrer le formulaire
    _, col, _ = st.columns([1, 1.4, 1])
    with col:
        st.markdown("""
<div style="text-align:center;padding:48px 0 32px;">
  <div style="font-size:2.2rem;margin-bottom:8px;">🏦</div>
  <div style="font-size:22px;font-weight:700;color:#1E2A3A;margin-bottom:4px;">
    AL BARID BANK
  </div>
  <div style="font-size:13px;color:#7A8899;margin-bottom:32px;">
    Espace Conseiller — Accès sécurisé
  </div>
</div>
""", unsafe_allow_html=True)

        with st.form("login_form"):
            user = st.text_input("Identifiant conseiller", placeholder="ex: karim")
            mdp  = st.text_input("Mot de passe", type="password")
            ok   = st.form_submit_button("Se connecter", use_container_width=True)

        if ok:
            if user in COMPTES and COMPTES[user]["mdp"] == mdp:
                st.session_state.conseiller_id   = user
                st.session_state.conseiller_nom  = COMPTES[user]["nom"]
                st.session_state.conseiller_role = COMPTES[user]["role"]
                st.rerun()
            else:
                st.error("Identifiant ou mot de passe incorrect.")

        st.markdown("""
<div style="text-align:center;margin-top:24px;font-size:12px;color:#B0BEC5;">
  Comptes démo : karim / abb123 · sara / abb456 · superviseur / abbadmin
</div>
""", unsafe_allow_html=True)