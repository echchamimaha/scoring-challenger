"""
pages_c/login.py — Page de connexion conseiller (style doré Al Barid Bank)
Reprend fidèlement le mockup login_abb_aesthetic.html, en widgets Streamlit
fonctionnels (st.text_input / st.button) au lieu de HTML statique.
"""
import streamlit as st

# ── Comptes démo (à remplacer par une vraie vérification back-end/API) ──
_COMPTES_DEMO = {
    "karim":       {"mdp": "abb123",   "nom": "Karim",       "role": "conseiller"},
    "sara":        {"mdp": "abb456",   "nom": "Sara",        "role": "conseiller"},
    "yasmine":     {"mdp": "abb789",   "nom": "Yasmine",     "role": "conseiller"},
    "superviseur": {"mdp": "abbadmin", "nom": "Superviseur", "role": "superviseur"},
}

_USER_ICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' "
    "fill='none' stroke='%23A8895A' stroke-width='2'%3E%3Ccircle cx='12' cy='7' r='4'/%3E"
    "%3Cpath d='M5.5 21a6.5 6.5 0 0113 0'/%3E%3C/svg%3E"
)
_LOCK_ICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' "
    "fill='none' stroke='%23A8895A' stroke-width='2'%3E%3Crect x='3' y='11' width='18' "
    "height='11' rx='2'/%3E%3Cpath d='M7 11V7a5 5 0 0110 0v4'/%3E%3C/svg%3E"
)


def _inject_css_login():
    st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

#MainMenu, header[data-testid="stHeader"], footer,
.stDeployButton, div[data-testid="stToolbar"] {{ display:none!important; }}
[data-testid="collapsedControl"] {{ display:none; }}
.block-container {{ padding-top:48px!important; max-width:100%!important; }}

.stApp {{
  background:
    radial-gradient(1000px 500px at 15% -10%, rgba(201,160,32,0.16), transparent 60%),
    radial-gradient(800px 500px at 100% 10%, rgba(58,39,0,0.08), transparent 60%),
    #FBF6E9 !important;
  font-family:'Inter',sans-serif;
}}

/* ── Labels des champs ── */
div[data-testid="stWidgetLabel"] p {{
  font-size:12px!important; font-weight:500!important;
  color:#5A4423!important; margin-bottom:6px!important;
}}

/* ── Inputs avec icône intégrée ── */
div[data-testid="stTextInput"] input {{
  border:1px solid #E6D9B4!important; border-radius:8px!important;
  background:#FFFCF2!important; font-size:14px!important; color:#1F1505!important;
  padding:10px 12px 10px 36px!important;
}}
div[data-testid="stTextInput"] input[type="text"] {{
  background-image:url("{_USER_ICON}");
  background-repeat:no-repeat; background-position:12px center; background-size:15px;
}}
div[data-testid="stTextInput"] input[type="password"] {{
  background-image:url("{_LOCK_ICON}");
  background-repeat:no-repeat; background-position:12px center; background-size:15px;
}}
div[data-testid="stTextInput"] input:focus {{
  border-color:#C9A020!important; box-shadow:0 0 0 3px rgba(201,160,32,0.15)!important;
}}

