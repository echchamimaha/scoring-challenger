"""
pages/page_eligibilite.py — Formulaire nouveau client + démos
Boutons bien séparés, pas de chevauchement
"""
import random, streamlit as st
from ui.translations  import t
from ui.components    import render_header, render_chat_panel
from ui.helpers       import repondre_chat
from core.scoring_pipeline import executer_scoring_complet
from core.shared_store     import sauvegarder_dossier

# ══════════════════════════════════════════════════════════════════
# RÉFÉRENTIEL 50 PROFESSIONS — COD_ → (csp_abb, prof_immo, prof_conso, act_conso)
# Format : (code, label_fr, (csp_abb, prof_immo, prof_conso, act_conso))
# "__SEP_Gx" = séparateur visuel non sélectionnable
# ══════════════════════════════════════════════════════════════════
_PROF_OPTIONS = [
    # Header
    ("",         "── Choisir une profession ──────────────────────"),
    # ── Groupe 1 — Secteur privé ─────────────────────────────────
    ("__SEP_G1", "── Secteur privé (Groupe 1) ────────────────────"),
    ("COD_0707", "Commerçant"),
    ("COD_0404", "Employé Grandes entreprises"),
    ("COD_0405", "Employé PME / PMI"),
    ("COD_0504", "Agent Grandes entreprises privé"),
    ("COD_0505", "Agent PME / PMI"),
    ("COD_0604", "Ouvrier Grandes entreprises"),
    ("COD_0605", "Ouvrier PME / PMI"),
    # ── Groupe 2 — Secteur mixte / Indépendants ──────────────────
    ("__SEP_G2", "── Secteur mixte / Indépendants (Groupe 2) ─────"),
    ("COD_0204", "Cadre Supérieur Grandes entreprises"),
    ("COD_0205", "Cadre Supérieur PME / PMI"),
    ("COD_0201", "Cadre Supérieur Ministères & Admin."),
    ("COD_0203", "Cadre Supérieur Commune & Collectivité"),
    ("COD_0202", "Cadre Supérieur Office & Établissements"),
    ("COD_0304", "Cadre moyen Grandes entreprises"),
    ("COD_0305", "Cadre moyen PME / PMI"),
    ("COD_0303", "Cadre moyen Commune & Collectivité"),
    ("COD_0888", "Militaires (BANK) — taux max 20%"),
    ("COD_0503", "Agent Communes & Collectivités"),
    ("COD_0601", "Ouvrier Ministères & Administration"),
    ("COD_0603", "Ouvrier Communes & Collectivités"),
    ("COD_0600", "Professions libérales"),
    ("COD_0800", "Artisan"),
    ("COD_0900", "Propriétaire & Administrateur"),
    ("COD_1000", "Gérant non propriétaire"),
    ("COD_0700", "Notaire"),
    ("COD_2308", "Agriculteur Indépendant"),
    ("COD_2500", "Sans profession / Rentier"),
    ("COD_2408", "Artiste / Créateur Indépendant"),
    ("COD_0104", "Haut Responsable Grandes entreprises"),
    ("COD_0101", "Haut Responsable Ministères & Admin."),
    ("COD_0102", "Haut Responsable Office & Établissements"),
    ("COD_0105", "Haut Responsable PME / PMI"),
    ("COD_P062", "Financier"),
    ("COD_2208", "Intermédiaire Indépendant"),
    ("COD_P039", "Enseignant (Établissement public)"),
    ("COD_P044", "Agent de police (EP)"),
    ("COD_P057", "Chef de Service"),
    ("COD_P059", "Ressources Humaines"),
    ("COD_P061", "Assistant"),
    ("COD_P10",  "Gérant non propriétaire (EP)"),
    ("COD_P054", "Aucune activité (EP)"),
    # ── Groupe 3 — Secteur public / Retraités ────────────────────
    ("__SEP_G3", "── Secteur public / Retraités (Groupe 3) ───────"),
    ("COD_0401", "Employé Ministères & Admin. Centrales"),
    ("COD_0403", "Employé Commune & Collectivité"),
    ("COD_0402", "Employé Office / Établissement Public"),
    ("COD_0301", "Cadre moyen Ministères & Admin."),
    ("COD_0302", "Cadre moyen Office & Établissements"),
    ("COD_0501", "Agent Ministères & Administration"),
    ("COD_0502", "Agent Office & Établissements publics"),
    ("COD_0602", "Ouvrier Office & Établissement public"),
    ("COD_2100", "Retraité"),
]

