"""
core/ocr_handler.py
Gestion upload fichiers client + OCR sur CIN/documents
Sauvegarde dans shared/uploads/{dossier_id}/
"""

import os, json, re
from datetime import datetime
import pytesseract

_TESSERACT_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    os.path.expanduser(r"~\AppData\Local\Tesseract-OCR\tesseract.exe"),
]
for _p in _TESSERACT_PATHS:
    if os.path.exists(_p):
        pytesseract.pytesseract.tesseract_cmd = _p
        break


def _uploads_dir(dossier_id: str) -> str:
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(base, 'shared', 'uploads', dossier_id)
    os.makedirs(path, exist_ok=True)
    return path


def sauvegarder_fichier(
    dossier_id: str,
    nom_fichier: str,
    contenu_bytes: bytes,
    type_doc: str = 'autre'
) -> str:

    dossier = _uploads_dir(dossier_id)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    nom_safe = f"{timestamp}_{type_doc}_{nom_fichier}"

    chemin = os.path.join(dossier, nom_safe)

    with open(chemin, 'wb') as f:
        f.write(contenu_bytes)

    # OCR immédiat
    ocr_data = extraire_texte_ocr(chemin)

    _maj_manifest(
        dossier_id,
        nom_safe,
        type_doc,
        len(contenu_bytes),
        ocr_data.get("texte", ""),
        ocr_data.get("confiance", 0)
    )

    return chemin


def lire_fichiers_dossier(dossier_id: str) -> list:
    manifest = _lire_manifest(dossier_id)
    return manifest.get('fichiers', [])


