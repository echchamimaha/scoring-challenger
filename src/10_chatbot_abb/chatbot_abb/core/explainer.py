"""
core/explainer.py
Transforme les valeurs SHAP techniques en explications humaines.
Pipeline : SHAP values → phrases naturelles FR / AR / Darija
"""

from core.darija_safety import simplifier_proba, simplifier_note_abb

# ── Mapping features → explications humaines ──────────────────
FEATURE_EXPLICATIONS = {
    "EXT_SOURCE_MEAN": {
        "risque": {
            "fr":     "Votre historique de crédit auprès d'autres organismes est limité ou absent",
            "ar":     "سجلك الائتماني لدى مؤسسات أخرى محدود أو غير موجود",
            "darija": "L-historique dyalek dial credit f-jha okhra mazyanche wla makayench",
            "en":     "Your credit history with external agencies is limited or absent",
        },
        "protecteur": {
            "fr":     "Votre historique de crédit externe est excellent — un atout majeur",
            "ar":     "سجلك الائتماني الخارجي ممتاز — ميزة كبيرة",
            "darija": "L-historique dyalek dial credit barra mzyan bzzaf — hada 7ayyed",
            "en":     "Your external credit history is excellent — a major asset",
        },
    },
    "taux_endettement": {
        "risque": {
            # Les valeurs réelles sont injectées dynamiquement dans generer_explication_complete
            "fr":     "Votre taux d'endettement actuel dépasse le plafond réglementaire de 40%",
            "ar":     "نسبة مديونيتك الحالية تتجاوز الحد التنظيمي البالغ 40%",
            "darija": "Nssba dyal d-dyun dyalek katfut l-7add li 7ddat Bank Al-Maghrib: 40%",
            "en":     "Your current debt-to-income ratio exceeds the regulatory cap of 40%",
        },
        "protecteur": {
            "fr":     "Votre taux d'endettement est maîtrisé — c'est positif",
            "ar":     "نسبة مديونيتك منضبطة — هذا إيجابي",
            "darija": "Nssba dyal d-dyun dyalek mzyana — hada 7ayyed",
            "en":     "Your debt ratio is well managed — this is positive",
        },
    },
    "anciennete_emploi_ans": {
        "risque": {
            "fr":     "Votre ancienneté dans l'emploi actuel est insuffisante (moins d'1 an requis)",
            "ar":     "أقدميتك في عملك الحالي غير كافية (يُشترط سنة على الأقل)",
            "darija": "L-9adimiya dyalek f-l-khidma dakhi mazal m9assra (khassa sna)",
            "en":     "Your seniority in your current job is insufficient (1 year required)",
        },
        "protecteur": {
            "fr":     "Votre ancienneté professionnelle est un point fort de votre dossier",
            "ar":     "أقدميتك المهنية نقطة قوة في ملفك",
            "darija": "L-9adimiya dyalek f-l-khidma 7ayyed bzzaf f-dossier",
            "en":     "Your professional seniority is a strong point of your application",
        },
    },
    "anciennete_bancaire_ans": {
        "risque": {
            "fr":     "Vous êtes un client récent chez Al Barid Bank — l'historique est limité",
            "ar":     "أنت عميل حديث في البريد بنك — السجل محدود",
            "darija": "Nta 3amil jdid 3andna f Al Barid — l-historique mazal 9sir",
            "en":     "You are a recent Al Barid Bank client — limited track record",
        },
        "protecteur": {
            "fr":     "Votre fidélité à Al Barid Bank est appréciée et valorisée",
            "ar":     "ولاؤك لبنك البريد محل تقدير",
            "darija": "L-wafa dyalek l Al Barid Bank mhella w m9addara",
            "en":     "Your loyalty to Al Barid Bank is appreciated",
        },
    },
    "duree_credit_mois": {
        "risque": {
            "fr":     "La durée du crédit demandée est longue, ce qui augmente le risque perçu",
            "ar":     "مدة القرض المطلوبة طويلة، مما يزيد المخاطر المتصورة",
            "darija": "Mudda dyal l-qard tat9alba twila, had chi kay zid f-risque",
            "en":     "The requested loan duration is long, increasing the perceived risk",
        },
        "protecteur": {
            "fr":     "La durée du crédit est raisonnable et bien calibrée",
            "ar":     "مدة القرض معقولة ومدروسة جيداً",
            "darija": "Mudda dyal l-qard mzyana w m9assba mzayan",
            "en":     "The loan duration is reasonable and well calibrated",
        },
    },
    "age_ans": {
        "risque": {
            "fr":     "Votre âge par rapport à la durée du crédit dépasse la limite de 60 ans en fin de contrat",
            "ar":     "عمرك مع مدة القرض يتجاوز حد 60 سنة عند انتهاء العقد",
            "darija": "3omrek m3a mudda dyal l-qard katfat 7add 60 sna men 3and l-akhir",
            "en":     "Your age plus loan duration exceeds the 60-year limit at maturity",
        },
        "protecteur": {
            "fr":     "Votre profil d'âge est favorable pour ce crédit",
            "ar":     "ملفك العمري مناسب لهذا القرض",
            "darija": "3omrek mzayan bla hta mouchkil m3a had l-qard",
            "en":     "Your age profile is favorable for this credit",
        },
    },
    "AMT_CREDIT": {
        "risque": {
            "fr":     "Le montant demandé est élevé par rapport à votre capacité de remboursement",
            "ar":     "المبلغ المطلوب مرتفع مقارنة بقدرتك على السداد",
            "darija": "L-mablagh li tat9aleb 3ali bzaf mkiyas m3a 9udrtk 3la l-adat",
            "en":     "The requested amount is high relative to your repayment capacity",
        },
        "protecteur": {
            "fr":     "Le montant demandé est cohérent avec votre capacité de remboursement",
            "ar":     "المبلغ المطلوب متناسق مع قدرتك على السداد",
            "darija": "L-mablagh li tat9aleb mn9jm m3a 9udrtk 3la l-adat",
            "en":     "The requested amount is consistent with your repayment capacity",
        },
    },
    "AMT_ANNUITY": {
        "risque": {
            "fr":     "La mensualité représente une part trop importante de vos revenus",
            "ar":     "القسط الشهري يمثل نسبة كبيرة جداً من دخلك",
            "darija": "L-qist shri kbir bzaf mkiyas m3a l-mdakhel dyalek",
            "en":     "The monthly payment is too large relative to your income",
        },
        "protecteur": {
            "fr":     "La mensualité est bien proportionnée par rapport à vos revenus",
            "ar":     "القسط الشهري متناسب جيداً مع دخلك",
            "darija": "L-qist shri mn9jm mzayan m3a l-mdakhel dyalek",
            "en":     "The monthly payment is well proportioned to your income",
        },
    },
    "flag_ext1_disponible": {
        "risque": {
            "fr":     "Aucun historique de crédit externe disponible — information manquante",
            "ar":     "لا يوجد سجل ائتماني خارجي متاح — معلومات ناقصة",
            "darija": "Makaynch ta historique dial credit men barra — ma3lumat na9sa",
            "en":     "No external credit history available — missing information",
        },
        "protecteur": {
            "fr":     "Votre historique externe est disponible et consulté favorablement",
            "ar":     "سجلك الخارجي متاح وتمت مراجعته بشكل إيجابي",
            "darija": "L-historique dyalek men barra mwjud w mzayan",
            "en":     "Your external history is available and reviewed favorably",
        },
    },
    "SKIP_SCORE_2": {
        "risque": {
            "fr":     "Votre score de crédit alternatif indique un risque modéré à élevé",
            "ar":     "درجة الائتمان البديلة لديك تشير إلى مخاطر متوسطة إلى مرتفعة",
            "darija": "Score dyal credit dyalek men jha okhra kaychir l-risque",
            "en":     "Your alternative credit score indicates moderate to high risk",
        },
        "protecteur": {
            "fr":     "Votre score de crédit alternatif est favorable",
            "ar":     "درجة الائتمان البديلة لديك إيجابية",
            "darija": "Score dyal credit dyalek men jha okhra mzayan",
            "en":     "Your alternative credit score is favorable",
        },
    },
    "reste_a_vivre": {
        "risque": {
            "fr":     "Le reste à vivre après mensualité est inférieur au minimum requis (1 500 MAD)",
            "ar":     "ما يتبقى بعد القسط أقل من الحد الأدنى المطلوب (1 500 درهم)",
            "darija": "Chi li kayb9a b3d l-qist aqal men l-7add (1 500 dirham)",
            "en":     "The remaining amount after payment is below the minimum (1,500 MAD)",
        },
        "protecteur": {
            "fr":     "Votre reste à vivre après mensualité est confortable",
            "ar":     "ما يتبقى لك بعد القسط مريح",
            "darija": "Chi li kayb9a 3andek b3d l-qist mri7 mzayan",
            "en":     "Your remaining amount after payment is comfortable",
        },
    },
    "profession_groupe_conso": {
        "risque": {
            "fr":     "Votre catégorie professionnelle présente un risque statistiquement plus élevé",
            "ar":     "فئتك المهنية تُظهر مخاطر إحصائية أعلى",
            "darija": "Categorie dyal l-khidma dyalek 3andha risque aktar",
            "en":     "Your professional category has a statistically higher risk profile",
        },
        "protecteur": {
            "fr":     "Votre profil professionnel est rassurant pour l'évaluation du dossier",
            "ar":     "ملفك المهني مطمئن لتقييم الملف",
            "darija": "Profil dyal l-khidma dyalek m9annen bzaf",
            "en":     "Your professional profile is reassuring for the evaluation",
        },
    },
}

