"""
pages/page_landing.py — Landing page Al Barid Bank v3
Style pixel-perfect selon screenshot de référence + abb_design_spec.md
Fonctionnalité intacte : navigation, langues, chatbot FAB
"""
import os
import base64
import datetime
import streamlit as st
from ui.translations import t, is_rtl, sync_langue, init_lang
from ui.components   import render_chat_fab
from ui.helpers      import repondre_chat


# ── Hero h1 avec balises <em> italic gold par langue ──────────────────
_HERO_H1 = {
    "FR":  "Plateforme <em>d'Éligibilité</em> au<br>Crédit<br><em>&amp; Scoring IA</em>",
    "AR":  "<em>منصة الأهلية</em><br>الائتمانية<br><em>والتسجيل الذكي</em>",
    "EN":  "Credit <em>Eligibility</em><br>&amp; <em>AI Scoring</em><br>Platform",
    "DRJ": "Plateforme <em>d'Éligibilité</em><br>au Crédit<br><em>&amp; Scoring IA</em>",
}

_HERO_SUB = {
    "FR":  "Réponse instantanée · Notation officielle Al Barid Bank conforme Bank Al-Maghrib.",
    "AR":  "استجابة فورية · تصنيف رسمي وفق متطلبات بنك المغرب.",
    "EN":  "Instant response · Official Al Barid Bank rating, Bank Al-Maghrib compliant.",
    "DRJ": "Réponse instantanée · Notation officielle conforme Bank Al-Maghrib.",
}

_BADGES = {
    "FR":  [("🔒","Sécurisé · TLS 1.3"), ("✦","IA + ABB · LightGBM"), ("⚡","Réponse instantanée"), ("🕊","Conforme BAM")],
    "AR":  [("🔒","مؤمَّن TLS 1.3"),      ("✦","ذكاء اصطناعي ABB"),    ("⚡","استجابة فورية"),      ("🕊","متوافق BAM")],
    "EN":  [("🔒","Secure · TLS 1.3"),    ("✦","AI + ABB · LightGBM"), ("⚡","Instant response"),   ("🕊","BAM Compliant")],
    "DRJ": [("🔒","Sécurisé TLS 1.3"),    ("✦","IA + ABB LightGBM"),   ("⚡","Réponse instantanée"),("🕊","Conforme BAM")],
}

_FEAT_GRID = {
    "FR":  [("Historique","Tous vos scores"),("Suivi","Dossiers en cours"),("Pièces","Justificatifs sécurisés"),("Conseiller","Recours direct")],
    "AR":  [("السجل","كل نقاطك"),("المتابعة","الملفات الجارية"),("الوثائق","المستندات الآمنة"),("المستشار","تدخل مباشر")],
    "EN":  [("History","All your scores"),("Follow-up","Ongoing files"),("Documents","Secure justifications"),("Advisor","Direct recourse")],
    "DRJ": [("Historique","Mzyan dyalk"),("Suivi","Dossiers en cours"),("Pièces","Documents sécurisés"),("Conseiller","Recours direct")],
}

_METRICS = {
    "FR":  [("Réponse","< 5 s"),("Fiabilité","Élevée"),("Coût","Gratuit")],
    "AR":  [("الاستجابة","< 5 ث"),("الموثوقية","عالية"),("التكلفة","مجاني")],
    "EN":  [("Response","< 5 s"),("Reliability","High"),("Cost","Free")],
    "DRJ": [("Réponse","< 5 s"),("Fiabilité","Élevée"),("Coût","Gratuit")],
}


