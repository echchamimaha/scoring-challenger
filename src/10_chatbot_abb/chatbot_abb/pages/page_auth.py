"""
pages/page_auth.py — Identification client existant
"""
import os, streamlit as st, pandas as pd
from ui.translations import t
from ui.components   import render_header


def page_auth(engines: dict):
    render_header()

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
    _, col, _ = st.columns([1, 2, 1])

    with col:
        st.markdown(f"""
<div style="background:white;border-radius:20px;padding:36px;
            box-shadow:0 4px 24px rgba(196,154,44,0.10);
            border:1.5px solid #F0E8D4;text-align:center;
            margin-bottom:20px;">
  <div style="font-size:36px;margin-bottom:12px;">🔑</div>
  <div style="font-family:'Cormorant Garamond',serif;font-size:24px;
              font-weight:700;color:#1E160A;margin-bottom:6px;">
    {t('id_title')}
  </div>
  <div style="color:#7A6035;font-size:13px;">{t('id_sub')}</div>
</div>
""", unsafe_allow_html=True)

        # Champ ID
        id_input = st.text_input(
            t("id_label"),
            placeholder=t("id_ph"),
            key="auth_id_input",
        )

        # Bouton vérifier — bien visible, séparé
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

        if st.button(t("btn_verify"), use_container_width=True, key="btn_verify_auth"):
            if not id_input:
                st.warning(t("err_fields"))
            else:
                _identifier(id_input.strip())

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

        # Bouton retour — style secondaire
        st.markdown("""
<style>
div[data-testid="stButton"]:has(button[kind="secondary"]) button,
div[data-testid="stButton"]:nth-child(3) button {
  background: white !important;
  color: #C49A2C !important;
  border: 1.5px solid #C49A2C !important;
  box-shadow: none !important;
}
</style>""", unsafe_allow_html=True)

        if st.button(t("btn_back"), use_container_width=True, key="btn_back_auth"):
            st.session_state.page = "landing"
            st.rerun()


def _identifier(id_raw: str):
    id_clean = id_raw.upper()
    if id_clean.isdigit():
        id_clean = "ABB" + id_clean
    if not id_clean.startswith("ABB"):
        id_clean = "ABB" + id_clean.replace("ABB","")

    df_path = None
    cur = os.path.dirname(os.path.abspath(__file__))
    for _ in range(10):
        p = os.path.join(cur, "data", "application_train_features.csv")
        if os.path.isfile(p):
            df_path = p; break
        cur = os.path.dirname(cur)

    if not df_path:
        st.error("Fichier de données non trouvé.")
        return

    try:
        
        df = pd.read_csv(df_path)
        
        df["SK_ID_CURR"] = df["SK_ID_CURR"].astype(str)
        id_num = id_clean.replace("ABB", "")
        mask = df["SK_ID_CURR"] == id_num
        
        if mask.sum() == 0:
            st.error(f"ID '{id_clean}' non trouvé. "
                     f"Essayez par exemple : ABB100002, ABB100003, ABB100004")
            return

        row = df[mask].iloc[0]
        st.session_state.champs = {
            "revenu_mensuel_MAD":      float(row.get("revenu_mensuel_MAD",    5000)),
            "age_ans":                 float(row.get("age_ans",               35)),
            "anciennete_emploi_ans":   float(row.get("anciennete_emploi_ans", 0)),
            "anciennete_bancaire_ans": float(row.get("anciennete_bancaire_ans",0)),
            "CODE_GENDER":             str(row.get("CODE_GENDER",             "M")),
            "csp_abb":                 str(row.get("csp_abb",                 "G34")),
            "profession_groupe_immo":  str(row.get("profession_groupe_immo",  "G35")),
            "profession_groupe_conso": str(row.get("profession_groupe_conso", "Groupe_1")),
            "activite_groupe_conso":   str(row.get("activite_groupe_conso",   "Groupe_1")),
            "CNT_FAM_MEMBERS":         int(row.get("CNT_FAM_MEMBERS",         2)),
            "EXT_SOURCE_MEAN":         float(row.get("EXT_SOURCE_MEAN",       0.5)),
            "SKIP_SCORE_1":            float(row.get("SKIP_SCORE_1",          0.5)),
            "SKIP_SCORE_2":            float(row.get("SKIP_SCORE_2",          0.5)),
            "flag_ext1_disponible":    int(row.get("flag_ext1_disponible",    0)),
        }
        st.session_state.dossier_id = id_clean
        st.session_state.page       = "form_3q"
        st.success(f"✅ {t('data_ok')} — {id_clean}")
        st.rerun()

    except Exception as e:
        st.error(f"Erreur : {e}")