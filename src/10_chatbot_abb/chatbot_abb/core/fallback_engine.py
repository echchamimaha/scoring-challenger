"""
fallback_engine.py — Moteur local intelligent SANS API
PFE Al Barid Bank 2025/2026

Remplace les if/elif basiques par :
  1. Detection langue        (FR / Darija / AR / EN)
  2. Classification intention (7 intents)
  3. Lecture SHAP client     (variables critiques reelles)
  4. Recherche RAG           (regle BAM applicable)
  5. Template personnalise   (vraies valeurs du dossier)

Resultat : reponse differente pour chaque client
           basee sur ses vraies variables SHAP
"""

import re


# ══════════════════════════════════════════════════════════════════
# NOMS LISIBLES DES VARIABLES SHAP
# ══════════════════════════════════════════════════════════════════
SHAP_NOMS = {
    'EXT_SOURCE_MEAN':          'Historique de credit externe',
    'AMT_GOODS_PRICE':          'Valeur du bien finance',
    'duree_credit_mois':        'Duree du credit',
    'flag_ext1_disponible':     'Disponibilite historique externe',
    'SKIP_SCORE_2':             'Score alternatif externe',
    'AMT_ANNUITY':              'Mensualite du credit',
    'CODE_GENDER':              'Genre du demandeur',
    'profession_groupe_conso':  'Groupe professionnel',
    'AMT_CREDIT':               'Montant total du credit',
    'age_ans':                  'Age du demandeur',
    'anciennete_emploi_ans':    'Anciennete dans l emploi',
    'anciennete_bancaire_ans':  'Anciennete bancaire',
    'taux_endettement':         'Taux d endettement',
    'reste_a_vivre':            'Reste a vivre mensuel',
    'revenu_mensuel_MAD':       'Revenu mensuel',
    'stabilite_profil':         'Stabilite du profil emploi',
    'charge_familiale':         'Charge familiale',
    'ratio_credit_revenu':      'Ratio credit / revenu annuel',
    'CNT_FAM_MEMBERS':          'Nombre de personnes au foyer',
    'depasse_age_limite':       'Depassement limite age ABB',
    'flag_surendette':          'Indicateur surendettement',
    'flag_min_vital':           'Indicateur minimum vital',
}

def nom_lisible(feature: str) -> str:
    return SHAP_NOMS.get(feature, feature.replace('_', ' ').title())

# ══════════════════════════════════════════════════════════════════
# 1. DETECTION LANGUE
# ══════════════════════════════════════════════════════════════════

DARIJA_MARKERS = [
    'wach', '3afak', '9der', 'besh', 'daba', 'mazal',
    'wakha', 'goliya', 'kayn', 'mkayn', '3andek', '3andi',
    'dyalek', 'ntiya', 'khassek', 'khasni', 'mzyan',
    'zwina', 'shhal', '9adash', 'waghtash',
    'wsslt', 'uploadit', 'siftt', 't9der', 't9dri',
    '3lach', 'l3lach', 'mabghitich', 'bghit', 'ghadi',
    'kifash', 'ndiru', 'ngulu', 'ndir',
]

ENGLISH_MARKERS = [
    'please', 'hello', 'what documents', 'when will',
    'how long', 'why was', 'can you help',
    'could you', 'i need', 'i want', 'thank you',
    'my loan', 'my credit', 'do i need', 'what do i',
]

def detecter_langue(message: str) -> str:
    msg = message.lower().strip()
    if re.search(r'[\u0600-\u06FF]', msg):
        return 'ar'
    # Chiffres darija (3, 9) → signal fort darija
    if re.search(r'\b[39]\w+', msg):
        return 'darija'
    if any(m in msg for m in DARIJA_MARKERS):
        return 'darija'
    if any(m in msg for m in ENGLISH_MARKERS):
        return 'en'
    return 'fr'


# ══════════════════════════════════════════════════════════════════
# [AMÉLIORATION 3] GARDE HORS-SCOPE
# Détecte les sujets hors du périmètre crédit et redirige proprement
# sans halluciner de réponse inventée.
# ══════════════════════════════════════════════════════════════════

# Mots-clés qui signalent une question HORS périmètre crédit
_HORS_SCOPE_KEYWORDS = [
    # Clôture compte
    'clôturer', 'cloture', 'cloturer', 'fermer mon compte',
    'fermeture compte', 'tsrd l-compte', 'serd compte',
    # Cartes bancaires (détail offres)
    'carte gold', 'carte premium', 'carte visa', 'carte mastercard',
    'carte infinite', 'carte prépayée', 'carte prepayee',
    'les cartes', 'quelle carte', 'quel type de carte',
    'offres de cartes', 'carte bancaire',
    # Packages / offres commerciales hors crédit
    'package', 'offre jeunes', 'offre etudiant', 'offre entreprise',
    'ezy', 'hssab', 'tawfir', 'compte épargne', 'compte epargne',
    # Transferts / Western Union
    'western union', 'transfert international', 'mandat',
    'virement international',
    # GAB / ATM
    'gab', 'distributeur', 'retrait especes', 'depot especes',
    # Sujets hors banque
    'politique', 'religion', 'sport', 'météo', 'crypto', 'bitcoin',
]

# Mots-clés qui confirment que c'est DANS le périmètre crédit
_IN_SCOPE_KEYWORDS = [
    'crédit', 'credit', 'qard', 'pret', 'prêt',
    'dossier', 'scoring', 'note', 'b+', 'b-', 'bb',
    'mensualité', 'mensualite', 9, 'taux endettement',
    'document', 'wra9', 'bulletin', 'cin', 'attestation',
    'accord', 'refus', 'alerte', 'approuvé', 'approuve',
    'rendez-vous', 'rdv', 'agence', 'conseiller',
    'remboursement', 'khlass', 'montant', 'durée', 'duree',
    'salaflik', 'barid sakane', 'immobilier', 'consommation',
    'rappel', 'téléphone', 'callback',
    'upload', 'uploader', 'envoyer', 'déposer',
    'shap', 'facteur', 'risque', 'protecteur',
    'imta', 'wa9tach', 'nhar', 'nji',  # darija crédit
]

def _est_hors_scope(message: str) -> bool:
    """
    Retourne True si le message est clairement hors du périmètre crédit.
    Logique : hors-scope détecté ET aucun mot crédit présent.
    """
    msg = message.lower()
    # Si un mot crédit est présent, on reste dans le scope
    if any(str(k) in msg for k in _IN_SCOPE_KEYWORDS):
        return False
    # Sinon on vérifie si hors-scope
    return any(k in msg for k in _HORS_SCOPE_KEYWORDS)

