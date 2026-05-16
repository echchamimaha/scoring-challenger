"""
ui/styles.py — CSS premium Al Barid Bank (version fixée)
"""
import streamlit as st
from ui.translations import is_rtl


def inject_css():
    rtl  = is_rtl()
    dir_ = "rtl" if rtl else "ltr"
    a_bot  = "flex-start" if not rtl else "flex-end"
    a_user = "flex-end"   if not rtl else "flex-start"
    br_bot  = "12px 12px 12px 2px" if not rtl else "12px 12px 2px 12px"
    br_user = "12px 12px 2px 12px" if not rtl else "12px 12px 12px 2px"
    ta_rtl  = "right" if rtl else "left"
    rtl_input = "[dir=\'rtl\'] label,[dir=\'rtl\'] .stTextInput input{text-align:right;}" if rtl else ""

    css = f"""
@import url(\'https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,600;0,700&family=DM+Sans:opsz,wght@9..40,300;9..40,400;9..40,500;9..40,600&display=swap\');

#MainMenu,header[data-testid=\"stHeader\"],footer,
.stDeployButton,div[data-testid=\"stToolbar\"]{{display:none!important;}}

.stApp{{background:#FAF5EC!important;}}
body,.stApp{{direction:{dir_};font-family:\'DM Sans\',sans-serif;}}
.block-container{{padding:0!important;max-width:100%!important;}}
[data-testid=\"collapsedControl\"]{{display:none;}}

.abb-header{{
  background:#FAF5EC;
  border-bottom:1.5px solid #F0E8D4;
  padding:10px 2rem;
  display:flex;align-items:center;justify-content:space-between;
  position:sticky;top:0;z-index:100;
  box-shadow:0 1px 12px rgba(196,154,44,0.10);
  direction:ltr;
}}
.logo-text{{font-weight:800;font-size:15px;color:#C49A2C;letter-spacing:0.05em;}}
.logo-sub{{font-size:10px;color:#7A6035;margin-top:1px;}}

.stButton>button{{
  background:linear-gradient(135deg,#C49A2C 0%,#DEC256 100%)!important;
  color:white!important;border:none!important;
  border-radius:10px!important;font-weight:500!important;
  padding:10px!important;font-family:\'DM Sans\',sans-serif!important;
  box-shadow:0 2px 12px rgba(196,154,44,0.22)!important;
  transition:all 0.18s!important;
  position:static!important;
}}
.stButton>button:hover{{opacity:0.86!important;}}

.stTextInput input,.stNumberInput input{{
  border-radius:10px!important;
  border:1.5px solid #F0E8D4!important;
  background:white!important;
  font-family:\'DM Sans\',sans-serif!important;
  text-align:{ta_rtl}!important;
}}
.stTextInput input:focus{{
  border-color:#C49A2C!important;
  box-shadow:0 0 0 3px rgba(196,154,44,0.12)!important;
}}

.badge-accord{{
  background:#e8f8ef;color:#1A7A4A;border:2px solid #1A7A4A;
  border-radius:14px;padding:16px 24px;text-align:center;
  font-size:20px;font-weight:700;margin-bottom:20px;
  font-family:\'Cormorant Garamond\',serif;
}}
.badge-alerte{{
  background:#fffbec;color:#C49A2C;border:2px solid #C49A2C;
  border-radius:14px;padding:16px 24px;text-align:center;
  font-size:20px;font-weight:700;margin-bottom:20px;
  font-family:\'Cormorant Garamond\',serif;
}}
.badge-refuse{{
  background:#fdecea;color:#C0392B;border:2px solid #C0392B;
  border-radius:14px;padding:16px 24px;text-align:center;
  font-size:20px;font-weight:700;margin-bottom:20px;
  font-family:\'Cormorant Garamond\',serif;
}}

.card{{
  background:white;border-radius:14px;padding:16px;
  border:1px solid #F0E8D4;margin-bottom:10px;
  box-shadow:0 2px 8px rgba(196,154,44,0.06);
}}

.shap-row{{
  display:flex;align-items:center;gap:8px;
  padding:8px 0;border-bottom:1px solid #F0E8D4;
}}

.bubble-bot{{
  background:white;border:1px solid #F0E8D4;
  border-radius:{br_bot};
  padding:10px 14px;font-size:13px;max-width:88%;
  align-self:{a_bot};
  box-shadow:0 1px 6px rgba(0,0,0,0.06);
}}
.bubble-user{{
  background:linear-gradient(135deg,#C49A2C 0%,#DEC256 100%);
  color:white;
  border-radius:{br_user};
  padding:10px 14px;font-size:13px;max-width:88%;
  align-self:{a_user};
}}
.bubble-time{{font-size:10px;color:#B59B55;text-align:{ta_rtl};margin-top:2px;}}

.lang-pill{{
  display:inline-block;background:#C49A2C;color:white;
  border-radius:16px;padding:3px 10px;font-size:11px;
  font-weight:700;text-align:center;margin-top:2px;
}}

::-webkit-scrollbar{{width:4px;}}
::-webkit-scrollbar-thumb{{background:#F0E8D4;border-radius:4px;}}
{rtl_input}
"""
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)