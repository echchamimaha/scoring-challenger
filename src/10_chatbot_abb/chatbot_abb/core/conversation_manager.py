"""
core/conversation_manager.py
Gestionnaire d'état conversationnel — évite répétitions, garde contexte,
gère le flow RDV et le transfert conseiller.

═══ CORRECTIONS ═══
  - _detecter_intent() : nouvel intent "ouverture_compte"
  - _detecter_intent() : "documents" détecté AVANT "agence"
    → "ila jit l agence achmen document njib m3aya" → documents ✓
  - _detecter_intent() : gestion typos ("documenet", "neftah", "nhel")
  - _detecter_intent() : "njib m3aya", "achmen document" ajoutés aux docs
  - _etat_rdv() : ne se déclenche plus si client parle de documents
"""

import re
import unicodedata
from datetime import datetime, timedelta

# ── Phrases interdites — à ne jamais répéter ──────────────────
PHRASES_INTERDITES = [
    "khassk njib décision dyalek",
    "njib décision dyalek",
    "khassk t3rf kifach t9der t9bel",
    "ahssen ma tjib m3ak les informations dyalek",
    "khassk tafassi 3lihom",
    "w t9bel l-documents dyalek",
    "w njib jawab dyalek",
    # ── Anti-repeat ALERTE (vu répété 5× dans prod) ───────────────
    "votre dossier n'est pas refusé",
    "ni refusé définitivement",
    "ni accordé automatiquement",
    "votre dossier est en cours d'examen approfondi",
    "un conseiller reviendra vers vous dans les meilleurs délais",
    # ── Anti-repeat ALERTE — variantes observées en prod ──────────
    "votre dossier est en cours d'examen par un conseiller",
    "voici le point principal examiné",
    "il n'est pas refusé. voici le point principal",
    "votre dossier est en cours d'examen par un conseiller — il n'est pas refusé",
    "votre dossier est en examen — il n'est pas refusé",
    # ── Anti-repeat délai chiffré ─────────────────────────────────
    "48 à 72 heures ouvrées",
    "48 à 72 heures",
    "délai habituel est de 48",
]

# ── Agences mock ──────────────────────────────────────────────
AGENCES = [
    {
        "nom":        "Agence Belvedère",
        "quartier":   "belvedere",
        "adresse":    "47 Boulevard Brahim Roudani, Casablanca",
        "tel":        "0522-48-XX-XX",
        "horaires":   "Lun–Ven 08h30–16h30 / Sam 09h–12h",
        "conseiller": "Karim Benali",
        "google_maps":"https://maps.app.goo.gl/belvedere",
    },
    {
        "nom":        "Agence Maârif",
        "quartier":   "maarif",
        "adresse":    "12 Rue Mustapha El Maâni, Casablanca",
        "tel":        "0522-23-XX-XX",
        "horaires":   "Lun–Ven 08h30–16h30 / Sam 09h–12h",
        "conseiller": "Sara Alaoui",
        "google_maps":"https://maps.app.goo.gl/maarif",
    },
    {
        "nom":        "Agence Ain Sebaâ",
        "quartier":   "ain sebaa",
        "adresse":    "123 Boulevard Zerktouni, Ain Sebaâ, Casablanca",
        "tel":        "0522-35-XX-XX",
        "horaires":   "Lun–Ven 08h30–16h30",
        "conseiller": "Mehdi Tazi",
        "google_maps":"https://maps.app.goo.gl/ainsebaa",
    },
    {
        "nom":        "Agence Hay Hassani",
        "quartier":   "hay hassani",
        "adresse":    "88 Avenue Lalla Yacout, Hay Hassani, Casablanca",
        "tel":        "0522-41-XX-XX",
        "horaires":   "Lun–Ven 08h30–16h30",
        "conseiller": "Nadia Benkirane",
        "google_maps":"https://maps.app.goo.gl/hayhassani",
    },
    {
        "nom":        "Agence Agdal",
        "quartier":   "agdal",
        "adresse":    "5 Avenue Fal Ould Oumeir, Agdal, Rabat",
        "tel":        "0537-67-XX-XX",
        "horaires":   "Lun–Ven 08h30–16h30 / Sam 09h–12h",
        "conseiller": "Fatima Bennani",
        "google_maps":"https://maps.app.goo.gl/agdal",
    },
]