/* ── Bouton "Se connecter" ── */
div[data-testid="stButton"] button {{
  background:linear-gradient(135deg,#3A2700,#4A3210)!important;
  color:#C9A020!important; border:none!important; border-radius:8px!important;
  font-weight:600!important; font-size:14px!important; letter-spacing:0.4px!important;
  padding:12px!important;
}}
div[data-testid="stButton"] button:hover {{ opacity:0.92!important; }}
div[data-testid="stButton"] button p {{ color:#C9A020!important; }}

/* ── Carte (partie statique du haut) ── */
.login-card-top {{
  background:#FFFFFF; border:1px solid #E6D9B4; border-bottom:none;
  border-radius:16px 16px 0 0; padding:26px 26px 6px; position:relative; overflow:hidden;
  box-shadow:0 8px 36px rgba(58,39,0,0.10);
}}
.login-card-top::before {{
  content:""; position:absolute; top:0; left:0; right:0; height:3px;
  background:linear-gradient(90deg,#C9A020,#E5C46B,#C9A020);
}}

/* ── Carte (partie widgets, visuellement attachée à la précédente) ── */
.login-widgets {{ margin-top:-14px; }}
.login-widgets-inner {{
  background:#FFFFFF; border:1px solid #E6D9B4; border-top:none;
  border-radius:0 0 16px 16px; padding:0 26px 22px;
  box-shadow:0 8px 36px rgba(58,39,0,0.10);
}}

/* ── Message d'erreur ── */
.login-error {{
  color:#B91C1C; font-size:12px; text-align:center; margin-top:10px;
}}
</style>
""", unsafe_allow_html=True)


def page_login():
    _inject_css_login()

    col1, col2, col3 = st.columns([1, 1.3, 1])
    with col2:

        # ── En-tête (logo + titres bilingues) ───────────────────────
        st.markdown("""
<div style="text-align:center;margin-bottom:28px;">
  <div style="width:52px;height:52px;border-radius:13px;
              background:linear-gradient(135deg,#C9A020,#E5C46B);
              display:inline-grid;place-items:center;
              box-shadow:0 4px 14px rgba(201,160,32,0.35);margin-bottom:14px;">
    <span style="font-family:Georgia,serif;font-size:26px;font-weight:700;color:#3A2700;line-height:1;">ب</span>
  </div>
  <div style="font-family:Georgia,serif;font-size:22px;font-weight:600;color:#1F1505;margin-bottom:3px;">Al Barid Bank</div>
  <div style="font-size:10px;letter-spacing:2px;color:#5A4423;text-transform:uppercase;margin-bottom:3px;">Plateforme IA Scoring</div>
  <div style="font-size:12px;color:#5A4423;">البريد بنك &middot; منصة تقييم الائتمان</div>
</div>
""", unsafe_allow_html=True)

        # ── Carte : partie statique (titre + sous-titre) ────────────
        st.markdown("""
<div class="login-card-top">
  <div style="font-family:Georgia,serif;font-size:18px;font-weight:600;color:#1F1505;margin-bottom:2px;">Espace conseiller</div>
  <div style="font-size:11px;color:#5A4423;margin-bottom:6px;">مساحة المستشار &middot; Accès sécurisé</div>
</div>
""", unsafe_allow_html=True)

        # ── Carte : partie widgets (inputs + bouton) ─────────────────
        st.markdown('<div class="login-widgets"><div class="login-widgets-inner">', unsafe_allow_html=True)

        identifiant = st.text_input(
            "Identifiant", placeholder="karim, sara, yasmine...", key="login_id",
        )
        mot_de_passe = st.text_input(
            "Mot de passe", type="password", placeholder="********", key="login_pwd",
        )

        clicked = st.button("Se connecter → تسجيل الدخول", use_container_width=True, key="login_btn")

        erreur = False
        if clicked:
            compte = _COMPTES_DEMO.get((identifiant or "").strip().lower())
            if compte and compte["mdp"] == mot_de_passe:
                st.session_state.conseiller_id   = (identifiant or "").strip().lower()
                st.session_state.conseiller_nom  = compte["nom"]
                st.session_state.conseiller_role = compte["role"]
                st.session_state.page_c = "dashboard"
                st.rerun()
            else:
                erreur = True

        if erreur:
            st.markdown(
                '<div class="login-error">Identifiant ou mot de passe incorrect.</div>',
                unsafe_allow_html=True,
            )

        st.markdown('</div></div>', unsafe_allow_html=True)

        # ── Comptes démo + footer ─────────────────────────────────────
        st.markdown("""
<div style="margin-top:18px;text-align:center;font-size:11px;color:#A8895A;font-family:monospace;line-height:1.6;">
  Comptes démo :<br>karim / abb123 &middot; sara / abb456<br>yasmine / abb789 &middot; superviseur / abbadmin
</div>
<div style="margin-top:20px;text-align:center;font-size:10px;color:#A8895A;letter-spacing:1px;text-transform:uppercase;">
  &copy; 2026 Al Barid Bank &middot; Conforme Bank Al-Maghrib
</div>
""", unsafe_allow_html=True)