def _logo_brand_html() -> str:
    """Retourne un img tag (data URI) avec le logo officiel, ou un brand-mark de fallback."""
    logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "..", "assets", "logo_abb.png")
    if os.path.isfile(logo_path):
        try:
            with open(logo_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            return f'<img src="data:image/png;base64,{b64}" class="lp-brand-logo" alt="Al Barid Bank">'
        except Exception:
            pass
    return '<div class="lp-brand-mark">ع</div>'


def _grain_b64() -> str:
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180">'
           '<filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.85" '
           'numOctaves="2" stitchTiles="stitch"/>'
           '<feColorMatrix values="0 0 0 0 0.55 0 0 0 0 0.42 0 0 0 0 0.08 0 0 0 0.07 0"/>'
           '</filter><rect width="100%" height="100%" filter="url(#n)"/></svg>')
    return base64.b64encode(svg.encode()).decode()


# ══════════════════════════════════════════════════════════════════════
#  CSS
# ══════════════════════════════════════════════════════════════════════
def _inject_css(direction: str):
    grain = _grain_b64()
    st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300;0,9..144,600;0,9..144,700;1,9..144,400;1,9..144,600&family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Noto+Naskh+Arabic:wght@400;600&display=swap');

/* ── Streamlit reset ── */
#MainMenu,header[data-testid="stHeader"],footer,.stDeployButton,
div[data-testid="stToolbar"]{{display:none!important;}}
.block-container{{padding:0!important;max-width:100%!important;}}
[data-testid="collapsedControl"]{{display:none;}}
body,.stApp{{direction:{direction};font-family:'Inter',sans-serif;font-size:13.5px;-webkit-font-smoothing:antialiased;}}
hr{{border:none!important;border-top:1px solid rgba(201,160,32,0.22)!important;}}
::-webkit-scrollbar{{width:4px;}}
::-webkit-scrollbar-thumb{{background:rgba(201,160,32,0.28);border-radius:4px;}}

/* ── App background ── */
.stApp{{
  background:
    radial-gradient(1200px 700px at 80% -10%,rgba(245,200,0,0.14),transparent 60%),
    radial-gradient(900px 600px at -10% 30%,rgba(201,160,32,0.12),transparent 55%),
    radial-gradient(700px 500px at 50% 110%,rgba(139,109,0,0.06),transparent 60%),
    #FBF6E9 !important;
  min-height:100vh;
}}

/* ── Grain overlay ── */
.lp-grain{{
  position:fixed;inset:0;pointer-events:none;z-index:0;
  background-image:url('data:image/svg+xml;base64,{grain}');
  background-repeat:repeat;mix-blend-mode:multiply;opacity:0.32;
}}

/* ════════════════════════════════════════
   NAVBAR — 64px sticky dark grad
   ════════════════════════════════════════ */
