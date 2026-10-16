"""
page_landing.py — V3 : layout compact 100vh, lang pill droite, cartes spec exacte.
"""
import os, base64, datetime
import pandas as pd
import streamlit as st
from ui.translations import t, sync_langue, init_lang
from ui.components import _robot_icon_b64 as _rcb_l, _bubbles_html as _bub_l, _add_msg as _amsg_l
from ui.helpers import repondre_chat
from core.shared_store import sauvegarder_conversation as _save_conv_l
from core.scoring_pipeline import DATA_DIR


_HERO_H1 = {
    "FR": "Plateforme d'Éligibilité au Crédit<br>et <span class='va'>Scoring IA</span>",
    "AR": "<span class='va'>منصة الأهلية</span> الائتمانية<br>والتسجيل الذكي",
    "EN": "Credit Eligibility &amp;<br><span class='va'>AI Scoring</span> Platform",
}
_HERO_SUB = {
    "FR": "Obtenez une estimation de votre éligibilité en quelques secondes.",
    "AR": "احصل على تقدير أهليتك للائتمان في ثوانٍ.",
    "EN": "Get your credit eligibility estimate in seconds.",
}
_CREDIT_TYPES = {
    "FR": ["— Choisissez votre type de crédit —", "Crédit Immobilier", "Crédit Consommation"],
    "AR": ["— اختر نوع القرض —", "قرض عقاري", "قرض استهلاكي"],
    "EN": ["— Choose your credit type —", "Real Estate Credit", "Consumer Credit"],
}
_LANGS = [("FR", "🇫🇷 FR"), ("AR", "🇲🇦 AR"), ("EN", "🇬🇧 EN")]
_NAV = {
    "FR": ["Accueil", "Simulation", "Mon espace", "Aide"],
    "AR": ["الرئيسية", "المحاكاة", "فضائي", "مساعدة"],
    "EN": ["Home", "Simulation", "My space", "Help"],
}


# ══════════════════════════════════════════════════════════════════════
#  DATASET
# ══════════════════════════════════════════════════════════════════════
_DF_CACHE = {}

def _load_df():
    if "loaded" not in _DF_CACHE:
        path = os.path.join(DATA_DIR, "application_train_features.csv")
        df = pd.read_csv(path)
        if "tt est SK_ID_CURR" in df.columns:
            df = df.rename(columns={"tt est SK_ID_CURR": "SK_ID_CURR"})
        df["SK_ID_CURR"] = df["SK_ID_CURR"].astype(int)
        _DF_CACHE["loaded"] = df
    return _DF_CACHE["loaded"]


