"""
ui/components.py — Header + Chat popup (style Messenger)
========================================================
v6 — UX conversationnelle pure :
  • Suppression quick actions métier
  • Suppression barre langue flottante
  • Message d'accueil unique + 3 bulles langue dans le chat
  • Icône robot officielle comme bouton FAB et avatar header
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

# ══════════════════════════════════════════════════════════════════════
#  ROBOT ICON
# ══════════════════════════════════════════════════════════════════════
ROBOT_ICON_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "image.png"
)

def _robot_icon_b64() -> str | None:
    try:
        with open(ROBOT_ICON_PATH, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except Exception:
        return None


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
    return '<span style="font-size:22px;margin-right:8px;"></span>'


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

    # ── Boutons langue cachés — cliqués par le JS de la navbar (sans navigation) ──
    for _lcode in ("FR", "AR", "EN", "DRJ"):
        if st.button(_lcode, key=f"hdr_lang_{_lcode.lower()}"):
            st.session_state.lang = _lcode
            sync_langue()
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

    # onclick : trouve le bouton Streamlit caché par class puis par texte (fallback)
    lang_pills = ''
    for _code, _label in [("FR","FR"),("AR","AR"),("EN","EN"),("DRJ","DRJ")]:
        _active = 'abb-lp-on' if _code == current else ''
        _lkey   = _code.lower()
        lang_pills += (
            f'<span class="abb-lp {_active}" onclick="(function(){{'
            f'var b=document.querySelector(\'[class*=&quot;st-key-hdr_lang_{_lkey}&quot;] button\');'
            f'if(!b){{var all=document.querySelectorAll(\'button\');'
            f'for(var i=0;i<all.length;i++){{if(all[i].innerText.trim()===\'{_code}\'){{b=all[i];break;}}}}}}'
            f'if(b){{b.dispatchEvent(new MouseEvent(\'click\',{{bubbles:true,cancelable:true,view:window}}));'
            f'sessionStorage.setItem(\'abb_scroll\',window.scrollY);}}'
            f'}})()">{_label}</span>'
        )

    # ── Marqueur debug temporaire ─────────────────────────────────────
    st.markdown(
        '<div style="position:fixed;bottom:8px;left:8px;z-index:99999;'
        'background:#ff0000;color:#fff;font-size:11px;font-weight:700;'
        'padding:3px 8px;border-radius:4px;font-family:monospace;">'
        'RH-12345</div>',
        unsafe_allow_html=True
    )
    # ── Navbar directement dans la page parent : position:fixed 100vw garanti ──
    st.markdown(f"""
<script>
(function(){{var s=sessionStorage.getItem('abb_scroll');if(s){{window.scrollTo(0,parseInt(s));sessionStorage.removeItem('abb_scroll');}}}})();
</script>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:wght@600&family=Inter:wght@400;500;600;700&family=Noto+Naskh+Arabic:wght@400&display=swap" rel="stylesheet">
<style>
#abb-nav{{position:fixed;top:0;left:0;width:100vw;height:64px;z-index:9999;display:flex;align-items:center;justify-content:space-between;padding:0 36px;background:linear-gradient(135deg,#3A2700 0%,#5A3D08 60%,#2A1B00 100%);border-bottom:1px solid rgba(201,160,32,0.35);box-shadow:inset 0 1px 0 rgba(245,231,176,0.08),0 8px 30px rgba(58,39,0,0.25);box-sizing:border-box;}}
#abb-nav::after{{content:'';position:absolute;left:0;right:0;bottom:0;height:1px;background:linear-gradient(90deg,transparent,rgba(232,201,74,0.55),transparent);}}
#abb-nav .abb-brand{{display:flex;align-items:center;gap:14px;}}
#abb-nav .brand-logo{{height:44px;object-fit:contain;flex-shrink:0;max-width:200px;filter:brightness(1.8) drop-shadow(0 2px 8px rgba(201,160,32,0.40));}}
#abb-nav .brand-mark{{width:36px;height:36px;border-radius:10px;background:linear-gradient(135deg,#E8C94A 0%,#C9A020 50%,#8B6D00 100%);display:flex;align-items:center;justify-content:center;color:#3A2700;font-family:'Fraunces',serif;font-size:18px;font-weight:700;}}
#abb-nav .abb-navpills{{display:flex;gap:2px;background:rgba(0,0,0,0.25);border:1px solid rgba(232,201,74,0.18);border-radius:999px;padding:4px;}}
#abb-nav .abb-navlink{{font-size:12px;font-weight:500;padding:7px 14px;border-radius:999px;color:rgba(255,253,244,0.65);text-decoration:none;letter-spacing:0.02em;cursor:default;font-family:'Inter',sans-serif;}}
#abb-nav .abb-navlink.on{{background:linear-gradient(135deg,#E8C94A,#C9A020,#8B6D00);color:#3A2700;font-weight:600;box-shadow:0 2px 10px rgba(232,201,74,0.35);}}
#abb-nav .abb-navright{{display:flex;align-items:center;gap:12px;}}
#abb-nav .abb-langbar{{display:flex;gap:2px;background:rgba(0,0,0,0.25);border:1px solid rgba(232,201,74,0.18);border-radius:999px;padding:4px;}}
#abb-nav .abb-lp{{font-size:12px;font-weight:500;padding:7px 14px;border-radius:999px;color:rgba(255,253,244,0.65);letter-spacing:0.02em;cursor:pointer;font-family:'Inter',sans-serif;transition:all 0.18s;user-select:none;}}
#abb-nav .abb-lp:hover{{color:#fff;background:rgba(255,255,255,0.07);}}
#abb-nav .abb-lp.abb-lp-on{{background:linear-gradient(135deg,#E8C94A,#C9A020,#8B6D00);color:#3A2700;font-weight:600;box-shadow:0 2px 10px rgba(232,201,74,0.35);}}
#abb-nav .abb-agentblock{{display:flex;align-items:center;gap:10px;padding:5px 12px 5px 5px;border-radius:999px;background:rgba(255,255,255,0.06);border:1px solid rgba(232,201,74,0.18);}}
#abb-nav .abb-agentav{{width:28px;height:28px;border-radius:50%;background:linear-gradient(135deg,#E8C94A,#C9A020);display:flex;align-items:center;justify-content:center;color:#3A2700;font-size:10px;font-weight:700;font-family:'Inter',sans-serif;}}
#abb-nav .abb-agentname{{font-size:12px;color:#fff;font-weight:500;line-height:1.2;}}
#abb-nav .abb-agentrole{{font-size:9.5px;color:rgba(232,201,74,0.70);letter-spacing:0.1em;text-transform:uppercase;}}
div[class*="st-key-hdr_lang_"]{{position:fixed!important;left:-9999px!important;top:0!important;pointer-events:auto!important;opacity:0!important;}}
</style>
<div id="abb-nav">
  <div class="abb-brand">{_logo_img}</div>
  <div class="abb-navpills">{''.join(f'<a class="abb-navlink {"on" if k=="scoring" else ""}">{lbl}</a>' for k,lbl in nav_items)}</div>
  <div class="abb-navright">
    <div class="abb-langbar">{lang_pills}</div>
    {'<div class="abb-agentblock"><div class="abb-agentav">'+a_init+'</div><div><div class="abb-agentname">'+a_name+'</div><div class="abb-agentrole">'+a_sub+'</div></div></div>' if a_name else ''}
  </div>
