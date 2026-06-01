"""pages_c/dashboard.py — Tableau de bord conseiller"""
import streamlit as st
from core.shared_store import charger_dossiers

try:
    import plotly.graph_objects as go
    import plotly.express as px
    PLOTLY_OK = True
except ImportError:
    PLOTLY_OK = False


def _badge_decision(dec: str) -> str:
    classes = {
        "ACCORD": "badge-accord", "ALERTE": "badge-alerte",
        "REFUSE": "badge-refuse",
    }
    return f'<span class="{classes.get(dec, "badge-attente")}">{dec}</span>'


# ══════════════════════════════════════════════════════════════════════
#  ONGLET BI — ANALYSE PORTEFEUILLE
# ══════════════════════════════════════════════════════════════════════
def _tab_bi(dossiers: list):
    if not PLOTLY_OK:
        st.info("Plotly non disponible.")
        return
    if not dossiers:
        st.info("Aucun dossier.")
        return

    # ── Ligne 1 : 3 graphes côte à côte ──────────────────────────────
    c1, c2, c3 = st.columns(3)

    # 1. Répartition décisions IA
    with c1:
        from collections import Counter
        comptage = Counter(d.get("decision", "?") for d in dossiers)
        labels   = list(comptage.keys())
        values   = list(comptage.values())
        colors   = []
        for l in labels:
            if l == "ACCORD":        colors.append("#22C55E")
            elif l == "REFUSE":      colors.append("#EF4444")
            elif l == "REFUSE_ELIG": colors.append("#F97316")
            elif l == "ALERTE":      colors.append("#F59E0B")
            else:                    colors.append("#94A3B8")

        fig1 = go.Figure(go.Pie(
            labels=labels, values=values,
            marker_colors=colors,
            hole=0.5,
            textinfo="label+percent",
            hovertemplate="%{label}<br>%{value} dossiers<extra></extra>",
        ))
        fig1.update_layout(
            title="Répartition décisions IA",
            height=280, margin=dict(t=40, b=10, l=10, r=10),
            showlegend=False,
            paper_bgcolor="white", plot_bgcolor="white",
            font=dict(size=12),
        )
        st.plotly_chart(fig1, use_container_width=True)

    # 2. Répartition par type de crédit
    with c2:
        from collections import Counter
        types = Counter(d.get("type_credit", "?") for d in dossiers)
        fig2 = go.Figure(go.Bar(
            x=list(types.keys()),
            y=list(types.values()),
            marker_color=["#3B82F6", "#8B5CF6", "#EC4899"],
            text=list(types.values()),
            textposition="outside",
        ))
        fig2.update_layout(
            title="Dossiers par type de crédit",
            height=280, margin=dict(t=40, b=30, l=10, r=10),
            paper_bgcolor="white", plot_bgcolor="white",
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="#F0F0F0"),
            font=dict(size=12),
        )
        st.plotly_chart(fig2, use_container_width=True)

    # 3. Distribution probabilité de défaut ML
    with c3:
        probas = [d.get("proba_ml", 0) * 100
                  for d in dossiers if d.get("proba_ml", 0) > 0]
        if probas:
            fig3 = go.Figure(go.Histogram(
                x=probas, nbinsx=10,
                marker_color="#6366F1",
                opacity=0.8,
            ))
            fig3.add_vline(x=56, line_dash="dash",
                           line_color="#EF4444",
                           annotation_text="Seuil 56%",
                           annotation_position="top right")
            fig3.update_layout(
                title="Distribution probabilité défaut",
                xaxis_title="Probabilité défaut (%)",
                yaxis_title="Nb dossiers",
                height=280, margin=dict(t=40, b=40, l=10, r=10),
                paper_bgcolor="white", plot_bgcolor="white",
                xaxis=dict(gridcolor="#F0F0F0"),
                yaxis=dict(gridcolor="#F0F0F0"),
                font=dict(size=12),
            )
            st.plotly_chart(fig3, use_container_width=True)
        else:
            st.info("Pas assez de données ML pour ce graphe.")

    st.markdown("---")

    # ── Ligne 2 : 2 graphes ───────────────────────────────────────────
    c4, c5 = st.columns(2)

    # 4. Taux endettement moyen par type crédit
    with c4:
        from collections import defaultdict
        ted_by_type = defaultdict(list)
        for d in dossiers:
            t   = d.get("type_credit", "?")
            ted = d.get("ted", 0)
            if ted and ted < 5:  # filtre valeurs aberrantes
                ted_by_type[t].append(ted * 100)

        types_list = list(ted_by_type.keys())
        moy_list   = [sum(v)/len(v) for v in ted_by_type.values()]

        fig4 = go.Figure(go.Bar(
            x=types_list, y=moy_list,
            marker_color=["#0EA5E9", "#A855F7"],
            text=[f"{v:.1f}%" for v in moy_list],
            textposition="outside",
        ))
        fig4.add_hline(y=40, line_dash="dash",
                       line_color="#EF4444",
                       annotation_text="Limite BAM 40%",
                       annotation_position="top right")
        fig4.update_layout(
            title="Taux d'endettement moyen par type",
            yaxis_title="TED moyen (%)",
            height=300, margin=dict(t=40, b=30, l=10, r=10),
            paper_bgcolor="white", plot_bgcolor="white",
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="#F0F0F0"),
            font=dict(size=12),
        )
        st.plotly_chart(fig4, use_container_width=True)

    # 5. Taux de traitement (traité vs non traité)
    with c5:
        n_traite    = sum(1 for d in dossiers if d.get("traite", False))
        n_non_traite = len(dossiers) - n_traite

        # Concordance IA / conseiller
        overrides = 0
        mapping   = {"ACCORD": "VALIDE", "REFUSE": "REFUSE", "ALERTE": "EN_ATTENTE"}
        for d in dossiers:
            dec_ia  = mapping.get(d.get("decision", ""), "")
            dec_c   = d.get("decision_conseiller", "")
            if dec_ia and dec_c and dec_ia != dec_c:
                overrides += 1

        fig5 = go.Figure()
        fig5.add_trace(go.Bar(
            name="Traités", x=["Statut dossiers"],
            y=[n_traite], marker_color="#22C55E",
            text=[n_traite], textposition="inside",
        ))
        fig5.add_trace(go.Bar(
            name="Non traités", x=["Statut dossiers"],
            y=[n_non_traite], marker_color="#94A3B8",
            text=[n_non_traite], textposition="inside",
        ))
        fig5.update_layout(
            title=f"Traitement — {overrides} override(s) IA",
            barmode="stack", height=300,
            margin=dict(t=40, b=30, l=10, r=10),
            paper_bgcolor="white", plot_bgcolor="white",
            legend=dict(orientation="h", y=-0.15),
            font=dict(size=12),
        )
        st.plotly_chart(fig5, use_container_width=True)

    # ── Encart résumé texte ───────────────────────────────────────────
    n_accord_bi  = sum(1 for d in dossiers if d.get("decision") == "ACCORD")
    taux_accord  = n_accord_bi / len(dossiers) * 100 if dossiers else 0
    taux_traite  = n_traite / len(dossiers) * 100 if dossiers else 0
    
    st.markdown(f"""
<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;
            padding:16px 20px;margin-top:8px;font-size:13px;color:#1E2A3A;">
  📌 <b>Résumé portefeuille</b> &nbsp;·&nbsp;
  Taux d'accord : <b>{taux_accord:.1f}%</b> &nbsp;·&nbsp;
  Taux de traitement : <b>{taux_traite:.1f}%</b> &nbsp;·&nbsp;
  Overrides IA : <b>{overrides}</b>
</div>
""", unsafe_allow_html=True)
   