# Labels pour le format_func du selectbox
_PROF_LABELS = {code: label for code, label in _PROF_OPTIONS}
_PROF_CODES  = [code for code, _ in _PROF_OPTIONS]

# Mapping COD_ → (csp_abb, profession_groupe_immo, profession_groupe_conso, activite_groupe_conso)
_COD_TO_GROUPS = {
    # Groupe 1
    "COD_0707": ("G34_Commercants",    "G36_Inactifs_Artisans",       "Groupe_1", "Groupe_1"),
    "COD_0404": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    "COD_0405": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    "COD_0504": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    "COD_0505": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    "COD_0604": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    "COD_0605": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_1", "Groupe_1"),
    # Groupe 2
    "COD_0204": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0205": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0201": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0203": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0202": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0304": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0305": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0303": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0888": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0503": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0601": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0603": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0600": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0800": ("G34_Commercants",    "G36_Inactifs_Artisans",       "Groupe_2", "Groupe_2"),
    "COD_0900": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_1000": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0700": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_2308": ("G34_Commercants",    "G36_Inactifs_Artisans",       "Groupe_2", "Groupe_2"),
    "COD_2500": ("G34_Commercants",    "G36_Inactifs_Artisans",       "Groupe_2", "Groupe_2"),
    "COD_2408": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0104": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0101": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0102": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_0105": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P062": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_2208": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P039": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P044": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P057": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P059": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P061": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P10":  ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    "COD_P054": ("G34_Commercants",    "G35_Professions_specifiques", "Groupe_2", "Groupe_2"),
    # Groupe 3
    "COD_0401": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0403": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0402": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0301": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0302": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0501": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0502": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_0602": ("G33_Fonctionnaires", "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
    "COD_2100": ("G33_Retraites",      "G35_Professions_specifiques", "Groupe_3", "Groupe_3"),
}

DEMOS = {
    "ACCORD": {
        "age_ans":35,"revenu_mensuel_MAD":12000,"anciennete_emploi_ans":6,
        "anciennete_bancaire_ans":4,"CODE_GENDER":"M","csp_abb":"G33_Fonctionnaires",
        "profession_groupe_immo":"G35_Professions_specifiques",
        "profession_groupe_conso":"Groupe_3","activite_groupe_conso":"Groupe_3",
        "CNT_FAM_MEMBERS":3,"EXT_SOURCE_MEAN":0.65,"SKIP_SCORE_1":0.60,
        "SKIP_SCORE_2":0.62,"flag_ext1_disponible":1,
        "type_credit":"consommation","montant_credit_mad":80000,"duree_credit_mois":36,
    },
    "ALERTE": {
        # ML BON PAYEUR (EXT_SOURCE_MEAN élevé → proba < seuil)
        # ABB note B- risquée (G34 CSP + G36 profession → abb_risque=True)
        # → decision_hybride retourne ALERTE (jamais REFUSE)
        "age_ans":40,"revenu_mensuel_MAD":12000,"anciennete_emploi_ans":2.5,
        "anciennete_bancaire_ans":1,"CODE_GENDER":"M","csp_abb":"G34_Commercants",
        "profession_groupe_immo":"G36_Inactifs_Artisans",
        "profession_groupe_conso":"Groupe_1","activite_groupe_conso":"Groupe_1",
        "CNT_FAM_MEMBERS":3,"EXT_SOURCE_MEAN":0.75,"SKIP_SCORE_1":0.72,
        "SKIP_SCORE_2":0.70,"flag_ext1_disponible":1,
        "type_credit":"immobilier","montant_credit_mad":320000,"duree_credit_mois":180,
    },
    "REFUSE": {
        "age_ans":45,"revenu_mensuel_MAD":5000,"anciennete_emploi_ans":0.5,
        "anciennete_bancaire_ans":0,"CODE_GENDER":"F","csp_abb":"G34_Commercants",
        "profession_groupe_immo":"G36_Inactifs_Artisans",
        "profession_groupe_conso":"Groupe_1","activite_groupe_conso":"Groupe_1",
        "CNT_FAM_MEMBERS":5,"EXT_SOURCE_MEAN":0.25,"SKIP_SCORE_1":0.30,
        "SKIP_SCORE_2":0.28,"flag_ext1_disponible":0,
        "type_credit":"immobilier","montant_credit_mad":500000,"duree_credit_mois":240,
    },
}