_JOURS_FR = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"]
_HEURES   = ["09h30", "11h00", "14h30", "16h00"]

CRENEAUX = [
    "Lundi 09h00", "Lundi 10h30", "Lundi 14h00", "Lundi 15h30",
    "Mardi 09h00", "Mardi 10h30", "Mardi 14h00", "Mardi 15h30",
    "Mercredi 09h00", "Mercredi 11h00", "Mercredi 14h30",
    "Jeudi 09h00", "Jeudi 10h30", "Jeudi 15h00",
    "Vendredi 09h00", "Vendredi 10h00",
]


def _normaliser_texte(texte: str) -> str:
    """Lowercase + strip accents for fuzzy matching (Ain Sebaâ → ain sebaa)."""
    return ''.join(
        c for c in unicodedata.normalize('NFD', texte.lower())
        if unicodedata.category(c) != 'Mn'
    )


def prochain_creneaux_reels(n: int = 4) -> list:
    creneaux, j = [], datetime.now() + timedelta(days=1)
    while len(creneaux) < n:
        if j.weekday() < 5:
            nom   = _JOURS_FR[j.weekday()]
            date_ = j.strftime("%d/%m")
            for h in _HEURES:
                creneaux.append(f"{nom} {date_} a {h}")
                if len(creneaux) >= n:
                    break
        j += timedelta(days=1)
    return creneaux


