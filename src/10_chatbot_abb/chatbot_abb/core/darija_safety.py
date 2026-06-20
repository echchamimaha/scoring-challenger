"""
core/darija_safety.py
Filtre de sécurité linguistique Darija + simplification ML → humain
Garantit un vocabulaire professionnel bancaire approprié.
"""

import re

# ══════════════════════════════════════════════════════════════
# PATTERNS MORPHOLOGIQUES — couvrent toutes les conjugaisons
# Compilés une seule fois pour la performance
# ══════════════════════════════════════════════════════════════
REGEX_INTERDITS_MORPHO = [
    # Racine nqawd/9awd — toutes conjugaisons (problème signalé par user)
    # nqawdo, nqawdou, nqawdu, nqawdna, nqawdat, yqawdo, tqawdo…
    (re.compile(r'\bn[q9]aw[dt][aouein]\w*\b', re.IGNORECASE), "n3awdo"),
    (re.compile(r'\b[yt][q9]aw[dt]\w*\b', re.IGNORECASE), "n3awdo"),
    # kss* — vulgarité marocaine (toutes formes)
    (re.compile(r'\bkss[ek7]?\w*\b', re.IGNORECASE), ""),
    # 7mer/7mar/hmara — insulte (idiot)
    (re.compile(r'\b7?[hH]m[ae]r[a]?\b', re.IGNORECASE), ""),
    # q*bh* — grossier (toutes formes)
    (re.compile(r'\b[q9][a7]b[ha]\w*\b', re.IGNORECASE), ""),
]

# ══════════════════════════════════════════════════════════════
# PATTERNS DONNÉES CONFIDENTIELLES — ne jamais révéler au client
# ══════════════════════════════════════════════════════════════
REGEX_DONNEES_SENSIBLES = [
    re.compile(r'PD[-_]?(PIT|TTC)\s*[=:]?\s*[\d.]+\s*%?', re.IGNORECASE),
    re.compile(r'SHAP\s*[=+\-]?\s*[\d.]+', re.IGNORECASE),
    re.compile(r'seuil\s*[=:]\s*0?\.\d+', re.IGNORECASE),
    re.compile(r'marge\s*[=:]\s*[+\-]?[\d.]+\s*%?', re.IGNORECASE),
    # Probabilités brutes dans contexte ML uniquement (explicitement labellisées)
    re.compile(r"probabilit[eé]\w*\s*(?:de\s+(?:d[eé]faut\s*)?)?[=:]\s*[\d.,]+\s*%?", re.IGNORECASE),
    re.compile(r"proba\s+dyal\s+risque\s+hiya\s+[\d.,]+\s*%?", re.IGNORECASE),
    re.compile(r"l[-\s]?proba\s+\w+\s+[\d.,]+", re.IGNORECASE),
    # CORRECTIF : NE PAS filtrer les pourcentages de taux (58.3%, 41.7%, etc.)
    # Supprimer UNIQUEMENT les probabilités de précision brute (2+ décimales ex: 67.32%)
    # ou les valeurs décimales inférieures à 1 qui ressemblent à des PD-ML (0.673...)
    re.compile(r'\b0\.\d{2,}\b(?!\s*(?:MAD|%|mois|ans))', re.IGNORECASE),  # 0.673 (PD décimal)
    re.compile(r'\b\d{2,3}[.,]\d{2,}\s*%', re.IGNORECASE),                 # 67.32% (2+ décimales)
]

