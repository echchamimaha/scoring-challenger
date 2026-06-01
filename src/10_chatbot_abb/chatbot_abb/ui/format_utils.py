# ui/format_utils.py
# Utilitaires de formatage partagés — NE PAS modifier les calculs métier

def format_anciennete(years) -> str:
    """
    Convertit une ancienneté en années décimales en texte humain bancaire.

    Exemples :
        0.25  →  "3 mois"
        0.5   →  "6 mois"
        0.75  →  "9 mois"
        1.0   →  "1 an"
        1.5   →  "1 an et 6 mois"
        2.0   →  "2 ans"
        2.25  →  "2 ans et 3 mois"
    """
    if years is None:
        return "—"
    try:
        years = float(years)
    except (ValueError, TypeError):
        return str(years)  # fallback : retourne la valeur telle quelle

    if years < 0:
        return "—"

    total_mois = round(years * 12)   # arrondi propre, élimine les flottants
    ans  = total_mois // 12
    mois = total_mois % 12

    if ans == 0 and mois == 0:
        return "0 mois"
    if ans == 0:
        return f"{mois} mois"
    if mois == 0:
        return f"{ans} an" if ans == 1 else f"{ans} ans"

    label_an = "an" if ans == 1 else "ans"
    return f"{ans} {label_an} et {mois} mois"