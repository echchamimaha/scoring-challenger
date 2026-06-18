"""
pages_c/dossier.py — Vue complète d'un dossier (5 onglets)
"""
import os
import streamlit as st

try:
    import plotly.graph_objects as go
    PLOTLY_OK = True
except ImportError:
    PLOTLY_OK = False

from core.shared_store import (
    charger_dossiers,
    mettre_a_jour_dossier,
    ajouter_action,
    escalader_dossier
)

_SHAP_FR = {
    "EXT_SOURCE_MEAN":         "Historique crédit externe",
    "AMT_GOODS_PRICE":         "Valeur du bien financé",
    "duree_credit_mois":       "Durée du crédit",
    "flag_ext1_disponible":    "Disponibilité historique externe",
    "SKIP_SCORE_1":            "Score alternatif 1",
    "SKIP_SCORE_2":            "Score alternatif externe",
    "AMT_ANNUITY":             "Mensualité",
    "CODE_GENDER":             "Profil démographique",
    "AMT_CREDIT":              "Montant total",
    "age_ans":                 "Âge du demandeur",
    "anciennete_emploi_ans":   "Ancienneté dans l'emploi",
    "anciennete_bancaire_ans": "Ancienneté bancaire",
    "taux_endettement":        "Taux d'endettement",
    "reste_a_vivre":           "Reste à vivre",
}
def _nom(f): return _SHAP_FR.get(f, f.replace("_", " ").title())


# ══════════════════════════════════════════════════════════════════════
#  HEADER + NAV  ← RESTAURÉ style navy premium
# ══════════════════════════════════════════════════════════════════════
def _header(d: dict):
    dec    = d.get("decision", "?")
    traite = d.get("traite", False)
    dec_c  = d.get("decision_conseiller", "") or ""

    # Nettoyage HTML corrompu
    if "<" in str(dec_c):
        dec_c = ""

    col1, col2, col3, col4, col5 = st.columns([3, 1.2, 1, 1, 1])
    with col1:
        st.markdown("### 🏦 AL BARID BANK · Espace Conseiller")
    with col2:
        st.code(d.get("id", ""), language=None)
    with col3:
        if dec in ("ACCORD",):       st.success(dec)
        elif dec in ("REFUSE", "REFUSE_ELIG"): st.error(dec)
        else:                        st.warning(dec)
    with col4:
        if dec_c:
            if dec_c == "VALIDE":    st.success(dec_c)
            elif dec_c == "REFUSE":  st.error(dec_c)
            else:                    st.warning(dec_c.replace("_", " "))
    with col5:
        if traite: st.success("✅ Traité")
        else:      st.warning("⏳ En attente")

    if st.button("← Retour", key="back_dash"):
        st.session_state.page_c = "dashboard"
        st.rerun()

