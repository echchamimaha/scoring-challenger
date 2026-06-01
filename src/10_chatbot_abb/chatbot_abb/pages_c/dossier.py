"""
pages_c/dossier.py — Vue complète d'un dossier (5 onglets)
===========================================================
Onglet 1 : Scoring — toutes les métriques + profil client
Onglet 2 : SHAP     — graphique Plotly + tableau
Onglet 3 : Documents — viewer OCR
Onglet 4 : Conversation — historique chat client/bot
Onglet 5 : Décision — valider / refuser / mettre en attente
"""
import os
import streamlit as st

try:
    import plotly.graph_objects as go
    PLOTLY_OK = True
except ImportError:
    PLOTLY_OK = False

from core.shared_store import charger_dossiers, mettre_a_jour_dossier
from ui.format_utils   import format_anciennete

# ── Traduction noms SHAP ──────────────────────────────────────────────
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
def _nom(f): return _SHAP_FR.get(f, f.replace("_"," ").title())


# ══════════════════════════════════════════════════════════════════════
#  HEADER + NAV
# ══════════════════════════════════════════════════════════════════════
def _header(d: dict):
    dec      = d.get("decision", "?")
    bg_map   = {"ACCORD":"#E6F9F0","ALERTE":"#FFF8E1","REFUSE":"#FEE2E2"}
    col_map  = {"ACCORD":"#0A7540","ALERTE":"#B45309","REFUSE":"#991B1B"}
    traite   = d.get("traite", False)
    dec_c    = d.get("decision_conseiller", "")

    st.markdown(f"""
<div style="background:#1E2A3A;padding:14px 32px;display:flex;align-items:center;justify-content:space-between;">
  <div style="color:#C49A2C;font-size:16px;font-weight:500;">🏦 AL BARID BANK · Espace Conseiller</div>
  <div style="display:flex;align-items:center;gap:12px;">
    <span style="font-family:monospace;color:#B0BEC5;font-size:12px;">{d.get('id','')}</span>
    <span style="background:{bg_map.get(dec,'#EEF2FF')};color:{col_map.get(dec,'#3730A3')};
          border-radius:10px;padding:3px 12px;font-size:12px;font-weight:600;">{dec}</span>
    {"<span style='background:#7C3AED;color:#fff;border-radius:10px;padding:3px 10px;font-size:11px;'>" + dec_c + "</span>" if dec_c else ""}
    {"<span style='color:#0A7540;font-size:12px;'>✅ Traité</span>" if traite else "<span style='color:#B45309;font-size:12px;'>⏳ En attente</span>"}
  </div>
</div>
""", unsafe_allow_html=True)

    col_back, _ = st.columns([1, 8])
    with col_back:
        if st.button("← Retour", key="back_dash"):
            st.session_state.page_c = "dashboard"
            st.rerun()