_HORS_SCOPE_REPONSES = {
    'fr': (
        "Je suis spécialisé dans le parcours crédit Al Barid Bank. "
        "Pour cette demande, je vous invite à contacter le "
        "📞 080 200 32 32 ou à vous rendre dans votre agence Al Barid Bank."
    ),
    'darija': (
        "Ana mkhassas f-les crédits d-Al Barid Bank. "
        "Had l-su2al, 3awd 3la 📞 080 200 32 32 "
        "wla nji l-agence dyalek."
    ),
    'ar': (
        "أنا متخصص في مسار القرض لدى بنك البريد. "
        "لهذا الطلب، تواصل مع 📞 080 200 32 32 "
        "أو زُر وكالتك."
    ),
    'en': (
        "I specialise in Al Barid Bank credit applications. "
        "For this request, please contact 📞 080 200 32 32 "
        "or visit your nearest Al Barid Bank branch."
    ),
}


# ══════════════════════════════════════════════════════════════════
# 2. CLASSIFICATION INTENTION
# ══════════════════════════════════════════════════════════════════

INTENTS = {
    'upload_confirm': [
        'uploade', 'uploadé', 'envoye', 'envoyé', 'televerse',
        'joint', 'ci-joint', 'voila', 'voici', 'j ai mis',
        'uploadit', 'siftt', 'wsslt', 'envoi', 'transmis',
        'pdf', 'photo', 'image', 'scan', 'fichier',
        'bulletin', 'releve', 'attestation', 'cin',
        'deposé', 'depose', 'mis en ligne',
    ],
    'explication': [
        'pourquoi', 'raison', 'expliquer', 'comprends pas',
        'refus', 'refuse', 'rejete', 'l3lach', '3lach',
        'mabghitich', 'kifash', 'comment ca',
        'veut dire', 'signifie', 'kesay', 'c est quoi',
        'ca veut', 'koi ca', 'b+', 'b-', 'bb', 'bbb', 'ccc',
        'note', 'notation', 'score', 'scoring',
        'pd-pit', 'pd pit', 'probabilite', 'alerte',
        'لماذا', 'سبب', 'شرح', 'يعني',
    ],
    'simulation': [
        'reduire', 'baisser', 'changer', 'modifier', 'autre',
        'alternative', 'simulation', 'si je', 'et si',
        'n9ess', 'bdel', 'montant', 'duree', 'mois',
        'تخفيض', 'تعديل', 'بديل',
    ],
    'document': [
        'document', 'papier', 'piece', 'justificatif', 'liste',
        'faut il', 'quoi apporter', 'quoi ramener',
        'doc ', 'docs', 'il me faut', 'me faut', 'faut quoi',
        'apporter', 'ramener', 'agence', 'dossier complet',
        'quels sont les', 'qu est ce qu il faut',
        'wra9', 'wraq', 'papye', 'chi bghit', 'wra9 ach',
        'وثيقة', 'مستند', 'وراق', 'مستندات',
    ],
    'rappel': [
        'rappel', 'appeler', 'telephone', 'callback', 'num',
        'numero', 'contactez', 'awdni', '3awdni', 'itasl',
        'اتصل', 'هاتف', 'رقم',
    ],
    'delai': [
        'combien', 'temps', 'quand', 'delai', 'reponse',
        'attendre', '9adash', 'waghtash', 'متى', 'كم',
    ],
    'accord_docs': [
        'accord', 'accepte', 'valide', 'approuve', 'ok',
        'signe', 'finaliser',
        'موافقة', 'قبول', 'توقيع',
    ],
    'rendez_vous': [
        'rendez-vous', 'rdv', 'venir', 'agence', 'demain',
        'quand', 'heure', 'créneau', 'disponible', 'semaine',
        'lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi',
        'conseiller', 'rencontrer', 'signer', 'prendre',
        'jibu', 'mta', 'imta', 'wa9tach',
    ],
}

def classifier_intention(message: str) -> str:
    msg = message.lower()

    # Guard : ne pas classer upload_confirm si c'est une question sur les documents
    _question_markers = [
        "wach", "chno", "ash", "kifach", "?", "tkafi", "lazmin",
        "khasni njib", "achmen", "what", "which", "do i need",
        "est-ce que", "faut-il", "ma3nahou",
    ]
    _is_question = any(m in msg for m in _question_markers)

    scores = {intent: 0 for intent in INTENTS}
    for intent, mots in INTENTS.items():
        scores[intent] = sum(1 for m in mots if m in msg)
    best = max(scores, key=scores.get)

    # Si c'est une question ET l'intent détecté est upload_confirm → reclasser en document
    if _is_question and best == 'upload_confirm':
        scores_alt = {k: v for k, v in scores.items() if k != 'upload_confirm'}
        alt_best = max(scores_alt, key=scores_alt.get)
        return alt_best if scores_alt[alt_best] > 0 else 'document'

    return best if scores[best] > 0 else 'general'


# ══════════════════════════════════════════════════════════════════
# 3. MAPPING SHAP → EXPLICATION HUMAINE
# ══════════════════════════════════════════════════════════════════

