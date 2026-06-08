"""
core/ocr_handler.py
Gestion upload fichiers client + OCR sur CIN/documents
Sauvegarde dans shared/uploads/{dossier_id}/
Visible depuis app_conseiller.py
"""

import os, json
from datetime import datetime
import os
from unittest import result
import pytesseract
 
# Chemins possibles du binaire Tesseract sur Windows
_TESSERACT_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    os.path.expanduser(r"~\AppData\Local\Tesseract-OCR\tesseract.exe"),
]
for _p in _TESSERACT_PATHS:
    if os.path.exists(_p):
        pytesseract.pytesseract.tesseract_cmd = _p
        break
 
 
# ═══════════════════════════════════════════════════════════════════
# ÉTAPE 3 — Lire la CIN en français + arabe
# ═══════════════════════════════════════════════════════════════════
# Dans la fonction qui fait l'OCR, utilise lang="fra+ara" :
#
#   texte = pytesseract.image_to_string(image, lang="fra+ara")
#
# Sans "fra+ara", Tesseract lit en anglais par défaut et rate
# les accents français et tout l'arabe de la CIN.
 
def extraire_texte_ocr(chemin_image: str) -> dict:
    """
    Version corrigée — lit FR + AR, retourne texte + confiance.
    Remplace ta fonction OCR actuelle par celle-ci.
    """
    from PIL import Image
 
    try:
        img = Image.open(chemin_image)
 
        # Conversion en niveaux de gris améliore la lecture
        img = img.convert("L")
 
        # OCR français + arabe
        texte = pytesseract.image_to_string(img, lang="fra+ara")
 
        # Données détaillées pour estimer la confiance
        data = pytesseract.image_to_data(
            img, lang="fra+ara",
            output_type=pytesseract.Output.DICT,
        )
        confs = [int(c) for c in data.get("conf", []) if str(c).isdigit() and int(c) > 0]
        confiance = round(sum(confs) / len(confs)) if confs else 0
 
        # Détection simple du type de document
        t_low = texte.lower()
        if "carte nationale" in t_low or "بطاقة" in texte or "cin" in t_low:
            type_doc = "CIN"
        elif "bulletin" in t_low or "salaire" in t_low or "paie" in t_low:
            type_doc = "Bulletin de salaire"
        elif "attestation" in t_low and "travail" in t_low:
            type_doc = "Attestation de travail"
        elif "relevé" in t_low or "releve" in t_low or "compte" in t_low:
            type_doc = "Relevé de compte"
        else:
            type_doc = "inconnu"
 
        return {
            "texte":     texte.strip(),
            "type_doc":  type_doc,
            "confiance": confiance,
            "succes":    bool(texte.strip()),
        }
 
    except pytesseract.TesseractNotFoundError:
        return {
            "texte":     "",
            "type_doc":  "inconnu",
            "confiance": 0,
            "succes":    False,
            "erreur":    "Tesseract non installé — voir ÉTAPE 1.",
        }
    except Exception as e:
        return {
            "texte":     "",
            "type_doc":  "inconnu",
            "confiance": 0,
            "succes":    False,
            "erreur":    str(e),
        }
 
 
# ═══════════════════════════════════════════════════════════════════
# ÉTAPE 4 — Vérifier que ça marche
# ═══════════════════════════════════════════════════════════════════
# Ouvre un terminal et tape :
#
#     tesseract --version
#
# Si ça affiche une version → installé ✓
# Si "commande introuvable" → redémarre le PC après l'install,
# ou ajoute C:\Program Files\Tesseract-OCR au PATH Windows.
#
# Pour vérifier les langues installées :
#
#     tesseract --list-langs
#
# Tu dois voir "fra" et "ara" dans la liste.


def _uploads_dir(dossier_id: str) -> str:
    """Retourne le chemin du dossier uploads pour un dossier client."""
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(base, 'shared', 'uploads', dossier_id)
    os.makedirs(path, exist_ok=True)
    return path