def extraire_texte_ocr(chemin_fichier: str) -> dict:
    result = {'texte': '', 'confiance': 0.0, 'type_doc': 'inconnu'}

    if not os.path.exists(chemin_fichier):
        return result

    ext = os.path.splitext(chemin_fichier)[1].lower()

    if ext in ('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp'):
        try:
            from PIL import Image
            img = Image.open(chemin_fichier)
            img = img.convert("L")  # niveaux de gris → meilleure lecture

            texte = pytesseract.image_to_string(
                img, lang='fra+ara', config='--psm 3 --oem 3'
            )
            data = pytesseract.image_to_data(
                img, lang='fra+ara', output_type=pytesseract.Output.DICT
            )
            confidences = [int(c) for c in data['conf'] if str(c) != '-1' and int(c) > 0]
            confiance   = sum(confidences) / len(confidences) / 100 if confidences else 0

            type_doc = _detecter_type_doc(texte)
            infos    = extraire_champs_metier(texte, type_doc)

            result['texte']         = texte.strip()
            result['confiance']     = round(confiance, 2)
            result['type_doc']      = type_doc
            result['champs_metier'] = infos.get('champs', {})
            result['incoherences']  = infos.get('incoherences', [])

        except ImportError:
            result['texte'] = "(pytesseract non installé)"
        except Exception as e:
            result['texte'] = f"(Erreur OCR : {e})"

    elif ext == '.pdf':
        try:
            import PyPDF2
            with open(chemin_fichier, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                texte  = '\n'.join(page.extract_text() or '' for page in reader.pages)

            type_doc = _detecter_type_doc(texte)
            infos    = extraire_champs_metier(texte, type_doc)

            result['texte']         = texte.strip()
            result['confiance']     = 0.90 if texte.strip() else 0.0
            result['type_doc']      = type_doc
            result['champs_metier'] = infos.get('champs', {})
            result['incoherences']  = infos.get('incoherences', [])

        except Exception as e:
            result['texte'] = f"(Erreur PDF : {e})"

    return result


# ══════════════════════════════════════════════════════════════════════
#  DÉTECTION DU TYPE DE DOCUMENT — par score, pas par 1er match
# ══════════════════════════════════════════════════════════════════════
# FIX (bug complétude bloquée à 25%) :
# L'ancienne version faisait `'cin' in texte.lower()` → simple sous-chaîne,
# sans limite de mot. Si l'OCR lit mal un nom de client (ex: "Mouncif" lu
# "Mouncin" — confusion F/N fréquente en OCR), le mot contient littéralement
# "cin" et un relevé de compte se faisait classer CIN avant même de regarder
# "RELEVÉ DE COMPTE" écrit en toutes lettres dans le document.
# → On utilise désormais des regex à limites de mot (\b...\b) + un système
#   de score : chaque catégorie cumule des points selon des motifs plus ou
#   moins spécifiques, et on retient la catégorie au score le plus élevé
#   (les phrases longues et spécifiques pèsent plus que les mots courts).
_PATTERNS_TYPE_DOC = [
    ("CIN", [
        (r"carte\s+nationale\s+d'?identit[ée]", 4),
        (r"\bcni\b",        3),
        (r"\bcin\b",        2),
        (r"identit[ée]",    1),
        (r"هوية",           3),
        (r"بطاقة",          2),
    ]),
    ("Bulletin de salaire", [
        (r"bulletin\s+de\s+(paie|salaire)", 4),
        (r"net\s+imposable",                3),
        (r"net\s+[àa]\s+payer",             2),
        (r"\bsalaire\b",                    1),
        (r"\bpaie\b",                       1),
        (r"راتب",                           2),
    ]),
    ("Relevé de compte", [
        (r"relev[ée]\s+de\s+compte",  4),
        (r"extrait\s+de\s+compte",    4),
        (r"solde\s+actuel",           2),
        (r"retrait\s+gab",            2),
        (r"\bvirement\b",             1),
        (r"\bcompte\b",               1),
        (r"\bsolde\b",                1),
        (r"كشف\s+الحساب",             3),
        (r"رصيد",                     1),
    ]),
    ("Attestation de travail", [
        (r"attestation\s+de\s+travail", 4),
        (r"\battestation\b",            2),
        (r"\bemployeur\b",              1),
        (r"شهادة",                      2),
    ]),
    ("Document immobilier", [
        (r"compromis\s+de\s+vente", 3),
        (r"titre\s+foncier",        3),
        (r"عقد",                    2),
    ]),
]


def _detecter_type_doc(texte: str) -> str:
    t = texte.lower()
    scores = {}
    for type_doc, motifs in _PATTERNS_TYPE_DOC:
        score = sum(poids for regex, poids in motifs if re.search(regex, t))
        if score > 0:
            scores[type_doc] = score
    if not scores:
        return 'Document'
    return max(scores, key=scores.get)


def _lire_manifest(dossier_id: str) -> dict:
    path = os.path.join(_uploads_dir(dossier_id), 'manifest.json')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {'dossier_id': dossier_id, 'fichiers': []}


def _maj_manifest(dossier_id: str, nom_fichier: str,
                  type_doc: str, taille: int,
                  texte: str = "", confiance: float = 0):
    manifest = _lire_manifest(dossier_id)
    manifest["fichiers"].append({
        "nom":         nom_fichier,
        "type_doc":    type_doc,
        "taille":      taille,
        "texte":       texte,
        "confiance":   confiance,
        "date_upload": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    path = os.path.join(_uploads_dir(dossier_id), "manifest.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)


def extraire_champs_metier(texte: str, type_doc: str,
                            revenu_declare: float = 0) -> dict:
    champs       = {}
    incoherences = []

    if type_doc == "Bulletin de salaire":
        match = re.search(
            r'(?:salaire\s*net|net\s*à\s*payer|net\s*imposable)[^\d]*(\d[\d\s]{2,})',
            texte, re.IGNORECASE
        )
        if match:
            try:
                salaire = float(match.group(1).replace(" ", ""))
                champs["salaire_net"] = salaire
                if revenu_declare > 0:
                    diff = abs(salaire - revenu_declare) / revenu_declare
                    if diff > 0.15:
                        incoherences.append({
                            "champ":    "Salaire",
                            "declare":  f"{revenu_declare:,.0f} MAD",
                            "document": f"{salaire:,.0f} MAD",
                            "ecart":    f"{diff*100:.0f}%"
                        })
            except Exception:
                pass

        match = re.search(
            r'(?:employeur|société|entreprise|etablissement)[^\n:]*[:\s]+([A-Z][^\n]{3,40})',
            texte, re.IGNORECASE
        )
        if match:
            champs["employeur"] = match.group(1).strip()

        match = re.search(
            r'(?:période|mois|bulletin)[^\n]*(\d{2}[/\-]\d{4}|\w+\s+\d{4})',
            texte, re.IGNORECASE
        )
        if match:
            champs["date_bulletin"] = match.group(1).strip()

    elif type_doc == "CIN":
        # Numéro CIN
        match = re.search(r'\b([A-Z]{1,2}[O0-9]{5,9})\b', texte.upper())
        if match:
            cin = match.group(1)
            cin = cin[0] + cin[1:].replace("O", "0")
            champs["numero_cin"] = cin

        # Date de naissance
        match = re.search(r'\b(\d{2}[/\-.]\d{2}[/\-.]\d{4})\b', texte)
        if match:
            champs["date_naissance"] = match.group(1)

        # Nom (ligne en majuscules après CARTE NATIONALE ou seule ligne tout caps)
        lignes = [l.strip() for l in texte.splitlines() if l.strip()]
        for i, ligne in enumerate(lignes):
            # Nom : ligne entièrement en majuscules, lettres seulement, 2-30 chars
            if re.match(r'^[A-ZÀ-Ÿ\s\-]{2,30}$', ligne) and len(ligne.split()) <= 4:
                # Ignorer lignes génériques
                if not any(mot in ligne for mot in ['MAROC', 'ROYAUME', 'NATIONALE', 'IDENTITE', 'CARTE']):
                    if 'nom' not in champs:
                        champs['nom'] = ligne.strip()
                    elif 'prenom' not in champs:
                        champs['prenom'] = ligne.strip()

        # Lieu de naissance — après "à" ou "né(e) à"
        match = re.search(
            r'n[ée]e?\s+[àa]\s+([A-ZÀ-Ÿa-zà-ÿ\s\-]{3,30})',
            texte, re.IGNORECASE
        )
        if not match:
            match = re.search(
                r'\b[àa]\s+([A-ZÀÁÂÃÄÅÆÇ-Ÿ][A-ZÀ-Ÿa-zà-ÿ\s\-]{2,25})',
                texte
            )
        if match:
            lieu = match.group(1).strip()
            # Exclure si c'est une date ou un mot parasite
            if not re.search(r'\d', lieu) and len(lieu) > 2:
                champs['lieu_naissance'] = lieu

    elif type_doc == "Relevé de compte":
        match = re.search(
            r'(?:solde|balance|total)[^\d]*(\d[\d\s]{2,}(?:[.,]\d{2})?)',
            texte, re.IGNORECASE
        )
        if match:
            champs["solde"] = match.group(1).replace(" ", "")

        match = re.search(
            r'(?:banque|bank|crédit)[^\n]*([A-Z][^\n]{3,30})',
            texte, re.IGNORECASE
        )
        if match:
            champs["banque"] = match.group(1).strip()

    elif type_doc == "Attestation de travail":
        match = re.search(
            r'(?:société|entreprise|employeur)[^\n:]*[:\s]+([A-Z][^\n]{3,40})',
            texte, re.IGNORECASE
        )
        if match:
            champs["employeur"] = match.group(1).strip()

        match = re.search(
            r'(?:poste|fonction|qualité|titre)[^\n:]*[:\s]+([A-Z][^\n]{3,40})',
            texte, re.IGNORECASE
        )
        if match:
            champs["poste"] = match.group(1).strip()

    return {
        "champs":       champs,
        "incoherences": incoherences,
        "nb_champs":    len(champs),
    }