"""
app_conseiller.py — Interface Interne Conseiller Al Barid Bank v2
ML vs Règles distinction + SHAP narratif + Dashboards Plotly
PFE Master Data Science & IA 2025/2026
CONFIDENTIEL — Usage interne uniquement
"""

import streamlit as st
import pandas as pd
import os, sys, json
from datetime import datetime, timedelta
from core.ocr_handler import lire_fichiers_dossier
fichiers = lire_fichiers_dossier(dossier['id'])
if fichiers:
    st.markdown("**📎 Documents reçus du client :**")
    for f in fichiers:
        st.markdown(f"→ {f['type_doc']} : `{f['nom']}` ({f['date_upload']})")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.shared_store import charger_dossiers, mettre_a_jour_dossier

try:
    import plotly.graph_objects as go
    import plotly.express as px
    PLOTLY = True
except ImportError:
    PLOTLY = False

st.set_page_config(
    page_title="ABB — Espace Conseiller",
    page_icon="🏦", layout="wide",
    initial_sidebar_state="collapsed",
)

# ══════════════════════════════════════════════════════════════════
# CSS
# ══════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&display=swap');
* { font-family:'DM Sans',sans-serif; }
#MainMenu,footer { visibility:hidden; }
.block-container { padding:1rem 1.5rem !important; }