def sauvegarder_fichier(dossier_id: str, nom_fichier: str,
                        contenu_bytes: bytes, type_doc: str = 'autre') -> str:
    """
    Sauvegarde un fichier uploadé par le client.
    Retourne le chemin complet du fichier sauvegardé.
    """
    dossier = _uploads_dir(dossier_id)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    nom_safe  = f"{timestamp}_{type_doc}_{nom_fichier}"
    chemin    = os.path.join(dossier, nom_safe)

    with open(chemin, 'wb') as f:
        f.write(contenu_bytes)

    # Mettre à jour le manifest
    _maj_manifest(dossier_id, nom_safe, type_doc, len(contenu_bytes))
    return chemin


def lire_fichiers_dossier(dossier_id: str) -> list:
    """
    Retourne la liste des fichiers uploadés pour un dossier.
    Utilisé par app_conseiller.py.
    """
    manifest = _lire_manifest(dossier_id)
    return manifest.get('fichiers', [])


def extraire_texte_ocr(chemin_fichier: str) -> dict:
    """
    Extrait le texte d'une image ou PDF via OCR.
    Retourne {texte, confiance, type_doc_detecte}.
    """
    result = {'texte': '', 'confiance': 0.0, 'type_doc': 'inconnu'}

    if not os.path.exists(chemin_fichier):
        return result

    ext = os.path.splitext(chemin_fichier)[1].lower()

    # Images — OCR avec pytesseract
    if ext in ('.png', '.jpg', '.jpeg', '.bmp', '.tiff'):
        try:
            import pytesseract
            from PIL import Image

            img  = Image.open(chemin_fichier)
            # OCR multilingue arabe + français
            texte = pytesseract.image_to_string(
                img, lang='ara+fra',
                config='--psm 3 --oem 3'
            )
            data  = pytesseract.image_to_data(
                img, output_type=pytesseract.Output.DICT
            )
            confidences = [int(c) for c in data['conf'] if c != '-1']
            confiance   = sum(confidences) / len(confidences) / 100 if confidences else 0

            
            result['texte']     = texte.strip()
            result['confiance'] = round(confiance, 2)
            result['type_doc']  = _detecter_type_doc(texte)

            infos_metier = extraire_champs_metier(
                texte=texte,
                type_doc=result['type_doc']
        )

            result['champs_metier'] = infos_metier.get('champs', {})
            result['incoherences']  = infos_metier.get('incoherences', [])
       
        except ImportError:
            result['texte'] = "(pytesseract non installé — pip install pytesseract pillow)"
        except Exception as e:
            result['texte'] = f"(Erreur OCR : {e})"

    # PDF
    elif ext == '.pdf':
        try:
            import PyPDF2
            with open(chemin_fichier, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                texte  = '\n'.join(
                    page.extract_text() or ''
                    for page in reader.pages
                )
                  
            result['texte']     = texte.strip()
            result['confiance'] = 0.90 if texte.strip() else 0.0
            result['type_doc']  = _detecter_type_doc(texte)

            infos_metier = extraire_champs_metier(
                texte=texte,
                type_doc=result['type_doc']
            )

            result['champs_metier'] = infos_metier.get('champs', {})
            result['incoherences']  = infos_metier.get('incoherences', [])
        except Exception as e:
            result['texte'] = f"(Erreur PDF : {e})"

    return result


def _detecter_type_doc(texte: str) -> str:
    """Détecte le type de document à partir du texte OCR."""
    t = texte.lower()
    if any(k in t for k in ['carte nationale', 'cin', 'identité', 'هوية', 'بطاقة']):
        return 'CIN'
    if any(k in t for k in ['bulletin', 'salaire', 'net imposable', 'paie', 'راتب']):
        return 'Bulletin de salaire'
    if any(k in t for k in ['relevé', 'compte', 'solde', 'كشف الحساب', 'رصيد']):
        return 'Relevé de compte'
    if any(k in t for k in ['attestation', 'travail', 'employeur', 'شهادة']):
        return 'Attestation de travail'
    if any(k in t for k in ['compromis', 'vente', 'titre foncier', 'عقد']):
        return 'Document immobilier'
    return 'Document'


def _lire_manifest(dossier_id: str) -> dict:
    path = os.path.join(_uploads_dir(dossier_id), 'manifest.json')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {'dossier_id': dossier_id, 'fichiers': []}


def _maj_manifest(dossier_id: str, nom_fichier: str,
                  type_doc: str, taille: int):
    manifest = _lire_manifest(dossier_id)
    manifest['fichiers'].append({
        'nom':        nom_fichier,
        'type_doc':   type_doc,
        'taille':     taille,
        'date_upload': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    })
    path = os.path.join(_uploads_dir(dossier_id), 'manifest.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

def extraire_champs_metier(texte: str, type_doc: str, revenu_declare: float = 0) -> dict:
    """
    Extrait les champs métier selon le type de document.
    Compare avec les données déclarées si disponibles.
    """
    import re
    champs = {}
    incoherences = []

    if type_doc == "Bulletin de salaire":
        # Salaire net
        match = re.search(
            r'(?:salaire\s*net|net\s*à\s*payer|net\s*imposable)[^\d]*(\d[\d\s]{2,})',
            texte, re.IGNORECASE
        )
        if match:
            salaire_str = match.group(1).replace(" ", "")
            try:
                salaire = float(salaire_str)
                champs["salaire_net"] = salaire
                # Détection incohérence
                if revenu_declare > 0:
                    diff = abs(salaire - revenu_declare) / revenu_declare
                    if diff > 0.15:  # 15% de tolérance
                        incoherences.append({
                            "champ": "Salaire",
                            "declare": f"{revenu_declare:,.0f} MAD",
                            "document": f"{salaire:,.0f} MAD",
                            "ecart": f"{diff*100:.0f}%"
                        })
            except Exception:
                pass

        # Employeur
        match = re.search(
            r'(?:employeur|société|entreprise|etablissement)[^\n:]*[:\s]+([A-Z][^\n]{3,40})',
            texte, re.IGNORECASE
        )
        if match:
            champs["employeur"] = match.group(1).strip()

        # Date bulletin
        match = re.search(
            r'(?:période|mois|bulletin)[^\n]*(\d{2}[/\-]\d{4}|\w+\s+\d{4})',
            texte, re.IGNORECASE
        )
        if match:
            champs["date_bulletin"] = match.group(1).strip()




    elif type_doc == "CIN":
        # Numéro CIN marocain
        match = re.search(
            r'\b([A-Z]{1,2}[O0-9]{5,9})\b',
            texte.upper()
        )

        if match:
            cin = match.group(1)

            # Correction OCR : O → 0
            if len(cin) > 1:
                cin = cin[0] + cin[1:].replace("O", "0")

            champs["numero_cin"] = cin

        # Date naissance
        match = re.search(
            r'\b(\d{2}[/\-.]\d{2}[/\-.]\d{4})\b',
            texte
        )

        if match:
            champs["date_naissance"] = match.group(1)



    elif type_doc == "Relevé de compte":
        # Solde
        match = re.search(
            r'(?:solde|balance|total)[^\d]*(\d[\d\s]{2,}(?:[.,]\d{2})?)',
            texte, re.IGNORECASE
        )
        if match:
            champs["solde"] = match.group(1).replace(" ", "")

        # Banque
        match = re.search(
            r'(?:banque|bank|crédit)[^\n]*([A-Z][^\n]{3,30})',
            texte, re.IGNORECASE
        )
        if match:
            champs["banque"] = match.group(1).strip()

    elif type_doc == "Attestation de travail":
        # Employeur
        match = re.search(
            r'(?:société|entreprise|employeur)[^\n:]*[:\s]+([A-Z][^\n]{3,40})',
            texte, re.IGNORECASE
        )
        if match:
            champs["employeur"] = match.group(1).strip()

        # Poste
        match = re.search(
            r'(?:poste|fonction|qualité|titre)[^\n:]*[:\s]+([A-Z][^\n]{3,40})',
            texte, re.IGNORECASE
        )
        if match:
            champs["poste"] = match.group(1).strip()

    return {
        "champs":        champs,
        "incoherences":  incoherences,
        "nb_champs":     len(champs),
    }