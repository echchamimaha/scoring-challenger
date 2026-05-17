"""
ui/components.py — Header + Chat popup (style Messenger)
========================================================
CHANGEMENTS :
  • Le chatbot est maintenant un POPUP flottant bas-droite.
  • Caché au départ. Clic sur la bulle 💬 → s'ouvre. Clic sur ✕ → se ferme.
  • Survit aux reruns (état dans st.session_state.chat_open).
  • render_chat_panel() est conservé comme alias → page_eligibilite marche.

PRÉREQUIS : Streamlit ≥ 1.39 (pour st.container(key=...)).
Vérifie :  streamlit --version
Sinon :    pip install --upgrade streamlit
"""
import os
import base64
from datetime import datetime

import streamlit as st
from ui.translations import t, is_rtl, sync_langue

# ══════════════════════════════════════════════════════════════════════
#  LOGO
# ══════════════════════════════════════════════════════════════════════
LOGO_PATHS = [
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 "assets", "logo_abb.png"),
    r"C:\Users\SUPPORT\Downloads\Capture.PNG",
]
LOGO_PATH = next((p for p in LOGO_PATHS if os.path.exists(p)), None)


def _logo_html() -> str:
    if LOGO_PATH:
        try:
            with open(LOGO_PATH, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            ext = "png" if LOGO_PATH.lower().endswith(".png") else "jpeg"
            return (f'<img src="data:image/{ext};base64,{b64}" '
                    f'style="height:32px;margin-right:8px;">')
        except Exception:
            pass
    return '<span style="font-size:22px;margin-right:8px;">🛡️</span>'


# ══════════════════════════════════════════════════════════════════════
#  HEADER
# ══════════════════════════════════════════════════════════════════════
def render_header():
    """Header sticky : logo + boutons langue. Les boutons retraduisent tout."""
    current = st.session_state.get("lang", "FR")
    page    = st.session_state.get("page", "landing")

    st.markdown("""
    <style>
    .lang-pill{
      display:inline-block;background:#C49A2C;color:white;
      border-radius:16px;padding:3px 10px;font-size:11px;
      font-weight:700;text-align:center;margin-top:2px;
    }
    </style>
    """, unsafe_allow_html=True)

    logo = _logo_html()
    st.markdown(f"""
<div class="abb-header">
  <div style="display:flex;align-items:center;">
    {logo}
    <div>
      <div class="logo-text">{t('bank_name')}</div>
      <div class="logo-sub">{t('tagline')}</div>
    </div>
  </div>
  <div style="display:flex;gap:20px;font-size:12px;font-weight:500;">
    <span style="color:#C49A2C;">{t('res_scoring')}</span>
  </div>
</div>
""", unsafe_allow_html=True)

    # Boutons langue — st.button → st.rerun → toute la page se retraduit
    langs = [("🇫🇷 FR", "FR"), ("🇸🇦 AR", "AR"),
             ("🇬🇧 EN", "EN"), ("🇲🇦 DRJ", "DRJ")]
    _, c1, c2, c3, c4 = st.columns([5, 1, 1, 1, 1])
    for col, (label, code) in zip([c1, c2, c3, c4], langs):
        with col:
            if current == code:
                st.markdown(f'<div class="lang-pill">{label}</div>',
                            unsafe_allow_html=True)
            else:
                if st.button(label, key=f"hdr_lang_{code}_{page}"):
                    st.session_state.lang = code
                    sync_langue()
                    st.rerun()


# ══════════════════════════════════════════════════════════════════════
#  MESSAGES
# ══════════════════════════════════════════════════════════════════════
def _add_msg(role: str, content: str):
    if "messages" not in st.session_state:
        st.session_state.messages = []
    st.session_state.messages.append({
        "role":    role,
        "content": content,
        "time":    datetime.now().strftime("%H:%M"),
    })


def _bubbles_html(rtl: bool) -> str:
    """Génère le HTML des bulles de chat."""
    a_bot  = "flex-start" if not rtl else "flex-end"
    a_user = "flex-end"   if not rtl else "flex-start"
    html = ""
    for m in st.session_state.get("messages", [])[-14:]:
        is_bot = m["role"] == "assistant"
        cls    = "cb-bot" if is_bot else "cb-user"
        align  = a_bot if is_bot else a_user
        avatar = "🏦" if is_bot else "👤"
        html += f"""
<div style="display:flex;flex-direction:column;align-items:{align};margin-bottom:8px;">
  <div class="{cls}">{m['content']}</div>
  <div class="cb-time">{avatar} {m.get('time','')}</div>
</div>"""
    return html


# ══════════════════════════════════════════════════════════════════════
#  CHAT POPUP — style Messenger (ouvre/ferme au clic)
# ══════════════════════════════════════════════════════════════════════
def render_chat_fab(repondre_fn, init_msg: str = ""):
    """
    Bulle chat flottante bas-droite.
    Cachée au départ. Clic → ouvre. Clic ✕ → ferme.
    """
    # ── État ──────────────────────────────────────────────────────────
    if "chat_open" not in st.session_state:
        st.session_state.chat_open = False

    # Message de bienvenue (une seule fois)
    if init_msg and not st.session_state.get("messages"):
        _add_msg("assistant", init_msg)

    rtl  = is_rtl()
    side = "left" if rtl else "right"

    # ── CSS du popup ──────────────────────────────────────────────────
    st.markdown(f"""
    <style>
    /* --- Bulle FAB (bouton rond) --- */
    .st-key-abb_fab_btn {{
      position: fixed !important;
      bottom: 24px !important;
      {side}: 24px !important;
      z-index: 10001 !important;
      width: 70px !important;
    }}
    .st-key-abb_fab_btn button {{
      width: 70px !important;
      height: 70px !important;
      border-radius: 50% !important;
      font-size: 30px !important;
      padding: 0 !important;
      background: linear-gradient(135deg,#C49A2C 0%,#DEC256 100%) !important;
      color: #fff !important;
      border: none !important;
      box-shadow: 0 8px 28px rgba(196,154,44,0.5) !important;
    }}
    .st-key-abb_fab_btn button:hover {{ opacity: 0.9 !important; }}

    /* --- PANNEAU DE CHAT AGRANDI --- */
    .st-key-abb_chat_panel {{
      position: fixed !important;
      bottom: 110px !important;
      {side}: 24px !important;
      width: 510px !important;
      max-width: 94vw !important;
      background: #FFFFFF !important;
      border: 1.5px solid #F0E8D4 !important;
      border-radius: 22px !important;
      box-shadow: 0 16px 60px rgba(0,0,0,0.24) !important;
      z-index: 10000 !important;
      overflow: hidden !important;
      direction: {'rtl' if rtl else 'ltr'} !important;
    }}
    .st-key-abb_chat_panel > div {{ gap: 0 !important; }}

    /* En-tête */
    .cb-header {{
      background: #FFF8E7;
      padding: 18px 22px;
      border-bottom: 1.5px solid #F0E8D4;
      display: flex; align-items: center; gap: 14px;
    }}
    .cb-header .cb-ava {{
      width: 44px; height: 44px; border-radius: 50%;
      background: linear-gradient(135deg,#C49A2C,#DEC256);
      display:flex; align-items:center; justify-content:center;
      color:#fff; font-size:22px; flex-shrink:0;
    }}
    .cb-title  {{ font-weight:700; font-size:16px; color:#C49A2C; }}
    .cb-status {{ font-size:13px; color:#1A7A4A; margin-top:2px; }}

    /* Corps scrollable AGRANDI */
    .cb-body {{
      padding: 20px 20px 10px;
      background: #FAF5EC;
      max-height: 480px;
      overflow-y: auto;
      display: flex; flex-direction: column; gap: 4px;
    }}
    /* Bulles PLUS GRANDES */
    .cb-bot {{
      background:#fff; border:1px solid #F0E8D4;
      border-radius:16px 16px 16px 4px;
      padding:14px 18px; font-size:15px; max-width:88%;
      color:#1E160A; line-height:1.65;
    }}
    .cb-user {{
      background:linear-gradient(135deg,#C49A2C,#DEC256);
      color:#fff; border-radius:16px 16px 4px 16px;
      padding:14px 18px; font-size:15px; max-width:88%;
      line-height:1.65;
    }}
    .cb-time {{ font-size:12px; color:#B59B55; margin-top:5px; }}

    /* Zone de saisie */
    .st-key-abb_chat_panel div[data-testid="stForm"] {{
      border: none !important;
      padding: 12px 18px 18px !important;
      background: #fff !important;
    }}
    .st-key-abb_chat_panel .stTextInput input {{
      border-radius: 26px !important;
      border: 1.5px solid #E8DCC8 !important;
      font-size: 15px !important;
      padding: 12px 20px !important;
    }}
    .st-key-abb_chat_panel div[data-testid="stFormSubmitButton"] button {{
      border-radius: 50% !important;
      width: 50px !important; height: 50px !important;
      padding: 0 !important; font-size: 20px !important;
      background: linear-gradient(135deg,#C49A2C,#DEC256) !important;
      box-shadow: 0 3px 12px rgba(196,154,44,0.35) !important;
    }}
    .cb-body::-webkit-scrollbar {{ width: 5px; }}
    .cb-body::-webkit-scrollbar-thumb {{ background:#E8DCC8; border-radius:4px; }}
    </style>
    """, unsafe_allow_html=True)

    # ── Bouton FAB (toujours visible) ─────────────────────────────────
    fab_label = "✕" if st.session_state.chat_open else "💬"
    if st.button(fab_label, key="abb_fab_btn"):
        st.session_state.chat_open = not st.session_state.chat_open
        st.rerun()

    # ── Panneau (visible seulement si ouvert) ─────────────────────────
    if st.session_state.chat_open:
        with st.container(key="abb_chat_panel"):
            # En-tête
            st.markdown(f"""
<div class="cb-header">
  <div class="cb-ava">🤖</div>
  <div>
    <div class="cb-title">{t('chat_title')}</div>
    <div class="cb-status">{t('chat_online')}</div>
  </div>
</div>
""", unsafe_allow_html=True)

            # Corps : bulles
            st.markdown(
                f'<div class="cb-body">{_bubbles_html(rtl)}</div>',
                unsafe_allow_html=True,
            )

            # Saisie : form (clear_on_submit vide le champ après envoi)
            with st.form("abb_chat_form", clear_on_submit=True):
                ci, cb = st.columns([5, 1])
                with ci:
                    inp = st.text_input(
                        "msg", label_visibility="collapsed",
                        placeholder=t("chat_ph"),
                    )
                with cb:
                    sent = st.form_submit_button("➤")

            if sent and inp and inp.strip():
                _add_msg("user", inp.strip())
                rep = repondre_fn(inp.strip())
                _add_msg("assistant", rep)
                st.rerun()


# ══════════════════════════════════════════════════════════════════════
#  ALIAS — pour ne rien casser dans page_eligibilite / page_resultat
# ══════════════════════════════════════════════════════════════════════
def render_chat_panel(repondre_fn, init_msg: str = ""):
    """
    Ancien nom. Redirige vers le popup flottant.
    Les pages qui appelaient render_chat_panel() dans une colonne
    afficheront désormais le popup flottant à la place.
    """
    render_chat_fab(repondre_fn, init_msg)