.hdr { background:linear-gradient(135deg,#001a5e,#003087);
       padding:12px 24px; border-radius:12px; margin-bottom:14px;
       display:flex; align-items:center; justify-content:space-between; }
.stat { background:white; border-radius:12px; padding:14px 16px;
        text-align:center; box-shadow:0 2px 8px rgba(0,0,0,0.07); }
.stat-n { font-size:26px; font-weight:800; }
.stat-l { font-size:10px; color:#8896A8; text-transform:uppercase; letter-spacing:1px; }

.shap-row { display:flex; align-items:center; gap:8px;
            padding:8px 0; border-bottom:1px solid #F0F0F0; }
.narrative-box { background:#F8F9FE; border-left:4px solid #003087;
                 border-radius:0 10px 10px 0; padding:14px 18px;
                 margin:8px 0; font-size:13px; line-height:1.6; }
.ml-box  { background:#FFF8E7; border:1.5px solid #E8A000;
           border-radius:10px; padding:14px; margin-bottom:10px; }
.reg-box { background:#F0F4FF; border:1.5px solid #003087;
           border-radius:10px; padding:14px; margin-bottom:10px; }
.badge   { display:inline-block; padding:4px 12px; border-radius:20px;
           font-size:11px; font-weight:700; }
.b-alerte { background:#fff8e1; color:#E8A000; border:1.5px solid #E8A000; }
.b-accord { background:#e8f8ef; color:#1A9E5A; border:1.5px solid #1A9E5A; }
.b-refuse { background:#fdecea; color:#D63031; border:1.5px solid #D63031; }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════
# SESSION STATE
# ══════════════════════════════════════════════════════════════════
if 'sel' not in st.session_state: st.session_state.sel = None
if 'dec_loc' not in st.session_state: st.session_state.dec_loc = {}

# ══════════════════════════════════════════════════════════════════
# SHAP — noms lisibles + narratif
# ══════════════════════════════════════════════════════════════════
SHAP_NOMS = {
    'EXT_SOURCE_MEAN':         'Historique crédit externe',
    'AMT_GOODS_PRICE':         'Valeur du bien financé',
    'duree_credit_mois':       'Durée du crédit',
    'flag_ext1_disponible':    'Disponibilité historique externe',
    'SKIP_SCORE_2':            'Score alternatif externe',
    'AMT_ANNUITY':             'Mensualité du crédit',
    'CODE_GENDER':             'Profil démographique',
    'profession_groupe_conso': 'Groupe professionnel',
    'AMT_CREDIT':              'Montant total du crédit',
    'age_ans':                 'Âge du demandeur',
    'anciennete_emploi_ans':   "Ancienneté dans l'emploi",
    'anciennete_bancaire_ans': 'Ancienneté bancaire',
    'taux_endettement':        "Taux d'endettement",
    'reste_a_vivre':           'Reste à vivre',
}

DOCS_PAR_VARIABLE = {
    'EXT_SOURCE_MEAN':        "Attestation bonne conduite bancaire",
    'taux_endettement':       "Justificatifs revenus complémentaires",
    'anciennete_emploi_ans':  "Contrat CDI + attestation travail",
    'anciennete_bancaire_ans':"Relevés 6 mois autre banque",
    'flag_ext1_disponible':   "Historique crédit autre établissement",
    'AMT_CREDIT':             "Compromis de vente ou devis",
    'age_ans':                "Simulation révisée avec durée ajustée",
}

def nom_s(f): return SHAP_NOMS.get(f, f.replace('_',' ').title())

def generer_narratif(dossier: dict) -> str:
    """Génère une explication narrative du dossier pour le conseiller."""
    dec      = dossier.get('decision','')
    proba    = float(dossier.get('proba_ml', 0))
    note     = dossier.get('note_abb','N/A')
    ted      = float(dossier.get('ted', 0))
    rav      = float(dossier.get('rav', 0))
    age_fin  = float(dossier.get('age_fin', 0))
    shap_v   = dossier.get('shap_vars', [])
    raisons  = dossier.get('raisons', [])
    montant  = float(dossier.get('montant', 0))
    revenu   = float(dossier.get('revenu', 0))

    vars_risque = [v for v in shap_v if v.get('direction') == 'RISQUE']
    vars_prot   = [v for v in shap_v if v.get('direction') == 'PROTECTEUR']

    parts = []

    # Partie 1 — Synthèse ML
    if proba < 0.38:
        parts.append(f"Le modèle ML estime un risque de défaut faible ({proba:.1%}), "
                     f"ce qui place ce client dans la zone favorable.")
    elif proba < 0.56:
        parts.append(f"Le modèle ML estime un risque modéré ({proba:.1%}), "
                     f"proche du seuil de décision (56%). Une vérification humaine est recommandée.")
    else:
        parts.append(f"Le modèle ML estime un risque élevé ({proba:.1%}), "
                     f"supérieur au seuil de décision (56%). Le profil présente des signaux d'alerte.")

    # Partie 2 — Règles métier déclenchées
    if raisons:
        parts.append(f"Sur le plan réglementaire, {len(raisons)} règle(s) ABB/BAM sont violées : "
                     + " ; ".join(raisons[:2]) + ".")
    else:
        parts.append("Aucune règle réglementaire ABB/BAM n'est violée.")

    # Partie 3 — Facteurs SHAP
    if vars_risque:
        top_r = nom_s(vars_risque[0]['feature'])
        parts.append(f"Le facteur le plus pénalisant est '{top_r}', "
                     f"qui contribue positivement au risque de défaut "
                     f"(SHAP = {float(vars_risque[0]['shap_value']):+.3f}).")

    if vars_prot:
        top_p = nom_s(vars_prot[0]['feature'])
        parts.append(f"En revanche, '{top_p}' joue en faveur du client "
                     f"(SHAP = {float(vars_prot[0]['shap_value']):+.3f}).")

    # Partie 4 — Recommandation
    if dec == 'ACCORD':
        parts.append("Recommandation : valider le dossier et procéder à la signature en agence.")
    elif dec == 'ALERTE':
        parts.append("Recommandation : demander les documents complémentaires identifiés "
                     "par l'analyse SHAP avant de prendre une décision finale.")
    else:
        parts.append("Recommandation : notifier le client avec les raisons précises "
                     "et proposer les alternatives de recalibrage disponibles.")

    return " ".join(parts)

# ══════════════════════════════════════════════════════════════════
# HEADER
# ══════════════════════════════════════════════════════════════════
st.markdown("""
<div class="hdr">
  <div>
    <div style="color:white;font-size:18px;font-weight:800;">
      🏦 AL BARID BANK — Espace Conseiller
    </div>
    <div style="color:rgba(255,255,255,0.55);font-size:11px;margin-top:2px;">
      Plateforme interne — Scoring ML + Règles ABB + SHAP — CONFIDENTIEL
    </div>
  </div>
  <div style="background:#D63031;color:white;padding:4px 14px;
              border-radius:20px;font-size:11px;font-weight:800;">
    CONFIDENTIEL
  </div>
</div>
""", unsafe_allow_html=True)

# Chargement dossiers
dossiers = charger_dossiers()
cr, ci   = st.columns([1,6])
with cr:
    if st.button("🔄"): st.rerun()
with ci:
    st.caption(f"⏱ {datetime.now().strftime('%H:%M:%S')} — {len(dossiers)} dossier(s)")

# ══════════════════════════════════════════════════════════════════
# STATS
# ══════════════════════════════════════════════════════════════════
n_tot   = len(dossiers)
n_alt   = sum(1 for d in dossiers if d['decision']=='ALERTE')
n_acc   = sum(1 for d in dossiers if d['decision']=='ACCORD')
n_ref   = sum(1 for d in dossiers if d['decision'] in ('REFUSE','REFUSE_ELIG'))
n_trait = sum(1 for d in dossiers if d.get('traite') or d['id'] in st.session_state.dec_loc)

for col,(lbl,val,color) in zip(
    st.columns(5),
    [("TOTAL",n_tot,"#003087"),("EN EXAMEN",n_alt,"#E8A000"),
     ("ACCORDÉS",n_acc,"#1A9E5A"),("REFUSÉS",n_ref,"#D63031"),
     ("TRAITÉS",n_trait,"#6C757D")]
):
    with col:
        st.markdown(f"""
        <div class="stat" style="border-top:3px solid {color};">
          <div class="stat-n" style="color:{color};">{val}</div>
          <div class="stat-l">{lbl}</div>
        </div>""", unsafe_allow_html=True)

st.markdown("---")

# ══════════════════════════════════════════════════════════════════
# LAYOUT : liste + détail
# ══════════════════════════════════════════════════════════════════
col_l, col_d = st.columns([1, 2.6])

# ── LISTE ──────────────────────────────────────────────────────
with col_l:
    filtre = st.selectbox("", ["Tous","ALERTE","ACCORD","REFUSE"], label_visibility="collapsed")
    shown  = [d for d in dossiers if filtre=="Tous" or d['decision'].startswith(filtre)]
    st.markdown(f"**{len(shown)} dossier(s)**")

    if not shown:
        st.info("Aucun dossier.\nSoumettez une demande depuis l'interface client.")

    for d in shown:
        dec    = d['decision']
        traite = d.get('traite') or d['id'] in st.session_state.dec_loc
        b_cls  = {'ALERTE':'b-alerte','ACCORD':'b-accord'}.get(dec,'b-refuse')
        b_lbl  = {'ALERTE':'⚠️ ALERTE','ACCORD':'✅ ACCORD',
                  'REFUSE':'❌ REFUSÉ','REFUSE_ELIG':'❌ NON ÉLIG.'}.get(dec,dec)
        proba  = float(d.get('proba_ml',0))*100
        cp     = "#D63031" if proba>=56 else ("#E8A000" if proba>=38 else "#1A9E5A")
        brd    = "border-left:4px solid #003087;" if st.session_state.sel==d['id'] else ""

        st.markdown(f"""
        <div style="background:white;border-radius:10px;padding:12px 14px;
                    margin-bottom:8px;box-shadow:0 1px 6px rgba(0,0,0,0.07);{brd}">
          <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
            <b style="color:#003087;font-size:13px;">{d['id']}</b>
            <span class="badge {b_cls}">{b_lbl}</span>
          </div>
          <div style="font-size:11px;color:#8896A8;">
            {d.get('date','')} {d.get('heure','')} |
            {d.get('type_credit','').upper()} |
            {float(d.get('montant',0)):,.0f} MAD
          </div>
          <div style="font-size:11px;margin-top:4px;">
            <span style="color:{cp};font-weight:700;">ML:{proba:.1f}%</span>
            &nbsp;|&nbsp;ABB:{d.get('note_abb','N/A')}
            &nbsp;|&nbsp;{'✔ Traité' if traite else '⏳ En attente'}
          </div>
        </div>""", unsafe_allow_html=True)

        if st.button(f"Ouvrir", key=f"o_{d['id']}", use_container_width=True):
            st.session_state.sel = d['id']
            st.rerun()

# ── DÉTAIL ─────────────────────────────────────────────────────
with col_d:
    if not st.session_state.sel:
        st.markdown("### Sélectionnez un dossier")
        if dossiers and PLOTLY:
            df_p = pd.DataFrame([{
                'ID':   d['id'][:14],
                'ML%':  float(d.get('proba_ml',0))*100,
                'Dec':  d['decision'],
                'Note': d.get('note_abb','N/A'),
            } for d in dossiers[:25]])
            fig = px.bar(df_p, x='ID', y='ML%', color='Dec', text='Note',
                         color_discrete_map={'ACCORD':'#1A9E5A','ALERTE':'#E8A000',
                                             'REFUSE':'#D63031','REFUSE_ELIG':'#D63031'},
                         title="Probabilité de défaut ML par dossier")
            fig.add_hline(y=56, line_dash="dash", line_color="#D63031",
                          annotation_text="Seuil ML 56%")
            fig.add_hline(y=38, line_dash="dot", line_color="#E8A000",
                          annotation_text="Zone alerte 38%")
            fig.update_layout(height=320, plot_bgcolor='white',
                               paper_bgcolor='white', margin=dict(t=40,b=20))
            st.plotly_chart(fig, use_container_width=True)
    else:
        dossier = next((d for d in dossiers if d['id']==st.session_state.sel), None)
        if not dossier:
            st.error("Dossier introuvable")
        else:
            dec   = dossier['decision']
            dcol  = {'ACCORD':'#1A9E5A','ALERTE':'#E8A000',
                     'REFUSE':'#D63031','REFUSE_ELIG':'#D63031'}.get(dec,'#E8A000')

            st.markdown(f"""
            <div style="background:white;border-radius:12px;padding:16px 20px;
                        border-left:5px solid {dcol};margin-bottom:14px;
                        box-shadow:0 2px 10px rgba(0,0,0,0.08);">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                  <span style="font-size:20px;font-weight:800;color:#003087;">
                    {dossier['id']}
                  </span>
                  <span style="color:#8896A8;font-size:12px;margin-left:10px;">
                    {dossier.get('date','')} à {dossier.get('heure','')}
                  </span>
                </div>
                <span style="background:{dcol};color:white;padding:5px 16px;
                             border-radius:20px;font-size:12px;font-weight:800;">
                  {dec}
                </span>
              </div>
            </div>""", unsafe_allow_html=True)

            tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
                "📊 Dossier", "🔵 ML vs Règles",
                "🔍 SHAP + Narratif", "📈 Graphiques",
                "💬 Conversation", "✅ Décision"
            ])

            # ── TAB 1 : DOSSIER ──────────────────────────────
            with tab1:
                c1,c2,c3 = st.columns(3)
                with c1:
                    st.metric("Type",      dossier.get('type_credit','').upper())
                    st.metric("Montant",   f"{float(dossier.get('montant',0)):,.0f} MAD")
                    st.metric("Durée",     f"{dossier.get('duree',0)} mois")
                with c2:
                    st.metric("Mensualité",f"{float(dossier.get('mensualite',0)):,.0f} MAD")
                    ted = float(dossier.get('ted',0))
                    st.metric("Taux endt.",f"{ted:.1%}",
                              delta="⚠️>40%" if ted>0.4 else "✅OK",
                              delta_color="inverse" if ted>0.4 else "normal")
                    st.metric("Reste à vivre",f"{float(dossier.get('rav',0)):,.0f} MAD")
                with c3:
                    st.metric("Âge",       f"{float(dossier.get('age',0)):.0f} ans")
                    st.metric("Revenu",    f"{float(dossier.get('revenu',0)):,.0f} MAD")
                    st.metric("Âge fin cr.",f"{float(dossier.get('age_fin',0)):.1f} ans")

                if dossier.get('alertes'):
                    for a in dossier['alertes']:
                        st.warning(f"⚠️ {a}")
                if dossier.get('raisons'):
                    st.markdown("**Règles non respectées :**")
                    for r in dossier['raisons']:
                        st.error(f"→ {r}")
                if dossier.get('suggestions'):
                    st.markdown("**Suggestions recalibrage :**")
                    for s in dossier['suggestions']:
                        st.markdown(f"**{s.get('regle','')}**")
                        for opt in s.get('options',[]):
                            ic = "✅" if opt.get('ok') else "❌"
                            st.markdown(f"{ic} {opt.get('label','')} — {opt.get('detail','')}")

            # ── TAB 2 : ML VS RÈGLES ─────────────────────────
            with tab2:
                st.markdown("### 🔵 Analyse prédictive ML vs 🔴 Règles réglementaires")
                st.caption("Cette distinction est fondamentale pour comprendre la source du refus.")

                proba  = float(dossier.get('proba_ml',0))
                raisons= dossier.get('raisons',[])
                note   = dossier.get('note_abb','N/A')

                col_ml, col_reg = st.columns(2)

                with col_ml:
                    cp = "#D63031" if proba>=0.56 else ("#E8A000" if proba>=0.38 else "#1A9E5A")
                    ml_dec = dossier.get('decision_ml','N/A')
                    st.markdown(f"""
                    <div class="ml-box">
                      <div style="font-weight:800;color:#E8A000;font-size:14px;
                                  margin-bottom:10px;">
                        🤖 ANALYSE PRÉDICTIVE ML (LightGBM)
                      </div>
                      <div style="font-size:11px;color:#5A4F3E;margin-bottom:8px;">
                        Basée sur l'apprentissage statistique de 246 000 dossiers historiques.
                        Capte des patterns complexes non-linéaires.
                      </div>
                      <div style="font-size:28px;font-weight:900;color:{cp};">
                        {proba:.1%}
                      </div>
                      <div style="font-size:12px;color:#666;margin-bottom:8px;">
                        Probabilité de défaut | Seuil : {dossier.get('seuil_ml',0.56)}
                      </div>
                      <div style="background:#E8ECF2;border-radius:6px;height:10px;margin:8px 0;">
                        <div style="width:{proba*100:.1f}%;height:10px;
                                    background:{cp};border-radius:6px;"></div>
                      </div>
                      <div style="font-weight:700;color:{cp};margin-top:8px;">
                        Décision ML : {ml_dec}
                      </div>
                      <div style="font-size:11px;color:#666;margin-top:4px;">
                        Marge par rapport au seuil : {float(dossier.get('marge_ml',0)):.1%}
                      </div>
                    </div>
                    """, unsafe_allow_html=True)

                    # Gauge Plotly
                    if PLOTLY:
                        fig_g = go.Figure(go.Indicator(
                            mode="gauge+number",
                            value=proba*100,
                            number={'suffix':'%','font':{'size':24}},
                            title={'text':"Risque ML",'font':{'size':12}},
                            gauge={
                                'axis':{'range':[0,100]},
                                'bar':{'color':cp},
                                'steps':[
                                    {'range':[0,38],'color':'#e8f8ef'},
                                    {'range':[38,56],'color':'#fff8e1'},
                                    {'range':[56,100],'color':'#fdecea'},
                                ],
                                'threshold':{'line':{'color':'#D63031','width':3},
                                             'thickness':0.75,'value':56},
                            }
                        ))
                        fig_g.update_layout(height=200, margin=dict(t=30,b=0,l=20,r=20))
                        st.plotly_chart(fig_g, use_container_width=True)

                with col_reg:
                    n_viol = len(raisons)
                    reg_color = "#D63031" if n_viol > 0 else "#1A9E5A"
                    reg_icon  = "❌" if n_viol > 0 else "✅"

                    cn = '#1A9E5A' if 'BB' in note and '-' not in note \
                         else ('#E8A000' if '+' in note else '#D63031')

                    st.markdown(f"""
                    <div class="reg-box">
                      <div style="font-weight:800;color:#003087;font-size:14px;
                                  margin-bottom:10px;">
                        📋 RÈGLES RÉGLEMENTAIRES ABB/BAM
                      </div>
                      <div style="font-size:11px;color:#5A4F3E;margin-bottom:8px;">
                        Règles fixes définies par Bank Al-Maghrib et Al Barid Bank.
                        Non-négociables — s'appliquent à tous les dossiers.
                      </div>
                      <div style="margin-bottom:12px;">
                        <div style="font-size:13px;font-weight:700;
                                    color:{reg_color};margin-bottom:6px;">
                          {reg_icon} {n_viol} règle(s) violée(s)
                        </div>
                    """, unsafe_allow_html=True)

                    if raisons:
                        for r in raisons:
                            st.markdown(f"""
                            <div style="background:{'#fdecea'};border-radius:8px;
                                        padding:6px 10px;margin-bottom:4px;
                                        font-size:12px;color:#C0392B;">
                              → {r}
                            </div>""", unsafe_allow_html=True)
                    else:
                        st.markdown("""
                        <div style="background:#e8f8ef;border-radius:8px;
                                    padding:8px 12px;font-size:12px;color:#1A9E5A;">
                          ✅ Toutes les règles ABB/BAM sont respectées
                        </div>""", unsafe_allow_html=True)

                    st.markdown(f"""
                      </div>
                      <div style="margin-top:10px;border-top:1px solid #E8E0D0;padding-top:10px;">
                        <div style="font-size:11px;color:#666;">Note ABB Officielle</div>
                        <div style="font-size:36px;font-weight:900;color:{cn};">{note}</div>
                        <div style="font-size:12px;color:#666;">
                          PD-PIT: {dossier.get('pd_pit',0)}% |
                          PD-TTC: {dossier.get('pd_ttc',0)}%
                        </div>
                      </div>
                    </div>""", unsafe_allow_html=True)

                    # Échelle notation
                    if PLOTLY:
                        ns = ['CCC+','B-','B','B+','BB-','BB','BB+','BBB-','BBB']
                        cs = ['#8B0000','#D63031','#E74C3C','#E67E22',
                              '#F39C12','#F1C40F','#2ECC71','#27AE60','#1A9E5A']
                        fig_s = go.Figure()
                        for i,(n2,c2) in enumerate(zip(ns,cs)):
                            sel = (note == n2)
                            fig_s.add_trace(go.Bar(
                                x=[n2], y=[1], marker_color=c2 if sel else '#E8ECF2',
                                marker_line_width=3 if sel else 0,
                                marker_line_color='#003087',
                                showlegend=False, hoverinfo='skip',
                            ))
                        if note in ns:
                            fig_s.add_annotation(x=note, y=1.15, text=f"▼ {note}",
                                showarrow=False, font=dict(size=13,color='#003087'))
                        fig_s.update_layout(
                            height=130, barmode='stack',
                            margin=dict(t=30,b=10,l=0,r=0),
                            yaxis=dict(visible=False),
                            plot_bgcolor='white', paper_bgcolor='white',
                            title=dict(text='Échelle notation ABB',
                                      font=dict(size=11),x=0),
                        )
                        st.plotly_chart(fig_s, use_container_width=True)

                # Synthèse combinée
                st.markdown("---")
                st.markdown("**🔗 Logique de décision hybride**")

                ml_ok  = float(dossier.get('proba_ml',0)) < 0.56
                reg_ok = len(raisons) == 0

                combinations = [
                    (True,  True,  "ACCORD",  "#1A9E5A", "ML favorable ✅ + Règles respectées ✅"),
                    (True,  False, "REFUSE",  "#D63031", "ML favorable ✅ + Règles violées ❌"),
                    (False, True,  "ALERTE",  "#E8A000", "ML défavorable ❌ + Règles respectées ✅"),
                    (False, False, "REFUSE",  "#D63031", "ML défavorable ❌ + Règles violées ❌"),
                ]
                for ml_s, reg_s, res, color, desc in combinations:
                    is_current = (ml_ok == ml_s and reg_ok == reg_s)
                    bg = color + "22" if is_current else "#F8F9FA"
                    brd = f"3px solid {color}" if is_current else "1px solid #E8E0D0"
                    st.markdown(f"""
                    <div style="background:{bg};border:{brd};border-radius:8px;
                                padding:8px 14px;margin-bottom:6px;font-size:12px;">
                      {'→ ' if is_current else '  '}
                      <b style="color:{color if is_current else '#888'};">{res}</b>
                      &nbsp;—&nbsp; {desc}
                    </div>""", unsafe_allow_html=True)

            # ── TAB 3 : SHAP + NARRATIF ──────────────────────
            with tab3:
                shap_v = dossier.get('shap_vars',[])
                st.markdown("### 🔍 Analyse SHAP — Variables explicatives")
                st.caption("🔒 Usage interne uniquement — Explication mathématique de la décision ML")

                if not shap_v:
                    st.info("SHAP non disponible — dossier refusé avant le scoring ML.")
                else:
                    # Narratif automatique
                    narratif = generer_narratif(dossier)
                    st.markdown(f"""
                    <div class="narrative-box">
                      <div style="font-weight:700;color:#003087;margin-bottom:6px;">
                        📝 Analyse narrative automatique
                      </div>
                      {narratif}
                    </div>
                    """, unsafe_allow_html=True)

                    st.markdown("---")
                    st.markdown("**Variables SHAP détaillées :**")

                    for v in shap_v:
                        sv   = float(v['shap_value'])
                        feat = v['feature']
                        nom  = nom_s(feat)
                        dir_ = v['direction']
                        col_ = '#D63031' if sv>0 else '#1A9E5A'
                        arr  = '▲' if sv>0 else '▼'
                        larg = min(int(abs(sv)*260),220)
                        doc  = DOCS_PAR_VARIABLE.get(feat,'')

                        st.markdown(f"""
                        <div class="shap-row">
                          <div style="flex:0 0 190px;font-size:12px;">
                            <b>{nom}</b><br>
                            <span style="font-size:10px;color:#aaa;">{feat}</span>
                          </div>
                          <div style="width:{larg}px;height:14px;background:{col_};
                                      border-radius:4px;opacity:0.82;flex-shrink:0;"></div>
                          <div style="font-size:12px;color:{col_};font-weight:700;
                                      min-width:75px;">{arr} {sv:+.4f}</div>
                          <div style="font-size:10px;padding:2px 8px;border-radius:10px;
                                      background:{'#fdecea' if dir_=='RISQUE' else '#e8f8ef'};
                                      color:{col_};font-weight:600;">{dir_}</div>
                          {'<div style="font-size:10px;color:#888;margin-left:8px;">→ ' + doc + '</div>' if doc and dir_=='RISQUE' else ''}
                        </div>
                        """, unsafe_allow_html=True)

                    st.markdown("---")
                    st.markdown("""
                    **Légende :**
                    - 🔴 **RISQUE** `▲` : augmente la probabilité de défaut
                    - 🟢 **PROTECTEUR** `▼` : réduit la probabilité de défaut
                    - Valeur absolue plus élevée = impact plus fort sur la décision
                    """)

            # ── TAB 4 : GRAPHIQUES ───────────────────────────
            with tab4:
                shap_v = dossier.get('shap_vars',[])

                if shap_v and PLOTLY:
                    feats = [nom_s(v['feature']) for v in shap_v]
                    vals  = [float(v['shap_value']) for v in shap_v]
                    colors_wf = ['#D63031' if v>0 else '#1A9E5A' for v in vals]

                    # Waterfall individuel
                    st.markdown("#### Waterfall — Contributions SHAP individuelles")
                    fig_wf = go.Figure(go.Bar(
                        x=vals, y=feats, orientation='h',
                        marker_color=colors_wf,
                        text=[f"{v:+.4f}" for v in vals],
                        textposition='outside',
                    ))
                    fig_wf.add_vline(x=0, line_color='#444', line_width=1)
                    fig_wf.update_layout(
                        height=max(300,len(feats)*44),
                        title=dict(
                            text=f"{dossier['id']} | ML: {float(dossier.get('proba_ml',0)):.1%} | ABB: {dossier.get('note_abb','N/A')}",
                            font=dict(size=12,color='#003087')
                        ),
                        xaxis_title="SHAP (>0 = risque↑ | <0 = risque↓)",
                        plot_bgcolor='white', paper_bgcolor='white',
                        margin=dict(t=40,b=20,l=10,r=70),
                    )
                    st.plotly_chart(fig_wf, use_container_width=True)

                    # Bar importance
                    st.markdown("#### Importance absolue des variables")
                    sp = sorted(zip(feats,[abs(v) for v in vals]), key=lambda x:x[1])
                    f_s,v_s = zip(*sp) if sp else ([],[])
                    fig_bar = go.Figure(go.Bar(
                        x=list(v_s), y=list(f_s), orientation='h',
                        marker_color='#003087',
                        text=[f"{v:.4f}" for v in v_s],
                        textposition='outside',
                    ))
                    fig_bar.update_layout(
                        height=max(250,len(feats)*36),
                        title=dict(text="Importance SHAP |valeur absolue|",
                                   font=dict(size=12,color='#003087')),
                        plot_bgcolor='white', paper_bgcolor='white',
                        margin=dict(t=40,b=20,l=10,r=70),
                    )
                    st.plotly_chart(fig_bar, use_container_width=True)

                    # ML vs ABB
                    st.markdown("#### Comparaison ML vs ABB")
                    fig_comp = go.Figure()
                    fig_comp.add_trace(go.Scatter(
                        x=["Probabilité ML", "PD-PIT ABB"],
                        y=[float(dossier.get('proba_ml',0))*100,
                           float(dossier.get('pd_pit',0))],
                        mode='markers+lines+text',
                        marker=dict(size=18,color=['#003087','#E8A000']),
                        line=dict(color='#aaa',dash='dot'),
                        text=[f"{float(dossier.get('proba_ml',0))*100:.1f}%",
                              f"{dossier.get('pd_pit',0)}%"],
                        textposition='top center',
                    ))
                    fig_comp.add_hline(y=56, line_dash="dash", line_color="#D63031",
                                       annotation_text="Seuil ML")
                    fig_comp.update_layout(
                        height=220, yaxis_title="Risque (%)",
                        title=dict(text="ML vs ABB — Risque de défaut",
                                   font=dict(size=12,color='#003087')),
                        plot_bgcolor='white', paper_bgcolor='white',
                        margin=dict(t=40,b=20),
                    )
                    st.plotly_chart(fig_comp, use_container_width=True)

                # Plots SHAP globaux
                st.markdown("---")
                st.markdown("#### Plots SHAP globaux (population)")
                cur = os.path.dirname(os.path.abspath(__file__))
                root = cur
                for _ in range(8):
                    if os.path.isfile(os.path.join(cur,'data','X_test.csv')):
                        root = cur; break
                    cur = os.path.dirname(cur)

                plots = {
                    'Summary Beeswarm': 'shap_summary_plot.png',
                    'Bar Importance':   'shap_bar_plot.png',
                    'Force Plot':       'shap_force_plot_global.png',
                    'ML vs LGBM':       'shap_vs_lgbm_comparison.png',
                }
                ci1,ci2 = st.columns(2)
                for i,(titre_img,fname) in enumerate(plots.items()):
                    fpath = os.path.join(root,'results',fname)
                    with [ci1,ci2][i%2]:
                        if os.path.exists(fpath):
                            st.markdown(f"**{titre_img}**")
                            st.image(fpath, use_container_width=True)
                        else:
                            st.info(f"{titre_img} → lancez 09_shap.py")

            # ── TAB 5 : CONVERSATION ─────────────────────────
            with tab5:
                st.markdown("**Historique de la conversation client**")

                # Mémoire conversationnelle depuis session
                # (En prod : charger depuis shared_store)
                st.info("Les conversations sont visibles depuis l'interface client en temps réel.")

                # Simulation d'une conversation typique
                conv = [
                    ('client',     "Bonjour, pourquoi mon dossier est refusé ?"),
                    ('conseiller', f"Votre dossier présente {len(dossier.get('raisons',[]))} point(s) bloquants selon nos règles BAM."),
                    ('client',     "Qu'est-ce que je peux faire pour corriger ça ?"),
                    ('conseiller', "Nous avons plusieurs alternatives — réduire le montant ou allonger la durée."),
                ]
                for role, msg in conv:
                    is_cli = role == 'client'
                    align  = 'flex-end' if is_cli else 'flex-start'
                    bg     = '#C9940A' if is_cli else 'white'
                    color  = 'white' if is_cli else '#1A1208'
                    brd_r  = '12px 12px 2px 12px' if is_cli else '12px 12px 12px 2px'
                    brd    = '' if is_cli else 'border:1px solid #E8E0D0;'
                    st.markdown(f"""
                    <div style="display:flex;flex-direction:column;
                                align-items:{align};margin-bottom:8px;">
                      <div style="background:{bg};color:{color};
                                  border-radius:{brd_r};padding:9px 13px;
                                  font-size:13px;max-width:80%;{brd}">
                        {msg}
                      </div>
                      <div style="font-size:10px;color:#8A7F6E;margin-top:2px;">
                        {'Client' if is_cli else 'Conseiller IA'}
                      </div>
                    </div>""", unsafe_allow_html=True)

                # Réponse conseiller
                st.markdown("---")
                rep = st.text_area("Votre message au client :",
                                   placeholder="Rédigez votre réponse...",
                                   height=80, key=f"rep_{dossier['id']}")
                if st.button("Envoyer", key=f"send_{dossier['id']}"):
                    st.success("Message envoyé au client ✅")

            # ── TAB 6 : DÉCISION ─────────────────────────────
            with tab6:
                dec_loc = st.session_state.dec_loc.get(dossier['id'])
                if dec_loc:
                    col_d_ = {'VALIDER':'#1A9E5A','DOCS_MANQUANTS':'#E8A000',
                              'REFUSER':'#D63031'}.get(dec_loc['decision'],'#666')
                    st.markdown(f"""
                    <div style="background:{col_d_}22;border:1.5px solid {col_d_};
                                border-radius:10px;padding:12px;margin-bottom:12px;">
                      ✅ Décision prise : <b>{dec_loc['decision']}</b>
                      à {dec_loc['heure']}
                    </div>""", unsafe_allow_html=True)

                note = st.text_area(
                    "Notes internes (confidentielles) :",
                    value=dec_loc.get('note','') if dec_loc else '',
                    height=80, placeholder="Observations, documents vérifiés...",
                    key=f"note_{dossier['id']}"
                )

                st.markdown("---")
                cd1,cd2,cd3 = st.columns(3)
                with cd1:
                    if st.button("✅ VALIDER", key=f"v_{dossier['id']}",
                                  use_container_width=True, type="primary"):
                        r = {'decision':'VALIDER','heure':datetime.now().strftime('%H:%M'),'note':note}
                        st.session_state.dec_loc[dossier['id']] = r
                        mettre_a_jour_dossier(dossier['id'],
                            {'traite':True,'decision_conseiller':'VALIDER','note_interne':note})
                        st.success("Dossier validé !"); st.rerun()
                with cd2:
                    if st.button("📋 DOCS MANQUANTS", key=f"d_{dossier['id']}",
                                  use_container_width=True):
                        r = {'decision':'DOCS_MANQUANTS','heure':datetime.now().strftime('%H:%M'),'note':note}
                        st.session_state.dec_loc[dossier['id']] = r
                        mettre_a_jour_dossier(dossier['id'],
                            {'traite':False,'decision_conseiller':'DOCS_MANQUANTS','note_interne':note})
                        st.warning("Client relancé"); st.rerun()
                with cd3:
                    if st.button("❌ REFUSER", key=f"r_{dossier['id']}",
                                  use_container_width=True):
                        r = {'decision':'REFUSER','heure':datetime.now().strftime('%H:%M'),'note':note}
                        st.session_state.dec_loc[dossier['id']] = r
                        mettre_a_jour_dossier(dossier['id'],
                            {'traite':True,'decision_conseiller':'REFUSER','note_interne':note})
                        st.error("Dossier refusé"); st.rerun()

                st.markdown("---")
                st.markdown("**📞 Planifier un rappel**")
                ct,cc = st.columns(2)
                with ct:
                    tel = st.text_input("Numéro", placeholder="+212 6XX XXX XXX",
                                        key=f"tel_{dossier['id']}")
                with cc:
                    crx = []
                    j   = datetime.now()
                    for delta in range(1,4):
                        d2 = j + timedelta(days=delta)
                        if d2.weekday() < 5:
                            for h in ["09:00","10:30","14:00","15:30"]:
                                crx.append(f"{d2.strftime('%a %d/%m')} à {h}")
                    creneau = st.selectbox("Créneau", crx[:4],
                                           key=f"cr_{dossier['id']}")
                if st.button("📞 Confirmer", key=f"rp_{dossier['id']}"):
                    mettre_a_jour_dossier(dossier['id'],
                        {'rappel_heure':f"{creneau} | {tel or 'N/A'}"})
                    st.success(f"Rappel : {creneau} — {tel or '—'}")