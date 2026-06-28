"""
pages_c/dossier.py — Vue complète d'un dossier (6 onglets), design sobre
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
    escalader_dossier,
    verrouiller_dossier,
    deverrouiller_dossier,
    forcer_verrou,
    lire_verrou,
)
from ui_c.styles_c import icon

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

def _card_start(title_html: str, extra_style: str = ""):
    st.markdown(
        f'<div data-section-card="1" style="{extra_style}">'
        f'<div class="c-section-title">{title_html}</div>',
        unsafe_allow_html=True,
    )

def _card_end():
    st.markdown('</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  HEADER
# ══════════════════════════════════════════════════════════════════════
def _header(d: dict):
    dec    = d.get("decision", "?")
    traite = d.get("traite", False)
    dec_c  = d.get("decision_conseiller", "") or ""
    if "<" in str(dec_c):
        dec_c = ""

    badges = []
    if dec == "ACCORD":
        badges.append(f'<span class="badge-accord">{icon("check")}{dec}</span>')
    elif dec in ("REFUSE", "REFUSE_ELIG"):
        badges.append(f'<span class="badge-refuse">{icon("x")}{dec}</span>')
    else:
        badges.append(f'<span class="badge-alerte">{icon("alert")}{dec}</span>')

    if dec_c:
        if dec_c == "VALIDE":
            badges.append(f'<span class="badge-accord">{icon("check")}{dec_c}</span>')
        elif dec_c == "REFUSE":
            badges.append(f'<span class="badge-refuse">{icon("x")}{dec_c}</span>')
        else:
            badges.append(f'<span class="badge-alerte">{dec_c.replace("_"," ")}</span>')

    statut = (f'<span class="badge-accord">{icon("check")}Traité</span>' if traite
              else f'<span class="badge-attente">{icon("clock")}En attente</span>')

    st.markdown(f"""
<div style="background:linear-gradient(135deg,#3A2700 0%,#5A3D08 60%,#2A1B00 100%);padding:18px 36px;display:flex;
            align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px 24px;
            width:100%;box-sizing:border-box;">
  <div style="color:#fff;font-size:18px;font-weight:700;display:flex;align-items:center;gap:10px;flex-shrink:0;">
    {icon("bank")} AL BARID BANK <span style="font-weight:400;opacity:0.7;">·</span> <span style="font-weight:500;">Espace Conseiller</span>
  </div>
  <div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;">
    <span style="font-family:'JetBrains Mono',monospace;color:#E8C94A;font-size:14px;
                background:rgba(255,255,255,0.08);padding:6px 14px;border-radius:6px;white-space:nowrap;">{d.get('id','')}</span>
    {''.join(badges)}
    {statut}
  </div>