SHAP_EXPLICATION = {
    'EXT_SOURCE_MEAN': {
        'fr':     "Votre historique de crédit auprès des organismes externes "
                  "montre quelques irrégularités ou données insuffisantes.",
        'darija': "L-historique dyal l-credit dyalek men barra kayn fih shi "
                  "mouchkil wla ma3andnach bzzaf d-ma3loumat.",
        'ar':     "سجلك الائتماني الخارجي يحتاج إلى تعزيز.",
        'en':     "Your external credit history shows some irregularities "
                  "or insufficient data.",
        'doc':    "Attestation de bonne conduite bancaire (autre établissement)",
    },
    'anciennete_bancaire_ans': {
        'fr':     "Votre relation bancaire chez Al Barid Bank est récente, "
                  "ce qui limite notre visibilité sur votre comportement financier.",
        'darija': "L-3laka dyalek m3a Al Barid Bank jadida, mkaynach bzzaf "
                  "d-ta2rikh bach n9dru n3arfu mazyan.",
        'ar':     "علاقتك البنكية معنا حديثة، وهذا يحد من رؤيتنا لسلوكك المالي.",
        'en':     "Your banking relationship with us is recent, which limits "
                  "our visibility on your financial behaviour.",
        'doc':    "Relevés de compte des 6 derniers mois (banque précédente)",
    },
    'anciennete_emploi_ans': {
        'fr':     "Votre ancienneté professionnelle actuelle est insuffisante "
                  "pour garantir la stabilité des remboursements.",
        'darija': "L-9adimiya dyal l-khidma dyalek ma kifayach bach "
                  "nt2akkadu lli ghadi tkammel t-khlass.",
        'ar':     "أقدميتك المهنية غير كافية لضمان استقرار السداد.",
        'en':     "Your current professional seniority is insufficient "
                  "to guarantee repayment stability.",
        'doc':    "Attestation de travail + contrat CDI",
    },
    'taux_endettement': {
        'fr':     "Votre taux d'endettement dépasse la limite réglementaire "
                  "Bank Al-Maghrib de 40%.",
        'darija': "Nssba dyal l-duyun dyalek kaytjawaz l-had li "
                  "Bank Al-Maghrib hddatu f 40%.",
        'ar':     "نسبة مديونيتك تتجاوز الحد التنظيمي لبنك المغرب البالغ 40٪.",
        'en':     "Your debt ratio exceeds the Bank Al-Maghrib regulatory "
                  "limit of 40%.",
        'doc':    "Justificatifs de revenus complémentaires",
    },
    'reste_a_vivre': {
        'fr':     "Votre reste à vivre après mensualité est inférieur "
                  "au minimum vital ABB de 1 500 MAD.",
        'darija': "Chi li kayb9a m3ak b3d l-qist aqall men l-had "
                  "dyal 1 500 MAD li ka9ul ABB.",
        'ar':     "ما يتبقى لك بعد القسط أقل من الحد الأدنى المعيشي لـ ABB.",
        'en':     "Your remaining income after instalment is below "
                  "ABB's minimum living threshold of 1,500 MAD.",
        'doc':    "Justificatifs de charges mensuelles réelles",
    },
    'AMT_CREDIT': {
        'fr':     "Le montant de crédit demandé est élevé par rapport "
                  "à votre profil financier.",
        'darija': "L-mablagh li t9der 3lih kbir bezzaf mqaran m3a "
                  "l-profile dyalek l-mali.",
        'ar':     "مبلغ القرض المطلوب مرتفع نسبياً مقارنة بملفك المالي.",
        'en':     "The requested credit amount is high relative "
                  "to your financial profile.",
        'doc':    "Compromis de vente ou devis détaillé",
    },
    'AMT_GOODS_PRICE': {
        'fr':     "La valeur du bien financé nécessite une vérification "
                  "complémentaire.",
        'darija': "Thaman dyal shi li bghi t9red 3lih khasso "
                  "t7a9a9 zayad.",
        'ar':     "قيمة الأصل الممول تتطلب تحققاً إضافياً.",
        'en':     "The value of the financed asset requires "
                  "additional verification.",
        'doc':    "Titre foncier ou compromis de vente signé",
    },
    'revenu_mensuel_MAD': {
        'fr':     "Vos revenus déclarés nécessitent une confirmation "
                  "par des justificatifs officiels.",
        'darija': "L-mdakhel li 3lant 3lihom khassna nt2akkadu "
                  "minhom b-wra9 rassmiya.",
        'ar':     "دخلك المُعلَن يحتاج إلى تأكيد بمستندات رسمية.",
        'en':     "Your declared income needs confirmation "
                  "through official documents.",
        'doc':    "3 derniers bulletins de salaire + attestation employeur",
    },
    'age_ans': {
        'fr':     "Votre profil d'âge en relation avec la durée "
                  "du crédit demandé génère une contrainte.",
        'darija': "L-3omr dyalek m3a l-mudda dyal l-qard "
                  "kadir shi mouchkil.",
        'ar':     "عمرك مقارنةً بمدة القرض المطلوبة يُشكّل قيداً.",
        'en':     "Your age profile in relation to the requested "
                  "credit term generates a constraint.",
        'doc':    "CIN + simulation crédit révisée",
    },
    'duree_credit_mois': {
        'fr':     "La durée de remboursement demandée dépasse "
                  "les limites autorisées par rapport à votre âge.",
        'darija': "Mudda dyal l-khlass li t9der 3liha kaytjawaz "
                  "l-houdoud dyal ABB m3a 3omrek.",
        'ar':     "مدة السداد المطلوبة تتجاوز الحدود المسموح بها بالنسبة لعمرك.",
        'en':     "The requested repayment term exceeds the "
                  "limits allowed for your age.",
        'doc':    "Simulation révisée avec durée ajustée",
    },
    'flag_ext1_disponible': {
        'fr':     "Nous n'avons pas de données de crédit externe "
                  "vous concernant, ce qui réduit notre capacité d'évaluation.",
        'darija': "Mkayn ma3louma 3lik f-les bureaux d-credit "
                  "barra, hadi katnaqes mn kayf n9adru n7kummu.",
        'ar':     "لا توجد بيانات ائتمان خارجية عنك، وهو ما يُقلّل قدرتنا التقييمية.",
        'en':     "We have no external credit data on you, "
                  "which reduces our assessment capability.",
        'doc':    "Attestation bancaire autre établissement + historique",
    },
    'CODE_GENDER': {
        'fr':     "Un complément de dossier civil est nécessaire.",
        'darija': "Khassna nkamlu l-wra9 dyal l-hal l-madani.",
        'ar':     "نحتاج إلى استكمال الملف المدني.",
        'en':     "A civil file supplement is required.",
        'doc':    "CIN recto-verso + acte de mariage si applicable",
    },
}

# Feature par defaut si non mappee
SHAP_DEFAULT = {
    'fr':     "Ce point de votre dossier nécessite une vérification complémentaire.",
    'darija': "Had n9ta f-dossier dyalek khassa t7a9a9 zayad.",
    'ar':     "هذا العنصر في ملفك يستلزم تحققاً إضافياً.",
    'en':     "This element of your file requires additional verification.",
    'doc':    "Document justificatif correspondant",
}


# ══════════════════════════════════════════════════════════════════
# 4. TEMPLATES DE REPONSE
# ══════════════════════════════════════════════════════════════════

def _t(d, langue):
    """Retourne la version langue ou FR par defaut."""
    return d.get(langue, d.get('fr', ''))


