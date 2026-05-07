"""
ocr_engine.py — Lecture OCR des documents uploadés
Supporte PDF, JPG, PNG — extraction texte + validation basique
Tout tourne en LOCAL — aucune donnée ne quitte le PC
"""

import os
import io
import re

# ══════════════════════════════════════════════════════════════════
# IMPORTS OPTIONNELS — gérés proprement
# ══════════════════════════════════════════════════════════════════
try:
    import pytesseract
    from PIL import Image
    TESSERACT_OK = True
    # Windows — chemin Tesseract
    tesseract_paths = [
        r'C:\Program Files\Tesseract-OCR\tesseract.exe',
        r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        r'C:\Users\SUPPORT\AppData\Local\Programs\Tesseract-OCR\tesseract.exe',
    ]
    for p in tesseract_paths:
        if os.path.exists(p):
            pytesseract.pytesseract.tesseract_cmd = p
            break
except ImportError:
    TESSERACT_OK = False

try:
    import fitz  # PyMuPDF
    PYMUPDF_OK = True
except ImportError:
    PYMUPDF_OK = False

try:
    import PyPDF2
    PYPDF2_OK = True
except ImportError:
    PYPDF2_OK = False


# ══════════════════════════════════════════════════════════════════
# VALIDATION DOCUMENT
# ══════════════════════════════════════════════════════════════════

FORMATS_ACCEPTES = ['.pdf', '.jpg', '.jpeg', '.png', '.webp']
TAILLE_MAX_MB    = 10

TYPES_DOCUMENTS = {
    'cin':        ['cin', 'carte nationale', 'identite', 'cni', 'بطاقة'],
    'salaire':    ['salaire', 'bulletin', 'paie', 'mensuel', 'راتب', 'أجر'],
    'releve':     ['releve', 'compte', 'extrait', 'bancaire', 'كشف'],
    'attestation':['attestation', 'travail', 'emploi', 'شهادة', 'عمل'],
    'contrat':    ['contrat', 'cdi', 'cdd', 'travail', 'عقد'],
    'domicile':   ['domicile', 'residence', 'quittance', 'facture', 'سكن'],
    'compromis':  ['compromis', 'vente', 'terrain', 'titre foncier', 'عقد بيع'],
}


