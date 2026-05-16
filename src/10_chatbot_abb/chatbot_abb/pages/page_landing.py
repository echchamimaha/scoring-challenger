"""
pages/page_landing.py — Landing page premium Al Barid Bank
Design inspiré du code fourni : Cormorant Garamond + DM Sans + cards dorées
"""
import os, base64
import streamlit as st
from ui.translations import t, is_rtl, sync_langue, init_lang


def _load_logo_b64() -> str:
    candidates = [
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "assets", "logo_abb.png"),
        r"C:\Users\SUPPORT\Downloads\Capture.PNG",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                with open(p, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode()
                ext = "png" if p.lower().endswith(".png") else "jpeg"
                return (f'<img src="data:image/{ext};base64,{b64}" '
                        f'style="height:60px;margin-bottom:1rem;" alt="Al Barid Bank"/><br/>')
            except Exception:
                pass
    return '<div style="font-size:48px;margin-bottom:1rem;">🛡️</div>'


def _inject_landing_css(direction: str):
    st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,600;0,700;1,400&family=DM+Sans:opsz,wght@9..40,300;9..40,400;9..40,500&display=swap');

#MainMenu,header[data-testid="stHeader"],footer,.stDeployButton,
div[data-testid="stToolbar"]{{display:none!important;}}

.stApp{{background:#FAF5EC!important;}}

.block-container{{
  padding:0!important;
  max-width:900px!important;
  margin:0 auto!important;
}}

body,.stApp{{
  direction:{direction};
  font-family:'DM Sans',sans-serif;
}}

/* LANGUAGE BAR */
div[data-testid="stHorizontalBlock"]:first-of-type
div[data-testid="stButton"]>button{{
  background:transparent!important;
  border:1px solid rgba(196,154,44,0.45)!important;
  color:#7A5E15!important;
  border-radius:50px!important;
  font-size:0.76rem!important;
  padding:0.25rem 0.75rem!important;
  font-weight:500!important;
  font-family:'DM Sans',sans-serif!important;
  min-height:0!important;
  height:auto!important;
  line-height:1.6!important;
  box-shadow:none!important;
  transition:all 0.15s!important;
}}
div[data-testid="stHorizontalBlock"]:first-of-type
div[data-testid="stButton"]>button:hover{{
  background:rgba(196,154,44,0.12)!important;
  color:#5A4010!important;
}}
.lang-active div[data-testid="stButton"]>button{{
  background:#C49A2C!important;
  color:#fff!important;
  border-color:#C49A2C!important;
}}

/* HERO */
.abb-hero{{
  text-align:center;
  padding:2.5rem 2rem 1rem;
  direction:{direction};
}}
.abb-brand{{
  font-size:0.72rem;font-weight:500;
  letter-spacing:0.22em;color:#9B7A35;
  text-transform:uppercase;margin-bottom:0.3rem;
}}
.abb-sub-ar{{
  font-family:'Cormorant Garamond',serif;
  font-size:1.05rem;color:#B8963E;
  margin-bottom:1.4rem;font-style:italic;
}}
.abb-headline{{
  font-family:'Cormorant Garamond',serif;
  font-size:clamp(1.55rem,3.8vw,2.3rem);
  font-weight:700;color:#1E160A;
  line-height:1.22;margin-bottom:0.65rem;
}}
.abb-tagline{{
  font-size:0.82rem;color:#7A6035;
  letter-spacing:0.05em;margin-bottom:1.4rem;
}}
.abb-badges{{
  display:flex;justify-content:center;
  gap:0.55rem;flex-wrap:wrap;margin-bottom:2.2rem;
}}
.abb-badge{{
  background:rgba(196,154,44,0.10);
  border:1px solid rgba(196,154,44,0.32);
  color:#7A5E15;padding:0.28rem 0.85rem;
  border-radius:50px;font-size:0.76rem;font-weight:500;
}}
.abb-divider{{
  border:none;height:1px;
  background:linear-gradient(90deg,transparent 0%,
    rgba(196,154,44,0.5) 40%,rgba(196,154,44,0.5) 60%,transparent 100%);
  margin:0 1.5rem 2rem;
}}

/* CHOICE CARDS */
.choice-card{{
  background:#FFFFFF;
  border:1.5px solid rgba(196,154,44,0.28);
  border-bottom:none;
  border-radius:18px 18px 0 0;
  padding:2rem 1.5rem 1.5rem;
  text-align:center;min-height:186px;
  display:flex;flex-direction:column;
  align-items:center;justify-content:center;
  direction:{direction};
}}
.card-icon{{font-size:2.1rem;margin-bottom:0.65rem;line-height:1;}}
.card-title{{
  font-family:'Cormorant Garamond',serif;
  font-size:1.35rem;font-weight:700;
  color:#1E160A;margin-bottom:0.45rem;
}}
.card-desc{{font-size:0.8rem;color:#7A6035;line-height:1.55;}}

.card-action{{margin-top:-2px;}}
.card-action div[data-testid="stButton"]>button{{
  background:linear-gradient(135deg,#C49A2C 0%,#DEC256 100%)!important;
  color:#FFFFFF!important;
  border:1.5px solid #C49A2C!important;
  border-top:none!important;
  border-radius:0 0 18px 18px!important;
  font-weight:500!important;font-size:0.86rem!important;
  letter-spacing:0.03em!important;
  padding:0.78rem 1rem!important;
  font-family:'DM Sans',sans-serif!important;
  box-shadow:0 4px 18px rgba(196,154,44,0.22)!important;
  transition:opacity 0.18s!important;
  min-height:0!important;height:auto!important;line-height:1.5!important;
}}
.card-action div[data-testid="stButton"]>button:hover{{
  opacity:0.86!important;color:#fff!important;
}}

div[data-testid="stHorizontalBlock"]{{
  align-items:stretch!important;
  gap:1.5rem!important;padding:0 1.5rem!important;
}}
div[data-testid="column"]>div{{height:100%;}}

/* FOOTER */
.abb-footer{{
  text-align:center;padding:2.5rem 1rem 1.5rem;
  color:#B59B55;font-size:0.72rem;
  letter-spacing:0.08em;text-transform:uppercase;
}}
</style>
""", unsafe_allow_html=True)


def page_landing(engines: dict):
    init_lang()
    sync_langue()

    current = st.session_state.get("lang", "FR")
    direction = "rtl" if current == "AR" else "ltr"
    _inject_landing_css(direction)

    # ── LANGUAGE BAR ──────────────────────────────────────────
    c_fr, c_ar, c_en, c_drj, c_space = st.columns([1,1,1,1,6])

    for col, code, label in [
        (c_fr,  "FR",  "🇫🇷 FR"),
        (c_ar,  "AR",  "🇸🇦 AR"),
        (c_en,  "EN",  "🇬🇧 EN"),
        (c_drj, "DRJ", "🇲🇦 DRJ"),
    ]:
        with col:
            active = "lang-active" if current == code else ""
            st.markdown(f'<div class="{active}">', unsafe_allow_html=True)
            if st.button(label, key=f"lang_{code}"):
                st.session_state.lang = code
                sync_langue()
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

    # ── HERO ──────────────────────────────────────────────────
    logo = _load_logo_b64()
    st.markdown(f"""
<div class="abb-hero">
  {logo}
  <div class="abb-brand">AL BARID BANK</div>
  <div class="abb-sub-ar">{t('tagline')}</div>
  <div class="abb-headline">{t('hero')}</div>
  <div class="abb-tagline">{t('tagline_sub')}</div>
  <div class="abb-badges">
    <span class="abb-badge">{t('b1')}</span>
    <span class="abb-badge">{t('b2')}</span>
    <span class="abb-badge">{t('b3')}</span>
  </div>
</div>
<hr class="abb-divider"/>
""", unsafe_allow_html=True)

    # ── CARDS ─────────────────────────────────────────────────
    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"""
<div class="choice-card">
  <div class="card-icon">{t('c_icon')}</div>
  <div class="card-title">{t('c_title')}</div>
  <div class="card-desc">{t('c_desc')}</div>
</div>""", unsafe_allow_html=True)
        st.markdown('<div class="card-action">', unsafe_allow_html=True)
        if st.button(t("c_btn"), key="btn_client", use_container_width=True):
            st.session_state.page = "auth"
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
<div class="choice-card">
  <div class="card-icon">{t('n_icon')}</div>
  <div class="card-title">{t('n_title')}</div>
  <div class="card-desc">{t('n_desc')}</div>
</div>""", unsafe_allow_html=True)
        st.markdown('<div class="card-action">', unsafe_allow_html=True)
        if st.button(t("n_btn"), key="btn_nouveau", use_container_width=True):
            st.session_state.page = "eligibilite"
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    # ── FOOTER ────────────────────────────────────────────────
    st.markdown(f'<div class="abb-footer">{t("footer")}</div>',
                unsafe_allow_html=True)