</div>""", unsafe_allow_html=True)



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
    for m in st.session_state.get("messages", [])[-25:]:
        is_bot = m["role"] == "assistant"
        cls    = "cb-bot" if is_bot else "cb-user"
        align  = a_bot if is_bot else a_user
        avatar = "&#127974;" if is_bot else "&#128100;"
        html += f"""
<div style="display:flex;flex-direction:column;align-items:{align};margin-bottom:8px;">
  <div class="{cls}">{m['content']}</div>
  <div class="cb-time">{avatar} {m.get('time','')}</div>
</div>"""
    if st.session_state.get("_chat_pending"):
        html += f"""
<div style="display:flex;flex-direction:column;align-items:{a_bot};margin-bottom:8px;">
  <div class="cb-bot cb-typing">
    <span class="cb-dot"></span>
    <span class="cb-dot"></span>
    <span class="cb-dot"></span>
  </div>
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

    _WELCOME = (
        "Bonjour, je suis l'assistant ABB. "
        "Je peux vous aider à comprendre votre dossier, "
        "analyser votre décision de crédit et répondre à vos questions."
    )

    if not st.session_state.get("messages"):
        _add_msg("assistant", init_msg if init_msg else _WELCOME)

    rtl  = is_rtl()
    side = "left" if rtl else "right"

    _panel_just_opened = (
        st.session_state.chat_open
        and not st.session_state.get("_chat_panel_animated", False)
    )
    if st.session_state.chat_open:
        st.session_state["_chat_panel_animated"] = True
    else:
        st.session_state["_chat_panel_animated"] = False
    _panel_anim = (
        "animation: panelIn 0.28s cubic-bezier(0.34,1.56,0.64,1) both !important;"
        if _panel_just_opened else ""
    )

    # ── Robot icon base64 ─────────────────────────────────────────────
    _robot_b64 = _robot_icon_b64()
    _fab_img_css = ""
    if _robot_b64 and not st.session_state.chat_open:
        _fab_img_css = f"""
    .st-key-abb_fab_btn button {{
      background-image: url("data:image/png;base64,{_robot_b64}") !important;
      background-size: cover !important;
      background-position: center !important;
      background-repeat: no-repeat !important;
      background-color: transparent !important;
      clip-path: circle(50% at center) !important;
    }}
    .st-key-abb_fab_btn button span {{ font-size: 0 !important; color: transparent !important; }}
    """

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
      overflow: hidden !important;
    }}
    .st-key-abb_fab_btn button:hover {{
      transform: scale(1.12) translateY(-2px) !important;
    }}
    {_fab_img_css}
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
      {_panel_anim}
    }}
    .st-key-abb_chat_panel > div {{ gap: 0 !important; }}
    .cb-header {{
      background: linear-gradient(135deg,#4A3200 0%,#6B4800 100%);
      padding: 14px 18px; border-bottom: 2px solid #C9A020;
      display: flex; align-items: center; gap: 12px; flex-shrink: 0;
    }}
    .cb-header .cb-ava {{
      width: 40px; height: 40px; border-radius: 50%;
      background: transparent;
      display:flex; align-items:center; justify-content:center;
      flex-shrink:0; overflow: hidden;
      box-shadow: 0 2px 10px rgba(197,160,32,0.38);
    }}
    .cb-header .cb-ava img {{
      width: 40px; height: 40px; border-radius: 50%; object-fit: cover;
      clip-path: circle(50% at center);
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
    .cb-typing {{
      display: flex; align-items: center; gap: 4px;
      padding: 12px 18px !important; min-width: 55px;
    }}
    .cb-dot {{
      display: inline-block; width: 8px; height: 8px;
      border-radius: 50%; background: #C9A020; opacity: 0.6;
      animation: cbDotPulse 1.4s ease-in-out infinite;
    }}
    .cb-dot:nth-child(2) {{ animation-delay: 0.22s; }}
    .cb-dot:nth-child(3) {{ animation-delay: 0.44s; }}
    @keyframes cbDotPulse {{
      0%,80%,100% {{ transform: scale(0.65); opacity: 0.4; }}
      40% {{ transform: scale(1); opacity: 1; }}
    }}
    /* Bulles de sélection de langue dans le chat */
    .st-key-abb_lang_pills {{
      background: #FFF9EE !important;
      padding: 2px 16px 12px !important;
    }}
    .st-key-abb_lang_pills [data-testid="stColumns"] {{
      gap: 6px !important;
    }}
    .st-key-abb_lang_pills button {{
      font-size: 12px !important;
      font-weight: 600 !important;
      color: #6B4800 !important;
      background: rgba(201,160,32,0.10) !important;
      border: 1.5px solid rgba(201,160,32,0.45) !important;
      border-radius: 999px !important;
      padding: 5px 6px !important;
      min-height: 0 !important;
      height: auto !important;
      width: 100% !important;
      white-space: nowrap !important;
      letter-spacing: 0.02em !important;
      transition: background 0.15s, color 0.15s !important;
    }}
    .st-key-abb_lang_pills button:hover {{
      background: #C9A020 !important;
      color: #fff !important;
      border-color: #C9A020 !important;
    }}
    </style>
    """, unsafe_allow_html=True)

    # ── Bouton FAB ────────────────────────────────────────────────────
    fab_label = "×" if st.session_state.chat_open else "·"
    if st.button(fab_label, key="abb_fab_btn"):
        st.session_state.chat_open = not st.session_state.chat_open
        st.rerun()

    # ── Panneau chat ──────────────────────────────────────────────────
    if st.session_state.chat_open:
        # Construire l'avatar robot pour le header
        if _robot_b64:
            _avatar_html = (
                f'<img src="data:image/png;base64,{_robot_b64}" '
                f'style="width:40px;height:40px;border-radius:50%;'
                f'object-fit:cover;clip-path:circle(50% at center);">'
            )
        else:
            _avatar_html = '<span style="font-size:22px;">&#128736;</span>'

        with st.container(key="abb_chat_panel"):
            st.markdown(f"""
<div class="cb-header">
  <div class="cb-ava">{_avatar_html}</div>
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

            # ── Bulles de langue — visibles uniquement avant le 1er choix ──
            _msgs_all = st.session_state.get("messages", [])
            _only_greeting = (
                len(_msgs_all) == 1
                and _msgs_all[0]["role"] == "assistant"
                and not st.session_state.chat_lang_picked
                and not st.session_state.get("_chat_pending")
            )
            if _only_greeting:
                with st.container(key="abb_lang_pills"):
                    lc1, lc2, lc3 = st.columns(3)
                    _lang_choices = [
                        ("fr", "Français"),
                        ("ar", "العربية"),
                        ("en", "English"),
                    ]
                    for _col, (_code, _label) in zip([lc1, lc2, lc3], _lang_choices):
                        with _col:
                            if st.button(_label, key=f"cp_{_code}"):
                                st.session_state.chatbot_lang_mode = _code
                                st.session_state.conversation_lang = None
                                st.session_state.chat_lang_picked  = True
                                st.rerun()

            with st.form("abb_chat_form", clear_on_submit=True):
                ci, cb = st.columns([5, 1])
                with ci:
                    inp = st.text_input(
                        "msg", label_visibility="collapsed",
                        placeholder=t("chat_ph"),
                    )
                with cb:
                    sent = st.form_submit_button("Send")

            # ── Étape 1 : message user apparaît immédiatement ─────────────
            if sent and inp and inp.strip() and not st.session_state.get("_chat_pending"):
                st.session_state.chat_lang_picked = True
                _add_msg("user", inp.strip())
                st.session_state["_chat_pending"] = inp.strip()
                st.rerun()

            # ── Étape 2 : appel LLM + réponse bot ─────────────────────────
            if st.session_state.get("_chat_pending"):
                _pending_msg = st.session_state.pop("_chat_pending")
                rep = repondre_fn(_pending_msg)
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
