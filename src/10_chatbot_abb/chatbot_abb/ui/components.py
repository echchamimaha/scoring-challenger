"""
ui/components.py — Header + Chat popup (style Messenger)
========================================================
v5 — FIX DÉFINITIF langue :
  • Scripts dans st.markdown NE S'EXÉCUTENT PAS (React bloque <script>)
  • Fix navbar  : postMessage iframe→parent, listener via <img onerror="..."> (contournement React)
  • Fix chatbot : onclick inline sur chaque pill (pas de function externe nécessaire)
  • Design 100% intact.
"""
import os
import base64
from datetime import datetime

import streamlit as st
from ui.translations import t, is_rtl, sync_langue
from core.shared_store import sauvegarder_conversation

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


def _logo_iframe_html() -> str:
    if LOGO_PATH:
        try:
            with open(LOGO_PATH, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            return f'<img src="data:image/png;base64,{b64}" class="brand-logo" alt="Al Barid Bank">'
        except Exception:
            pass
    return (
        '<div class="brand-mark">&#x639;</div>'
        '<div><span class="t1">Al Barid Bank</span>'
        '<span class="t2">CRÉDIT INTELLIGENCE · V3.2</span></div>'
        '<span class="brand-ar">&#x627;&#x644;&#x628;&#x631;&#x64A;&#x62F; &#x628;&#x646;&#x643;</span>'
    )


# ══════════════════════════════════════════════════════════════════════
#  HEADER
# ══════════════════════════════════════════════════════════════════════
def render_header():
    current   = st.session_state.get("lang", "FR")
    _logo_img = _logo_iframe_html()

    # ── Étape 1 : lecture du query_param envoyé par le listener JS ────
    qp = st.query_params
    if "ui_lang_event" in qp:
        val = qp["ui_lang_event"]
        if val in ("FR", "AR", "EN", "DRJ"):
            st.session_state.pending_lang = val
        st.query_params.clear()
        st.rerun()

    # ── Étape 2 : applique la langue en attente ───────────────────────
    if "pending_lang" not in st.session_state:
        st.session_state.pending_lang = None
    if st.session_state.pending_lang:
        new_lang = st.session_state.pending_lang
        if new_lang in ("FR", "AR", "EN", "DRJ"):
            st.session_state.lang = new_lang
            sync_langue()
        st.session_state.pending_lang = None
        st.rerun()

    # ── Agent info ────────────────────────────────────────────────────
    _ag     = st.session_state.get('agent', {})
    a_name  = (_ag.get('name', '') if isinstance(_ag, dict)
               else st.session_state.get('agent_name', ''))
    a_role  = (_ag.get('role', 'AGENT') if isinstance(_ag, dict)
               else st.session_state.get('agent_role', 'AGENT'))
    a_ville = (_ag.get('ville', '') if isinstance(_ag, dict)
               else st.session_state.get('agent_ville', ''))
    a_init  = (''.join(w[0].upper() for w in a_name.split()[:2]) if a_name else 'AB')
    a_sub   = f"{a_role}{' · ' + a_ville if a_ville else ''}"

    import streamlit.components.v1 as _components

    nav_items = [
        ('scoring',    t('res_scoring')),
        ('dossiers',   'Dossiers'),
        ('modeles',    'Modèles IA'),
        ('conformite', 'Conformité'),
        ('analytics',  'Analytics'),
    ]
    nav_pills = ''.join(
        f'<a class="nav-link {"on" if k == "scoring" else ""}">{lbl}</a>'
        for k, lbl in nav_items
    )
    agent_html = (
        f'<div class="agent-block">'
        f'<div class="agent-av">{a_init}</div>'
        f'<div><div class="agent-name">{a_name}</div>'
        f'<div class="agent-role">{a_sub}</div></div></div>'
    ) if a_name else ''

    lang_pills = ''.join(
        f'<span class="lang-pill {"lang-on" if code == current else ""}" '
        f'onclick="setLang(\'{code}\')">{label}</span>'
        for code, label in [("FR","FR"),("AR","AR"),("EN","EN"),("DRJ","DRJ")]
    )

    # ── Navbar dans iframe ────────────────────────────────────────────
    # setLang() envoie postMessage vers window.parent (page Streamlit).
    # Le listener est dans la page parent via le trick <img onerror> ci-dessous.
    _components.html(f"""<!DOCTYPE html>
<html><head>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:wght@600&family=Inter:wght@400;500;600;700&family=Noto+Naskh+Arabic:wght@400&display=swap" rel="stylesheet">
<style>
*{{margin:0;padding:0;box-sizing:border-box;}}
body{{background:transparent;overflow:hidden;}}
.navbar{{height:64px;display:flex;align-items:center;justify-content:space-between;padding:0 36px;background:linear-gradient(135deg,#3A2700 0%,#5A3D08 60%,#2A1B00 100%);border-bottom:1px solid rgba(201,160,32,0.35);box-shadow:inset 0 1px 0 rgba(245,231,176,0.08),0 8px 30px rgba(58,39,0,0.25);position:relative;}}
.navbar::after{{content:'';position:absolute;left:0;right:0;bottom:0;height:1px;background:linear-gradient(90deg,transparent,rgba(232,201,74,0.55),transparent);}}
.brand{{display:flex;align-items:center;gap:14px;}}
.brand-mark{{width:36px;height:36px;border-radius:10px;background:linear-gradient(135deg,#E8C94A 0%,#C9A020 50%,#8B6D00 100%);display:flex;align-items:center;justify-content:center;color:#3A2700;font-family:'Fraunces',serif;font-size:18px;font-weight:700;}}
.brand-logo{{height:44px;object-fit:contain;flex-shrink:0;max-width:200px;filter:brightness(1.8) drop-shadow(0 2px 8px rgba(201,160,32,0.40));}}
.t1{{font-family:'Fraunces',serif;font-size:16px;font-weight:600;color:#fff;line-height:1.1;display:block;}}
.t2{{font-size:10px;letter-spacing:0.18em;text-transform:uppercase;color:#E8C94A;margin-top:2px;display:block;}}
.brand-ar{{font-family:'Noto Naskh Arabic',serif;font-size:15px;color:#E8C94A;opacity:0.9;border-left:1px solid rgba(232,201,74,0.3);padding-left:14px;margin-left:6px;}}
.nav-pills{{display:flex;gap:2px;background:rgba(0,0,0,0.25);border:1px solid rgba(232,201,74,0.18);border-radius:999px;padding:4px;}}
.nav-link{{font-size:12px;font-weight:500;padding:7px 14px;border-radius:999px;color:rgba(255,253,244,0.65);text-decoration:none;letter-spacing:0.02em;cursor:default;font-family:'Inter',sans-serif;}}
.nav-link.on{{background:linear-gradient(135deg,#E8C94A,#C9A020,#8B6D00);color:#3A2700;font-weight:600;box-shadow:0 2px 10px rgba(232,201,74,0.35);}}
.nav-right{{display:flex;align-items:center;gap:12px;}}
.lang-bar{{display:flex;gap:2px;background:rgba(0,0,0,0.25);border:1px solid rgba(232,201,74,0.18);border-radius:999px;padding:4px;}}
.lang-pill{{font-size:12px;font-weight:500;padding:7px 14px;border-radius:999px;color:rgba(255,253,244,0.65);letter-spacing:0.02em;cursor:pointer;font-family:'Inter',sans-serif;transition:all 0.18s;user-select:none;}}
.lang-pill:hover{{color:#fff;background:rgba(255,255,255,0.07);}}
.lang-pill.lang-on{{background:linear-gradient(135deg,#E8C94A,#C9A020,#8B6D00);color:#3A2700;font-weight:600;box-shadow:0 2px 10px rgba(232,201,74,0.35);}}
.agent-block{{display:flex;align-items:center;gap:10px;padding:5px 12px 5px 5px;border-radius:999px;background:rgba(255,255,255,0.06);border:1px solid rgba(232,201,74,0.18);}}
.agent-av{{width:28px;height:28px;border-radius:50%;background:linear-gradient(135deg,#E8C94A,#C9A020);display:flex;align-items:center;justify-content:center;color:#3A2700;font-size:10px;font-weight:700;font-family:'Inter',sans-serif;}}
.agent-name{{font-size:12px;color:#fff;font-weight:500;line-height:1.2;}}
.agent-role{{font-size:9.5px;color:rgba(232,201,74,0.70);letter-spacing:0.1em;text-transform:uppercase;}}
</style></head><body>
<div class="navbar">
  <div class="brand">{_logo_img}</div>
  <div class="nav-pills">{nav_pills}</div>
  <div class="nav-right">
    <div class="lang-bar">{lang_pills}</div>
    {agent_html}
  </div>
</div>
<script>
// Scripts dans _components.html s'exécutent normalement (vrai iframe)
function setLang(code) {{
  window.parent.postMessage({{type:"SET_UI_LANG", value:code}}, "*");
}}
</script>
</body></html>""", height=68, scrolling=False)

    # ── Listener postMessage dans la PAGE PARENT ──────────────────────
    # TRICK : <script> dans st.markdown ne s'exécute PAS (React innerHTML).
    # Solution : <img onerror="..."> s'exécute immédiatement quand l'img échoue.
    # On utilise src invalide pour déclencher onerror dès le rendu.
    st.markdown("""
<img src="data:image/gif;base64,INVALID_BASE64_XYZ" alt=""
  style="display:none;position:absolute;width:0;height:0;pointer-events:none;"
  onerror="
    if(!window._abbUiLangListenerActive){
      window._abbUiLangListenerActive=true;
      window.addEventListener('message',function(e){
        if(!e||!e.data||e.data.type!=='SET_UI_LANG')return;
        var u=new URL(window.location.href);
        u.searchParams.set('ui_lang_event',e.data.value);
        window.location.href=u.toString();
      });
    }
  ">
""", unsafe_allow_html=True)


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
    a_bot  = "flex-start" if not rtl else "flex-end"
    a_user = "flex-end"   if not rtl else "flex-start"
    html = ""
    for m in st.session_state.get("messages", [])[-14:]:
        is_bot = m["role"] == "assistant"
        cls    = "cb-bot" if is_bot else "cb-user"
        align  = a_bot if is_bot else a_user
        avatar = "&#127974;" if is_bot else "&#128100;"
        html += f"""
<div style="display:flex;flex-direction:column;align-items:{align};margin-bottom:8px;">
  <div class="{cls}">{m['content']}</div>
  <div class="cb-time">{avatar} {m.get('time','')}</div>
</div>"""
    return html


# ══════════════════════════════════════════════════════════════════════
#  CHAT FAB
# ══════════════════════════════════════════════════════════════════════
def render_chat_fab(repondre_fn, init_msg: str = ""):

    if "chat_open" not in st.session_state:
        st.session_state.chat_open = False
    if "chat_lang_picked" not in st.session_state:
        st.session_state.chat_lang_picked = False
    if "show_lang_picker" not in st.session_state:
        st.session_state.show_lang_picker = False

    if not st.session_state.get("messages"):
        _MESSAGES_BIENVENU = {
            "fr":   "Bonjour ! Je peux vous expliquer votre dossier, les documents requis ou vous aider à améliorer votre profil.",
            "ar":   "مرحباً ! يمكنني شرح ملفك أو مساعدتك في تحسين ملفك الائتماني.",
            "en":   "Hello! I can explain your file, required documents or help you improve your profile.",
            "auto": "Bonjour ! Je peux vous expliquer votre dossier, les documents requis ou vous aider à améliorer votre profil.",
        }
        _lang_raw = st.session_state.get("chatbot_lang_mode", "auto").lower()
        # darija → ar : responses always in standard Arabic
        _lang = "ar" if _lang_raw == "darija" else _lang_raw
        _add_msg("assistant", _MESSAGES_BIENVENU.get(_lang, _MESSAGES_BIENVENU["auto"]))

    rtl     = is_rtl()
    side    = "left" if rtl else "right"
    cb_mode = st.session_state.get("chatbot_lang_mode", "AUTO")

    # ── CSS ───────────────────────────────────────────────────────────
    st.markdown(f"""
    <style>
    @keyframes fabPulse {{
      0%,100% {{ box-shadow: 0 6px 24px rgba(201,160,32,0.45); }}
      50%      {{ box-shadow: 0 6px 36px rgba(201,160,32,0.68); }}
    }}
    @keyframes panelIn {{
      from {{ opacity:0; transform:translateY(22px) scale(0.96); }}
      to   {{ opacity:1; transform:translateY(0) scale(1); }}
    }}
    @keyframes statusPulse {{
      0%,100%{{ opacity:1; transform:scale(1); }}
      50%{{ opacity:0.6; transform:scale(0.82); }}
    }}
    .st-key-abb_fab_btn {{
      position: fixed !important;
      bottom: 24px !important;
      {side}: 24px !important;
      z-index: 10001 !important;
      width: 62px !important;
    }}
    .st-key-abb_fab_btn button {{
      width: 62px !important; height: 62px !important;
      border-radius: 50% !important; font-size: 26px !important;
      padding: 0 !important;
      background: linear-gradient(135deg,#C9A020 0%,#F5C800 100%) !important;
      color: #4A3200 !important; border: none !important;
      animation: fabPulse 3s ease-in-out infinite !important;
      transition: transform 0.2s ease !important;
    }}
    .st-key-abb_fab_btn button:hover {{
      transform: scale(1.12) translateY(-2px) !important;
    }}
    .st-key-abb_lang_radio_bar {{
      position: fixed !important;
      pointer-events: none !important;
      bottom: 96px !important;
      {side}: 24px !important;
      z-index: 9999 !important;
    }}
    #cb-lang-bar {{
      position: fixed;
      bottom: 34px;
      {side}: 96px;
      z-index: 10001;
      display: flex;
      align-items: center;
      gap: 2px;
      background: rgba(26,16,0,0.88);
      border: 1px solid rgba(232,201,74,0.28);
      border-radius: 999px;
      padding: 5px 6px;
      backdrop-filter: blur(10px);
      box-shadow: 0 4px 20px rgba(58,39,0,0.35);
    }}
    #cb-lang-bar .cb-lbl {{
      font-size: 10px;
      font-weight: 600;
      color: #C9A020;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      padding: 0 8px 0 10px;
      white-space: nowrap;
      font-family: 'Inter', sans-serif;
    }}
    #cb-lang-bar .cp {{
      font-size: 12px;
      font-weight: 500;
      padding: 6px 13px;
      border-radius: 999px;
      color: rgba(255,253,244,0.65);
      letter-spacing: 0.02em;
      cursor: pointer;
      font-family: 'Inter', sans-serif;
      transition: all 0.18s;
      user-select: none;
      white-space: nowrap;
    }}
    #cb-lang-bar .cp:hover {{ color:#fff; background:rgba(255,255,255,0.08); }}
    #cb-lang-bar .cp.on {{
      background: linear-gradient(135deg,#E8C94A,#C9A020,#8B6D00);
      color: #3A2700;
      font-weight: 600;
      box-shadow: 0 2px 10px rgba(232,201,74,0.35);
    }}
    .st-key-abb_chat_panel {{
      position: fixed !important;
      bottom: 102px !important;
      {side}: 24px !important;
      width: 420px !important; max-width: 94vw !important;
      background: #FFF9EE !important;
      border: 1px solid rgba(201,160,32,0.30) !important;
      border-radius: 20px 20px 6px 20px !important;
      box-shadow: 0 14px 52px rgba(74,50,0,0.22) !important;
      z-index: 10000 !important; overflow: hidden !important;
      direction: {'rtl' if rtl else 'ltr'} !important;
      animation: panelIn 0.28s cubic-bezier(0.34,1.56,0.64,1) both !important;
    }}
    .st-key-abb_chat_panel > div {{ gap: 0 !important; }}
    .cb-header {{
      background: linear-gradient(135deg,#4A3200 0%,#6B4800 100%);
      padding: 14px 18px; border-bottom: 2px solid #C9A020;
      display: flex; align-items: center; gap: 12px; flex-shrink: 0;
    }}
    .cb-header .cb-ava {{
      width: 40px; height: 40px; border-radius: 50%;
      background: linear-gradient(135deg,#C9A020,#F5C800);
      display:flex; align-items:center; justify-content:center;
      color:#4A3200; font-size:20px; flex-shrink:0;
      box-shadow: 0 2px 10px rgba(197,160,32,0.38);
    }}
    .cb-title {{ font-weight:700; font-size:15px; color:#F5C800; font-family:'Fraunces',serif; }}
    .cb-status {{
      font-size:12px; color:rgba(245,200,0,0.70);
      margin-top:2px; display:flex; align-items:center; gap:6px;
    }}
    .cb-status-dot {{
      width:7px; height:7px; border-radius:50%; background:#4CAF50;
      animation: statusPulse 2s ease-in-out infinite; flex-shrink:0;
    }}
    .cb-body {{
      padding: 16px 16px 8px; background: #FFF9EE; max-height: 400px;
      overflow-y: auto; display: flex; flex-direction: column; gap: 10px;
    }}
    .cb-bot {{
      background:#fff; border:0.5px solid rgba(201,160,32,0.38);
      border-radius:14px 14px 14px 3px;
      padding:12px 16px; font-size:14px; max-width:85%; align-self:flex-start;
      color:#1A1200; line-height:1.65; box-shadow:0 2px 8px rgba(74,50,0,0.06);
    }}
    .cb-user {{
      background:linear-gradient(135deg,#C9A020 0%,#B08010 100%);
      color:#fff; font-weight:600;
      border-radius:14px 14px 3px 14px;
      padding:12px 16px; font-size:14px; max-width:85%; align-self:flex-end;
      line-height:1.65; box-shadow:0 4px 14px rgba(201,160,32,0.30);
    }}
    .cb-time {{ font-size:10px; color:rgba(74,50,0,0.38); margin-top:4px; }}
    .st-key-abb_chat_panel div[data-testid="stForm"] {{
      border: none !important; padding: 10px 16px 16px !important;
      background: #fff !important;
      border-top: 1px solid rgba(201,160,32,0.20) !important;
    }}
    .st-key-abb_chat_panel .stTextInput input {{
      border-radius: 999px !important;
      border: 1.5px solid rgba(201,160,32,0.32) !important;
      font-size: 14px !important; padding: 10px 18px !important;
      color: #1A1200 !important; background: #FFF9EE !important;
    }}
    .st-key-abb_chat_panel .stTextInput input:focus {{
      border-color: #C9A020 !important;
      box-shadow: 0 0 0 3px rgba(201,160,32,0.14) !important;
    }}
    .st-key-abb_chat_panel div[data-testid="stFormSubmitButton"] button {{
      border-radius: 50% !important; width: 44px !important; height: 44px !important;
      padding: 0 !important; font-size: 18px !important;
      background: linear-gradient(135deg,#C9A020,#F5C800) !important;
      color: #4A3200 !important; box-shadow: 0 3px 12px rgba(201,160,32,0.32) !important;
      border: none !important; transition: transform 0.15s ease !important;
    }}
    .st-key-abb_chat_panel div[data-testid="stFormSubmitButton"] button:hover {{
      transform: scale(1.10) !important;
    }}
    .cb-body::-webkit-scrollbar {{ width: 4px; }}
    .cb-body::-webkit-scrollbar-thumb {{ background:rgba(201,160,32,0.28); border-radius:4px; }}
    .st-key-abb_lang_picker {{
      position: fixed !important; bottom: 102px !important;
      {side}: 24px !important; width: 300px !important;
      max-width: 92vw !important; background: #FFF9EE !important;
      border: 1px solid rgba(201,160,32,0.30) !important;
      border-radius: 20px !important; overflow: hidden !important;
      box-shadow: 0 14px 52px rgba(74,50,0,0.22) !important;
      z-index: 10000 !important;
      animation: panelIn 0.28s cubic-bezier(0.34,1.56,0.64,1) both !important;
    }}
    .st-key-abb_lang_picker > div {{ gap: 0 !important; }}
    .st-key-abb_lang_picker .stColumn {{ padding: 4px 6px !important; }}
    .st-key-abb_lang_picker button {{
      background: #FFF3C4 !important;
      border: 1px solid rgba(201,160,32,0.35) !important;
      border-radius: 10px !important; font-size: 14px !important;
      font-weight: 600 !important; color: #4A3200 !important;
      padding: 10px 8px !important; width: 100% !important;
      transition: background 0.18s, color 0.18s !important;
    }}
    .st-key-abb_lang_picker button:hover {{
      background: #C9A020 !important; color: #fff !important;
      border-color: #C9A020 !important;
    }}
    </style>
    """, unsafe_allow_html=True)

    # ── Bouton FAB ────────────────────────────────────────────────────
    fab_open  = st.session_state.chat_open or st.session_state.show_lang_picker
    fab_label = "✕" if fab_open else "💬"
    if st.button(fab_label, key="abb_fab_btn"):
        if st.session_state.chat_open or st.session_state.show_lang_picker:
            st.session_state.chat_open = False
            st.session_state.show_lang_picker = False
        elif st.session_state.get("messages") or st.session_state.chat_lang_picked:
            st.session_state.chat_open = True
        else:
            st.session_state.show_lang_picker = True
        st.rerun()

    # ── Pill bar langue chatbot — st.radio natif (fixed) ─────────────
    # Sélecteurs scopés à .st-key-abb_lang_radio_bar pour ne pas
    # affecter les autres widgets radio de la page.
    st.markdown("""<style>
.st-key-abb_lang_radio_bar div[data-testid="stRadio"] {
    position: fixed;
    bottom: 72px;
    right: 16px;
    z-index: 9999;
    pointer-events: none;
}
.st-key-abb_lang_radio_bar div[data-testid="stRadio"] > div {
    pointer-events: all;
    display: flex;
    flex-direction: row;
    gap: 2px;
    background: #F5E6C8;
    padding: 4px 8px;
    border-radius: 20px;
    border: 1px solid #C9A84C;
}
.st-key-abb_lang_radio_bar div[data-testid="stRadio"] label {
    background: transparent;
    color: #8B5E0A;
    padding: 3px 9px;
    border-radius: 14px;
    font-size: 0.68rem;
    font-weight: 600;
    cursor: pointer;
    letter-spacing: 0.04em;
    pointer-events: all;
}
.st-key-abb_lang_radio_bar div[data-testid="stRadio"] label:has(input:checked) {
    background: #C9A84C;
    color: #FFFFFF;
}
.st-key-abb_lang_radio_bar div[data-testid="stRadio"] input { display: none; }
.st-key-abb_lang_radio_bar div[data-testid="stRadio"] > label { display: none; }
</style>""", unsafe_allow_html=True)

    with st.container(key="abb_lang_radio_bar"):
        _options  = ["FR", "AR", "EN"]
        _LANG_MAP = {"FR": "fr", "AR": "ar", "EN": "en"}
        _REV_MAP  = {"fr": "FR", "ar": "AR", "en": "EN", "darija": "FR", "AUTO": "FR"}
        _default_label = _REV_MAP.get(cb_mode, "FR")
        if _default_label not in _options:
            _default_label = "FR"
        _sel = st.radio(
            "LANGUE DU CHATBOT",
            _options,
            index=_options.index(_default_label),
            horizontal=True,
            key="chatbot_langue_radio",
            label_visibility="collapsed",
        )
        _new_mode = _LANG_MAP.get(_sel, "fr")
        if _new_mode != st.session_state.get("chatbot_lang_mode", "fr"):
            st.session_state["chatbot_lang_mode"] = _new_mode
            st.session_state["conversation_lang"] = None

    # ── Sélecteur langue (premier lancement) ──────────────────────────
    if st.session_state.show_lang_picker and not st.session_state.chat_open:
        with st.container(key="abb_lang_picker"):
            st.markdown("""
<div style="background:linear-gradient(135deg,#4A3200 0%,#6B4800 100%);
            padding:14px 18px;border-bottom:2px solid #C9A020;
            font-weight:700;font-size:14px;color:#F5C800;
            font-family:'Fraunces',serif;">
  &#128172; Choisir la langue du chatbot
</div>
<div style="height:4px;"></div>
""", unsafe_allow_html=True)
            lp_c1, lp_c2 = st.columns(2)
            for _col, (_code, _lbl) in zip([lp_c1, lp_c2],
                                            [("fr","FR Francais"),("ar","AR Arabe")]):
                with _col:
                    if st.button(_lbl, key=f"lp_{_code}", use_container_width=True):
                        st.session_state.chatbot_lang_mode = _code
                        st.session_state.conversation_lang = None
                        st.session_state.chat_lang_picked  = True
                        st.session_state.show_lang_picker  = False
                        st.session_state.chat_open         = True
                        st.rerun()
            lp_c3, lp_c4 = st.columns(2)
            for _col, (_code, _lbl) in zip([lp_c3, lp_c4],
                                            [("darija","MA Darija"),("en","EN English")]):
                with _col:
                    if st.button(_lbl, key=f"lp_{_code}", use_container_width=True):
                        st.session_state.chatbot_lang_mode = _code
                        st.session_state.conversation_lang = None
                        st.session_state.chat_lang_picked  = True
                        st.session_state.show_lang_picker  = False
                        st.session_state.chat_open         = True
                        st.rerun()
            st.markdown('<div style="height:8px;"></div>', unsafe_allow_html=True)

    # ── Panneau chat ──────────────────────────────────────────────────
    if st.session_state.chat_open:
        with st.container(key="abb_chat_panel"):
            st.markdown(f"""
<div class="cb-header">
  <div class="cb-ava">&#129302;</div>
  <div>
    <div class="cb-title">{t('chat_title')}</div>
    <div class="cb-status">
      <span class="cb-status-dot"></span>
      {t('chat_online')}
    </div>
  </div>
</div>
""", unsafe_allow_html=True)
            st.markdown(
                f'<div class="cb-body">{_bubbles_html(rtl)}</div>',
                unsafe_allow_html=True,
            )
            with st.form("abb_chat_form", clear_on_submit=True):
                ci, cb = st.columns([5, 1])
                with ci:
                    inp = st.text_input(
                        "msg", label_visibility="collapsed",
                        placeholder=t("chat_ph"),
                    )
                with cb:
                    sent = st.form_submit_button("Send")

            if sent and inp and inp.strip():
                _add_msg("user", inp.strip())
                rep = repondre_fn(inp.strip())
                _add_msg("assistant", rep)
                _did = st.session_state.get('dossier_id', '')
                if _did:
                    sauvegarder_conversation(_did, st.session_state.messages)
                st.rerun()


# ══════════════════════════════════════════════════════════════════════
#  ALIAS
# ══════════════════════════════════════════════════════════════════════
def render_chat_panel(repondre_fn, init_msg: str = ""):
    """Alias conservé pour ne rien casser dans page_eligibilite / page_resultat."""
    render_chat_fab(repondre_fn, init_msg)