def _valider_client(id_raw: str) -> bool:
    raw = id_raw.strip().upper().replace(" ", "").replace("-", "")
    if raw.startswith("ABB"):
        raw = raw[3:]
    if not raw.isdigit():
        st.error("Format invalide — saisissez votre numéro client (ex : 396899).")
        return False
    sk_id = int(raw)
    df = _load_df()
    if df is None:
        st.error("Dataset introuvable.")
        return False
    mask = df["SK_ID_CURR"] == sk_id
    if not mask.any():
        st.error(f"Identifiant {sk_id} non trouvé dans la base clients ABB.")
        return False
    row = df[mask].iloc[0]
    st.session_state.champs = {
        "revenu_mensuel_MAD":      float(row.get("revenu_mensuel_MAD",    5000)),
        "age_ans":                 float(row.get("age_ans",               35)),
        "anciennete_emploi_ans":   float(row.get("anciennete_emploi_ans", 0)),
        "anciennete_bancaire_ans": float(row.get("anciennete_bancaire_ans", 0)),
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
    st.session_state.dossier_id = str(sk_id)
    return True


def _logo_b64() -> str:
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "..", "assets", "logo_abb.png")
    if os.path.isfile(p):
        try:
            with open(p, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            return f'<img src="data:image/png;base64,{b64}" class="nb-logo" alt="ABB">'
        except Exception:
            pass
    return '<div class="nb-mark">ب</div>'


# ══════════════════════════════════════════════════════════════════════
#  CSS V3
# ══════════════════════════════════════════════════════════════════════
def _css():
    st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Noto+Naskh+Arabic:wght@400;500;700&display=swap');

/* ── RESET STREAMLIT ── */
#MainMenu,header[data-testid="stHeader"],footer,.stDeployButton,
div[data-testid="stToolbar"]{display:none!important;}
.block-container{padding:0!important;max-width:100%!important;}
[data-testid="collapsedControl"]{display:none;}
body,.stApp{font-family:'Inter',sans-serif;-webkit-font-smoothing:antialiased;}
div[data-testid="stVerticalBlock"]{gap:0!important;}
div[data-testid="stAppViewBlockContainer"]{padding:0!important;}
::-webkit-scrollbar{width:4px;}
::-webkit-scrollbar-thumb{background:rgba(201,160,32,.3);border-radius:4px;}
div[data-testid="stRadio"]{display:none!important;}

/* ── VARIABLES ── */
:root{
  --g:#C49A2C;--g2:#E8C94A;--yw:#F5C800;
  --ink:#1E160A;--is:#7A6035;--im:#A8895A;
  --gn:#1A6B3C;--gn2:#2EA05A;
  --ln:rgba(196,154,44,.22);--ls:rgba(196,154,44,.45);
  --gg:linear-gradient(135deg,#E8C94A 0%,#C9A020 50%,#8B6D00 100%);
  --gd:linear-gradient(135deg,#3A2700 0%,#5A3D08 60%,#2A1B00 100%);
}

/* ── BACKGROUND ── */
.stApp{
  background:
    radial-gradient(1200px 700px at 80% -10%,rgba(245,200,0,.14),transparent 60%),
    radial-gradient(900px 600px at -10% 30%,rgba(201,160,32,.12),transparent 55%),
    radial-gradient(700px 500px at 50% 110%,rgba(139,109,0,.06),transparent 60%),
    #FBF6E9 !important;
  min-height:100vh;
}
.stApp::before{
  content:'';position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.28;mix-blend-mode:multiply;
  background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0.55 0 0 0 0 0.42 0 0 0 0 0.08 0 0 0 0.07 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
}

/* ═══════════════════════════════════════════════
   NAVBAR — inchangée
   ═══════════════════════════════════════════════ */
.nb{
  position:sticky;top:0;z-index:100;height:68px;
  background:var(--gd);
  display:flex;align-items:center;justify-content:space-between;
  padding:0 36px;color:#fff;
  border-bottom:1px solid rgba(201,160,32,.35);
  box-shadow:inset 0 1px 0 rgba(245,231,176,.08),0 8px 30px rgba(58,39,0,.28);
  direction:ltr;
}
.nb::after{
  content:'';position:absolute;left:0;right:0;bottom:0;height:1px;
  background:linear-gradient(90deg,transparent,rgba(232,201,74,.55),transparent);
}
.nb-brand{display:flex;align-items:center;gap:11px;flex-shrink:0;}
.nb-mark{
  width:36px;height:36px;border-radius:10px;background:var(--gg);
  display:flex;align-items:center;justify-content:center;
  color:#3A2700;font-family:'Manrope',sans-serif;font-weight:800;font-size:18px;
  box-shadow:0 4px 14px rgba(232,201,74,.45),inset 0 1px 0 rgba(255,255,255,.4);
}
.nb-logo{height:40px;object-fit:contain;max-width:150px;
  filter:brightness(1.8) drop-shadow(0 2px 8px rgba(201,160,32,.4));}
.nb-txt{display:flex;flex-direction:column;line-height:1.1;}
.nb-txt .t1{font-family:'Manrope',sans-serif;font-size:15px;font-weight:700;color:#fff;letter-spacing:.01em;}
.nb-txt .t2{font-size:9px;letter-spacing:.20em;text-transform:uppercase;color:#E8C94A;margin-top:2px;}
.nb-ar{font-family:'Noto Naskh Arabic',serif;font-size:14px;color:#E8C94A;opacity:.9;
  border-left:1px solid rgba(232,201,74,.3);padding-left:12px;margin-left:5px;}
.nb-nav{
  display:flex;gap:2px;
  background:rgba(0,0,0,.28);border:1px solid rgba(232,201,74,.20);
  border-radius:999px;padding:4px;
}
.nb-nav a{
  font-size:12px;font-weight:500;padding:7px 14px;border-radius:999px;
  color:rgba(255,253,244,.65);transition:all 160ms;letter-spacing:.02em;
  text-decoration:none;cursor:default;white-space:nowrap;
}
.nb-nav a:hover{color:#fff;background:rgba(232,201,74,.10);}
.nb-nav a.on{background:var(--gg);color:#3A2700;font-weight:600;
  box-shadow:0 2px 10px rgba(232,201,74,.35);}
.nb-right{display:flex;align-items:center;gap:11px;flex-shrink:0;}
.nb-av{
  width:36px;height:36px;border-radius:50%;
  background:rgba(255,253,244,.10);border:2px solid rgba(232,201,74,.38);
  display:flex;align-items:center;justify-content:center;
  font-size:11px;font-weight:800;color:#E8C94A;letter-spacing:.04em;
}
.nb-cta{
  background:var(--yw);color:#1A1200;
  padding:8px 16px;border-radius:12px;
  font-size:12px;font-weight:700;letter-spacing:.03em;
  display:inline-flex;align-items:center;gap:7px;white-space:nowrap;
  box-shadow:0 4px 16px rgba(245,200,0,.50),inset 0 1px 0 rgba(255,255,255,.60);
  transition:all 200ms;
}
.nb-cta:hover{transform:translateY(-1px);box-shadow:0 8px 24px rgba(245,200,0,.65);}
.nb-dot{width:6px;height:6px;border-radius:50%;background:rgba(26,18,0,.5);flex-shrink:0;
  animation:iaDot 1.9s ease-in-out infinite;}
@keyframes iaDot{0%,100%{transform:scale(1);opacity:.5}50%{transform:scale(1.7);opacity:1}}

/* ═══════════════════════════════════════════════
   LANG PILL — rendu HTML pur, position:fixed réelle
   ═══════════════════════════════════════════════ */
.lb-active{
  display:inline-flex;align-items:center;justify-content:center;
  background:#C49A2C !important;color:#fff !important;border-radius:20px !important;
  padding:4px 14px !important;font-size:13px !important;font-weight:600 !important;
  font-family:'Inter',sans-serif !important;letter-spacing:.02em !important;
  white-space:nowrap !important;text-decoration:none !important;
  box-shadow:0 2px 8px rgba(196,154,44,.35) !important;
}
a.lb-btn,a.lb-btn:link,a.lb-btn:visited{
  display:inline-flex !important;align-items:center !important;justify-content:center !important;
  background:transparent !important;color:#7A6035 !important;
  text-decoration:none !important;border-radius:999px !important;
  font-size:13px !important;font-weight:500 !important;
  font-family:'Inter',sans-serif !important;letter-spacing:.02em !important;
  padding:4px 8px !important;white-space:nowrap !important;cursor:pointer !important;
  transition:color .16s !important;
}
a.lb-btn:hover{color:#C49A2C !important;background:transparent !important;}

/* ═══════════════════════════════════════════════
   HERO — compact
   ═══════════════════════════════════════════════ */
.lp-hero{
  padding:24px 0 24px;text-align:center;
  max-width:860px;margin:0 auto;position:relative;z-index:2;
  animation:ci 600ms cubic-bezier(.2,.7,.2,1) both;
}
.lp-ew{
  display:inline-flex;align-items:center;gap:12px;
  font-size:10px;letter-spacing:.24em;text-transform:uppercase;
  color:#A8895A;font-weight:700;margin-bottom:8px;
}
.lp-ew::before,.lp-ew::after{content:'';width:28px;height:1px;background:#C49A2C;}
.lp-h1{
  font-family:'Manrope',sans-serif;font-weight:800;
  font-size:clamp(1.5rem,2.6vw,2.1rem);
  letter-spacing:-.03em;line-height:1.1;color:#1E160A;margin-bottom:20px;
}
.va{
  background:linear-gradient(135deg,#C9A020 0%,#8B6D00 45%,#E8C94A 100%);
  -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;
}
.lp-sub{
  font-size:13px;color:#7A6035;
  max-width:520px;
  margin:10px 0 26px;
  line-height:1.5;
  text-align:center;
  display:inline-block;
}

/* ═══════════════════════════════════════════════
   GRID — container Streamlit centré 820px
   ═══════════════════════════════════════════════ */
div[class*="st-key-lp_grid"]{
  max-width:1000px!important;
  margin:36px auto 0!important;
  padding:0 40px!important;
  width:100%!important;
  box-sizing:border-box!important;
}
div[class*="st-key-lp_grid"] > div[data-testid="stVerticalBlock"]{
  max-width:1000px!important;
}
div[class*="st-key-lp_grid"] div[data-testid="stHorizontalBlock"]{
  gap:28px!important;
}
div[data-testid="stHorizontalBlock"]{align-items:stretch!important;padding:0!important;}

/* ═══════════════════════════════════════════════
   CARD — premium, dégradé ivoire, accent doré
   ═══════════════════════════════════════════════ */
.lp-card{
  position:relative;
  background:linear-gradient(145deg,#FFFFFF 60%,#FDF6E3 100%);
  border:1.5px solid #D4B97A;
  border-top:3px solid #C49A2C;
  border-bottom:none;
  border-radius:18px 18px 0 0;
  padding:28px 28px 14px;
  box-shadow:0 8px 32px rgba(196,154,44,.15),0 2px 8px rgba(196,154,44,.08);
  display:flex;flex-direction:column;
  overflow:hidden;
  animation:ci 700ms cubic-bezier(.2,.7,.2,1) both;
  transition:transform 200ms,box-shadow 200ms;
}
.lp-card:nth-child(2){animation-delay:80ms;}
.lp-card:hover{transform:translateY(-3px);box-shadow:0 14px 40px rgba(196,154,44,.20),0 4px 12px rgba(196,154,44,.10);}
/* Cercle décoratif flou top-right */
.lp-card::after{
  content:'';
  position:absolute;top:-20px;right:-20px;
  width:80px;height:80px;border-radius:50%;
  background:radial-gradient(circle,rgba(196,154,44,.12),transparent 70%);
  pointer-events:none;display:block!important;
}
.lp-card::before{display:none!important;}

/* Badge pill — fond doré très clair */
.lp-bm{
  display:inline-flex;align-items:center;
  border:1px solid #C49A2C;color:#7A6035;
  font-family:'JetBrains Mono',monospace;
  font-size:10px;letter-spacing:1px;text-transform:uppercase;
  border-radius:20px;padding:3px 10px;
  background:linear-gradient(90deg,#FDF0D0,#FFF8E7);
  font-weight:600;margin-bottom:12px;align-self:flex-start;
}
.lp-bm.bm-g{background:linear-gradient(90deg,#FDF0D0,#FFF8E7);border-color:#C49A2C;color:#7A6035;}

/* Icône — dégradé doré + ombre */
.lp-ico{
  width:52px;height:52px;border-radius:14px;
  display:flex;align-items:center;justify-content:center;
  margin-bottom:12px;
}
.lp-ico.id{
  background:linear-gradient(135deg,#C49A2C,#E8C55A);color:#fff;
  box-shadow:0 4px 12px rgba(196,154,44,.35),inset 0 1px 0 rgba(255,255,255,.30);
}
.lp-ico.ig{
  background:linear-gradient(135deg,#C49A2C,#E8C55A);color:#fff;
  box-shadow:0 4px 12px rgba(196,154,44,.35),inset 0 1px 0 rgba(255,255,255,.30);
}

/* Titre, description, label */
.lp-card h2{
  font-family:'Manrope',sans-serif;font-size:20px;font-weight:700;
  color:#1E160A;letter-spacing:-.01em;line-height:1.1;margin-bottom:5px;
}
.lp-desc{font-size:13px;color:#7A6035;line-height:1.5;margin-bottom:10px;}
.lp-fl{
  font-size:10px;letter-spacing:1.5px;text-transform:uppercase;
  color:#7A6035;font-weight:600;margin-bottom:4px;
}

/* ── Sélecteur & input — bordure #D4B97A ── */
div[class*="st-key-lp_sel"] .stSelectbox>div>div{
  border:1.5px solid #D4B97A!important;border-radius:10px!important;
  background:#fff!important;font-size:13.5px!important;
  font-weight:500!important;color:#1E160A!important;
  padding:0 14px!important;height:44px!important;
}
div[class*="st-key-lp_sel"] .stSelectbox>div>div:focus-within{
  border-color:#C49A2C!important;box-shadow:0 0 0 3px rgba(196,154,44,.18)!important;
}
div[class*="st-key-lp_sel"] label,
div[class*="st-key-lp_id"] label{display:none!important;}

/* Wrapper selectbox — continuation latérale de la carte */
div[class*="st-key-lp_sel"]{
  padding:0 22px 14px!important;
  background:linear-gradient(145deg,#FFFFFF 60%,#FDF6E3 100%)!important;
  border-left:1.5px solid #D4B97A!important;
  border-right:1.5px solid #D4B97A!important;
  margin:0!important;
}

div[class*="st-key-lp_id"] .stTextInput input{
  border:1.5px solid #D4B97A!important;border-radius:10px!important;
  background:#fff!important;font-size:13.5px!important;color:#1E160A!important;
  font-family:'JetBrains Mono',monospace!important;letter-spacing:.06em!important;
  padding:10px 14px!important;height:44px!important;
}
div[class*="st-key-lp_id"] .stTextInput input:focus{
  border-color:#C49A2C!important;box-shadow:0 0 0 3px rgba(196,154,44,.18)!important;
}

/* Wrapper input — continuation latérale */
div[class*="st-key-lp_id"]{
  padding:0 22px 14px!important;
  background:linear-gradient(145deg,#FFFFFF 60%,#FDF6E3 100%)!important;
  border-left:1.5px solid #D4B97A!important;
  border-right:1.5px solid #D4B97A!important;
  margin:0!important;
}

/* ── Wrappers boutons — fermeture bas de carte ── */
div[class*="st-key-btn_nv"],
div[class*="st-key-btn_cl"]{
  padding:0 16px 16px!important;
  background:linear-gradient(145deg,#FFFFFF 60%,#FDF6E3 100%)!important;
  border-left:1.5px solid #D4B97A!important;
  border-right:1.5px solid #D4B97A!important;
  border-bottom:1.5px solid #D4B97A!important;
  border-radius:0 0 18px 18px!important;
  box-shadow:0 8px 24px rgba(196,154,44,.12)!important;
  margin-top:0!important;
  overflow:hidden;
}

/* Bouton — Nouveau client : doré #C49A2C */
div[class*="st-key-btn_nv"] button{
  background:#C49A2C!important;
  color:#fff!important;border:none!important;
  border-radius:12px!important;
  font-family:'Inter',sans-serif!important;font-weight:600!important;font-size:13.5px!important;
  padding:13px 20px!important;letter-spacing:.03em!important;
  height:48px!important;width:100%!important;
  box-shadow:0 6px 20px rgba(196,154,44,.40)!important;
  transition:all .22s!important;
}
div[class*="st-key-btn_nv"] button:hover{
  box-shadow:0 10px 28px rgba(196,154,44,.60)!important;
  transform:translateY(-2px)!important;
}

/* Bouton — Déjà client : sombre #1E160A */
div[class*="st-key-btn_cl"] button{
  background:#1E160A!important;
  color:#fff!important;border:none!important;
  border-radius:12px!important;
  font-family:'Inter',sans-serif!important;font-weight:600!important;font-size:13.5px!important;
  padding:13px 20px!important;letter-spacing:.03em!important;
  height:48px!important;width:100%!important;
  box-shadow:0 6px 18px rgba(30,22,10,.22)!important;
  transition:all .22s!important;
}
div[class*="st-key-btn_cl"] button:hover{
  background:linear-gradient(135deg,#3A2700 0%,#5A3D08 100%)!important;
  box-shadow:0 10px 28px rgba(30,22,10,.35)!important;
  transform:translateY(-2px)!important;
}

/* ═══════════════════════════════════════════════
   BADGE ROW
   ═══════════════════════════════════════════════ */
.lp-br{
  display:flex;justify-content:center;gap:8px;flex-wrap:wrap;
  max-width:1000px;margin:36px auto 48px;padding:0 24px;position:relative;z-index:2;
}
.lp-b{
  display:inline-flex;align-items:center;gap:6px;
  font-size:11.5px;font-weight:600;padding:7px 13px;border-radius:999px;
  background:rgba(255,253,244,.88);border:1px solid rgba(196,154,44,.40);
  color:#1E160A;box-shadow:0 1px 2px rgba(58,39,0,.04),0 2px 8px rgba(196,154,44,.06);
}
.lp-b.lv{
  background:linear-gradient(135deg,rgba(46,160,90,.12),rgba(46,160,90,.04));
  border-color:rgba(46,160,90,.35);color:#1A6B3C;
}
.lp-b.lv::before{
  content:'';width:6px;height:6px;border-radius:50%;background:#2EA05A;
  box-shadow:0 0 0 3px rgba(46,160,90,.22);animation:pd 1.6s infinite;flex-shrink:0;
}

/* ═══════════════════════════════════════════════
   FOOTER
   ═══════════════════════════════════════════════ */
.lp-ft{
  max-width:1000px;margin:0 auto 24px;padding:16px 20px;
  border-radius:12px;background:var(--gd);color:#fff;
  display:flex;justify-content:space-between;align-items:center;
  font-size:10.5px;flex-wrap:wrap;gap:10px;
  border:1px solid rgba(232,201,74,.25);
  box-shadow:0 4px 16px rgba(58,39,0,.06),0 10px 30px rgba(196,154,44,.08);
  position:relative;z-index:2;
}
.lp-ft-g{display:flex;align-items:center;gap:16px;flex-wrap:wrap;}
.lp-ft-i{display:flex;align-items:center;gap:7px;color:rgba(255,253,244,.85);}
.lp-ft-m{font-family:'JetBrains Mono',monospace;color:#E8C94A;letter-spacing:.08em;font-size:10px;}

/* ═══════════════════════════════════════════════
   ANIMATIONS
   ═══════════════════════════════════════════════ */
@keyframes ci{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}
@keyframes pd{0%,100%{opacity:1}50%{opacity:.35}}
@keyframes fabPulse{
  0%,100%{box-shadow:0 6px 24px rgba(196,154,44,.50),0 0 0 0 rgba(196,154,44,.30);}
  50%{box-shadow:0 8px 32px rgba(196,154,44,.70),0 0 0 10px rgba(196,154,44,0);}
}
div[class*="st-key-abb_fab_btn"] button{animation:fabPulse 2.8s ease-in-out infinite!important;}
</style>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  PAGE
# ══════════════════════════════════════════════════════════════════════
def page_landing(engines: dict):
    init_lang()

    sync_langue()

    lang     = st.session_state.get("lang", "FR")
    page_key = st.session_state.get("page", "landing")
    _css()

    # ── Agent info ────────────────────────────────────────────────────
    _ag    = st.session_state.get("agent", {})
    a_name = _ag.get("name", "") if isinstance(_ag, dict) else ""
    a_init = "".join(w[0].upper() for w in a_name.split()[:2]) if a_name else "KE"

    # ── NAVBAR — inchangée ────────────────────────────────────────────
    brand = _logo_b64()
    nav_items = _NAV.get(lang, _NAV["FR"])
    nav_links = (f'<a class="on">{nav_items[0]}</a>'
                 + "".join(f'<a>{nav_items[i]}</a>' for i in range(1, 4)))
    st.markdown(f"""
<div class="nb">
  <div class="nb-brand">
    {brand}
    <div class="nb-txt">
      <span class="t1">Al Barid Bank</span>
      <span class="t2">Espace Client · Crédit IA</span>
    </div>
    <span class="nb-ar">البريد بنك</span>
  </div>
  <div class="nb-nav">{nav_links}</div>
  <div class="nb-right">
    <div class="nb-av" title="Conseiller">{a_init}</div>
    <div class="nb-cta"><span class="nb-dot"></span> IA + ABB</div>
  </div>
</div>""", unsafe_allow_html=True)

    # ── SÉLECTEUR LANGUE — vrais boutons Streamlit stylés comme pills ───
    st.markdown("""<style>
div[class*="st-key-lp_langbar"] [data-testid="stHorizontalBlock"]{
  position:fixed!important;top:72px!important;right:24px!important;
  z-index:9999!important;width:max-content!important;gap:4px!important;
  background:rgba(251,246,233,.97)!important;border-radius:24px!important;
  padding:5px 10px!important;border:1px solid rgba(212,185,122,.35)!important;
  box-shadow:0 2px 10px rgba(196,154,44,.12)!important;align-items:center!important;
}
div[class*="st-key-lp_langbar"] [data-testid="stColumn"]{flex:0 0 auto!important;width:auto!important;}
div[class*="st-key-lp_lang_"] button{
  padding:4px 8px!important;font-size:13px!important;font-weight:500!important;
  color:#7A6035!important;background:transparent!important;border:none!important;
  box-shadow:none!important;border-radius:999px!important;cursor:pointer!important;
  font-family:'Inter',sans-serif!important;white-space:nowrap!important;
  letter-spacing:.02em!important;min-width:0!important;
}
div[class*="st-key-lp_lang_"] button:hover{color:#C49A2C!important;background:transparent!important;box-shadow:none!important;}
div[class*="st-key-lp_lang_"] button[data-testid="stBaseButton-primary"]{
  background:#C49A2C!important;color:#fff!important;font-weight:600!important;
  border-radius:20px!important;box-shadow:0 2px 8px rgba(196,154,44,.35)!important;
  padding:4px 14px!important;
}
</style>""", unsafe_allow_html=True)
    with st.container(key="lp_langbar"):
        _c = st.columns(len(_LANGS))
        for i, (_lc, _flag) in enumerate(_LANGS):
            with _c[i]:
                if st.button(_flag, key=f"lp_lang_{_lc.lower()}",
                             type="primary" if lang == _lc else "secondary"):
                    st.session_state.lang = _lc
                    sync_langue()
                    # Reset le selectbox type de crédit pour qu'il reparte au placeholder
                    for _k in list(st.session_state.keys()):
                        if _k.startswith("lp_tc_"):
                            del st.session_state[_k]
                    st.rerun()

    # ── HERO ──────────────────────────────────────────────────────────
    h1  = _HERO_H1.get(lang, _HERO_H1["FR"])
    sub = _HERO_SUB.get(lang, _HERO_SUB["FR"])
    st.markdown(f"""
<div class="lp-hero">
  <div class="lp-ew">
    <span>Al Barid Bank</span>
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2">
      <rect x="3" y="11" width="18" height="11" rx="2"/>
      <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
    </svg>
    <span>Notation Officielle · Sécurisé</span>
  </div>
  <h1 class="lp-h1">{h1}</h1>
  <p class="lp-sub">{sub}</p>
</div>""", unsafe_allow_html=True)

    # ── CARDS ─────────────────────────────────────────────────────────
    ct = _CREDIT_TYPES.get(lang, _CREDIT_TYPES["FR"])
    _T = {
        "FR": {"nbm":" NOUVEAU CLIENT","ebm":" CLIENT EXISTANT",
               "nh2":"Nouveau client","eh2":"Déjà client",
               "nd":"Simulez votre crédit et découvrez votre éligibilité en quelques secondes.",
               "ed":"Accédez à votre espace personnel avec votre numéro client ABB.",
               "nfl":"TYPE DE CRÉDIT","efl":"NUMÉRO CLIENT ABB",
               "eph":"Ex : 396899","nbt":"Commencer la simulation →",
               "ebt":"Accéder à mon espace →","ee":"Saisissez votre numéro client."},
        "AR": {"nbm":" عميل جديد","ebm":" عميل حالي",
               "nh2":"عميل جديد","eh2":"عميل حالي",
               "nd":"احسب قرضك واكتشف أهليتك في ثوانٍ.",
               "ed":"ادخل إلى فضائك الشخصي برقم عميلك في ABB.",
               "nfl":"نوع القرض","efl":"رقم عميل ABB",
               "eph":"مثال : 396899","nbt":"بدء المحاكاة →",
               "ebt":"الدخول إلى فضائي →","ee":"أدخل رقم عميلك."},
        "EN": {"nbm":" NEW CLIENT","ebm":" EXISTING CLIENT",
               "nh2":"New client","eh2":"Already a client",
               "nd":"Simulate your credit and discover your eligibility in seconds.",
               "ed":"Access your personal space with your ABB client number.",
               "nfl":"CREDIT TYPE","efl":"ABB CLIENT NUMBER",
               "eph":"e.g. 396899","nbt":"Start simulation →",
               "ebt":"Access my account →","ee":"Please enter your client number."},
    }
    T = _T.get(lang, _T["FR"])

    with st.container(key=f"lp_grid_{page_key}"):
        col1, col2 = st.columns(2, gap="medium")

        # GAUCHE — Nouveau client
        with col1:
            st.markdown(f"""
<div class="lp-card">
  <span class="lp-bm bm-g">{T['nbm']}</span>
  <div class="lp-ico id">
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
    </svg>
  </div>
  <h2>{T['nh2']}</h2>
  <p class="lp-desc">{T['nd']}</p>
  <div class="lp-fl">{T['nfl']}</div>
</div>""", unsafe_allow_html=True)
            with st.container(key=f"lp_sel_{page_key}"):
                tc_sel = st.selectbox("tc", options=ct, key=f"lp_tc_{lang}",
                                      label_visibility="collapsed")
            if st.button(T["nbt"], key="btn_nv", use_container_width=True):
                idx = ct.index(tc_sel) if tc_sel in ct else 0
                # idx 0 = placeholder, 1 = immobilier, 2 = conso
                if idx == 0:
                    st.error("Veuillez choisir un type de crédit." if lang == "FR"
                             else "يرجى اختيار نوع القرض." if lang == "AR"
                             else "Please choose a credit type.")
                else:
                    elig_creds = [x for x in t("f_credits") if x]
                    real_idx = idx - 1  # décale de 1 pour ignorer le placeholder
                    if real_idx < len(elig_creds):
                        st.session_state["tc_outer"] = elig_creds[real_idx]
                    st.session_state.page = "eligibilite"
                    st.rerun()

        # DROITE — Client existant
        with col2:
            st.markdown(f"""
<div class="lp-card">
  <span class="lp-bm">{T['ebm']}</span>
  <div class="lp-ico ig">
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <circle cx="12" cy="8" r="5"/>
      <path d="M20 21a8 8 0 0 0-16 0"/>
    </svg>
  </div>
  <h2>{T['eh2']}</h2>
  <p class="lp-desc">{T['ed']}</p>
  <div class="lp-fl">{T['efl']}</div>
</div>""", unsafe_allow_html=True)
            with st.container(key=f"lp_id_{page_key}"):
                cid = st.text_input("id", placeholder=T["eph"], key=f"lp_cid_{page_key}",
                                    label_visibility="collapsed")
            if st.button(T["ebt"], key="btn_cl", use_container_width=True):
                if not cid.strip():
                    st.error(T["ee"])
                elif _valider_client(cid):
                    st.session_state.page = "form_3q"
                    st.rerun()

    # ── BADGE ROW ─────────────────────────────────────────────────────
    _B = {
        "FR": ["Service actif","Sécurisé","IA + Notation ABB","Réponse instantanée"],
        "AR": ["الخدمة نشطة","مؤمَّن","ذكاء اصطناعي ABB","استجابة فورية"],
        "EN": ["Service active","Secured","AI + ABB Rating","Instant response"],
    }
    bd = _B.get(lang, _B["FR"])
    bh  = f'<span class="lp-b lv">{bd[0]}</span>'
    bh += (f'<span class="lp-b"><svg width="12" height="12" viewBox="0 0 24 24" fill="none"'
           f' stroke="#C49A2C" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'
           f'{bd[1]}</span>')
    bh += (f'<span class="lp-b"><svg width="12" height="12" viewBox="0 0 24 24" fill="none"'
           f' stroke="#C49A2C" stroke-width="2"><circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="9"/></svg>'
           f'{bd[2]}</span>')
    bh += (f'<span class="lp-b"><svg width="12" height="12" viewBox="0 0 24 24" fill="none"'
           f' stroke="#C49A2C" stroke-width="2"><polyline points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>'
           f'{bd[3]}</span>')
    st.markdown(f'<div class="lp-br">{bh}</div>', unsafe_allow_html=True)

    # ── FOOTER ────────────────────────────────────────────────────────
    yr = datetime.datetime.now().year
    st.markdown(f"""
<div class="lp-ft">
  <div class="lp-ft-g">
    <div class="lp-ft-i">
      <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#E8C94A" stroke-width="2">
        <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
      </svg>Conforme Bank Al-Maghrib · Loi 09-08
    </div>
    <div class="lp-ft-i">
      <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#E8C94A" stroke-width="2">
        <rect x="3" y="11" width="18" height="11" rx="2"/>
        <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
      </svg>Chiffrement TLS 1.3 · Audit ANRT
    </div>
  </div>
  <div class="lp-ft-m">© {yr} ABB · Crédit Intelligence</div>
</div>""", unsafe_allow_html=True)

    # ── CHATBOT avec sélecteur de langue (4 boutons) ─────────────────
    from ui.translations import is_rtl as _is_rtl_l

    if "langue_choisie"   not in st.session_state: st.session_state.langue_choisie   = None
    if "chat_open"        not in st.session_state: st.session_state.chat_open        = False
    if "chat_lang_picked" not in st.session_state: st.session_state.chat_lang_picked = False

    if not st.session_state.get("messages"):
        _amsg_l("assistant", t("chat_welcome"))

    _rtl_l  = _is_rtl_l()
    _side_l = "left" if _rtl_l else "right"
    _lc_l   = st.session_state.langue_choisie
    _rb64_l = _rcb_l()

    _dis_css_l = (
        ".st-key-cb_l_panel .stTextInput input{pointer-events:none!important;"
        "opacity:0.40!important;background:#f0ead8!important;cursor:not-allowed!important;}"
        ".st-key-cb_l_panel div[data-testid='stFormSubmitButton'] button{"
        "pointer-events:none!important;opacity:0.30!important;}"
    ) if _lc_l is None else ""

    _fab_img_css_l = f"""
.st-key-cb_l_fab button {{
  background-image: url("data:image/png;base64,{_rb64_l}") !important;
  background-size: cover !important; background-position: center !important;
  background-repeat: no-repeat !important; background-color: transparent !important;
  clip-path: circle(50% at center) !important;
}}
.st-key-cb_l_fab button span {{ font-size: 0 !important; color: transparent !important; }}
""" if _rb64_l and not st.session_state.chat_open else ""

    st.markdown(f"""<style>
@keyframes cbFabPulse_l{{0%,100%{{box-shadow:0 6px 24px rgba(201,160,32,.45);}}50%{{box-shadow:0 6px 36px rgba(201,160,32,.68);}}}}
@keyframes cbStatus_l{{0%,100%{{opacity:1;transform:scale(1);}}50%{{opacity:.6;transform:scale(.82);}}}}
@keyframes cbDot_l{{0%,80%,100%{{transform:scale(.65);opacity:.4;}}40%{{transform:scale(1);opacity:1;}}}}
.st-key-cb_l_fab{{position:fixed!important;bottom:24px!important;{_side_l}:24px!important;z-index:10001!important;width:62px!important;}}
.st-key-cb_l_fab button{{width:62px!important;height:62px!important;border-radius:50%!important;font-size:26px!important;padding:0!important;background:linear-gradient(135deg,#C9A020 0%,#F5C800 100%)!important;color:#4A3200!important;border:none!important;animation:cbFabPulse_l 3s ease-in-out infinite!important;transition:transform .2s!important;}}
.st-key-cb_l_fab button:hover{{transform:scale(1.12) translateY(-2px)!important;}}
.st-key-cb_l_panel{{position:fixed!important;bottom:102px!important;{_side_l}:24px!important;width:420px!important;max-width:94vw!important;background:#FFF9EE!important;border:1px solid rgba(201,160,32,.30)!important;border-radius:20px 20px 6px 20px!important;box-shadow:0 14px 52px rgba(74,50,0,.22)!important;z-index:10000!important;overflow:hidden!important;direction:{'rtl' if _rtl_l else 'ltr'}!important;}}
.st-key-cb_l_panel>div{{gap:0!important;}}
.cb-header{{background:linear-gradient(135deg,#4A3200 0%,#6B4800 100%);padding:14px 18px;border-bottom:2px solid #C9A020;display:flex;align-items:center;gap:12px;flex-shrink:0;}}
.cb-header .cb-ava{{width:40px;height:40px;border-radius:50%;background:transparent;display:flex;align-items:center;justify-content:center;flex-shrink:0;overflow:hidden;box-shadow:0 2px 10px rgba(197,160,32,.38);}}
.cb-title{{font-weight:700;font-size:15px;color:#F5C800;font-family:'Fraunces',serif;}}
.cb-status{{font-size:12px;color:rgba(245,200,0,.70);margin-top:2px;display:flex;align-items:center;gap:6px;}}
.cb-status-dot{{width:7px;height:7px;border-radius:50%;background:#4CAF50;animation:cbStatus_l 2s ease-in-out infinite;flex-shrink:0;}}
.cb-body{{padding:16px 16px 8px;background:#FFF9EE;max-height:400px;overflow-y:auto;display:flex;flex-direction:column;gap:10px;}}
.cb-bot{{background:#fff;border:.5px solid rgba(201,160,32,.38);border-radius:14px 14px 14px 3px;padding:12px 16px;font-size:14px;max-width:85%;align-self:flex-start;color:#1A1200;line-height:1.65;box-shadow:0 2px 8px rgba(74,50,0,.06);}}
.cb-user{{background:linear-gradient(135deg,#C9A020 0%,#B08010 100%);color:#fff;font-weight:600;border-radius:14px 14px 3px 14px;padding:12px 16px;font-size:14px;max-width:85%;align-self:flex-end;line-height:1.65;box-shadow:0 4px 14px rgba(201,160,32,.30);}}
.cb-time{{font-size:10px;color:rgba(74,50,0,.38);margin-top:4px;}}
.cb-typing{{display:flex;align-items:center;gap:4px;padding:12px 18px!important;min-width:55px;}}
.cb-dot{{display:inline-block;width:8px;height:8px;border-radius:50%;background:#C9A020;opacity:.6;animation:cbDot_l 1.4s ease-in-out infinite;}}
.cb-dot:nth-child(2){{animation-delay:.22s;}}.cb-dot:nth-child(3){{animation-delay:.44s;}}
.cb-body::-webkit-scrollbar{{width:4px;}}.cb-body::-webkit-scrollbar-thumb{{background:rgba(201,160,32,.28);border-radius:4px;}}
.st-key-cb_l_panel div[data-testid="stForm"]{{border:none!important;padding:10px 16px 16px!important;background:#fff!important;border-top:1px solid rgba(201,160,32,.20)!important;}}
.st-key-cb_l_panel .stTextInput input{{border-radius:999px!important;border:1.5px solid rgba(201,160,32,.32)!important;font-size:14px!important;padding:10px 18px!important;color:#1A1200!important;background:#FFF9EE!important;}}
.st-key-cb_l_panel .stTextInput input:focus{{border-color:#C9A020!important;box-shadow:0 0 0 3px rgba(201,160,32,.14)!important;}}
.st-key-cb_l_panel div[data-testid="stFormSubmitButton"] button{{border-radius:50%!important;width:44px!important;height:44px!important;padding:0!important;font-size:18px!important;background:linear-gradient(135deg,#C9A020,#F5C800)!important;color:#4A3200!important;border:none!important;box-shadow:0 3px 12px rgba(201,160,32,.32)!important;transition:opacity .18s,filter .18s!important;}}
.st-key-cb_l_panel [data-testid="InputInstructions"]{{display:none!important;}}
.st-key-cb_l_panel div[data-testid="stForm"]:has(input:placeholder-shown) div[data-testid="stFormSubmitButton"] button{{opacity:.35!important;filter:grayscale(70%)!important;cursor:not-allowed!important;pointer-events:none!important;box-shadow:none!important;}}
.st-key-cb_l_lang_btns{{background:#FFF9EE!important;padding:4px 12px 12px!important;}}
.st-key-cb_l_lang_btns [data-testid="stColumns"]{{gap:4px!important;}}
.st-key-cb_l_lang_btns button{{font-size:12px!important;font-weight:600!important;color:#6B4800!important;background:rgba(201,160,32,.10)!important;border:1.5px solid rgba(201,160,32,.45)!important;border-radius:999px!important;padding:5px 4px!important;min-height:0!important;height:auto!important;width:100%!important;white-space:nowrap!important;transition:background .15s,color .15s!important;}}
.st-key-cb_l_lang_btns button:hover{{background:#C9A020!important;color:#fff!important;border-color:#C9A020!important;}}
{_fab_img_css_l}{_dis_css_l}
</style>""", unsafe_allow_html=True)

    # FAB
    if st.button("×" if st.session_state.chat_open else "·", key="cb_l_fab"):
        st.session_state.chat_open = not st.session_state.chat_open
        st.rerun()

    if st.session_state.chat_open:
        _av_l = (
            f'<img src="data:image/png;base64,{_rb64_l}" '
            f'style="width:40px;height:40px;border-radius:50%;object-fit:cover;">'
            if _rb64_l else '<span style="font-size:22px;"></span>'
        )
        with st.container(key="cb_l_panel"):
            st.markdown(f"""
<div class="cb-header">
  <div class="cb-ava">{_av_l}</div>
  <div>
    <div class="cb-title">{t('chat_title')}</div>
    <div class="cb-status"><span class="cb-status-dot"></span>{t('chat_online')}</div>
  </div>
</div>""", unsafe_allow_html=True)
            st.markdown(f'<div class="cb-body">{_bub_l(_rtl_l)}</div>', unsafe_allow_html=True)

            if _lc_l is None:
                with st.container(key="cb_l_lang_btns"):
                    _lc1, _lc2, _lc3, _lc4 = st.columns(4)
                    for _lcol, (_lcode, _llbl) in zip(
                        [_lc1, _lc2, _lc3, _lc4],
                        [("ar","العربية"),("fr","Français"),("en","English"),("darija","الدارجة")]
                    ):
                        with _lcol:
                            if st.button(_llbl, key=f"cb_l_lp_{_lcode}"):
                                st.session_state.langue_choisie    = _lcode
                                st.session_state.chatbot_lang_mode = _lcode
                                st.session_state.conversation_lang = None
                                st.session_state.chat_lang_picked  = True
                                st.rerun()

            with st.form("cb_l_form", clear_on_submit=True):
                _lci, _lcb2 = st.columns([5, 1])
                with _lci:
                    _linp = st.text_input(
                        "msg", label_visibility="collapsed",
                        placeholder=t("chat_ph") if _lc_l else "Choisissez d'abord une langue ↑",
                        disabled=(_lc_l is None),
                    )
                with _lcb2:
                    _lsent = st.form_submit_button("➤")

            if _lsent and _linp and _linp.strip() and not st.session_state.get("_chat_pending"):
                st.session_state.chat_lang_picked = True
                _amsg_l("user", _linp.strip())
                st.session_state["_chat_pending"] = _linp.strip()
                st.rerun()

            if st.session_state.get("_chat_pending"):
                _lpm = st.session_state.pop("_chat_pending")
                _lrep = repondre_chat(_lpm, engines)
                _amsg_l("assistant", _lrep)
                _ldid = st.session_state.get("dossier_id", "")
                if _ldid:
                    _save_conv_l(_ldid, st.session_state.messages)
                st.rerun()
