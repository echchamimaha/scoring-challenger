"""
core/detecter_langue.py
=======================
Détection robuste de la langue d'un message utilisateur.
INDÉPENDANT de la langue interface (session_state.lang).
Utilisé UNIQUEMENT par le chatbot.

Retourne : "darija" | "ar" | "en" | "fr"

Usage :
    from core.detecter_langue import detecter_langue_chat
    lang = detecter_langue_chat("3laxh derto loya refus")
    # → "darija"
"""
import re

# ══════════════════════════════════════════════════════════════════════
#  MARQUEURS DARIJA — poids fort (présence = signal clair)
# ══════════════════════════════════════════════════════════════════════
_DARIJA_FORT = [
    # Variantes de 3lach / pourquoi
    "3lach", "3laxh", "3lash", "3lah", "3lih", "3liha", "3lina", "3lihom",
    # Variantes de 3andi / j'ai
    "3andi", "3andek", "3andna", "3andu", "3andha", "3andhom",
    "ma3ndich", "ma3ndish",
    # Variantes pronoms objet
    "liya", "liyah", "loy", "loya", "lik", "liha", "lhom",
    # Verbes conjugués
    "derto", "dert", "dart", "dertini", "dertiliya",
    "bghit", "bgha", "bghina", "bghitu", "bghiha",
    "9der", "n9der", "t9der", "y9der",
    # Mots très spécifiques darija
    "wa9t", "wa9ash", "wach",
    "daba", "daba daba",
    "ghadi", "machi",
    "kayn", "kayna", "mkaynch", "mkaynach",
    "dyali", "dyalk", "dyal", "dial",
    "l7al", "lhih",
    "mzyan", "zwina", "bezzaf", "bzzaf",
    "smah", "smahli", "smahlia",
    "baraka", "baraka men",
    "kifach", "kifash", "kif kif",
    "chno", "shno", "ashn",
    "wlakin", "walakin",
    "tay", "katay",
    "rah", "rak", "rani", "raki", "raho", "raha",
    "ndir", "ndirlk",
    "hta", "hatta",
    "bash", "bach",
    "l99", "l9ina",
    "khdma", "khedma",
    "flous", "drahim",
    "mli7", "mlih",
    "b7al", "bhal",
    "kbir", "sghir",
    "koul", "kolchi",
    "mra", "rajel",
    "lblad", "lbida", "lmaghrib",
    "9riba", "9bal", "b3d", "ma9bel",
    "9al", "9rit",
    "mnin", "mn fayn",
    "imta", "fuq", "t7t",
    "ma3lum", "wakha", "waxha",
    "3aref", "3arfa", "3rfti",
    "zid", "zidi",
    "hada", "hadi", "hadak", "hadik",
    "hna", "lhna",
    "fayn", "fin",
    # mix darija/français très commun
    "chof", "shof", "chouf",
    "sir", "siri",
    "aji", "aji hna",
]

# ══════════════════════════════════════════════════════════════════════
#  MOTS ANGLAIS (stopwords + domain bancaire)
# ══════════════════════════════════════════════════════════════════════
_EN = {
    "what", "why", "how", "when", "where", "can", "you", "please",
    "help", "want", "is", "are", "was", "will", "would", "could",
    "should", "my", "your", "the", "and", "this", "that", "for",
    "with", "about", "more", "file", "refused", "approved", "rate",
    "credit", "loan", "bank", "score", "decision", "amount", "duration",
    "monthly", "income", "reduce", "increase", "apply", "application",
    "rejected", "accepted", "interest", "payment", "debt", "profile",
    "document", "required", "need", "have", "get", "do", "did", "not",
    "because", "if", "then", "also", "but", "from", "they", "their",
}

# ══════════════════════════════════════════════════════════════════════
#  MOTS FRANÇAIS (stopwords + domain bancaire)
# ══════════════════════════════════════════════════════════════════════
_FR = {
    "je", "tu", "il", "elle", "nous", "vous", "ils", "elles",
    "mon", "ma", "mes", "ton", "ta", "son", "sa", "ses",
    "de", "du", "des", "le", "la", "les", "un", "une",
    "et", "ou", "mais", "donc", "car", "alors", "si",
    "pourquoi", "comment", "quand", "que", "qui", "quoi",
    "votre", "notre", "leur", "leurs",
    "refus", "dossier", "crédit", "montant", "durée", "mensualité",
    "bonjour", "merci", "bonsoir", "salut", "svp", "stp",
    "est", "sont", "avoir", "faire", "aller", "vouloir",
    "avec", "pour", "par", "sur", "dans", "sous",
    "peut", "dois", "faut", "peux", "pouvez",
}


