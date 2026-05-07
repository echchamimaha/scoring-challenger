"""
app_client.py — Interface Client Chatbot Al Barid Bank
Streamlit — Design inspiré ABB avec identité visuelle forte
Multilingue : FR / AR / Darija / EN
"""

import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import json
import time
import random
from datetime import datetime
from core.shap_engine      import SHAPEngine
from core.ocr_engine       import OCREngine
from core.rag_engine       import RAGEngine
from core.claude_api       import ClaudeClient, detecter_langue
from core.conseiller_router import ConseillerRouter

# ══════════════════════════════════════════════════════════════════
# CONFIG PAGE
# ══════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Al Barid Bank — Espace Crédit",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ══════════════════════════════════════════════════════════════════
# CSS CUSTOM — Identité ABB Premium
# ══════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=DM+Sans:wght@300;400;500;600&display=swap');

:root {
  --bleu:    #003087;
  --or:      #E8A000;
  --or2:     #F5C518;
  --blanc:   #FFFFFF;
  --gris1:   #F4F6F9;
  --gris2:   #E8ECF2;
  --gris3:   #8896A8;
  --vert:    #1A9E5A;
  --rouge:   #D63031;
  --orange:  #E67E22;
  --shadow:  0 4px 20px rgba(0,48,135,0.12);
  --shadow2: 0 8px 32px rgba(0,48,135,0.18);
}

* { font-family: 'DM Sans', sans-serif; }

/* Masquer éléments Streamlit par défaut */
#MainMenu, footer, header { visibility: hidden; }
.stDeployButton { display: none; }
.block-container { padding: 0 !important; max-width: 100% !important; }

