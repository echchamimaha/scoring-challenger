"""
fix_db.py — Script one-shot pour nettoyer les valeurs HTML corrompues
dans shared/dossiers.json

Lancer UNE SEULE FOIS depuis la racine du projet :
    python fix_db.py
"""

import json, os, shutil

# ── Chemin vers le fichier JSON ───────────────────────────────────────
BASE  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER = os.path.join(BASE, "shared", "dossiers.json")


def nettoyer_valeur(val: str) -> str:
    if not val or "<" not in str(val):
        return val
    raw = val.lower()
    if "attente" in raw: return "EN_ATTENTE"
    if "refuse"  in raw: return "REFUSE"
    if "valide"  in raw: return "VALIDE"
    return ""


def main():
    if not os.path.exists(FICHIER):
        print(f"❌ Fichier introuvable : {FICHIER}")
        return

    # Backup avant modification
    backup = FICHIER + ".backup"
    shutil.copy2(FICHIER, backup)
    print(f"✅ Backup créé : {backup}")

    with open(FICHIER, "r", encoding="utf-8") as f:
        dossiers = json.load(f)

    modifies = 0
    for d in dossiers:
        val = d.get("decision_conseiller", "")
        val_propre = nettoyer_valeur(str(val) if val else "")
        if val_propre != val:
            print(f"  🔧 {d.get('id')} : '{val}' → '{val_propre}'")
            d["decision_conseiller"] = val_propre if val_propre else None
            modifies += 1

    with open(FICHIER, "w", encoding="utf-8") as f:
        json.dump(dossiers, f, ensure_ascii=False, indent=2)

    print(f"\n✅ {modifies} dossier(s) corrigé(s) sur {len(dossiers)} total.")
    print("Vous pouvez relancer l'app Streamlit.")


if __name__ == "__main__":
    main()