"""ui_c/styles_c.py — CSS Interface Conseiller (crème + brun + or, identité Al Barid Bank)"""
import streamlit as st


def inject_css_conseiller():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
  --navy:        #3A2700;
  --navy-light:  #5A3D08;
  --accent:      #C9A020;
  --accent-2:    #E8C94A;
  --bg:          #FBF6E9;
  --card:        #FFFDF6;
  --border:      rgba(201,160,32,0.25);
  --text:        #1A1200;
  --text-muted:  #7A5E0E;
  --text-soft:   #9C8245;
  --green:       #1A6B3C;
  --green-bg:    #E7F3EA;
  --amber:       #B45309;
  --amber-bg:    #FEF3DC;
  --red:         #C0392B;
  --red-bg:      #FBE7E3;
  --gold:        #C9A020;
  --gold-light:  #E8C94A;
  --gold-bg:     rgba(201,160,32,0.10);
  --gold-border: rgba(201,160,32,0.40);
}

#MainMenu, header[data-testid="stHeader"], footer,
.stDeployButton, div[data-testid="stToolbar"] { display:none!important; }
[data-testid="collapsedControl"] { display:none; }
.block-container {
    max-width: 1400px;
    margin: auto;
    padding-top: 0rem !important;
    padding-bottom: 1rem !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
}

body, .stApp {
  font-family: 'Inter', sans-serif;
  font-size: 16px;
  color: var(--text);
}

.stApp { background: var(--bg) !important; }

/* ── ICONS ── */
.icon { display:inline-block; vertical-align:-3px; margin-right:6px; width:18px; height:18px; }
.icon-sm { width:14px; height:14px; vertical-align:-2px; margin-right:4px; }

/* ── KPI CARDS ── */

.c-metric:hover {
  box-shadow: 0 4px 14px rgba(16,24,40,0.08);
  border-top-color: var(--gold);
}
.c-metric-lbl {
  font-size: 15px; font-weight: 700;
  color: var(--text-muted); text-transform: uppercase;
  letter-spacing: 0.04em; margin-bottom: 8px;
  display: flex; align-items: center; gap: 6px;
}
.c-metric-val {
  font-family: 'Fraunces', serif;
  font-size: 42px;
  font-weight: 700;
  color: var(--text);
  line-height: 1;
}

/* ── SECTION CARDS ── */
.c-section {
  background: var(--card);
  border: 1px solid var(--border);
  border-top: 3px solid var(--gold-light);
  border-radius: 12px;
  padding: 24px 28px;
  margin-bottom: 20px;
  box-shadow: 0 1px 3px rgba(16,24,40,0.04);
}
.c-section-title {
  font-family: 'Fraunces', serif;
  font-size: 24px;
  font-weight: 700;
  color: var(--text);

  margin-bottom: 22px;
  padding-bottom: 16px;

  border-bottom: 1px solid var(--border);

  display: flex;
  align-items: center;
  gap: 12px;
}
.c-section-title::before {
  content: "";
  display: inline-block;
  flex-shrink: 0;

  width: 4px;
  height: 22px;

  background: linear-gradient(
      180deg,
      var(--gold),
      var(--gold-light)
  );

  border-radius: 3px;
}

/* ── BADGES DÉCISION ── */
.badge-accord {
  display:inline-flex; align-items:center; gap:6px;
  padding:5px 14px; border-radius:6px;
  font-size:13px; font-weight:600;
  background: var(--green-bg); color: var(--green);
  border: 1px solid rgba(21,128,61,0.25);
}
.badge-alerte {
  display:inline-flex; align-items:center; gap:6px;
  padding:5px 14px; border-radius:6px;
  font-size:13px; font-weight:600;
  background: var(--amber-bg); color: var(--amber);
  border: 1px solid rgba(180,83,9,0.25);
}
.badge-refuse {
  display:inline-flex; align-items:center; gap:6px;
  padding:5px 14px; border-radius:6px;
  font-size:13px; font-weight:600;
  background: var(--red-bg); color: var(--red);
  border: 1px solid rgba(185,28,28,0.25);
}
.badge-attente {
  display:inline-flex; align-items:center; gap:6px;
  padding:5px 14px; border-radius:6px;
  font-size:13px; font-weight:600;
  background: #FBF1D9; color: #8B6D00;
  border: 1px solid rgba(139,109,0,0.25);
}