# ══════════════════════════════════════════════════════════════════════
#  DÉTECTION PRINCIPALE
# ══════════════════════════════════════════════════════════════════════
def detecter_langue_chat(msg: str) -> str:
    """
    Retourne la langue du message : "darija" | "ar" | "en" | "fr"
    Indépendant de st.session_state. Aucun import streamlit.

    Exemples :
        "3laxh derto loya refus o ana 3andi b+"  → "darija"
        "kifach n7sen dossier dyali"             → "darija"
        "why was my file refused"                → "en"
        "لماذا رفضتم طلبي"                       → "ar"
        "pourquoi mon dossier est refusé"        → "fr"
    """
    m     = msg.lower().strip()
    words = set(m.split())
    score = {"darija": 0, "ar": 0, "en": 0, "fr": 0}

    # ── DARIJA : "3" + n'importe quoi (signal TRÈS fort) ──────────────
    # Capture 3laxh, 3andi, 3lik, 3aref, 3lach, etc.
    three_hits = re.findall(r'\b3[a-z]+', m)
    score["darija"] += len(three_hits) * 5          # poids maximal

    # "9" + voyelle (q emphatique romanisé : 9al, 9der, 9bal...)
    nine_hits = re.findall(r'\b9[aeiou]', m)
    score["darija"] += len(nine_hits) * 3

    # marqueurs forts
    for marker in _DARIJA_FORT:
        if marker in m:
            score["darija"] += 3

    # ── ARABE classique (Unicode 0600-06FF) ───────────────────────────
    arabic = sum(1 for c in msg if '\u0600' <= c <= '\u06ff')
    ratio  = arabic / max(len(msg.replace(" ", "")), 1)
    if ratio > 0.5:
        score["ar"] += 15
    elif ratio > 0.3:
        score["ar"] += 8
    elif ratio > 0.1:
        score["ar"] += 3

    # ── ANGLAIS ───────────────────────────────────────────────────────
    score["en"] += sum(1 for w in words if w in _EN) * 2

    # ── FRANÇAIS ─────────────────────────────────────────────────────
    score["fr"] += sum(1 for w in words if w in _FR) * 2
    # bonus : caractères accentués typiquement français
    score["fr"] += sum(1 for c in m if c in "éèêëàâùûüôîï")

    # ── Décision ─────────────────────────────────────────────────────
    best  = max(score, key=score.get)
    total = sum(score.values())

    # Aucun signal → français par défaut
    if total == 0:
        return "fr"

    # Si Darija et Français quasi-égaux → favoriser Darija
    # (l'utilisateur mélange souvent darija + mots français)
    if best == "fr" and score["darija"] > 0 and score["darija"] >= score["fr"] * 0.7:
        return "darija"

    return best


# ── Utilitaires de conversion ─────────────────────────────────────────
def lang_chat_to_ui(lang_chat: str) -> str:
    """"darija" → "DRJ", "ar" → "AR", etc."""
    return {"darija": "DRJ", "ar": "AR", "en": "EN", "fr": "FR"}.get(lang_chat, "FR")


def lang_ui_to_chat(lang_ui: str) -> str:
    """"DRJ" → "darija", "AR" → "ar", etc."""
    return {"DRJ": "darija", "AR": "ar", "EN": "en", "FR": "fr"}.get(lang_ui, "fr")


# ── Test rapide ───────────────────────────────────────────────────────
if __name__ == "__main__":
    tests = [
        ("3laxh derto loya refus o ana 3andi b+",   "darija"),
        ("kifach n7sen dossier dyali",               "darija"),
        ("wach kayn chi7aja bach nbeddel",           "darija"),
        ("3andi b+ 3lash dartouli refus",            "darija"),
        ("why was my file refused",                  "en"),
        ("what can I do to improve my profile",      "en"),
        ("لماذا رفضتم طلبي للحصول على قرض",          "ar"),
        ("pourquoi mon dossier est refusé",          "fr"),
        ("je veux comprendre le score",              "fr"),
        ("if I reduce the duration can it pass",     "en"),
    ]
    print(f"{'Message':55} {'Attendu':10} {'Détecté':10} {'OK?'}")
    print("─" * 85)
    for msg, expected in tests:
        got = detecter_langue_chat(msg)
        ok  = "✓" if got == expected else "✗ ERREUR"
        print(f"{msg[:54]:55} {expected:10} {got:10} {ok}")