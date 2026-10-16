"""pages_c/dashboard.py — Tableau de bord conseiller (design sobre)"""
import streamlit as st
from datetime import datetime
from core.shared_store import charger_dossiers, lire_verrou, lire_tous_verrous
from ui_c.styles_c import icon

try:
    import plotly.graph_objects as go
    PLOTLY_OK = True
except ImportError:
    PLOTLY_OK = False


def _badge(dec: str) -> str:
    m = {
        "ACCORD":      f'<span class="badge-accord">{icon("check")}ACCORD</span>',
        "ALERTE":      f'<span class="badge-alerte">{icon("alert")}ALERTE</span>',
        "REFUSE":      f'<span class="badge-refuse">{icon("x")}REFUSE</span>',
        "REFUSE_ELIG": f'<span class="badge-refuse">{icon("x")}NON ÉLIGIBLE</span>',
    }
    return m.get(dec, f'<span class="badge-attente">{dec}</span>')


def _sla(ts: str, traite: bool) -> str:
    if traite:
        return f'<span style="color:#1A6B3C;">{icon("check")}Traité</span>'
    try:
        dt = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
        h  = int((datetime.now() - dt).total_seconds() // 3600)
        if h < 1:    return '<span style="color:#1A6B3C;font-weight:600;">&lt; 1h</span>'
        elif h < 24: return f'<span style="color:#B45309;font-weight:600;">{h}h</span>'
        else:
            j = h // 24
            return f'<span style="color:#C0392B;font-weight:700;">{j}j</span>'
    except Exception:
        return "—"


def _tab_bi(dossiers: list):
    if not PLOTLY_OK or not dossiers:
        st.info("Pas assez de données pour l'analyse.")
        return

    from collections import Counter, defaultdict

    c1, c2, c3 = st.columns(3)

    with c1:
        comptage = Counter(d.get("decision", "?") for d in dossiers)
        labels, values = list(comptage.keys()), list(comptage.values())
        cmap = {"ACCORD": "#1A6B3C", "ALERTE": "#B45309",
                "REFUSE": "#C0392B", "REFUSE_ELIG": "#7A2E1F"}
        colors = [cmap.get(l, "#9C8245") for l in labels]
        fig1 = go.Figure(go.Pie(
            labels=labels, values=values, marker_colors=colors,
            hole=0.55, textinfo="label+percent",
            textfont=dict(size=13, family="Inter"),
        ))
        fig1.update_layout(
            title=dict(text="Répartition des décisions", font=dict(size=14, family="Inter")),
            height=280, margin=dict(t=45, b=10, l=10, r=10),
            showlegend=False, paper_bgcolor="#FFFDF6",
        )
        st.plotly_chart(fig1, use_container_width=True)

    with c2:
        types = Counter(d.get("type_credit", "?") for d in dossiers)
        fig2 = go.Figure(go.Bar(
            x=list(types.keys()), y=list(types.values()),
            marker_color="#C9A020",
            text=list(types.values()), textposition="outside",
        ))
        fig2.update_layout(
            title=dict(text="Dossiers par type de crédit", font=dict(size=14, family="Inter")),
            height=280, margin=dict(t=45, b=30, l=10, r=10),
            paper_bgcolor="#FFFDF6", plot_bgcolor="#FFFDF6",
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="#EDE6D3"),
            font=dict(family="Inter", size=12),
        )
        st.plotly_chart(fig2, use_container_width=True)

    with c3:
        probas = [d.get("proba_ml", 0) * 100 for d in dossiers if d.get("proba_ml", 0) > 0]
        if probas:
            fig3 = go.Figure(go.Histogram(x=probas, nbinsx=10, marker_color="#E8C94A", opacity=0.85))
            fig3.add_vline(x=55, line_dash="dash", line_color="#C0392B",
                           annotation_text="Seuil 55%", annotation_font_color="#C0392B")
            fig3.update_layout(
                title=dict(text="Distribution probabilité défaut", font=dict(size=14, family="Inter")),
                height=280, margin=dict(t=45, b=40, l=10, r=10),
                paper_bgcolor="#FFFDF6", plot_bgcolor="#FFFDF6",
                xaxis=dict(title="PD (%)", gridcolor="#EDE6D3"),
                yaxis=dict(title="Dossiers", gridcolor="#EDE6D3"),
                font=dict(family="Inter", size=12),
            )
            st.plotly_chart(fig3, use_container_width=True)
        else:
            st.info("Pas assez de données ML.")

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    c4, c5 = st.columns(2)

    with c4:
        ted_by_type = defaultdict(list)
        for d in dossiers:
            t, ted = d.get("type_credit", "?"), d.get("ted", 0)
            if ted and ted < 5:
                ted_by_type[t].append(ted * 100)
        if ted_by_type:
            types_list = list(ted_by_type.keys())
            moy_list   = [sum(v) / len(v) for v in ted_by_type.values()]
            fig4 = go.Figure(go.Bar(
                x=types_list, y=moy_list, marker_color="#C9A020",
                text=[f"{v:.1f}%" for v in moy_list], textposition="outside",
            ))
            fig4.add_hline(y=40, line_dash="dash", line_color="#C0392B",
                           annotation_text="Limite BAM 40%")
            fig4.update_layout(
                title=dict(text="Taux d'endettement moyen", font=dict(size=14, family="Inter")),
                height=300, margin=dict(t=45, b=30, l=10, r=10),
                paper_bgcolor="#FFFDF6", plot_bgcolor="#FFFDF6",
                yaxis=dict(title="TED moyen (%)", gridcolor="#EDE6D3"),
                font=dict(family="Inter", size=12),
            )
            st.plotly_chart(fig4, use_container_width=True)

    with c5:
        n_traite = sum(1 for d in dossiers if d.get("traite", False))
        n_non    = len(dossiers) - n_traite
        overrides = 0
        mapping = {"ACCORD": "VALIDE", "REFUSE": "REFUSE", "ALERTE": "EN_ATTENTE"}
        for d in dossiers:
            dec_ia, dec_c = mapping.get(d.get("decision", ""), ""), d.get("decision_conseiller", "")
            if dec_ia and dec_c and dec_ia != dec_c:
                overrides += 1

        fig5 = go.Figure()
        fig5.add_trace(go.Bar(name="Traités", x=["Statut"], y=[n_traite],
                              marker_color="#1A6B3C", text=[n_traite], textposition="inside"))
        fig5.add_trace(go.Bar(name="Non traités", x=["Statut"], y=[n_non],
                              marker_color="#D8CBA0", text=[n_non], textposition="inside"))
        fig5.update_layout(
            title=dict(text=f"Traitement — {overrides} override(s) IA", font=dict(size=14, family="Inter")),
            barmode="stack", height=300, margin=dict(t=45, b=30, l=10, r=10),
            paper_bgcolor="#FFFDF6", plot_bgcolor="#FFFDF6",
            legend=dict(orientation="h", y=-0.15), font=dict(family="Inter", size=12),
        )
        st.plotly_chart(fig5, use_container_width=True)

    n_accord = sum(1 for d in dossiers if d.get("decision") == "ACCORD")
    taux_accord = n_accord / len(dossiers) * 100 if dossiers else 0
    taux_traite = n_traite / len(dossiers) * 100 if dossiers else 0

    st.markdown(f"""
<div class="c-section" style="margin-top:8px;padding:18px 24px;">
  <div style="display:flex;gap:36px;align-items:center;flex-wrap:wrap;font-size:14px;color:#7A5E0E;">
    <div><b style="color:#1A1200;">Résumé portefeuille</b></div>
    <div>Taux d'accord&nbsp;: <b style="color:#1A1200;">{taux_accord:.1f}%</b></div>
    <div>Taux de traitement&nbsp;: <b style="color:#1A1200;">{taux_traite:.1f}%</b></div>
    <div>Overrides IA&nbsp;: <b style="color:#1A1200;">{overrides}</b></div>
  </div>
</div>
""", unsafe_allow_html=True)