.lp-navbar{{
  position:sticky;top:0;z-index:100;height:64px;
  display:flex;align-items:center;justify-content:space-between;
  padding:0 36px;
  background:linear-gradient(135deg,#3A2700 0%,#5A3D08 60%,#2A1B00 100%);
  border-bottom:1px solid rgba(201,160,32,0.35);
  box-shadow:inset 0 1px 0 rgba(245,231,176,0.08),0 8px 30px rgba(58,39,0,0.25);
  direction:ltr;
}}
.lp-navbar::after{{
  content:'';position:absolute;left:0;right:0;bottom:0;height:1px;
  background:linear-gradient(90deg,transparent,rgba(232,201,74,0.55),transparent);
}}
/* Brand */
.lp-brand{{display:flex;align-items:center;gap:14px;}}
.lp-brand-mark{{
  width:36px;height:36px;border-radius:10px;flex-shrink:0;
  background:linear-gradient(135deg,#E8C94A 0%,#C9A020 50%,#8B6D00 100%);
  display:flex;align-items:center;justify-content:center;
  color:#3A2700;font-family:'Fraunces',serif;font-size:18px;font-weight:700;
  box-shadow:0 4px 14px rgba(232,201,74,0.45),inset 0 1px 0 rgba(255,255,255,0.4);
}}
.lp-brand-logo{{height:44px;object-fit:contain;flex-shrink:0;max-width:200px;filter:brightness(1.8) drop-shadow(0 2px 8px rgba(201,160,32,0.40));}}
.lp-brand-name{{font-family:'Fraunces',serif;font-size:16px;font-weight:600;color:#fff;line-height:1.1;}}
.lp-brand-sub{{font-size:10px;letter-spacing:0.18em;text-transform:uppercase;color:#E8C94A;margin-top:2px;}}
.lp-brand-ar{{
  font-family:'Noto Naskh Arabic',serif;font-size:15px;color:#E8C94A;opacity:0.9;
  border-left:1px solid rgba(232,201,74,0.3);padding-left:14px;margin-left:6px;
}}
/* Nav pills center */
.lp-nav-pills{{
  display:flex;gap:2px;
  background:rgba(0,0,0,0.25);border:1px solid rgba(232,201,74,0.18);
  border-radius:999px;padding:4px;
}}
.lp-nav-link{{
  font-size:12px;font-weight:500;padding:7px 14px;border-radius:999px;
  color:rgba(255,253,244,0.65);text-decoration:none;transition:all 180ms;
  letter-spacing:0.02em;cursor:default;
}}
.lp-nav-link.on{{
  background:linear-gradient(135deg,#E8C94A,#C9A020,#8B6D00);
  color:#3A2700;font-weight:600;box-shadow:0 2px 10px rgba(232,201,74,0.35);
}}
.lp-nav-link:hover:not(.on){{color:#fff;background:rgba(232,201,74,0.08);}}
/* Agent block right */
.lp-agent-block{{
  display:flex;align-items:center;gap:10px;
  padding:5px 14px 5px 5px;border-radius:999px;
  background:rgba(255,255,255,0.06);border:1px solid rgba(232,201,74,0.18);
}}
.lp-agent-av{{
  width:28px;height:28px;border-radius:50%;
  background:linear-gradient(135deg,#E8C94A,#C9A020);
  display:flex;align-items:center;justify-content:center;
  color:#3A2700;font-size:10px;font-weight:700;font-family:'Inter',sans-serif;
}}
.lp-agent-role{{font-size:9.5px;color:rgba(232,201,74,0.7);letter-spacing:0.1em;text-transform:uppercase;}}

/* Suppression du nom de l'agent comme demandé */
.lp-nav-cta{{
  background:#F5C800;color:#1A1200;
  padding:9px 18px;border-radius:999px;
  font-size:12.5px;font-weight:600;letter-spacing:0.02em;
  display:inline-flex;align-items:center;gap:6px;
  box-shadow:0 4px 14px rgba(245,200,0,0.35),inset 0 1px 0 rgba(255,255,255,0.5);
  white-space:nowrap;font-family:'Inter',sans-serif;
}}

/* ════════════════════════════════════════
   SUB-ROW — eyebrow + lang bar
   ════════════════════════════════════════ */
.lp-eyebrow-row{{padding:10px 40px 2px;position:relative;z-index:2;}}
.lp-eyebrow-txt{{
  font-family:'JetBrains Mono',monospace;
  font-size:10.5px;color:#A8895A;letter-spacing:0.20em;
  text-transform:uppercase;margin-top:6px;
  display:inline-flex;align-items:center;gap:8px;
}}
/* Language bar pill container — wraps the Streamlit buttons */
div[class*="st-key-lp_lang_bar"]{{
  display:flex!important;align-items:center!important;
  background:rgba(255,253,244,0.88)!important;
  backdrop-filter:blur(12px)!important;
  border:1px solid rgba(201,160,32,0.38)!important;
  border-radius:999px!important;padding:4px!important;
  gap:0!important;
  float:right;
}}
div[class*="st-key-lp_lang_bar"] > div{{gap:0!important;}}
/* Individual lang buttons */
div[class*="st-key-lp_lang_"] button{{
  background:transparent!important;border:none!important;
  color:rgba(80,55,0,0.65)!important;
  border-radius:999px!important;
  font-size:11px!important;font-weight:700!important;
  font-family:'JetBrains Mono',monospace!important;
  padding:4px 13px!important;
  min-height:0!important;height:30px!important;line-height:1!important;
  box-shadow:none!important;transition:all 0.18s!important;
  letter-spacing:0.08em!important;
}}
div[class*="st-key-lp_lang_"] button:hover{{
  background:rgba(201,160,32,0.14)!important;
  color:#3A2700!important;
}}
.lp-lang-pill-active{{
  display:inline-flex;align-items:center;justify-content:center;
  background:linear-gradient(135deg,#E8C94A,#C9A020)!important;
  color:#3A2700!important;border-radius:999px!important;
  padding:4px 13px!important;font-size:11px!important;font-weight:800!important;
  font-family:'JetBrains Mono',monospace!important;
  height:30px!important;line-height:1!important;letter-spacing:0.08em!important;
  white-space:nowrap;
}}

/* ════════════════════════════════════════
   HERO
   ════════════════════════════════════════ */
.lp-hero{{
  text-align:center;padding:52px 24px 28px;
  max-width:860px;margin:0 auto;
  position:relative;z-index:2;
  animation:fadeUp 0.55s cubic-bezier(0.22,1,0.36,1) both;
}}
.lp-hero h1{{
  font-family:'Fraunces',serif;
  font-size:clamp(2.5rem,5.5vw,3.8rem);
  font-weight:600;color:#1A1200;
  line-height:1.15;margin-bottom:16px;
  letter-spacing:-0.01em;
}}
.lp-hero h1 em{{
  font-style:italic;font-weight:400;
  background:linear-gradient(135deg,#C9A020 0%,#F5C800 45%,#B08010 100%);
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;
}}
.lp-hero-sub{{
  font-family:'Inter',sans-serif;
  font-size:14px;color:#7A5E15;line-height:1.65;
  margin-bottom:22px;font-weight:400;
  max-width:560px;margin-left:auto;margin-right:auto;
  text-align:center;        /* ← Fix 3 */
}}
.lp-hero-badges{{display:flex;justify-content:center;gap:8px;flex-wrap:wrap;margin-bottom:30px;}}
.lp-badge{{
  background:rgba(255,252,242,0.82);backdrop-filter:blur(6px);
  border:1px solid rgba(201,160,32,0.32);
  color:#7A5E15;padding:6px 14px;
  border-radius:999px;font-size:12px;font-weight:500;
}}

/* ── Divider ── */
.lp-divider{{
  display:flex;align-items:center;gap:16px;
  margin:0 auto 32px;max-width:400px;
  position:relative;z-index:2;padding:0 40px;
}}
.lp-dline{{flex:1;height:1px;background:linear-gradient(90deg,transparent,rgba(201,160,32,0.45));}}
.lp-dline.r{{background:linear-gradient(90deg,rgba(201,160,32,0.45),transparent);}}
.lp-dstar{{font-size:15px;color:#C9A020;opacity:0.65;flex-shrink:0;}}

/* ════════════════════════════════════════
   CARDS
   ════════════════════════════════════════ */
.lp-cards-wrap{{
  max-width:1140px;margin:0 auto;
  padding:0 32px 48px;
  position:relative;z-index:2;
  animation:fadeUp 0.55s 0.1s cubic-bezier(0.22,1,0.36,1) both;
}}
div[data-testid="stHorizontalBlock"]{{align-items:stretch!important;padding:0!important;}}

/* ── LEFT card (white/glass) ── */
.lp-card-left{{
  background:linear-gradient(145deg,#FFFAED 0%,#FFF3C4 60%,#FFF8DC 100%);backdrop-filter:blur(12px); /* ← Fix 2 */
  border:1.5px solid rgba(201,160,32,0.45); /* ← Fix 2 : bordure plus chaude */
  border-bottom:none;border-radius:20px 20px 0 0;
  padding:32px 28px 22px;
  position:relative;overflow:hidden;
  transition:border-color 0.22s;
  direction:{direction};
  min-height:420px;        /* ← Alignement cards */
}}
.lp-card-left:hover{{border-color:rgba(201,160,32,0.55);}}
.lp-card-ghost{{
  position:absolute;top:10px;right:16px;
  font-family:'Fraunces',serif;font-size:110px;font-weight:700;
  color:rgba(201,160,32,0.07);line-height:1;
  pointer-events:none;user-select:none;
}}

/* ── RIGHT card (dark gold) ── */
.lp-card-right{{
  background:linear-gradient(145deg,#2C1800 0%,#3E2600 45%,#1E1200 100%);
  border:1.5px solid rgba(201,160,32,0.38);
  border-bottom:none;border-radius:20px 20px 0 0;
  padding:32px 28px 22px;
  position:relative;overflow:hidden;
  direction:{direction};
  min-height:420px;        /* ← Alignement cards */
}}
.lp-card-right::before{{
  content:'';position:absolute;inset:0;
  background:radial-gradient(600px 400px at 80% -20%,rgba(232,201,74,0.08),transparent 60%);
  pointer-events:none;
}}
.lp-ribbon{{
  position:absolute;top:14px;right:14px;
  background:linear-gradient(135deg,#E8C94A,#C9A020);
  color:#3A2700;font-size:10px;font-weight:800;
  letter-spacing:0.12em;padding:5px 13px;
  border-radius:999px;font-family:'Inter',sans-serif;
  box-shadow:0 3px 10px rgba(201,160,32,0.35);
}}
/* ── Icon box ── */
.lp-icon-box{{
  width:58px;height:58px;border-radius:14px;
  display:flex;align-items:center;justify-content:center;
  margin-bottom:14px;flex-shrink:0;
}}
.lp-icon-box.dark-icon{{
  background:linear-gradient(135deg,#3A2700,#5A3D08);color:#E8C94A;
  box-shadow:0 6px 18px rgba(58,39,0,0.3),inset 0 1px 0 rgba(232,201,74,0.25);
}}
.lp-icon-box.gold-icon{{
  background:linear-gradient(135deg,#E8C94A,#C9A020,#8B6D00);color:#3A2700;
  box-shadow:0 6px 18px rgba(232,201,74,0.4),inset 0 1px 0 rgba(255,255,255,0.4);
}}
/* ── Card typography ── */
.lp-card-ew{{
  font-family:'JetBrains Mono',monospace;font-size:9.5px;
  text-transform:uppercase;letter-spacing:0.22em;margin-bottom:10px;
  display:flex;align-items:center;gap:6px;
}}
.lp-card-ew::before{{content:'—';margin-right:2px;}}
.lp-card-ew.ink{{color:#A8895A;}}
.lp-card-ew.gold{{color:rgba(201,160,32,0.8);}}
.lp-card-title{{
  font-family:'Fraunces',serif;font-size:26px;font-weight:600;
  margin-bottom:10px;letter-spacing:-0.01em;line-height:1.2;
}}
.lp-card-title.dark{{color:#1A1200;}}
.lp-card-title.white{{color:#fff;}}
.lp-card-desc{{font-size:13px;line-height:1.65;margin-bottom:0;}}
.lp-card-desc.ink{{color:#7A5E0E;}}
.lp-card-desc.soft{{color:rgba(232,201,74,0.65);}}

/* ── Feature grid (left card) ── */
.feat-grid{{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:18px;}}
.feat-cell{{
  background:rgba(255,255,255,0.7);
  border:1px solid rgba(201,160,32,0.18);border-radius:10px;padding:10px 14px;
}}
.feat-cell .fk{{
  font-size:9px;text-transform:uppercase;letter-spacing:0.16em;
  color:#A8895A;font-family:'JetBrains Mono',monospace;margin-bottom:3px;
}}
.feat-cell .fv{{font-size:13px;font-weight:500;color:#1A1200;}}

/* ── Metric chips (right card) ── */
.metric-chips{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:18px;}}
.metric-chip{{
  background:rgba(255,255,255,0.06);border:1px solid rgba(201,160,32,0.22);
  border-radius:10px;padding:10px 12px;
}}
.metric-chip .mk{{
  font-size:9px;text-transform:uppercase;letter-spacing:0.16em;
  color:rgba(201,160,32,0.55);font-family:'JetBrains Mono',monospace;margin-bottom:3px;
}}
.metric-chip .mv{{font-family:'JetBrains Mono',monospace;font-size:14px;font-weight:600;color:#E8C94A;}}

/* ── CTA buttons attached to card bottom ── */
div[class*="st-key-btn_client_lp"] button{{
  background:rgba(255,253,244,0.65)!important;
  color:#3A2700!important;
  border:1.5px solid rgba(201,160,32,0.38)!important;
  border-top:1px solid rgba(201,160,32,0.18)!important;
  border-radius:0 0 20px 20px!important;
  font-weight:600!important;font-size:14px!important;
  padding:15px!important;font-family:'Inter',sans-serif!important;
  transition:all 0.22s!important;
}}
div[class*="st-key-btn_client_lp"] button:hover{{
  background:rgba(201,160,32,0.08)!important;
  border-color:rgba(201,160,32,0.55)!important;
}}
div[class*="st-key-btn_nouveau_lp"] button{{
  background:linear-gradient(135deg,#E8C94A 0%,#C9A020 60%,#A08010 100%)!important;
  color:#3A2700!important;border:none!important;
  border-radius:0 0 20px 20px!important;
  font-weight:700!important;font-size:14px!important;
  padding:15px!important;font-family:'Inter',sans-serif!important;
  box-shadow:0 6px 20px rgba(201,160,32,0.38)!important;
  transition:all 0.22s!important;
}}
div[class*="st-key-btn_nouveau_lp"] button:hover{{
  box-shadow:0 8px 28px rgba(201,160,32,0.58)!important;
  transform:translateY(-1px)!important;
}}
div[class*="st-key-btn_client_lp"],
div[class*="st-key-btn_nouveau_lp"]{{margin-top:-4px!important;}}

/* ── FOOTER STRIP ── */
.lp-footer{{
  background:linear-gradient(135deg,#2A1B00 0%,#3A2700 50%,#1A0E00 100%);
  padding:18px 40px;border-top:1px solid rgba(201,160,32,0.28);
  display:flex;align-items:center;justify-content:space-between;
  flex-wrap:wrap;gap:12px;position:relative;z-index:2;
}}
.lp-foot-left{{
  font-family:'JetBrains Mono',monospace;
  font-size:10px;color:rgba(245,200,0,0.50);letter-spacing:0.14em;text-transform:uppercase;
}}
.lp-foot-badges{{display:flex;gap:10px;flex-wrap:wrap;}}
.lp-foot-badge{{
  font-size:10px;color:rgba(245,200,0,0.45);
  border:1px solid rgba(201,160,32,0.25);
  padding:4px 12px;border-radius:999px;
  font-family:'JetBrains Mono',monospace;
}}

/* ── FAB pulse ── */
@keyframes fabPulse{{
  0%,100%{{box-shadow:0 6px 24px rgba(201,160,32,0.50),0 0 0 0 rgba(201,160,32,0.30);}}
  50%{{box-shadow:0 8px 32px rgba(201,160,32,0.70),0 0 0 10px rgba(201,160,32,0);}}
}}
div[class*="st-key-abb_fab_btn"] button{{
  animation:fabPulse 2.8s ease-in-out infinite!important;
}}

@keyframes fadeUp{{from{{opacity:0;transform:translateY(18px);}}to{{opacity:1;transform:translateY(0);}}}}
</style>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  PAGE
# ══════════════════════════════════════════════════════════════════════
def page_landing(engines: dict):
    init_lang()
    sync_langue()

    current   = st.session_state.get("lang", "FR")
    direction = "rtl" if current == "AR" else "ltr"
    page_key  = st.session_state.get("page", "landing")

    _inject_css(direction)

    # Grain overlay
    st.markdown('<div class="lp-grain"></div>', unsafe_allow_html=True)

    # ── Agent info from session state ────────────────────────────────
    _ag      = st.session_state.get('agent', {})
    a_name   = (_ag.get('name', '') if isinstance(_ag, dict)
                else st.session_state.get('agent_name', ''))
    a_role   = (_ag.get('role', 'CONSEILLER') if isinstance(_ag, dict) else 'CONSEILLER')
    a_ville  = (_ag.get('ville', '') if isinstance(_ag, dict)
                else st.session_state.get('agent_ville', ''))
    a_init   = (''.join(w[0].upper() for w in a_name.split()[:2])
                if a_name else 'KE')
    a_sub    = f"{a_role}{' · ' + a_ville if a_ville else ''}"

    # ── NAVBAR ───────────────────────────────────────────────────────
    _brand_img = _logo_brand_html()
    st.markdown(f"""
<div class="lp-navbar">
  <!-- BRAND -->
  <div class="lp-brand">
    {_brand_img}
  </div>
  <!-- NAV PILLS -->
  <div class="lp-nav-pills">
    <a class="lp-nav-link on">Accueil</a>
    <a class="lp-nav-link">Simulation</a>
    <a class="lp-nav-link">Mon espace</a>
    <a class="lp-nav-link">Aide</a>
  </div>
  <!-- RIGHT: agent + CTA -->
  <div style="display:flex;align-items:center;gap:12px;">
    <div class="lp-agent-block">
      <div class="lp-agent-av">{a_init}</div>
      <div>
        <div class="lp-agent-role">{a_sub}</div>
      </div>
    </div>
    <div class="lp-nav-cta">+ IA + ABB</div>
  </div>
</div>
""", unsafe_allow_html=True)

    # ... (le reste du code reste identique : sub-row, hero, cards, footer, chat fab)

    # ── SUB-ROW : eyebrow LEFT  |  lang bar RIGHT ────────────────────
    c_ew, c_sp, c_fr, c_ar, c_en, c_drj = st.columns([4, 2.2, 0.85, 0.85, 0.85, 0.85])

    with c_ew:
        st.markdown("""
<div class="lp-eyebrow-txt" style="margin-top:8px;padding-left:40px;">
  — AL BARID BANK — 🔒 SÉCURISÉ —
</div>""", unsafe_allow_html=True)

    with st.container(key=f"lp_lang_bar_{page_key}"):
        for col, (label, code) in zip(
            [c_fr, c_ar, c_en, c_drj],
            [("🇫🇷 FR","FR"), ("🇸🇦 AR","AR"), ("🇬🇧 EN","EN"), ("🇲🇦 DRJ","DRJ")]
        ):
            with col:
                if current == code:
                    st.markdown(f'<div class="lp-lang-pill-active">{label}</div>',
                                unsafe_allow_html=True)
                else:
                    if st.button(label, key=f"lp_lang_{code}_{page_key}"):
                        st.session_state.lang = code
                        sync_langue()
                        st.rerun()

    # ── HERO ─────────────────────────────────────────────────────────
    hero_h1   = _HERO_H1.get(current, _HERO_H1["FR"])
    hero_sub  = _HERO_SUB.get(current, _HERO_SUB["FR"])
    badges    = _BADGES.get(current, _BADGES["FR"])
    badges_html = ''.join(
        f'<span class="lp-badge">{ic} {lb}</span>' for ic, lb in badges
    )

    st.markdown(f"""
<div class="lp-hero">
  <h1>{hero_h1}</h1>
  <p style="text-align:center !important; width:100% !important; display:block !important; margin:0 auto !important;">{hero_sub}</p>
  <p style="font-size:0.72rem;text-align:center;color:#9E8A6E;margin-top:10px;margin-bottom:0;">IA peut faire des erreurs.</p>
  <div class="lp-hero-badges">{badges_html}</div>
</div>
<div class="lp-divider">
  <div class="lp-dline"></div>
  <div class="lp-dstar">✦</div>
  <div class="lp-dline r"></div>
</div>
""", unsafe_allow_html=True)

    # ── CARDS ─────────────────────────────────────────────────────────
    feats   = _FEAT_GRID.get(current, _FEAT_GRID["FR"])
    metrics = _METRICS.get(current, _METRICS["FR"])

    feats_html = ''.join(
        f'<div class="feat-cell"><div class="fk">{k}</div><div class="fv">{v}</div></div>'
        for k, v in feats
    )
    chips_html = ''.join(
        f'<div class="metric-chip"><div class="mk">{k}</div><div class="mv">{v}</div></div>'
        for k, v in metrics
    )

    c_title = t('c_title')
    c_desc  = t('c_desc')
    c_btn   = t('c_btn')
    n_title = t('n_title')
    n_desc  = t('n_desc')
    n_btn   = t('n_btn')

    st.markdown('<div class="lp-cards-wrap">', unsafe_allow_html=True)
    col1, col2 = st.columns(2, gap="medium")

    with col1:
        st.markdown(f"""
<div class="lp-card-left">
  <div class="lp-card-ghost">01</div>
  <div class="lp-icon-box dark-icon">
    <svg width="26" height="26" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2"
         stroke-linecap="round" stroke-linejoin="round">
      <circle cx="12" cy="8" r="4"/>
      <path d="M4 20c0-4 3.6-7 8-7s8 3 8 7"/>
    </svg>
  </div>
  <div class="lp-card-ew ink">ESPACE AUTHENTIFIÉ</div>
  <h2 class="lp-card-title dark">{c_title}</h2>
  <p class="lp-card-desc ink">{c_desc}</p>
  <div class="feat-grid">{feats_html}</div>
</div>""", unsafe_allow_html=True)
        if st.button(f"{c_btn} →", key="btn_client_lp", use_container_width=True):
            st.session_state.page = "auth"
            st.rerun()

    with col2:
        st.markdown(f"""
<div class="lp-card-right">
  <div class="lp-ribbon">✦ RECOMMANDÉ</div>
  <div class="lp-icon-box gold-icon">
    <svg width="26" height="26" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2"
         stroke-linecap="round" stroke-linejoin="round">
      <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
    </svg>
  </div>
  <div class="lp-card-ew gold">SIMULATION LIBRE · SANS INSCRIPTION</div>
  <h2 class="lp-card-title white">{n_title}</h2>
  <p class="lp-card-desc soft">{n_desc}</p>
  <div class="metric-chips">{chips_html}</div>
</div>""", unsafe_allow_html=True)
        if st.button(f"{n_btn} →", key="btn_nouveau_lp", use_container_width=True):
            st.session_state.page = "eligibilite"
            st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

    # ── FOOTER ───────────────────────────────────────────────────────
    yr = datetime.datetime.now().year
    st.markdown(f"""
<div class="lp-footer">
  <div class="lp-foot-left">© {yr} Al Barid Bank · {t('footer')}</div>
  <div class="lp-foot-badges">
    <span class="lp-foot-badge">BAM Conforme</span>
    <span class="lp-foot-badge">ISO 27001</span>
    <span class="lp-foot-badge">TLS 1.3</span>
    <span class="lp-foot-badge">RGPD</span>
  </div>
</div>
""", unsafe_allow_html=True)

    # ── CHAT FAB ─────────────────────────────────────────────────────
    render_chat_fab(
        repondre_fn=lambda msg: repondre_chat(msg, engines),
        init_msg=t("chat_welcome"),
    )