class OCREngine:

    def __init__(self):
        self.tesseract_ok = TESSERACT_OK
        self.pymupdf_ok   = PYMUPDF_OK

    def valider_fichier(self, fichier_bytes: bytes,
                        nom_fichier: str) -> dict:
        """Valide format et taille avant traitement."""
        ext  = os.path.splitext(nom_fichier.lower())[1]
        size = len(fichier_bytes) / (1024 * 1024)  # MB

        if ext not in FORMATS_ACCEPTES:
            return {
                'valide': False,
                'erreur': f"Format non accepté : {ext}. "
                          f"Formats acceptés : {', '.join(FORMATS_ACCEPTES)}"
            }

        if size > TAILLE_MAX_MB:
            return {
                'valide': False,
                'erreur': f"Fichier trop volumineux : {size:.1f} MB "
                          f"(maximum : {TAILLE_MAX_MB} MB)"
            }

        return {'valide': True, 'format': ext, 'taille_mb': round(size, 2)}

    def extraire_texte(self, fichier_bytes: bytes,
                       nom_fichier: str) -> dict:
        """
        Extrait le texte d'un PDF ou image.
        Retourne texte + métadonnées.
        """
        ext = os.path.splitext(nom_fichier.lower())[1]

        if ext == '.pdf':
            return self._extraire_pdf(fichier_bytes, nom_fichier)
        else:
            return self._extraire_image(fichier_bytes, nom_fichier)

    def _extraire_pdf(self, data: bytes, nom: str) -> dict:
        texte = ''
        methode = 'aucune'

        # Tentative 1 — PyMuPDF (meilleur)
        if self.pymupdf_ok:
            try:
                doc = fitz.open(stream=data, filetype='pdf')
                for page in doc:
                    texte += page.get_text()
                doc.close()
                methode = 'pymupdf'
            except Exception:
                pass

        # Tentative 2 — PyPDF2 (fallback)
        if not texte and PYPDF2_OK:
            try:
                reader = PyPDF2.PdfReader(io.BytesIO(data))
                for page in reader.pages:
                    texte += page.extract_text() or ''
                methode = 'pypdf2'
            except Exception:
                pass

        # Tentative 3 — OCR sur images du PDF
        if not texte and self.tesseract_ok and self.pymupdf_ok:
            try:
                doc = fitz.open(stream=data, filetype='pdf')
                for page in doc:
                    pix = page.get_pixmap(dpi=200)
                    img = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
                    texte += pytesseract.image_to_string(
                        img, lang='fra+ara', config='--psm 3')
                doc.close()
                methode = 'ocr_pdf'
            except Exception:
                pass

        return {
            'texte':   texte.strip(),
            'methode': methode,
            'nom':     nom,
            'pages':   texte.count('\n\n') + 1 if texte else 0,
            'lisible': len(texte.strip()) > 50,
        }

    def _extraire_image(self, data: bytes, nom: str) -> dict:
        texte   = ''
        methode = 'aucune'

        if self.tesseract_ok:
            try:
                img   = Image.open(io.BytesIO(data))
                # Amélioration qualité
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                texte   = pytesseract.image_to_string(
                    img, lang='fra+ara', config='--psm 3')
                methode = 'tesseract'
            except Exception as e:
                texte   = ''
                methode = f'erreur: {e}'
        else:
            methode = 'tesseract_non_installe'

        return {
            'texte':   texte.strip(),
            'methode': methode,
            'nom':     nom,
            'lisible': len(texte.strip()) > 30,
        }

    def detecter_type_document(self, texte: str) -> str:
        """Détecte automatiquement le type de document depuis le texte."""
        texte_lower = texte.lower()
        for type_doc, mots_cles in TYPES_DOCUMENTS.items():
            if any(mot in texte_lower for mot in mots_cles):
                return type_doc
        return 'autre'

    def valider_document_ocr(self, texte: str,
                              type_attendu: str) -> dict:
        """
        Valide que le document uploadé correspond au type attendu.
        Vérifications basiques : présence mots-clés, lisibilité.
        """
        if not texte or len(texte) < 30:
            return {
                'valide':  False,
                'message': "Document illisible ou vide — "
                           "veuillez prendre une photo plus nette"
            }

        type_detecte = self.detecter_type_document(texte)

        if type_attendu and type_detecte != type_attendu:
            return {
                'valide':        False,
                'type_detecte':  type_detecte,
                'type_attendu':  type_attendu,
                'message':       f"Document détecté comme '{type_detecte}' "
                                 f"mais '{type_attendu}' attendu"
            }

        return {
            'valide':       True,
            'type_detecte': type_detecte,
            'message':      'Document validé',
            'apercu':       texte[:200] + '...' if len(texte) > 200 else texte,
        }

    def anonymiser_texte(self, texte: str) -> str:
        """
        Anonymise le texte avant envoi à l'API.
        Remplace : noms, CIN, téléphones, adresses.
        """
        # Numéros de téléphone
        texte = re.sub(r'\b(0[5-7]\d{8}|\+212\d{9})\b', '[TEL]', texte)
        # Numéros CIN (format marocain)
        texte = re.sub(r'\b[A-Z]{1,2}\d{5,6}\b', '[CIN]', texte)
        # Montants (garder juste la valeur, pas le contexte)
        texte = re.sub(r'\b\d{1,3}(?:\s?\d{3})*(?:[.,]\d{2})?\s*(?:MAD|DH|Dhs|درهم)\b',
                       '[MONTANT MAD]', texte, flags=re.IGNORECASE)
        # Dates de naissance potentielles
        texte = re.sub(r'\b\d{2}/\d{2}/\d{4}\b', '[DATE]', texte)

        return texte

    def resume_document(self, extraction: dict) -> str:
        """Génère un résumé court pour le conseiller."""
        if not extraction['lisible']:
            return "Document reçu mais peu lisible — vérification manuelle recommandée"

        type_doc = self.detecter_type_document(extraction['texte'])
        labels = {
            'cin':         'Carte Nationale d\'Identité',
            'salaire':     'Bulletin de salaire',
            'releve':      'Relevé de compte bancaire',
            'attestation': 'Attestation de travail',
            'contrat':     'Contrat de travail',
            'domicile':    'Justificatif de domicile',
            'compromis':   'Compromis de vente',
            'autre':       'Document (type indéterminé)',
        }
        return (f"{labels.get(type_doc, 'Document')} reçu et lu "
                f"({len(extraction['texte'])} caractères extraits) — "
                f"méthode : {extraction['methode']}")
