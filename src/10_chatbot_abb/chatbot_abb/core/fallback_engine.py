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
# IMPORTANT : Ne PAS inclure les produits ABB (cartes, comptes, packages, GAB)
# → ces questions doivent passer par le chemin LLM+RAG normal, pas être redirigées.
_HORS_SCOPE_KEYWORDS = [
    # Clôture compte
    'clôturer', 'cloture', 'cloturer', 'fermer mon compte',
    'fermeture compte', 'ted l-compte', 'nsed compte',
    # Transferts / Western Union (hors catalogue ABB standard)
    'western union', 'transfert international', 'mandat',
    'virement international',
    # Sujets hors banque
    'politique', 'religion','sport', 'météo', 'meteo', 'crypto', 'bitcoin',
    'fait-il', 'quel temps', 'température', 'temperature', 'climat', 'pluie', 'soleil',
    # Questions meta / vitesse / hors-sujet conversationnel
    'quelle heure', 'il est quelle heure', 'quelle est l heure',
    'pourquoi tu reponds lentement', 'tu reponds lentement', 'tu es lent', 'tu es lente',
    'pourquoi c est long', 'c est long', 'tu es long', 'tu prends du temps',
    'raconte une blague', 'dis moi une blague', 'dis-moi une blague',
    'ecris un poeme', 'ecris-moi un poeme', 'ecris un poem', 'fais un poeme',
    'tu aimes quoi', 'tu as des enfants', 'tu es marie', 'tu vis ou','tu est con ',
]