# ══════════════════════════════════════════════════════════════
# MOTS INTERDITS — à ne jamais utiliser dans un contexte bancaire
# ══════════════════════════════════════════════════════════════
MOTS_INTERDITS_DARIJA = [
    # Mots vulgaires / grossiers — formes exactes (les variantes sont gérées par REGEX_INTERDITS_MORPHO)
    "nqawdou", "nqawdu", "nqawdo", "nqawdna", "nqawdat",
    "yqawdou", "yqawdo", "yqawdu","tqawed"
    "tqawdou", "tqawdo", "tqawdu","khra ", "khrat", "khraou",
    "ksskhom", "ksekh", "ksikh", "kssek",
    "kabda", "3qel", "hmaq", "balid",
    "hmar", "7mar", "hmara", "7mara",
    "zmel", "qahba", "sharmouta", "labghay",
    "ma3qoul","t9awed","sir tekhra ","t7awa ",'t7wi ',"t7awt","t7wi","t7awt","t7awt","t7awt",   
    # Expressions trop familières / offensantes
    "wahd l-khara", "wahd l-7maq", "wahd l-hmaq","ghe kat kherbe9","tkharbe9" ,"ach kat khewer ","tkharbe9","katrewen "
    "mochkil 3andek bezzaf", "3andek bzzaf mochkil",
    "nta 7maq", "ntia 7mara", "nta hmaq",
    # Répétitions robotiques à supprimer
    "khass n9awdo n7esbu l-dossier mn jdid",
    "n9awno l-hal dyalek",
    "nta9adna f wa9t qrib bach n3awdo l-mo3ad",
    "n9awno l-istifaa dyalek",
    "n3awdo l-dossier dyalek mn jdid w n9awno l-hal",
    "khasni njib décision dyalek",
    "njib décision dyalek",
    "khass nkamlo dossier dyalek mn jdid",
    # Termes techniques qui ne doivent jamais apparaître côté client
    "PD-PIT", "PD-TTC", "PD_PIT", "PD_TTC",
    "feature importance", "gradient boosting",
    "machine learning score","votre score ML","scoring interne",
]

# ══════════════════════════════════════════════════════════════
# SUBSTITUTIONS — remplacer les termes problématiques
# ══════════════════════════════════════════════════════════════
SUBSTITUTIONS = {
    # Répétitions → variantes naturelles
    "khass n9awdo n7esbu": "momkin n3awdo n7esbo",
    "n9awno l-hal": "nl9aw 7al",
    "n9awno mudda": "n3adlu l-mudda",
    "n9awno mablagh": "n3adlu l-mablagh",
    "n9awno taux": "n3adlu t-taux",
    "nqawdou": "n3awdo",
    "nqawdu": "n3awdo",
    # Termes trop techniques → humain
    "PD-PIT": "",  # supprimer
    "PD-TTC": "",  # supprimer
    "SHAP": "",
    "seuil: 0.56": "",
    "marge:": "",
    "features": "7wayej",
    "scoring interne": "ta9yim dyalna",
}

# ══════════════════════════════════════════════════════════════
# SIMPLIFICATION ML → DARIJA HUMAINE
# ══════════════════════════════════════════════════════════════
def simplifier_proba(proba: float, langue: str = "darija") -> str:
    """Convertit probabilité ML en niveau de risque humain."""
    if proba < 0.38:
        return {
            "darija": "dossier dyalek mzyan — khatar 9lil",
            "fr":     "votre dossier est solide — risque faible",
            "ar":     "ملفك جيد — مخاطر منخفضة",
            "en":     "your file is solid — low risk",
        }.get(langue, "votre dossier est solide")
    elif proba < 0.56:
        return {
            "darija": "kayen chi khatar f dossier dyalek, khass nchoufo wach momkin n7sno",
            "fr":     "il y a un risque modéré dans votre dossier, voyons comment l'améliorer",
            "ar":     "هناك بعض المخاطر في ملفك، لنرى كيف يمكن تحسينه",
            "en":     "there is moderate risk in your file, let's see how to improve it",
        }.get(langue, "risque modéré")
    else:
        return {
            "darija": "l-bank kaychuf khatar kbir f dossier dyalek f-had l-wa9t",
            "fr":     "la banque détecte un risque élevé dans votre dossier actuellement",
            "ar":     "البنك يرى مخاطر عالية في ملفك حالياً",
            "en":     "the bank detects high risk in your file currently",
        }.get(langue, "risque élevé")


