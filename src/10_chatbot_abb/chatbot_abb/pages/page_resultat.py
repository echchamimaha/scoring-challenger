"""
pages/page_resultat.py — Résultat scoring premium Al Barid Bank
"""
import datetime
import streamlit as st
import streamlit.components.v1 as components

from ui.translations  import t
from ui.components    import render_header, render_chat_panel, _robot_icon_b64 as _rcb, _bubbles_html as _bub, _add_msg as _amsg_r
from ui.helpers       import repondre_chat, nom_shap, _humaniser_raison
from ui.upload_widget import render_upload_section
from ui.format_utils  import format_anciennete
from core.shared_store import sauvegarder_conversation

_TS       = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
_LANG_MAP = {"FR": "fr", "AR": "ar", "EN": "en", "DRJ": "darija"}

_SPARK_PTS = "0,22 25,20 50,24 75,18 100,16 125,14 150,17 175,13 200,11"

_SHORT_SUBS = {
    "FR":  "Explication SHAP par variable, conformité Al Barid Bank, traçabilité complète de la décision.",
    "AR":  "تفسير SHAP حسب المتغير، الامتثال لبنك البريد، تتبع كامل للقرار.",
    "EN":  "SHAP explanation by variable, Al Barid Bank compliance, complete decision traceability.",
    "DRJ": "Chrah SHAP b kull variable, conformité Al Barid Bank, traçabilité complète dyal décision.",
}

_BANNER_GRADS = {
    'ACCORD':      'linear-gradient(135deg,#2EA05A 0%,#1A6B3C 100%)',
    'ALERTE':      'linear-gradient(135deg,#E8C94A 0%,#C9A020 50%,#8B6D00 100%)',
    'REFUSE':      'linear-gradient(135deg,#C0392B 0%,#8B1A1A 100%)',
    'REFUSE_ELIG': 'linear-gradient(135deg,#C0392B 0%,#8B1A1A 100%)',
}
_BANNER_SHADOWS = {
    'ACCORD':      '0 20px 50px -10px rgba(26,107,60,0.40),inset 0 1px 0 rgba(255,255,255,0.12)',
    'ALERTE':      '0 20px 50px -10px rgba(139,105,0,0.35),inset 0 1px 0 rgba(255,255,255,0.15)',
    'REFUSE':      '0 20px 50px -10px rgba(139,26,26,0.45),inset 0 1px 0 rgba(255,255,255,0.12)',
    'REFUSE_ELIG': '0 20px 50px -10px rgba(139,26,26,0.45),inset 0 1px 0 rgba(255,255,255,0.12)',
}


def _note_color(note: str) -> str:
    if not note or note in ('N/A', '—', ''):
        return 'gold'
    if note.startswith('BBB'):
        return 'green'
    if note.startswith('BB'):
        return 'gold'
    return 'red'


def get_note_display(note_abb: str) -> tuple:
    note = note_abb if note_abb and note_abb not in ('N/A', '') else '—'
    return note, _note_color(note)


_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,600;0,9..144,700;1,9..144,400&family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Noto+Naskh+Arabic:wght@400;700&display=swap');