# ══════════════════════════════════════════════════════════════════════
#  ONGLET 1 — SCORING
# ══════════════════════════════════════════════════════════════════════
def _tab_scoring(d: dict):
    proba  = d.get("proba_ml", 0)
    seuil  = d.get("seuil_ml", 0.56)
    marge  = d.get("marge_ml", 0)
    note   = d.get("note_abb", "?")
    score  = d.get("score_abb", 0)
    pd_pit = d.get("pd_pit", 0)
    pd_ttc = d.get("pd_ttc", 0)
    dec_ml = d.get("decision_ml", "?")

    pd_pit_aff = pd_pit
    pd_ttc_aff = pd_ttc

    col_ml, col_abb = st.columns(2)
    with col_ml:
       
        st.subheader("🤖 Modèle Machine Learning")
        couleur_proba = "#991B1B" if proba > seuil else "#0A7540"
        st.markdown(f"""
<div style="font-size:2.8rem;font-weight:700;color:{couleur_proba};">{proba*100:.2f}%</div>
<div style="font-size:12px;color:#7A8899;margin:4px 0 16px;">Probabilité de défaut</div>
""", unsafe_allow_html=True)
        st.progress(min(proba / seuil, 1.0) if seuil else 0)
        c1, c2, c3 = st.columns(3)
        c1.metric("Seuil", f"{seuil:.2f}")
        c2.metric("Marge", f"{marge*100:.1f}%")
        c3.metric("Décision ML", dec_ml)
        

    with col_abb:
        st.subheader("🏛️ Notation ABB Officielle")
        note_color = "#0A7540" if note.startswith("A") else "#B45309" if note.startswith("B") else "#991B1B"
        st.markdown(f"""
<div style="font-size:2.8rem;font-weight:700;color:{note_color};margin-bottom:4px;">{note}</div>
<div style="font-size:12px;color:#7A8899;margin-bottom:16px;">Score : {score:.1f}</div>
""", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.metric("PD-PIT", f"{pd_pit_aff:.2f}%")
        c2.metric("PD-TTC", f"{pd_ttc_aff:.2f}%")
        

    st.subheader("👤 Profil client complet")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Type crédit",  d.get("type_credit","?"))
        st.metric("Montant",      f"{d.get('montant',0):,.0f} MAD")
        st.metric("Durée",        f"{d.get('duree',0)} mois")
        st.metric("Mensualité",   f"{d.get('mensualite',0):,.0f} MAD")
    with col2:
        st.metric("Revenu mensuel", f"{d.get('revenu',0):,.0f} MAD")
        
        ted = float(d.get("ted") or 0)
        st.metric("Taux endettement", f"{ted*100:.1f}%",
                  delta="⚠️ > 40%" if ted > 0.40 else "✅ OK")
        st.metric("Reste à vivre", f"{d.get('rav',0):,.0f} MAD")
    with col3:
        st.metric("Âge",            f"{d.get('age',0)} ans")
        st.metric("Âge fin crédit", f"{d.get('age_fin',0)} ans",
                  delta="⚠️ > 65 ans" if d.get("age_fin",0) > 65 else "✅ OK")
        st.metric("CSP",            d.get("csp","?"))
    
        st.metric(
            "Anc. emploi",
            f"{float(d.get('anc_emp') or 0):.1f} ans"
        )
        st.metric(
            "Anc. bancaire",
            f"{float(d.get('anc_banc') or 0):.1f} ans"
        )




    col_r, col_s = st.columns(2)
    raisons     = d.get("raisons", [])
    suggestions = d.get("suggestions", [])
    alertes     = d.get("alertes", [])

    with col_r:
        if raisons or alertes:
            st.subheader("❌ Règles BAM violées")
            for r in raisons: st.markdown(f"❌ {r}")
            for a in alertes: st.markdown(f"⚠️ {a}")
            
    with col_s:
        if suggestions:
            st.subheader("💡 Suggestions d'amélioration")
            for s in suggestions:
                if isinstance(s, dict):
                    label   = s.get("regle", "")
                    options = s.get("options", [])
                    if label:
                        st.markdown(f"**{label}**")
                    for opt in options:
                        ok    = opt.get("ok", False)
                        lbl   = opt.get("label", "")
                        detail= opt.get("detail", "")
                        icon  = "✅" if ok else "⚠️"
                        st.markdown(f"{icon} {lbl}")
                        if detail:
                            st.markdown(f"<span style='font-size:11px;color:#7A8899;margin-left:18px;'>{detail}</span>",
                                        unsafe_allow_html=True)
                else:
                    st.markdown(f"→ {s}")
        # ── BI PAR DOSSIER ────────────────────────────────────────────────
    if PLOTLY_OK and proba > 0:
        st.markdown("---")
        st.subheader("📊 Positionnement dans le portefeuille")
        if proba < 0.30:
            risque_txt = "🟢 Risque faible"
            risque_color = "#0A7540"

        elif proba < 0.60:
            risque_txt = "🟠 Risque modéré"
            risque_color = "#B45309"

        else:   
            risque_txt = "🔴 Risque élevé"
            risque_color = "#991B1B"

        st.markdown(f"""
    <div style="
        background:#F8FAFC;
        border:1px solid #E2E8F0;
        border-radius:10px;
        padding:10px 14px;
        margin-bottom:14px;
    ">
        <div style="
        font-size:15px;
        font-weight:700;
        color:{risque_color};
    ">
        {risque_txt}
    </div>
</div>
""", unsafe_allow_html=True)
        try:
            tous_dossiers = charger_dossiers() or []
        except Exception:
            tous_dossiers = []

        if tous_dossiers:
            c1, c2, c3 = st.columns(3)

            # ── Graphe 1 : Jauge probabilité défaut ──────────────────
            with c1:
                fig_gauge = go.Figure(go.Indicator(
                    mode="gauge+number+delta",
                    value=proba * 100,
                    title={"text": "Probabilité défaut ML", "font": {"size": 13}},
                    number={"suffix": "%", "font": {"size": 24}},
                    delta={"reference": seuil * 100,
                           "decreasing": {"color": "#22C55E"},
                           "increasing": {"color": "#EF4444"}},
                    gauge={
                        "axis": {"range": [0, 100], "tickwidth": 1},
                        "bar":  {"color": "#991B1B" if proba > seuil else "#0A7540",
                                 "thickness": 0.3},
                        "steps": [
                            {"range": [0,  40],  "color": "#DCFCE7"},
                            {"range": [40, 56],  "color": "#FEF9C3"},
                            {"range": [56, 100], "color": "#FEE2E2"},
                        ],
                        "threshold": {
                            "line": {"color": "#F59E0B", "width": 3},
                            "thickness": 0.75,
                            "value": seuil * 100,
                        },
                    },
                ))
                fig_gauge.update_layout(
                    height=250,
                    margin=dict(t=40, b=10, l=20, r=20),
                    paper_bgcolor="white",
                    font=dict(size=12),
                )
                st.plotly_chart(fig_gauge, use_container_width=True)

            # ── Graphe 2 : Position dans la distribution ──────────────
            with c2:
                probas_port = [
                    x.get("proba_ml", 0) * 100
                    for x in tous_dossiers
                    if x.get("proba_ml", 0) > 0
                ]
                if probas_port:
                    fig_hist = go.Figure()
                    fig_hist.add_trace(go.Histogram(
                        x=probas_port, nbinsx=10,
                        marker_color="#93C5FD",
                        opacity=0.8,
                        name="Portefeuille",
                    ))
                    fig_hist.add_vline(
                        x=proba * 100,
                        line_color="#EF4444",
                        line_width=2,
                        line_dash="solid",
                        annotation_text="Ce client",
                        annotation_position="top",
                        annotation_font_color="#EF4444",
                    )
                    fig_hist.add_vline(
                        x=seuil * 100,
                        line_color="#F59E0B",
                        line_width=1,
                        line_dash="dash",
                        annotation_text="Seuil",
                        annotation_position="top right",
                        annotation_font_color="#F59E0B",
                    )
                    fig_hist.update_layout(
                        title="Position vs portefeuille",
                        xaxis_title="Probabilité défaut (%)",
                        yaxis_title="Nb dossiers",
                        height=250,
                        margin=dict(t=40, b=40, l=10, r=10),
                        paper_bgcolor="white",
                        plot_bgcolor="white",
                        showlegend=False,
                        xaxis=dict(gridcolor="#F0F0F0"),
                        yaxis=dict(gridcolor="#F0F0F0"),
                        font=dict(size=12),
                    )
                    st.plotly_chart(fig_hist, use_container_width=True)

            # ── Graphe 3 : Client vs moyenne portefeuille ─────────────
            with c3:
                # Calcul moyennes portefeuille
                def moy(champ):
                    vals = [x.get(champ, 0) for x in tous_dossiers
                            if x.get(champ, 0) and x.get(champ, 0) < 999]
                    return sum(vals) / len(vals) if vals else 1

                moy_ted  = moy("ted") * 100
                moy_anc_emp  = moy("anc_emp")
                moy_anc_banc = moy("anc_banc")
                moy_age      = moy("age")

                # Normalisation simple (client / moyenne)
                def ratio(val, moyenne):
                    return round((val or 0) / moyenne * 100, 1) if moyenne else 0

                categories = ["TED", "Anc. emploi", "Anc. bancaire", "Âge"]
                client_vals = [
                    ratio(d.get("ted", 0) * 100, moy_ted),
                    ratio(d.get("anc_emp", 0),   moy_anc_emp),
                    ratio(d.get("anc_banc", 0),  moy_anc_banc),
                    ratio(d.get("age", 0),        moy_age),
                ]
                moy_vals = [100, 100, 100, 100]  # baseline = 100%

                fig_radar = go.Figure()
                fig_radar.add_trace(go.Scatterpolar(
                    r=moy_vals + [moy_vals[0]],
                    theta=categories + [categories[0]],
                    fill="toself",
                    fillcolor="rgba(148,163,184,0.15)",
                    line=dict(color="#94A3B8", width=1, dash="dash"),
                    name="Moyenne portefeuille",
                ))
                fig_radar.add_trace(go.Scatterpolar(
                    r=client_vals + [client_vals[0]],
                    theta=categories + [categories[0]],
                    fill="toself",
                    fillcolor="rgba(99,102,241,0.15)" if proba <= seuil else "rgba(239,68,68,0.15)",
                    line=dict(color="#6366F1" if proba <= seuil else "#EF4444", width=2),
                    name="Ce client",
                ))
                fig_radar.update_layout(
                    title="Profil vs moyenne",
                    polar=dict(
                        radialaxis=dict(visible=True, range=[0, 200],
                                        tickvals=[50, 100, 150, 200],
                                        ticktext=["50%", "100%", "150%", "200%"]),
                    ),
                    height=250,
                    margin=dict(t=40, b=10, l=20, r=20),
                    paper_bgcolor="white",
                    showlegend=False,
                    font=dict(size=11),
                )
                st.plotly_chart(fig_radar, use_container_width=True)

            # ── Encart comparatif texte ───────────────────────────────
            probas_port_all = [
                x.get("proba_ml", 0) * 100
                for x in tous_dossiers if x.get("proba_ml", 0) > 0
            ]
            if probas_port_all:
                rang = sum(1 for p in probas_port_all if p <= proba * 100)
                pct  = round(rang / len(probas_port_all) * 100)
                txt  = f"Ce client est dans le <b>top {100-pct}%</b> des risques du portefeuille."
                col  = "#991B1B" if pct > 70 else "#B45309" if pct > 40 else "#0A7540"
                st.markdown(f"""
<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:8px;
            padding:12px 16px;font-size:13px;color:{col};">
    📍 {txt}
</div>
""", unsafe_allow_html=True)  
                st.markdown("---")
            
# ══════════════════════════════════════════════════════════════════════
#  ONGLET 2 — SHAP
# ══════════════════════════════════════════════════════════════════════
def _tab_shap(d: dict):
    shap_vars = d.get("shap_vars", [])
    decision  = d.get("decision", "")
    detail    = d.get("detail", "")

    # ── CAS SANS SHAP (REFUSE_ELIG) ──────────────────────────────────
    if not shap_vars:
        raisons = d.get("raisons", [])
        if raisons:
            st.markdown("""
<div style="background:#FFF7ED;border-left:4px solid #F59E0B;
            border-radius:8px;padding:14px 18px;margin-bottom:20px;">
  <div style="font-size:13px;font-weight:600;color:#B45309;margin-bottom:8px;">
    🔎 Synthèse IA — Refus éligibilité
  </div>
  <div style="font-size:13px;color:#1E2A3A;">
    Ce dossier n'a pas atteint l'étape de scoring ML.<br>
    <b>Motif(s) d'exclusion BAM/ABB :</b>
  </div>
</div>
""", unsafe_allow_html=True)
            for r in raisons:
                st.markdown(f"❌ {r}")
        else:
            st.info("Pas de données SHAP pour ce dossier.")
        return

    # ── SYNTHÈSE IA (cas avec SHAP) ───────────────────────────────────
    risques     = sorted([v for v in shap_vars if v.get("direction") == "RISQUE"],
                         key=lambda x: abs(x.get("shap_value", 0)), reverse=True)
    protecteurs = sorted([v for v in shap_vars if v.get("direction") == "PROTECTEUR"],
                         key=lambda x: abs(x.get("shap_value", 0)), reverse=True)

    top_risques     = risques[:3]
    top_protecteurs = protecteurs[:2]

    if decision == "ACCORD":
        border_color = "#22C55E"; bg_color = "#F0FDF4"
        titre_color  = "#0A7540"; icone = "✅"
        titre_texte  = "Synthèse IA — Profil favorable"
    elif decision in ("REFUSE", "REFUSE_ELIG"):
        border_color = "#EF4444"; bg_color = "#FEF2F2"
        titre_color  = "#991B1B"; icone = "⚠️"
        titre_texte  = "Synthèse IA — Risque détecté"
    else:
        border_color = "#F59E0B"; bg_color = "#FFFBEB"
        titre_color  = "#B45309"; icone = "🔶"
        titre_texte  = "Synthèse IA — Profil à surveiller"

    lignes_risque = ""
    for i, v in enumerate(top_risques, 1):
        nom = _nom(v.get("feature", "?"))
        val = abs(v.get("shap_value", 0))
        lignes_risque += (
            f"<div style='margin:3px 0;'>🔴 <b>{i}. {nom}</b> "
            f"<span style='color:#991B1B;font-size:12px;'>(impact +{val:.3f})</span></div>"
        )

    lignes_prot = ""
    for v in top_protecteurs:
        nom = _nom(v.get("feature", "?"))
        val = abs(v.get("shap_value", 0))
        lignes_prot += (
            f"<div style='margin:3px 0;'>🟢 <b>{nom}</b> "
            f"<span style='color:#0A7540;font-size:12px;'>(impact -{val:.3f})</span></div>"
        )

    detail_html = (
        f"<div style='font-size:12px;color:#64748B;margin-top:10px;"
        f"border-top:1px solid #E2E8F0;padding-top:8px;'>{detail}</div>"
    ) if detail else ""

    section_risque = (
        "<div style='font-size:12px;color:#64748B;font-weight:500;"
        "margin-bottom:6px;'>Principaux facteurs de risque :</div>" + lignes_risque
    ) if lignes_risque else ""

    section_prot = (
        "<div style='font-size:12px;color:#64748B;font-weight:500;"
        "margin:10px 0 6px;'>Facteurs protecteurs :</div>" + lignes_prot
    ) if lignes_prot else ""

    st.markdown(f"""
<div style="background:{bg_color};border-left:4px solid {border_color};
            border-radius:8px;padding:16px 20px;margin-bottom:24px;">
  <div style="font-size:13px;font-weight:600;color:{titre_color};margin-bottom:12px;">
    {icone} {titre_texte}
  </div>
  {section_risque}
  {section_prot}
  {detail_html}
</div>
""", unsafe_allow_html=True)

    # ── GRAPHE SHAP ───────────────────────────────────────────────────
    features = [_nom(v.get("feature", "?")) for v in shap_vars]
    values   = [v.get("shap_value", 0)      for v in shap_vars]
    colors   = ["#EF4444" if v > 0 else "#22C55E" for v in values]
    labels   = [f"RISQUE {v:+.4f}" if v > 0 else f"PROTECTEUR {v:+.4f}" for v in values]

    if PLOTLY_OK:
        fig = go.Figure(go.Bar(
            x=values, y=features, orientation="h",
            marker_color=colors, text=labels, textposition="outside",
            hovertemplate="%{y}<br>Impact SHAP: %{x:+.4f}<extra></extra>",
        ))
        fig.update_layout(
            title="Impact de chaque variable sur la décision",
            xaxis_title="Impact SHAP (positif = RISQUE, négatif = PROTECTEUR)",
            height=max(350, len(features) * 52),
            plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=10, r=120, t=48, b=10),
            font=dict(family="DM Sans", size=13),
            xaxis=dict(zeroline=True, zerolinecolor="#1E2A3A",
                       zerolinewidth=1.5, gridcolor="#F0F0F0"),
        )
        st.plotly_chart(fig, width="stretch")
    else:
        for feat, val in zip(features, values):
            st.write(feat, f"{val:+.4f}")

    # ── TABLEAU DÉTAILLÉ ──────────────────────────────────────────────
    st.markdown("---")
    st.markdown("**Tableau détaillé SHAP**")
    h = st.columns([3, 1.5, 1.5])
    h[0].markdown("**Variable**"); h[1].markdown("**Impact**"); h[2].markdown("**Sens**")
    for feat, val in zip(features, values):
        c1, c2, c3 = st.columns([3, 1.5, 1.5])
        c1.write(feat); c2.write(f"{val:+.4f}")
        if val > 0:
            c3.markdown('<span class="shap-risque">▲ RISQUE</span>', unsafe_allow_html=True)
        else:
            c3.markdown('<span class="shap-protecteur">▼ PROTECTEUR</span>', unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════
#  ONGLET 3 — DOCUMENTS
# ══════════════════════════════════════════════════════════════════════
def _tab_documents(d: dict):
    dossier_id = d.get("id", "")

    try:
        from core.ocr_handler import (
            lire_fichiers_dossier,
            extraire_texte_ocr
        )
        fichiers = lire_fichiers_dossier(dossier_id) or []
    except Exception:
        fichiers = []

    if not fichiers:
        base_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "shared",
            "uploads",
            dossier_id
        )

        if os.path.exists(base_path):
            for nom_f in os.listdir(base_path):
                chemin = os.path.join(base_path, nom_f)

                fichiers.append({
                    "nom": nom_f,
                    "chemin": chemin,
                    "type_doc": "Document",
                    "confiance": None,
                    "texte": ""
                })

    if not fichiers:
        st.info("Aucun document déposé par le client pour ce dossier.")
        return

    st.markdown(f"**{len(fichiers)} document(s) reçu(s)**")


    
    
    documents_attendus = {
        "CIN": False,
        "Bulletin de salaire": 0,
        "Attestation de travail": False,
        "Relevé de compte": False,
    }

    for f in fichiers:

        nom_f = f.get("nom", "Fichier")
        type_f = f.get("type_doc", "Document")

        conf = 0
        texte = f.get("texte", "")
        chemin = f.get("chemin", "")

        # Si chemin absent → le reconstruire depuis le nom
        if not chemin and nom_f and nom_f != "manifest.json":
            chemin = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "shared", "uploads", dossier_id, nom_f
            )

        ocr_data = {}

        if chemin and os.path.exists(chemin):
            try:
                ocr_data = extraire_texte_ocr(chemin)
                
                conf_raw = ocr_data.get("confiance", 0)
                conf = conf_raw * 100 if conf_raw <= 1 else conf_raw
                                
                texte = ocr_data.get("texte", texte)

                type_manifest = f.get("type_doc", "Document")
                type_ocr = ocr_data.get("type_doc", "")

                # Priorité au manifest si type connu
                if type_manifest not in ("Document", "inconnu", ""):
                    type_f = type_manifest
                elif type_ocr and type_ocr not in ("Document", "inconnu", ""):
                    type_f = type_ocr

            except Exception:
                pass

        # Comptage basé sur le type OCR détecté

        if type_f == "CIN":
            documents_attendus["CIN"] = True

        elif type_f == "Bulletin de salaire":
            documents_attendus["Bulletin de salaire"] += 1

        elif type_f == "Attestation de travail":
            documents_attendus["Attestation de travail"] = True

        elif type_f == "Relevé de compte":
            documents_attendus["Relevé de compte"] = True

    
        col_info, col_conf = st.columns([3, 1])

        with col_info:
            st.markdown(f"**{nom_f}** — `{type_f}`")

        with col_conf:
            color = "#0A7540" if conf > 60 else "#B45309"

            st.markdown(
                f"<span style='color:{color};font-size:12px;'>Confiance OCR : {conf}%</span>",
                unsafe_allow_html=True
            )

        if chemin and os.path.exists(chemin):

            ext = chemin.lower().split(".")[-1]

            if ext in ("png", "jpg", "jpeg", "webp"):

                col_img, _ = st.columns([2, 3])

                with col_img:
                    st.image(
                        chemin,
                        caption=nom_f,
                        width="stretch"
                    )

            elif ext == "pdf":

                with open(chemin, "rb") as fobj:

                    st.download_button(
                        f"📥 Télécharger {nom_f}",
                        data=fobj.read(),
                        file_name=nom_f,
                        mime="application/pdf",
                        key=f"dl_{nom_f}"
                    )

        champs = (
            ocr_data.get("champs_metier")
            or ocr_data.get("champs")
            or {}
        )

        if champs:

            st.markdown("##### 🔎 Informations extraites")

            labels = {
                "salaire_net": "💰 Salaire net",
                "employeur": "🏢 Employeur",
                "date_bulletin": "📅 Date bulletin",
                "numero_cin": "🪪 Numéro CIN",
                "date_naissance": "🎂 Date naissance",
                "solde": "💳 Solde",
                "poste": "💼 Poste",
            }

            for cle, valeur in champs.items():

                st.markdown(
                    f"**{labels.get(cle, cle)} :** {valeur}"
                )

        incoherences = ocr_data.get("incoherences", [])

        if incoherences:

            st.error("⚠️ Incohérences documentaires détectées")

            for inc in incoherences:

                st.markdown(
                    f"- {inc['champ']} : déclaré {inc['declare']} / document {inc['document']} (écart {inc['ecart']})"
                )

        if texte and texte.strip():

            with st.expander(
                f"📄 Texte extrait — {nom_f}"
            ):
                st.code(
                    texte,
                    language=None
                )

        st.markdown("---")

    st.subheader("📋 Vérification du dossier")

    score = 0

    if documents_attendus["CIN"]:
        score += 25

    if documents_attendus["Bulletin de salaire"] >= 3:
        score += 25

    if documents_attendus["Attestation de travail"]:
        score += 25

    if documents_attendus["Relevé de compte"]:
        score += 25

    st.progress(score / 100)

    st.metric(
        "Complétude dossier",
        f"{score}%"
    )

    if score == 100:
        st.success("✅ Dossier documentaire complet")
    else:
        st.warning("⚠️ Certaines pièces justificatives sont manquantes")