def simplifier_note_abb(note: str, langue: str = "darija") -> str:
    """Traduit la note ABB en explication client simple."""
    notes_map = {
        "BBB": {"darija": "no9ta dyalek 3aliya bzaf — profil mzyan bzaf", "fr": "excellent profil"},
        "BBB-": {"darija": "no9ta dyalek 3aliya — profil mzyan", "fr": "très bon profil"},
        "BB+": {"darija": "no9ta dyalek mzyana bezzaf — khatar 9lil", "fr": "très bon profil"},
        "BB":  {"darija": "no9ta dyalek mzyana — dossier mzyan", "fr": "bon profil"},
        "BB-": {"darija": "no9ta dyalek metwesta — kayen shi 7wayej khasna n7esnohom", "fr": "profil moyen"},
        "B+":  {"darija": "no9ta dyalek metwesta chwiya — khasso n7esno chi 7wayej", "fr": "profil acceptable"},
        "B":   {"darija": "no9ta dyalek f-l-wassat — kayen chi khatar khasna n3aljo", "fr": "profil avec risque modéré"},
        "B-":  {"darija": "no9ta dyalek danya chwiya — khasso nzido wra9 bach t7san", "fr": "profil risqué"},
        "CCC+":{"darija": "no9ta dyalek danya — dossier 3andou bzzaf mchakil", "fr": "profil très risqué"},
    }
    if note in notes_map:
        return notes_map[note].get(langue, notes_map[note]["fr"])
    return {
        "darija": f"no9ta ABB dyalek hiya {note}",
        "fr":     f"votre note ABB est {note}",
    }.get(langue, f"note {note}")