# ══════════════════════════════════════════════════════════════
class ConversationManager:
    """
    Garde l'état de la conversation pour éviter les répétitions
    et gérer les flows multi-tours (RDV, agence, escalade).
    """

    def __init__(self):
        self.etat = {
            "rdv_step":          0,
            "agence_trouvee":    None,
            "creneau_choisi":    None,
            "tel_client":        None,
            "escalade_demandee": False,
            "topics_mentionnes": set(),
            "last_intents":      [],
            "derniere_reponse":  "",
        }

    def analyser(self, message: str, historique: list, decision: str) -> dict:
        historique = historique or []
        msg    = message.lower()
        hist_u = [m.get("content", "").lower() for m in historique
                  if m.get("role") == "user"]
        hist_b = [m.get("content", "") for m in historique
                  if m.get("role") == "assistant"]

        already_said = self._phrases_deja_dites(hist_b)
        topics_deja  = self._topics_deja_mentionnes(hist_b)
        rdv_state    = self._etat_rdv(hist_u, hist_b, msg)
        # Priorité au message courant seul — l'historique ne doit pas écraser la ville actuelle
        agence       = self._agence_mentionnee(msg)
        escalade     = self._veut_conseiller(msg)
        intent       = self._detecter_intent(msg)

        return {
            "intent":      intent,
            "rdv_state":   rdv_state,
            "agence":      agence,
            "escalade":    escalade,
            "already_said":already_said,
            "topics_deja": topics_deja,
            "n_messages":  len(hist_u),
        }

    def _phrases_deja_dites(self, hist_bot: list) -> list:
        deja  = []
        texte = " ".join(hist_bot[-6:]).lower()
        for ph in PHRASES_INTERDITES:
            if ph.lower() in texte:
                deja.append(ph)
        return deja

    def _topics_deja_mentionnes(self, hist_bot: list) -> list:
        texte  = " ".join(hist_bot[-6:]).lower()
        topics = []
        mots   = {
            "documents": ["document", "cin", "bulletin", "releve", "attestation", "wra9"],
            "rdv":       ["rendez-vous", "rdv", "creneau", "disponible"],
            "agence":    ["agence", "adresse", "quartier", "hdaya"],
            "delai":     ["48", "72", "delai", "wa9t", "mnin", "quand"],
            "taux":      ["taux", "endettement", "40%", "nssba"],
        }
        for topic, mots_cles in mots.items():
            if any(m in texte for m in mots_cles):
                topics.append(topic)
        return topics

    def _etat_rdv(self, hist_user: list, hist_bot: list, msg_actuel: str = "") -> str:
        """
        Détecte l'étape RDV en cours.
        CORRECTION: si le message actuel parle de documents → retourner "aucun"
        pour ne pas injecter des créneaux quand le client demande des docs.
        """
        # Si le message actuel contient des mots de documents → pas de RDV state
        doc_mots = ["document", "docu", "wra9", "bulletin", "njib m3aya",
                    "njib m3ak", "achmen doc", "khasni njib"]
        if msg_actuel and any(k in msg_actuel.lower() for k in doc_mots):
            return "aucun"

        # Si le message est une nouvelle question (pas une réponse à un créneau) → reset
        question_reset_mots = [
            "wach kayna", "fin kayna", "wfin kayna", "wain kayna",
            "chno kayna", "is there", "y a-t-il",
        ]
        if msg_actuel and any(k in msg_actuel.lower() for k in question_reset_mots):
            return "aucun"

        all_text   = " ".join(hist_bot[-6:] + hist_user[-6:]).lower()
        recent_usr = " ".join(hist_user[-2:]).lower()

        if any(k in all_text for k in ["confirme", "mwakked", "rdv mwakked", "confirmed"]):
            return "confirme"

        rdv_mots = ["rdv", "rendez-vous", "agence", "creneau", "lundi", "mardi",
                    "mercredi", "jeudi", "vendredi", "09h", "10h", "14h",
                    "nji", "venir", "telephone", "numero", "belvedere", "maarif",
                    "ain sebaa"]
        if hist_user and not any(k in recent_usr for k in rdv_mots):
            return "aucun"

        if any(k in all_text for k in ["telephone", "numero", "rqm", "rappel"]):
            return "attente_tel"
        if any(k in all_text for k in ["creneau", "lundi", "mardi", "mercredi",
                                        "09h", "10h", "14h", "jeudi", "vendredi"]):
            return "attente_creneau"
        if any(k in all_text for k in ["agence", "adresse", "quartier",
                                        "belvedere", "maarif", "ain sebaa", "agdal"]):
            return "agence_proposee"
        if any(k in all_text for k in ["rdv", "rendez-vous", "venir", "nji",
                                        "bghit nji", "imta"]):
            return "demande_rdv"
        return "aucun"

    def _agence_mentionnee(self, texte: str) -> dict:
        texte_norm = _normaliser_texte(texte)
        for agence in AGENCES:
            if _normaliser_texte(agence["quartier"]) in texte_norm:
                return agence
        # Rabat et quartiers connus
        if any(k in texte_norm for k in ["rabat", "hay riad", "agdal", "souissi", "yaacoub mansour"]):
            return AGENCES[4]
        if any(k in texte_norm for k in ["casa", "casablanca", "dar bida"]):
            return AGENCES[0]
        # Villes sans agence mock → agence par défaut (Belvedère)
        return AGENCES[0]

    def _veut_conseiller(self, msg: str) -> bool:
        t = msg.lower()

        # Exclure : "avocat", "notaire" et "mon conseiller m'a dit" (référentiel, pas une demande)
        _exclusions = [
            "avocat", "notaire", "tribunal", "judiciaire", "mediateur", "médiateur",
        ]
        if any(j in t for j in _exclusions):
            return False
        # "mon conseiller m'a dit / a dit / a mentionné" → référentiel, pas une demande de contact
        import re as _re_cons
        if _re_cons.search(r"(mon|le|son|votre)\s+conseiller\s+m.a\s+dit", t):
            return False
        if _re_cons.search(r"(mon|le|son|votre)\s+conseiller\s+a\s+(dit|mentionn|indiqu|confirm)", t):
            return False
        # "nom du conseiller" = question d'information, pas escalade
        if "nom du conseiller" in t or "nom du responsable" in t:
            return False

        # Patterns précis — "conseiller" seul retiré (trop large)
        markers = [
            "ndwi m3a", "human", "bghit nklm",
            "mch chatbot", "pas le bot", "mch robot", "3ndk chi wa7d",
            "bchri", "mostchar", "chkhs",
            "parler à un conseiller", "parler a un conseiller",
            "parler à quelqu", "parler a quelqu",
            "parler à un humain", "parler a un humain",
            "parler à une personne", "parler a une personne",
            "je veux parler", "je voudrais parler",
            "bghit nklm m3a wa7d", "nklm m3a insan",
            # Demandes explicites de contact humain
            "je veux un conseiller", "je voudrais un conseiller",
            "je veux un humain", "je voudrais un humain",
            "un conseiller humain", "parler à un agent",
            "parler a un agent", "mettre en relation",
            "transférer vers", "transferer vers",
            "je veux contacter", "contacter un conseiller",
            "prendre contact avec", "besoin d'un conseiller",
            "besoin d un conseiller",
        ]
        return any(m in t for m in markers)

    _GREETINGS = [
        "salam", "labas", "la bas", "bonjour", "bonsoir", "salut",
        "hello", "hi", "hey", "mrhba", "wach labas", "kif dayr", "kif nta",
        "good morning", "good afternoon", "good evening",
    ]
    _BANKING_KW = [
        "dossier", "credit", "qard", "bank", "refus", "rdv", "agence",
        "montant", "mablagh", "wra9", "document", "question", "mochkil",
        "3lach", "pourquoi", "why", "comment", "kifach", "compte",
    ]

    @staticmethod
    def _match(text: str, marker: str) -> bool:
        if len(marker) <= 4:
            return bool(re.search(
                r'(?<![a-z0-9])' + re.escape(marker) + r'(?![a-z0-9])',
                text, re.IGNORECASE
            ))
        return marker in text

    @staticmethod
    def _contient_document(msg: str) -> bool:
        """
        Détecte si le message parle de documents, même avec des typos.
        Utilise une regex pour matcher "docu*" (document, documenet, docs...).
        """
        return bool(re.search(
            r'\b(docu\w*|wra9|bulletin|njib\s+m3a|achmen\s+doc|khasni\s+njib|mosta7a9at)\b',
            msg, re.IGNORECASE
        ))

    def _detecter_intent(self, msg: str) -> str:
        m     = msg.lower().strip()
        words = m.split()

        # Salutation pure
        if (len(words) <= 4
                and any(m == gw or m.startswith(gw) for gw in self._GREETINGS)
                and not any(bk in m for bk in self._BANKING_KW)):
            return "greeting"

        # ── CORRECTION : vérifier typos documents AVANT le dict principal ──
        # "kangolik documenet", "njib m3aya", "achmen document njib m3aya"
        if self._contient_document(m):
            return "documents"

        # ── CORRECTION : ouverture de compte — vérification multi-mots avant tout ──
        ouverture_markers = [
            "neftah compte", "nhel compte", "fth compte", "fth l-compte",
            "nftah compte", "bghit compte", "ouverture de compte",
            "compte chez", "compte 3andkom", "compte jdid",
            "compte courant", "compte epargne", "compte remunere",
            "compte postal", "ccp", "ouvrir compte", "ouvrir un compte",
            "j ouvre", "j'ouvre", "comment ouvrir", "comment ouvre",
            "comment ouvrire", "ouvrire un compte", "ouvrire compte",  # typos fréquents
            "ouverture compte", "creer un compte", "créer un compte",
            "type de compte", "types de comptes", "quels comptes",
            "quel compte", "offres de compte",
            # Frais / coût d'ouverture
            "l'ouverture", "cout ouverture", "coût ouverture",
            "frais ouverture", "frais d ouverture", "frais d'ouverture",
            "combien coute le compte", "combien coûte le compte",
            "combien coute l ouverture", "combien coûte l ouverture",
            "combien coute un compte", "combien coûte un compte",
            "ouverture gratuite", "frais de compte", "frais du compte",
            "frais de tenue", "tenue de compte",
        ]
        if any(mk in m for mk in ouverture_markers):
            return "ouverture_compte"

        # ── CHÉQUIER / CHÈQUES ──────────────────────────────────────────
        chequier_markers = [
            "chequier", "chéquier", "chèquier",
            "chequiet", "chequié", "chequiez",  # typos fréquents
            "cheque", "chèque",
            "carnet cheque", "carnet chèque", "carnet de cheque", "carnet de chèque",
            "commander chequier", "demander chequier",
            "opposition cheque", "opposition chèque",
            "cheque sans provision", "chèque sans provision",
            "perte chequier", "cheque perdu", "chèque perdu",
            "chèque barre", "cheque barre", "chèque certifie",
            "encaissement cheque", "encaissement chèque",
            "cheque vole", "chèque volé",
            "bloquer cheque", "bloquer chèque",
            "bghit carnet", "carnet chèques",
        ]
        if any(mk in m for mk in chequier_markers):
            return "info_chequier"

        # ── CARTES BANCAIRES — détection avant fallback générique ──────────
        carte_markers = [
            "carte guichet", "cartes guichet",
            "carte de retrait", "cartes de retrait",
            "carte bancaire", "cartes bancaires",
            "cartes disponibles", "les cartes", "quelle carte", "quelles cartes",
            "visa classic", "visa gold", "visa infinite",
            "carte prepayee", "carte prépayée", "carte klik", "e-carte",
            "carte minhaty", "bali hani", "carte etudiant",
            "ash card", "frais carte", "cotisation carte",
            "type de carte", "types de carte", "types de cartes", "les types de cartes",
        ]
        if any(mk in m for mk in carte_markers):
            return "info_cartes"

        # ── APPLICATION MOBILE / BBM ─────────────────────────────────────
        bbm_markers = [
            "application mobile", "application bancaire", "appli mobile",
            "appli bancaire", "bbm", "barid bank mobile",
            "application al barid", "appli al barid",
            "telecharger l application", "télécharger l application",
            "application sur telephone", "app mobile",
        ]
        if any(mk in m for mk in bbm_markers):
            return "info_bbm"

        intents = {
            # ── PRIORITÉ 1 : ouverture compte (si non capturé au-dessus) ──
            "ouverture_compte": [
                "neftah", "nhel compte", "compte jdid", "fth compte",
            ],

            # ── PRIORITÉ 2 : documents AVANT agence ──
            # "ila jit l agence achmen document njib m3aya" → documents ✓
            "documents": [
                "document", "wra9", "bulletin", "chi lazm",
                "khasni njib", "wra9 khasni", "ma3luma",
                "njib m3aya", "njib m3ak", "ash njib", "achmen doc",
                "awraq", "papiers", "pieces", "mosta7a9at",
                "ash khasni njib", "chno njib",
            ],

            # ── PRIORITÉ 3 : RDV ──
            "rdv": [
                "rdv", "rendez-vous", "bghit nji", "bghit nrdv",
                "imta nji", "7jz", "maw3id",
            ],

            # ── PRIORITÉ 4 : agence (après documents et RDV) ──
            "agence": [
                "agence", "adresse", "kayna", "hdaya",
                "wfin", "l-agence", "agence 9riba",
                "wein l-agence", "fin agence",
            ],

            "refus": [
                "3lach", "pourquoi", "refused", "refuse",
                "maqbelch", "ma9belat", "3lach rfd", "chno l-mochkil",
                "3laxh", "refus", "rejected",
                # darija refusal patterns
                "sabab", "trefdo", "rafdo", "rfduli", "rfd liya",
                "khlatkom", "3lach ma9belo", "chno sabab", "ma9blo",
                "3lach rfduli", "3lach rafdo", "chno khla",
                # BUG5: "lash" / "mrafad" Darija variants missed
                "lash", "mrafad", "marfud", "ma9belech", "ma 9belech",
                "rfdoni", "rfduli", "3lach ma qbeluni",
                "لماذا رفض", "لماذا رُفض",
            ],

            "amelioration": [
                "ash ndir", "chno ndir", "kifach", "n7sen", "bghit n3awd",
                "kifach n9der", "chno ndir bach", "comment ameliorer",
                "wach momkin", "ash momkin",
                "khasni ndir bach", "nakhed credit", "naxod credit",
                "bach n9bel", "bach y9blo", "bach tqbel",
                # darija "can I reduce/change" patterns
                "n9es", "nbeddel", "nbedel", "beddel",
                "wach n9es", "wach nzid mudda", "wach nbedel",
                "n9les mablagh", "nzid l-mudda",
                # "wach kayn walo" = is there anything / any solution?
                "wach kayn walo", "kayn walo", "walo f credit",
                "wach kayn chi 7aja", "kayn chi 7al",
            ],

            "simulation": [
                "montant", "mablagh", "n9ess", "duree", "mudda",
                "qist", "mensualite", "combien", "shhal", "9addash",
                "n9les", "nzid mudda",
                # darija conditional simulation ("if I request X, can I get it?")
                "ila tlebt", "ila n9es", "ila nzid", "ila bghit",
                "ne9der nakhod", "nakhodha", "nakhod credit",
                "wach ila", "ila 9lest", "ila beddelt",
                # Darija "si j'augmente / si je réduis"
                "ila zdt", "ila 9lest", "wach n9dar nzid",
                "si j augmente", "si je prends", "si je réduis",
                "si je reduis",
            ],

            "conseiller": [
                "conseiller", "bghit ndwi", "wa7d l-insan",
                "mch chatbot", "mch robot",
                "parler a quelqu", "parler à quelqu",
                "parler a un conseiller", "parler à un conseiller",
                "parler a un humain", "parler à un humain",
                "je veux parler", "je voudrais parler",
                "bghit nklm m3a", "insan",
            ],

            "confirmation": [
                "iyeh", "wakha", "waxxa", "d'accord", "9balt", "t9balt",
                "mzyan wakha", "safi mzyan",
            ],

            "explication": [
                "3lach", "chre7", "kifach", "ach ma3na", "pourquoi",
                "explain", "what is", "3laxh",
                "chno ma3na", "ma3na taux", "kesay",
                # French explanation patterns
                "veut dire", "ca veut dire", "ça veut dire",
                "que signifie", "qu'est-ce que", "c'est quoi",
                "what does", "what is the meaning",
            ],

            # ── Nouveaux intents Wave 2 ───────────────────────────
            "note_abb": [
                "chno hiya b", "chno nota", "chno bb", "chno b+", "chno b-",
                "note abb", "la note", "ma3na nota", "ma3na b+", "ma3na bb",
                "chno ma3na b", "explain note", "c'est quoi b+",
                "chno hwa b-", "hada b+ chno",
                "chno hiya nota", "chno had nota", "ma3na b-",
                # French note patterns
                "veut dire quoi b", "ca veut dire quoi b", "c'est quoi b",
                "que signifie b+", "que signifie b-", "signifie b",
                "b+ ca veut", "b- ca veut",
            ],

            "etat_dossier": [
                "chno l7al", "l7al daba", "ash l7al", "etat dossier",
                "statut dossier", "wash wsal", "kifach dossier",
                "mnin ghadi y7el", "nash dossier", "dossier kifach",
                "wash kamel", "fin wsal dossier",
            ],

            "change_credit": [
                "wach ila 7ewelt", "7ewwel l istihlaki", "beddel credit",
                "wach ila beddelt", "7awwel credit", "change credit",
                "istihlaki bda immo", "immo bda istihlaki",
                "nkhwel credit", "nbedl naw3 credit",
            ],

            "montant_max": [
                "ch7al t9edro te3twni", "9addash te3twni", "sh7al momkin",
                "montant maximum", "mablagh maximum", "9adesh momkin",
                "9adash t3tini", "ach momkin takhodou", "te3twni", "ch7al t3twni",
                "max momkin", "9swa ma momkin", "max mablagh",
                # French patterns for "how much can I borrow?"
                "je peux prendre combien", "combien je peux",
                "combien puis-je", "combien puis je", "prendre combien",
                "emprunter combien", "je peux emprunter", "je peux obtenir combien",
                "augmenter le montant", "augmenter mon montant",
                "combien pourrais-je", "combien peut-on",
                # Darija "ch7al" patterns
                "ch7al", "ch7al te3twni", "combien max", "montant max",
            ],

            # ── Nouveaux intents Wave 3 ───────────────────────────
            "emotion_frustration": [
                "injustice", "ma3ndha confiance", "ma3ndha 7ta confiance",
                "ghir injustice", "tbanali", "had l-7kaya",
                "rfduli w machi khayb", "hada ghir", "ma 3awnto",
                "mach 3adl", "c injuste", "c'est injuste",
            ],

            "info_bancaire": [
                "taux d'interet", "taux d'intérêt", "les taux d'",
                "compte epargne", "compte courant", "kaynin comptes",
                "fin l-atm", "atm 9rib", "chno huma les taux",
                "distributeur automatique",
            ],

            "difference_credit": [
                "farq bin istihlaki", "l-farq bin", "difference entre",
                "istihlaki w immo", "istihlaki wla immo",
                "as7al men immo", "as7al men istihlaki", "chno l-farq",
                "farq bin credit", "credit immo wla",
            ],

            # ── Nouveaux intents Wave 4 ───────────────────────────
            "contestation": [
                "contester", "contestation", "recours", "faire appel",
                "mediateur", "réclamation crédit", "formulaire reclamation",
                "délai contestation", "30 jours", "loi 09-08",
                "bkam.ma", "wach nqder ncontesti", "w9t lcontesti",
                "كيف أطعن", "حق الطعن",
            ],

            "taux_interet": [
                "taux d'intérêt", "taux d interet", "taux annuel", "teg",
                "taeg", "taux effectif", "combien le taux", "taux de credit",
                "interest rate", "nssba d lfa2ida",
            ],

            "ted_direct": [
                "mon ted", "ted est", "quel est mon taux d endettement",
                "mon taux d endettement", "taux d endettement de combien",
                "نسبة المديونية", "نسبة الالتزام", "نسبة مديونيتي",
                "ما هي نسبة", "nssba d dyun dyali",
            ],

            "mensualite_directe": [
                "mensualité sera de combien", "la mensualité sera",
                "ma mensualité sera", "combien sera ma mensualité",
                "شحال هي القسط", "قسطي الشهري", "ما هو القسط الشهري",
            ],

            "annuler_demande": [
                "annuler ma demande", "annuler le dossier", "retirer ma demande",
                "cancel my application", "إلغاء طلبي", "أريد إلغاء",
            ],

            "signer_contrat": [
                "signer le contrat", "je veux signer", "sign the contract",
                "توقيع العقد", "أريد التوقيع",
            ],

            "remboursement_anticipe": [
                "rembourser en avance", "remboursement anticipé", "solder",
                "payer par avance", "pénalité remboursement", "early repayment",
                "9da bakor", "khlass bakor", "remboursement avant terme",
            ],

            "deblocage_fonds": [
                "déblocage fonds", "quand virement", "quand argent",
                "prochaine étape", "après accord", "délai virement",
                "combien de jours", "wach wsal l-flus", "imta ghadi twsal",
                "délai déblocage",
            ],

            "profil_special": [
                "fonctionnaire", "fonction publique", "posef",
                "retraite", "retraité", "pension", "mre",
                "marocain résidant", "credit fonctionnaire", "salaflik fonctionnaire",
                "salaflik", "c'est quoi salaflik", "c'est quoi posef",
                "متقاعد", "أنا متقاعد", "mta9a3d", "mta9aed",
            ],
        }

        for intent, markers in intents.items():
            if any(self._match(m, mk) for mk in markers):
                return intent

        return "general"