</div>
""", unsafe_allow_html=True)

    st.markdown("<div style='padding:16px 36px 0;'>", unsafe_allow_html=True)
    if st.button("← Retour", key="back_dash"):
        deverrouiller_dossier(d.get("id", ""), st.session_state.get("conseiller_id", ""))
        st.session_state.pop(f"lock_done_{d.get('id', '')}", None)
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

    def _age_int(v):
        try:
            return int(float(v))
        except (TypeError, ValueError):
            return 0

    def _risque_note(n):
        s = str(n)
        if s.startswith("A"): return "Risque faible", "#1A6B3C"
        if s.startswith("B"): return "Risque modéré", "#B45309"
        return "Risque élevé", "#C0392B"

    risque_lbl, note_color = _risque_note(note)

    # ── Bloc 1 : deux cards redesignées ─────────────────────────────
    couleur_proba = "#C0392B" if proba > seuil else "#1A6B3C"
    dec_ml_color  = "#C0392B" if dec_ml == "DEFAUT" else "#1A6B3C" if dec_ml == "BON PAYEUR" else "#7A5E0E"
    note_color_bg = f"{note_color}15"
    proba_bar_w   = f"{min(proba/seuil, 1.0)*100:.1f}"

    st.markdown(f"""
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-bottom:20px;">

    <div class="c-section" style="margin-bottom:0;padding:28px 32px;">
        <div class="c-section-title">{icon("chart")}Modèle Machine Learning</div>
        <div style="display:flex;align-items:flex-end;gap:16px;margin-bottom:20px;">
        <div style="font-size:3rem;font-weight:600;font-family:'Fraunces',serif;color:{couleur_proba};line-height:1;">{proba*100:.2f}%</div>
        <div style="margin-bottom:6px;">
            <div style="font-size:12px;color:#9C8245;margin-bottom:2px;">Probabilité de défaut</div>
            <span style="background:{couleur_proba}15;color:{couleur_proba};font-size:12px;font-weight:700;padding:3px 10px;border-radius:20px;">{dec_ml}</span>
        </div>
        </div>
        <div style="background:#FBF6E9;border-radius:8px;height:6px;margin-bottom:20px;overflow:hidden;">
        <div style="height:100%;width:{proba_bar_w}%;background:linear-gradient(90deg,{couleur_proba}80,{couleur_proba});border-radius:8px;transition:width .3s;"></div>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;">
        <div style="background:#FBF6E9;border-radius:8px;padding:12px 16px;">
            <div style="font-size:11px;color:#9C8245;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:4px;">Seuil</div>
            <div style="font-size:20px;font-weight:700;color:#1A1200;font-family:'Fraunces',serif;">{seuil:.2f}</div>
        </div>
        <div style="background:#FBF6E9;border-radius:8px;padding:12px 16px;">
            <div style="font-size:11px;color:#9C8245;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:4px;">Marge</div>
            <div style="font-size:20px;font-weight:700;color:#1A1200;font-family:'Fraunces',serif;">{marge*100:.1f}%</div>
        </div>
        </div>
    </div>

    <div class="c-section" style="margin-bottom:0;padding:28px 32px;">
        <div class="c-section-title">{icon("shield")}Notation ABB officielle</div>
        <div style="display:flex;align-items:flex-end;gap:16px;margin-bottom:20px;">
        <div style="font-size:3rem;font-weight:600;font-family:'Fraunces',serif;color:{note_color};line-height:1;">{note}</div>
        <div style="margin-bottom:6px;">
            <div style="font-size:12px;color:#9C8245;margin-bottom:2px;">Score brut : {score:.1f}</div>
            <span style="background:{note_color_bg};color:{note_color};font-size:12px;font-weight:700;padding:3px 10px;border-radius:20px;">{risque_lbl}</span>
        </div>
        </div>
        <div style="background:#FBF6E9;border-radius:8px;height:6px;margin-bottom:20px;"></div>
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;">
        <div style="background:#FBF6E9;border-radius:8px;padding:12px 16px;">
            <div style="font-size:11px;color:#9C8245;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:4px;">PD-PIT</div>
            <div style="font-size:20px;font-weight:700;color:#1A1200;font-family:'Fraunces',serif;">{pd_pit:.2f}%</div>
        </div>
        <div style="background:#FBF6E9;border-radius:8px;padding:12px 16px;">
            <div style="font-size:11px;color:#9C8245;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:4px;">PD-TTC</div>
            <div style="font-size:20px;font-weight:700;color:#1A1200;font-family:'Fraunces',serif;">{pd_ttc:.2f}%</div>
        </div>
        <div style="background:#FBF6E9;border-radius:8px;padding:12px 16px;">
            <div style="font-size:11px;color:#9C8245;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:4px;">Note</div>
            <div style="font-size:20px;font-weight:700;color:{note_color};font-family:'Fraunces',serif;">{note}</div>
        </div>
        </div>
    </div>

    </div>
    """, unsafe_allow_html=True)

    # ── Bloc 2 : profil client — st.columns(3) ────────────────────────
    # Fix définitif : 3 st.markdown séparés → SVG icons ne cassent plus le parser
    def _fmt_anc(val_ans):
        v = float(val_ans or 0)
        return f"{round(v * 12)} mois" if v < 2 else f"{v:.0f} ans"

    ted           = float(d.get("ted") or 0)
    rav           = float(d.get("rav") or 0)
    age_fin       = float(d.get("age_fin") or 0)
    type_credit   = str(d.get("type_credit", "?"))
    montant       = d.get("montant", 0)
    duree         = d.get("duree", 0)
    mensualite    = d.get("mensualite", 0)
    revenu        = d.get("revenu", 0)
    csp           = str(d.get("csp", "?"))
    age_val       = _age_int(d.get("age", 0))
    anc_emp_fmt   = _fmt_anc(d.get("anc_emp"))
    anc_banc_fmt  = _fmt_anc(d.get("anc_banc"))

    ted_color     = "#C0392B" if ted > 0.40 else "#1A6B3C"
    rav_color     = "#C0392B" if rav < 1500 else "#1A6B3C"
    age_fin_color = "#C0392B" if age_fin > 65 else "#1A6B3C"
    ted_label     = "Au-delà de 40%" if ted > 0.40 else "Conforme"
    age_fin_label = "Dépassé" if age_fin > 65 else "OK"
    rav_alert_html = (
        f'<span style="font-size:11px;font-weight:600;background:#C0392B15;' +
        f'color:#C0392B;padding:2px 8px;border-radius:20px;">Insuffisant</span>'
    ) if rav < 1500 else ""

    # Titre de section autonome (div bien fermée)
    st.markdown(
        '''<div class="c-section" style="padding:20px 28px 14px;margin-bottom:0;">''' +
        '''<div class="c-section-title">Profil client complet</div></div>''',
        unsafe_allow_html=True,
    )

    # 3 colonnes natives Streamlit — chaque markdown est autonome, pas de div orpheline
    col1, col2, col3 = st.columns(3)

    _card_row = (
        "background:#FFFDF6;padding:20px 24px;"
        "border-top:1px solid rgba(201,160,32,0.12);"
        "height:100%;box-sizing:border-box;"
    )
    _lbl  = "font-size:11px;color:#9C8245;margin-bottom:2px;"
    _val  = "font-size:16px;font-weight:600;color:#1A1200;"
    _head = ("font-size:11px;font-weight:700;color:#9C8245;text-transform:uppercase;"
             "letter-spacing:0.06em;margin-bottom:16px;")

    with col1:
        st.markdown(f"""
<div style="{_card_row}border-right:1px solid rgba(201,160,32,0.2);">
  <div style="{_head}">Crédit demandé</div>
  <div style="display:flex;flex-direction:column;gap:14px;">
    <div>
      <div style="{_lbl}">Type</div>
      <div style="{_val}text-transform:capitalize;">{type_credit}</div>
    </div>
    <div>
      <div style="{_lbl}">Montant</div>
      <div style="{_val}">{montant:,.0f} MAD</div>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
      <div>
        <div style="{_lbl}">Durée</div>
        <div style="{_val}">{duree} mois</div>
      </div>
      <div>
        <div style="{_lbl}">Mensualité</div>
        <div style="{_val}">{mensualite:,.0f} MAD</div>
      </div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
<div style="{_card_row}border-right:1px solid rgba(201,160,32,0.2);">
  <div style="{_head}">Revenu &amp; charges</div>
  <div style="display:flex;flex-direction:column;gap:14px;">
    <div>
      <div style="{_lbl}">Revenu mensuel</div>
      <div style="{_val}">{revenu:,.0f} MAD</div>
    </div>
    <div>
      <div style="{_lbl}">Taux d'endettement</div>
      <div style="display:flex;align-items:center;gap:10px;">
        <div style="font-size:16px;font-weight:600;color:{ted_color};">{ted*100:.1f}%</div>
        <span style="font-size:11px;font-weight:600;background:{ted_color}15;color:{ted_color};padding:2px 8px;border-radius:20px;">{ted_label}</span>
      </div>
    </div>
    <div>
      <div style="{_lbl}">Reste à vivre</div>
      <div style="display:flex;align-items:center;gap:10px;">
        <div style="font-size:16px;font-weight:600;color:{rav_color};">{rav:,.0f} MAD</div>
        {rav_alert_html}
      </div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