def _lancer_demo(mode):
    with st.spinner(t("spinner")):
        sc = executer_scoring_complet(DEMOS[mode])
    did = f"DEMO-{mode}-{random.randint(1000,9999)}"
    sauvegarder_dossier(did, sc, DEMOS[mode])
    st.session_state.scoring    = sc
    st.session_state.dossier_id = did
    st.session_state.page       = "resultat"
    st.rerun()


def page_eligibilite(engines: dict):
    render_header()
    col_form, col_chat = st.columns([1.6, 1])

    with col_form:
        st.markdown("<div style='padding:20px 28px;'>", unsafe_allow_html=True)

        st.markdown(f"""
<div style="font-family:'Cormorant Garamond',serif;font-size:26px;
            font-weight:700;color:#1E160A;margin-bottom:4px;">
  {t('elig_title')}
</div>
<div style="font-size:12px;color:#7A6035;margin-bottom:20px;">{t('elig_sub')}</div>
""", unsafe_allow_html=True)

        # ── Boutons démo — bien séparés visuellement ───────────
        st.markdown("**Tester avec un scénario :**")
        d1, d2, d3 = st.columns(3)
        with d1:
            if st.button(t("demo_acc"), key="da", use_container_width=True):
                _lancer_demo("ACCORD")
        with d2:
            if st.button(t("demo_alt"), key="dalt", use_container_width=True):
                _lancer_demo("ALERTE")
        with d3:
            if st.button(t("demo_ref"), key="dr", use_container_width=True):
                _lancer_demo("REFUSE")

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

        # Bouton retour — séparé des démos
        st.markdown("""
<style>
/* Style secondaire pour le bouton retour uniquement */
div[data-testid="stButton"]:has(button[data-testid="baseButton-secondary"]) button {
  background: white !important;
  color: #C49A2C !important;
  border: 1.5px solid #C49A2C !important;
  box-shadow: none !important;
}
</style>""", unsafe_allow_html=True)

        if st.button(t("btn_back"), key="bb_elig"):
            st.session_state.page = "landing"
            st.rerun()

        st.markdown("<hr style='border:none;border-top:1px solid #F0E8D4;margin:16px 0;'>",
                    unsafe_allow_html=True)

        # ── Crédit externe — HORS formulaire (UX réactive) ────────────
        st.markdown("<hr style='border:none;border-top:1px solid #F0E8D4;margin:8px 0 12px;'>",
                    unsafe_allow_html=True)
        credit_ext_val = st.radio(
            t("f_credit_ext_q"),
            [t("f_non"), t("f_oui")],
            horizontal=True,
            key="radio_credit_ext",
        )
        ext_is_oui = (credit_ext_val == t("f_oui"))
        cx1, cx2 = st.columns(2)
        with cx1:
            st.number_input(
                t("f_credit_ext_mens"), 0, 50000, 0, 100,
                key="mens_ext_input",
                disabled=not ext_is_oui,
            )
        with cx2:
            st.text_input(
                t("f_credit_ext_banque"),
                key="banque_ext",
                disabled=not ext_is_oui,
            )

        # ── Formulaire core ────────────────────────────────────────────
        st.markdown("<hr style='border:none;border-top:1px solid #F0E8D4;margin:12px 0 16px;'>",
                    unsafe_allow_html=True)
        with st.form("form_elig", clear_on_submit=False):
            c1, c2 = st.columns(2)
            with c1:
                age         = st.number_input(t("f_age"), 18, 70, 30)
                type_emploi = st.selectbox(
                    t("f_emploi"),
                    options=_PROF_CODES,
                    format_func=lambda c: _PROF_LABELS.get(c, c),
                )
                revenu      = st.number_input(t("f_revenu"), 0, 200000, 0, 500)
                anc_sel     = st.selectbox(t("f_anc"), t("f_ancs"))
                foyer       = st.number_input(t("f_foyer"), 1, 15, 2)
            with c2:
                tc_sel   = st.selectbox(t("f_credit"), t("f_credits"))
                montant  = st.number_input(t("f_montant"), 0, 2000000, 0, 5000)
                is_immo  = (t("f_credits").index(tc_sel) == 1
                            if tc_sel in t("f_credits") else False)
                duree    = st.slider(t("f_duree"), 6, 300 if is_immo else 84, 36)
                genre    = st.selectbox(t("f_genre"), t("f_genres"))

            submitted = st.form_submit_button(
                t("btn_submit"), use_container_width=True
            )

        if submitted:
            mens_ext = float(st.session_state.get("mens_ext_input", 0)) if ext_is_oui else 0.0
            _soumettre(age, type_emploi, revenu, anc_sel,
                       foyer, tc_sel, montant, duree, genre, mens_ext)

        st.markdown("</div>", unsafe_allow_html=True)

    with col_chat:
        render_chat_panel(
            repondre_fn=lambda msg: repondre_chat(msg, engines),
            init_msg=t("chat_welcome"),
        )