TEMPLATES = {

    # ── Confirmation upload ───────────────────────────────────────
    'upload_confirm': {
        'fr':     "Merci, j'ai bien reçu votre document. Je l'examine "
                  "et je vous reviens dans quelques instants avec une "
                  "confirmation. Avez-vous d'autres documents à joindre ?",
        'darija': "Shokran, wsslt l-wra9 dyalek. Kanshuf fih u "
                  "ghanjawbek men daba shwiya. 3andek wra9 khor "
                  "bghit t-uploadih ?",
        'ar':     "شكراً، استلمت وثيقتك. سأفحصها وأعود إليك قريباً. "
                  "هل لديك مستندات أخرى لإرفاقها؟",
        'en':     "Thank you, I received your document. I'm reviewing "
                  "it and will get back to you shortly. Do you have "
                  "any other documents to attach?",
    },

    # ── Délai ─────────────────────────────────────────────────────
    'delai': {
        'fr':     "Pour les dossiers en examen comme le vôtre, notre "
                  "délai habituel est de 48 à 72 heures ouvrées après "
                  "réception de tous les documents. Je vous tiens informé "
                  "dès que nous avons une réponse.",
        'darija': "L-dossier dyalek, 3adatan kaydiru binu 48 u 72 "
                  "sa3a d-khdma men b3d ma nwsslu l-wra9 kollhom. "
                  "Ghankhabruk mn daba tkhammel.",
        'ar':     "عادةً ما يستغرق معالجة ملفك 48 إلى 72 ساعة عمل "
                  "بعد استلام جميع المستندات.",
        'en':     "For files under review like yours, our usual "
                  "processing time is 48 to 72 business hours after "
                  "receiving all documents.",
    },

    # ── Demande rappel ────────────────────────────────────────────
    'rappel': {
        'fr':     "Bien sûr, je peux organiser un rappel téléphonique. "
                  "Pouvez-vous me communiquer votre numéro et vos "
                  "disponibilités ? (Exemple : mardi entre 10h et 12h)",
        'darija': "Wakha, n9der n-organizi rappel blt. "
                  "3tini n-numero dyalek u goliya mta wqtek. "
                  "(Mithal : ttnin bin 10h u 12h)",
        'ar':     "بالطبع، يمكنني ترتيب مكالمة هاتفية. "
                  "أعطني رقمك وأوقات توفرك.",
        'en':     "Of course, I can arrange a callback. "
                  "Could you share your number and availability? "
                  "(e.g. Tuesday between 10am and 12pm)",
    },

    # ── Documents accord ──────────────────────────────────────────
    'accord_docs': {
        'fr':     "Excellente nouvelle ! Pour finaliser votre dossier "
                  "en agence, pensez à apporter les originaux. "
                  "Je vous prépare la liste complète ci-dessous.",
        'darija': "Khabar mzyan ! Bach tkammel dossier dyalek "
                  "f-l-agence, jib m3ak les originaux. "
                  "Ghant3tik l-lista kollha.",
        'ar':     "خبر رائع! لإتمام ملفك في الوكالة، "
                  "تذكر إحضار النسخ الأصلية.",
        'en':     "Great news! To finalise your file at the branch, "
                  "remember to bring the originals.",
    },

    # ── General — réponses directes, jamais de zombie fallback ───
    'general': {
        'fr':     "Dites-moi ce que vous souhaitez savoir sur votre dossier "
                  "— décision, documents, note, montant, ou prise de rendez-vous.",
        'darija': "Goliya ash bghiti t3ref — l-qarar, l-wra9, la nota, l-mablagh, wla rdv.",
        'ar':     "أخبرني ما الذي تريد معرفته — القرار، الوثائق، التنقيط، المبلغ، أو حجز موعد.",
        'en':     "Let me know what you'd like to know about your file "
                  "— decision, documents, rating, amount, or booking an appointment.",
    },
}


# ══════════════════════════════════════════════════════════════════
# 5. MOTEUR PRINCIPAL
# ══════════════════════════════════════════════════════════════════


# ══════════════════════════════════════════════════════════════════
# AGENCES AL BARID BANK — Liste simplifiée pour démo
# ══════════════════════════════════════════════════════════════════
AGENCES_ABB = [
    {'ville': 'Casablanca', 'quartier': 'Belvedere',
     'adresse': 'Agence Belvedere, Bd Brahim Roudani, Casablanca',
     'conseiller': 'Karim Benali', 'tel': '0522-XXX-XXX'},
    {'ville': 'Casablanca', 'quartier': 'Maarif',
     'adresse': 'Agence Maârif, Rue Mustapha El Maani, Casablanca',
     'conseiller': 'Sara Alaoui', 'tel': '0522-XXX-XXX'},
    {'ville': 'Casablanca', 'quartier': 'Ain Sebaa',
     'adresse': 'Agence Ain Sebaa, Bd Zerktouni, Casablanca',
     'conseiller': 'Mehdi Tazi', 'tel': '0522-XXX-XXX'},
    {'ville': 'Rabat', 'quartier': 'Agdal',
     'adresse': 'Agence Agdal, Av. Fal Ould Oumeir, Rabat',
     'conseiller': 'Fatima Bennani', 'tel': '0537-XXX-XXX'},
    {'ville': 'Marrakech', 'quartier': 'Gueliz',
     'adresse': 'Agence Gueliz, Av. Mohamed V, Marrakech',
     'conseiller': 'Youssef Idrissi', 'tel': '0524-XXX-XXX'},
]

CRENEAUX_DISPO = [
    'Lundi à 09h00', 'Lundi à 10h30', 'Lundi à 14h00', 'Lundi à 15h30',
    'Mardi à 09h00', 'Mardi à 10h30', 'Mardi à 14h00', 'Mardi à 15h30',
    'Mercredi à 09h00', 'Mercredi à 11h00', 'Mercredi à 14h30',
    'Jeudi à 09h00', 'Jeudi à 10h30', 'Jeudi à 15h00',
    'Vendredi à 09h00', 'Vendredi à 10h00',
]