# ══════════════════════════════════════════════════════════════════════
#  PAGE DASHBOARD
# ══════════════════════════════════════════════════════════════════════
def page_dashboard():
    dossiers = charger_dossiers() or []

    # ── Compteurs ─────────────────────────────────────────────────────
    n_total   = len(dossiers)
    n_attente = sum(1 for d in dossiers if not d.get("traite", False))
    n_accord  = sum(1 for d in dossiers if d.get("decision") == "ACCORD")
    n_alerte  = sum(1 for d in dossiers if d.get("decision") == "ALERTE")
    n_refuse  = sum(1 for d in dossiers if d.get("decision") == "REFUSE")
    n_escalade = sum(1 for d in dossiers if d.get("escalade", False))

    est_superviseur = (
        st.session_state.get("conseiller_role", "") == "superviseur"
    )



    # ── Header ────────────────────────────────────────────────────────
    nom = st.session_state.get("conseiller_nom", "Conseiller")
    st.markdown(f"""
<div style="background:#1E2A3A;padding:14px 32px;display:flex;
            align-items:center;justify-content:space-between;margin-bottom:0;">
  <div style="color:#C49A2C;font-size:16px;font-weight:500;">
    🏦 AL BARID BANK · Espace Conseiller
  </div>
  <div style="color:#B0BEC5;font-size:13px;display:flex;align-items:center;gap:12px;">
    {"<span style='background:#C49A2C;color:#fff;border-radius:12px;padding:2px 10px;font-size:11px;font-weight:700;'>🔔 " + str(n_attente) + " non traité(s)</span>" if n_attente else ""}
    👤 {nom}
  </div>
</div>
""", unsafe_allow_html=True)

    st.markdown("<div style='padding:24px 32px 0;'>", unsafe_allow_html=True)

    # ── KPIs ──────────────────────────────────────────────────────────
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    
    kpis = [     
        (c1, n_total,    "Total dossiers", "#1E2A3A"),
        (c2, n_attente,  "⏳ Non traités", "#7C3AED"),
        (c3, n_accord,   "✅ Accord",      "#0A7540"),
        (c4, n_alerte,   "⚠️ Alerte",      "#B45309"),
        (c5, n_refuse,   "❌ Refus",       "#991B1B"),
        (c6, n_escalade, "🔺 Escaladés",   "#F59E0B"),
    ]
    for col, val, lbl, color in kpis:
        with col:
            st.markdown(f"""
<div class="c-metric">
  <div class="c-metric-val" style="color:{color};">{val}</div>
  <div class="c-metric-lbl">{lbl}</div>
</div>""", unsafe_allow_html=True)

    st.markdown("<div style='height:20px;'></div>", unsafe_allow_html=True)

    # ── Onglets ───────────────────────────────────────────────────────
    tab_liste, tab_bi = st.tabs(["📋 Liste des dossiers", "📊 Analyse portefeuille"])

    with tab_bi:
        _tab_bi(dossiers)

    with tab_liste:

        # ── Filtres ───────────────────────────────────────────────────
        fc, fr, _ = st.columns([2, 2, 4])
        with fc:
            options_filtre = [
                "Tous",
                "ACCORD",
                "ALERTE",
                "REFUSE",
                "Non traités"
            ]

            if est_superviseur:
                options_filtre.append("🔺 Escaladés")

            filtre_dec = st.selectbox(
                "Décision",
                options_filtre,
                label_visibility="collapsed",
            )
        with fr:
            if st.button("🔄 Rafraîchir", use_container_width=False):
                st.rerun()

        _, col_deco = st.columns([8, 1])
        with col_deco:
            if st.button("🚪 Quitter", use_container_width=True):
                for k in ["conseiller_id","conseiller_nom","conseiller_role","dossier_ouvert"]:
                    st.session_state.pop(k, None)
                st.rerun()

        # ── Filtrage ──────────────────────────────────────────────────
        doss_filtres = dossiers

        if filtre_dec == "Non traités":
            doss_filtres = [
                d for d in dossiers
                if not d.get("traite", False)
            ]

        elif filtre_dec == "🔺 Escaladés":
            doss_filtres = [
                d for d in dossiers
                if d.get("escalade", False)
            ]

        elif filtre_dec in ("ACCORD", "ALERTE", "REFUSE"):
            doss_filtres = [
                d for d in dossiers
                if d.get("decision") == filtre_dec
            ]
        doss_filtres = sorted(
            doss_filtres,
            key=lambda d: d.get("timestamp", 0),
            reverse=True
        )    
        # ── Tableau ───────────────────────────────────────────────────
        if not doss_filtres:
            st.info("Aucun dossier pour ce filtre.")
            st.markdown("</div>", unsafe_allow_html=True)
            return

        h = st.columns([2.5, 1.2, 1.2, 1.2, 1.2, 1.0, 1.0, 1.5])
        headers = ["ID Dossier","Date","Décision IA","Note ABB","ML%","TED","Délai",""]
        for col, hdr in zip(h, headers):
            with col:
                st.markdown(
                    f"<div style='font-size:11px;font-weight:500;color:#7A8899;"
                    f"padding:6px 0;'>{hdr}</div>",
                    unsafe_allow_html=True)
        st.markdown("<hr style='border-color:#EEF1F4;margin:0 0 4px;'/>",
                    unsafe_allow_html=True)

        for d in doss_filtres:
            dec    = d.get("decision", "?")
            traite = d.get("traite", False)
            proba  = d.get("proba_ml", 0)

            couleurs = {"ACCORD":"#0A7540","ALERTE":"#B45309","REFUSE":"#991B1B"}
            bg_dec   = {"ACCORD":"#E6F9F0","ALERTE":"#FFF8E1","REFUSE":"#FEE2E2"}

            cols = st.columns([2.5, 1.2, 1.2, 1.2, 1.2, 1.0, 1.0, 1.5])
            with cols[0]:
                st.markdown(
                    f"<div style='font-size:13px;font-family:monospace;"
                    f"padding:8px 0;'>{d.get('id','?')[:22]}</div>",
                    unsafe_allow_html=True)
            with cols[1]:
                st.markdown(
                    f"<div style='font-size:12px;color:#7A8899;"
                    f"padding:8px 0;'>{d.get('date','')}</div>",
                    unsafe_allow_html=True)
            with cols[2]:
                st.markdown(f"""<div style='padding:8px 0;'>
<span style='background:{bg_dec.get(dec,"#EEF2FF")};
color:{couleurs.get(dec,"#3730A3")};border-radius:10px;
padding:2px 10px;font-size:12px;font-weight:500;'>{dec}</span>
</div>""", unsafe_allow_html=True)
            with cols[3]:
                st.markdown(
                    f"<div style='font-size:13px;font-weight:600;color:#C49A2C;"
                    f"padding:8px 0;'>{d.get('note_abb','')}</div>",
                    unsafe_allow_html=True)
            with cols[4]:
                st.markdown(
                    f"<div style='font-size:13px;padding:8px 0;'>"
                    f"{proba*100:.1f}%</div>",
                    unsafe_allow_html=True)
            with cols[5]:
                ted = d.get("ted", 0)
                couleur_ted = "#991B1B" if ted > 0.40 else "#0A7540"
                st.markdown(
                    f"<div style='font-size:13px;color:{couleur_ted};"
                    f"padding:8px 0;'>{ted*100:.1f}%</div>",
                    unsafe_allow_html=True)
           
            with cols[6]:
                if traite:
                    st.markdown("<div style='padding:8px 0;'>✅</div>",
                                unsafe_allow_html=True)
                else:
                # Calcul ancienneté
                    try:
                        from datetime import datetime
                        ts  = d.get("timestamp", "")
                        dt  = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
                        diff = datetime.now() - dt
                        h   = int(diff.total_seconds() // 3600)
                        if h < 1:
                            sla_txt   = "< 1h"
                            sla_color = "#0A7540"
                        elif h < 24:
                            sla_txt   = f"{h}h"
                            sla_color = "#B45309"
                        elif h < 48:
                            jours  = h // 24
                            heures = h % 24
                            sla_txt   = f"{jours}j {heures}h"
                            sla_color = "#EF4444"
                        else:
                            jours  = h // 24
                            heures = h % 24
                            sla_txt   = f"🔴 {jours}j {heures}h"
                            sla_color = "#991B1B"
                    except Exception:
                        sla_txt   = "⏳"
                        sla_color = "#7A8899"
                    st.markdown(
                        f"<div style='padding:8px 0;font-size:12px;"
                        f"font-weight:600;color:{sla_color};'>{sla_txt}</div>",
                        unsafe_allow_html=True)
            
            with cols[7]:
                if st.button("Ouvrir →", key=f"open_{d.get('id','')}",
                             use_container_width=True):
                    st.session_state.dossier_ouvert = d
                    st.session_state.page_c = "dossier"
                    st.rerun()

            st.markdown("<hr style='border-color:#EEF1F4;margin:0;'/>",
                        unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)