:root {
  --navbar:      #3A2700;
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
  --grad-gold:   linear-gradient(135deg,#E8C94A 0%,#C9A020 50%,#8B6D00 100%);
  --grad-dark:   linear-gradient(135deg,#3A2700 0%,#5A3D08 60%,#2A1B00 100%);
  --grad-red:    linear-gradient(135deg,#C0392B 0%,#8B1A1A 100%);
  --grad-green:  linear-gradient(135deg,#2EA05A 0%,#1A6B3C 100%);
  --shadow-sm:   0 1px 2px rgba(58,39,0,0.04),0 2px 8px rgba(201,160,32,0.06);
  --shadow-md:   0 4px 16px rgba(58,39,0,0.06),0 10px 30px rgba(201,160,32,0.08);
  --shadow-lg:   0 20px 60px rgba(58,39,0,0.18),0 6px 20px rgba(201,160,32,0.12);
}

.stApp {
  background:
    radial-gradient(1200px 600px at 85% -10%,rgba(245,200,0,0.10),transparent 60%),
    radial-gradient(900px 500px at -10% 20%,rgba(201,160,32,0.10),transparent 55%),
    radial-gradient(700px 500px at 50% 100%,rgba(139,109,0,0.05),transparent 60%),
    var(--cream) !important;
  min-height:100vh;
}
.stApp::before {
  content:''; position:fixed; inset:0; pointer-events:none; z-index:0;
  opacity:0.30; mix-blend-mode:multiply;
  background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0.55  0 0 0 0 0.42  0 0 0 0 0.08  0 0 0 0.07 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
}

.res-wrap { max-width:1120px; margin:0 auto; padding:24px 14px 96px; font-family:'Inter',sans-serif; color:var(--ink); position:relative; z-index:2; }

.hero-section { display:flex; align-items:flex-start; justify-content:space-between; gap:32px; padding:28px 36px 0; margin-bottom:18px; }
.hero-left { flex:1; }
.hero-tag { font-family:'JetBrains Mono',monospace; font-size:10px; text-transform:uppercase; letter-spacing:0.22em; color:var(--gold); margin-bottom:12px; display:flex; align-items:center; gap:8px; }
.hero-tag::before { content:''; display:inline-block; width:20px; height:1px; background:var(--gold); }
.hero-title { font-family:'Fraunces',serif; font-size:34px; font-weight:500; color:var(--ink); line-height:1.12; margin-bottom:0; letter-spacing:-0.02em; }
.hero-title em { font-style:italic; background:var(--grad-gold); background-clip:text; -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.hero-sub { font-size:14px; color:var(--ink-soft); line-height:1.7; max-width:44rem; margin-top:10px; }

/* Banner coins haut arrondis seulement — la barre boutons ferme les coins bas */
.banner {
  position:relative; overflow:hidden;
  border-radius:18px 18px 0 0;
  padding:22px 28px 20px;
  display:flex; align-items:center; gap:20px;
  margin:18px 0 0;
  animation:fadeUp 500ms cubic-bezier(.2,.7,.2,1);
}
.banner::before { content:''; position:absolute; inset:0; pointer-events:none; background:radial-gradient(600px 200px at 100% 50%,rgba(255,255,255,0.10),transparent 60%); }
.banner::after { content:''; position:absolute; left:0; top:0; bottom:0; width:4px; background:linear-gradient(180deg,rgba(255,255,255,0.5),rgba(255,255,255,0.5) 50%,transparent); border-radius:18px 0 0 0; }
.banner.red   { background:var(--grad-red);   box-shadow:none; }
.banner.gold  { background:var(--grad-gold);  box-shadow:none; }
.banner.green { background:var(--grad-green); box-shadow:none; }
.bn-ic { flex-shrink:0; width:44px; height:44px; border-radius:12px; background:rgba(255,255,255,0.16); backdrop-filter:blur(4px); border:1px solid rgba(255,255,255,0.2); display:flex; align-items:center; justify-content:center; }
.bn-body { flex:1; color:#fff; }
.bn-tag { display:inline-block; margin-bottom:7px; font-size:10px; letter-spacing:0.2em; text-transform:uppercase; background:rgba(0,0,0,0.18); padding:3px 10px; border-radius:999px; font-family:'JetBrains Mono',monospace; }
.bn-ttl { font-family:'Fraunces',serif; font-size:22px; font-weight:600; margin-bottom:4px; line-height:1.2; }
.bn-sub { font-size:13px; opacity:0.92; margin-bottom:0; line-height:1.5; }
.bn-meta { flex-shrink:0; border-left:1px solid rgba(255,255,255,0.18); padding-left:20px; color:rgba(255,255,255,0.90); min-width:130px; }
.bn-meta .ml { font-size:9.5px; text-transform:uppercase; letter-spacing:0.16em; opacity:0.72; margin-bottom:2px; font-family:'JetBrains Mono',monospace; }
.bn-meta .mv { font-family:'JetBrains Mono',monospace; font-size:13px; font-weight:600; margin-bottom:10px; }

.res-card { background:var(--glass); backdrop-filter:blur(10px); border:1px solid var(--line); border-radius:18px; padding:22px 24px; box-shadow:var(--shadow-sm); position:relative; overflow:hidden; }
.res-card::before { content:''; position:absolute; left:0; right:0; top:0; height:1px; background:linear-gradient(90deg,transparent,var(--gold-2),transparent); opacity:0.6; }
.card-h { display:flex; align-items:center; gap:10px; margin-bottom:18px; }
.card-h h2 { font-family:'Fraunces',serif; font-size:17px; font-weight:600; color:var(--ink); margin:0; }
.ch-dot { width:7px; height:7px; border-radius:50%; flex-shrink:0; background:var(--gold); box-shadow:0 0 6px rgba(201,160,32,0.6); }
.ch-dot.red   { background:var(--red-2);   box-shadow:0 0 6px rgba(192,57,43,0.6); }
.ch-dot.green { background:var(--green-2); box-shadow:0 0 6px rgba(46,160,90,0.6); }
.ch-badge { margin-left:auto; padding:3px 10px; border-radius:999px; font-size:11px; font-weight:600; font-family:'JetBrains Mono',monospace; background:rgba(201,160,32,0.12); color:var(--gold); border:1px solid var(--line); }
.ch-badge.green { background:rgba(46,160,90,0.12); color:var(--green); border-color:rgba(46,160,90,0.25); }
.ch-badge.red   { background:rgba(192,57,43,0.12); color:var(--red-2); border-color:rgba(192,57,43,0.25); }
.ch-badge.live::before { content:''; display:inline-block; width:6px; height:6px; border-radius:50%; background:var(--green-2); margin-right:5px; vertical-align:middle; animation:pulseDot 1.4s ease infinite; }

.kpi-grid { display:grid; grid-template-columns:repeat(4,1fr); gap:16px; margin-bottom:24px; }
.kpi { background:var(--glass); backdrop-filter:blur(10px); border:1px solid var(--line); border-radius:16px; padding:20px 20px 22px; box-shadow:var(--shadow-sm); position:relative; overflow:hidden; opacity:0; animation:kpiIn 600ms forwards; transition:transform 0.22s,box-shadow 0.22s,border-color 0.22s; }
.kpi::before { content:''; position:absolute; left:0; right:0; top:0; height:1px; background:linear-gradient(90deg,transparent,var(--gold-2),transparent); opacity:0.6; }
.kpi:hover { transform:translateY(-3px); box-shadow:var(--shadow-md); border-color:var(--line-strong); }
.kpi:nth-child(1){animation-delay:60ms}  .kpi:nth-child(2){animation-delay:140ms}
.kpi:nth-child(3){animation-delay:220ms} .kpi:nth-child(4){animation-delay:300ms}
.kpi-top { display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:12px; }
.kpi-lbl { font-size:10.5px; text-transform:uppercase; letter-spacing:0.18em; color:var(--ink-soft); font-weight:600; font-family:'JetBrains Mono',monospace; }
.kpi-ic { width:30px; height:30px; border-radius:9px; background:var(--gold-tint); display:flex; align-items:center; justify-content:center; }
.kpi-val { font-family:'Fraunces',serif; font-size:34px; font-weight:500; color:var(--ink); letter-spacing:-0.02em; line-height:1.1; margin-bottom:10px; }
.kpi-val .unit { font-family:'Inter',sans-serif; font-size:13px; color:var(--ink-soft); margin-left:4px; }
.kpi-hint { font-size:12px; color:var(--ink-soft); display:flex; align-items:center; gap:6px; margin-bottom:10px; }
.pill { font-size:10.5px; font-weight:600; padding:3px 8px; border-radius:999px; font-family:'JetBrains Mono',monospace; }
.pill-ok   { background:rgba(46,160,90,0.12);  color:var(--green); }
.pill-warn { background:rgba(160,90,0,0.12);   color:#A05A00; }
.pill-bad  { background:rgba(192,57,43,0.12);  color:var(--red-2); }
.kpi-strip { position:absolute; left:0; right:0; bottom:0; height:3px; border-radius:0 0 16px 16px; }
.strip-ok   { background:linear-gradient(90deg,#5BC78A,var(--green)); }
.strip-warn { background:linear-gradient(90deg,#E8B94A,#A05A00); }
.strip-bad  { background:linear-gradient(90deg,#E36A5F,var(--red-2)); }

.main-grid { display:grid; grid-template-columns:380px 1fr; gap:20px; margin-bottom:20px; }

.gauge-card { background:linear-gradient(180deg,rgba(255,253,244,0.85),rgba(255,243,196,0.35)); border:1px solid var(--line-strong); border-radius:18px; padding:22px 24px; position:relative; overflow:hidden; }
.gauge-svg-wrap { display:flex; align-items:center; justify-content:center; margin:4px auto 16px; position:relative; width:280px; height:280px; }
.gauge-center { position:absolute; top:50%; left:50%; transform:translate(-50%,-50%); text-align:center; }
.gauge-lbl { font-size:9px; text-transform:uppercase; letter-spacing:0.22em; color:var(--ink-soft); font-family:'JetBrains Mono',monospace; margin-bottom:5px; }
.gauge-icon { font-family:'Fraunces',serif; line-height:1; background-clip:text; -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.gauge-icon.red   { background-image:var(--grad-red); }
.gauge-icon.gold  { background-image:var(--grad-gold); }
.gauge-icon.green { background-image:var(--grad-green); }
.gauge-verdict { margin-top:8px; padding:4px 13px; border-radius:999px; font-size:11px; font-weight:700; font-family:'JetBrains Mono',monospace; display:inline-block; }
.verdict-red   { background:rgba(192,57,43,0.10); color:var(--red-2);   border:1px solid rgba(192,57,43,0.22); }
.verdict-gold  { background:rgba(201,160,32,0.12); color:#7A5200;        border:1px solid rgba(201,160,32,0.30); }
.verdict-green { background:rgba(46,160,90,0.12);  color:var(--green);  border:1px solid rgba(46,160,90,0.25); }
.meta-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:8px; margin-bottom:14px; }
.meta-cell { background:rgba(255,255,255,0.55); border:1px solid var(--line); border-radius:10px; padding:10px 8px; text-align:center; }
.meta-cell .mk { font-size:9.5px; text-transform:uppercase; letter-spacing:0.16em; color:var(--ink-soft); font-family:'JetBrains Mono',monospace; }
.meta-cell .mv { font-family:'JetBrains Mono',monospace; font-size:13px; font-weight:600; color:var(--ink); margin-top:3px; }
.seuil-card { background:rgba(255,255,255,0.55); border:1px solid var(--line); border-radius:10px; padding:12px 14px; }
.sb-row { display:flex; justify-content:space-between; font-size:10.5px; text-transform:uppercase; letter-spacing:0.12em; color:var(--ink-soft); margin-bottom:10px; font-family:'JetBrains Mono',monospace; }
.sb-track { position:relative; height:8px; background:linear-gradient(90deg,#C0392B 0%,#E8A000 42%,#1A9E5A 100%); border-radius:999px; margin-bottom:8px; }
.sb-me { position:absolute; top:-8px; width:14px; height:24px; background:var(--ink); border-radius:4px; transform:translateX(-50%); }
.sb-me::after { content:'VOUS'; position:absolute; top:-18px; left:50%; transform:translateX(-50%); font-family:'JetBrains Mono',monospace; font-size:8px; font-weight:600; color:var(--ink); white-space:nowrap; background:var(--cream-2); border:1px solid var(--line); padding:2px 5px; border-radius:4px; }
.sb-legend { display:flex; justify-content:space-between; font-family:'JetBrains Mono',monospace; font-size:10px; color:var(--ink-mute); }

.profile { display:flex; align-items:center; gap:14px; padding-bottom:16px; border-bottom:1px dashed var(--line); margin-bottom:16px; }
.profile-av { width:54px; height:54px; border-radius:14px; background:var(--grad-dark); color:var(--gold-2); display:flex; align-items:center; justify-content:center; font-family:'Fraunces',serif; font-size:20px; font-weight:600; flex-shrink:0; box-shadow:0 6px 18px rgba(58,39,0,0.28),inset 0 1px 0 rgba(232,201,74,0.25); }
.profile-nm { font-family:'Fraunces',serif; font-size:16px; color:var(--ink); }
.profile-id { font-family:'JetBrains Mono',monospace; font-size:11px; color:var(--ink-soft); }
.profile-stat { text-align:right; margin-left:auto; }
.profile-stat .sk { font-size:9.5px; text-transform:uppercase; color:var(--ink-soft); letter-spacing:0.14em; font-family:'JetBrains Mono',monospace; }
.profile-stat .sv { font-family:'JetBrains Mono',monospace; font-size:13px; font-weight:600; color:var(--ink); }
.pg-grid { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:16px; }
.pg-cell { background:rgba(255,255,255,0.5); border:1px solid var(--line); border-radius:10px; padding:10px 12px; }
.pg-cell .pk { font-size:9.5px; text-transform:uppercase; letter-spacing:0.16em; color:var(--ink-soft); font-family:'JetBrains Mono',monospace; }
.pg-cell .pv { font-family:'JetBrains Mono',monospace; font-size:13px; font-weight:600; color:var(--ink); margin-top:3px; }
.shap-list { display:flex; flex-direction:column; gap:12px; }
.shap-row { display:grid; grid-template-columns:170px 1fr 78px; gap:14px; align-items:center; }
.shap-nm { font-size:13px; color:var(--ink); font-weight:500; }
.shap-nm small { display:block; font-size:10.5px; color:var(--ink-soft); font-weight:400; }
.shap-track { height:38px; position:relative; overflow:hidden; background:linear-gradient(180deg,#FAF3DC,#FFF8E1); border-radius:8px; border:1px solid var(--line); }
.shap-track::before { content:''; position:absolute; left:50%; top:0; bottom:0; width:1px; background:rgba(74,50,0,0.30); z-index:2; }
.shap-fill { position:absolute; top:4px; bottom:4px; border-radius:6px; width:0; z-index:1; box-shadow:inset 0 1px 0 rgba(255,255,255,0.25); }
.shap-fill.pos { left:50%; background:linear-gradient(90deg,var(--gold),var(--gold-2)); animation:fillBarPos 900ms cubic-bezier(.3,.7,.2,1) forwards; }
.shap-fill.neg { right:50%; background:linear-gradient(270deg,var(--red-2),#E36A5F); animation:fillBarNeg 900ms cubic-bezier(.3,.7,.2,1) forwards; }
.shap-fill .fval { position:absolute; top:50%; transform:translateY(-50%); color:#fff; font-family:'JetBrains Mono',monospace; font-size:10px; font-weight:600; white-space:nowrap; }
.shap-fill.pos .fval { left:5px; } .shap-fill.neg .fval { right:5px; }
.shap-vv { font-family:'JetBrains Mono',monospace; font-size:12px; font-weight:600; text-align:right; }
.shap-vv.neg { color:var(--red-2); } .shap-vv.pos { color:var(--gold); }
.shap-legend { display:flex; gap:18px; font-size:11px; color:var(--ink-soft); margin-top:14px; padding-top:14px; border-top:1px dashed var(--line); }
.shap-leg-item { display:flex; align-items:center; gap:6px; }
.shap-leg-dot { width:10px; height:10px; border-radius:2px; flex-shrink:0; }

.twocol { display:grid; grid-template-columns:1fr 1fr; gap:20px; margin-bottom:20px; }
.reason, .sugg { display:flex; align-items:flex-start; gap:14px; padding:16px 18px; border-radius:12px; margin-bottom:10px; position:relative; overflow:hidden; transition:transform 0.16s; cursor:default; }
.reason:hover, .sugg:hover { transform:translateX(2px); }
.reason { background:linear-gradient(135deg,rgba(252,222,213,0.6),rgba(252,222,213,0.2)); border:1px solid rgba(192,57,43,0.22); }
.reason::before { content:''; position:absolute; left:0; top:0; bottom:0; width:3px; background:linear-gradient(180deg,var(--red-2),var(--red)); border-radius:12px 0 0 12px; }
.sugg { background:linear-gradient(135deg,rgba(213,250,224,0.6),rgba(213,250,224,0.2)); border:1px solid rgba(46,160,90,0.22); }
.sugg::before { content:''; position:absolute; left:0; top:0; bottom:0; width:3px; background:linear-gradient(180deg,var(--green-2),var(--green)); border-radius:12px 0 0 12px; }
.ri-ic { min-width:30px; height:20px; border-radius:5px; flex-shrink:0; display:inline-flex; align-items:center; justify-content:center; font-size:10.5px; font-weight:700; letter-spacing:0.04em; font-family:'JetBrains Mono',monospace; background:rgba(192,57,43,0.10); color:var(--red-2); border:1px solid rgba(192,57,43,0.28); padding:0 6px; margin-top:2px; }
.si-ic { min-width:30px; height:20px; border-radius:5px; flex-shrink:0; display:inline-flex; align-items:center; justify-content:center; font-size:10.5px; font-weight:700; letter-spacing:0.04em; font-family:'JetBrains Mono',monospace; background:rgba(46,160,90,0.10); color:var(--green); border:1px solid rgba(46,160,90,0.28); padding:0 6px; margin-top:2px; }
.reason-text, .sugg-text { font-size:13.5px; color:var(--ink); line-height:1.5; }
.reason-text strong { color:var(--red-2); font-weight:600; }
.sugg-text strong { color:var(--green); font-weight:600; }
.delta-pill { display:inline-flex; align-items:center; gap:4px; margin-top:6px; font-family:'JetBrains Mono',monospace; font-size:11px; padding:2px 8px; border-radius:6px; background:rgba(255,255,255,0.6); border:1px solid var(--line); color:var(--ink-soft); }
.delta-pill.green { color:var(--green); background:rgba(46,160,90,0.08); border-color:rgba(46,160,90,0.2); }

.foot-strip { display:flex; justify-content:space-between; align-items:center; margin-top:32px; padding:18px 22px; border-radius:14px; background:var(--grad-dark); color:#fff; font-size:12px; border:1px solid rgba(232,201,74,0.25); box-shadow:var(--shadow-md); flex-wrap:wrap; gap:12px; }
.foot-items { display:flex; gap:24px; flex-wrap:wrap; }
.foot-item { display:flex; align-items:center; gap:8px; color:rgba(255,255,255,0.78); font-size:12px; }
.foot-copy { font-family:'JetBrains Mono',monospace; color:var(--gold-2); letter-spacing:0.08em; font-size:11px; }

.gauge-svg-wrap svg { transform:rotate(135deg); }
.gauge-max { font-family:'JetBrains Mono',monospace; font-size:13px; color:var(--ink-soft); margin-top:4px; letter-spacing:0.1em; }

/* CHATBOT LANG SELECTOR */
.cb-lang-bar { display:inline-flex; align-items:center; gap:8px; background:rgba(255,253,244,0.82); backdrop-filter:blur(12px); border:1px solid var(--line-strong); border-radius:999px; padding:6px 16px 6px 12px; }

/* Bouton retour home caché */
div[class*="st-key-retour_home"] {
  position: fixed !important; top: -9999px !important; left: -9999px !important;
  width: 1px !important; height: 1px !important; overflow: hidden !important; opacity: 0 !important;
}

/* Langue chatbot bottom */
div[class*="st-key-bot_lang_bottom_"] button {
  background: transparent !important;
  border: 1.5px solid rgba(201,160,32,0.38) !important;
  color: var(--ink-soft) !important;
  border-radius: 999px !important;
  font-size: 11px !important; font-weight: 600 !important;
  padding: 3px 10px !important; min-height: 0 !important; height: 28px !important;
  box-shadow: none !important; transition: all 0.18s !important;
}
div[class*="st-key-bot_lang_bottom_"] button:hover {
  background: rgba(201,160,32,0.12) !important;
  color: var(--ink) !important; border-color: var(--gold) !important;
}

@keyframes kpiIn   { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:translateY(0); } }
@keyframes fadeUp  { from { opacity:0; transform:translateY(10px); } to { opacity:1; transform:translateY(0); } }
@keyframes fillBarPos { to { width:var(--w); } }
@keyframes fillBarNeg { to { width:var(--w); } }
@keyframes pulseDot { 0%,100% { opacity:1; } 50% { opacity:0.35; } }
</style>
"""


def _page_header_html() -> str:
    titre  = t('analyse_titre')
    tag    = t('analyse_tag')
    lang   = st.session_state.get('lang', 'FR')
    sub    = _SHORT_SUBS.get(lang, _SHORT_SUBS['FR'])
    return f"""
<div class="hero-section">
  <div class="hero-left">
    <div class="hero-tag">{tag}</div>
    <h1 class="hero-title">{titre}</h1>
    <p class="hero-sub">{sub}</p>
  </div>
</div>"""


_SVG_SHIELD_OK  = '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,0.95)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/></svg>'
_SVG_TRIANGLE   = '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,0.95)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'
_SVG_SHIELD_X   = '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,0.95)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>'


def _banner_html(dec: str, client: dict, dossier_id: str) -> str:
    if dec == 'ACCORD':
        color, icon, ttl, sub = 'green', _SVG_SHIELD_OK, t('titre_accord'), t('sub_accord')
    elif dec == 'ALERTE':
        color, icon, ttl, sub = 'gold', _SVG_TRIANGLE, t('titre_alerte'), t('sub_alerte')
    elif dec == 'REFUSE':
        color, icon, ttl, sub = 'red', _SVG_SHIELD_X, t('titre_refuse'), t('sub_refuse')
    elif dec == 'REFUSE_ELIG':
        color, icon, ttl, sub = 'red', _SVG_SHIELD_X, t('titre_elig'), t('sub_elig')
    else:
        color, icon, ttl, sub = 'gold', _SVG_TRIANGLE, t('titre_alerte'), t('sub_alerte')
    tag_txt = t('decision_auto')
    tc      = client.get('type_credit', '—').replace('(', '').replace(')', '')
    return f"""
<div class="banner {color}">
  <div class="bn-ic">{icon}</div>
  <div class="bn-body">
    <span class="bn-tag">· {tag_txt}</span>
    <div class="bn-ttl">{ttl}</div>
    <div class="bn-sub">{sub}</div>
  </div>
  <div class="bn-meta">
    <div class="ml">{t('dossier_label')}</div><div class="mv">{dossier_id or '—'}</div>
    <div class="ml">{t('decision_label')}</div><div class="mv">{_TS}</div>
    <div class="ml">{t('credit_label')}</div><div class="mv" style="font-size:11px;">{tc[:18]}</div>
  </div>
</div>"""


def _spark_svg(color: str) -> str:
    area_pts = _SPARK_PTS + " 200,34 0,34"
    r, g, b = (192, 57, 43) if color == 'red' else (160, 90, 0) if color == 'warn' else (26, 107, 60)
    return (f'<svg class="spark" viewBox="0 0 200 34" xmlns="http://www.w3.org/2000/svg">'
            f'<polyline fill="none" stroke="rgb({r},{g},{b})" stroke-width="1.5" points="{_SPARK_PTS}"/>'
            f'<polyline fill="rgba({r},{g},{b},0.12)" stroke="none" points="{area_pts}"/>'
            f'</svg>')


def _kpi_grid_html(client: dict) -> str:
    montant = float(client.get('montant_credit_mad', 0))
    duree   = int(client.get('duree_credit_mois', 0))
    mensual = float(client.get('mensualite_estimee', 0))
    ted     = float(client.get('taux_endettement', 0))
    ted_pill  = 'pill-bad' if ted > 0.4 else 'pill-warn' if ted > 0.33 else 'pill-ok'
    ted_hint  = (t('depasse_plafond') if ted > 0.4 else t('proche_limite') if ted > 0.33 else t('dans_normes_ok'))
    ted_strip = 'strip-bad' if ted > 0.4 else 'strip-warn' if ted > 0.33 else 'strip-ok'
    ted_color = 'red' if ted > 0.4 else 'warn' if ted > 0.33 else 'ok'
    ted_ic_clr = '#C0392B' if ted_color == 'red' else '#C9A020' if ted_color == 'warn' else '#1A6B3C'
    ans_l = t('ans_label'); mois_l = t('res_mois')
    _ic_wallet   = f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#C9A020" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" opacity="0.75"><rect x="2" y="6" width="20" height="13" rx="2"/><path d="M2 10h20"/><circle cx="17" cy="14" r="1.2" fill="#C9A020" stroke="none"/></svg>'
    _ic_clock    = f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#C9A020" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" opacity="0.75"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 15"/></svg>'
    _ic_calendar = f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1A6B3C" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" opacity="0.75"><rect x="3" y="4" width="18" height="17" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>'
    _ic_chart    = f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="{ted_ic_clr}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" opacity="0.75"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/><line x1="2" y1="20" x2="22" y2="20"/></svg>'
    return f"""
<div class="kpi-grid">
  <div class="kpi">
    <div class="kpi-top"><div class="kpi-lbl">{t('montant_demande')}</div><div class="kpi-ic">{_ic_wallet}</div></div>
    <div class="kpi-val">{montant:,.0f}<span class="unit">MAD</span></div>
    <div class="kpi-hint"><span class="pill pill-warn">{t('demande_label')}</span> {t('credit_sollicite')}</div>
    {_spark_svg('warn')}<div class="kpi-strip strip-warn"></div>
  </div>
  <div class="kpi">
    <div class="kpi-top"><div class="kpi-lbl">{t('duree_credit')}</div><div class="kpi-ic">{_ic_clock}</div></div>
    <div class="kpi-val">{duree}<span class="unit">{mois_l}</span></div>
    <div class="kpi-hint"><span class="pill pill-warn">{duree//12} {ans_l} {duree%12} {mois_l}</span></div>
    {_spark_svg('warn')}<div class="kpi-strip strip-warn"></div>
  </div>
  <div class="kpi">
    <div class="kpi-top"><div class="kpi-lbl">{t('mensualite')}</div><div class="kpi-ic">{_ic_calendar}</div></div>
    <div class="kpi-val">{mensual:,.0f}<span class="unit">MAD</span></div>
    <div class="kpi-hint"><span class="pill pill-ok">{t('res_mensualite')}</span> {t('par_mois')}</div>
    {_spark_svg('ok')}<div class="kpi-strip strip-ok"></div>
  </div>
  <div class="kpi">
    <div class="kpi-top"><div class="kpi-lbl">{t('taux_endettement')}</div><div class="kpi-ic">{_ic_chart}</div></div>
    <div class="kpi-val">{ted:.1%}</div>
    <div class="kpi-hint"><span class="pill {ted_pill}">{ted_hint}</span></div>
    {_spark_svg(ted_color)}<div class="kpi-strip {ted_strip}"></div>
  </div>
</div>"""


def _gauge_arc(dec: str, score_100: int = 50) -> str:
    arc_len = int(score_100 / 100 * 555)
    grad_map = {'ACCORD': ('#2EA05A','#1A6B3C'), 'ALERTE': ('#E8C94A','#C9A020'),
                'REFUSE': ('#C0392B','#8B1A1A'), 'REFUSE_ELIG': ('#C0392B','#8B1A1A')}
    c1, c2 = grad_map.get(dec, ('#C0392B','#8B1A1A'))
    return f"""
<svg width="280" height="280" viewBox="0 0 280 280" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="arcGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{c1}"/><stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
    <linearGradient id="trackGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#FCDED5"/><stop offset="50%" stop-color="#F5E7B0"/>
      <stop offset="100%" stop-color="#C9F0D5"/>
    </linearGradient>
  </defs>
  <circle cx="140" cy="140" r="118" fill="none" stroke="url(#trackGrad)"
    stroke-width="18" stroke-linecap="round" stroke-dasharray="555 741"/>
  <circle cx="140" cy="140" r="118" fill="none" stroke="url(#arcGrad)"
    stroke-width="18" stroke-linecap="round" stroke-dasharray="{arc_len} 741"
    filter="drop-shadow(0 4px 12px rgba(192,57,43,0.35))"/>
</svg>"""


def _gauge_html(dec, client, dossier_id, score_100=50, note=''):
    if dec == 'ACCORD':
        color, v_cls, v_lbl = 'green', 'verdict-green', t('accepte_label')
    elif dec == 'ALERTE':
        color, v_cls, v_lbl = 'gold', 'verdict-gold', t('alerte_label')
    elif dec in ('REFUSE', 'REFUSE_ELIG'):
        color, v_cls, v_lbl = 'red', 'verdict-red', t('refuse_label')
    else:
        color, v_cls, v_lbl = 'gold', 'verdict-gold', dec
    tc           = client.get('type_credit','—')
    arc_svg      = _gauge_arc(dec, score_100)
    note_disp    = note if note and note not in ('','N/A') else '—'
    note_fsize   = "72px" if len(note_disp)<=2 else "54px" if len(note_disp)<=3 else "44px"
    return f"""
<div class="gauge-card res-card">
  <div class="card-h"><div class="ch-dot {color}"></div><h2>{t('decision_credit')}</h2>
    <span class="ch-badge live">LightGBM v3.2</span></div>
  <div class="gauge-svg-wrap">{arc_svg}
    <div class="gauge-center">
      <div class="gauge-lbl">{t('note_client_lbl')}</div>
      <div class="gauge-icon {color}" style="font-size:{note_fsize}">{note_disp}</div>
      <div class="gauge-verdict {v_cls}" style="margin-top:10px;">{v_lbl}</div>
    </div>
  </div>
  <div class="meta-grid">
    <div class="meta-cell"><div class="mk">{t('dossier_label')}</div><div class="mv">{(dossier_id or '—')[:10]}</div></div>
    <div class="meta-cell"><div class="mk">Date</div><div class="mv" style="font-size:11px;">{_TS[:10]}</div></div>
    <div class="meta-cell"><div class="mk">{t('credit_label')}</div><div class="mv" style="font-size:10px;">{tc[:10]}</div></div>
  </div>
  <div class="seuil-card">
    <div class="sb-row"><span>{t('position_dossier')}</span><span>{t('portfolio_abb')}</span></div>
    <div class="sb-track"><div class="sb-me" style="left:{score_100}%;"></div></div>
    <div class="sb-legend"><span>{t('refus_bar')}</span><span>{t('examen_bar')}</span><span>{t('accord_bar')}</span></div>
  </div>
</div>"""


def _shap_row_html(v, w_pct, delay_ms):
    sv = float(v['shap_value']); feat = v['feature']; nm = nom_shap(feat)
    dir_cls = 'neg' if sv < 0 else 'pos'
    return f"""
<div class="shap-row" style="animation:fadeUp 0.4s {delay_ms}ms both;">
  <div class="shap-nm">{nm}<small>{feat.replace('_',' ')}</small></div>
  <div class="shap-track">
    <div class="shap-fill {dir_cls}" style="--w:{w_pct:.1f}%;">
      <span class="fval">{abs(sv):.4f}</span>
    </div>
  </div>
  <div class="shap-vv {dir_cls}">{sv:+.4f}</div>
</div>"""


def _shap_html(shap_v, client, dossier_id):
    did      = dossier_id or '—'
    initials = did[:2].upper() if len(did) >= 2 else 'AB'
    revenu   = float(client.get('revenu_mensuel_MAD', 0))
    age      = client.get('age_ans', '—')
    anc      = format_anciennete(client.get('anciennete_emploi_ans'))
    ted      = float(client.get('taux_endettement', 0))
    top5     = shap_v[:5]
    max_sv   = max((abs(float(v['shap_value'])) for v in top5), default=1.0)
    rows_html = ''
    for i, v in enumerate(top5):
        sv = float(v['shap_value'])
        w_pct = min(abs(sv)/max_sv*44, 44) if max_sv > 0 else 0
        rows_html += _shap_row_html(v, w_pct, 100+i*100)
    ans_l = t('ans_label')
    return f"""
<div class="res-card">
  <div class="card-h"><div class="ch-dot"></div><h2>{t('facteurs_decisifs')}</h2>
    <span class="ch-badge">SHAP · TOP {min(5,len(shap_v))}</span></div>
  <div class="profile">
    <div class="profile-av">{initials}</div>
    <div><div class="profile-nm">{t('client_abb')}</div><div class="profile-id">{did}</div></div>
    <div class="profile-stat"><div class="sk">{t('revenu_label')}</div><div class="sv">{revenu:,.0f} MAD</div></div>
  </div>
  <div class="pg-grid">
    <div class="pg-cell"><div class="pk">{t('f_age')}</div><div class="pv">{age} <small style="color:var(--ink-soft);font-size:10px;">{ans_l}</small></div></div>
    <div class="pg-cell"><div class="pk">{t('f_anc')}</div><div class="pv">{anc}</div></div>
    <div class="pg-cell"><div class="pk">{t('taux_endettement')}</div><div class="pv">{ted:.1%}</div></div>
    <div class="pg-cell"><div class="pk">{t('dossier_label')}</div><div class="pv" style="font-size:11px;">{did[:12]}</div></div>
  </div>
  <div class="shap-list">{rows_html}</div>
  <div class="shap-legend">
    <div class="shap-leg-item"><div class="shap-leg-dot" style="background:var(--red-2);"></div>{t('impact_negatif')}</div>
    <div class="shap-leg-item"><div class="shap-leg-dot" style="background:var(--gold);"></div>{t('impact_positif')}</div>
  </div>
</div>"""


def _raisons_item(texte, idx):
    return f'<div class="reason"><div class="ri-ic">R{idx}</div><div class="reason-text"><strong>{texte}</strong></div></div>'


def _sugges_items(sugges):
    _REGLE_KEYS = {'R1b':'regle_r1b','R2':'regle_r2','R3':'regle_r3','R5':'regle_r5'}
    html = ''
    a_idx = 1
    for s in sugges:
        stype = s.get('type','')
        rule_lbl = t(_REGLE_KEYS.get(stype, stype))
        html += '<div style="font-family:Fraunces,serif;font-size:13px;font-weight:600;color:var(--ink);margin:10px 0 6px;">' + rule_lbl + '</div>'
        for opt in s.get('options',[]):
            ok_ = opt.get('ok'); otype = opt.get('type','')
            if otype == 'reduire_duree':
                dmax = opt.get('dmax',0)
                label = t('opt_reduire_duree').format(dmax=dmax,ans=dmax//12,mois=dmax%12)
                delta = f"Mensualité : {opt.get('mensualite',0):,.0f} MAD | Taux : {opt.get('taux',0):.1%}"
            elif otype == 'reduire_montant':
                label = t('opt_reduire_montant').format(mont=f"{opt.get('mont_max',0):,.0f}")
                delta = t('opt_sur_duree_mensualite').format(dmax=opt.get('dmax',0),mensualite=f"{opt.get('mensualite',0):,.0f}")
            elif otype == 'reduire_mensualite':
                label = t('opt_reduire_mensualite').format(deficit=f"{opt.get('deficit',0):,.0f}")
                delta = t('opt_montant_ajuste').format(mont=f"{opt.get('mont_cible',0):,.0f}")
            elif otype == 'redeposer':
                label = t('opt_redeposer').format(mois=opt.get('mois',0))
                delta = t('opt_apres_validation')
            else:
                label = otype; delta = ''
            delta_cls = 'delta-pill green' if ok_ else 'delta-pill'
            html += f"""
<div class="sugg"><div class="si-ic">A{a_idx}</div>
  <div class="sugg-text"><strong>{label}</strong>
    {"<br><span class='" + delta_cls + "'>" + delta + "</span>" if delta else ""}
  </div>
</div>"""
            a_idx += 1
    return html


def _raisons_sugges_html(raisons, sugges, lang):
    r_count = len(raisons)
    s_count = sum(len(s.get('options',[])) for s in sugges)
    raisons_html = ''.join(_raisons_item(_humaniser_raison(r,lang), i+1) for i, r in enumerate(raisons))
    sugges_html  = _sugges_items(sugges)
    crit_lbl = t('criteres_label') if t('criteres_label') != 'criteres_label' else 'critères'
    act_lbl  = t('actions_label')  if t('actions_label')  != 'actions_label'  else 'actions'
    return f"""
<div class="twocol">
  <div class="res-card">
    <div class="card-h"><div class="ch-dot red"></div><h2>{t('raisons_refus')}</h2>
      <span class="ch-badge red">{r_count} {crit_lbl}</span></div>
    {raisons_html or f'<div style="color:var(--ink-mute);font-size:13px;">{t("raisons_refus")}</div>'}
  </div>
  <div class="res-card">
    <div class="card-h"><div class="ch-dot green"></div><h2>{t('suggestions')}</h2>
      <span class="ch-badge green">{s_count} {act_lbl}</span></div>
    {sugges_html or f'<div style="color:var(--ink-mute);font-size:13px;">{t("suggestions")}</div>'}
  </div>
</div>"""


def _build_chat_intro(dec: str, client: dict, dossier_id: str, shap_v: list) -> str:
    """Contextual, emotionally-aware opening message for the chatbot."""
    did     = dossier_id or "—"
    montant = float(client.get('montant_credit_mad', 0))
    duree   = int(client.get('duree_credit_mois', 0))
    mensual = float(client.get('mensualite_estimee', 0))
    ted_raw = float(client.get('taux_endettement', 0))
    ted_pct = ted_raw if ted_raw > 1 else ted_raw * 100

    if dec == 'ACCORD':
        return (
            f"Bonjour. Excellente nouvelle concernant votre dossier **{did}**.\n\n"
            f"Votre demande de crédit a été **acceptée automatiquement**.\n\n"
            f"Montant accordé : **{montant:,.0f} MAD** · Durée : **{duree} mois** · "
            f"Mensualité estimée : **{mensual:,.0f} MAD** · Taux d'endettement : **{ted_pct:.1f}%**\n\n"
            "Des questions sur les prochaines étapes, la signature du contrat ou le virement ?"
        )
    elif dec == 'ALERTE':
        return (
            f"Bonjour. Votre dossier **{did}** a été analysé. La décision est **en alerte** — "
            f"ni un refus, ni une acceptation directe.\n\n"
            "Cela signifie que votre profil présente des points positifs, mais certains éléments "
            "nécessitent une vérification humaine avant validation. "
            "Posez-moi vos questions — je suis là pour tout vous expliquer."
        )
    else:  # REFUSE / REFUSE_ELIG
        return (
            f"Bonjour. J'ai reçu la décision concernant votre dossier **{did}**.\n\n"
            "Je sais que ce n'est pas la réponse que vous espériez. "
            "Je suis là pour vous expliquer les raisons précisément — "
            "et surtout pour vous dire ce que vous pouvez faire concrètement."
        )


def _footer_html():
    yr = datetime.datetime.now().year
    return f"""
<div class="foot-strip">
  <div class="foot-items">
    <div class="foot-item"><svg width="14" height="14" fill="none" stroke="#E8C94A" stroke-width="2" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>{t('conforme_label')}</div>
    <div class="foot-item"><svg width="14" height="14" fill="none" stroke="#E8C94A" stroke-width="2" viewBox="0 0 24 24"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>{t('chiffrement_label')}</div>
    <div class="foot-item"><svg width="14" height="14" fill="none" stroke="#E8C94A" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>{t('decision_time')}</div>
  </div>
  <div class="foot-copy">© {yr} {t('abb_copy_label')}</div>
</div>"""


# ══════════════════════════════════════════════════════════════════════
#  EXPORT PDF
# ══════════════════════════════════════════════════════════════════════

def _build_sugges_html_pdf(sugges):
    if not sugges: return ''
    rule_labels = {'R1b':'Endettement excessif','R2':'Durée maximale dépassée',
                   'R3':'Montant hors plafond','R5':'Ancienneté insuffisante'}
    items_html = ''
    for s in sugges:
        rule_lbl = rule_labels.get(s.get('type',''), s.get('type',''))
        items_html += '<div style="font-family:Fraunces,serif;font-size:13px;font-weight:600;color:#1A1200;margin:12px 0 6px;">' + rule_lbl + '</div>'
        for opt in s.get('options',[]):
            ok_ = opt.get('ok'); otype = opt.get('type','')
            if otype == 'reduire_duree':
                dmax = opt.get('dmax',0)
                label = f"Réduire la durée à {dmax} mois ({dmax//12} ans {dmax%12} mois)"
                delta = f"Mensualité estimée : {opt.get('mensualite',0):,.0f} MAD  |  Taux : {opt.get('taux',0):.1%}"
            elif otype == 'reduire_montant':
                label = f"Réduire le montant à {opt.get('mont_max',0):,.0f} MAD"
                delta = f"Sur {opt.get('dmax',0)} mois — Mensualité : {opt.get('mensualite',0):,.0f} MAD"
            elif otype == 'reduire_mensualite':
                label = f"Réduire la mensualité de {opt.get('deficit',0):,.0f} MAD"
                delta = f"Montant ajusté : {opt.get('mont_cible',0):,.0f} MAD"
            elif otype == 'redeposer':
                label = f"Redéposer dans {opt.get('mois',0)} mois"; delta = "Après validation"
            else:
                label = otype; delta = ''
            ic = '' if ok_ else '→'
            bg = 'rgba(213,250,224,0.55)' if ok_ else 'rgba(255,249,210,0.55)'
            bl = '#1A6B3C' if ok_ else '#C9A020'
            items_html += f"""<div style="display:flex;gap:10px;padding:10px 14px;background:{bg};border-left:3px solid {bl};border-radius:0 8px 8px 0;margin-bottom:8px;">
  <span style="color:{bl};font-weight:800;font-size:15px;flex-shrink:0;">{ic}</span>
  <div><div style="font-size:13px;font-weight:600;color:#1A1200;">{label}</div>
    {"<div style='font-size:11px;color:#7A5E0E;margin-top:3px;'>" + delta + "</div>" if delta else ""}
  </div></div>"""
    return f"""<div style="background:rgba(213,250,224,0.25);border:1px solid rgba(46,160,90,0.30);border-radius:14px;padding:20px;margin-bottom:20px;">
  <div style="font-family:'Fraunces',serif;font-size:16px;font-weight:600;color:#1A6B3C;margin-bottom:14px;"> Suggestions pour améliorer votre dossier</div>
  {items_html}</div>"""


def _generate_html_report(sc, client, dec, dossier_id, note, shap_v, raisons, sugges, lang):
    montant = float(client.get('montant_credit_mad',0)); duree = int(client.get('duree_credit_mois',0))
    mensual = float(client.get('mensualite_estimee',0)); ted = float(client.get('taux_endettement',0))
    tc = client.get('type_credit','—'); rdv_info = sc.get('rdv','')
    if dec == 'ACCORD':
        dec_grad, dec_label, dec_icon, note_color = (
            'linear-gradient(135deg,#2EA05A 0%,#1A6B3C 100%)', 'APPROUVÉ', '', '#1A6B3C')
    elif dec == 'ALERTE':
        dec_grad, dec_label, dec_icon, note_color = (
            'linear-gradient(135deg,#E8C94A 0%,#C9A020 100%)', 'EN EXAMEN', '', '#C9A020')
    elif dec in ('REFUSE', 'REFUSE_ELIG'):
        dec_grad, dec_label, dec_icon, note_color = (
            'linear-gradient(135deg,#C0392B 0%,#8B1A1A 100%)', 'REFUSÉ', '', '#C0392B')
    else:
        dec_grad, dec_label, dec_icon, note_color = (
            'linear-gradient(135deg,#E8C94A 0%,#C9A020 100%)', dec, '', '#C9A020')
    note_disp  = note if note and note not in ('','N/A') else '—'
    note_fsize = "72px" if len(note_disp)<=2 else "54px" if len(note_disp)<=3 else "42px"
    top5   = shap_v[:5]; max_sv = max((abs(float(v['shap_value'])) for v in top5), default=1.0)
    shap_rows = ''
    for v in top5:
        sv = float(v['shap_value']); nm = nom_shap(v['feature']); is_neg = sv < 0
        w_pct = min(abs(sv)/max_sv*44,44) if max_sv>0 else 0
        bar_c = '#C0392B' if is_neg else '#C9A020'
        bar_side = 'right:50%' if is_neg else 'left:50%'
        bar_rad  = '4px 0 0 4px' if is_neg else '0 4px 4px 0'
        shap_rows += f"""<div style="display:grid;grid-template-columns:160px 1fr 80px;gap:12px;align-items:center;margin-bottom:10px;">
  <div style="font-size:12px;color:#1A1200;">{nm}</div>
  <div style="height:32px;background:#FFF8E1;border-radius:6px;border:1px solid rgba(201,160,32,0.22);position:relative;overflow:hidden;">
    <div style="position:absolute;top:0;bottom:0;left:50%;width:1px;background:rgba(74,50,0,0.3);"></div>
    <div style="position:absolute;top:4px;bottom:4px;{bar_side};width:{w_pct:.1f}%;background:{bar_c};border-radius:{bar_rad};"></div>
  </div>
  <div style="font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:600;color:{bar_c};text-align:right;">{sv:+.4f}</div>
</div>"""
    alerte_section = ''
    if dec == 'ALERTE':
        alerte_section = ('<div style="background:rgba(255,243,196,0.75);border:1px solid rgba(201,160,32,0.30);'
                         'border-radius:14px;padding:20px;margin-bottom:20px;">'
                         '<div style="font-family:Fraunces,serif;font-size:16px;font-weight:600;color:#7A5200;margin-bottom:10px;">'
                         ' EN EXAMEN</div>'
                         '<div style="font-size:13px;color:#5A4000;line-height:1.65;">'
                         "Votre dossier peut faire l'objet d'une étude approfondie. Prenez rendez-vous en agence."
                         '</div></div>')
    raisons_section = ''
    if dec in ('REFUSE', 'REFUSE_ELIG') and raisons:
        items = ''.join(f'<div style="padding:10px 14px;background:rgba(252,222,213,0.5);border-left:3px solid #C0392B;border-radius:0 8px 8px 0;margin-bottom:8px;font-size:13px;color:#1A1200;">{r}</div>' for r in raisons[:6])
        raisons_section = ('<div style="background:rgba(255,253,244,0.9);border:1px solid rgba(192,57,43,0.22);border-radius:14px;padding:20px;margin-bottom:20px;">'
                           '<div style="font-family:Fraunces,serif;font-size:16px;font-weight:600;color:#8B1A1A;margin-bottom:14px;"> Raisons du refus</div>' + items + '</div>')
    sugges_section = _build_sugges_html_pdf(sugges or [])
    rdv_section = ('<div style="padding:14px 18px;background:rgba(46,160,90,0.08);border:1px solid rgba(46,160,90,0.2);border-radius:10px;margin-top:16px;">'
                   '<div style="font-size:9.5px;font-family:monospace;text-transform:uppercase;letter-spacing:0.15em;color:#1A6B3C;">Rendez-vous</div>'
                   '<div style="font-weight:600;margin-top:4px;color:#1A1200;">' + rdv_info + '</div></div>') if rdv_info else ''
    html = f"""<!DOCTYPE html><html lang="{lang}"><head><meta charset="UTF-8">
<title>Rapport Scoring ABB — {dossier_id}</title>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>*{{box-sizing:border-box;margin:0;padding:0}}body{{font-family:'Inter',sans-serif;background:#FBF6E9;color:#1A1200;font-size:13.5px;-webkit-print-color-adjust:exact;print-color-adjust:exact;}}.page{{max-width:860px;margin:0 auto;padding:32px 24px 48px;}}@media print{{.no-print{{display:none!important}}body{{background:white;}}@page{{margin:12mm 10mm;}}}}</style>
</head><body>
<div class="no-print" style="position:fixed;top:16px;right:16px;z-index:999;">
  <button onclick="window.print()" style="background:linear-gradient(135deg,#E8C94A,#C9A020);color:#3A2700;border:none;border-radius:999px;padding:10px 22px;font-size:13px;font-weight:700;cursor:pointer;font-family:'Inter',sans-serif;">️ Imprimer / Enregistrer PDF</button>
</div>
<div class="page">
  <div style="background:linear-gradient(135deg,#3A2700 0%,#5A3D08 60%,#2A1B00 100%);border-radius:14px;padding:20px 28px;margin-bottom:20px;display:flex;align-items:center;justify-content:space-between;">
    <div style="display:flex;align-items:center;gap:14px;">
      <div style="width:38px;height:38px;background:linear-gradient(135deg,#E8C94A,#C9A020,#8B6D00);border-radius:10px;display:flex;align-items:center;justify-content:center;font-family:'Fraunces',serif;font-size:18px;font-weight:700;color:#3A2700;">ع</div>
      <div><div style="font-family:'Fraunces',serif;font-size:18px;font-weight:600;color:#fff;">Al Barid Bank</div>
        <div style="font-size:10px;letter-spacing:0.18em;color:#E8C94A;text-transform:uppercase;margin-top:2px;">Rapport de Scoring Crédit IA</div></div>
    </div>
    <div style="text-align:right;">
      <div style="font-family:'JetBrains Mono',monospace;font-size:9.5px;color:rgba(255,255,255,0.5);text-transform:uppercase;">Dossier</div>
      <div style="font-family:'JetBrains Mono',monospace;font-size:15px;font-weight:600;color:#E8C94A;">{dossier_id or '—'}</div>
      <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:rgba(255,255,255,0.45);margin-top:4px;">{_TS}</div>
    </div>
  </div>
  <div style="background:{dec_grad};border-radius:14px;padding:20px 24px;margin-bottom:20px;display:flex;align-items:center;gap:18px;">
    <div style="width:44px;height:44px;background:rgba(255,255,255,0.2);border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:22px;color:#fff;font-weight:700;flex-shrink:0;">{dec_icon}</div>
    <div style="flex:1;"><div style="font-family:'Fraunces',serif;font-size:22px;font-weight:600;color:#fff;margin-bottom:4px;">{dec_label}</div>
      <div style="font-size:12px;color:rgba(255,255,255,0.8);">{tc} · {_TS}</div></div>
    <div style="text-align:center;background:rgba(255,255,255,0.15);border-radius:12px;padding:12px 18px;">
      <div style="font-size:9px;font-family:'JetBrains Mono',monospace;letter-spacing:0.18em;color:rgba(255,255,255,0.65);text-transform:uppercase;margin-bottom:4px;">Note ABB</div>
      <div style="font-family:'Fraunces',serif;font-size:{note_fsize};line-height:1;font-weight:600;color:{note_color};">{note_disp}</div>
    </div>
  </div>
  <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:20px;">
    <div style="background:rgba(255,253,244,0.9);border:1px solid rgba(201,160,32,0.22);border-radius:12px;padding:14px 16px;border-bottom:3px solid #C9A020;"><div style="font-size:9px;text-transform:uppercase;color:#7A5E0E;font-family:'JetBrains Mono',monospace;margin-bottom:8px;">Montant demandé</div><div style="font-family:'Fraunces',serif;font-size:26px;font-weight:500;color:#1A1200;">{montant:,.0f}</div><div style="font-size:11px;color:#7A5E0E;margin-top:2px;">MAD</div></div>
    <div style="background:rgba(255,253,244,0.9);border:1px solid rgba(201,160,32,0.22);border-radius:12px;padding:14px 16px;border-bottom:3px solid #C9A020;"><div style="font-size:9px;text-transform:uppercase;color:#7A5E0E;font-family:'JetBrains Mono',monospace;margin-bottom:8px;">Durée du crédit</div><div style="font-family:'Fraunces',serif;font-size:26px;font-weight:500;color:#1A1200;">{duree}</div><div style="font-size:11px;color:#7A5E0E;margin-top:2px;">mois · {duree//12} ans</div></div>
    <div style="background:rgba(255,253,244,0.9);border:1px solid rgba(201,160,32,0.22);border-radius:12px;padding:14px 16px;border-bottom:3px solid #1A6B3C;"><div style="font-size:9px;text-transform:uppercase;color:#7A5E0E;font-family:'JetBrains Mono',monospace;margin-bottom:8px;">Mensualité estimée</div><div style="font-family:'Fraunces',serif;font-size:26px;font-weight:500;color:#1A1200;">{mensual:,.0f}</div><div style="font-size:11px;color:#7A5E0E;margin-top:2px;">MAD / mois</div></div>
    <div style="background:rgba(255,253,244,0.9);border:1px solid rgba(201,160,32,0.22);border-radius:12px;padding:14px 16px;border-bottom:3px solid {'#C0392B' if ted>0.4 else '#C9A020' if ted>0.33 else '#1A6B3C'};"><div style="font-size:9px;text-transform:uppercase;color:#7A5E0E;font-family:'JetBrains Mono',monospace;margin-bottom:8px;">Taux d'endettement</div><div style="font-family:'Fraunces',serif;font-size:26px;font-weight:500;color:{'#C0392B' if ted>0.4 else '#1A1200'};">{ted:.1%}</div><div style="font-size:11px;color:{'#C0392B' if ted>0.4 else '#7A5E0E'};margin-top:2px;">{' Dépasse le plafond 40%' if ted>0.4 else 'Dans les normes'}</div></div>
  </div>
  <div style="background:rgba(255,253,244,0.9);border:1px solid rgba(201,160,32,0.22);border-radius:14px;padding:20px;margin-bottom:20px;">
    <div style="font-family:'Fraunces',serif;font-size:16px;font-weight:600;color:#1A1200;margin-bottom:16px;display:flex;align-items:center;gap:8px;"><div style="width:6px;height:6px;border-radius:50%;background:#C9A020;flex-shrink:0;"></div>Facteurs décisifs<span style="margin-left:auto;font-family:'JetBrains Mono',monospace;font-size:10px;background:rgba(201,160,32,0.12);color:#7A5E0E;padding:3px 10px;border-radius:999px;">SHAP · TOP 5</span></div>
    {shap_rows}
    <div style="display:flex;gap:16px;padding-top:12px;border-top:1px dashed rgba(201,160,32,0.22);margin-top:8px;">
      <div style="display:flex;align-items:center;gap:6px;font-size:11px;color:#7A5E0E;"><div style="width:10px;height:10px;border-radius:2px;background:#C0392B;"></div>Impact négatif</div>
      <div style="display:flex;align-items:center;gap:6px;font-size:11px;color:#7A5E0E;"><div style="width:10px;height:10px;border-radius:2px;background:#C9A020;"></div>Impact positif</div>
    </div>
  </div>
  {alerte_section}{raisons_section}{sugges_section}{rdv_section}
  <div style="background:linear-gradient(135deg,#3A2700 0%,#5A3D08 60%,#2A1B00 100%);border-radius:10px;padding:14px 20px;margin-top:20px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
    <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:rgba(245,200,0,0.55);">© {datetime.datetime.now().year} AL BARID BANK · CONFORME BANK AL-MAGHRIB · CHIFFREMENT TLS 1.3</div>
    <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:rgba(245,200,0,0.40);">{_TS}</div>
  </div>
</div></body></html>"""
    return html.encode('utf-8')


def _telecharger_pdf(sc, dossier_id, lang, dl_key="dl_html_btn"):
    client  = sc.get('client',{});  dec = sc.get('decision','')
    abb     = sc.get('abb') or {};  note = abb.get('note','N/A')
    shap_v  = sc.get('shap',[]);    raisons = sc.get('raisons',[])
    sugges  = sc.get('suggestions',[])
    html_bytes = _generate_html_report(sc, client, dec, dossier_id, note, shap_v, raisons, sugges, lang)
    fname = f"ABB_Scoring_{dossier_id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.html"
    st.download_button(label=" PDF", data=html_bytes, file_name=fname,
                       mime="text/html", key=dl_key, use_container_width=True)


def _pdf_fpdf(sc, dossier_id, lang):
    _telecharger_pdf(sc, dossier_id, lang, dl_key="dl_fpdf_btn")

def _pdf_html_fallback(sc, dossier_id):
    _telecharger_pdf(sc, dossier_id, 'fr', dl_key="dl_fallback_btn")




# ══════════════════════════════════════════════════════════════════════
#  PAGE PRINCIPALE
# ══════════════════════════════════════════════════════════════════════

def page_resultat(engines: dict):
    render_header()
    sc = st.session_state.scoring
    if not sc:
        st.session_state.page = 'landing'; st.rerun(); return

    ml    = sc.get("ml") or {}; abb = sc.get("abb") or {}
    note  = abb.get("note",""); proba = float(ml.get("proba",0))
    score_100 = max(0, min(100, int((1-proba)*100)))

    dec        = sc.get('decision','');       client = sc.get('client',{})
    shap_v     = sc.get('shap',[]);           raisons = sc.get('raisons',[])
    sugges     = sc.get('suggestions',[]);    alertes = sc.get('alertes',[])
    dossier_id = st.session_state.get('dossier_id','')
    lang       = _LANG_MAP.get(st.session_state.get('lang','FR'),'fr')

    # CSS statique
    st.markdown(_CSS, unsafe_allow_html=True)

    # Gradient dynamique selon décision
    _bg = _BANNER_GRADS.get(dec, _BANNER_GRADS['ALERTE'])
    _sh = _BANNER_SHADOWS.get(dec, _BANNER_SHADOWS['ALERTE'])
    _BTN_COLORS = {
        'ACCORD':      '#1A7A40',
        'ALERTE':      '#9A7800',
        'REFUSE':      '#9B2318',
        'REFUSE_ELIG': '#9B2318',
    }
    _BTN_HOVERS = {
        'ACCORD':      '#155f31',
        'ALERTE':      '#7a5f00',
        'REFUSE':      '#7a1a11',
        'REFUSE_ELIG': '#7a1a11',
    }
    _btn_color = _BTN_COLORS.get(dec, '#9a7800')
    _btn_hover = _BTN_HOVERS.get(dec, '#7a5f00')

    # ── CSS dynamique : barre boutons fusionnée avec le banner ──────
    st.markdown(f"""
<style>
/* ==== CONTAINER PRINCIPAL ==== */
div[class*="st-key-banner_btn_row"] {{
  max-width: 1120px !important;
  margin: 0 auto 20px !important;
  padding: 0 14px !important;
  box-sizing: border-box !important;
}}

/* ==== VERTICAL BLOCK : fond coloré, coins bas arrondis ==== */
div[class*="st-key-banner_btn_row"] > div > div[data-testid="stVerticalBlock"] {{
  background: {_bg} !important;
  border-radius: 0 0 18px 18px !important;
  padding: 8px 28px 14px !important;
  box-shadow: {_sh} !important;
  box-sizing: border-box !important;
  margin: 0 !important;
}}

/* ==== HORIZONTAL BLOCK : flex, gap minimal ==== */
div[class*="st-key-banner_btn_row"] [data-testid="stHorizontalBlock"] {{
  display: flex !important;
  flex-wrap: nowrap !important;
  gap: 8px !important;
  width: 100% !important;
  box-sizing: border-box !important;
  margin: 0 !important;
  padding: 0 !important;
}}

/* ==== CHAQUE ENFANT DU FLEX : flex:1 égal ==== */
div[class*="st-key-banner_btn_row"] [data-testid="stHorizontalBlock"] > div {{
  flex: 1 1 0 !important;
  min-width: 0 !important;
  padding: 0 !important;
  margin: 0 !important;
  box-sizing: border-box !important;
}}

/* ==== WRAPPER INTERNE DE LA COLONNE ==== */
div[class*="st-key-banner_btn_row"] [data-testid="stHorizontalBlock"] > div > div {{
  width: 100% !important;
  box-sizing: border-box !important;
}}

/* ==== BOUTONS : même couleur que le banner, opaque ==== */
div[class*="st-key-banner_btn_row"] button {{
  width: 100% !important;
  background: {_btn_color} !important;
  color: #ffffff !important;
  border: 1.5px solid rgba(255,255,255,0.35) !important;
  border-radius: 10px !important;
  font-weight: 700 !important;
  font-family: 'Inter', sans-serif !important;
  font-size: 13px !important;
  height: 40px !important;
  min-height: 40px !important;
  max-height: 40px !important;
  line-height: 1 !important;
  padding: 0 12px !important;
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.15) !important;
  transition: background 0.18s, transform 0.12s !important;
  cursor: pointer !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  box-sizing: border-box !important;
  margin: 0 !important;
  text-shadow: 0 1px 2px rgba(0,0,0,0.18) !important;
}}

/* ==== BOUTON DOWNLOAD (PDF) : même style ==== */
div[class*="st-key-banner_btn_row"] [data-testid="stDownloadButton"] button {{
  width: 100% !important;
  background: {_btn_color} !important;
  color: #ffffff !important;
  border: 1.5px solid rgba(255,255,255,0.35) !important;
  border-radius: 10px !important;
  font-weight: 700 !important;
  font-family: 'Inter', sans-serif !important;
  font-size: 13px !important;
  height: 40px !important;
  min-height: 40px !important;
  max-height: 40px !important;
  line-height: 1 !important;
  padding: 0 12px !important;
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.15) !important;
  transition: background 0.18s, transform 0.12s !important;
  cursor: pointer !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  box-sizing: border-box !important;
  margin: 0 !important;
  text-shadow: 0 1px 2px rgba(0,0,0,0.18) !important;
}}

div[class*="st-key-banner_btn_row"] button:hover,
div[class*="st-key-banner_btn_row"] [data-testid="stDownloadButton"] button:hover {{
  background: {_btn_hover} !important;
  transform: translateY(-1px) !important;
}}

div[class*="st-key-banner_btn_row"] button:active,
div[class*="st-key-banner_btn_row"] [data-testid="stDownloadButton"] button:active {{
  transform: translateY(0px) !important;
  background: {_btn_color} !important;
}}
</style>
""", unsafe_allow_html=True)

    for a in alertes:
        st.warning(f" {a}")

    if st.button(t('btn_home'), key='retour_home'):
        st.session_state.page = 'landing'; st.session_state.scoring = None; st.rerun()

    # ── Partie 1 : header + banner (coins haut arrondis, pas de marge bas) ──
    html_p1 = '<div class="res-wrap" style="padding-bottom:0;">'
    html_p1 += _page_header_html()
    html_p1 += _banner_html(dec, client, dossier_id)
    html_p1 += '</div>'
    st.markdown(html_p1, unsafe_allow_html=True)

    # ── Barre de boutons (fond coloré, coins bas arrondis, collée au banner) ──
    with st.container(key="banner_btn_row"):
        c1, c2, c3 = st.columns([1, 1, 1])
        with c1:
            if st.button(f"↩ {t('btn_resimuler')}", key='top_resimuler', use_container_width=True):
                # Chercher segment_client dans toutes les sources possibles
                _segment = (
                    st.session_state.get("champs", {}).get("segment_client")
                    or (st.session_state.get("scoring") or {}).get("client", {}).get("segment_client")
                    or "prospect"
                )
                if _segment == "client_abb":
                    st.session_state.page = 'form_3q'
                else:
                    st.session_state.page = 'eligibilite'
                st.rerun()
        with c2:
            if st.button(f" {t('btn_conseiller')}", key='top_conseiller', use_container_width=True):
                st.session_state.chat_open = True
                st.session_state.chat_lang_picked = True
                st.session_state.show_lang_picker = False
                st.rerun()
        with c3:
            _telecharger_pdf(sc, dossier_id, lang, dl_key="dl_top_btn")

    # ── Partie 2 : reste de la page ──────────────────────────────────
    html_p2 = '<div class="res-wrap" style="padding-top:0;">'
    html_p2 += _kpi_grid_html(client)
    html_p2 += '<div class="main-grid">'
    html_p2 += _gauge_html(dec, client, dossier_id, score_100, note)
    html_p2 += _shap_html(shap_v, client, dossier_id)
    html_p2 += '</div>'
    if dec == 'ALERTE':
        html_p2 += f"""
<div class="res-card" style="margin-bottom:20px;border-left:4px solid #C9A020;
  background:linear-gradient(135deg,rgba(255,243,196,0.75),rgba(255,248,220,0.45));">
  <div class="card-h">
    <div class="ch-dot"></div>
    <h2 style="color:#7A5200;"> {t('alerte_label')}</h2>
  </div>
  <p style="font-size:13.5px;color:#5A4000;line-height:1.65;margin:0;">{t('sub_alerte')}</p>
</div>"""
    if dec in ('REFUSE', 'REFUSE_ELIG') or raisons or sugges:
        html_p2 += _raisons_sugges_html(raisons, sugges, lang)
    if dec == 'ACCORD':
        tc   = client.get('type_credit','')
        docs = [t('doc_cin'),t('doc_bulletins'),t('doc_attestation'),t('doc_releves'),t('doc_domicile')]
        if 'immo' in tc.lower(): docs.append(t('doc_compromis'))
        docs_html = ''.join(f'<div style="font-size:13px;padding:5px 0;color:var(--ink);">→ {d}</div>' for d in docs)
        html_p2 += (f'<div class="res-card" style="margin-bottom:20px;">'
                    f'<div class="card-h"><div class="ch-dot green"></div>'
                    f'<h2>{t("docs_agence_title")}</h2></div>'
                    f'{docs_html}</div>')
    html_p2 += _footer_html()
    html_p2 += '</div>'
    st.markdown(html_p2, unsafe_allow_html=True)

    is_refuse = dec in ('REFUSE','REFUSE_ELIG')
    if is_refuse:
        st.markdown(f"""
<div style="background:rgba(192,57,43,0.08);border:1px solid rgba(192,57,43,0.22);border-radius:14px;padding:14px 18px;margin:16px 0 8px;display:flex;align-items:flex-start;gap:12px;">
  <span style="font-size:18px;flex-shrink:0;"></span>
  <div style="font-size:13px;color:#8B1A1A;line-height:1.6;">{t('upload_disabled_msg')}</div>
</div>
<style>
div[class*="st-key-upload_section_wrap"] {{
  pointer-events: none !important; opacity: 0.42 !important;
  filter: grayscale(20%) !important; user-select: none !important;
}}
</style>""", unsafe_allow_html=True)
    else:
        st.markdown(f"""
<div style="padding:10px 0 6px;border-top:1px solid rgba(201,160,32,0.22);margin-top:24px;">
  <div style="font-family:'JetBrains Mono',monospace;font-size:9.5px;text-transform:uppercase;letter-spacing:0.2em;color:#7A5E0E;margin-bottom:4px;">{t('deposer_docs')}</div>
  <div style="font-size:12px;color:#A8895A;">{t('docs_subtitle')}</div>
</div>""", unsafe_allow_html=True)
    with st.container(key="upload_section_wrap"):
        render_upload_section(dossier_id)

    # ── CHATBOT avec sélecteur de langue (4 boutons) ─────────────────
    from ui.translations import is_rtl as _is_rtl_r

    if "langue_choisie"   not in st.session_state: st.session_state.langue_choisie   = None
    if "chat_open"        not in st.session_state: st.session_state.chat_open        = False
    if "chat_lang_picked" not in st.session_state: st.session_state.chat_lang_picked = False

    if not st.session_state.get("messages"):
        _amsg_r("assistant", _build_chat_intro(dec, client, dossier_id, shap_v))

    _rtl_r  = _is_rtl_r()
    _side_r = "left" if _rtl_r else "right"
    _lc_r   = st.session_state.langue_choisie
    _rb64_r = _rcb()

    _dis_css_r = (
        ".st-key-cb_r_panel .stTextInput input{pointer-events:none!important;"
        "opacity:0.40!important;background:#f0ead8!important;cursor:not-allowed!important;}"
        ".st-key-cb_r_panel div[data-testid='stFormSubmitButton'] button{"
        "pointer-events:none!important;opacity:0.30!important;}"
    ) if _lc_r is None else ""

    _fab_img_css_r = f"""
.st-key-cb_r_fab button {{
  background-image: url("data:image/png;base64,{_rb64_r}") !important;
  background-size: cover !important; background-position: center !important;
  background-repeat: no-repeat !important; background-color: transparent !important;
  clip-path: circle(50% at center) !important;
}}
.st-key-cb_r_fab button span {{ font-size: 0 !important; color: transparent !important; }}
""" if _rb64_r and not st.session_state.chat_open else ""

    st.markdown(f"""<style>
@keyframes cbFabPulse_r{{0%,100%{{box-shadow:0 6px 24px rgba(201,160,32,.45);}}50%{{box-shadow:0 6px 36px rgba(201,160,32,.68);}}}}
@keyframes cbStatus_r{{0%,100%{{opacity:1;transform:scale(1);}}50%{{opacity:.6;transform:scale(.82);}}}}
@keyframes cbDot_r{{0%,80%,100%{{transform:scale(.65);opacity:.4;}}40%{{transform:scale(1);opacity:1;}}}}
.st-key-cb_r_fab{{position:fixed!important;bottom:24px!important;{_side_r}:24px!important;z-index:10001!important;width:62px!important;}}
.st-key-cb_r_fab button{{width:62px!important;height:62px!important;border-radius:50%!important;font-size:26px!important;padding:0!important;background:linear-gradient(135deg,#C9A020 0%,#F5C800 100%)!important;color:#4A3200!important;border:none!important;animation:cbFabPulse_r 3s ease-in-out infinite!important;transition:transform .2s!important;}}
.st-key-cb_r_fab button:hover{{transform:scale(1.12) translateY(-2px)!important;}}
.st-key-cb_r_panel{{position:fixed!important;bottom:102px!important;{_side_r}:24px!important;width:420px!important;max-width:94vw!important;background:#FFF9EE!important;border:1px solid rgba(201,160,32,.30)!important;border-radius:20px 20px 6px 20px!important;box-shadow:0 14px 52px rgba(74,50,0,.22)!important;z-index:10000!important;overflow:hidden!important;direction:{'rtl' if _rtl_r else 'ltr'}!important;}}
.st-key-cb_r_panel>div{{gap:0!important;}}
.cb-header{{background:linear-gradient(135deg,#4A3200 0%,#6B4800 100%);padding:14px 18px;border-bottom:2px solid #C9A020;display:flex;align-items:center;gap:12px;flex-shrink:0;}}
.cb-header .cb-ava{{width:40px;height:40px;border-radius:50%;background:transparent;display:flex;align-items:center;justify-content:center;flex-shrink:0;overflow:hidden;box-shadow:0 2px 10px rgba(197,160,32,.38);}}
.cb-title{{font-weight:700;font-size:15px;color:#F5C800;font-family:'Fraunces',serif;}}
.cb-status{{font-size:12px;color:rgba(245,200,0,.70);margin-top:2px;display:flex;align-items:center;gap:6px;}}
.cb-status-dot{{width:7px;height:7px;border-radius:50%;background:#4CAF50;animation:cbStatus_r 2s ease-in-out infinite;flex-shrink:0;}}
.cb-body{{padding:16px 16px 8px;background:#FFF9EE;max-height:400px;overflow-y:auto;display:flex;flex-direction:column;gap:10px;}}
.cb-bot{{background:#fff;border:.5px solid rgba(201,160,32,.38);border-radius:14px 14px 14px 3px;padding:12px 16px;font-size:14px;max-width:85%;align-self:flex-start;color:#1A1200;line-height:1.65;box-shadow:0 2px 8px rgba(74,50,0,.06);}}
.cb-user{{background:linear-gradient(135deg,#C9A020 0%,#B08010 100%);color:#fff;font-weight:600;border-radius:14px 14px 3px 14px;padding:12px 16px;font-size:14px;max-width:85%;align-self:flex-end;line-height:1.65;box-shadow:0 4px 14px rgba(201,160,32,.30);}}
.cb-time{{font-size:10px;color:rgba(74,50,0,.38);margin-top:4px;}}
.cb-typing{{display:flex;align-items:center;gap:4px;padding:12px 18px!important;min-width:55px;}}
.cb-dot{{display:inline-block;width:8px;height:8px;border-radius:50%;background:#C9A020;opacity:.6;animation:cbDot_r 1.4s ease-in-out infinite;}}
.cb-dot:nth-child(2){{animation-delay:.22s;}}.cb-dot:nth-child(3){{animation-delay:.44s;}}
.cb-body::-webkit-scrollbar{{width:4px;}}.cb-body::-webkit-scrollbar-thumb{{background:rgba(201,160,32,.28);border-radius:4px;}}
.st-key-cb_r_panel div[data-testid="stForm"]{{border:none!important;padding:10px 16px 16px!important;background:#fff!important;border-top:1px solid rgba(201,160,32,.20)!important;}}
.st-key-cb_r_panel .stTextInput input{{border-radius:999px!important;border:1.5px solid rgba(201,160,32,.32)!important;font-size:14px!important;padding:10px 18px!important;color:#1A1200!important;background:#FFF9EE!important;}}
.st-key-cb_r_panel .stTextInput input:focus{{border-color:#C9A020!important;box-shadow:0 0 0 3px rgba(201,160,32,.14)!important;}}
.st-key-cb_r_panel div[data-testid="stFormSubmitButton"] button{{border-radius:50%!important;width:44px!important;height:44px!important;padding:0!important;font-size:18px!important;background:linear-gradient(135deg,#C9A020,#F5C800)!important;color:#4A3200!important;border:none!important;box-shadow:0 3px 12px rgba(201,160,32,.32)!important;transition:opacity .18s,filter .18s!important;}}
.st-key-cb_r_panel [data-testid="InputInstructions"]{{display:none!important;}}
.st-key-cb_r_panel div[data-testid="stForm"]:has(input:placeholder-shown) div[data-testid="stFormSubmitButton"] button{{opacity:.35!important;filter:grayscale(70%)!important;cursor:not-allowed!important;pointer-events:none!important;box-shadow:none!important;}}
.st-key-cb_r_lang_btns{{background:#FFF9EE!important;padding:4px 12px 12px!important;}}
.st-key-cb_r_lang_btns [data-testid="stColumns"]{{gap:4px!important;}}
.st-key-cb_r_lang_btns button{{font-size:12px!important;font-weight:600!important;color:#6B4800!important;background:rgba(201,160,32,.10)!important;border:1.5px solid rgba(201,160,32,.45)!important;border-radius:999px!important;padding:5px 4px!important;min-height:0!important;height:auto!important;width:100%!important;white-space:nowrap!important;transition:background .15s,color .15s!important;}}
.st-key-cb_r_lang_btns button:hover{{background:#C9A020!important;color:#fff!important;border-color:#C9A020!important;}}
{_fab_img_css_r}{_dis_css_r}
</style>""", unsafe_allow_html=True)

    # FAB
    if st.button("×" if st.session_state.chat_open else "·", key="cb_r_fab"):
        st.session_state.chat_open = not st.session_state.chat_open
        st.rerun()

    if st.session_state.chat_open:
        _av_r = (
            f'<img src="data:image/png;base64,{_rb64_r}" '
            f'style="width:40px;height:40px;border-radius:50%;object-fit:cover;">'
            if _rb64_r else '<span style="font-size:22px;"></span>'
        )
        with st.container(key="cb_r_panel"):
            st.markdown(f"""
<div class="cb-header">
  <div class="cb-ava">{_av_r}</div>
  <div>
    <div class="cb-title">{t('chat_title')}</div>
    <div class="cb-status"><span class="cb-status-dot"></span>{t('chat_online')}</div>
  </div>
</div>""", unsafe_allow_html=True)
            st.markdown(f'<div class="cb-body">{_bub(_rtl_r)}</div>', unsafe_allow_html=True)

            if _lc_r is None:
                with st.container(key="cb_r_lang_btns"):
                    _rc1, _rc2, _rc3, _rc4 = st.columns(4)
                    for _rcol, (_rcode, _rlbl) in zip(
                        [_rc1, _rc2, _rc3, _rc4],
                        [("ar","العربية"),("fr","Français"),("en","English"),("darija","الدارجة")]
                    ):
                        with _rcol:
                            if st.button(_rlbl, key=f"cb_r_lp_{_rcode}"):
                                st.session_state.langue_choisie    = _rcode
                                st.session_state.chatbot_lang_mode = _rcode
                                st.session_state.conversation_lang = None
                                st.session_state.chat_lang_picked  = True
                                st.rerun()

            with st.form("cb_r_form", clear_on_submit=True):
                _rci, _rcb2 = st.columns([5, 1])
                with _rci:
                    _rinp = st.text_input(
                        "msg", label_visibility="collapsed",
                        placeholder=t("chat_ph") if _lc_r else "Choisissez d'abord une langue ↑",
                        disabled=(_lc_r is None),
                    )
                with _rcb2:
                    _rsent = st.form_submit_button("➤")

            if _rsent and _rinp and _rinp.strip() and not st.session_state.get("_chat_pending"):
                st.session_state.chat_lang_picked = True
                _amsg_r("user", _rinp.strip())
                st.session_state["_chat_pending"] = _rinp.strip()
                st.rerun()

            if st.session_state.get("_chat_pending"):
                _rpm = st.session_state.pop("_chat_pending")
                _rrep = repondre_chat(_rpm, engines)
                _amsg_r("assistant", _rrep)
                if dossier_id:
                    sauvegarder_conversation(dossier_id, st.session_state.messages)
                st.rerun()

    _msgs = st.session_state.get('messages', [])
    if _msgs and dossier_id:
        sauvegarder_conversation(dossier_id, _msgs)