/* ── TABLEAU ── */
.c-table { width:100%; border-collapse:collapse; font-size:14px; }
.c-table th {
  background: #FBF6E9; padding: 12px 16px; text-align: left;
  font-weight: 600; font-size: 12px; letter-spacing: 0.04em;
  text-transform: uppercase; color: var(--text-muted);
  border-bottom: 2px solid var(--border);
}
.c-table td { padding: 14px 16px; border-bottom: 1px solid var(--border); color: var(--text); }
.c-table tr:hover td { background: rgba(201,160,32,0.05); }
.dossier-id { font-family:'JetBrains Mono',monospace; font-size:13px; color: var(--text-muted); }
.abb-note   { font-family:'JetBrains Mono',monospace; font-weight:700; color: var(--navy); }

/* ── ONGLETS ── */
div[data-testid="stTabs"] button {
  font-family:'Inter',sans-serif!important;
  font-size:16px!important; font-weight:700!important;
  color: var(--text-muted) !important;
  padding:10px 18px!important;
}
div[data-testid="stTabs"] button[aria-selected="true"] {
  color: var(--gold) !important;
  border-bottom-color: var(--gold) !important;
}

/* ── MÉTRIQUES ── */
div[data-testid="stMetricValue"] {
  font-size:26px!important; font-weight:700!important; color: var(--text) !important;
}
div[data-testid="stMetricLabel"] {
  font-size:15px!important;
  font-weight:600!important;
}

/* ── BOUTONS ── */
div[data-testid="stButton"] > button {
  font-family:'Inter',sans-serif!important;
  border-radius:8px!important; font-weight:600!important; font-size:16px!important;
  border:1px solid var(--border)!important;
  background: var(--card) !important; color: var(--text) !important;
  transition: all .15s ease !important;
}
div[data-testid="stButton"] > button:hover {
  border-color: var(--gold) !important;
  color: var(--gold) !important;
  background: var(--gold-bg) !important;
}

/* ── INPUTS ── */
div[data-testid="stSelectbox"] > div > div {
  border-color: var(--border) !important;
  border-radius:8px!important;
  background: var(--card) !important;
  font-size:16px !important;
}
div[data-testid="stTextArea"] textarea,
div[data-testid="stTextInput"] input {
  border-color: var(--border) !important; border-radius:8px!important;
  background: var(--card) !important; font-size: 16px !important;
}
div[data-testid="stTextArea"] textarea:focus,
div[data-testid="stTextInput"] input:focus {
  border-color: var(--gold) !important;
  box-shadow: 0 0 0 3px var(--gold-border) !important;
}

/* ── PROGRESS ── */
div[data-testid="stProgress"] > div > div {
  background: linear-gradient(90deg, var(--gold), var(--gold-light)) !important;
  border-radius:999px!important;
}

/* ── ALERTS ── */
div[data-testid="stSuccess"] {
  background: var(--green-bg) !important; border-color: var(--green) !important; color: var(--green) !important;
}
div[data-testid="stWarning"] {
  background: var(--amber-bg) !important; border-color: var(--amber) !important; color: var(--amber) !important;
}
div[data-testid="stError"] {
  background: var(--red-bg) !important; border-color: var(--red) !important; color: var(--red) !important;
}
div[data-testid="stExpander"] {
  border:1px solid var(--border) !important; border-radius:8px!important; background: var(--card) !important;
}
div[data-testid="stExpander"] summary { font-size: 14px !important; font-weight: 600 !important; }