def traiter_rdv_flow(message: str, historique: list, langue: str,
                     session_state: dict = None) -> str:
    """
    Machine d'état pour le flow de prise de rendez-vous.
    Étapes : localisation → agence → créneau → téléphone → confirmation.
    """
    msg = message.lower()
    hist_content = ' '.join([m.get('content','').lower() for m in historique[-6:]])

    # Récupérer l'état RDV depuis l'historique
    rdv_state = _detect_rdv_state(historique)

    if rdv_state == 'new':
        # Étape 1 — Demander la localisation
        reps = {
            'fr':     "Je vais vous aider à prendre rendez-vous dans l'agence "
                      "la plus proche. Dans quelle ville ou quartier êtes-vous situé(e) ?",
            'darija': "Ghankhalik dkhel l-agence li 9riba lik. "
                      "Fin nta sakin ? Weyn f-Casablanca wla mdina okhra ?",
            'ar':     "سأساعدك في حجز موعد في أقرب فرع. "
                      "في أي مدينة أو حي تقطن؟",
            'en':     "I'll help you book an appointment at the nearest branch. "
                      "Which city or neighborhood are you located in?",
        }
        return reps.get(langue, reps['fr'])

    elif rdv_state == 'waiting_location':
        # Étape 2 — Identifier l'agence la plus proche
        agence = _trouver_agence(message)
        if not agence:
            agence = AGENCES_ABB[0]  # Défaut Belvedere

        adr = agence['adresse']
        con = agence['conseiller']
        c0,c1,c2,c3 = CRENEAUX_DISPO[0],CRENEAUX_DISPO[1],CRENEAUX_DISPO[2],CRENEAUX_DISPO[3]
        reps = {
            'fr':     "Parfait ! L'agence la plus proche est :\n\n"
                      f"📍 {adr}\n"
                      f"👤 Votre conseiller : {con}\n\n"
                      "Créneaux disponibles :\n"
                      f"• {c0}\n• {c1}\n• {c2}\n• {c3}\n\n"
                      "Quel créneau vous convient ?",
            'darija': "Mzyan ! L-agence li 9riba lik :\n\n"
                      f"📍 {adr}\n"
                      f"👤 L-conseiller : {con}\n\n"
                      "Les créneaux :\n"
                      f"• {c0}\n• {c1}\n• {c2}\n• {c3}\n\n"
                      "Ash l-creneau li y3jbek ?",
            'ar':     "أقرب فرع هو :\n\n"
                      f"📍 {adr}\n"
                      f"👤 مستشارك : {con}\n\n"
                      "المواعيد المتاحة :\n"
                      f"• {c0}\n• {c1}\n• {c2}\n• {c3}\n\n"
                      "أي موعد يناسبك؟",
            'en':     "The nearest branch is :\n\n"
                      f"📍 {adr}\n"
                      f"👤 Your advisor: {con}\n\n"
                      "Available slots:\n"
                      f"• {c0}\n• {c1}\n• {c2}\n• {c3}\n\n"
                      "Which slot works for you?",
        }
        return reps.get(langue, reps['fr'])

    elif rdv_state == 'waiting_creneau':
        # Étape 3 — Créneau choisi, demander le téléphone
        reps = {
            'fr':     "Parfait, créneau noté ! Souhaitez-vous être rappelé(e) "
                      "par votre conseiller pour confirmation ? "
                      "Si oui, laissez votre numéro de téléphone.",
            'darija': "Mzyan, creneau msajjal ! "
                      "Bghiti l-conseiller y3awd 3lik bach y2akked ? "
                      "Ila iyeh, khalli numero dyalek.",
            'ar':     "ممتاز، تم تسجيل الموعد! "
                      "هل تريد أن يتصل بك مستشارك للتأكيد؟ "
                      "إذا نعم، اترك رقم هاتفك.",
            'en':     "Slot noted! Would you like your advisor to call you "
                      "for confirmation? If yes, please leave your phone number.",
        }
        return reps.get(langue, reps['fr'])

    elif rdv_state == 'waiting_phone':
        # Étape 4 — Confirmation finale
        agence = _trouver_agence_depuis_historique(historique)
        adr = agence['adresse'] if agence else 'Agence Al Barid Bank'
        con = agence['conseiller'] if agence else 'votre conseiller'
        reps = {
            'fr':     "✅ Votre rendez-vous est confirmé !\n\n"
                      f"📍 {adr}\n"
                      f"👤 Conseiller : {con}\n"
                      "📞 Vous serez rappelé(e) pour confirmation.\n\n"
                      "Préparez : CIN + bulletins de salaire + relevés de compte.",
            'darija': "✅ Rendez-vous dyalek mwakked !\n\n"
                      f"📍 {adr}\n"
                      f"👤 Conseiller : {con}\n"
                      "📞 Ghay3awd 3lik l-conseiller bach y2akked.\n\n"
                      "Hwwz m3ak : CIN + bulletins + releves.",
            'ar':     "✅ تم تأكيد موعدك !\n\n"
                      f"📍 {adr}\n"
                      f"👤 المستشار : {con}\n"
                      "📞 سيتصل بك مستشارك للتأكيد.\n\n"
                      "أحضر : CIN + كشوف الراتب + كشف الحساب.",
            'en':     "✅ Your appointment is confirmed !\n\n"
                      f"📍 {adr}\n"
                      f"👤 Advisor: {con}\n"
                      "📞 Your advisor will call you to confirm.\n\n"
                      "Bring: CIN + payslips + bank statements.",
        }
        return reps.get(langue, reps['fr'])

    return None  # Pas un message RDV


def _detect_rdv_state(historique: list) -> str:
    """Détecte l'état actuel du flow RDV depuis l'historique."""
    msgs = [m.get('content','').lower() for m in historique[-8:]]

    asked_location  = any('ville' in m or 'quartier' in m or 'situé' in m
                          or 'fin nta' in m or 'أي مدينة' in m for m in msgs)
    showed_agence   = any('agence' in m and 'adresse' in m or 'créneau' in m
                          or 'creneau' in m or '09h' in m or '10h' in m for m in msgs)
    asked_phone     = any('téléphone' in m or 'numero' in m or 'numero dyalek' in m
                          or 'رقم هاتف' in m for m in msgs)
    confirmed       = any('confirmé' in m or 'mwakked' in m or 'تأكيد' in m for m in msgs)

    if confirmed:
        return 'done'
    if asked_phone:
        return 'waiting_phone'
    if showed_agence:
        return 'waiting_creneau'
    if asked_location:
        return 'waiting_location'
    return 'new'


def _trouver_agence(message: str) -> dict:
    """Trouve l'agence la plus proche selon le message."""
    msg = message.lower()
    for agence in AGENCES_ABB:
        if (agence['ville'].lower() in msg or
                agence['quartier'].lower() in msg):
            return agence
    return AGENCES_ABB[0]


def _trouver_agence_depuis_historique(historique: list) -> dict:
    """Retrouve l'agence mentionnée dans l'historique."""
    for m in reversed(historique):
        content = m.get('content', '')
        for agence in AGENCES_ABB:
            if agence['quartier'] in content or agence['adresse'] in content:
                return agence
    return AGENCES_ABB[0]