def page_dashboard():
    dossiers = charger_dossiers() or []

    # ── FIX : une seule lecture fichier pour tous les verrous du tableau
    tous_verrous = lire_tous_verrous()

    n_total    = len(dossiers)
    n_attente  = sum(1 for d in dossiers if not d.get("traite", False))
    n_accord   = sum(1 for d in dossiers if d.get("decision") == "ACCORD")
    n_alerte   = sum(1 for d in dossiers if d.get("decision") == "ALERTE")
    n_refuse   = sum(1 for d in dossiers if d.get("decision") in ("REFUSE", "REFUSE_ELIG"))
    n_escalade = sum(1 for d in dossiers if d.get("escalade", False))

    est_superviseur = st.session_state.get("conseiller_role", "") == "superviseur"
    nom = st.session_state.get("conseiller_nom", "Conseiller")

    # ── HEADER ────────────────────────────────────────────────────────
    badge_html = (f'<span style="background:#C9A020;color:#3A2700;border-radius:20px;'
                  f'padding:4px 14px;font-size:13px;font-weight:600;">'
                  f'{n_attente} non traité(s)</span>') if n_attente else ""
    st.markdown(f"""
<div style="background:linear-gradient(135deg,#3A2700 0%,#5A3D08 60%,#2A1B00 100%);padding:18px 36px;display:flex;
            align-items:center;justify-content:space-between;">
  <div style="color:#fff;font-size:18px;font-weight:700;display:flex;align-items:center;gap:10px;">
    {icon("bank")} AL BARID BANK <span style="font-weight:400;opacity:0.7;">·</span> <span style="font-weight:500;">Espace Conseiller</span>
  </div>
  <div style="color:rgba(255,255,255,0.82);font-size:14px;display:flex;align-items:center;gap:16px;">
    {badge_html}
    <span style="display:flex;align-items:center;gap:6px;">{icon("user")} {nom}</span>
  </div>
</div>
""", unsafe_allow_html=True)

    st.markdown("<div style='padding:32px 36px 40px;'>", unsafe_allow_html=True)

    # ── KPIs ──────────────────────────────────────────────────────────
    n_cols = 6 if est_superviseur else 5
    cols = st.columns(n_cols)
    kpis = [
        (cols[0], n_total,   "Total dossiers",  icon("folder"),      "#1A1200"),
        (cols[1], n_attente, "Non traités",     icon("clock"),       "#B45309"),
        (cols[2], n_accord,  "Accord",          icon("check"),       "#1A6B3C"),
        (cols[3], n_alerte,  "Alerte",          icon("alert"),       "#B45309"),
        (cols[4], n_refuse,  "Refus",           icon("x"),           "#C0392B"),
    ]
    if est_superviseur:
        kpis.append((cols[5], n_escalade, "Escaladés", icon("trending-up"), "#C9A020"))

    for col, val, lbl, ic, color in kpis:
        with col:
            st.markdown(f"""
<div class="c-metric">
  <div class="c-metric-lbl">{ic} {lbl}</div>
  <div class="c-metric-val" style="color:{color};">{val}</div>
</div>""", unsafe_allow_html=True)

    st.markdown("<div style='height:24px;'></div>", unsafe_allow_html=True)

    # ── ONGLETS ───────────────────────────────────────────────────────
    tab_liste, tab_bi = st.tabs(["Liste des dossiers", "Analyse portefeuille"])

    with tab_bi:
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        _tab_bi(dossiers)

    with tab_liste:
        fc, fr, _, fq = st.columns([2, 1.3, 3.7, 1.2])
        with fc:
            options = ["Tous", "ACCORD", "ALERTE", "REFUSE", "Non traités"]
            if est_superviseur:
                options.append("Escaladés")
            filtre = st.selectbox("Filtre", options, label_visibility="collapsed")
        with fr:
            if st.button("Rafraîchir", use_container_width=True):
                st.rerun()
        with fq:
            if st.button("Quitter", use_container_width=True):
                for k in ["conseiller_id", "conseiller_nom", "conseiller_role", "dossier_ouvert"]:
                    st.session_state.pop(k, None)
                st.rerun()

        doss = dossiers
        if filtre == "Non traités":
            doss = [d for d in dossiers if not d.get("traite", False)]
        elif filtre == "Escaladés":
            doss = [d for d in dossiers if d.get("escalade", False)]
        elif filtre in ("ACCORD", "ALERTE", "REFUSE"):
            doss = [d for d in dossiers if d.get("decision") == filtre]

        doss = sorted(doss, key=lambda d: d.get("timestamp", ""), reverse=True)

        st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

        if not doss:
            st.info("Aucun dossier pour ce filtre.")
            st.markdown("</div>", unsafe_allow_html=True)
            return

        # En-tête tableau
        h = st.columns([2.2, 1.0, 1.3, 1.0, 1.0, 1.0, 1.3, 1.0, 1.3])
        headers = ["Dossier", "Date", "Décision IA", "Note ABB", "PD ML", "TED", "Verrou", "Délai", ""]
        for col, hdr in zip(h, headers):
            with col:
                st.markdown(
                    f"<div style='font-size:12px;font-weight:600;color:#7A5E0E;"
                    f"text-transform:uppercase;letter-spacing:0.04em;padding:6px 0;"
                    f"border-bottom:2px solid rgba(201,160,32,0.25);'>{hdr}</div>",
                    unsafe_allow_html=True)

        for d in doss:
            # ── FIX : lecture depuis le dict en mémoire, plus de lecture fichier par ligne
            lock = tous_verrous.get(d.get("id", ""), {})
            if lock:
                lock_html = f'<span style="color:#B45309;font-weight:600;">{icon("lock")}{lock.get("conseiller_nom","Conseiller")}</span>'
            else:
                lock_html = f'<span style="color:#1A6B3C;font-weight:600;">{icon("unlock")}Libre</span>'

            dec, traite, proba = d.get("decision", "?"), d.get("traite", False), d.get("proba_ml", 0)
            ted = d.get("ted", 0)
            couleur_ted = "#C0392B" if ted > 0.40 else "#1A6B3C"

            cols = st.columns([2.2, 1.0, 1.3, 1.0, 1.0, 1.0, 1.3, 1.0, 1.3])
            with cols[0]:
                st.markdown(f"<div class='dossier-id' style='padding:12px 0;font-size:14px;'>{d.get('id','?')[:20]}</div>", unsafe_allow_html=True)
            with cols[1]:
                st.markdown(f"<div style='padding:12px 0;font-size:13px;color:#7A5E0E;'>{d.get('date','')}</div>", unsafe_allow_html=True)
            with cols[2]:
                st.markdown(f"<div style='padding:12px 0;'>{_badge(dec)}</div>", unsafe_allow_html=True)
            with cols[3]:
                st.markdown(f"<div class='abb-note' style='padding:12px 0;font-size:14px;'>{d.get('note_abb','—')}</div>", unsafe_allow_html=True)
            with cols[4]:
                st.markdown(f"<div style='padding:12px 0;font-size:14px;'>{proba*100:.1f}%</div>", unsafe_allow_html=True)
            with cols[5]:
                st.markdown(f"<div style='padding:12px 0;font-size:14px;color:{couleur_ted};font-weight:600;'>{ted*100:.1f}%</div>", unsafe_allow_html=True)
            with cols[6]:
                st.markdown(f"<div style='padding:12px 0;font-size:13px;'>{lock_html}</div>", unsafe_allow_html=True)
            with cols[7]:
                st.markdown(f"<div style='padding:12px 0;font-size:13px;'>{_sla(d.get('timestamp',''), traite)}</div>", unsafe_allow_html=True)
            with cols[8]:
                if st.button("Ouvrir", key=f"open_{d.get('id','')}", use_container_width=True):
                    st.session_state.dossier_ouvert = d
                    st.session_state.page_c = "dossier"
                    st.rerun()
            st.markdown("<hr style='border-color:rgba(201,160,32,0.25);margin:0;'/>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)