# ══════════════════════════════════════════════════════════════════════
#  ONGLET 4 — CONVERSATION
# ══════════════════════════════════════════════════════════════════════
def _tab_conversation(d: dict):
    messages = d.get("messages_chat", [])
    if not messages:
        st.info("Pas d'historique de conversation pour ce dossier.")
        return

    st.markdown(f"**{len(messages)} message(s)** échangé(s)")
    for m in messages:
        content = m.get("content", "")
        role    = m.get("role", "user")
        heure   = m.get("time", "")
        if role == "assistant":
            st.markdown(f"""
<div style="display:flex;flex-direction:column;align-items:flex-start;margin-bottom:10px;">
  <div class="cc-bot">🏦 {content}</div>
  <div class="cc-time">{heure}</div>
</div>""", unsafe_allow_html=True)
        else:
            st.markdown(f"""
<div style="display:flex;flex-direction:column;align-items:flex-end;margin-bottom:10px;">
  <div class="cc-user">{content}</div>
  <div class="cc-time" style="text-align:right;">{heure} 👤</div>
</div>""", unsafe_allow_html=True)

    n_client = sum(1 for m in messages if m.get("role") == "user")
    n_bot    = sum(1 for m in messages if m.get("role") == "assistant")
    st.markdown(f"""
<div style="background:#F4F5F7;border-radius:8px;padding:12px 16px;
            margin-top:16px;font-size:13px;color:#7A8899;">
  📊 {n_client} message(s) client · {n_bot} réponse(s) bot
</div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  ONGLET 5 — DÉCISION CONSEILLER  ← RESTAURÉ style navy premium
# ══════════════════════════════════════════════════════════════════════
def _tab_decision(d: dict):
    dossier_id    = d.get("id", "")
    dec_actuelle  = d.get("decision_conseiller", "")
    note_actuelle = d.get("note_interne", "")
    traite        = d.get("traite", False)
    decision_ia   = d.get("decision", "")

    # Nettoyage HTML corrompu dans dec_actuelle aussi
    if dec_actuelle and "<" in str(dec_actuelle):
        dec_actuelle = ""
        

    if traite and dec_actuelle:
        dec_colors = {"VALIDE":"#0A7540","REFUSE":"#991B1B","EN_ATTENTE":"#3730A3"}
        c = dec_colors.get(dec_actuelle, "#1E2A3A")
        st.markdown(f"""
<div style="background:#F4F5F7;border-radius:12px;padding:20px;margin-bottom:24px;">
  <div style="font-size:12px;color:#7A8899;margin-bottom:6px;">
    Décision enregistrée le {d.get('date','')}
  </div>
  <div style="font-size:1.8rem;font-weight:700;color:{c};">{dec_actuelle}</div>
  {"<div style='font-size:13px;color:#1E2A3A;margin-top:10px;'>📝 " + note_actuelle + "</div>" if note_actuelle else ""}
  <div style='font-size:12px;color:#7A8899;margin-top:8px;'>
    Traité par : {st.session_state.get('conseiller_nom','?')}
  </div>
</div>
""", unsafe_allow_html=True)

    st.subheader("⚖️ Décision conseiller")
    
    st.markdown(f"""
<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;
            padding:14px 16px;margin-bottom:18px;">
  <div style="font-size:13px;color:#64748B;margin-bottom:6px;">Résumé dossier</div>
  <div style="font-size:14px;color:#1E2A3A;">
    🤖 Recommandation IA : <b>{decision_ia}</b><br>
    💰 Montant : <b>{d.get('montant',0):,.0f} MAD</b><br>
    📆 Durée : <b>{d.get('duree',0)} mois</b><br>
    👤 Revenu : <b>{d.get('revenu',0):,.0f} MAD</b>
  </div>
</div>
""", unsafe_allow_html=True)

    note = st.text_area("Note interne", value=note_actuelle,
                        placeholder="Observations du conseiller...", height=100)
    rappel = st.text_input("Heure de rappel client (optionnel)",
                           value=d.get("rappel_heure",""), placeholder="ex: 14h30")

    motif_refus = st.selectbox("Motif si refus", [
        "", "Endettement excessif", "Historique de crédit défavorable",
        "Documents incomplets", "Incohérence déclarative", "Autre"])

    motif_attente = st.selectbox("Motif si mise en attente", [
        "", "Documents manquants", "Validation superviseur",
        "Rappel client", "Vérification complémentaire"])

    col1, col2, col3, col4 = st.columns(4)
    valider  = col1.button("✅ Valider",            use_container_width=True)
    refuser  = col2.button("❌ Refuser",            use_container_width=True)
    attente  = col3.button("⏸️ En attente",         use_container_width=True)
    escalade = col4.button("🔺 Escalader",          use_container_width=True)
    

    decision_choisie = None
    motif_final      = ""

    if valider:
        decision_choisie = "VALIDE"
    elif refuser:
        if not motif_refus:
            st.warning("Veuillez sélectionner un motif de refus.")
            st.stop()
        decision_choisie = "REFUSE"
        motif_final = motif_refus
    elif attente:
        if not motif_attente:
            st.warning("Veuillez sélectionner un motif de mise en attente.")
            st.stop()
        decision_choisie = "EN_ATTENTE"
        motif_final = motif_attente

    mapping_ia = {"ACCORD":"VALIDE","REFUSE":"REFUSE","ALERTE":"EN_ATTENTE"}


    # ── ESCALADE SUPERVISEUR ─────────────────────────────────────────
       
    if "show_escalade" not in st.session_state:
        st.session_state.show_escalade = False

    if escalade:
        st.session_state.show_escalade = True

    if st.session_state.show_escalade:
        motif_esc = st.selectbox(
            "Motif d'escalade",
            [
                "",
                "Désaccord avec l'IA",
                "Marge trop faible",
                "Dossier sensible",
                "Montant élevé",
                "Autre"
            ],
            key="motif_escalade"
        )
        motif_autre = ""

        if motif_esc == "Autre":
            motif_autre = st.text_area(
                "Préciser le motif",
                placeholder="Ex: suspicion fraude documentaire, incohérence déclarative...",
                key="motif_autre_esc"
            )

        if st.button("✅ Confirmer l'escalade", key="confirm_esc"):
            if not motif_esc:
                st.warning("Veuillez choisir un motif.")
            else:
                try:
                    escalader_dossier(
                        dossier_id=dossier_id,
                        motif=motif_autre if motif_esc == "Autre" else motif_esc,
                    
                        conseiller=st.session_state.get("conseiller_nom", "?"),
                    )

                    ajouter_action(
                        dossier_id=dossier_id,
                        action="ESCALADE",
                        conseiller=st.session_state.get("conseiller_nom", "?"),
                        motif=motif_autre if motif_esc == "Autre" else motif_esc,
                    )

                    st.session_state.dossier_ouvert["escalade"] = True
                    st.session_state.show_escalade = False

                    st.success("🔺 Dossier escaladé au superviseur")
                    st.rerun()

                except Exception as e:
                    st.error(f"Erreur : {e}")

    # Affichage si déjà escaladé
    if d.get("escalade"):
        st.markdown(f"""
<div style="background:#FFF7ED;border-left:4px solid #F59E0B;
            border-radius:8px;padding:12px 16px;margin-top:12px;">
  <div style="font-size:13px;font-weight:600;color:#B45309;">
    🔺 Dossier escaladé au superviseur
  </div>
  <div style="font-size:12px;color:#64748B;margin-top:4px;">
    Par : {d.get('escalade_par','')} · 
    Le : {d.get('escalade_date','')} · 
    Motif : {d.get('escalade_motif','')}
  </div>
</div>
""", unsafe_allow_html=True)

    if decision_choisie:
        decision_ia_norm = mapping_ia.get(decision_ia, "")
        if decision_ia_norm and decision_ia_norm != decision_choisie:
            st.warning("⚠️ Cette décision contredit la recommandation IA. "
                       "Une justification est fortement recommandée.")
        try:
            
            note_complete = f"[{motif_final}] {note}" if motif_final else note
            mettre_a_jour_dossier(
                dossier_id=dossier_id,
                updates={
                    "decision_conseiller": decision_choisie,
                    "note_interne":        note_complete,
                    "rappel_heure":        rappel,
                    "traite":              True,
                    "conseiller_id":       st.session_state.get("conseiller_id", ""),
                }
            )
            # ← NOUVEAU : on trace l'action
            ajouter_action(
                dossier_id=dossier_id,
                action=decision_choisie,
                conseiller=st.session_state.get("conseiller_nom", "?"),
                motif=motif_final or note[:60] if (motif_final or note) else "",
            )
            st.session_state.dossier_ouvert["decision_conseiller"] = decision_choisie
            st.session_state.dossier_ouvert["note_interne"]        = note_complete
            st.session_state.dossier_ouvert["traite"]              = True
            st.success(f"Décision {decision_choisie} enregistrée avec succès.")
            st.rerun()
        except Exception as e:
            st.error(f"Erreur lors de l'enregistrement : {e}")
    # ── HISTORIQUE DES ACTIONS ────────────────────────────────────────
    historique = d.get("historique_actions", [])
    if historique:
        st.markdown("---")
        st.subheader("🕓 Historique des actions")
        for h in reversed(historique):
            action  = h.get("action", "")
            motif_h = h.get("motif", "")
            ts      = h.get("timestamp", "")
            cons    = h.get("conseiller", "")

            
            couleurs = {
                "VALIDE": "#0A7540",
                "REFUSE": "#991B1B",
                "EN_ATTENTE": "#7C3AED",
                 "ESCALADE": "#F59E0B"
            }

            icones = {
                "VALIDE": "✅",
                "REFUSE": "❌",
                "EN_ATTENTE": "⏸️",
                "ESCALADE": "🔺"
            }
          
            c = couleurs.get(action, "#1E2A3A")
            i = icones.get(action, "📋")

            st.markdown(f"""
<div style="border-left:3px solid {c};padding:8px 14px;margin-bottom:8px;
            background:#F8FAFC;border-radius:0 6px 6px 0;">
  <div style="display:flex;justify-content:space-between;align-items:center;">
    <span style="font-weight:600;color:{c};font-size:13px;">{i} {action}</span>
    <span style="font-size:11px;color:#94A3B8;">{ts}</span>
  </div>
  <div style="font-size:12px;color:#64748B;margin-top:3px;">
    👤 {cons}{"  ·  " + motif_h if motif_h else ""}
  </div>
</div>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════
#  PAGE PRINCIPALE
# ══════════════════════════════════════════════════════════════════════
def _tab_timeline(d: dict):
    st.subheader("📅 Timeline dossier")

    historique = d.get("historique_actions", [])

    events = []

    # Création dossier
    if d.get("timestamp"):
        events.append({
            "timestamp": d.get("timestamp"),
            "icon": "📥",
            "title": "Dossier créé",
            "detail": f"Dossier {d.get('id', '')}"
        })

    # Historique actions
    for h in historique:
        action = h.get("action", "")
        cons   = h.get("conseiller", "")
        motif  = h.get("motif", "")
        ts     = h.get("timestamp", "")

        icons = {
            "VALIDE": "✅",
            "REFUSE": "❌",
            "EN_ATTENTE": "⏸️",
            "ESCALADE": "🔺"
        }

        events.append({
            "timestamp": ts,
            "icon": icons.get(action, "📌"),
            "title": action,
            "detail": f"{cons} · {motif}" if motif else cons
        })

    # Tri chronologique
    events = sorted(events, key=lambda x: x["timestamp"])

    # Affichage timeline
    for ev in events:
        st.markdown(f"""
<div style="
    border-left:3px solid #C49A2C;
    margin-left:12px;
    padding-left:18px;
    padding-bottom:18px;
">
  <div style="font-size:13px;font-weight:600;color:#1E2A3A;">
    {ev['icon']} {ev['title']}
  </div>

  <div style="font-size:12px;color:#64748B;margin-top:2px;">
    {ev['detail']}
  </div>

  <div style="font-size:11px;color:#94A3B8;margin-top:4px;">
    {ev['timestamp']}
  </div>
</div>
""", unsafe_allow_html=True)

def page_dossier():
    d = st.session_state.get("dossier_ouvert")
    if not d:
        st.session_state.page_c = "dashboard"
        st.rerun()
        return

    # Recharger depuis la DB en premier
    dossier_id = d.get("id", "")
    try:
        tous  = charger_dossiers() or []
        frais = next((x for x in tous if x.get("id") == dossier_id), None)
        if frais:
            d = frais
            st.session_state.dossier_ouvert = frais
    except Exception:
        pass

    

    _header(d)

    
    label_dec = f"⚖️ Décision{'  ✅' if d.get('traite') else ''}"
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Scoring",
        "🔍 Explication SHAP",
        "📎 Documents",
        "💬 Conversation",
        label_dec,
        "📅 Timeline",
    ])

    with tab1: _tab_scoring(d)
    with tab2: _tab_shap(d)
    with tab3: _tab_documents(d)
    with tab4: _tab_conversation(d)
    with tab5: _tab_decision(d)
    with tab6: _tab_timeline(d)