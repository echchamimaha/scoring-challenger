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
# Chaque agence a : nom, ville (clé de lookup), quartier, adresse, tel, horaires
AGENCES = [
    # ── Casablanca ──────────────────────────────────────────
    {
        "nom":      "Agence Belvedère",
        "ville":    "casablanca",
        "quartier": "belvedere",
        "adresse":  "47 Boulevard Brahim Roudani, Casablanca",
        "tel":      "0522-48-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30 / Sam 09h–12h",
    },
    {
        "nom":      "Agence Maârif",
        "ville":    "casablanca",
        "quartier": "maarif",
        "adresse":  "12 Rue Mustapha El Maâni, Casablanca",
        "tel":      "0522-23-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30 / Sam 09h–12h",
    },
    {
        "nom":      "Agence Ain Sebaâ",
        "ville":    "casablanca",
        "quartier": "ain sebaa",
        "adresse":  "123 Boulevard Zerktouni, Ain Sebaâ, Casablanca",
        "tel":      "0522-35-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    {
        "nom":      "Agence Hay Hassani",
        "ville":    "casablanca",
        "quartier": "hay hassani",
        "adresse":  "88 Avenue Lalla Yacout, Hay Hassani, Casablanca",
        "tel":      "0522-41-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Rabat / Salé ────────────────────────────────────────
    {
        "nom":      "Agence Agdal",
        "ville":    "rabat",
        "quartier": "agdal",
        "adresse":  "5 Avenue Fal Ould Oumeir, Agdal, Rabat",
        "tel":      "0537-67-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30 / Sam 09h–12h",
    },
    {
        "nom":      "Agence Hay Riad",
        "ville":    "rabat",
        "quartier": "hay riad",
        "adresse":  "Avenue Annakhil, Hay Riad, Rabat",
        "tel":      "0537-71-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    {
        "nom":      "Agence Salé Centre",
        "ville":    "sale",
        "quartier": "sale centre",
        "adresse":  "Boulevard Mohammed V, Salé",
        "tel":      "0537-85-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Marrakech ───────────────────────────────────────────
    {
        "nom":      "Agence Guéliz",
        "ville":    "marrakech",
        "quartier": "gueliz",
        "adresse":  "Avenue Mohammed V, Guéliz, Marrakech",
        "tel":      "0524-43-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30 / Sam 09h–12h",
    },
    {
        "nom":      "Agence Médina Marrakech",
        "ville":    "marrakech",
        "quartier": "medina marrakech",
        "adresse":  "Rue Bab Doukkala, Médina, Marrakech",
        "tel":      "0524-38-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Tanger ──────────────────────────────────────────────
    {
        "nom":      "Agence Tanger Centre",
        "ville":    "tanger",
        "quartier": "tanger centre",
        "adresse":  "Boulevard Mohammed V, Tanger",
        "tel":      "0539-33-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30 / Sam 09h–12h",
    },
    {
        "nom":      "Agence Tanger Malabata",
        "ville":    "tanger",
        "quartier": "malabata",
        "adresse":  "Résidence Malabata, Tanger",
        "tel":      "0539-37-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Fès ─────────────────────────────────────────────────
    {
        "nom":      "Agence Fès Ville Nouvelle",
        "ville":    "fes",
        "quartier": "ville nouvelle fes",
        "adresse":  "Avenue Hassan II, Fès",
        "tel":      "0535-62-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30 / Sam 09h–12h",
    },
    {
        "nom":      "Agence Fès Atlas",
        "ville":    "fes",
        "quartier": "atlas fes",
        "adresse":  "Boulevard Atlas, Fès",
        "tel":      "0535-64-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Agadir ──────────────────────────────────────────────
    {
        "nom":      "Agence Agadir Talborjt",
        "ville":    "agadir",
        "quartier": "talborjt",
        "adresse":  "Avenue du Prince Héritier, Talborjt, Agadir",
        "tel":      "0528-82-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30 / Sam 09h–12h",
    },
    {
        "nom":      "Agence Agadir Centre",
        "ville":    "agadir",
        "quartier": "agadir centre",
        "adresse":  "Avenue Hassan II, Agadir",
        "tel":      "0528-84-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Meknès ──────────────────────────────────────────────
    {
        "nom":      "Agence Meknès Hamria",
        "ville":    "meknes",
        "quartier": "hamria",
        "adresse":  "Avenue des FAR, Hamria, Meknès",
        "tel":      "0535-52-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30 / Sam 09h–12h",
    },
    # ── Oujda ───────────────────────────────────────────────
    {
        "nom":      "Agence Oujda Centre",
        "ville":    "oujda",
        "quartier": "oujda centre",
        "adresse":  "Boulevard Mohammed V, Oujda",
        "tel":      "0536-68-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30 / Sam 09h–12h",
    },
    # ── Tétouan ─────────────────────────────────────────────
    {
        "nom":      "Agence Tétouan Centre",
        "ville":    "tetouan",
        "quartier": "tetouan centre",
        "adresse":  "Avenue Mohammed V, Tétouan",
        "tel":      "0539-96-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Kénitra ─────────────────────────────────────────────
    {
        "nom":      "Agence Kénitra Centre",
        "ville":    "kenitra",
        "quartier": "kenitra centre",
        "adresse":  "Avenue Mohammed V, Kénitra",
        "tel":      "0537-37-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── El Jadida ───────────────────────────────────────────
    {
        "nom":      "Agence El Jadida",
        "ville":    "el jadida",
        "quartier": "el jadida centre",
        "adresse":  "Boulevard Mohammed V, El Jadida",
        "tel":      "0523-34-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Safi ────────────────────────────────────────────────
    {
        "nom":      "Agence Safi Centre",
        "ville":    "safi",
        "quartier": "safi centre",
        "adresse":  "Avenue de la République, Safi",
        "tel":      "0524-62-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Béni Mellal ─────────────────────────────────────────
    {
        "nom":      "Agence Béni Mellal",
        "ville":    "beni mellal",
        "quartier": "beni mellal centre",
        "adresse":  "Avenue Hassan II, Béni Mellal",
        "tel":      "0523-48-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Laâyoune ────────────────────────────────────────────
    {
        "nom":      "Agence Laâyoune",
        "ville":    "laayoune",
        "quartier": "laayoune centre",
        "adresse":  "Avenue de la Marine, Laâyoune",
        "tel":      "0528-99-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Nador ───────────────────────────────────────────────
    {
        "nom":      "Agence Nador Centre",
        "ville":    "nador",
        "quartier": "nador centre",
        "adresse":  "Avenue Youssef Ibn Tachfine, Nador",
        "tel":      "0536-60-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Tantan ──────────────────────────────────────────────
    {
        "nom":      "Agence Tantan",
        "ville":    "tantan",
        "quartier": "tantan centre",
        "adresse":  "Avenue Mohammed V, Tantan",
        "tel":      "0528-87-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Mohammedia ──────────────────────────────────────────
    {
        "nom":      "Agence Mohammedia",
        "ville":    "mohammedia",
        "quartier": "mohammedia centre",
        "adresse":  "Boulevard Moulay Youssef, Mohammedia",
        "tel":      "0523-32-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Settat ──────────────────────────────────────────────
    {
        "nom":      "Agence Settat",
        "ville":    "settat",
        "quartier": "settat centre",
        "adresse":  "Avenue Hassan II, Settat",
        "tel":      "0523-40-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Taza ────────────────────────────────────────────────
    {
        "nom":      "Agence Taza",
        "ville":    "taza",
        "quartier": "taza centre",
        "adresse":  "Avenue Mohammed V, Taza",
        "tel":      "0535-67-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Khouribga ───────────────────────────────────────────
    {
        "nom":      "Agence Khouribga",
        "ville":    "khouribga",
        "quartier": "khouribga centre",
        "adresse":  "Avenue Hassan II, Khouribga",
        "tel":      "0523-49-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Dakhla ──────────────────────────────────────────────
    {
        "nom":      "Agence Dakhla",
        "ville":    "dakhla",
        "quartier": "dakhla centre",
        "adresse":  "Avenue de la Marine, Dakhla",
        "tel":      "0528-98-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Errachidia ──────────────────────────────────────────
    {
        "nom":      "Agence Errachidia",
        "ville":    "errachidia",
        "quartier": "errachidia centre",
        "adresse":  "Avenue Mohammed V, Errachidia",
        "tel":      "0535-57-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Ouarzazate ──────────────────────────────────────────
    {
        "nom":      "Agence Ouarzazate",
        "ville":    "ouarzazate",
        "quartier": "ouarzazate centre",
        "adresse":  "Avenue Mohammed V, Ouarzazate",
        "tel":      "0524-88-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
    # ── Ifrane / Azrou ──────────────────────────────────────
    {
        "nom":      "Agence Ifrane",
        "ville":    "ifrane",
        "quartier": "ifrane centre",
        "adresse":  "Avenue Mohammed V, Ifrane",
        "tel":      "0535-56-XX-XX",
        "horaires": "Lun–Ven 08h30–16h30",
    },
]

# Toutes les villes couvertes + alias → clé normalisée
_VILLE_ALIASES: dict[str, str] = {
    # Casablanca
    "casablanca": "casablanca", "casa": "casablanca", "dar bida": "casablanca",
    "bida": "casablanca", "anfa": "casablanca", "sidi bernoussi": "casablanca",
    # Rabat
    "rabat": "rabat", "souissi": "rabat", "yaacoub mansour": "rabat",
    "ocean": "rabat", "hassan": "rabat",
    # Salé
    "sale": "sale", "sale tabriquet": "sale", "hay salam sale": "sale",
    # Marrakech
    "marrakech": "marrakech", "marrakesh": "marrakech", "hivernage": "marrakech",
    "gueliz": "marrakech", "menara": "marrakech", "targa": "marrakech",
    # Tanger
    "tanger": "tanger", "tangier": "tanger", "tanja": "tanger",
    "malabata": "tanger", "bni makada": "tanger", "iberia": "tanger",
    # Fès
    "fes": "fes", "fez": "fes", "fas": "fes", "fès": "fes",
    "sais": "fes", "narjiss fes": "fes",
    # Agadir
    "agadir": "agadir", "inzegane": "agadir", "ait melloul": "agadir",
    "talborjt": "agadir", "founty": "agadir",
    # Meknès
    "meknes": "meknes", "meknès": "meknes", "miknes": "meknes",
    "hamria": "meknes", "ismailia": "meknes",
    # Oujda
    "oujda": "oujda", "nador oujda": "oujda",
    # Tétouan
    "tetouan": "tetouan", "tetuan": "tetouan", "tétouan": "tetouan",
    "m diq": "tetouan", "martil": "tetouan",
    # Kénitra
    "kenitra": "kenitra", "kénitra": "kenitra",
    # El Jadida
    "el jadida": "el jadida", "eljadida": "el jadida", "mazagan": "el jadida",
    # Safi
    "safi": "safi", "asfi": "safi",
    # Béni Mellal
    "beni mellal": "beni mellal", "benimelal": "beni mellal",
    "beni melal": "beni mellal", "bm": "beni mellal",
    # Laâyoune
    "laayoune": "laayoune", "laayoune": "laayoune", "el aaiun": "laayoune",
    # Nador
    "nador": "nador",
    # Tantan
    "tantan": "tantan",
    # Mohammedia
    "mohammedia": "mohammedia",
    # Settat
    "settat": "settat",
    # Taza
    "taza": "taza",
    # Khouribga
    "khouribga": "khouribga", "khouribga": "khouribga",
    # Dakhla
    "dakhla": "dakhla",
    # Errachidia
    "errachidia": "errachidia", "rissani": "errachidia",
    # Ouarzazate
    "ouarzazate": "ouarzazate", "warzazat": "ouarzazate",
    # Ifrane
    "ifrane": "ifrane", "azrou": "ifrane",
}

# Fallback si ville inconnue → centre de contact
_AGENCE_FALLBACK = {
    "nom":      "Centre de Contact Al Barid Bank",
    "ville":    "",
    "quartier": "",
    "adresse":  "Disponible sur tout le territoire national",
    "tel":      "080 200 32 32",
    "horaires": "Lun–Ven 08h–20h / Sam 08h–13h",
}
# ══════════════════════════════════════════════════════════════
# TRADUCTION DYNAMIQUE — jours, horaires, adresses
# Les données AGENCES sont stockées en français uniquement.
# Ces fonctions traduisent à la volée selon la langue de réponse.
# ══════════════════════════════════════════════════════════════

_JOURS_COMPLETS_AR = {
    "Lundi": "الاثنين", "Mardi": "الثلاثاء", "Mercredi": "الأربعاء",
    "Jeudi": "الخميس", "Vendredi": "الجمعة", "Samedi": "السبت", "Dimanche": "الأحد",
}
_JOURS_ABREV_AR = {
    "Lun": "الاثنين", "Mar": "الثلاثاء", "Mer": "الأربعاء",
    "Jeu": "الخميس", "Ven": "الجمعة", "Sam": "السبت", "Dim": "الأحد",
}
_ADRESSE_MOTS_AR = {
    "Boulevard": "شارع",
    "Avenue":    "شارع",
    "Rue":       "زنقة",
    "Résidence": "إقامة",
    "Disponible sur tout le territoire national": "متوفر في جميع أنحاء التراب الوطني",
}
_AGENCE_NOM_MOTS_AR = {
    "Centre de Contact": "مركز الاتصال",
    "Agence": "وكالة",
}
_CRENEAU_LABELS = {
    "matin":       {"fr": "matin (08h30–12h)",       "ar": "الصباح (08:30–12:00)",       "en": "morning (08:30–12:00)"},
    "apres_midi":  {"fr": "après-midi (14h–16h30)",  "ar": "بعد الظهر (14:00–16:30)",     "en": "afternoon (14:00–16:30)"},
}


def traduire_horaires(horaires: str, langue: str) -> str:
    """Traduit 'Lun–Ven 08h30–16h30 / Sam 09h–12h' selon la langue."""
    if langue != "ar" or not horaires:
        return horaires
    out = horaires
    for fr, ar in _JOURS_ABREV_AR.items():
        out = re.sub(rf'\b{fr}\b', ar, out)
    out = re.sub(r'(\d{1,2})h(\d{2})?', lambda m: f"{m.group(1)}:{m.group(2) or '00'}", out)
    return out


def traduire_adresse(adresse: str, langue: str) -> str:
    """Traduit les mots structurels d'une adresse (types de voie, mentions génériques)."""
    if langue != "ar" or not adresse:
        return adresse
    out = adresse
    for fr, ar in _ADRESSE_MOTS_AR.items():
        out = out.replace(fr, ar)
    return out


def traduire_nom_agence(nom: str, langue: str) -> str:
    """Traduit les mots génériques du nom d'agence (garde les noms propres de quartier tels quels)."""
    if langue != "ar" or not nom:
        return nom
    out = nom
    for fr, ar in _AGENCE_NOM_MOTS_AR.items():
        out = out.replace(fr, ar)
    return out


def traduire_jour_complet(jour: str, langue: str) -> str:
    """Traduit 'Lundi', 'Mardi'... vers l'arabe."""
    if langue == "ar":
        return _JOURS_COMPLETS_AR.get(jour, jour)
    return jour


def libelle_creneau(cle: str, langue: str) -> str:
    """cle = 'matin' ou 'apres_midi' → libellé localisé."""
    d = _CRENEAU_LABELS.get(cle, _CRENEAU_LABELS["matin"])
    return d.get(langue, d["fr"])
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
            "documents": ["document","chno njib m3aya " , "cin", "bulletin", "lwata2i9" ,"l awra9","releve", "attestation", "wra9" , "lewra9"],
            "rdv": [
               "rdv", "rendez-vous", "bghit nji", "bghit rdv","bghit rdv m3akom ",
                "imta nji", "nji", "maw3id","imta ne9der nji l agence","fo9ach nji l agence",
                 "puis-je venir", "quand je peux venir", "je peux venir","bghit nji nsigni l contrat ",
                  "quand venir", "je voudrais venir", "je veux venir","je veux  un rdv",
               "quand puis-je ", "j'aimerais venir", "j aimerais venir", "m3ach ne9dar nji ",
                ],
            "agence":    ["agence", "adresse", "quartier", "hdaya" , "lbanka "],
            "delai":     ["48", "72", "delai", "wa9t", "mnin", "quand", "fo9ach " , "imta"],
            "taux":      ["taux", "endettement", "40%", "nisba"],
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
            "chno kayna", "is there", "y a-t-il","comment",
        ]
        if msg_actuel and any(k in msg_actuel.lower() for k in question_reset_mots):
            return "aucun"

        all_text   = " ".join(hist_bot[-6:] + hist_user[-6:]).lower()
        recent_usr = " ".join(hist_user[-2:]).lower()

        if any(k in all_text for k in ["confirme", "m2akad", "rdv m2akad", "confirmed"]):
            return "confirme"

        rdv_mots = ["rdv", "rendez-vous", "agence", "creneau", "lundi", "mardi",
                    "mercredi", "jeudi", "vendredi", "09h", "10h", "14h",
                    "nji", "venir", "telephone", "numero", "rqm", "rappel", "imta", "bghit nji", "bghit rdv", "bghit nji nsigni l contrat",
                    "puis-je venir", "quand je peux venir", "je peux venir",]
        # Ajouter toutes les villes/quartiers connus comme marqueurs RDV
        rdv_mots += list(_VILLE_ALIASES.keys())
        rdv_mots += [_normaliser_texte(a["quartier"]) for a in AGENCES if a["quartier"]]
        if hist_user and not any(k in recent_usr for k in rdv_mots):
            return "aucun"

        if any(k in all_text for k in ["telephone", "numero", "rqm", "rappel"]):
            return "attente_tel"
        if any(k in all_text for k in ["creneau", "lundi", "mardi", "mercredi",
                                        "09h", "10h", "14h", "jeudi", "vendredi"]):
            return "attente_creneau"
        # Agence proposée si une ville/quartier ou "agence" mentionnée
        agence_mots = ["agence", "adresse", "quartier"]
        agence_mots += list(_VILLE_ALIASES.keys())
        agence_mots += [_normaliser_texte(a["quartier"]) for a in AGENCES if a["quartier"]]
        if any(k in all_text for k in agence_mots):
            return "agence_proposee"
        if any(k in all_text for k in ["rdv", "rendez-vous", "venir", "nji",
                                        "bghit nji", "imta"]):
            return "demande_rdv"
        return "aucun"

    def _agence_mentionnee(self, texte: str) -> dict:
        texte_norm = _normaliser_texte(texte)

        # 1. Match exact sur le quartier (priorité maximale — "belvedere", "gueliz", etc.)
        for agence in AGENCES:
            q = _normaliser_texte(agence["quartier"])
            if q and q in texte_norm:
                return agence

        # 2. Match sur les alias de ville → agence triée par ville puis quartier
        #    (alphabétique, pas l'ordre d'apparition dans la liste AGENCES —
        #     sinon la 1re agence Casablanca de la liste sort toujours en premier)
        for alias, ville_cle in _VILLE_ALIASES.items():
            alias_norm = _normaliser_texte(alias)
            if alias_norm in texte_norm:
                agences_ville = [
                    agence for agence in AGENCES
                    if _normaliser_texte(agence["ville"]) == ville_cle
                ]
                if agences_ville:
                    agences_ville.sort(key=lambda a: _normaliser_texte(a["quartier"]))
                    return agences_ville[0]

        # 3. Ville inconnue → centre de contact (pas une fausse agence Casablanca)
        return _AGENCE_FALLBACK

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
                # FIX 3 : "Je suis à Tanger, quand puis-je venir ?" ne déclenchait pas le flow
                "puis-je venir", "puis je venir", "je peux venir",
                "quand venir", "je voudrais venir", "je veux venir",
                "quand puis", "j'aimerais venir", "j aimerais venir",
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