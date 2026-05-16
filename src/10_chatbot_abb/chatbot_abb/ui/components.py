"""
ui/components.py — Header + Chat FAB + Chat Panel
Le header contient les boutons langue → changement instantané sur toutes les pages
"""
import os, base64
from datetime import datetime
import streamlit as st
from ui.translations import t, is_rtl, sync_langue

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
            ext  = "png" if LOGO_PATH.lower().endswith(".png") else "jpeg"
            return (f'<img src="data:image/{ext};base64,{b64}" '
                    f'style="height:32px;margin-right:8px;">')
        except Exception:
            pass
    return '<span style="font-size:22px;margin-right:8px;">🛡️</span>'


def render_header():
    """
    Header sticky avec logo, navigation et boutons langue.
    Les boutons langue déclenchent st.rerun() → toute la page se retraduit.
    """
    current = st.session_state.get("lang", "FR")
    page    = st.session_state.get("page", "landing")
    rtl     = is_rtl()

    # CSS boutons langue dans le header
    st.markdown("""
<style>
.lang-pill{
  display:inline-block;background:#C49A2C;color:white;
  border-radius:16px;padding:3px 10px;font-size:11px;
  font-weight:700;text-align:center;margin-top:2px;
}
</style>""", unsafe_allow_html=True)

    logo = _logo_html()
    c_s  = "#C49A2C" if page in ["eligibilite","resultat","form_3q"] else "#9B7A35"
    c_e  = "#C49A2C" if page == "chat" else "#9B7A35"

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
    <span style="color:{c_s};">{t('res_scoring') if 'res_scoring' in [k for k in ['res_scoring']] else 'Scoring'}</span>
  </div>
</div>
""", unsafe_allow_html=True)

    # Boutons langue — toujours visibles, toujours fonctionnels
    langs = [("🇫🇷 FR","FR"), ("🇸🇦 AR","AR"), ("🇬🇧 EN","EN"), ("🇲🇦 DRJ","DRJ")]
    _, c1, c2, c3, c4 = st.columns([5,1,1,1,1])
    for col, (label, code) in zip([c1,c2,c3,c4], langs):
        with col:
            if current == code:
                st.markdown(f'<div class="lang-pill">{label}</div>',
                            unsafe_allow_html=True)
            else:
                if st.button(label, key=f"hdr_lang_{code}_{page}"):
                    st.session_state.lang = code
                    sync_langue()
                    st.rerun()


def render_chat_fab(repondre_fn):
    """Bulle chat flottante bas-droite."""
    rtl     = is_rtl()
    is_open = st.session_state.get("chat_open", False)
    label   = t("chat_close") if is_open else t("chat_open")

    if st.button(label, key="chat_fab_toggle"):
        st.session_state.chat_open = not is_open
        st.rerun()

    if not is_open:
        return

    if not st.session_state.get("messages"):
        st.session_state.messages = [{
            "role": "assistant",
            "content": t("chat_welcome"),
            "time": datetime.now().strftime("%H:%M"),
        }]

    # Fenêtre chat
    align_bot  = "flex-start" if not rtl else "flex-end"
    align_user = "flex-end"   if not rtl else "flex-start"
    msgs_html  = ""
    for m in st.session_state.messages[-8:]:
        cls   = "bubble-bot" if m["role"] == "assistant" else "bubble-user"
        align = align_bot if m["role"] == "assistant" else align_user
        msgs_html += f"""
<div style="display:flex;flex-direction:column;align-items:{align};">
  <div class="{cls}">{m['content']}</div>
  <div class="bubble-time">{m.get('time','')}</div>
</div>"""

    direction = "rtl" if rtl else "ltr"
    st.markdown(f"""