def _soumettre(age, type_emploi, revenu, anc_sel, foyer,
               tc_sel, montant, duree, genre, mens_ext=0.0):
    # Valider que l'utilisateur a choisi une vraie profession (pas un séparateur ni la ligne vide)
    prof_invalide = (not type_emploi
                     or type_emploi == ""
                     or type_emploi.startswith("__SEP_"))
    if not (revenu > 0 and montant > 0
            and not prof_invalide
            and tc_sel and tc_sel != t("f_credits")[0]):
        st.error(t("err_fields"))
        return

    # Récupérer les groupes depuis le référentiel COD_
    # Fallback sur Groupe_2 / G34 si code inconnu
    pm_tuple = _COD_TO_GROUPS.get(
        type_emploi,
        ("G34_Commercants", "G35_Professions_specifiques", "Groupe_2", "Groupe_2")
    )
    csp_abb, prof_immo, prof_conso, act_conso = pm_tuple

    anc_map = {0: 0.5, 1: 2.0, 2: 4.0, 3: 8.0}
    aidx = t("f_ancs").index(anc_sel) - 1 if anc_sel in t("f_ancs") else 0
    anc  = anc_map.get(max(0, aidx), 2.0)
    tc_l = t("f_credits")
    tc   = "immobilier" if tc_l.index(tc_sel) == 1 else "consommation"
    g    = "M" if t("f_genres").index(genre) == 0 else "F"

    champs = {
        "age_ans":               float(age),
        "revenu_mensuel_MAD":    float(revenu),
        "anciennete_emploi_ans": anc,
        "anciennete_bancaire_ans": 0.0,
        "CODE_GENDER":           g,
        "csp_abb":               csp_abb,
        "profession_groupe_immo":  prof_immo,
        "profession_groupe_conso": prof_conso,
        "activite_groupe_conso":   act_conso,
        "CNT_FAM_MEMBERS":       int(foyer),
        "EXT_SOURCE_MEAN":       0.50,
        "SKIP_SCORE_1":          0.50,
        "SKIP_SCORE_2":          0.50,
        "flag_ext1_disponible":  0,
        "type_credit":           tc,
        "montant_credit_mad":    float(montant),
        "duree_credit_mois":     int(duree),
        "mensualite_externe":    float(mens_ext),
        "profession_cod":        type_emploi,  # stocké pour traçabilité
    }
    with st.spinner(t("spinner")):
        sc = executer_scoring_complet(champs)
    did = f"ABB-2026-{random.randint(10000,99999)}"
    sauvegarder_dossier(did, sc, champs)
    st.session_state.scoring    = sc
    st.session_state.dossier_id = did
    st.session_state.page       = "resultat"
    st.rerun()