# Fallback pour variables non mappées
FALLBACK_RISQUE = {
    "fr":     "Ce facteur contribue négativement à l'évaluation de votre dossier",
    "ar":     "هذا العامل يؤثر سلباً على تقييم ملفك",
    "darija": "Had l-3amil kaydir mochkil f-l-ta9yim dyal dossier dyalek",
    "en":     "This factor contributes negatively to your application evaluation",
}
FALLBACK_PROTECTEUR = {
    "fr":     "Ce facteur joue en votre faveur dans l'évaluation de votre dossier",
    "ar":     "هذا العامل يصب في مصلحتك في تقييم ملفك",
    "darija": "Had l-3amil kay3awnek f-l-ta9yim dyal dossier dyalek",
    "en":     "This factor works in your favor in the evaluation of your application",
}


def expliquer_variable(
    feature: str,
    direction: str,
    langue: str,
    client_data: dict = None,
) -> str:
    """
    Retourne l'explication humaine d'une variable SHAP.
    client_data : si fourni, injecte les vraies valeurs numériques dans le texte.
    """
    lang = langue if langue in ("fr","ar","darija","en") else "fr"
    cd   = client_data or {}

    if feature in FEATURE_EXPLICATIONS:
        side = "risque" if direction == "RISQUE" else "protecteur"
        base = FEATURE_EXPLICATIONS[feature][side].get(lang, FEATURE_EXPLICATIONS[feature][side]["fr"])

        # Injecter les vraies valeurs pour les features critiques
        if direction == "RISQUE":
            if feature == "taux_endettement":
                ted = float(cd.get("taux_endettement", 0))
                if ted > 0:
                    val = f"**{ted:.1%}**"
                    if lang == "fr":
                        return f"Votre taux d'endettement est de {val}, au-dessus du plafond réglementaire de 40%"
                    if lang == "darija":
                        return f"Nssba d-dyun dyalek hiya {val} — katfut l-7add l-9anuni dyal 40%"
                    if lang == "ar":
                        return f"نسبة مديونيتك {val} — تتجاوز الحد التنظيمي البالغ 40%"
                    if lang == "en":
                        return f"Your debt ratio is {val}, above the 40% regulatory cap"
            elif feature == "reste_a_vivre":
                rav = float(cd.get("reste_a_vivre", 0))
                if rav > 0:
                    val = f"**{rav:,.0f} MAD**"
                    if lang == "fr":
                        return f"Votre reste à vivre après mensualité est de {val}, en dessous du minimum de 1 500 MAD"
                    if lang == "darija":
                        return f"Chi li kayb9a 3andek b3d l-qist hwa {val} — aqal men l-7add: 1 500 MAD"
                    if lang == "ar":
                        return f"ما يتبقى لك بعد القسط هو {val} — أقل من الحد الأدنى 1 500 درهم"
                    if lang == "en":
                        return f"Your remaining income after the instalment is {val}, below the 1,500 MAD minimum"
            elif feature == "age_ans":
                age_fin = float(cd.get("age_fin_credit", 0))
                if age_fin > 0:
                    val = f"**{age_fin:.1f} ans**"
                    if lang == "fr":
                        return f"Votre âge en fin de crédit ({val}) dépasse la limite de 60 ans fixée par Al Barid Bank"
                    if lang == "darija":
                        return f"3omrek f nihayt l-qard ({val}) kayghadi foq l-7add: 60 3am"
                    if lang == "ar":
                        return f"عمرك في نهاية القرض ({val}) يتجاوز الحد الأقصى 60 سنة"
                    if lang == "en":
                        return f"Your age at credit end ({val}) exceeds the 60-year limit"
            elif feature == "anciennete_emploi_ans":
                anc = cd.get("anciennete_emploi_ans")
                if anc is not None:
                    try:
                        anc_f = float(anc)
                        mois  = int(round(anc_f * 12))
                        anc_str = (
                            f"**{mois} mois**" if anc_f < 1
                            else f"**{anc_f:.1f} an{'s' if anc_f >= 2 else ''}**"
                        )
                        if lang == "fr":
                            return (f"Votre ancienneté en emploi est de {anc_str}, "
                                    f"inférieure au minimum requis de 1 an")
                        if lang == "darija":
                            return (f"A9damiya dyalek f-l-khidma hiya {anc_str} "
                                    f"— aqal men sna li kat7tab l-bank")
                        if lang == "ar":
                            return (f"أقدميتك في العمل {anc_str} "
                                    f"— أقل من الحد الأدنى المطلوب سنة كاملة")
                        if lang == "en":
                            return (f"Your employment seniority is {anc_str}, "
                                    f"below the required 1-year minimum")
                    except (TypeError, ValueError):
                        pass

        return base

    # Fallback
    if direction == "RISQUE":
        return FALLBACK_RISQUE.get(lang, FALLBACK_RISQUE["fr"])
    return FALLBACK_PROTECTEUR.get(lang, FALLBACK_PROTECTEUR["fr"])