<div style="position:fixed;bottom:80px;right:20px;width:360px;max-height:500px;
            background:white;border-radius:16px;
            box-shadow:0 8px 40px rgba(0,0,0,0.14);
            border:1.5px solid #F0E8D4;
            display:flex;flex-direction:column;z-index:9998;overflow:hidden;
            direction:{direction};">
  <div style="background:#FFF8E7;padding:12px 16px;border-bottom:1px solid #F0E8D4;
              display:flex;align-items:center;gap:10px;">
    <div style="width:32px;height:32px;border-radius:50%;
                background:linear-gradient(135deg,#C49A2C,#DEC256);
                display:flex;align-items:center;justify-content:center;
                color:white;font-size:16px;">🤖</div>
    <div>
      <div style="font-weight:700;font-size:13px;color:#C49A2C;">{t('chat_title')}</div>
      <div style="font-size:11px;color:#1A7A4A;">{t('chat_online')}</div>
    </div>
  </div>
  <div style="flex:1;overflow-y:auto;padding:12px;display:flex;
              flex-direction:column;gap:8px;background:#FAF5EC;max-height:340px;">
    {msgs_html}
  </div>
</div>
""", unsafe_allow_html=True)

    inp = st.chat_input(t("chat_ph"), key="fab_inp")
    if inp:
        _add_msg("user", inp)
        # Détecter la langue du message et changer si besoin
        _auto_detect_lang(inp)
        rep = repondre_fn(inp)
        _add_msg("assistant", rep)
        st.rerun()


def render_chat_panel(repondre_fn, init_msg: str = ""):
    """Panneau chat dans la colonne droite."""
    rtl = is_rtl()
    st.markdown(f"""
<div style="background:white;border-left:1.5px solid #F0E8D4;
            min-height:calc(100vh - 70px);">
  <div style="padding:14px 18px;border-bottom:1px solid #F0E8D4;
              display:flex;align-items:center;gap:10px;background:#FFF8E7;">
    <div style="width:32px;height:32px;border-radius:50%;
                background:linear-gradient(135deg,#C49A2C,#DEC256);
                display:flex;align-items:center;justify-content:center;
                color:white;font-size:16px;">🤖</div>
    <div>
      <div style="font-weight:700;font-size:13px;color:#C49A2C;">{t('chat_title')}</div>
      <div style="font-size:11px;color:#1A7A4A;">{t('chat_online')}</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    if init_msg and not any(
        m["content"] == init_msg for m in st.session_state.get("messages",[])
    ):
        _add_msg("assistant", init_msg)

    if not st.session_state.get("messages"):
        _add_msg("assistant", t("chat_welcome"))

    for m in st.session_state.get("messages",[])[-8:]:
        av = "🏦" if m["role"] == "assistant" else "👤"
        with st.chat_message(m["role"], avatar=av):
            st.markdown(m["content"])
            st.caption(m.get("time",""))

    inp = st.chat_input(t("chat_ph"), key="panel_inp")
    if inp:
        _add_msg("user", inp)
        _auto_detect_lang(inp)
        _add_msg("assistant", repondre_fn(inp))
        st.rerun()


def _add_msg(role: str, content: str):
    if "messages" not in st.session_state:
        st.session_state.messages = []
    st.session_state.messages.append({
        "role":    role,
        "content": content,
        "time":    datetime.now().strftime("%H:%M"),
    })


def _auto_detect_lang(message: str):
    """
    Détecte automatiquement la langue du message et change la langue UI.
    Priorité : message du client > choix bouton.
    """
    msg = message.lower()

    # Arabe classique
    arabic_chars = sum(1 for c in message if '\u0600' <= c <= '\u06FF')
    if arabic_chars > len(message) * 0.3:
        st.session_state.lang = "AR"
        sync_langue()
        return

    # Darija — marqueurs spécifiques
    darija_markers = [
        "3lach","wach","bghit","kifash","ash","wa9t","daba","mzyan",
        "n9der","ghadi","hna","dyal","dial","kayn","ma3ndich","chno",
        "imta","mnin","wa9ash","9bal","b3d","ma9bel","9rit","9riba",
    ]
    if any(m in msg for m in darija_markers):
        st.session_state.lang = "DRJ"
        sync_langue()
        return

    # Anglais
    en_markers = ["what","why","how","when","where","please","can you",
                  "could","would","hello","hi ","thanks","my file"]
    if any(m in msg for m in en_markers):
        st.session_state.lang = "EN"
        sync_langue()
        return

    # Français — défaut si pas détecté
    fr_markers = ["pourquoi","comment","quand","quel","quelle","bonjour",
                  "merci","votre","mon dossier","crédit","refus"]
    if any(m in msg for m in fr_markers):
        st.session_state.lang = "FR"
        sync_langue()