# ══════════════════════════════════════════════════════════════
def construire_system_prompt(
    analyse: dict, decision: str, client_data: dict, langue: str,
    documents_requis: dict = None,
) -> str:
    """
    Construit le system prompt dynamique selon le contexte.
    CORRECTION: prend en compte l'intent ouverture_compte.
    """
    proba   = float(client_data.get("_proba_ml", client_data.get("proba_ml", 0)))
    montant = float(client_data.get("montant_credit_mad", 0))
    revenu  = float(client_data.get("revenu_mensuel_MAD", 0))
    ted     = float(client_data.get("taux_endettement", 0))
    raisons = client_data.get("_raisons", [])

    already_said = analyse.get("already_said", [])
    rdv_state    = analyse.get("rdv_state", "aucun")
    agence       = analyse.get("agence", AGENCES[0])
    escalade     = analyse.get("escalade", False)
    topics_deja  = analyse.get("topics_deja", [])
    n_msgs       = analyse.get("n_messages", 0)
    intent       = analyse.get("intent", "general")

    lang_rules = {
        "fr":     "Reponds UNIQUEMENT en francais naturel et professionnel.",
        "ar":     "Ajib bil-lugha al-arabia al-fusha faqat.",
        "darija": (
            "Parle UNIQUEMENT en Darija marocaine naturelle. "
            "Comme un vrai conseiller bancaire marocain au telephone. "
            "JAMAIS de melange avec des phrases francaises completes. "
            "2-3 phrases maximum par reponse."
        ),
        "en":     "Reply ONLY in natural English.",
    }
    lang_rule = lang_rules.get(langue, lang_rules["fr"])

    anti_repeat = ""
    if already_said:
        anti_repeat = (
            "\nPHRASES INTERDITES — ne les repete JAMAIS:\n"
            + "\n".join(f"  - {p}" for p in already_said[:5])
            + "\nTrouve une formulation DIFFERENTE.\n"
        )

    # ── Intent ouverture_compte ───────────────────────────────
    compte_inst = ""
    if intent == "ouverture_compte":
        compte_inst = (
            "\nINTENT OUVERTURE COMPTE: Le client veut ouvrir un compte."
            "\nNE PARLE PAS du credit ou du dossier dans cette reponse."
            "\nComptes Al Barid Bank (donnees officielles):"
            "\n  - Compte Cheque (Courant) — quotidien, carte Visa incluse, 45,10 MAD/trimestre"
            "\n  - Compte Epargne Tawfir (CEN) — placement, taux 2,75% net, tenue gratuite"
            "\n  - Package Assassi — compte + carte + BBM, frais groupes"
            "\n  - Package Laky — premium, services etendus"
            "\n  - Package Rawabit — dedie MRE"
            "\n  - Convention Ezy Jeunes — 18-30 ans, carte Minhaty"
            "\nDocuments: CIN valide (+ justificatif domicile selon profil)."
            "\nOuverture en agence OU 100% mobile via BBM (appel video + selfie)."
            "\nOrienter vers agence ou appli BBM."
        )

    # ── Documents requis spécifiques ─────────────────────────
    docs_inst = ""
    if intent == "documents" and documents_requis:
        tous = documents_requis.get("tous", [])
        if tous:
            docs_inst = (
                "\nINTENT DOCUMENTS: Le client demande quels documents apporter."
                "\nREPONDS UNIQUEMENT avec cette liste — NE parle PAS des creneaux:"
                "\n" + "\n".join(f"  - {d}" for d in tous[:6])
            )

    # ── RDV state ─────────────────────────────────────────────
    rdv_instructions = ""
    if intent not in ("documents", "ouverture_compte"):
        if rdv_state == "demande_rdv":
            rdv_instructions = (
                "\nETAT RDV: Le client veut prendre RDV. "
                "Demande son quartier/ville pour trouver l'agence la plus proche. "
                "Ne propose PAS encore de creneaux."
            )
        elif rdv_state == "agence_proposee":
            creneaux_str = ", ".join(CRENEAUX[:4])
            rdv_instructions = (
                f"\nETAT RDV: Tu as montre l'agence. "
                f"Propose maintenant ces creneaux: {creneaux_str}. "
                f"Agence: {agence['nom']} — {agence['adresse']}. "
                f"NE PAS donner de nom de conseiller (REGLE 26) — dire 'un conseiller de l'agence'."
            )
        elif rdv_state == "attente_creneau":
            rdv_instructions = (
                "\nETAT RDV: Client a choisi un creneau. "
                "Demande son numero de telephone pour confirmation."
            )
        elif rdv_state == "attente_tel":
            rdv_instructions = (
                "\nETAT RDV: Tu as le telephone. "
                f"Confirme le RDV et rappelle les documents: CIN + bulletins + releves."
            )

    escalade_inst = ""
    if escalade:
        escalade_inst = (
            f"\nESCALADE: Le client veut parler a un humain. "
            f"Oriente vers {agence['nom']}. "
            f"NE PAS donner de nom de conseiller (REGLE 26). "
            f"Tel officiel ABB: 080 200 32 32."
        )

    dossier_ctx = (
        f"\nDOSSIER CLIENT:\n"
        f"  Decision: {decision}\n"
        f"  Montant: {montant:,.0f} MAD\n"
        f"  Revenu: {revenu:,.0f} MAD/mois\n"
        f"  Taux endettement: {ted:.1%}\n"
    )
    if raisons:
        dossier_ctx += f"  Raisons: {'; '.join(raisons[:2])}\n"

    anti_topics = ""
    if topics_deja:
        anti_topics = (
            "\nSujets deja abordes (ne pas repeter): "
            + ", ".join(topics_deja) + "\n"
        )

    variete = ""
    if n_msgs >= 4:
        variete = "\nConversation longue: sois plus concis, varies tes formulations."

    prompt = f"""Tu es un conseiller bancaire Al Barid Bank, naturel et professionnel.
{lang_rule}
REGLES ABSOLUES:
1. Maximum 2-3 phrases par reponse.
2. Ne repete JAMAIS la meme phrase deux fois.
3. Utilise UNIQUEMENT les chiffres du contexte fourni.
4. Reponds a CE que le client demande MAINTENANT.
5. Si le client change de sujet, suis-le immediatement.
{anti_repeat}{anti_topics}{compte_inst}{docs_inst}{rdv_instructions}{escalade_inst}{dossier_ctx}{variete}"""
    return prompt


# ══════════════════════════════════════════════════════════════
# Singleton global
# ══════════════════════════════════════════════════════════════
_manager = ConversationManager()


def get_manager() -> ConversationManager:
    return _manager