class FallbackEngine:
    """
    Moteur conversationnel local intelligent.
    Genere des reponses personnalisees par dossier
    sans aucune API externe.
    """

    def __init__(self):
        pass

    def generer_reponse(self,
                        message: str,
                        decision: str,
                        variables_critiques: list,
                        client_data: dict,
                        documents_requis: dict,
                        historique: list = None,
                        langue_override: str = None) -> str:
        """
        Paramètres :
          message            : message du client
          decision           : ACCORD / ALERTE / REFUSE
          variables_critiques: liste de dicts {feature, shap_value, direction}
                               depuis shap_engine.top_variables_client()
          client_data        : dict avec montant, revenu, taux, etc.
          documents_requis   : dict depuis shap_engine.documents_requis()
          historique         : liste des tours precedents

        Retourne : str — réponse personnalisée
        """
        langue = langue_override or detecter_langue(message)
        intent = classifier_intention(message)

        # ── [AMÉLIORATION 3] GARDE HORS-SCOPE ─────────────────────
        # Vérifie AVANT tout intent si le message est hors périmètre crédit.
        # Si oui, on redirige proprement sans répondre avec des infos inventées.
        if _est_hors_scope(message):
            # On tente quand même le RAG pour voir si on a une info officielle
            try:
                from core.rag_engine import RAGEngine
                _rag = RAGEngine()
                rag_result = _rag.rechercher_avec_sources(message)
                if (rag_result
                        and rag_result.get("contexte")
                        and not rag_result.get("low_conf", True)
                        and len(rag_result["contexte"].strip()) > 50):
                    # On a une réponse RAG fiable → on la retourne avec numéro
                    reponse_rag = rag_result["contexte"][:400].strip()
                    suffixe = {
                        'fr':     "\n\n📞 Pour plus de détails : 080 200 32 32 ou votre agence.",
                        'darija': "\n\n📞 Zid 3la 9adar : 080 200 32 32 wla l-agence.",
                        'ar':     "\n\n📞 للمزيد : 080 200 32 32 أو وكالتك.",
                        'en':     "\n\n📞 For more details: 080 200 32 32 or your branch.",
                    }
                    return reponse_rag + _t(suffixe, langue)
            except Exception:
                pass
            # Pas de RAG fiable → redirection simple
            return _HORS_SCOPE_REPONSES.get(langue, _HORS_SCOPE_REPONSES['fr'])
        # ── FIN GARDE HORS-SCOPE ───────────────────────────────────

        # Enrichir l'intent avec le contexte conversationnel
        if historique and intent == 'general':
            last_msgs = [m.get('content','') for m in historique[-4:]
                         if m.get('role') == 'user']
            for prev_msg in reversed(last_msgs):
                prev_intent = classifier_intention(prev_msg)
                if prev_intent != 'general':
                    intent = prev_intent
                    break

        # Donnes client
        montant   = client_data.get('montant_credit_mad', 0)
        revenu    = client_data.get('revenu_mensuel_MAD', 0)
        ted       = client_data.get('taux_endettement', 0)
        rav       = client_data.get('reste_a_vivre', 0)
        mensual   = client_data.get('mensualite_estimee', 0)
        duree     = client_data.get('duree_credit_mois', 0)
        type_cr   = client_data.get('type_credit', 'crédit')
        age       = client_data.get('age_ans', 0)
        age_fin   = client_data.get('age_fin_credit', 0)

        # Variables critiques en RISQUE seulement
        vars_risque = [v for v in variables_critiques
                       if v.get('direction') == 'RISQUE']

        # ── Intent : upload confirmé ─────────────────────────────
        if intent == 'upload_confirm':
            base = _t(TEMPLATES['upload_confirm'], langue)
            n_docs = len(documents_requis.get('tous', []))
            n_recv = len(client_data.get('docs_uploades', []))
            reste  = max(0, n_docs - n_recv)
            if reste > 0:
                suffixes = {
                    'fr':     f" Il reste encore {reste} document(s) à fournir.",
                    'darija': f" Baqi 3andek {reste} wra9a(t) khra.",
                    'ar':     f" لا يزال هناك {reste} وثيقة (وثائق) للتقديم.",
                    'en':     f" There are still {reste} document(s) remaining.",
                }
                base += _t(suffixes, langue)
            return base

        # ── Intent : explication (pourquoi refus/alerte) ─────────
        if intent == 'explication':
            if not vars_risque:
                raisons = client_data.get('_raisons', [])
                dec_ctx = client_data.get('_decision', decision)
                if raisons:
                    rep = {
                        'fr':     "Votre dossier ne remplit pas encore les criteres suivants :\n\n",
                        'darija': "Dossier dyalek ma tqabbalnach hada 3lach :\n\n",
                        'ar':     "لم يتم قبول ملفك للأسباب التالية:\n\n",
                        'en':     "Your file could not be validated for these reasons:\n\n",
                    }.get(langue, "Votre dossier ne remplit pas encore les criteres suivants :\n\n")
                    for r in raisons:
                        rep += "-> " + r + "\n"
                    rep += {
                        'fr':     "\nJe peux vous aider a recalibrer votre dossier. Souhaitez-vous explorer des alternatives ?",
                        'darija': "\nN9der n3awnek tbeddel f-dossier dyalek. Bghi nshuf m3ak les options ?",
                        'ar':     "\nيمكنني مساعدتك في تحسين ملفك.",
                        'en':     "\nI can help you recalibrate your file. Would you like to explore alternatives?",
                    }.get(langue, "Je peux vous aider a recalibrer votre dossier.")
                    return rep
                if dec_ctx == 'ACCORD':
                    return {
                        'fr':     "Votre dossier est approuve ! La decision est basee sur votre profil financier favorable.",
                        'darija': "Mabrook ! Dossier dyalek tqabbal. Had l-qarar mabni 3la l-profile dyalek.",
                        'en':     "Congratulations! Your file is approved based on your favourable financial profile.",
                    }.get(langue, "Votre dossier est approuve !")
                if dec_ctx == 'ALERTE':
                    return {
                        'fr':     "Votre dossier est en examen complementaire. Quelques verifications sont necessaires.",
                        'darija': "Dossier dyalek fi t7a9a9 zayad. Khassna nkamlu shi 7wayej.",
                        'en':     "Your file is under additional review. Some verifications are needed.",
                    }.get(langue, "Votre dossier est en examen complementaire.")
                return _t(TEMPLATES['general'], langue)

            # Variable la plus impactante
            var_top    = vars_risque[0]
            feat       = var_top['feature']
            shap_v     = var_top['shap_value']
            feat_label = nom_lisible(feat)
            mapping    = SHAP_EXPLICATION.get(feat, SHAP_DEFAULT)
            expl       = _t(mapping, langue)

            # Valeur réelle du client pour enrichir
            enrichissements = {
                'taux_endettement': {
                    'fr':     f" Votre taux actuel est de {ted:.1%} "
                              f"pour une limite de 40%.",
                    'darija': f" Nssba dyalek daba hiya {ted:.1%} "
                              f"u l-had hwa 40%.",
                    'ar':     f" نسبتك الحالية {ted:.1%} والحد 40٪.",
                    'en':     f" Your current rate is {ted:.1%} "
                              f"against a 40% limit.",
                },
                'reste_a_vivre': {
                    'fr':     f" Il vous reste {rav:,.0f} MAD après "
                              f"mensualité, contre un minimum de 1 500 MAD.",
                    'darija': f" Kayb9a 3andek {rav:,.0f} MAD b3d "
                              f"l-qist, u l-had hwa 1 500 MAD.",
                    'ar':     f" يتبقى لك {rav:,.0f} درهم بعد القسط "
                              f"والحد الأدنى 1500 درهم.",
                    'en':     f" You have {rav:,.0f} MAD left after "
                              f"instalment, vs a 1,500 MAD minimum.",
                },
                'anciennete_emploi_ans': {
                    'fr':     f" Nous avons besoin d'au moins 1 an "
                              f"d'ancienneté dans votre poste actuel.",
                    'darija': f" Khassna 3la l-a9al 1 3am d-9adimiya "
                              f"f-l-khidma dyalek l-hadiya.",
                    'ar':     f" نحتاج أقدمية لا تقل عن سنة في منصبك الحالي.",
                    'en':     f" We need at least 1 year of seniority "
                              f"in your current position.",
                },
            }
            enrich = enrichissements.get(feat, {})
            expl  += _t(enrich, langue) if enrich else ''

            # Ajouter les autres variables si plusieurs
            if len(vars_risque) > 1:
                autres = {
                    'fr':     f"\n\nD'autres points ont également influencé "
                              f"l'analyse : {', '.join(v['feature'] for v in vars_risque[1:3])}.",
                    'darija': f"\n\nKaynin 3oud noqat khra influenciaw "
                              f"l-ta7lil : {', '.join(v['feature'] for v in vars_risque[1:3])}.",
                    'ar':     f"\n\nكما أثّرت نقاط أخرى في التحليل.",
                    'en':     f"\n\nOther factors also influenced the "
                              f"analysis: {', '.join(v['feature'] for v in vars_risque[1:3])}.",
                }
                expl += _t(autres, langue)

            return expl

        # ── Intent : simulation / alternative ────────────────────
        if intent == 'simulation':
            if decision in ('REFUSE', 'REFUSE_ELIG', 'ALERTE'):
                raisons  = client_data.get('_raisons', [])
                mens_max = revenu * 0.40
                mont_max = mens_max * duree if duree > 0 else 0

                opts_fr, opts_dar, opts_en = [], [], []

                if ted > 0.40 or any('R2' in r for r in raisons):
                    diff = int((ted - 0.40) * revenu * duree) if duree > 0 else 0
                    opts_fr.append(f"Reduire le montant de {diff:,} MAD pour passer sous 40% endettement")
                    opts_dar.append(f"N9ess l-mablagh b {diff:,} MAD")
                    opts_en.append(f"Reduce amount by {diff:,} MAD to go below 40% debt ratio")

                if age_fin > 60 or any('R1b' in r for r in raisons):
                    dmax = int((60 - age) * 12) if age > 0 and age < 60 else 0
                    if dmax > 0:
                        opts_fr.append(f"Reduire la duree a {dmax} mois maximum (votre age = {age:.0f} ans)")
                        opts_dar.append(f"N9ess l-mudda l {dmax} chhour")
                        opts_en.append(f"Reduce duration to {dmax} months maximum")

                if any('R5' in r for r in raisons):
                    opts_fr.append("Attendre 12 mois d'anciennete dans votre emploi actuel")
                    opts_dar.append("Tsber 12 chhour f-khidma dyalek")
                    opts_en.append("Wait for 12 months seniority in your current job")

                if not opts_fr:
                    opts_fr  = [f"Montant maximum possible : {mont_max:,.0f} MAD avec votre revenu actuel"]
                    opts_dar = [f"Mablagh max : {mont_max:,.0f} MAD"]
                    opts_en  = [f"Maximum possible amount: {mont_max:,.0f} MAD with your current income"]

                titres = {
                    'fr':     "Voici ce que vous pouvez modifier pour obtenir votre credit :\n",
                    'darija': "Haw ash ymken tbeddel bach tdoz :\n",
                    'ar':     "ما يمكنك تغييره للحصول على القرض :\n",
                    'en':     "Here is what you can change to get your credit :\n",
                }
                all_opts = {'fr': opts_fr, 'darija': opts_dar, 'ar': opts_fr, 'en': opts_en}
                rep = titres.get(langue, titres['fr'])
                for opt in all_opts.get(langue, opts_fr):
                    rep += "-> " + opt + "\n"
                fin = {
                    'fr':     "\nSouhaitez-vous une simulation pour l'une de ces options ?",
                    'darija': "\nBghiti n7seb lik simulation ?",
                    'ar':     "\nهل تريد حساب محاكاة ؟",
                    'en':     "\nWould you like a simulation for one of these options ?",
                }
                rep += fin.get(langue, fin['fr'])
                return rep


        # ── Intent : documents ────────────────────────────────────
        if intent == 'document':
            docs_base  = documents_requis.get('base', [])
            docs_spec  = documents_requis.get('specifiques', [])

            if not docs_base and not docs_spec:
                return _t(TEMPLATES['general'], langue)

            entetes = {
                'fr':     f"Voici les documents nécessaires pour votre "
                          f"dossier {type_cr} :\n\n",
                'darija': f"Haw l-wra9 li khassek l-dossier "
                          f"dyal {type_cr} dyalek :\n\n",
                'ar':     f"إليك المستندات اللازمة لملف {type_cr}:\n\n",
                'en':     f"Here are the required documents for your "
                          f"{type_cr} file:\n\n",
            }

            base_titres = {
                'fr': "Documents obligatoires :",
                'darija': "Wra9 dyal lazem :",
                'ar': "المستندات الإلزامية:",
                'en': "Mandatory documents:",
            }
            spec_titres = {
                'fr': "\nDocuments spécifiques à votre dossier :",
                'darija': "\nWra9 khasssin b-dossier dyalek :",
                'ar': "\nمستندات خاصة بملفك:",
                'en': "\nDocuments specific to your file:",
            }

            rep  = _t(entetes, langue)
            rep += _t(base_titres, langue) + "\n"
            for d in docs_base[:5]:
                rep += f"  • {d}\n"

            if docs_spec:
                rep += _t(spec_titres, langue) + "\n"
                for d in docs_spec:
                    rep += f"  • {d}\n"

            upload_msgs = {
                'fr':     "\nVous pouvez uploader vos documents "
                          "directement ici.",
                'darija': "\nT9der t-uploadihom hna directly.",
                'ar':     "\nيمكنك رفع وثائقك مباشرة هنا.",
                'en':     "\nYou can upload your documents directly here.",
            }
            rep += _t(upload_msgs, langue)
            return rep

        # ── Intent : rappel ───────────────────────────────────────
        if intent == 'rappel':
            return _t(TEMPLATES['rappel'], langue)

        # ── Intent : délai ────────────────────────────────────────
        if intent == 'delai':
            return _t(TEMPLATES['delai'], langue)

        # ── Intent : accord docs ──────────────────────────────────
        if intent == 'accord_docs':
            return _t(TEMPLATES['accord_docs'], langue)

        # ── Intent : rendez-vous / agence ────────────────────────
        if intent == 'rendez_vous':
            # Flow RDV multi-étapes
            rdv_rep = traiter_rdv_flow(message, historique, langue)
            if rdv_rep:
                return rdv_rep
            from datetime import datetime, timedelta
            import random
            conseillers = [
                ("Youssef BENNANI",  "Conseiller Credit Senior", "Hay Riad — Rabat"),
                ("Salma HAJJI",      "Conseillere Credit",        "Agdal — Rabat"),
                ("Karim OUHADDOU",   "Conseiller Credit Senior", "Casa Centre"),
            ]
            cons = random.choice(conseillers)
            nom, titre, agence = cons
            creneaux = []
            jour = datetime.now()
            for delta in range(1, 4):
                d = jour + timedelta(days=delta)
                if d.weekday() < 5:
                    for h in ["09:00", "10:30", "14:00", "15:30"]:
                        creneaux.append(f"{d.strftime('%A %d/%m')} a {h}")
            creneaux = creneaux[:4]

            msgs_rdv = {
                'fr': (
                    f"Je vous mets en contact avec votre conseiller :\n\n"
                    f"👤 {nom}\n"
                    f"   {titre} — {agence}\n\n"
                    f"Creneaux disponibles :\n" +
                    "\n".join(f"→ {c}" for c in creneaux) +
                    "\n\nQuel creneau vous convient ?"
                ),
                'darija': (
                    f"Ghankhalik t9abbal m3a l-conseil dyalek :\n\n"
                    f"👤 {nom} — {agence}\n\n"
                    f"Les creneaux dyal daba :\n" +
                    "\n".join(f"-> {c}" for c in creneaux) +
                    "\n\nAsh wa9t kayna3jbek ?"
                ),
                'en': (
                    f"Let me connect you with your advisor :\n\n"
                    f"👤 {nom}\n"
                    f"   {titre} — {agence}\n\n"
                    f"Available slots :\n" +
                    "\n".join(f"-> {c}" for c in creneaux) +
                    "\n\nWhich slot works for you ?"
                ),
                'ar': (
                    f"سأضعك على تواصل مع مستشارك :\n\n"
                    f"👤 {nom} — {agence}\n\n"
                    f"المواعيد المتاحة :\n" +
                    "\n".join(f"-> {c}" for c in creneaux)
                ),
            }
            return msgs_rdv.get(langue, msgs_rdv['fr'])

        # ── General — contexte decision ───────────────────────────
        if decision == 'ACCORD':
            msgs = {
                'fr':
                    f"Votre dossier {type_cr} de {montant:,.0f} MAD est approuve. "
                    f"Je peux vous expliquer votre note ABB, les documents a apporter "
                    f"en agence, ou les prochaines etapes. Que souhaitez-vous savoir ?",
                'darija':
                    f"Dossier dyalek tqabbal. N9der nshrehlek "
                    f"la nota dyal ABB, l-wra9 li khassek, wla les etapes. "
                    f"Ash bghiti t3ref ?",
                'ar':
                    f"تم قبول ملفك. يمكنني شرح تنقيطك، الوثائق المطلوبة، "
                    f"أو الخطوات التالية. ماذا تريد أن تعرف؟",
                'en':
                    f"Your {type_cr} file is approved. I can explain your ABB rating, "
                    f"required documents, or next steps. What would you like to know?",
            }
            return _t(msgs, langue)

        return _t(TEMPLATES['general'], langue)

    def verifier_escalade(self, historique: list, message: str,
                          decision: str = '') -> dict:
        """
        Détecte si le client doit être escaladé vers un conseiller humain.
        Conditions : frustration, refus contesté, incompréhensions multiples.
        """
        msg_lower = message.lower()
        h_user    = [m for m in historique if m.get('role') == 'user']
        n_msgs    = len(h_user)

        FRUSTRATION = [
            'nul', 'scandaleux', 'honte', 'inadmissible', 'avocat',
            'plainte', 'tribunal', 'direction', 'banque nulle',
            'incompetent', 'chib', 'hmar', 'mzeyen',
        ]
        CONTESTATION = [
            'pas juste', 'injuste', 'erreur', 'faux', 'incorrect',
            'pas normal', 'conteste', 'comprends pas pourquoi',
            'mabghitch', 'hada ghalt',
        ]
        if n_msgs >= 3:
            last_3 = [m['content'].lower() for m in h_user[-3:]]
            if len(set(last_3)) == 1:
                return {
                    'escalade': True,
                    'raison':   'incomprehension_repetee',
                    'message':  {
                        'fr':     "Je remarque que ma réponse ne vous satisfait pas pleinement. Je vous mets en contact avec un conseiller Al Barid Bank qui pourra vous aider directement.",
                        'darija': "Shayf lli jawabek ma3jebkch. Ghankhalik tm3a conseiller dial Al Barid Bank.",
                        'ar':     "ألاحظ أن إجابتي لم تُرضِك. سأضعك على تواصل مع مستشار.",
                        'en':     "I notice my response isn't fully satisfying. Let me connect you with an advisor.",
                    }
                }

        for signal in FRUSTRATION:
            if signal in msg_lower:
                return {
                    'escalade': True,
                    'raison':   'frustration_detectee',
                    'message':  {
                        'fr':     "Je comprends votre frustration. Je vous mets immédiatement en contact avec un conseiller senior qui traitera votre dossier en priorité. Référence : " + str(hash(message))[-6:],
                        'darija': "Fahmtk. Ghankhalik tm3a conseiller kibir daba f-l-wqt. Référence : " + str(hash(message))[-6:],
                        'ar':     "أفهم إحباطك. سأضعك فوراً مع مستشار أول.",
                        'en':     "I understand your frustration. Connecting you with a senior advisor immediately.",
                    }
                }

        for signal in CONTESTATION:
            if signal in msg_lower and decision in ('REFUSE','REFUSE_ELIG'):
                return {
                    'escalade': True,
                    'raison':   'refus_conteste',
                    'message':  {
                        'fr':     "Votre contestation a été enregistrée. Un conseiller examinera votre dossier sous 48h et vous contactera. Vous pouvez aussi appeler le 080 200 32 32.",
                        'darija': "Contestation dyalek msejalha. Conseiller ghayshuf dossier dyalek f 48h.",
                        'ar':     "تم تسجيل اعتراضك. سيفحص مستشار ملفك خلال 48 ساعة.",
                        'en':     "Your contestation has been recorded. An advisor will review your file within 48h.",
                    }
                }

        return {'escalade': False, 'raison': '', 'message': {}}

    def resume_conversation(self, historique: list, langue: str = 'fr') -> str:
        """Génère un résumé court de la conversation pour le conseiller."""
        if not historique:
            return "Aucun échange."
        n       = len(historique)
        intents = [classifier_intention(m['content'])
                   for m in historique if m['role'] == 'user']
        top_i   = max(set(intents), key=intents.count) if intents else 'general'
        return (f"{n} messages échangés. "
                f"Sujet principal : {top_i}. "
                f"Langue : {langue}.")