def simplifier_shap_variable(feature: str, direction: str, valeur: float, langue: str = "darija") -> str:
    """Convertit une variable SHAP en phrase humaine simple."""
    is_risque = direction == "RISQUE"

    PHRASES = {
        "duree_credit_mois": {
            "RISQUE": {
                "darija": "muddat l-credit twila chwiya — hadi kayzid f lkhatar",
                "fr":     "la durée du crédit est longue — cela augmente le risque",
                "ar":     "مدة القرض طويلة نسبياً — وهذا يزيد من المخاطر",
                "en":     "the loan duration is long — this increases perceived risk",
            },
            "PROTECTEUR": {
                "darija": "muddat l-credit mnasba mzayan",
                "fr":     "la durée du crédit est bien calibrée",
                "ar":     "مدة القرض مناسبة ومدروسة جيداً",
                "en":     "the loan duration is well calibrated",
            },
        },
        "taux_endettement": {
            "RISQUE": {
                "darija": "nissba dyal d-dyun dyalek 3alya — khasso n9elsso",
                "fr":     "votre taux d'endettement est élevé — il faut le réduire",
                "ar":     "نسبة مديونيتك مرتفعة — يجب تخفيضها",
                "en":     "your debt ratio is high — it needs to be reduced",
            },
            "PROTECTEUR": {
                "darija": "nissba dyal d-dyun dyalek mzyana",
                "fr":     "votre taux d'endettement est bien maîtrisé",
                "ar":     "نسبة مديونيتك في حدود المعقول — هذا إيجابي",
                "en":     "your debt ratio is well managed — this is positive",
            },
        },
        "EXT_SOURCE_MEAN": {
            "RISQUE": {
                "darija": "l-historique dyalek f-d-dyun 9dim chwiya",
                "fr":     "votre historique de crédit est limité",
                "ar":     "سجلك الائتماني الخارجي محدود أو غير متاح",
                "en":     "your external credit history is limited or unavailable",
            },
            "PROTECTEUR": {
                "darija": "l-historique dyalek f-d-dyun mzyan bezzaf",
                "fr":     "votre historique de crédit est excellent",
                "ar":     "سجلك الائتماني الخارجي ممتاز — ميزة كبيرة",
                "en":     "your external credit history is excellent — a major asset",
            },
        },
        "anciennete_emploi_ans": {
            "RISQUE": {
                "darija": "l-khedma dyalek mazal jdida chwiya — khasso ykoun andek 3am dyal a9damiya kamla",
                "fr":     "votre ancienneté est insuffisante — 1 an requis",
                "ar":     "أقدميتك في العمل غير كافية — يُشترط سنة على الأقل",
                "en":     "your employment seniority is insufficient — 1 year required",
            },
            "PROTECTEUR": {
                "darija": "l-9adimiya dyalek f-l-khidma mzyana bzaf",
                "fr":     "votre ancienneté professionnelle est un point fort",
                "ar":     "أقدميتك المهنية نقطة قوة في ملفك",
                "en":     "your professional seniority is a strong point",
            },
        },
        "AMT_GOODS_PRICE": {
            "RISQUE": {
                "darija": "taman d-dar aw l-bien 3ali chwiya mo9aranatan m3a l-qard",
                "fr":     "la valeur du bien est élevée par rapport au crédit",
                "ar":     "قيمة العقار أو السلعة مرتفعة نسبياً مقارنة بالقرض",
                "en":     "the property value is high relative to the loan amount",
            },
            "PROTECTEUR": {
                "darija": "taman d-dar mnaseb mzayan m3a l-qard",
                "fr":     "la valeur du bien est cohérente avec le crédit",
                "ar":     "قيمة العقار متناسبة مع القرض المطلوب",
                "en":     "the property value is consistent with the loan amount",
            },
        },
        "profession_groupe_conso": {
            "RISQUE": {
                "darija": "naw3 l-khidma dyalek 3andou chwiya dyal khatar statistiquement",
                "fr":     "votre catégorie professionnelle présente un risque statistique",
                "ar":     "فئتك المهنية تُظهر مخاطر إحصائية أعلى",
                "en":     "your professional category shows a statistically higher risk",
            },
            "PROTECTEUR": {
                "darija": "naw3 l-khidma dyalek mawtou9 fih",
                "fr":     "votre profil professionnel est rassurant",
                "ar":     "ملفك المهني مطمئن ومناسب",
                "en":     "your professional profile is reassuring",
            },
        },
        "CODE_GENDER": {
            "RISQUE": {
                "darija": "profil dyalek 3andou chwiya adrar 3la ta9yim",
                "fr":     "votre profil a un léger impact sur l'évaluation",
                "ar":     "ملفك الشخصي له تأثير طفيف على التقييم",
                "en":     "your profile has a slight impact on the evaluation",
            },
            "PROTECTEUR": {
                "darija": "profil dyalek mzayan f-l-ta9yim",
                "fr":     "votre profil est favorable dans l'évaluation",
                "ar":     "ملفك الشخصي إيجابي في التقييم",
                "en":     "your profile is favorable in the evaluation",
            },
        },
        "anciennete_bancaire_ans": {
            "RISQUE": {
                "darija": "nta 3amil jdid 3andna — sijil l banki mazal 9sir",
                "fr":     "vous êtes un client récent — historique bancaire limité",
                "ar":     "أنت عميل حديث لدينا — السجل البنكي لا يزال قصيراً",
                "en":     "you are a recent client — limited banking track record",
            },
            "PROTECTEUR": {
                "darija": "wfak l Al Barid Bank m9addar bzaf",
                "fr":     "votre fidélité à Al Barid Bank est appréciée",
                "ar":     "ولاؤك لبنك البريد محل تقدير كبير",
                "en":     "your loyalty to Al Barid Bank is greatly valued",
            },
        },
        "reste_a_vivre": {
            "RISQUE": {
                "darija": "chi li kayb9a 3andek b3d l-qist 9lil bzaf — aqal men 1500 MAD",
                "fr":     "votre reste à vivre après mensualité est insuffisant (< 1 500 MAD)",
                "ar":     "ما يتبقى لك بعد القسط غير كافٍ — أقل من 1500 درهم",
                "en":     "your remaining income after the payment is insufficient (< 1,500 MAD)",
            },
            "PROTECTEUR": {
                "darija": "chi li kayb9a 3andek b3d l-qist mri7 — hada mzyan",
                "fr":     "votre reste à vivre après mensualité est confortable",
                "ar":     "ما يتبقى لك بعد القسط مريح — هذا إيجابي",
                "en":     "your remaining income after the payment is comfortable",
            },
        },
        "age_ans": {
            "RISQUE": {
                "darija": "3omrek f nihayt l-qard kayghadi foq l-7add l-masmo7 bih",
                "fr":     "votre âge en fin de crédit dépasse la limite autorisée de 60 ans",
                "ar":     "عمرك في نهاية القرض يتجاوز الحد الأقصى المسموح به (60 سنة)",
                "en":     "your age at loan maturity exceeds the allowed limit of 60 years",
            },
            "PROTECTEUR": {
                "darija": "3omrek mzayan m3a l-mudda l-tat9alba",
                "fr":     "votre profil d'âge est bien adapté à cette durée",
                "ar":     "عمرك مناسب جيداً لهذه المدة",
                "en":     "your age profile is well suited to this duration",
            },
        },
    }

    side = "RISQUE" if is_risque else "PROTECTEUR"
    if feature in PHRASES and side in PHRASES[feature]:
        return PHRASES[feature][side].get(langue, PHRASES[feature][side]["fr"])

    # Fallback générique
    if is_risque:
        return {
            "darija": f"kayen 3andek  mochkil f-{feature.replace('_',' ')}",
            "fr":     f"ce facteur contribue négativement",
        }.get(langue, "facteur défavorable")
    return {
        "darija": f"{feature.replace('_',' ')} mzyan f-dossier dyalek",
        "fr":     "facteur favorable",
    }.get(langue, "facteur favorable")