/* ─── HEADER ─── */
.abb-header {
  background: linear-gradient(135deg, var(--bleu) 0%, #001a5e 100%);
  padding: 14px 40px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: var(--shadow2);
}
.abb-logo {
  font-family: 'Playfair Display', serif;
  color: var(--blanc);
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.5px;
}
.abb-logo span { color: var(--or); }
.abb-tagline {
  color: rgba(255,255,255,0.6);
  font-size: 11px;
  margin-top: 2px;
  letter-spacing: 1.5px;
  text-transform: uppercase;
}
.abb-nav {
  display: flex; gap: 8px; align-items: center;
}
.abb-badge {
  background: var(--or);
  color: var(--bleu);
  font-size: 11px;
  font-weight: 700;
  padding: 4px 12px;
  border-radius: 20px;
  letter-spacing: 0.5px;
}
.abb-badge-outline {
  border: 1.5px solid rgba(255,255,255,0.4);
  color: white;
  font-size: 11px;
  padding: 4px 12px;
  border-radius: 20px;
}

/* ─── LAYOUT PRINCIPAL ─── */
.main-container {
  display: grid;
  grid-template-columns: 340px 1fr;
  height: calc(100vh - 62px);
  background: var(--gris1);
}

/* ─── SIDEBAR DOSSIER ─── */
.dossier-panel {
  background: var(--blanc);
  border-right: 1px solid var(--gris2);
  overflow-y: auto;
  padding: 24px 20px;
}
.dossier-titre {
  font-family: 'Playfair Display', serif;
  font-size: 16px;
  color: var(--bleu);
  font-weight: 700;
  margin-bottom: 4px;
}
.dossier-ref {
  color: var(--gris3);
  font-size: 11px;
  letter-spacing: 1px;
  text-transform: uppercase;
  margin-bottom: 20px;
}

/* Statut badge */
.statut-accord  { background:#e8f8ef; color:#1A9E5A; border:1.5px solid #1A9E5A; }
.statut-alerte  { background:#fff8e1; color:#E8A000; border:1.5px solid #E8A000; }
.statut-refuse  { background:#fdecea; color:#D63031; border:1.5px solid #D63031; }
.statut-badge {
  display:inline-block; padding:6px 16px; border-radius:20px;
  font-size:12px; font-weight:700; margin-bottom:20px;
  letter-spacing:0.5px;
}

/* Métriques */
.metric-card {
  background: var(--gris1);
  border-radius: 12px;
  padding: 12px 14px;
  margin-bottom: 10px;
  border-left: 3px solid var(--bleu);
}
.metric-label { color: var(--gris3); font-size: 10px; text-transform: uppercase; letter-spacing: 1px; }
.metric-value { color: var(--bleu); font-size: 18px; font-weight: 700; margin-top: 2px; }

/* Docs requis */
.docs-section { margin-top: 20px; }
.docs-titre {
  font-size: 11px; text-transform: uppercase; letter-spacing: 1px;
  color: var(--gris3); margin-bottom: 10px; font-weight: 600;
}
.doc-item {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 10px; border-radius: 8px;
  margin-bottom: 6px; font-size: 12px;
  background: var(--gris1); color: #444;
  border: 1px solid var(--gris2);
  transition: all 0.2s;
}
.doc-item.uploaded {
  background: #e8f8ef; color: var(--vert);
  border-color: var(--vert);
}
.doc-dot { width:6px; height:6px; border-radius:50%; background:var(--gris3); flex-shrink:0; }
.doc-dot.ok { background: var(--vert); }

/* ─── CHAT PANEL ─── */
.chat-panel {
  display: flex; flex-direction: column; height: 100%;
}
.conseiller-header {
  background: var(--blanc);
  border-bottom: 1px solid var(--gris2);
  padding: 16px 24px;
  display: flex; align-items: center; gap: 14px;
}
.avatar {
  width: 44px; height: 44px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 16px; color: white;
  flex-shrink: 0;
}
.conseiller-nom { font-weight: 700; color: var(--bleu); font-size: 15px; }
.conseiller-titre { color: var(--gris3); font-size: 12px; }
.online-dot {
  width:8px; height:8px; border-radius:50%; background: var(--vert);
  display:inline-block; margin-right:4px;
  box-shadow: 0 0 0 2px rgba(26,158,90,0.3);
  animation: pulse 2s infinite;
}
@keyframes pulse {
  0%,100% { box-shadow: 0 0 0 2px rgba(26,158,90,0.3); }
  50%      { box-shadow: 0 0 0 5px rgba(26,158,90,0.1); }
}

/* Messages */
.messages-container {
  flex: 1; overflow-y: auto; padding: 20px 24px;
  display: flex; flex-direction: column; gap: 14px;
  background: var(--gris1);
}
.msg-row { display: flex; align-items: flex-end; gap: 8px; }
.msg-row.client { flex-direction: row-reverse; }

.msg-bubble {
  max-width: 68%; padding: 12px 16px; border-radius: 18px;
  font-size: 14px; line-height: 1.6; position: relative;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08);
}
.msg-bubble.conseiller {
  background: var(--blanc);
  color: #222;
  border-bottom-left-radius: 4px;
}
.msg-bubble.client {
  background: linear-gradient(135deg, var(--bleu), #0040b0);
  color: white;
  border-bottom-right-radius: 4px;
}
.msg-time {
  font-size: 10px; color: var(--gris3); margin-top: 4px;
  text-align: right;
}
.msg-time.conseiller { text-align: left; }

/* Input zone */
.input-zone {
  background: var(--blanc);
  border-top: 1px solid var(--gris2);
  padding: 16px 24px;
}
.lang-selector {
  display: flex; gap: 6px; margin-bottom: 10px;
}
.lang-btn {
  padding: 4px 12px; border-radius: 14px; font-size: 11px;
  border: 1.5px solid var(--gris2); cursor: pointer;
  font-weight: 600; transition: all 0.2s;
  background: white; color: var(--gris3);
}
.lang-btn.active {
  background: var(--bleu); color: white; border-color: var(--bleu);
}

/* ─── CARTE CONSEILLER ─── */
.conseiller-card {
  background: white;
  border: 2px solid var(--or);
  border-radius: 16px;
  padding: 16px;
  margin: 8px 0;
  box-shadow: var(--shadow);
}
.btn-primary {
  background: var(--bleu); color: white;
  border: none; border-radius: 10px;
  padding: 8px 18px; font-size: 12px; font-weight: 700;
  cursor: pointer; margin-right: 6px; margin-top: 8px;
}
.btn-secondary {
  background: white; color: var(--bleu);
  border: 2px solid var(--bleu); border-radius: 10px;
  padding: 7px 18px; font-size: 12px; font-weight: 700;
  cursor: pointer; margin-top: 8px;
}

/* ─── UPLOAD ─── */
.upload-zone {
  border: 2px dashed var(--gris2);
  border-radius: 12px; padding: 16px;
  text-align: center; font-size: 12px;
  color: var(--gris3); margin: 10px 0;
  transition: all 0.2s;
  background: var(--gris1);
}
.upload-zone:hover { border-color: var(--bleu); background: #eef2fb; }

/* ─── ANIMATIONS ─── */
.typing-dots {
  display: flex; gap: 4px; padding: 10px;
}
.typing-dots span {
  width:8px; height:8px; border-radius:50%;
  background: var(--gris3); animation: bounce 1.2s infinite;
}
.typing-dots span:nth-child(2) { animation-delay: 0.2s; }
.typing-dots span:nth-child(3) { animation-delay: 0.4s; }
@keyframes bounce {
  0%,60%,100% { transform: translateY(0); }
  30%          { transform: translateY(-8px); }
}

/* Scrollbar custom */
::-webkit-scrollbar { width: 4px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--gris2); border-radius: 4px; }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════
# INITIALISATION SESSION STATE
# ══════════════════════════════════════════════════════════════════
def init_session():
    defaults = {
        'messages':           [],
        'langue':             'fr',
        'dossier':            None,
        'decision':           None,
        'docs_requis':        {'base': [], 'specifiques': [], 'tous': [], 'raisons': []},
        'docs_uploades':      [],
        'conseiller':         None,
        'system_prompt':      '',
        'num_telephone':      '',
        'rappel_demande':     False,
        'creneau_choisi':     None,
        'vars_critiques':     [],
        'conseiller_visible': False,
        'shap_engine':        None,
        'ocr_engine':         None,
        'rag_engine':         None,
        'claude_client':      None,
        'router':             None,
        'api_key':            '',
        'dossier_id':         '',
        'mode_connexion':     'nouveau',  # 'existant' ou 'nouveau'
        'etape_onboarding':   0,
        'champs_nouveau':     {},
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_session()

# ══════════════════════════════════════════════════════════════════
# CHARGEMENT ENGINES
# ══════════════════════════════════════════════════════════════════
@st.cache_resource
def charger_engines(api_key):
    shap   = SHAPEngine()
    ocr    = OCREngine()
    rag    = RAGEngine()
    claude = ClaudeClient(api_key=api_key)
    router = ConseillerRouter()
    return shap, ocr, rag, claude, router

# ══════════════════════════════════════════════════════════════════
# HEADER ABB
# ══════════════════════════════════════════════════════════════════
st.markdown("""
<div class="abb-header">
  <div>
    <div class="abb-logo">AL BARID <span>BANK</span> &nbsp;|&nbsp; البريد بنك</div>
    <div class="abb-tagline">Votre banque de proximité · بنك القرب</div>
  </div>
  <div class="abb-nav">
    <span class="abb-badge-outline">Espace Crédit Digital</span>
    <span class="abb-badge">🔒 Sécurisé</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════
# SIDEBAR — Configuration (cachée en production)
# ══════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    api_key = st.text_input(
        "Clé API Anthropic",
        type="password",
        value=st.session_state.api_key,
        placeholder="sk-ant-..."
    )
    if api_key != st.session_state.api_key:
        st.session_state.api_key = api_key
        st.cache_resource.clear()

    st.divider()
    st.markdown("### 📂 Charger dossier test")

    # Chargement depuis shap_values.csv
    if st.button("🔄 Charger dossier ALERTE (demo)"):
        try:
            df = pd.read_csv('results/shap_values.csv')
            # Chercher un client borderline
            borderline = df[
                (df['proba_ml'] >= 0.38) & (df['proba_ml'] < 0.55)
            ]
            if len(borderline) > 0:
                idx = borderline.index[0]
                st.session_state.dossier = {
                    'idx': idx, 'proba_ml': df.loc[idx, 'proba_ml'],
                    'type_credit': 'immobilier',
                    'montant_credit_mad': 450000,
                    'duree_credit_mois': 180,
                    'age_ans': 38, 'csp_abb': 'G33_Fonctionnaires',
                    'anciennete_bancaire_ans': 0.5,
                    'taux_endettement': 0.36,
                    'reste_a_vivre': 5200,
                    'note_abb': 'B-', 'pd_pit': 7.0,
                }
                st.session_state.decision   = 'ALERTE'
                st.session_state.dossier_id = f"ABB-{2026}-{random.randint(10000,99999)}"
                st.success(f"Dossier ALERTE chargé !")
                st.rerun()
        except Exception as e:
            st.error(f"Erreur: {e}")

    if st.button("✅ Charger dossier ACCORD (demo)"):
        st.session_state.dossier = {
            'idx': 0, 'proba_ml': 0.22,
            'type_credit': 'immobilier',
            'montant_credit_mad': 350000,
            'duree_credit_mois': 144,
            'age_ans': 42, 'csp_abb': 'G33_Fonctionnaires',
            'anciennete_bancaire_ans': 8,
            'taux_endettement': 0.25,
            'reste_a_vivre': 7500,
            'note_abb': 'B+', 'pd_pit': 2.2,
        }
        st.session_state.decision   = 'ACCORD'
        st.session_state.dossier_id = f"ABB-{2026}-{random.randint(10000,99999)}"
        st.rerun()

    if st.button("❌ Charger dossier REFUS (demo)"):
        st.session_state.dossier = {
            'idx': 0, 'proba_ml': 0.72,
            'type_credit': 'immobilier',
            'montant_credit_mad': 600000,
            'duree_credit_mois': 240,
            'age_ans': 45, 'csp_abb': 'G34_Commercants',
            'anciennete_bancaire_ans': 0,
            'taux_endettement': 0.48,
            'reste_a_vivre': 1200,
            'note_abb': 'B-', 'pd_pit': 9.1,
        }
        st.session_state.decision   = 'REFUSE'
        st.session_state.dossier_id = f"ABB-{2026}-{random.randint(10000,99999)}"
        st.rerun()

    st.divider()
    langue_choices = {'🇫🇷 Français': 'fr', '🇲🇦 Darija': 'darija',
                      '🇸🇦 العربية': 'ar', '🇬🇧 English': 'en'}
    langue_label = st.selectbox("Langue", list(langue_choices.keys()))
    st.session_state.langue = langue_choices[langue_label]

# ══════════════════════════════════════════════════════════════════
# CHARGEMENT ENGINES
# ══════════════════════════════════════════════════════════════════
if st.session_state.api_key:
    engines = charger_engines(st.session_state.api_key)
    shap_engine, ocr_engine, rag_engine, claude_client, router = engines
else:
    shap_engine  = SHAPEngine()
    ocr_engine   = OCREngine()
    rag_engine   = RAGEngine()
    claude_client = None
    router        = ConseillerRouter()

# ══════════════════════════════════════════════════════════════════
# PRÉPARATION DU DOSSIER (si chargé)
# ══════════════════════════════════════════════════════════════════
if st.session_state.dossier and not st.session_state.system_prompt:
    dossier   = st.session_state.dossier
    decision  = st.session_state.decision
    langue    = st.session_state.langue

    # Variables critiques SHAP
    vars_crit = []
    if dossier.get('idx') is not None:
        vars_crit = shap_engine.top_variables_client(dossier['idx'], n=3)
    st.session_state.vars_critiques = vars_crit

    # Documents requis
    docs = shap_engine.documents_requis(vars_crit, dossier.get('type_credit', 'immobilier'))
    st.session_state.docs_requis = docs

    # Conseiller
    conseiller = router.trouver_conseiller(dossier.get('type_credit', 'immobilier'), langue)
    st.session_state.conseiller = conseiller

    # System prompt
    brief = shap_engine.brief_conseiller(dossier, decision, vars_crit, docs)
    st.session_state.system_prompt = brief

    # Message d'accueil
    explication = shap_engine.explication_decision(decision, vars_crit, dossier, langue)
    msg_accueil = explication

    if decision == 'ACCORD':
        docs_txt = '\n'.join([f"• {d}" for d in docs['base'][:5]])
        msg_accueil += f"\n\n**Documents à apporter en agence :**\n{docs_txt}"
    elif decision == 'ALERTE' and vars_crit:
        msg_accueil += "\n\n" + ("Pour accélérer votre dossier, quelques documents complémentaires sont nécessaires. Je vous guide étape par étape."
                                  if langue == 'fr' else
                                  "Gbir doc 3awda khassna nkamlu b-7wayej." if langue == 'darija' else
                                  "نحتاج بعض المستندات الإضافية لتسريع ملفك." if langue == 'ar' else
                                  "To speed up your file, a few additional documents are needed.")

    st.session_state.messages = [{
        'role':    'assistant',
        'content': msg_accueil,
        'time':    datetime.now().strftime('%H:%M'),
    }]

# ══════════════════════════════════════════════════════════════════
# LAYOUT PRINCIPAL — 2 colonnes
# ══════════════════════════════════════════════════════════════════
col_dossier, col_chat = st.columns([1, 2.2])

# ── COLONNE DOSSIER ─────────────────────────────────────────────
with col_dossier:
    st.markdown("---")

    if not st.session_state.dossier:
        st.markdown("### 🏦 Bienvenue")
        st.info("Chargez un dossier depuis le panneau latéral pour commencer la démonstration.")
    else:
        dossier  = st.session_state.dossier
        decision = st.session_state.decision

        # Référence dossier
        st.markdown(f"**Référence :** `{st.session_state.dossier_id}`")

        # Badge statut
        colors = {
            'ACCORD': ('✅ ACCORD', 'statut-accord'),
            'ALERTE': ('⚠️ EXAMEN EN COURS', 'statut-alerte'),
            'REFUSE': ('✗ NON RETENU', 'statut-refuse'),
        }
        label, cls = colors.get(decision, ('—', ''))
        st.markdown(f'<span class="statut-badge {cls}">{label}</span>',
                    unsafe_allow_html=True)

        # Métriques
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Montant", f"{dossier.get('montant_credit_mad',0):,.0f} MAD")
            st.metric("Taux endettement", f"{dossier.get('taux_endettement',0):.1%}")
        with col2:
            st.metric("Durée", f"{dossier.get('duree_credit_mois',0)} mois")
            st.metric("Note ABB", dossier.get('note_abb', '—'))

        st.markdown("---")

        # Documents
        docs_requis  = st.session_state.docs_requis
        docs_uploads = st.session_state.docs_uploades
        tous_docs    = (docs_requis.get('specifiques') or []) + (docs_requis.get('base') or [])[:3]

        if tous_docs:
            st.markdown("**📋 Documents**")
            for doc in tous_docs[:6]:
                uploaded = any(doc[:15].lower() in u.lower() for u in docs_uploads)
                icon     = "✅" if uploaded else "⬜"
                st.markdown(f"{icon} {doc[:45]}")

        st.markdown("---")

        # Variables SHAP (interne — affiché ici pour la démo jury)
        if st.session_state.vars_critiques:
            with st.expander("🔍 Analyse interne (SHAP)"):
                for v in st.session_state.vars_critiques:
                    color = "🔴" if v['direction'] == 'RISQUE' else "🟢"
                    st.markdown(
                        f"{color} **{v['feature']}**  \n"
                        f"SHAP: `{v['shap_value']:+.4f}` — {v['direction']}"
                    )

# ── COLONNE CHAT ─────────────────────────────────────────────────
with col_chat:
    if not st.session_state.dossier:
        st.markdown("### 💬 Démarrer")
        st.write("Chargez un dossier depuis le panneau latéral pour accéder au chatbot.")
    else:
        conseiller = st.session_state.conseiller or {}

        # ── En-tête conseiller ───────────────────────────────────
        couleur    = conseiller.get('couleur', '#003087')
        initiales  = conseiller.get('photo_initiales', 'AB')
        nom        = conseiller.get('nom', 'Conseiller ABB')
        titre      = conseiller.get('titre', 'Conseiller Crédit')
        agence     = conseiller.get('agence', '')

        st.markdown(f"""
        <div style="background:white; border-bottom:1px solid #E8ECF2;
                    padding:14px 16px; border-radius:12px 12px 0 0;
                    display:flex; align-items:center; gap:12px; margin-bottom:0;">
          <div style="width:42px;height:42px;border-radius:50%;
                      background:{couleur};display:flex;align-items:center;
                      justify-content:center;color:white;font-weight:700;font-size:15px;">
            {initiales}
          </div>
          <div>
            <div style="font-weight:700;color:#003087;font-size:15px;">{nom}</div>
            <div style="color:#8896A8;font-size:11px;">
              <span class="online-dot"></span>{titre} — {agence}
            </div>
          </div>
          <div style="margin-left:auto;font-size:11px;color:#1A9E5A;font-weight:600;">
            🟢 En ligne
          </div>
        </div>
        """, unsafe_allow_html=True)

        # ── Messages ─────────────────────────────────────────────
        chat_container = st.container()
        with chat_container:
            for msg in st.session_state.messages:
                role    = msg['role']
                content = msg['content']
                heure   = msg.get('time', '')

                if role == 'assistant':
                    with st.chat_message("assistant", avatar="🏦"):
                        st.markdown(content)
                        st.caption(f"{nom} · {heure}")
                else:
                    with st.chat_message("user", avatar="👤"):
                        st.markdown(content)
                        st.caption(f"Vous · {heure}")

        # ── Zone Upload ──────────────────────────────────────────
        if st.session_state.decision in ['ALERTE', 'ACCORD']:
            with st.expander("📎 Uploader un document", expanded=False):
                uploaded_file = st.file_uploader(
                    "PDF, JPG, PNG — Max 10 MB",
                    type=['pdf', 'jpg', 'jpeg', 'png'],
                    key=f"upload_{len(st.session_state.docs_uploades)}"
                )
                if uploaded_file:
                    file_bytes = uploaded_file.read()
                    validation = ocr_engine.valider_fichier(file_bytes, uploaded_file.name)

                    if validation['valide']:
                        with st.spinner("Lecture du document en cours..."):
                            extraction = ocr_engine.extraire_texte(file_bytes, uploaded_file.name)
                            resume     = ocr_engine.resume_document(extraction)

                        st.success(f"✅ {resume}")
                        st.session_state.docs_uploades.append(uploaded_file.name)

                        # Message automatique dans le chat
                        langue = st.session_state.langue
                        msg_upload = {
                            'fr':      f"📎 J'ai uploadé : **{uploaded_file.name}**",
                            'darija':  f"📎 Uploadit : **{uploaded_file.name}**",
                            'ar':      f"📎 تم رفع : **{uploaded_file.name}**",
                            'en':      f"📎 Uploaded: **{uploaded_file.name}**",
                        }.get(langue, f"📎 Document : **{uploaded_file.name}**")

                        st.session_state.messages.append({
                            'role': 'user', 'content': msg_upload,
                            'time': datetime.now().strftime('%H:%M'),
                        })

                        # Réponse conseiller automatique sur réception
                        doc_recue_msg = {
                            'fr': f"Merci ! J'ai bien reçu **{uploaded_file.name}**. "
                                  f"Je l'examine et je vous reviens dans quelques instants.",
                            'darija': f"Shokran! Wsslt **{uploaded_file.name}**. "
                                      f"Kanshuf fih u ghanjawbek b-sra3a.",
                            'ar': f"شكراً! استلمت **{uploaded_file.name}**. سأفحصه وأعود إليك.",
                            'en': f"Thank you! I received **{uploaded_file.name}**. "
                                  f"I'll review it and get back to you shortly.",
                        }.get(langue, '')

                        st.session_state.messages.append({
                            'role': 'assistant', 'content': doc_recue_msg,
                            'time': datetime.now().strftime('%H:%M'),
                        })
                        st.rerun()
                    else:
                        st.error(f"❌ {validation['erreur']}")

        # ── Zone rappel téléphonique ─────────────────────────────
        if st.session_state.decision == 'ALERTE' and st.session_state.rappel_demande:
            with st.expander("📞 Planifier un rappel", expanded=True):
                tel = st.text_input("Votre numéro", placeholder="+212 6XX XXX XXX",
                                    value=st.session_state.num_telephone)
                if tel:
                    st.session_state.num_telephone = tel

                creneaux_data = router.proposer_rappel(conseiller)
                creneaux      = creneaux_data['creneaux']
                labels        = [c['label'] for c in creneaux]

                choix = st.radio("Choisissez un créneau :", labels, key="creneau_radio")
                if st.button("✅ Confirmer le rendez-vous"):
                    st.session_state.creneau_choisi = choix
                    confirmation = {
                        'fr': f"Parfait ! {nom} vous appellera le **{choix}** "
                              f"au **{tel}**. Vous recevrez un SMS de confirmation.",
                        'darija': f"Mzyan! {nom} ghayawdek nhar **{choix}** "
                                  f"f-**{tel}**. Ghayji SMS d-confirmation.",
                        'ar': f"ممتاز! سيتصل بك {nom} يوم **{choix}** على **{tel}**.",
                        'en': f"Great! {nom} will call you on **{choix}** at **{tel}**.",
                    }.get(st.session_state.langue, '')

                    st.session_state.messages.append({
                        'role': 'assistant', 'content': confirmation,
                        'time': datetime.now().strftime('%H:%M'),
                    })
                    st.session_state.rappel_demande = False
                    st.rerun()

        # ── Input message ────────────────────────────────────────
        st.markdown("---")
        user_input = st.chat_input(
            placeholder={
                'fr':     "Écrivez votre message... (FR / Darija / العربية / EN)",
                'darija': "Kteb message dyalek...",
                'ar':     "اكتب رسالتك هنا...",
                'en':     "Type your message...",
            }.get(st.session_state.langue, "Écrivez votre message...")
        )

        if user_input:
            # Détecter langue auto
            langue_detectee = detecter_langue(user_input)
            st.session_state.langue = langue_detectee

            # Ajouter message client
            st.session_state.messages.append({
                'role': 'user', 'content': user_input,
                'time': datetime.now().strftime('%H:%M'),
            })

            # Détecter demande de rappel
            rappel_markers = ['rappel', 'appeler', 'téléphone', 'callback',
                               'awdni', '3awdni', 'numero', 'numéro', 'contactez']
            if any(m in user_input.lower() for m in rappel_markers):
                st.session_state.rappel_demande = True

            # Contexte RAG
            contexte_rag = rag_engine.rechercher(user_input)

            # Historique pour l'API
            historique = [
                {'role': m['role'], 'content': m['content']}
                for m in st.session_state.messages[:-1]
                if m['role'] in ('user', 'assistant')
            ]

            # Appel Claude API avec fallback
            with st.spinner(""):
                if claude_client and claude_client.disponible:
                    result = claude_client.repondre(
                        message_client=user_input,
                        historique=historique,
                        system_prompt=st.session_state.system_prompt,
                        contexte_rag=contexte_rag,
                    )
                    reponse = result['reponse']
                    source  = result['source']
                else:
                    from core.claude_api import fallback_local
                    reponse = fallback_local(user_input, st.session_state.vars_critiques)
                    source  = 'fallback_local'

            st.session_state.messages.append({
                'role':    'assistant',
                'content': reponse,
                'time':    datetime.now().strftime('%H:%M'),
                'source':  source,
            })
            st.rerun()