# ══════════════════════════════════════════════════════════════════════
#  ONGLET 1 — SCORING
# ══════════════════════════════════════════════════════════════════════
def _tab_scoring(d: dict):
    dec    = d.get("decision","?")
    proba  = d.get("proba_ml", 0)
    seuil  = d.get("seuil_ml", 0.56)
    marge  = d.get("marge_ml", 0)
    note   = d.get("note_abb","?")
    score  = d.get("score_abb", 0)
    pd_pit = d.get("pd_pit", 0)
    pd_ttc = d.get("pd_ttc", 0)
    dec_ml = d.get("decision_ml", "?")

    col_ml, col_abb = st.columns(2)
    with col_ml:
        st.markdown('<div class="c-section">', unsafe_allow_html=True)
        st.markdown('<div class="c-section-title">🤖 Modèle Machine Learning</div>', unsafe_allow_html=True)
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
        st.markdown('</div>', unsafe_allow_html=True)

    with col_abb:
        st.markdown('<div class="c-section">', unsafe_allow_html=True)
        st.markdown('<div class="c-section-title">🏛️ Notation ABB Officielle</div>', unsafe_allow_html=True)
        note_color = "#0A7540" if note.startswith("A") else "#B45309" if note.startswith("BB") or note.startswith("B") else "#991B1B"
        st.markdown(f"""
<div style="font-size:2.8rem;font-weight:700;color:{note_color};margin-bottom:4px;">{note}</div>
<div style="font-size:12px;color:#7A8899;margin-bottom:16px;">Score : {score:.1f}</div>
""", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.metric("PD-PIT", f"{pd_pit*100:.3f}%")
        c2.metric("PD-TTC", f"{pd_ttc*100:.3f}%")
        st.markdown('</div>', unsafe_allow_html=True)

    # Profil client complet
    st.markdown('<div class="c-section" style="margin-top:16px;">', unsafe_allow_html=True)
    st.markdown('<div class="c-section-title">👤 Profil client complet</div>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Type crédit",  d.get("type_credit","?"))
        st.metric("Montant",      f"{d.get('montant',0):,.0f} MAD")
        st.metric("Durée",        f"{d.get('duree',0)} mois")
        st.metric("Mensualité",   f"{d.get('mensualite',0):,.0f} MAD")
    with col2:
        st.metric("Revenu mensuel", f"{d.get('revenu',0):,.0f} MAD")
        ted = d.get("ted", 0)
        st.metric("Taux endettement", f"{ted*100:.1f}%",
                  delta="⚠️ > 40%" if ted > 0.40 else "✅ OK")
        st.metric("Reste à vivre",  f"{d.get('rav',0):,.0f} MAD")
    with col3:
        st.metric("Âge",           f"{d.get('age',0)} ans")
        st.metric("Âge fin crédit",f"{d.get('age_fin',0)} ans",
                  delta="⚠️ > 65 ans" if d.get("age_fin",0) > 65 else "✅ OK")
        st.metric("CSP",           d.get("csp","?"))
        st.metric("Anc. emploi",   format_anciennete(d.get('anc_emp', 0)))
        st.metric("Anc. bancaire", format_anciennete(d.get('anc_banc', 0)))

    st.markdown('</div>', unsafe_allow_html=True)

    # Raisons + suggestions + alertes
    col_r, col_s = st.columns(2)
    raisons    = d.get("raisons", [])
    suggestions= d.get("suggestions", [])
    alertes    = d.get("alertes", [])

    with col_r:
        if raisons or alertes:
            st.markdown('<div class="c-section">', unsafe_allow_html=True)
            st.markdown('<div class="c-section-title">❌ Règles BAM violées</div>', unsafe_allow_html=True)
            import re as _re
            def _fmt_raison(r):
                return _re.sub(
                    r'\b(\d+\.\d+)\s*(ans?|an\b)',
                    lambda m: format_anciennete(float(m.group(1))),
                    r, flags=_re.IGNORECASE
                )
            for r in raisons:   st.markdown(f"❌ {_fmt_raison(r)}")
            for a in alertes:   st.markdown(f"⚠️ {a}")
            st.markdown('</div>', unsafe_allow_html=True)

    with col_s:
        if suggestions:
            st.markdown('<div class="c-section">', unsafe_allow_html=True)
            st.markdown('<div class="c-section-title">💡 Suggestions d\'amélioration</div>', unsafe_allow_html=True)
            for s in suggestions: st.markdown(f"→ {s}")
            st.markdown('</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  ONGLET 2 — SHAP
# ══════════════════════════════════════════════════════════════════════
def _tab_shap(d: dict):
    shap_vars = d.get("shap_vars", [])
    if not shap_vars:
        st.info("Pas de données SHAP pour ce dossier.")
        return

    features = [_nom(v.get("feature","?")) for v in shap_vars]
    values   = [v.get("shap_value", 0)     for v in shap_vars]
    colors   = ["#EF4444" if v > 0 else "#22C55E" for v in values]
    labels   = [f"RISQUE {v:+.4f}" if v > 0 else f"PROTECTEUR {v:+.4f}" for v in values]

    if PLOTLY_OK:
        # Waterfall chart
        fig = go.Figure(go.Bar(
            x=values, y=features,
            orientation="h",
            marker_color=colors,
            text=labels,
            textposition="outside",
            hovertemplate="%{y}<br>Impact SHAP: %{x:+.4f}<extra></extra>",
        ))
        fig.update_layout(
            title="Impact de chaque variable sur la décision",
            xaxis_title="Impact SHAP (positif = RISQUE, négatif = PROTECTEUR)",
            height=max(350, len(features) * 52),
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=10, r=120, t=48, b=10),
            font=dict(family="DM Sans", size=13),
            xaxis=dict(
                zeroline=True, zerolinecolor="#1E2A3A", zerolinewidth=1.5,
                gridcolor="#F0F0F0",
            ),
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("Plotly non installé. `pip install plotly`")
        # Fallback sans Plotly
        for feat, val in zip(features, values):
            sens = "RISQUE" if val > 0 else "PROTECTEUR"
            color = "#EF4444" if val > 0 else "#22C55E"
            bar_w = min(abs(val) * 300, 250)
            st.markdown(f"""
<div style="display:flex;align-items:center;gap:12px;margin-bottom:8px;font-size:13px;">
  <div style="min-width:220px;color:#1E2A3A;">{feat}</div>
  <div style="width:{bar_w:.0f}px;height:18px;background:{color};border-radius:3px;"></div>
  <span style="background:{'#FEE2E2' if val>0 else '#E6F9F0'};color:{color};
        border-radius:8px;padding:2px 8px;font-size:11px;font-weight:500;">{sens} {val:+.4f}</span>
</div>""", unsafe_allow_html=True)

    # Tableau récapitulatif
    st.markdown("---")
    st.markdown("**Tableau détaillé SHAP**")
    header_cols = st.columns([3, 1.5, 1.5])
    header_cols[0].markdown("**Variable**")
    header_cols[1].markdown("**Impact**")
    header_cols[2].markdown("**Sens**")
    for feat, val in zip(features, values):
        c1, c2, c3 = st.columns([3, 1.5, 1.5])
        c1.write(feat)
        c2.write(f"{val:+.4f}")
        if val > 0:
            c3.markdown('<span class="shap-risque">▲ RISQUE</span>', unsafe_allow_html=True)
        else:
            c3.markdown('<span class="shap-protecteur">▼ PROTECTEUR</span>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  ONGLET 3 — DOCUMENTS
# ══════════════════════════════════════════════════════════════════════
def _tab_documents(d: dict):
    dossier_id = d.get("id", "")

    # Essai via ocr_handler
    try:
        from core.ocr_handler import lire_fichiers_dossier
        fichiers = lire_fichiers_dossier(dossier_id) or []
    except Exception:
        fichiers = []

    # Fallback : scan du dossier uploads
    if not fichiers:
        base_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "shared", "uploads", dossier_id
        )
        if os.path.exists(base_path):
            for nom_f in os.listdir(base_path):
                chemin = os.path.join(base_path, nom_f)
                fichiers.append({
                    "nom":       nom_f,
                    "chemin":    chemin,
                    "type_doc":  "Document",
                    "confiance": None,
                    "texte":     "",
                })

    if not fichiers:
        st.info("Aucun document déposé par le client pour ce dossier.")
        return

    st.markdown(f"**{len(fichiers)} document(s) reçu(s)**")

    for f in fichiers:
        nom_f   = f.get("nom", "Fichier")
        type_f  = f.get("type_doc", "?")
        conf    = f.get("confiance")
        texte   = f.get("texte", "")
        chemin  = f.get("chemin", "")

        col_info, col_conf = st.columns([3, 1])
        with col_info:
            st.markdown(f"**{nom_f}** — `{type_f}`")
        with col_conf:
            if conf is not None:
                color = "#0A7540" if conf > 60 else "#B45309"
                st.markdown(f"<span style='color:{color};font-size:12px;'>Confiance OCR: {conf}%</span>",
                            unsafe_allow_html=True)

        # Afficher l'image
        if chemin and os.path.exists(chemin):
            ext = chemin.lower().split(".")[-1]
            if ext in ("png", "jpg", "jpeg", "webp"):
                col_img, _ = st.columns([2, 3])
                with col_img:
                    st.image(chemin, caption=nom_f, use_container_width=True)
            elif ext == "pdf":
                with open(chemin, "rb") as fobj:
                    st.download_button(
                        f"📥 Télécharger {nom_f}",
                        data=fobj.read(),
                        file_name=nom_f,
                        mime="application/pdf",
                        key=f"dl_{nom_f}",
                    )

        # Texte OCR
        if texte and texte.strip():
            with st.expander(f"📄 Texte extrait — {nom_f}"):
                st.code(texte, language=None)

        st.markdown("---")


# ══════════════════════════════════════════════════════════════════════
#  ONGLET 4 — CONVERSATION
# ══════════════════════════════════════════════════════════════════════
def _tab_conversation(d: dict):
    messages = d.get("messages_chat", [])
    if not messages:
        st.info("Pas d'historique de conversation pour ce dossier.")
        st.markdown("""
<div style="font-size:13px;color:#7A8899;margin-top:8px;">
  Pour activer l'historique : dans <code>pages/page_resultat.py</code>,
  appeler <code>sauvegarder_conversation(dossier_id)</code> après
  <code>render_upload_section()</code>.
</div>""", unsafe_allow_html=True)
        return

    st.markdown(f"**{len(messages)} message(s)** échangé(s)")

    lang_detect = set()
    for m in messages:
        content = m.get("content","")
        role    = m.get("role","user")
        heure   = m.get("time","")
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

    # Stats
    n_client = sum(1 for m in messages if m.get("role") == "user")
    n_bot    = sum(1 for m in messages if m.get("role") == "assistant")
    st.markdown(f"""
<div style="background:#F4F5F7;border-radius:8px;padding:12px 16px;
            margin-top:16px;font-size:13px;color:#7A8899;">
  📊 {n_client} message(s) client · {n_bot} réponse(s) bot
</div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  ONGLET 5 — DÉCISION CONSEILLER
# ══════════════════════════════════════════════════════════════════════
def _tab_decision(d: dict):
    dossier_id = d.get("id","")
    dec_actuelle = d.get("decision_conseiller","")
    note_actuelle= d.get("note_interne","")
    traite       = d.get("traite", False)

    if traite and dec_actuelle:
        dec_colors = {"VALIDE":"#0A7540","REFUSE":"#991B1B","EN_ATTENTE":"#3730A3"}
        c = dec_colors.get(dec_actuelle, "#1E2A3A")
        st.markdown(f"""
<div style="background:#F4F5F7;border-radius:12px;padding:20px;margin-bottom:24px;">
  <div style="font-size:12px;color:#7A8899;margin-bottom:6px;">Décision enregistrée le {d.get('date','')}</div>
  <div style="font-size:1.8rem;font-weight:700;color:{c};">{dec_actuelle}</div>
  {"<div style='font-size:13px;color:#1E2A3A;margin-top:10px;'>📝 " + note_actuelle + "</div>" if note_actuelle else ""}
  <div style='font-size:12px;color:#7A8899;margin-top:8px;'>Traité par : {st.session_state.get('conseiller_nom','?')}</div>
</div>""", unsafe_allow_html=True)

    st.markdown('<div class="c-section">', unsafe_allow_html=True)
    st.markdown('<div class="c-section-title">📋 Prendre une décision</div>', unsafe_allow_html=True)

    note = st.text_area(
        "Note interne (visible uniquement par les conseillers)",
        value=note_actuelle,
        placeholder="Motivations, observations, conditions particulières...",
        height=100,
    )
    rappel = st.text_input(
        "Heure de rappel client (optionnel)",
        value=d.get("rappel_heure",""),
        placeholder="ex: 14h30",
    )

    col1, col2, col3 = st.columns(3)
    valider = col1.button("✅ Valider le dossier",    use_container_width=True)
    refuser = col2.button("❌ Refuser le dossier",    use_container_width=True)
    attente = col3.button("⏸️ Mettre en attente",     use_container_width=True)

    decision_choisie = None
    if valider: decision_choisie = "VALIDE"
    if refuser: decision_choisie = "REFUSE"
    if attente: decision_choisie = "EN_ATTENTE"

    if decision_choisie:
        try:
            mettre_a_jour_dossier(
                dossier_id=dossier_id,
                champs={
                    "decision_conseiller": decision_choisie,
                    "note_interne":        note,
                    "rappel_heure":        rappel,
                    "traite":              True,
                    "conseiller_id":       st.session_state.get("conseiller_id",""),
                }
            )
            # Mettre à jour la session locale
            st.session_state.dossier_ouvert["decision_conseiller"] = decision_choisie
            st.session_state.dossier_ouvert["note_interne"]        = note
            st.session_state.dossier_ouvert["traite"]              = True

            colors = {"VALIDE":"#0A7540","REFUSE":"#991B1B","EN_ATTENTE":"#3730A3"}
            c = colors.get(decision_choisie,"#1E2A3A")
            st.markdown(f"""
<div style="background:#E6F9F0;border:1px solid #27AE60;border-radius:8px;
            padding:14px 18px;margin-top:12px;">
  ✅ Décision <b style="color:{c};">{decision_choisie}</b> enregistrée.
</div>""", unsafe_allow_html=True)
            st.rerun()
        except Exception as e:
            st.error(f"Erreur lors de l'enregistrement : {e}")

    st.markdown('</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  PAGE PRINCIPALE
# ══════════════════════════════════════════════════════════════════════
def page_dossier():
    d = st.session_state.get("dossier_ouvert")
    if not d:
        st.session_state.page_c = "dashboard"
        st.rerun()
        return

    _header(d)

    # Rafraîchir les données (au cas où modifiées)
    dossier_id = d.get("id","")
    try:
        tous = charger_dossiers() or []
        frais = next((x for x in tous if x.get("id") == dossier_id), None)
        if frais:
            d = frais
            st.session_state.dossier_ouvert = frais
    except Exception:
        pass

    st.markdown("<div style='padding:0 32px;'>", unsafe_allow_html=True)

    # ── Onglets ───────────────────────────────────────────────────────
    dec_c = d.get("decision_conseiller","")
    label_dec = f"⚖️ Décision{'  ✅' if d.get('traite') else ''}"

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Scoring",
        "🔍 Explication SHAP",
        "📎 Documents",
        "💬 Conversation",
        label_dec,
    ])

    with tab1: _tab_scoring(d)
    with tab2: _tab_shap(d)
    with tab3: _tab_documents(d)
    with tab4: _tab_conversation(d)
    with tab5: _tab_decision(d)

    st.markdown("</div>", unsafe_allow_html=True)