# ══════════════════════════════════════════════════════════════
# FILTRE POST-GÉNÉRATION
# ══════════════════════════════════════════════════════════════
# ── Openers interdits (système prompt les liste mais le LLM les génère quand même) ─
_OPENERS_INTERDITS = [
    # Français
    r'^bien\s+s[uû]r\s*[!,]?\s*',
    r'^certainement\s*[!,]?\s*',
    r'^absolument\s*[!,]?\s*',
    r'^avec\s+plaisir\s*[!,]?\s*',
    r'^excellente\s+question\s*[!,]?\s*',
    r'^bonne\s+question\s*[!,]?\s*',
    r'^je\s+suis\s+là\s+pour\s+vous\s+accompagner[^.]*\.\s*',
    r'^tout\s+à\s+fait\s*[!,]?\s*',
    # Darija
    r'^wakha\s+mzyan\s*[!,]?\s*',
    r'^mzyan\s+wakha\s*[!,]?\s*',
    r'^safi\s+mzyan\s*[!,]?\s*',
    # Anglais
    r'^of\s+course\s*[!,]?\s*',
    r'^certainly\s*[!,]?\s*',
    r'^absolutely\s*[!,]?\s*',
    r'^great\s+question\s*[!,]?\s*',
    r'^sure\s*[!,]?\s*',
]
_OPENERS_RE = [re.compile(p, re.IGNORECASE) for p in _OPENERS_INTERDITS]

# ── Termes techniques ML à supprimer des réponses ─────────────
_ML_TERMS_RE = re.compile(
    r'\b(LightGBM|XGBoost|RandomForest|Random\s+Forest|Gradient\s+Boosting|'
    r'machine\s+learning|modèle\s+ML|feature\s+importance|PD[-_]?PIT|PD[-_]?TTC|'
    r'régression\s+logistique|logistic\s+regression|algorithme\s+(?:de\s+)?(?:scoring|crédit)|'
    r'valeurs?\s+SHAP|SHAP\s+valeurs?)\b',
    re.IGNORECASE,
)