/* ── CHAT ── */
.cc-bot {
  background: #F7F0DC; border:1px solid var(--border);
  border-radius:12px 12px 12px 3px;
  padding:12px 16px; font-size:14px; max-width:85%; color: var(--text);
}
.cc-user {
  background: var(--navy);
  color:#fff; border-radius:12px 12px 3px 12px;
  padding:12px 16px; font-size:14px; max-width:85%; margin-left:auto;
}
.cc-time { font-size:11px; color: var(--text-soft); margin-top:4px; }

/* ── SHAP ── */
.shap-risque {
  display:inline-flex; align-items:center; gap:6px;
  background: var(--red-bg); color: var(--red);
  border-radius:6px; padding:3px 12px;
  font-size:12px; font-weight:600; font-family:'JetBrains Mono',monospace;
}
.shap-protecteur {
  display:inline-flex; align-items:center; gap:6px;
  background: var(--green-bg); color: var(--green);
  border-radius:6px; padding:3px 12px;
  font-size:12px; font-weight:600; font-family:'JetBrains Mono',monospace;
}

::-webkit-scrollbar { width:6px; height:6px; }
::-webkit-scrollbar-thumb { background:#D8C48A; border-radius:4px; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  ICÔNES SVG
# ══════════════════════════════════════════════════════════════════════
ICONS = {
    "bank":        '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 21h18M3 10h18M5 6l7-3 7 3M4 10v11M20 10v11M8 14v3M12 14v3M16 14v3"/></svg>',
    "folder":      '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2V7z"/></svg>',
    "clock":       '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 3"/></svg>',
    "check":       '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 6L9 17l-5-5"/></svg>',
    "alert":       '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 9v4M12 17h.01M10.3 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.7 3.86a2 2 0 00-3.4 0z"/></svg>',
    "x":           '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 6L6 18M6 6l12 12"/></svg>',
    "trending-up": '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M23 6l-9.5 9.5-5-5L1 18"/><path d="M17 6h6v6"/></svg>',
    "lock":        '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0110 0v4"/></svg>',
    "unlock":      '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 019.9-1"/></svg>',
    "user":        '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="7" r="4"/><path d="M5.5 21a6.5 6.5 0 0113 0"/></svg>',
    "chart":       '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3v18h18M7 16l4-6 4 3 5-7"/></svg>',
    "search":      '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>',
    "file":        '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/></svg>',
    "chat":        '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 11.5a8.38 8.38 0 01-.9 3.8 8.5 8.5 0 01-7.6 4.7 8.38 8.38 0 01-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 01-.9-3.8 8.5 8.5 0 014.7-7.6 8.38 8.38 0 013.8-.9h.5a8.48 8.48 0 018 8v.5z"/></svg>',
    "scale":       '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3v18M3 7l4-4 4 4M17 7l4-4 4 4M3 7c0 4 8 4 8 0M13 7c0 4 8 4 8 0"/></svg>',
    "calendar":    '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>',
    "arrow-up":    '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 19V5M5 12l7-7 7 7"/></svg>',
    "shield":      '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l8 4v6c0 5-3.5 8-8 10-4.5-2-8-5-8-10V6z"/></svg>',
    "pin":         '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 21s7-6.5 7-12a7 7 0 10-14 0c0 5.5 7 12 7 12z"/><circle cx="12" cy="9" r="2.5"/></svg>',
    "info":        '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 16v-5M12 8h.01"/></svg>',
    "logout":      '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4M16 17l5-5-5-5M21 12H9"/></svg>',
    "refresh":     '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M23 4v6h-6M1 20v-6h6"/><path d="M3.5 9a9 9 0 0114.5-3.5L23 10M1 14l5.5 4.5A9 9 0 0020.5 15"/></svg>',
    "trophy":      '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 01-10 0V4z"/><path d="M17 5h3a2 2 0 01-2 4M7 5H4a2 2 0 002 4"/></svg>',
}


def icon(name: str) -> str:
    return ICONS.get(name, "")