def generer_explication_complete(
    variables_critiques: list,
    decision: str,
    client_data: dict,
    langue: str = "fr",
) -> str:
    """
    Génère une explication complète lisible humainement.
    Utilisé directement dans les réponses chatbot quand l'utilisateur
    demande une explication du score/décision.
    """
    lang = langue if langue in ("fr","ar","darija","en") else "fr"

    proba   = float(client_data.get("_proba_ml",
                    client_data.get("proba_ml", 0)))
    note    = client_data.get("note_abb", "N/A")
    montant = float(client_data.get("montant_credit_mad", 0))
    revenu  = float(client_data.get("revenu_mensuel_MAD", 0))
    duree   = int(client_data.get("duree_credit_mois", 0) or 0)
    ted     = float(client_data.get("taux_endettement", 0))

    vars_risque = [v for v in variables_critiques if v.get("direction") == "RISQUE"]
    vars_prot   = [v for v in variables_critiques if v.get("direction") == "PROTECTEUR"]

    # ── Construire l'explication selon la langue ───────────────
    if lang == "darija":
        lines = []
        risque_h = simplifier_proba(proba, "darija")
        note_h   = simplifier_note_abb(note, "darija") if note and note != "N/A" else ""

        if decision == "ACCORD":
            lines.append(f"Dossier dyalek t9abal mzayan! {risque_h}.")
        elif decision == "REFUSE":
            lines.append(f"L-bank kaychuf risque f-dossier dyalek. {risque_h}.")
        else:
            lines.append(f"Dossier dyalek 9ayd l-mra9aba — {risque_h}.")

        if note_h:
            lines.append(note_h)

        # Facteurs défavorables
        if vars_risque:
            lines.append("\nL-7wayej li kay-zordo f-l-risque:")
            for v in vars_risque[:3]:
                expl = expliquer_variable(v["feature"], "RISQUE", "darija", client_data)
                lines.append(f"  • {expl}")

        # Facteurs favorables
        if vars_prot:
            lines.append("\nL-7wayej mzyanin f-dossier dyalek:")
            for v in vars_prot[:2]:
                expl = expliquer_variable(v["feature"], "PROTECTEUR", "darija", client_data)
                lines.append(f"  • {expl}")

        # Suggestion + montant_max
        if decision in ("REFUSE", "ALERTE") and vars_risque:
            top_risque = vars_risque[0]["feature"]
            if top_risque == "anciennete_emploi_ans":
                lines.append("\nIla bghiti t7sn dossier: tsber sna f-l-khidma dakhi w 3awwed.")
            elif top_risque == "EXT_SOURCE_MEAN":
                lines.append("\nIla bghiti t7sn dossier: jib attestation bonne conduite men bank okhra.")
        if revenu > 0 and duree > 0:
            montant_max = revenu * 0.40 * duree
            if montant > 0 and montant_max < montant:
                diff = montant - montant_max
                lines.append(
                    f"\nBach tpass 40%: 9oss **{diff:,.0f} MAD** "
                    f"(mablagh max: **{montant_max:,.0f} MAD** 3la {duree} chhour)."
                )
            else:
                lines.append(
                    f"\nMablagh max li t9der tax{duree} chhour: **{montant_max:,.0f} MAD**."
                )

        return "\n".join(lines)

    elif lang == "ar":
        lines = []
        risque_h = simplifier_proba(proba, "ar")
        note_h   = simplifier_note_abb(note, "ar") if note and note != "N/A" else ""
        if decision == "ACCORD":
            lines.append(f"تم قبول ملفك بنجاح! {risque_h}.")
        elif decision == "REFUSE":
            lines.append(f"البنك يرصد مخاطر في ملفك. {risque_h}.")
        else:
            lines.append(f"ملفك قيد المراجعة. {risque_h}.")
        if note_h:
            lines.append(note_h)
        if vars_risque:
            lines.append("\nالعوامل السلبية:")
            for v in vars_risque[:3]:
                lines.append(f"  • {expliquer_variable(v['feature'], 'RISQUE', 'ar', client_data)}")
        if vars_prot:
            lines.append("\nالعوامل الإيجابية:")
            for v in vars_prot[:2]:
                lines.append(f"  • {expliquer_variable(v['feature'], 'PROTECTEUR', 'ar', client_data)}")
        if decision in ("REFUSE", "ALERTE") and revenu > 0 and duree > 0:
            montant_max = revenu * 0.40 * duree
            if montant > 0 and montant_max < montant:
                diff = montant - montant_max
                lines.append(
                    f"\nللتخفيض إلى 40%: خفّض المبلغ بـ **{diff:,.0f} درهم** "
                    f"(الحد الأقصى: **{montant_max:,.0f} درهم** على {duree} شهرًا)."
                )
            else:
                lines.append(
                    f"\nالحد الأقصى للقرض على {duree} شهرًا: **{montant_max:,.0f} درهم**."
                )
        return "\n".join(lines)

    elif lang == "en":
        lines = []
        risque_h = simplifier_proba(proba, "en")
        note_h   = simplifier_note_abb(note, "en") if note and note != "N/A" else ""
        if decision == "ACCORD":
            lines.append(f"Your application is approved! {risque_h}.")
        elif decision == "REFUSE":
            lines.append(f"The bank detected risks in your application. {risque_h}.")
        else:
            lines.append(f"Your application is under review. {risque_h}.")
        if note_h:
            lines.append(note_h)
        if vars_risque:
            lines.append("\nRisk factors:")
            for v in vars_risque[:3]:
                lines.append(f"  • {expliquer_variable(v['feature'], 'RISQUE', 'en', client_data)}")
        if vars_prot:
            lines.append("\nPositive factors:")
            for v in vars_prot[:2]:
                lines.append(f"  • {expliquer_variable(v['feature'], 'PROTECTEUR', 'en', client_data)}")
        if decision in ("REFUSE", "ALERTE") and revenu > 0 and duree > 0:
            montant_max = revenu * 0.40 * duree
            if montant > 0 and montant_max < montant:
                diff = montant - montant_max
                lines.append(
                    f"\nTo get under 40%: reduce the amount by **{diff:,.0f} MAD** "
                    f"(max loan: **{montant_max:,.0f} MAD** over {duree} months)."
                )
            else:
                lines.append(
                    f"\nMaximum loan over {duree} months: **{montant_max:,.0f} MAD**."
                )
        return "\n".join(lines)

    else:  # fr
        lines = []
        risque_h = simplifier_proba(proba, "fr")
        note_h   = simplifier_note_abb(note, "fr") if note and note != "N/A" else ""
        if decision == "ACCORD":
            lines.append(f"Votre dossier est approuvé ! {risque_h}.")
        elif decision == "REFUSE":
            lines.append(f"La banque a détecté des risques dans votre dossier. {risque_h}.")
        else:
            lines.append(f"Votre dossier est en cours d'examen. {risque_h}.")
        if note_h:
            lines.append(note_h)
        if vars_risque:
            lines.append("\nFacteurs ayant pesé négativement :")
            for v in vars_risque[:3]:
                lines.append(f"  • {expliquer_variable(v['feature'], 'RISQUE', 'fr', client_data)}")
        if vars_prot:
            lines.append("\nFacteurs jouant en votre faveur :")
            for v in vars_prot[:2]:
                lines.append(f"  • {expliquer_variable(v['feature'], 'PROTECTEUR', 'fr', client_data)}")
        if decision in ("REFUSE", "ALERTE") and vars_risque:
            top = vars_risque[0]["feature"]
            if top == "anciennete_emploi_ans":
                lines.append("\nPour améliorer : attendre d'avoir 12 mois d'ancienneté et redéposer le dossier.")
        if decision in ("REFUSE", "ALERTE") and revenu > 0 and duree > 0:
            montant_max = revenu * 0.40 * duree
            if montant > 0 and montant_max < montant:
                diff = montant - montant_max
                lines.append(
                    f"\nPour passer sous 40% : réduire le montant de **{diff:,.0f} MAD** "
                    f"(montant max recommandé : **{montant_max:,.0f} MAD** sur {duree} mois)."
                )
            else:
                lines.append(
                    f"\nMontant maximum sur {duree} mois : **{montant_max:,.0f} MAD**."
                )
        return "\n".join(lines)


def est_question_explication(message: str) -> bool:
    """
    Détecte si l'utilisateur demande une explication du score/décision.
    """
    msg = message.lower()
    markers = [
        # FR
        "pourquoi", "expliquer", "c'est quoi", "que signifie",
        "qu'est-ce que", "comment ça", "qu'est ce",
        "probabilité", "proba", "score", "note", "shap",
        "risque", "défaut", "27", "43", "56", "38",
        # Darija
        "3lach", "chre7", "kifach", "ach hiya",
        "chno 7na", "chno ma3nah", "ghalat",
        "l-proba", "l-risque", "l-nota", "l-score",
        # AR
        "لماذا", "اشرح", "ماذا يعني", "ما معنى",
        "الاحتمال", "المخاطر", "التنقيط",
        # EN
        "why", "explain", "what does", "what is",
        "probability", "risk", "score", "meaning",
    ]
    return any(m in msg for m in markers)