def filtrer_reponse(reponse: str, langue: str = "darija") -> str:
    """
    Filtre la réponse générée par Groq :
    0. Patterns morphologiques (conjugaisons verbales dangereuses)
    0b. Suppression openers interdits (Bien sûr!, Certainement!, etc.)
    0c. Suppression termes ML techniques dans la réponse finale
    1. Mots interdits + substitutions (darija/ar uniquement)
    2. Données confidentielles (probabilités brutes, PD, SHAP)
    3. Déduplication phrases (supprime répétitions exactes/quasi)
    4. Longueur max 5 phrases
    5. Nettoyage espaces
    """
    if not reponse:
        return reponse

    rep = reponse

    # 0b. Supprimer les openers interdits en début de réponse
    for opener_re in _OPENERS_RE:
        rep = opener_re.sub('', rep, count=1)
    # Remettre la majuscule si on a supprimé le début
    rep = rep.strip()
    if rep and rep[0].islower():
        rep = rep[0].upper() + rep[1:]

    # 0c. Supprimer les termes ML techniques qui ne doivent jamais apparaître côté client
    rep = _ML_TERMS_RE.sub('notre système d\'évaluation', rep)

    # 0a. Remove hallucinated non-Latin/non-Arabic Unicode (CJK, Vietnamese, etc.)
    # Keeps: Basic Latin, Latin Extended, Arabic, common punctuation
    rep = re.sub(
        r'[ᄀ-ᇿ⺀-⿿　-〿぀-ヿ'
        r'㄀-ㄯ㐀-䶿一-鿿가-힯'
        r'豈-﫿Ḁ-ỿ]',  # last range = Latin Extended Additional (Vietnamese)
        '', rep
    )

    # 0. Patterns morphologiques
    for pattern, remplacement in REGEX_INTERDITS_MORPHO:
        rep = pattern.sub(remplacement, rep)

    # 1. Mots interdits et substitutions — appliqués uniquement sur darija/ar
    if langue in ("darija", "ar"):
        rep_lower = rep.lower()
        for mot in MOTS_INTERDITS_DARIJA:
            if mot.lower() in rep_lower:
                safe = SUBSTITUTIONS.get(mot, "")
                rep  = re.sub(re.escape(mot), safe, rep, flags=re.IGNORECASE)
                rep_lower = rep.lower()
        for problematique, correct in SUBSTITUTIONS.items():
            if problematique.lower() in rep.lower():
                rep = re.sub(re.escape(problematique), correct, rep, flags=re.IGNORECASE)

    # 2. Données confidentielles — regex sémantiques
    for pattern in REGEX_DONNEES_SENSIBLES:
        rep = pattern.sub('', rep)

    termes_confidentiels = [
        r'PD-PIT\s*:?\s*[\d.]+%?',
        r'PD-TTC\s*:?\s*[\d.]+%?',
        r'SHAP\s*[=:]\s*[+\-]?[\d.]+',
        r'seuil\s*:?\s*[\d.]+',
        r'marge\s*:?\s*[+\-]?[\d.]+%?',
        r'\+[\d.]{4,}',
        r'(?<!\d)-[\d.]{4,}',
    ]
    for pattern in termes_confidentiels:
        rep = re.sub(pattern, '', rep, flags=re.IGNORECASE)

    # 3. Déduplication phrases + clauses intra-phrase
    phrases = [p.strip() for p in re.split(r'[.!?]\s+', rep) if p.strip()]

    # 3a. Dédup inter-phrases (supprime phrases quasi-identiques)
    # Checks: exact match, 45-char prefix (élargi pour éviter faux positifs)
    phrases_uniques: list[str] = []
    seen_norm:  set[str] = set()
    for p in phrases:
        norm     = re.sub(r'\s+', ' ', p.lower().strip())
        prefix45 = norm[:45]
        if norm and norm not in seen_norm and prefix45 not in seen_norm:
            seen_norm.add(norm)
            seen_norm.add(prefix45)
            phrases_uniques.append(p)

    # 3b. Dédup intra-phrase : pattern "A, w A" (clause répétée dans la même phrase)
    # Exemple : "L-mochkil hiya X, w X" → réduit à "L-mochkil hiya X"
    phrases_clean: list[str] = []
    for phrase in phrases_uniques:
        for sep_pat in (r',\s*w\s+', r',\s*u\s+', r',\s*wa\s+', r',\s*et\s+', r',\s*and\s+'):
            parts = re.split(sep_pat, phrase, maxsplit=1, flags=re.IGNORECASE)
            if len(parts) == 2:
                c1, c2 = parts[0].strip(), parts[1].strip()
                words1 = c1.lower().split()
                c2_low = c2.lower()
                # Si ≥ 5 mots consécutifs de c1 apparaissent dans c2 → répétition
                is_repeat = any(
                    ' '.join(words1[i:i + 5]) in c2_low
                    for i in range(max(0, len(words1) - 4))
                )
                if is_repeat:
                    phrase = c1  # garder seulement la première clause
                    break
        phrases_clean.append(phrase)

    # 4. Limiter à 5 phrases (augmenté pour les réponses complexes multi-étapes)
    phrases_clean = phrases_clean[:5]

    # Réassembler rep depuis les phrases filtrées
    if phrases_clean:
        rep = '. '.join(phrases_clean)
        if rep and rep[-1] not in '.!?':
            rep += '.'

    # 5. Nettoyage final
    rep = re.sub(r'\s+', ' ', rep).strip()
    rep = re.sub(r',\s*,', ',', rep)
    rep = re.sub(r'\.\s*\.', '.', rep)
    rep = re.sub(r'\s+([.,!?])', r'\1', rep)

    return rep or reponse


def verifier_vocabulaire(texte: str) -> dict:
    """Vérifie si le texte contient des mots inappropriés."""
    texte_l = texte.lower()
    problemes = [m for m in MOTS_INTERDITS_DARIJA if m.lower() in texte_l]
    return {
        "ok":       len(problemes) == 0,
        "problemes": problemes,
    }