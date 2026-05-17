"""pages_c/dashboard.py — Tableau de bord conseiller"""
import streamlit as st
from core.shared_store import charger_dossiers


def _badge_decision(dec: str) -> str:
    classes = {
        "ACCORD": "badge-accord", "ALERTE": "badge-alerte",
        "REFUSE": "badge-refuse",
    }
    return f'<span class="{classes.get(dec, "badge-attente")}">{dec}</span>'


def _topbar(n_attente: int):
    nom  = st.session_state.get("conseiller_nom", "Conseiller")
    role = st.session_state.get("conseiller_role", "")
    badge = f'<span class="c-topbar-badge">🔔 {n_attente}</span>' if n_attente else ""
    col_logo, col_user = st.columns([3, 1])
    with col_logo:
        st.markdown(f"""
<div class="c-topbar">
  <div class="c-topbar-logo">🏦 AL BARID BANK · Espace Conseiller</div>
  <div class="c-topbar-user">
    {badge}
    <span>👤 {nom} · {role}</span>
  </div>
</div>
""", unsafe_allow_html=True)


def page_dashboard():
    dossiers = charger_dossiers() or []

    # ── Compteurs ─────────────────────────────────────────────────────
    n_total   = len(dossiers)
    n_attente = sum(1 for d in dossiers if not d.get("traite", False))
    n_accord  = sum(1 for d in dossiers if d.get("decision") == "ACCORD")
    n_alerte  = sum(1 for d in dossiers if d.get("decision") == "ALERTE")
    n_refuse  = sum(1 for d in dossiers if d.get("decision") == "REFUSE")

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
    c1, c2, c3, c4, c5 = st.columns(5)
    kpis = [
        (c1, n_total,   "Total dossiers",   "#1E2A3A"),
        (c2, n_attente, "⏳ Non traités",   "#7C3AED"),
        (c3, n_accord,  "✅ Accord",        "#0A7540"),
        (c4, n_alerte,  "⚠️ Alerte",        "#B45309"),
        (c5, n_refuse,  "❌ Refus",         "#991B1B"),
    ]
    for col, val, lbl, color in kpis:
        with col:
            st.markdown(f"""
<div class="c-metric">
  <div class="c-metric-val" style="color:{color};">{val}</div>
  <div class="c-metric-lbl">{lbl}</div>
</div>""", unsafe_allow_html=True)

    st.markdown("<div style='height:20px;'></div>", unsafe_allow_html=True)

    # ── Filtres ───────────────────────────────────────────────────────
    fc, fr, _ = st.columns([2, 2, 4])
    with fc:
        filtre_dec = st.selectbox(
            "Décision",
            ["Tous", "ACCORD", "ALERTE", "REFUSE", "Non traités"],
            label_visibility="collapsed",
        )
    with fr:
        if st.button("🔄 Rafraîchir", use_container_width=False):
            st.rerun()

    # Déconnexion (discret)
    _, col_deco = st.columns([8, 1])
    with col_deco:
        if st.button("🚪 Quitter", use_container_width=True):
            for k in ["conseiller_id","conseiller_nom","conseiller_role","dossier_ouvert"]:
                st.session_state.pop(k, None)
            st.rerun()

    # ── Filtrage ──────────────────────────────────────────────────────
    doss_filtres = dossiers
    if filtre_dec == "Non traités":
        doss_filtres = [d for d in dossiers if not d.get("traite", False)]
    elif filtre_dec in ("ACCORD", "ALERTE", "REFUSE"):
        doss_filtres = [d for d in dossiers if d.get("decision") == filtre_dec]

    doss_filtres = sorted(doss_filtres, key=lambda d: d.get("timestamp", 0), reverse=True)

    # ── Tableau ───────────────────────────────────────────────────────
    if not doss_filtres:
        st.info("Aucun dossier pour ce filtre.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    # En-tête tableau
    h = st.columns([2.5, 1.2, 1.2, 1.2, 1.2, 1.0, 1.0, 1.5])
    headers = ["ID Dossier", "Date", "Décision IA", "Note ABB", "ML%", "TED", "Traité", ""]
    for col, hdr in zip(h, headers):
        with col:
            st.markdown(f"<div style='font-size:11px;font-weight:500;color:#7A8899;padding:6px 0;'>{hdr}</div>",
                        unsafe_allow_html=True)
    st.markdown("<hr style='border-color:#EEF1F4;margin:0 0 4px;'/>", unsafe_allow_html=True)

    # Lignes
    for d in doss_filtres:
        dec      = d.get("decision", "?")
        traite   = d.get("traite", False)
        proba    = d.get("proba_ml", 0)
        dec_c    = d.get("decision_conseiller", "")

        couleurs = {"ACCORD":"#0A7540","ALERTE":"#B45309","REFUSE":"#991B1B"}
        bg_dec   = {"ACCORD":"#E6F9F0","ALERTE":"#FFF8E1","REFUSE":"#FEE2E2"}

        cols = st.columns([2.5, 1.2, 1.2, 1.2, 1.2, 1.0, 1.0, 1.5])
        with cols[0]:
            st.markdown(f"<div style='font-size:13px;font-family:monospace;padding:8px 0;'>{d.get('id','?')[:22]}</div>",
                        unsafe_allow_html=True)
        with cols[1]:
            st.markdown(f"<div style='font-size:12px;color:#7A8899;padding:8px 0;'>{d.get('date','')}</div>",
                        unsafe_allow_html=True)
        with cols[2]:
            st.markdown(f"""<div style='padding:8px 0;'>
<span style='background:{bg_dec.get(dec,"#EEF2FF")};color:{couleurs.get(dec,"#3730A3")};
border-radius:10px;padding:2px 10px;font-size:12px;font-weight:500;'>{dec}</span>
</div>""", unsafe_allow_html=True)
        with cols[3]:
            st.markdown(f"<div style='font-size:13px;font-weight:600;color:#C49A2C;padding:8px 0;'>{d.get('note_abb','')}</div>",
                        unsafe_allow_html=True)
        with cols[4]:
            st.markdown(f"<div style='font-size:13px;padding:8px 0;'>{proba*100:.1f}%</div>",
                        unsafe_allow_html=True)
        with cols[5]:
            ted = d.get("ted", 0)
            couleur_ted = "#991B1B" if ted > 0.40 else "#0A7540"
            st.markdown(f"<div style='font-size:13px;color:{couleur_ted};padding:8px 0;'>{ted*100:.1f}%</div>",
                        unsafe_allow_html=True)
        with cols[6]:
            st.markdown(f"<div style='padding:8px 0;'>{'✅' if traite else '⏳'}</div>",
                        unsafe_allow_html=True)
        with cols[7]:
            if st.button("Ouvrir →", key=f"open_{d.get('id','')}", use_container_width=True):
                st.session_state.dossier_ouvert = d
                st.session_state.page_c = "dossier"
                st.rerun()

        st.markdown("<hr style='border-color:#EEF1F4;margin:0;'/>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)