<div style="{_card_row}">
  <div style="{_head}">Profil personnel</div>
  <div style="display:flex;flex-direction:column;gap:14px;">
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
      <div>
        <div style="{_lbl}">Âge</div>
        <div style="{_val}">{age_val} ans</div>
      </div>
      <div>
        <div style="{_lbl}">Âge fin crédit</div>
        <div style="display:flex;align-items:center;gap:6px;">
          <div style="font-size:16px;font-weight:600;color:{age_fin_color};">{age_fin:.0f} ans</div>
          <span style="font-size:11px;font-weight:600;background:{age_fin_color}15;color:{age_fin_color};padding:2px 8px;border-radius:20px;">{age_fin_label}</span>
        </div>
      </div>
    </div>
    <div>
      <div style="{_lbl}">CSP</div>
      <div style="font-size:15px;font-weight:600;color:#1A1200;">{csp}</div>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
      <div>
        <div style="{_lbl}">Anc. emploi</div>
        <div style="{_val}">{anc_emp_fmt}</div>
      </div>
      <div>
        <div style="{_lbl}">Anc. bancaire</div>
        <div style="{_val}">{anc_banc_fmt}</div>
      </div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)


    # ── Bloc 3 : règles BAM / suggestions ───────────────────────────
    raisons     = d.get("raisons", [])
    suggestions = d.get("suggestions", [])
    alertes     = d.get("alertes", [])

    if raisons or alertes or suggestions:
        col_r, col_s = st.columns(2)
        with col_r:
            if raisons or alertes:
                items_html = "".join(
                    f"<div style='padding:6px 0;font-size:14px;'>{icon('x')}{r}</div>" for r in raisons
                ) + "".join(
                    f"<div style='padding:6px 0;font-size:14px;'>{icon('alert')}{a}</div>" for a in alertes
                )
                st.markdown(f"""
<div class="c-section">
  <div class="c-section-title" style="color:#C0392B;">{icon("x")}Règles BAM violées</div>
  {items_html}
</div>
""", unsafe_allow_html=True)

        with col_s:
            if suggestions:
                sugg_html = ""
                _LABELS_REGLE = {
                    "R1b": "Réduire la durée (âge fin crédit)",
                    "R2":  "Réduire le montant (taux endettement)",
                    "R3":  "Réduire la mensualité (reste à vivre)",
                    "R5":  "Redéposer dans quelques mois (ancienneté)",
                }
                for s in suggestions:
                    if isinstance(s, dict):
                        regle   = s.get("regle", "")
                        options = s.get("options", [])
                        label   = _LABELS_REGLE.get(regle, regle)
                        if label:
                            sugg_html += f"<div style='font-weight:600;font-size:14px;margin-top:8px;'>{label}</div>"
                        for opt in options:
                            ok     = opt.get("ok", False)
                            ic_opt = icon("check") if ok else icon("alert")
                            typ    = opt.get("type", "")
                            if typ == "reduire_duree":
                                lbl    = f"Réduire à {opt.get('dmax',0)} mois"
                                detail = f"Nouvelle mensualité : {opt.get('mensualite',0):,.0f} MAD — TED : {opt.get('taux',0)*100:.1f}%"
                            elif typ == "reduire_montant":
                                lbl    = f"Montant max : {opt.get('mont_max',0):,.0f} MAD"
                                detail = f"Sur {opt.get('dmax',0)} mois — Mensualité : {opt.get('mensualite',0):,.0f} MAD"
                            elif typ == "reduire_mensualite":
                                lbl    = f"Réduire de {opt.get('deficit',0):,.0f} MAD"
                                detail = f"Montant cible : {opt.get('mont_cible',0):,.0f} MAD"
                            elif typ == "redeposer":
                                lbl    = f"Redéposer dans {opt.get('mois',0)} mois"
                                detail = "Attendre d'atteindre 1 an d'ancienneté emploi"
                            else:
                                lbl    = opt.get("label", typ)
                                detail = opt.get("detail", "")
                            sugg_html += f"<div style='padding:4px 0;font-size:14px;'>{ic_opt}{lbl}</div>"
                            if detail:
                                sugg_html += f"<div style='font-size:12px;color:#9C8245;margin-left:24px;'>{detail}</div>"
                    else:
                        sugg_html += f"<div style='padding:4px 0;font-size:14px;'>→ {s}</div>"
                st.markdown(f"""
<div class="c-section">
  <div class="c-section-title" style="color:#1A6B3C;">{icon("check")}Suggestions d'amélioration</div>
  {sugg_html}
</div>
""", unsafe_allow_html=True)

    # ── Bloc 4 : positionnement BI dans le portefeuille ─────────────
    if PLOTLY_OK and proba > 0:
        if proba < 0.30:
            risque_txt, risque_color, risque_bg = "Risque faible", "#1A6B3C", "#E9F7EF"
        elif proba < 0.60:
            risque_txt, risque_color, risque_bg = "Risque modéré", "#B45309", "#FEF3DC"
        else:
            risque_txt, risque_color, risque_bg = "Risque élevé", "#C0392B", "#FBE7E3"

        st.markdown(f"""
<div class="c-section">
  <div class="c-section-title">{icon("chart")}Positionnement dans le portefeuille</div>
  <div style="background:{risque_bg};border-radius:8px;padding:10px 16px;margin-bottom:18px;
              display:inline-block;font-size:15px;font-weight:700;color:{risque_color};">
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

            with c1:
                fig_gauge = go.Figure(go.Indicator(
                    mode="gauge+number+delta",
                    value=proba * 100,
                    title={"text": "Probabilité défaut ML", "font": {"size": 13, "family": "Inter"}},
                    number={"suffix": "%", "font": {"size": 24, "family": "Inter"}},
                    delta={"reference": seuil * 100,
                           "decreasing": {"color": "#1A6B3C"},
                           "increasing": {"color": "#C0392B"}},
                    gauge={
                        "axis": {"range": [0, 100], "tickwidth": 1},
                        "bar": {"color": "#C0392B" if proba > seuil else "#1A6B3C", "thickness": 0.3},
                        "steps": [
                            {"range": [0, 40], "color": "#E9F7EF"},
                            {"range": [40, 56], "color": "#FEF3DC"},
                            {"range": [56, 100], "color": "#FBE7E3"},
                        ],
                        "threshold": {"line": {"color": "#B45309", "width": 3}, "thickness": 0.75, "value": seuil * 100},
                    },
                ))
                fig_gauge.update_layout(height=250, margin=dict(t=40, b=10, l=20, r=20), paper_bgcolor="#FFFDF6")
                st.plotly_chart(fig_gauge, use_container_width=True)

            with c2:
                probas_port = [x.get("proba_ml", 0) * 100 for x in tous_dossiers if x.get("proba_ml", 0) > 0]
                if probas_port:
                    fig_hist = go.Figure()
                    fig_hist.add_trace(go.Histogram(x=probas_port, nbinsx=10, marker_color="#E8C94A", opacity=0.8))
                    fig_hist.add_vline(x=proba * 100, line_color="#C0392B", line_width=2,
                                       annotation_text="Ce client", annotation_position="top")
                    fig_hist.add_vline(x=seuil * 100, line_color="#B45309", line_width=1, line_dash="dash",
                                       annotation_text="Seuil", annotation_position="top right")
                    fig_hist.update_layout(
                        title=dict(text="Position vs portefeuille", font=dict(size=13, family="Inter")),
                        xaxis_title="Probabilité défaut (%)", yaxis_title="Nb dossiers",
                        height=250, margin=dict(t=40, b=40, l=10, r=10),
                        paper_bgcolor="#FFFDF6", plot_bgcolor="#FFFDF6", showlegend=False,
                        font=dict(family="Inter", size=11),
                    )
                    st.plotly_chart(fig_hist, use_container_width=True)

            with c3:
                def moy(champ):
                    vals = [x.get(champ, 0) for x in tous_dossiers if x.get(champ, 0) and x.get(champ, 0) < 999]
                    return sum(vals) / len(vals) if vals else 1

                moy_ted, moy_anc_emp = moy("ted") * 100, moy("anc_emp")
                moy_anc_banc, moy_age = moy("anc_banc"), moy("age")

                def ratio(val, moyenne):
                    return round((val or 0) / moyenne * 100, 1) if moyenne else 0

                categories = ["TED", "Anc. emploi", "Anc. bancaire", "Âge"]
                client_vals = [
                    ratio(d.get("ted", 0) * 100, moy_ted),
                    ratio(d.get("anc_emp", 0), moy_anc_emp),
                    ratio(d.get("anc_banc", 0), moy_anc_banc),
                    ratio(d.get("age", 0), moy_age),
                ]
                fig_radar = go.Figure()
                fig_radar.add_trace(go.Scatterpolar(
                    r=[100, 100, 100, 100, 100], theta=categories + [categories[0]],
                    fill="toself", fillcolor="rgba(184,168,120,0.15)",
                    line=dict(color="#B8A878", width=1, dash="dash"), name="Moyenne",
                ))
                fig_radar.add_trace(go.Scatterpolar(
                    r=client_vals + [client_vals[0]], theta=categories + [categories[0]],
                    fill="toself",
                    fillcolor="rgba(139,109,0,0.15)" if proba <= seuil else "rgba(192,57,43,0.15)",
                    line=dict(color="#C9A020" if proba <= seuil else "#C0392B", width=2), name="Client",
                ))
                fig_radar.update_layout(
                    title=dict(text="Profil vs moyenne", font=dict(size=13, family="Inter")),
                    polar=dict(radialaxis=dict(visible=True, range=[0, 200])),
                    height=250, margin=dict(t=40, b=10, l=20, r=20),
                    paper_bgcolor="#FFFDF6", showlegend=False, font=dict(family="Inter", size=10),
                )
                st.plotly_chart(fig_radar, use_container_width=True)

            probas_port_all = [x.get("proba_ml", 0) * 100 for x in tous_dossiers if x.get("proba_ml", 0) > 0]
            if probas_port_all:
                rang = sum(1 for p in probas_port_all if p <= proba * 100)
                pct  = round(rang / len(probas_port_all) * 100)
                col  = "#C0392B" if pct > 70 else "#B45309" if pct > 40 else "#1A6B3C"
                st.markdown(f"""
<div style="background:#FFFBF0;border:1px solid rgba(201,160,32,0.25);border-radius:8px;
            padding:12px 16px;font-size:14px;color:{col};margin-top:8px;">
    {icon("pin")}Ce client est dans le <b>top {100-pct}%</b> des risques du portefeuille.
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  ONGLET 2 — SHAP
# ══════════════════════════════════════════════════════════════════════
def _tab_shap(d: dict):
    shap_vars = d.get("shap_vars", [])
    decision  = d.get("decision", "")
    detail    = d.get("detail", "")

    if not shap_vars:
        raisons = d.get("raisons", [])
        raisons_html = "".join(
            f"<div style='padding:6px 0;font-size:14px;'>{icon('x')}{r}</div>" for r in raisons
        )
        st.markdown(f"""
<div class="c-section" style="background:#FEF3DC;border-color:#F5C97A;">
  <div class="c-section-title" style="color:#B45309;border-color:#F5C97A;">
    {icon("search")}Synthèse IA — Refus éligibilité
  </div>
  <div style="font-size:14px;color:#1A1200;">
    Ce dossier n'a pas atteint l'étape de scoring ML.<br>
    <b>Motif(s) d'exclusion BAM/ABB :</b>
  </div>
  {raisons_html}
</div>
""", unsafe_allow_html=True)
        if not raisons:
            st.info("Pas de données SHAP pour ce dossier.")
        return

    risques     = sorted([v for v in shap_vars if v.get("direction") == "RISQUE"], key=lambda x: abs(x.get("shap_value", 0)), reverse=True)
    protecteurs = sorted([v for v in shap_vars if v.get("direction") == "PROTECTEUR"], key=lambda x: abs(x.get("shap_value", 0)), reverse=True)
    top_risques, top_protecteurs = risques[:3], protecteurs[:2]

    if decision == "ACCORD":
        border, bg, tc, ic_name, titre = "#1A6B3C", "#E9F7EF", "#1A6B3C", "check", "Synthèse IA — Profil favorable"
    elif decision in ("REFUSE", "REFUSE_ELIG"):
        border, bg, tc, ic_name, titre = "#C0392B", "#FBE7E3", "#C0392B", "x", "Synthèse IA — Risque détecté"
    else:
        border, bg, tc, ic_name, titre = "#B45309", "#FEF3DC", "#B45309", "alert", "Synthèse IA — Profil à surveiller"

    lignes_risque = "".join(
        f"<div style='margin:6px 0;font-size:14px;'>{icon('x')}<b>{i}. {_nom(v.get('feature','?'))}</b> "
        f"<span style='color:#C0392B;font-size:13px;'>(impact +{abs(v.get('shap_value',0)):.3f})</span></div>"
        for i, v in enumerate(top_risques, 1)
    )
    lignes_prot = "".join(
        f"<div style='margin:6px 0;font-size:14px;'>{icon('check')}<b>{_nom(v.get('feature','?'))}</b> "
        f"<span style='color:#1A6B3C;font-size:13px;'>(impact -{abs(v.get('shap_value',0)):.3f})</span></div>"
        for v in top_protecteurs
    )
    detail_html = (
        f"<div style='font-size:13px;color:#7A5E0E;margin-top:12px;border-top:1px solid rgba(201,160,32,0.25);"
        f"padding-top:10px;'>{detail}</div>"
    ) if detail else ""

    bloc_risque = (
        f"<div style='font-size:13px;color:#7A5E0E;font-weight:600;margin-bottom:6px;'>Principaux facteurs de risque</div>"
        f"{lignes_risque}"
    ) if lignes_risque else ""

    bloc_prot = (
        f"<div style='font-size:13px;color:#7A5E0E;font-weight:600;margin:12px 0 6px;'>Facteurs protecteurs</div>"
        f"{lignes_prot}"
    ) if lignes_prot else ""

    st.markdown(f"""
<div class="c-section" style="background:{bg};border-color:{border};">
  <div class="c-section-title" style="color:{tc};border-color:rgba(0,0,0,0.08);">{icon(ic_name)}{titre}</div>
  {bloc_risque}
  {bloc_prot}
  {detail_html}
</div>
""", unsafe_allow_html=True)

    features = [_nom(v.get("feature", "?")) for v in shap_vars]
    values   = [v.get("shap_value", 0) for v in shap_vars]
    colors   = ["#C0392B" if v > 0 else "#1A6B3C" for v in values]
    labels   = [f"RISQUE {v:+.4f}" if v > 0 else f"PROTECTEUR {v:+.4f}" for v in values]

    if PLOTLY_OK:
        # Labels courts pour éviter la coupure Plotly
        labels_courts = ["RISQUE" if v > 0 else "PROT." for v in values]

        fig = go.Figure(go.Bar(
            x=values, y=features, orientation="h",
            marker_color=colors, text=labels_courts, textposition="auto",
        ))
        fig.update_layout(
            title=dict(text="Impact de chaque variable sur la décision", font=dict(size=14, family="Inter")),
            xaxis_title="Impact SHAP (positif = RISQUE, négatif = PROTECTEUR)",
            height=max(350, len(features) * 52),
            plot_bgcolor="#FFFDF6", paper_bgcolor="#FFFDF6",
            margin=dict(l=10, r=20, t=48, b=10),
            font=dict(family="Inter", size=13),
            xaxis=dict(zeroline=True, zerolinecolor="#1A1200", zerolinewidth=1.5, gridcolor="#EDE6D3"),
        )
        st.plotly_chart(fig, use_container_width=True)

        # Tableau récap sous le graphe
        st.markdown(f"""
<div class="c-section" style="margin-top:0;">
  <div class="c-section-title">{icon("search")}Détail des impacts</div>
</div>
""", unsafe_allow_html=True)
        h = st.columns([3, 1.5, 1.5])
        h[0].markdown("**Variable**"); h[1].markdown("**Impact**"); h[2].markdown("**Sens**")
        for feat, val in zip(features, values):
            c1, c2, c3 = st.columns([3, 1.5, 1.5])
            c1.write(feat); c2.write(f"{val:+.4f}")
            c3.markdown(
                f'<span class="{"shap-risque" if val>0 else "shap-protecteur"}">{"RISQUE" if val>0 else "PROTECTEUR"}</span>',
                unsafe_allow_html=True,
            )




# ══════════════════════════════════════════════════════════════════════
#  ONGLET 3 — DOCUMENTS
# ══════════════════════════════════════════════════════════════════════
def _tab_documents(d: dict):
    dossier_id = d.get("id", "")

    try:
        from core.ocr_handler import lire_fichiers_dossier, extraire_texte_ocr
        fichiers = lire_fichiers_dossier(dossier_id) or []
    except Exception:
        fichiers = []

    if not fichiers:
        base_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared", "uploads", dossier_id)
        if os.path.exists(base_path):
            for nom_f in os.listdir(base_path):
                chemin = os.path.join(base_path, nom_f)
                fichiers.append({"nom": nom_f, "chemin": chemin, "type_doc": "Document", "confiance": None, "texte": ""})

    if not fichiers:
        st.info("Aucun document déposé par le client pour ce dossier.")
        return

    st.markdown(f"<div style='font-size:15px;font-weight:600;margin-bottom:16px;'>{len(fichiers)} document(s) reçu(s)</div>", unsafe_allow_html=True)

    documents_attendus = {"CIN": False, "Bulletin de salaire": 0, "Attestation de travail": False, "Relevé de compte": False}

    for f in fichiers:
        nom_f, type_f = f.get("nom", "Fichier"), f.get("type_doc", "Document")
        conf, texte, chemin = 0, f.get("texte", ""), f.get("chemin", "")

        if not chemin and nom_f and nom_f != "manifest.json":
            chemin = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared", "uploads", dossier_id, nom_f)

        ocr_data = {}
        type_reclasse = False
        if chemin and os.path.exists(chemin):
            try:
                ocr_data = extraire_texte_ocr(chemin)
                conf_raw = ocr_data.get("confiance", 0)
                conf = conf_raw * 100 if conf_raw <= 1 else conf_raw
                texte = ocr_data.get("texte", texte)
                type_manifest, type_ocr = f.get("type_doc", "Document"), ocr_data.get("type_doc", "")
                # FIX (complétude bloquée à 25% malgré un relevé bien fourni) :
                # le type déclaré au moment de l'upload (type_manifest) pouvait être
                # erroné (ex: mauvaise case cliquée côté client) et l'ancienne logique
                # lui donnait systématiquement la priorité sur l'OCR. Le classifieur
                # OCR est désormais fiable (motifs à limite de mot + score, cf.
                # core/ocr_handler._detecter_type_doc) : on lui fait confiance en
                # priorité, et on ne retombe sur le type déclaré que si l'OCR n'a rien
                # détecté de spécifique. En cas de désaccord, on le signale au
                # conseiller au lieu de masquer l'écart.
                type_reclasse = False
                if type_ocr and type_ocr not in ("Document", "inconnu", ""):
                    type_f = type_ocr
                    if type_manifest not in ("Document", "inconnu", "") and type_manifest != type_ocr:
                        type_reclasse = True
                elif type_manifest not in ("Document", "inconnu", ""):
                    type_f = type_manifest
            except Exception:
                pass

        if type_f == "CIN": documents_attendus["CIN"] = True
        elif type_f == "Bulletin de salaire": documents_attendus["Bulletin de salaire"] += 1
        elif type_f == "Attestation de travail": documents_attendus["Attestation de travail"] = True
        elif type_f == "Relevé de compte": documents_attendus["Relevé de compte"] = True

        color_conf  = "#1A6B3C" if conf > 60 else "#B45309"
        nom_f_s     = str(nom_f)
        type_f_s    = str(type_f)
        reclasse_html = (
            f"<div style='font-size:12px;color:#8B6D00;background:#FBF1D9;display:inline-block;"
            f"padding:2px 10px;border-radius:20px;margin-top:8px;'>"
            f"{icon('refresh')}Type déclaré « {type_manifest} » reclassé automatiquement « {type_f_s} » d'après le contenu OCR</div>"
        ) if type_reclasse else ""
        st.markdown(f"""
<div class="c-section" style="padding:18px 22px;">
  <div style="display:flex;justify-content:space-between;align-items:center;">
    <div style='font-size:15px;font-weight:600;'>{nom_f_s} <span style='color:#7A5E0E;font-weight:400;'>— {type_f_s}</span></div>
    <div style='color:{color_conf};font-size:13px;font-weight:600;'>Confiance OCR : {conf:.0f}%</div>
  </div>
  {reclasse_html}
</div>
""", unsafe_allow_html=True)

        if chemin and os.path.exists(chemin):
            ext = chemin.lower().split(".")[-1]
            if ext in ("png", "jpg", "jpeg", "webp"):
                col_img, _ = st.columns([2, 3])
                with col_img:
                    st.image(chemin, caption=nom_f, use_container_width=True)
            elif ext == "pdf":
                with open(chemin, "rb") as fobj:
                    st.download_button(f"Télécharger {nom_f}", data=fobj.read(), file_name=nom_f, mime="application/pdf", key=f"dl_{nom_f}")

        champs = ocr_data.get("champs_metier") or ocr_data.get("champs") or {}
        if champs:
            labels = {
                "salaire_net": "Salaire net", "employeur": "Employeur",
                "date_bulletin": "Date bulletin", "numero_cin": "Numéro CIN",
                "date_naissance": "Date naissance", "solde": "Solde", "poste": "Poste",
            }
            champs_html = "".join(
                f"<div style='font-size:14px;padding:3px 0;'><b>{labels.get(cle, cle)}</b> : {valeur}</div>"
                for cle, valeur in champs.items()
            )
            st.markdown(
                f"<div style='font-size:13px;font-weight:600;color:#7A5E0E;margin-top:14px;'>Informations extraites</div>"
                f"{champs_html}",
                unsafe_allow_html=True,
            )

        incoherences = ocr_data.get("incoherences", [])
        if incoherences:
            inc_html = "".join(
                f"<div style='font-size:13px;padding:3px 0;'>— {inc['champ']} : déclaré {inc['declare']} / document {inc['document']} (écart {inc['ecart']})</div>"
                for inc in incoherences
            )
            st.markdown(
                f"<div style='color:#C0392B;font-weight:600;font-size:14px;margin-top:10px;'>{icon('alert')}Incohérences documentaires détectées</div>"
                f"{inc_html}",
                unsafe_allow_html=True,
            )

        if texte and texte.strip():
            with st.expander(f"Texte extrait — {nom_f}"):
                st.code(texte, language=None)

    score_val = sum([
        25 if documents_attendus["CIN"] else 0,
        25 if documents_attendus["Bulletin de salaire"] >= 3 else 0,
        25 if documents_attendus["Attestation de travail"] else 0,
        25 if documents_attendus["Relevé de compte"] else 0,
    ])
    st.markdown(f"""
<div class="c-section">
  <div class="c-section-title">{icon("file")}Vérification du dossier</div>
</div>
""", unsafe_allow_html=True)
    st.progress(score_val / 100)
    st.metric("Complétude dossier", f"{score_val}%")
    if score_val == 100:
        st.success("Dossier documentaire complet")
    else:
        st.warning("Certaines pièces justificatives sont manquantes")


# ══════════════════════════════════════════════════════════════════════
#  ONGLET 4 — CONVERSATION
# ══════════════════════════════════════════════════════════════════════
def _tab_conversation(d: dict):
    messages = d.get("messages_chat", [])
    if not messages:
        st.info("Pas d'historique de conversation pour ce dossier.")
        return

    n_client = sum(1 for m in messages if m.get("role") == "user")
    n_bot    = sum(1 for m in messages if m.get("role") == "assistant")

    msgs_html = ""
    for m in messages:
        content, role, heure = m.get("content", ""), m.get("role", "user"), m.get("time", "")
        if role == "assistant":
            msgs_html += f"""
<div style="display:flex;flex-direction:column;align-items:flex-start;margin-bottom:12px;">
  <div class="cc-bot">{content}</div>
  <div class="cc-time">{heure}</div>
</div>"""
        else:
            msgs_html += f"""
<div style="display:flex;flex-direction:column;align-items:flex-end;margin-bottom:12px;">
  <div class="cc-user">{content}</div>
  <div class="cc-time" style="text-align:right;">{heure}</div>
</div>"""

    st.markdown(f"""
<div class="c-section">
  <div class="c-section-title" style="justify-content:space-between;">
    <span style="display:flex;align-items:center;gap:10px;">{icon("chat")}Conversation client</span>
    <span style="font-size:12px;font-weight:600;color:#7A5E0E;border:none;">
      {n_client} message(s) client &nbsp;·&nbsp; {n_bot} réponse(s) bot
    </span>
  </div>
  {msgs_html}
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  ONGLET 5 — DÉCISION CONSEILLER
# ══════════════════════════════════════════════════════════════════════
def _tab_decision(d: dict):
    dossier_id    = d.get("id", "")
    dec_actuelle  = d.get("decision_conseiller", "")
    note_actuelle = d.get("note_interne", "")
    traite        = d.get("traite", False)
    decision_ia   = d.get("decision", "")

    if dec_actuelle and "<" in str(dec_actuelle):
        dec_actuelle = ""

    if traite and dec_actuelle:
        dec_colors = {"VALIDE": "#1A6B3C", "REFUSE": "#C0392B", "EN_ATTENTE": "#8B6D00"}
        c = dec_colors.get(dec_actuelle, "#1A1200")
        note_html = f"<div style='font-size:14px;color:#1A1200;margin-top:10px;'>{note_actuelle}</div>" if note_actuelle else ""
        conseiller_nom = str(st.session_state.get("conseiller_nom", "?"))
        st.markdown(f"""
<div class="c-section" style="background:#FFFBF0;">
  <div style="font-size:13px;color:#7A5E0E;margin-bottom:6px;">Décision enregistrée le {d.get('date','')}</div>
  <div style="font-size:1.8rem;font-weight:600;font-family:'Fraunces',serif;color:{c};">{dec_actuelle}</div>
  {note_html}
  <div style='font-size:13px;color:#7A5E0E;margin-top:8px;'>Traité par : {conseiller_nom}</div>
</div>
""", unsafe_allow_html=True)

    sub_lbl = ("font-size:12px;font-weight:600;color:#7A5E0E;text-transform:uppercase;"
               "letter-spacing:0.04em;margin:18px 0 8px;")

    # Variables extraites pour la card résumé
    montant_r    = d.get("montant", 0)
    duree_r      = d.get("duree", 0)
    revenu_r     = d.get("revenu", 0)

    st.markdown(f"""
<div class="c-section">
  <div class="c-section-title">{icon("file")}Résumé du dossier</div>
  <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:16px;">
    <div><div style="font-size:12px;color:#7A5E0E;margin-bottom:3px;">Recommandation IA</div><div style="font-size:15px;font-weight:700;color:#1A1200;">{decision_ia}</div></div>
    <div><div style="font-size:12px;color:#7A5E0E;margin-bottom:3px;">Montant</div><div style="font-size:15px;font-weight:700;color:#1A1200;">{montant_r:,.0f} MAD</div></div>
    <div><div style="font-size:12px;color:#7A5E0E;margin-bottom:3px;">Durée</div><div style="font-size:15px;font-weight:700;color:#1A1200;">{duree_r} mois</div></div>
    <div><div style="font-size:12px;color:#7A5E0E;margin-bottom:3px;">Revenu</div><div style="font-size:15px;font-weight:700;color:#1A1200;">{revenu_r:,.0f} MAD</div></div>
  </div>
</div>
""", unsafe_allow_html=True)

    st.markdown(f"""
<div class="c-section">
  <div class="c-section-title">{icon("scale")}Décision conseiller</div>
  <div style="{sub_lbl}margin-top:0;">Informations complémentaires</div>
</div>
""", unsafe_allow_html=True)

    note   = st.text_area("Note interne", value=note_actuelle, placeholder="Observations du conseiller...", height=100)
    rappel = st.text_input("Heure de rappel client (optionnel)", value=d.get("rappel_heure", ""), placeholder="ex: 14h30")

    st.markdown(f"<div style='{sub_lbl}'>Motif (si refus ou mise en attente)</div>", unsafe_allow_html=True)
    motif_refus   = st.selectbox("Motif si refus", ["", "Endettement excessif", "Historique de crédit défavorable", "Documents incomplets", "Incohérence déclarative", "Autre"])
    motif_attente = st.selectbox("Motif si mise en attente", ["", "Documents manquants", "Validation superviseur", "Rappel client", "Vérification complémentaire"])

    st.markdown(f"<div style='{sub_lbl}'>Action à effectuer</div>", unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)
    valider  = col1.button("Valider",           use_container_width=True)
    refuser  = col2.button("Refuser",           use_container_width=True)
    attente  = col3.button("Mettre en attente", use_container_width=True)
    escalade = col4.button("Escalader",         use_container_width=True)

    decision_choisie, motif_final = None, ""
    if valider:
        decision_choisie = "VALIDE"
    elif refuser:
        if not motif_refus:
            st.warning("Veuillez sélectionner un motif de refus.")
            st.stop()
        decision_choisie, motif_final = "REFUSE", motif_refus
    elif attente:
        if not motif_attente:
            st.warning("Veuillez sélectionner un motif de mise en attente.")
            st.stop()
        decision_choisie, motif_final = "EN_ATTENTE", motif_attente

    mapping_ia = {"ACCORD": "VALIDE", "REFUSE": "REFUSE", "ALERTE": "EN_ATTENTE"}

    if "show_escalade" not in st.session_state:
        st.session_state.show_escalade = False
    if escalade:
        st.session_state.show_escalade = True

    if st.session_state.show_escalade:
        st.markdown(f"<div style='{sub_lbl}'>Escalade au superviseur</div>", unsafe_allow_html=True)
        motif_esc = st.selectbox("Motif d'escalade", ["", "Désaccord avec l'IA", "Marge trop faible", "Dossier sensible", "Montant élevé", "Autre"], key="motif_escalade")
        motif_autre = ""
        if motif_esc == "Autre":
            motif_autre = st.text_area("Préciser le motif", placeholder="Ex: suspicion fraude documentaire...", key="motif_autre_esc")
        if st.button("Confirmer l'escalade", key="confirm_esc"):
            if not motif_esc:
                st.warning("Veuillez choisir un motif.")
            else:
                try:
                    escalader_dossier(dossier_id=dossier_id, motif=motif_autre if motif_esc == "Autre" else motif_esc, conseiller=st.session_state.get("conseiller_nom", "?"))
                    ajouter_action(dossier_id=dossier_id, action="ESCALADE", conseiller=st.session_state.get("conseiller_nom", "?"), motif=motif_autre if motif_esc == "Autre" else motif_esc)
                    st.session_state.dossier_ouvert["escalade"] = True
                    st.session_state.show_escalade = False
                    st.success("Dossier escaladé au superviseur")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erreur : {e}")

    if d.get("escalade"):
        st.markdown(f"""
<div style="background:#FEF3DC;border-left:4px solid #B45309;border-radius:8px;padding:14px 18px;margin-top:16px;">
  <div style="font-size:14px;font-weight:600;color:#B45309;">{icon("trending-up")}Dossier escaladé au superviseur</div>
  <div style="font-size:13px;color:#7A5E0E;margin-top:4px;">
    Par : {d.get('escalade_par','')} · Le : {d.get('escalade_date','')} · Motif : {d.get('escalade_motif','')}
  </div>
</div>
""", unsafe_allow_html=True)

    if decision_choisie:
        decision_ia_norm = mapping_ia.get(decision_ia, "")
        if decision_ia_norm and decision_ia_norm != decision_choisie:
            st.warning("Cette décision contredit la recommandation IA. Une justification est fortement recommandée.")
        try:
            note_complete = f"[{motif_final}] {note}" if motif_final else note
            mettre_a_jour_dossier(dossier_id=dossier_id, updates={
                "decision_conseiller": decision_choisie, "note_interne": note_complete,
                "rappel_heure": rappel, "traite": True,
                "conseiller_id": st.session_state.get("conseiller_id", ""),
            })
            ajouter_action(dossier_id=dossier_id, action=decision_choisie, conseiller=st.session_state.get("conseiller_nom", "?"), motif=motif_final or note[:60] if (motif_final or note) else "")
            st.session_state.dossier_ouvert["decision_conseiller"] = decision_choisie
            st.session_state.dossier_ouvert["note_interne"] = note_complete
            st.session_state.dossier_ouvert["traite"] = True
            st.success(f"Décision {decision_choisie} enregistrée avec succès.")
            st.rerun()
        except Exception as e:
            st.error(f"Erreur lors de l'enregistrement : {e}")

    historique = d.get("historique_actions", [])
    if historique:
        couleurs = {"VALIDE": "#1A6B3C", "REFUSE": "#C0392B", "EN_ATTENTE": "#8B6D00", "ESCALADE": "#B45309"}
        icones   = {"VALIDE": "check", "REFUSE": "x", "EN_ATTENTE": "clock", "ESCALADE": "trending-up"}
        items_hist = ""
        for h in reversed(historique):
            action, motif_h, ts, cons = h.get("action", ""), h.get("motif", ""), h.get("timestamp", ""), h.get("conseiller", "")
            c_h  = couleurs.get(action, "#1A1200")
            ic_h = icones.get(action, "info")
            items_hist += f"""
<div style="border-left:3px solid {c_h};padding:10px 16px;margin-bottom:10px;background:#FFFBF0;border-radius:0 8px 8px 0;">
  <div style="display:flex;justify-content:space-between;align-items:center;">
    <span style="font-weight:600;color:{c_h};font-size:14px;">{icon(ic_h)}{action}</span>
    <span style="font-size:12px;color:#9C8245;">{ts}</span>
  </div>
  <div style="font-size:13px;color:#7A5E0E;margin-top:4px;">
    {cons}{" · " + motif_h if motif_h else ""}
  </div>
</div>"""
        st.markdown(f"""
<div class="c-section">
  <div class="c-section-title">{icon("clock")}Historique des actions</div>
  {items_hist}
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  ONGLET 6 — TIMELINE
# ══════════════════════════════════════════════════════════════════════
def _tab_timeline(d: dict):
    historique = d.get("historique_actions", [])
    events = []
    if d.get("timestamp"):
        events.append({"timestamp": d.get("timestamp"), "icon": "folder", "title": "Dossier créé", "detail": f"Dossier {d.get('id', '')}"})

    icons_map = {"VALIDE": "check", "REFUSE": "x", "EN_ATTENTE": "clock", "ESCALADE": "trending-up"}
    for h in historique:
        action, cons, motif, ts = h.get("action", ""), h.get("conseiller", ""), h.get("motif", ""), h.get("timestamp", "")
        events.append({"timestamp": ts, "icon": icons_map.get(action, "info"), "title": action, "detail": f"{cons} · {motif}" if motif else cons})

    events = sorted(events, key=lambda x: x["timestamp"])

    events_html = "".join(f"""
<div style="border-left:3px solid #C9A020;margin-left:12px;padding-left:18px;padding-bottom:20px;">
  <div style="font-size:14px;font-weight:600;color:#1A1200;">{icon(ev['icon'])}{ev['title']}</div>
  <div style="font-size:13px;color:#7A5E0E;margin-top:3px;">{ev['detail']}</div>
  <div style="font-size:12px;color:#9C8245;margin-top:4px;">{ev['timestamp']}</div>
</div>""" for ev in events)

    st.markdown(f"""
<div class="c-section">
  <div class="c-section-title">{icon("calendar")}Timeline dossier</div>
  {events_html}
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  PAGE PRINCIPALE
# ══════════════════════════════════════════════════════════════════════
def page_dossier():
    d = st.session_state.get("dossier_ouvert")
    if not d:
        st.session_state.page_c = "dashboard"
        st.rerun()
        return

    dossier_id = d.get("id", "")
    try:
        tous = charger_dossiers() or []
        frais = next((x for x in tous if x.get("id") == dossier_id), None)
        if frais:
            d = frais
            st.session_state.dossier_ouvert = frais
    except Exception:
        pass

    conseiller_id = st.session_state.get("conseiller_id", "default")
    verrou_actuel = lire_verrou(dossier_id)
    deja_le_mien  = verrou_actuel.get("conseiller_id") == conseiller_id

    if not st.session_state.get(f"lock_done_{dossier_id}") or not deja_le_mien:
        ok, lock = verrouiller_dossier(
            dossier_id=dossier_id,
            conseiller_id=conseiller_id,
            conseiller_nom=st.session_state.get("conseiller_nom", "Conseiller"),
        )
        if not ok:
            conseiller_verrou = str(lock.get("conseiller_nom", "?"))
            st.markdown(f"""
<div style="background:#FBE7E3;border:1px solid #C0392B;border-radius:8px;
            padding:14px 18px;color:#C0392B;font-size:14px;font-weight:600;">
    {icon("lock")} Dossier déjà ouvert par <b>{conseiller_verrou}</b>
</div>
""", unsafe_allow_html=True)
            if st.button("Prendre la main"):
                forcer_verrou(dossier_id, conseiller_id, st.session_state.get("conseiller_nom", ""))
                st.session_state[f"lock_done_{dossier_id}"] = True
                st.rerun()
            st.stop()
        st.session_state[f"lock_done_{dossier_id}"] = True

    _header(d)

    label_dec = f"Décision{' (traité)' if d.get('traite') else ''}"
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "Scoring", "Explication SHAP", "Documents", "Conversation", label_dec, "Timeline",
    ])

    with tab1: _tab_scoring(d)
    with tab2: _tab_shap(d)
    with tab3: _tab_documents(d)
    with tab4: _tab_conversation(d)
    with tab5: _tab_decision(d)
    with tab6: _tab_timeline(d)