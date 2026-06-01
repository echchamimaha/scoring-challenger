"""
ui/styles.py — CSS premium Al Barid Bank v4
Design system : Fraunces · Inter · JetBrains Mono · Noto Naskh Arabic
Source de vérité : abb_scoring_v2.html
"""
import streamlit as st
from ui.translations import is_rtl


def inject_css():
    rtl    = is_rtl()
    dir_   = "rtl" if rtl else "ltr"
    br_bot = "14px 14px 14px 2px" if not rtl else "14px 14px 2px 14px"
    br_usr = "14px 14px 2px 14px" if not rtl else "14px 14px 14px 2px"
    ta     = "right" if rtl else "left"
    rtl_in = "[dir='rtl'] label,[dir='rtl'] .stTextInput input{text-align:right;}" if rtl else ""

    css = f"""
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Noto+Naskh+Arabic:wght@400;500;700&display=swap');

/* ── CSS CUSTOM PROPERTIES (exact abb_scoring_v2.html palette) ── */
:root {{
  --navbar:      #3A2700;
  --navbar-2:    #5A3D08;
  --gold:        #C9A020;
  --gold-2:      #E8C94A;
  --gold-3:      #F5E7B0;
  --gold-tint:   #FFF3C4;
  --yellow:      #F5C800;
  --cream:       #FBF6E9;
  --cream-2:     #FFFCF2;
  --ink:         #1A1200;
  --ink-soft:    #7A5E0E;
  --ink-mute:    #A8895A;
  --green:       #1A6B3C;
  --green-2:     #2EA05A;
  --red:         #8B1A1A;
  --red-2:       #C0392B;
  --line:        rgba(201,160,32,0.22);
  --line-strong: rgba(201,160,32,0.45);
  --glass:       rgba(255,253,244,0.72);
  --shadow-sm:   0 1px 2px rgba(58,39,0,0.04),0 2px 8px rgba(201,160,32,0.06);
  --shadow-md:   0 4px 16px rgba(58,39,0,0.06),0 10px 30px rgba(201,160,32,0.08);
  --shadow-lg:   0 20px 60px rgba(58,39,0,0.18),0 6px 20px rgba(201,160,32,0.12);
  --grad-gold:   linear-gradient(135deg,#E8C94A 0%,#C9A020 50%,#8B6D00 100%);
  --grad-dark:   linear-gradient(135deg,#3A2700 0%,#5A3D08 60%,#2A1B00 100%);
  --grad-red:    linear-gradient(135deg,#C0392B 0%,#8B1A1A 100%);
  --grad-green:  linear-gradient(135deg,#2EA05A 0%,#1A6B3C 100%);
}}

/* ── STREAMLIT RESET ── */
#MainMenu,header[data-testid="stHeader"],footer,
.stDeployButton,div[data-testid="stToolbar"]{{display:none!important;}}
.block-container{{padding:0!important;max-width:100%!important;}}
[data-testid="collapsedControl"]{{display:none;}}
body,.stApp{{
  direction:{dir_};
  font-family:'Inter',sans-serif;
  font-size:13.5px;
  color:var(--ink);
  -webkit-font-smoothing:antialiased;
  text-rendering:optimizeLegibility;
}}
hr{{border:none!important;border-top:1px solid rgba(201,160,32,0.22)!important;}}
::-webkit-scrollbar{{width:4px;}}
::-webkit-scrollbar-thumb{{background:rgba(201,160,32,0.28);border-radius:4px;}}

/* ── APP BACKGROUND (spec §3) ── */
.stApp{{
  background:
    radial-gradient(1200px 600px at 85% -10%,rgba(245,200,0,0.10),transparent 60%),
    radial-gradient(900px 500px at -10% 20%,rgba(201,160,32,0.10),transparent 55%),
    radial-gradient(700px 500px at 50% 100%,rgba(139,109,0,0.05),transparent 60%),
    var(--cream) !important;
  min-height:100vh;
}}
/* Grain texture */
.stApp::before{{
  content:'';position:fixed;inset:0;pointer-events:none;z-index:1;opacity:0.35;mix-blend-mode:multiply;
  background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0.55  0 0 0 0 0.42  0 0 0 0 0.08  0 0 0 0.07 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
}}

/* ── NAVBAR (spec abb_scoring_v2.html) ── */
.navbar{{
  position:sticky;top:0;z-index:100;
  background:var(--grad-dark);
  height:64px;display:flex;align-items:center;justify-content:space-between;
  padding:0 36px;color:#fff;
  border-bottom:1px solid rgba(201,160,32,0.35);
  box-shadow:0 1px 0 rgba(245,231,176,0.08) inset,0 8px 30px rgba(58,39,0,0.25);
  direction:ltr;
}}
.navbar::after{{content:'';position:absolute;left:0;right:0;bottom:0;height:1px;background:linear-gradient(90deg,transparent,rgba(232,201,74,0.55),transparent);}}
.brand{{display:flex;align-items:center;gap:14px;}}
.brand-mark{{
  width:36px;height:36px;border-radius:10px;
  background:var(--grad-gold);
  display:flex;align-items:center;justify-content:center;
  color:#3A2700;font-family:'Fraunces',serif;font-weight:700;font-size:18px;
  box-shadow:0 4px 14px rgba(232,201,74,0.45),inset 0 1px 0 rgba(255,255,255,0.4);
  flex-shrink:0;
}}
.brand-text{{display:flex;flex-direction:column;line-height:1.1;}}
.brand-text .t1{{font-family:'Fraunces',serif;font-size:16px;font-weight:600;letter-spacing:0.01em;color:#fff;}}
.brand-text .t2{{font-size:10px;letter-spacing:0.18em;text-transform:uppercase;color:#E8C94A;margin-top:2px;}}
.brand .ar{{font-family:'Noto Naskh Arabic',serif;font-size:15px;color:#E8C94A;opacity:0.9;margin-left:6px;border-left:1px solid rgba(232,201,74,0.3);padding-left:14px;}}
.nav-center{{display:flex;gap:4px;background:rgba(0,0,0,0.25);border:1px solid rgba(232,201,74,0.18);border-radius:999px;padding:4px;}}
.nav-center a{{font-size:12px;font-weight:500;padding:7px 14px;border-radius:999px;color:rgba(255,253,244,0.65);transition:all 180ms;letter-spacing:0.02em;text-decoration:none;}}
.nav-center a:hover{{color:#fff;background:rgba(232,201,74,0.10);}}
.nav-center a.on{{background:var(--grad-gold);color:#3A2700;font-weight:600;box-shadow:0 2px 10px rgba(232,201,74,0.35);}}
.nav-right{{display:flex;align-items:center;gap:14px;}}
.nav-cta{{
  background:var(--yellow);color:var(--ink);
  padding:9px 18px;border-radius:999px;
  font-size:12.5px;font-weight:600;letter-spacing:0.02em;
  display:inline-flex;align-items:center;gap:8px;
  transition:all 180ms;
  box-shadow:0 4px 14px rgba(245,200,0,0.35),inset 0 1px 0 rgba(255,255,255,0.5);
  text-decoration:none;
  font-family:'Inter',sans-serif;
}}
.nav-cta:hover{{transform:translateY(-1px);box-shadow:0 6px 20px rgba(245,200,0,0.5);}}

/* ── LANG PILLS ── */
.lang-pill{{
  display:inline-block;
  background:var(--grad-gold);
  color:#3A2700;
  border-radius:999px;padding:4px 14px;font-size:11px;
  font-weight:800;text-align:center;
  box-shadow:0 2px 8px rgba(201,160,32,0.28);
  font-family:'Inter',sans-serif;
}}
.cb-lang-pill{{
  display:inline-block;background:#1A7A4A;color:#fff;
  border-radius:999px;padding:3px 10px;font-size:10px;font-weight:700;
}}
.cb-lang-row{{font-size:10px;color:var(--ink-soft);padding-top:6px;font-weight:600;}}

/* ── LANG BUTTONS ── */
div[class*="st-key-hdr_lang_"] button {{
  background:transparent!important;
  border:1.5px solid rgba(201,160,32,0.38)!important;
  color:rgba(255,253,244,0.70)!important;
  border-radius:999px!important;
  font-size:11px!important;font-weight:600!important;
  padding:3px 10px!important;
  min-height:0!important;height:28px!important;
  box-shadow:none!important;
  transition:all 0.18s ease!important;
  letter-spacing:0.02em!important;
}}
div[class*="st-key-hdr_lang_"] button:hover {{
  background:rgba(201,160,32,0.13)!important;
  color:#F5C800!important;
  border-color:var(--gold)!important;
}}
div[class*="st-key-cb_lang_"] button {{
  background:transparent!important;
  border:1px solid rgba(26,122,74,0.32)!important;
  color:#1A6B3C!important;
  border-radius:999px!important;
  font-size:10px!important;font-weight:600!important;
  padding:2px 8px!important;
  min-height:0!important;height:26px!important;
  box-shadow:none!important;
  transition:all 0.18s ease!important;
}}
div[class*="st-key-cb_lang_"] button:hover {{
  background:rgba(26,122,74,0.10)!important;
  border-color:#1A7A4A!important;
}}

/* ── GLOBAL CTA BUTTONS ── */
.stButton>button{{
  background:var(--grad-gold)!important;
  color:#3A2700!important;border:none!important;
  border-radius:10px!important;font-weight:600!important;
  padding:10px!important;font-family:'Inter',sans-serif!important;
  box-shadow:var(--shadow-sm)!important;
  transition:transform 0.2s ease,box-shadow 0.2s ease!important;
}}
.stButton>button:hover{{
  transform:translateY(-2px)!important;
  box-shadow:var(--shadow-md)!important;
}}

/* ── INPUTS ── */
.stTextInput input,.stNumberInput input{{
  border-radius:10px!important;
  border:1.5px solid var(--line)!important;
  background:#fff!important;
  font-family:'Inter',sans-serif!important;
  text-align:{ta}!important;color:var(--ink)!important;
}}
.stTextInput input:focus,.stNumberInput input:focus{{
  border-color:var(--gold)!important;
  box-shadow:0 0 0 3px rgba(201,160,32,0.14)!important;
}}

/* ── CHAT BUBBLES (RTL-aware) ── */
.bubble-bot {{
  background:#fff;
  border:0.5px solid rgba(201,160,32,0.38);
  border-radius:{br_bot};
  padding:11px 15px;font-size:13.5px;max-width:88%;
  color:var(--ink);line-height:1.65;
  box-shadow:0 2px 8px rgba(74,50,0,0.06);
}}
.bubble-user {{
  background:var(--grad-gold);
  color:#3A2700;font-weight:600;
  border-radius:{br_usr};
  padding:11px 15px;font-size:13.5px;max-width:88%;
  line-height:1.65;
  box-shadow:0 4px 14px rgba(201,160,32,0.30);
}}
.bubble-time {{font-size:10px;color:rgba(74,50,0,0.40);text-align:{ta};margin-top:4px;}}

/* ── STATUS DOT ── */
.status-dot {{
  display:inline-block;width:7px;height:7px;
  border-radius:50%;background:#4CAF50;
  animation:statusPulse 2s ease-in-out infinite;
}}
@keyframes statusPulse {{
  0%,100%{{opacity:1;transform:scale(1);}}
  50%{{opacity:0.6;transform:scale(0.85);}}
}}

/* ── TYPING DOTS ── */
.typing-dots {{display:flex;gap:5px;align-items:center;padding:4px 0;}}
.typing-dots span {{
  width:7px;height:7px;border-radius:50%;
  background:var(--gold);
  animation:typingBounce 1.2s ease infinite;
}}
.typing-dots span:nth-child(2){{animation-delay:0.2s;}}
.typing-dots span:nth-child(3){{animation-delay:0.4s;}}
@keyframes typingBounce {{
  0%,80%,100%{{transform:scale(0.7);opacity:0.4;}}
  40%{{transform:scale(1.1);opacity:1;}}
}}

/* ── ANIMATIONS ── */
@keyframes fadeUp{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:translateY(0)}}}}
@keyframes kpiIn{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:translateY(0)}}}}
@keyframes pulseDot{{0%,100%{{opacity:1}}50%{{opacity:0.35}}}}

{rtl_in}
"""
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