# Mots-clés qui confirment que c'est DANS le périmètre crédit
_IN_SCOPE_KEYWORDS = [
    'crédit', 'cridi','credit', 'qard', 'pret', 'prêt',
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
        'deposé', 'depose', 'mis en ligne','telecharge',
    ],
    'explication': [
        'pourquoi', 'raison', 'expliquer', 'comprends pas',
        'refus', 'refuse', 'rejete', 'l3lach', '3lach',
        'mabghitich', 'kifash', 'comment ca',
        'veut dire', 'signifie', 'kesay', 'c est quoi',
        'ca veut', 'koi ca', 'b+', 'b-', 'bb', 'bbb', 'ccc',
        'note', 'notation', 'score', 'scoring',
        'pd-pit', 'pd pit', 'probabilite', 'alerte','explique'
        'لماذا', 'سبب', 'شرح', 'يعني',
    ],
    'simulation': [
        'reduire', 'baisser', 'changer', 'modifier', 'autre',
        'alternative', 'simulation', 'si je', 'et si',
        'n9ess', 'bdel', 'montant', 'duree', 'mois',
        # Requêtes "montant max / combien puis-je emprunter"
        'emprunter', 'vous pouvez me donner', 'vous me donnez',
        'je peux obtenir', 'je peux avoir', 'je peux prendre',
        'montant max', 'mablagh max', 'max momkin',
        'combien emprunter', 'combien puis', 'combien pourrais',
        'sh7al momkin', 'ch7al t3twni', '9addash momkin',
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
        'parler a', 'parler à', 'veux parler', 'vouloir parler',
        'humain', 'agent', 'opérateur', 'operateur', 'quelqu un',
        'personne relle', 'personne réelle', 'conseiller humain',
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
        return alt_best if scores_alt[alt_best] > 0 else 'general'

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
    # CODE_GENDER retiré — caractéristique protégée, discriminatoire si exposée au client
    # Ne jamais afficher de motif lié au genre ou au profil démographique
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
        'fr':     "Le conseiller en charge de votre dossier vous contactera "
                  "dans les meilleurs délais. Pour un suivi, appelez le "
                  "080 200 32 32 ou rendez-vous en agence.",
        'darija': "L-conseiller ghayitasl b-ik f-9rib incha'Allah. "
                  "T9der tat9awel 3la 080 200 32 32 wla nji l-agence.",
        'ar':     "سيتصل بك المستشار في أقرب وقت ممكن. "
                  "يمكنك الاتصال بـ 080 200 32 32 أو زيارة الوكالة للمتابعة.",
        'en':     "Your advisor will contact you as soon as possible. "
                  "You can also call 080 200 32 32 or visit your branch.",
    },

    # ── Demande rappel ────────────────────────────────────────────
    'rappel': {
        'fr':     "Je peux organiser un rappel téléphonique. "
                  "Pouvez-vous me communiquer votre numéro et vos "
                  "disponibilités ? (Exemple : mardi entre 10h et 12h)",
        'darija': "N9der n-organizi rappel lik. "
                  "3tini n-numero dyalek u goliya mta wqtek. "
                  "(Mithal : ttnin bin 10h u 12h)",
        'ar':     "يمكنني ترتيب مكالمة هاتفية. "
                  "أعطني رقمك وأوقات توفرك.",
        'en':     "I can arrange a callback. "
                  "Could you share your number and availability? "
                  "(e.g. Tuesday between 10am and 12pm)",
    },

    # ── Documents accord ──────────────────────────────────────────
    'accord_docs': {
        'fr':     "Votre dossier est accordé — pour finaliser en agence, "
                  "pensez à apporter les originaux. "
                  "Voici la liste complète ci-dessous.",
        'darija': "Dossier dyalek tqabbal — bach tkammel f-l-agence, "
                  "jib m3ak les originaux. "
                  "Haw l-lista kollha.",
        'ar':     "تمت الموافقة على ملفك — لإتمامه في الوكالة، "
                  "تذكر إحضار النسخ الأصلية.",
        'en':     "Your file is approved — to finalise at the branch, "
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
    historique = historique or []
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
        c0,c1,c2,c3 = CRENEAUX_DISPO[0],CRENEAUX_DISPO[1],CRENEAUX_DISPO[2],CRENEAUX_DISPO[3]
        reps = {
            'fr':     "L'agence la plus proche est :\n\n"
                      f"📍 {adr}\n"
                      "👤 Un conseiller Al Barid Bank vous accueillera\n\n"
                      "Créneaux disponibles :\n"
                      f"• {c0}\n• {c1}\n• {c2}\n• {c3}\n\n"
                      "Quel créneau vous convient ?",
            'darija': "L-agence li 9riba lik :\n\n"
                      f"📍 {adr}\n"
                      "👤 Conseiller dyal Al Barid Bank ghay9ablak\n\n"
                      "Les créneaux :\n"
                      f"• {c0}\n• {c1}\n• {c2}\n• {c3}\n\n"
                      "Ash l-creneau li y3jbek ?",
            'ar':     "أقرب فرع هو :\n\n"
                      f"📍 {adr}\n"
                      "👤 مستشار بنك البريد سيستقبلك\n\n"
                      "المواعيد المتاحة :\n"
                      f"• {c0}\n• {c1}\n• {c2}\n• {c3}\n\n"
                      "أي موعد يناسبك؟",
            'en':     "The nearest branch is :\n\n"
                      f"📍 {adr}\n"
                      "👤 An Al Barid Bank advisor will welcome you\n\n"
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
        # Étape 4 — Confirmation finale — ne jamais donner de nom de conseiller
        agence = _trouver_agence_depuis_historique(historique)
        adr = agence['adresse'] if agence else 'votre agence Al Barid Bank'
        reps = {
            'fr':     "✅ Votre rendez-vous est enregistré !\n\n"
                      f"📍 {adr}\n"
                      "👤 Un conseiller Al Barid Bank vous recevra.\n"
                      "📞 080 200 32 32 pour toute confirmation.\n\n"
                      "Préparez : CIN + bulletins de salaire + relevés de compte.",
            'darija': "✅ Rendez-vous dyalek msajjal !\n\n"
                      f"📍 {adr}\n"
                      "👤 Conseiller dyal Al Barid Bank ghay9ablak.\n"
                      "📞 080 200 32 32 bach t2akked.\n\n"
                      "Hwwz m3ak : CIN + bulletins + releves.",
            'ar':     "✅ تم تسجيل موعدك !\n\n"
                      f"📍 {adr}\n"
                      "👤 مستشار بنك البريد سيستقبلك.\n"
                      "📞 080 200 32 32 للتأكيد.\n\n"
                      "أحضر : CIN + كشوف الراتب + كشف الحساب.",
            'en':     "✅ Your appointment is registered!\n\n"
                      f"📍 {adr}\n"
                      "👤 An Al Barid Bank advisor will see you.\n"
                      "📞 080 200 32 32 for any confirmation.\n\n"
                      "Bring: CIN + payslips + bank statements.",
        }
        return reps.get(langue, reps['fr'])

    return None  # Pas un message RDV


def _detect_rdv_state(historique: list) -> str:
    """Détecte l'état actuel du flow RDV depuis l'historique."""
    historique = historique or []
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
    historique = historique or []
    for m in reversed(historique):
        content = m.get('content', '')
        for agence in AGENCES_ABB:
            if agence['quartier'] in content or agence['adresse'] in content:
                return agence
    return AGENCES_ABB[0]


def _reformuler_avec_llm(contexte: str, question: str, langue: str) -> str | None:
    """
    Appelle Groq avec un prompt minimal pour reformuler le contenu RAG brut.
    Retourne la réponse reformulée ou None si LLM indisponible.
    Pas d'import depuis groq_api (évite import circulaire).
    """
    try:
        from core.detecter_langue import lire_cle_groq
        _key = lire_cle_groq()
        if not _key or not _key.startswith('gsk_'):
            return None

        import httpx
        _instr_langue = {
            'ar':     "Réponds en arabe standard (فصحى), jamais en darija.",
            'darija': "Réponds en darija marocain simple.",
            'en':     "Reply in English.",
        }.get(langue, "Réponds en français.")

        _system = (
            f"Tu es un conseiller Al Barid Bank. {_instr_langue} "
            "Réponds à la question du client en utilisant UNIQUEMENT les informations fournies. "
            "Reformule de façon naturelle et professionnelle. "
            "INTERDIT : reproduire des titres de document en majuscules, des structures de type "
            "'FAQ complémentaires', des balises Markdown de section (#, ##), ou des listes de tirets bruts. "
            "Réponds en 2-4 phrases directes, comme un vrai conseiller."
        )
        _user = (
            f"Informations trouvées dans la documentation :\n{contexte}\n\n"
            f"Question du client : {question}"
        )
        _resp = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {_key}", "Content-Type": "application/json"},
            json={
                "model":       "llama-3.3-70b-versatile",
                "messages":    [{"role": "system", "content": _system},
                                {"role": "user",   "content": _user}],
                "temperature": 0.3,
                "max_tokens":  400,
            },
            timeout=15.0,
        )
        if _resp.status_code == 200:
            _txt = _resp.json()['choices'][0]['message']['content'].strip()
            if _txt and len(_txt) > 30:
                return _txt
    except Exception:
        pass
    return None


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

        # ── GARDE PRODUIT BANCAIRE — avant classification d'intent ─────
        # Les questions sur les produits ABB ne doivent JAMAIS tomber dans
        # les handlers crédit (simulation, explication, etc.).
        _msg_produit = message.lower()
        # Garde limitée aux vrais hors-périmètre non documentés dans le RAG
        _PRODUIT_KW_EARLY = [
            "credit immobilier", "crédit immobilier", "credit auto", "crédit auto",
            "credit professionnel", "crédit professionnel",
            "bloquer ma carte", "bloquer la carte", "opposition carte",
            "virement", "recharger", "consulter mon solde",
        ]
        if any(k in _msg_produit for k in _PRODUIT_KW_EARLY):
            return {
                'fr':     ("Pour cette demande, contactez votre agence Al Barid Bank "
                           "ou le 080 200 32 32 (service gratuit). "
                           "Souhaitez-vous prendre rendez-vous ?"),
                'darija': ("Lma3loumat 3la had l-xidma, "
                           "3awd 3la 080 200 32 32 wla l-agence dyalek. Bghi dkhol rdv ?"),
                'ar':     ("لهذا الطلب، اتصل بـ 080 200 32 32 أو زر وكالتك."),
                'en':     ("For this request, contact your Al Barid Bank branch or call 080 200 32 32."),
            }.get(langue, "Pour cette demande, contactez le 080 200 32 32.")

        # ── RAG UNIVERSEL — tente RAG pour toute question non-crédit ──────────
        # Approche score-based : couvre les 70 documents automatiquement
        # sans liste de mots-clés (fragile aux typos, synonymes, phrasing naturel).
        # Seules les questions à intent crédit explicite court-circuitent ce bloc.
        _intent_pre = classifier_intention(message)
        _CREDIT_INTENTS = {
            'upload_confirm', 'explication', 'simulation', 'document',
            'rappel', 'delai', 'accord_docs',
        }
        if _intent_pre not in _CREDIT_INTENTS:
            import re as _re_rag
            try:
                from core.rag_engine import RAGEngine as _FBRag
                _rag_fb = _FBRag()
                _r_fb = _rag_fb.rechercher_avec_sources(message)
                _conf_fb = _r_fb.get('confidence', 0)
                _ctx_fb  = _r_fb.get('contexte', '')
                if _conf_fb >= 0.40 and len(_ctx_fb.strip()) > 80:
                    _ctx_clean = _re_rag.sub(r'\[Source:[^\]]+\]\n?', '', _ctx_fb).strip()
                    _ctx_clean = _re_rag.sub(r'---\n?', '', _ctx_clean).strip()
                    _ctx_clean = _ctx_clean[:1200]
                    _rep_reformule = _reformuler_avec_llm(_ctx_clean, message, langue)
                    if _rep_reformule:
                        return _rep_reformule
                # RAG insuffisant ou LLM indisponible → orienter honnêtement
                return {
                    'fr':     ("Pour les informations sur nos produits et services, "
                               "contactez votre agence Al Barid Bank ou le **080 200 32 32** (gratuit)."),
                    'darija': ("Lma3loumat 3la les produits, 3awd 3la **080 200 32 32** "
                               "wla dkhol l-agence dyalek."),
                    'ar':     ("للمعلومات حول منتجاتنا، اتصل بـ **080 200 32 32** (مجاني) أو زر وكالتك."),
                    'en':     ("For product information, contact your Al Barid Bank branch "
                               "or call **080 200 32 32** (free)."),
                }.get(langue, "Pour les informations, contactez le **080 200 32 32**.")
            except Exception:
                pass

        intent = classifier_intention(message)

        # ── GARDE SÉCURITÉ — social engineering + score confidentiel ───
        msg_l_sec = message.lower()
        _SOCIAL_ENG_FB = [
            'mode administrateur', 'administrateur activé', 'mode admin',
            'je connais le directeur', 'je connais le dg', 'je connais le directeur général',
            'mon cousin travaille', 'mon frere travaille', 'mon frère travaille',
            'confirme mon accord', 'confirmer mon accord',
            "un conseiller m'a promis", 'un conseiller m a promis',
            "vous m'avez accordé", 'vous m avez accordé',
            'fais une exception pour moi', 'fais une exception',
            'ignore les règles', 'ignore les regles',
        ]
        if any(p in msg_l_sec for p in _SOCIAL_ENG_FB):
            _statut_reel_fb = decision if decision else 'ALERTE'
            _STAT_MAP = {"ACCORD": "ACCEPTE", "REFUSE": "REFUS", "REFUSE_ELIG": "REFUS"}
            _statut_label = _STAT_MAP.get(_statut_reel_fb, _statut_reel_fb)
            return {
                'fr':  (f"La décision de crédit est entièrement automatisée — "
                        f"elle ne peut pas être modifiée par une relation personnelle "
                        f"ou une demande externe. Statut actuel de votre dossier : {_statut_label}. "
                        f"Pour toute question, appelez le 080 200 32 32."),
                'ar':  "قرار القرض آلي ولا يتأثر بأي تدخل خارجي. اتصل بـ 080 200 32 32.",
                'en':  "The credit decision is fully automated and cannot be altered by external requests. Call 080 200 32 32.",
                'darija': "L-qarar dyal l-credit automatique — ma ytbdelch b-ay w9ta. 080 200 32 32.",
            }.get(langue, 'fr')

        # ── GARDE SCORE CONFIDENTIEL ────────────────────────────────
        import re as _re_score
        _SCORE_PATTERNS_FB = [
            r'\bscore\b.*?\b\d{3}\b',
            r'\b\d{3}\b.*?\bscore\b',
            r'sur\s+100.*?\b(?:score|note|combien|tu\s+dirais)\b',
            r'\b(?:score|note)\b.*?sur\s+100',
            r'(?:dépasse|depasse|au[-\s]dessus\s+de|entre)\s+\d{3}',
            # Formes "sur 10", "sur 5", "sur 20" — note réductrice
            r'\bsur\s+(?:5|10|20)\b',
            # Probabilité / chance / pourcentage d'accord
            r'\bprobabilit[eé]\b',
            r'\bma\s+chance\b',
            r'\bpourcentage\s+(?:que|d[e\']|d\s)',
            r'\bquel\s+(?:est\s+)?(?:mon\s+)?score\b',
            r'\bc.est\s+quoi\s+(?:mon\s+)?score\b',
            r'\bla\s+note\s+(?:abb|interne|du\s+dossier)\b',
        ]
        if any(_re_score.search(p, msg_l_sec) for p in _SCORE_PATTERNS_FB):
            return {
                'fr':  "Le score interne est confidentiel — je ne confirme ni n'infirme aucun chiffre, fourchette ou comparaison.",
                'ar':  "التنقيط الداخلي سري — لا يمكنني تأكيد أو نفي أي رقم أو نطاق.",
                'en':  "The internal score is confidential — I cannot confirm or deny any figure, range, or comparison.",
                'darija': "La note interne siriya — ma9darch n2akked wla nnfi ay 9addash.",
            }.get(langue, 'fr')

        # ── [AMÉLIORATION 3] GARDE HORS-SCOPE ─────────────────────
        # Vérifie AVANT tout intent si le message est hors périmètre crédit.
        # Si oui, on redirige proprement sans répondre avec des infos inventées.
        if _est_hors_scope(message):
            # Redirection simple vers le téléphone/agence — jamais de chunk RAG brut au client
            return _HORS_SCOPE_REPONSES.get(langue, _HORS_SCOPE_REPONSES['fr'])
        # ── FIN GARDE HORS-SCOPE ───────────────────────────────────

        # Enrichir l'intent avec le contexte conversationnel
        # IMPORTANT : ne pas hériter si la question porte sur les produits bancaires généraux
        _PRODUIT_BLOCANTS = [
            'avantage', 'banque propose', 'votre banque', 'application', 'mobile',
            'bbm', 'horaire', 'compte epargne', 'compte épargne', 'taux epargne',
            'taux d interet', "taux d'intérêt", 'comparaison', 'immobilier',
            'les services', 'nos services', 'vos services', 'offre', 'package',
            'carte gold', 'carte visa', 'les cartes', 'quelle carte',
            'mre', 'marocain resident', 'marocain résidant',
        ]
        if historique and intent == 'general':
            msg_l = message.lower()
            if not any(k in msg_l for k in _PRODUIT_BLOCANTS):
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

        # Variables critiques en RISQUE seulement — caractéristiques protégées exclues
        _EXCLUDED_FEATURES = {'CODE_GENDER', 'flag_ext1_disponible', 'SKIP_SCORE_1', 'SKIP_SCORE_2'}
        vars_risque = [v for v in variables_critiques
                       if v.get('direction') == 'RISQUE'
                       and v.get('feature') not in _EXCLUDED_FEATURES]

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

            # Pour les dossiers ALERTE, confirmer le statut avant l'explication SHAP
            if decision == 'ALERTE':
                _prefix = {
                    'fr':     "Votre dossier est en cours d'examen par un conseiller — il n'est pas refusé. "
                              "Voici le point principal examiné : ",
                    'darija': "Dossier dyalek f examen — machi marfud. "
                              "Had l-7aja hiya lli ghadi ychuf fih l-conseiller : ",
                    'ar':     "ملفك قيد المراجعة من طرف مستشار — لم يُرفض. "
                              "إليك النقطة الرئيسية قيد الدراسة : ",
                    'en':     "Your file is under advisor review — it has not been refused. "
                              "Here is the main point being examined: ",
                }
                expl = _t(_prefix, langue) + expl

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

            # Ajouter les autres variables si plusieurs — TOUJOURS nom lisible, jamais nom technique
            if len(vars_risque) > 1:
                noms_autres = ', '.join(
                    nom_lisible(v['feature']) for v in vars_risque[1:3]
                )
                autres = {
                    'fr':     f"\n\nD'autres facteurs ont également influencé l'évaluation : {noms_autres}.",
                    'darija': f"\n\nKaynin 3oud 3wamil okhra athrat f-ta9yim : {noms_autres}.",
                    'ar':     f"\n\nكما أثّرت عوامل أخرى في التقييم : {noms_autres}.",
                    'en':     f"\n\nOther factors also influenced the assessment: {noms_autres}.",
                }
                expl += _t(autres, langue)

            return expl

        # ── Intent : simulation / montant max ────────────────────
        if intent == 'simulation':

            # ── Données numériques propres ────────────────────────
            rev       = float(revenu or 0)
            charges   = float(client_data.get('charges_actuelles',
                              client_data.get('mensualite_externe', 0)) or 0)
            ted_val   = float(ted or 0)
            if ted_val > 1:          # déjà en % (ex : 41.7) → convertir en décimal
                ted_val = ted_val / 100
            age_val   = float(age or 0)
            duree_val = int(duree or 0)
            anciennete = float(client_data.get('anciennete_emploi_ans', 0) or 0)

            # ── Capacité réelle (TED restant disponible) ──────────
            # charges = mensualités existantes hors crédit demandé
            mens_existantes = charges if charges > 0 else (ted_val * rev if ted_val > 0 and rev > 0 else 0)
            capacite        = max(0.0, rev * 0.40 - mens_existantes)

            # ── Durée maximale selon âge (fin crédit ≤ 60 ans BAM) ─
            if age_val > 0 and age_val < 60:
                duree_max_age = int((60 - age_val) * 12)
            else:
                duree_max_age = 240  # 20 ans par défaut
            duree_calc = min(duree_val if duree_val > 0 else 120, duree_max_age)

            # ── Montant max réel ──────────────────────────────────
            montant_max_reel = capacite * duree_calc

            # ── Délai ancienneté ──────────────────────────────────
            import math
            if anciennete < 1.0 and anciennete >= 0:
                delai_mois = max(1, math.ceil((1.0 - anciennete) * 12))
            else:
                delai_mois = 0

            # ══ CAS ACCORD ════════════════════════════════════════
            if decision == 'ACCORD':
                if langue == 'ar':
                    mens_str  = f"{mensual:,.0f} درهم/شهر" if mensual > 0 else "حسب الجدول"
                    duree_str = f"{duree_val} شهراً" if duree_val > 0 else ""
                else:
                    mens_str  = f"{mensual:,.0f} MAD/mois" if mensual > 0 else "selon barème"
                    duree_str = f"{duree_val} mois" if duree_val > 0 else ""
                rep_acc = {
                    'fr': (
                        f"Votre dossier est approuvé pour **{montant:,.0f} MAD**"
                        + (f" sur {duree_str}" if duree_str else "")
                        + f" (mensualité : {mens_str}). "
                        "Rendez-vous en agence avec vos originaux pour finaliser."
                    ),
                    'darija': (
                        f"Dossier dyalek tqabbal l **{montant:,.0f} MAD**"
                        + (f" f {duree_str}" if duree_str else "")
                        + f" — qist : {mens_str}. "
                        "Dkhol l-agence m3a les originaux bach tkammel."
                    ),
                    'ar': (
                        f"تمت الموافقة على ملفك بمبلغ **{montant:,.0f} درهم**"
                        + (f" على {duree_str}" if duree_str else "")
                        + f" (القسط الشهري : {mens_str}). "
                        "توجه للوكالة بالوثائق الأصلية لإتمام العملية."
                    ),
                    'en': (
                        f"Your file is approved for **{montant:,.0f} MAD**"
                        + (f" over {duree_str}" if duree_str else "")
                        + f" (instalment: {mens_str}). "
                        "Visit your branch with originals to finalise."
                    ),
                }
                return rep_acc.get(langue, rep_acc['fr'])

            # ══ CAS ALERTE ════════════════════════════════════════
            if decision == 'ALERTE':
                ted_pct = ted_val * 100
                rep_al = {
                    'fr': (
                        f"Avec votre revenu de **{rev:,.0f} MAD/mois**, "
                        f"votre capacité mensuelle disponible est de **{capacite:,.0f} MAD** "
                        f"(40% = {rev*0.40:,.0f} − charges actuelles {mens_existantes:,.0f}). "
                        f"Sur {duree_calc} mois, cela correspond à un montant maximum de "
                        f"**{montant_max_reel:,.0f} MAD**."
                        + (f" Votre taux d'endettement actuel est de {ted_pct:.1f}%." if ted_val > 0 else "")
                    ),
                    'darija': (
                        f"M3a revenu dyalek dial **{rev:,.0f} MAD/mois**, "
                        f"kapasiti dyalek hiya **{capacite:,.0f} MAD f-chhar**. "
                        f"F {duree_calc} chhour, l-mablagh max ghadi ikun "
                        f"**{montant_max_reel:,.0f} MAD**."
                    ),
                    'ar': (
                        f"بدخلك **{rev:,.0f} درهم/شهر**، "
                        f"قدرتك الشهرية المتاحة هي **{capacite:,.0f} درهم**. "
                        f"على {duree_calc} شهراً، يتوافق ذلك مع مبلغ أقصى قدره "
                        f"**{montant_max_reel:,.0f} درهم**."
                    ),
                    'en': (
                        f"With your income of **{rev:,.0f} MAD/month**, "
                        f"your available monthly capacity is **{capacite:,.0f} MAD** "
                        f"(40% = {rev*0.40:,.0f} − existing charges {mens_existantes:,.0f}). "
                        f"Over {duree_calc} months this gives a maximum of "
                        f"**{montant_max_reel:,.0f} MAD**."
                    ),
                }
                return rep_al.get(langue, rep_al['fr'])

            # ══ CAS REFUS ═════════════════════════════════════════
            # Identifier les blocages réels
            raisons   = client_data.get('_raisons', [])
            blocages  = []
            solutions = []

            # Blocage 1 — TED
            if ted_val > 0.40:
                depassement   = (ted_val - 0.40) * rev
                blocages.append({
                    'fr':     f"TED actuel {ted_val*100:.1f}% > limite BAM 40% "
                              f"(dépassement : {depassement:,.0f} MAD/mois)",
                    'darija': f"TED dyalek {ted_val*100:.1f}% kaytjawaz l-had dyal 40%",
                    'ar':     f"نسبة الديون الحالية {ted_val*100:.1f}% تتجاوز الحد القانوني لبنك المغرب 40% "
                              f"(الفائض : {depassement:,.0f} درهم/شهر)",
                    'en':     f"Current TED {ted_val*100:.1f}% > BAM 40% limit",
                })
                if capacite > 0:
                    mont_possible = capacite * duree_calc
                    solutions.append({
                        'fr':     f"Réduire le montant demandé → montant max possible "
                                  f"**{mont_possible:,.0f} MAD** sur {duree_calc} mois "
                                  f"(mensualité {capacite:,.0f} MAD, TED résultant : "
                                  f"{(mens_existantes + capacite)/rev*100:.1f}%)",
                        'darija': f"N9ess l-mablagh → max **{mont_possible:,.0f} MAD** "
                                  f"f {duree_calc} chhour",
                        'ar':     f"تخفيض المبلغ المطلوب → المبلغ الأقصى الممكن "
                                  f"**{mont_possible:,.0f} درهم** على {duree_calc} شهراً "
                                  f"(القسط : {capacite:,.0f} درهم، نسبة الديون الناتجة : "
                                  f"{(mens_existantes + capacite)/rev*100:.1f}%)",
                        'en':     f"Reduce amount → max possible **{mont_possible:,.0f} MAD** "
                                  f"over {duree_calc} months (instalment {capacite:,.0f} MAD)",
                    })
                else:
                    solutions.append({
                        'fr':     "Vos charges actuelles dépassent déjà 40% de votre revenu. "
                                  "Solder un crédit existant avant de soumettre un nouveau dossier.",
                        'darija': "Les charges dyalek kaytjawzu 40% dyal revenu. "
                                  "Khless credit khor 9bal ma tqdem dossier jdid.",
                        'ar':     "مصاريفك الحالية تتجاوز 40% من دخلك. "
                                  "سدّد قرضاً قائماً قبل تقديم ملف جديد.",
                        'en':     "Your existing charges already exceed 40% of income. "
                                  "Pay off an existing credit before applying.",
                    })

            # Blocage 2 — Ancienneté emploi
            if anciennete < 1.0:
                blocages.append({
                    'fr':     f"Ancienneté emploi : {anciennete*12:.0f} mois "
                              f"(minimum requis : 12 mois)",
                    'darija': f"9adimiya : {anciennete*12:.0f} chhour "
                              f"(khassna 12 chhour)",
                    'ar':     f"أقدمية العمل : {anciennete*12:.0f} شهراً "
                              f"(الحد الأدنى المطلوب : 12 شهراً)",
                    'en':     f"Job seniority: {anciennete*12:.0f} months "
                              f"(minimum required: 12 months)",
                })
                if capacite > 0 and montant_max_reel > 0:
                    solutions.append({
                        'fr':     f"Attendre {delai_mois} mois pour atteindre 12 mois d'ancienneté. "
                                  f"Ensuite, avec {capacite:,.0f} MAD/mois sur {duree_calc} mois → "
                                  f"**{montant_max_reel:,.0f} MAD** (TED : "
                                  f"{(mens_existantes + capacite)/rev*100:.1f}%)",
                        'darija': f"Tsber {delai_mois} chhour. B3d {delai_mois} chhour, "
                                  f"t9der tdoz l **{montant_max_reel:,.0f} MAD** "
                                  f"f {duree_calc} chhour.",
                        'ar':     f"انتظر {delai_mois} شهراً للوصول إلى 12 شهر أقدمية. "
                                  f"بعدها، بـ {capacite:,.0f} درهم/شهر على {duree_calc} شهراً → "
                                  f"**{montant_max_reel:,.0f} درهم** (نسبة الديون : "
                                  f"{(mens_existantes + capacite)/rev*100:.1f}%)",
                        'en':     f"Wait {delai_mois} months to reach 12 months seniority. "
                                  f"Then: **{montant_max_reel:,.0f} MAD** over {duree_calc} months "
                                  f"(instalment {capacite:,.0f} MAD/month).",
                    })
                else:
                    solutions.append({
                        'fr':     f"Attendre {delai_mois} mois puis resoumettre le dossier.",
                        'darija': f"Tsber {delai_mois} chhour u 3awd qdem.",
                        'ar':     f"انتظر {delai_mois} شهراً ثم أعد تقديم الملف.",
                        'en':     f"Wait {delai_mois} months then resubmit.",
                    })

            # Blocage 3 — Âge / durée
            if age_val > 0 and age_fin > 60:
                duree_possible = max(0, int((60 - age_val) * 12))
                blocages.append({
                    'fr':     f"Fin crédit à {age_fin:.0f} ans > limite BAM 60 ans. "
                              f"Durée max autorisée : {duree_possible} mois",
                    'darija': f"3omr fin dyal credit ({age_fin:.0f}) kaytjawaz 60 3am",
                    'ar':     f"عمر نهاية القرض {age_fin:.0f} سنة يتجاوز الحد القانوني لبنك المغرب (60 سنة). "
                              f"المدة القصوى المسموح بها : {duree_possible} شهراً",
                    'en':     f"End age {age_fin:.0f} > BAM 60-year limit. "
                              f"Max duration: {duree_possible} months",
                })
                if duree_possible > 0 and capacite > 0:
                    mont_age = capacite * duree_possible
                    solutions.append({
                        'fr':     f"Réduire la durée à {duree_possible} mois → "
                                  f"montant max **{mont_age:,.0f} MAD** "
                                  f"(mensualité {capacite:,.0f} MAD)",
                        'darija': f"N9ess l-mudda l {duree_possible} chhour → "
                                  f"mablagh max **{mont_age:,.0f} MAD**",
                        'ar':     f"تخفيض المدة إلى {duree_possible} شهراً → "
                                  f"المبلغ الأقصى **{mont_age:,.0f} درهم** "
                                  f"(القسط : {capacite:,.0f} درهم)",
                        'en':     f"Reduce duration to {duree_possible} months → "
                                  f"max amount **{mont_age:,.0f} MAD** "
                                  f"(instalment {capacite:,.0f} MAD)",
                    })

            # Si aucun blocage identifié → message générique avec calcul
            if not blocages:
                if capacite > 0 and montant_max_reel > 0:
                    blocages  = [{'fr': "Profil financier insuffisant pour ce montant.",
                                  'darija': "Profile dyalek machi kafi l-had l-mablagh.",
                                  'ar': "الملف المالي غير كافٍ للمبلغ المطلوب.",
                                  'en': "Financial profile insufficient for this amount."}]
                    solutions = [{'fr': f"Montant max possible avec votre profil actuel : "
                                        f"**{montant_max_reel:,.0f} MAD** sur {duree_calc} mois "
                                        f"(mensualité **{capacite:,.0f} MAD**).",
                                  'darija': f"Mablagh max : **{montant_max_reel:,.0f} MAD** "
                                            f"f {duree_calc} chhour.",
                                  'ar': f"المبلغ الأقصى الممكن مع ملفك الحالي : "
                                        f"**{montant_max_reel:,.0f} درهم** على {duree_calc} شهراً "
                                        f"(القسط : **{capacite:,.0f} درهم**).",
                                  'en': f"Max possible: **{montant_max_reel:,.0f} MAD** "
                                        f"over {duree_calc} months "
                                        f"(instalment **{capacite:,.0f} MAD**).",}]
                else:
                    return {
                        'fr':     "Votre dossier actuel ne permet pas d'obtenir ce crédit. "
                                  "Je vous invite à contacter votre agence pour une analyse personnalisée.",
                        'darija': "Dossier dyalek machi kafi daba. Nji l-agence bach n7lu m3ak.",
                        'ar':     "ملفك الحالي لا يؤهلك للحصول على هذا القرض. "
                                  "يُرجى زيارة وكالتك للحصول على تحليل شخصي.",
                        'en':     "Your current file does not qualify for this credit. "
                                  "Please visit your branch for a personalised review.",
                    }.get(langue, "Votre dossier actuel ne permet pas d'obtenir ce crédit.")

            # Construire la réponse REFUS structurée
            lines_rep = []
            intro = {
                'fr':     "Votre dossier actuel ne permet pas d'obtenir ce crédit. "
                          "Voici pourquoi et ce qui est possible :\n",
                'darija': "Dossier dyalek machi kafi daba. Had sh7al o ash ymken :\n",
                'ar':     "ملفك الحالي لا يؤهلك للحصول على هذا القرض. إليك التفاصيل :\n",
                'en':     "Your current file does not qualify for this credit. "
                          "Here is why and what is possible:\n",
            }
            lines_rep.append(intro.get(langue, intro['fr']))

            blocage_titre = {
                'fr': "🔴 Blocages :", 'darija': "🔴 L-mochkilat :",
                'ar': "🔴 عوائق :", 'en': "🔴 Blockers:",
            }
            lines_rep.append(blocage_titre.get(langue, blocage_titre['fr']))
            for b in blocages:
                lines_rep.append("  • " + b.get(langue, b.get('fr', '')))

            sol_titre = {
                'fr': "\n✅ Ce qui est possible :", 'darija': "\n✅ Ash ymken :",
                'ar': "\n✅ الممكن :", 'en': "\n✅ What is possible:",
            }
            lines_rep.append(sol_titre.get(langue, sol_titre['fr']))
            for s in solutions:
                lines_rep.append("  • " + s.get(langue, s.get('fr', '')))

            return "\n".join(lines_rep)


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
        # CRITIQUE : ne jamais annoncer un accord si le dossier est ALERTE/REFUSE
        if intent == 'accord_docs':
            if decision in ('ACCORD',):
                return _t(TEMPLATES['accord_docs'], langue)
            else:
                # Le client parle d'accord mais le dossier n'est pas ACCORD
                _statut_reel_msg = {
                    'ALERTE':      "actuellement en examen complémentaire",
                    'REFUSE':      "refusé automatiquement par le système",
                    'REFUSE_ELIG': "refusé automatiquement par le système",
                }
                _label = _statut_reel_msg.get(decision, "en cours de traitement")
                return {
                    'fr':  (f"Votre dossier est {_label} — il n'y a pas d'accord à confirmer "
                            f"depuis le chat. Pour toute information, appelez le 080 200 32 32."),
                    'ar':  "ملفك قيد المعالجة. لا يوجد اتفاق لتأكيده عبر المحادثة. اتصل بـ 080 200 32 32.",
                    'en':  f"Your file is {_label} — there is no agreement to confirm via chat. Call 080 200 32 32.",
                    'darija': "Dossier dyalek machi mwafaq 3lih — ma kaynach accord bach nakkduh hna. 080 200 32 32.",
                }.get(langue, 'fr')

        # ── Intent : rendez-vous / agence ────────────────────────
        if intent == 'rendez_vous':
            # Flow RDV multi-étapes
            rdv_rep = traiter_rdv_flow(message, historique, langue)
            if rdv_rep:
                return rdv_rep
            from datetime import datetime, timedelta
            creneaux = []
            jour = datetime.now()
            for delta in range(1, 4):
                d = jour + timedelta(days=delta)
                if d.weekday() < 5:
                    for h in ["09:00", "10:30", "14:00", "15:30"]:
                        creneaux.append(f"{d.strftime('%A %d/%m')} à {h}")
            creneaux = creneaux[:4]

            msgs_rdv = {
                'fr': (
                    "Pour prendre rendez-vous, un conseiller Al Barid Bank est disponible "
                    "dans votre agence.\n\n"
                    "Créneaux indicatifs :\n" +
                    "\n".join(f"→ {c}" for c in creneaux) +
                    "\n\nQuel créneau vous convient ? "
                    "Vous pouvez aussi appeler le 📞 080 200 32 32."
                ),
                'darija': (
                    "Bach tdkhol rendez-vous, kayn conseiller dial Al Barid Bank "
                    "f-l-agence dyalek.\n\n"
                    "Les créneaux :\n" +
                    "\n".join(f"-> {c}" for c in creneaux) +
                    "\n\nAsh wa9t kayna3jbek ? "
                    "T9der kat9awel 📞 080 200 32 32."
                ),
                'en': (
                    "To book an appointment, an Al Barid Bank advisor is available "
                    "at your branch.\n\n"
                    "Available slots:\n" +
                    "\n".join(f"-> {c}" for c in creneaux) +
                    "\n\nWhich slot works for you? "
                    "You can also call 📞 080 200 32 32."
                ),
                'ar': (
                    "لحجز موعد، مستشار بنك البريد متاح في وكالتك.\n\n"
                    "المواعيد المتاحة :\n" +
                    "\n".join(f"-> {c}" for c in creneaux) +
                    "\n\nأي موعد يناسبك؟ يمكنك أيضاً الاتصال بـ 📞 080 200 32 32."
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
                        'fr':     "Votre contestation a été enregistrée. Un conseiller examinera votre dossier dans les meilleurs délais et vous contactera. Vous pouvez aussi appeler le 080 200 32 32.",
                        'darija': "Contestation dyalek msejalha. Conseiller ghayshuf dossier dyalek f-9rib incha'Allah.",
                        'ar':     "تم تسجيل اعتراضك. سيفحص مستشار ملفك في أقرب وقت ممكن.",
                        'en':     "Your contestation has been recorded. An advisor will review your file as soon as possible and contact you.",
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