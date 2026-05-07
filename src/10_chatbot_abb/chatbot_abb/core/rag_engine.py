"""
rag_engine.py — Moteur RAG Local (ChromaDB + Embeddings)
Indexe les documents réglementaires ABB/BAM en local.
Zéro données client envoyées — uniquement les questions.
"""

import os
import json

# ══════════════════════════════════════════════════════════════════
# IMPORTS OPTIONNELS
# ══════════════════════════════════════════════════════════════════
try:
    import chromadb
    from chromadb.utils import embedding_functions
    CHROMA_OK = True
except ImportError:
    CHROMA_OK = False

try:
    from sentence_transformers import SentenceTransformer
    ST_OK = True
except ImportError:
    ST_OK = False


# ══════════════════════════════════════════════════════════════════
# BASE DE CONNAISSANCES — intégrée (fallback si pas de docs)
# ══════════════════════════════════════════════════════════════════

BASE_CONNAISSANCE = {
    'regles_bam': """
Règles BAM (Bank Al-Maghrib) — Crédit particuliers :
- Taux d'endettement maximum : 40% du revenu net mensuel
- Reste à vivre minimum : 1 500 MAD par mois
- Âge maximum fin de crédit immobilier : 60 ans
- Ancienneté emploi minimum : 1 an
- Documents obligatoires : CIN, justificatif domicile, bulletins salaire (3 mois), relevés compte (3 mois)
- Délai de réponse réglementaire : 30 jours maximum
- Droit de rétractation : 7 jours après accord
""",
    'produits_immo': """
Crédit Immobilier Al Barid Bank — BARID SAKANE :
- Montant : de 100 000 à 2 000 000 MAD
- Durée : de 60 à 300 mois (5 à 25 ans)
- Taux : fixe ou variable selon dossier
- Population cible : fonctionnaires, salariés, retraités
- Garantie : hypothèque sur le bien financé
- Assurance décès-invalidité obligatoire
- Financement possible jusqu'à 100% du prix du bien
- Documents : CIN, titre foncier ou compromis, bulletins salaire, attestation travail
""",
    'produits_conso': """
Crédit Consommation Al Barid Bank :
- Montant : de 5 000 à 500 000 MAD
- Durée : de 6 à 84 mois
- Taux : selon barème en vigueur
- Population cible : tous segments
- Garantie : domiciliation salaire
- Assurance optionnelle
- Documents : CIN, bulletins salaire, attestation travail, relevés compte
""",
    'processus_dossier': """
Processus de traitement dossier crédit ABB :
1. Dépôt dossier complet en agence ou en ligne
2. Vérification éligibilité (règles BAM + critères ABB)
3. Scoring ML + Notation ABB officielle
4. Décision : Accord / Alerte / Refus
5. Accord : signature contrat en agence sous 30 jours
6. Alerte : vérification complémentaire par conseiller (48-72h)
7. Refus : notification écrite avec motifs + délai 30 jours pour recours
""",
    'documents_accord': """
Documents à apporter en agence lors de la signature (Accord) :
CRÉDIT IMMOBILIER :
- CIN original + copie
- Compromis de vente signé ou titre foncier
- 3 derniers bulletins de salaire originaux
- Attestation de travail en cours de validité
- Relevés de compte des 3 derniers mois
- Justificatif de domicile (- 3 mois)
- Assurance vie (à souscrire si non existante)

CRÉDIT CONSOMMATION :
- CIN original + copie
- 3 derniers bulletins de salaire originaux
- Attestation de travail en cours de validité
- Relevés de compte des 3 derniers mois
- Justificatif de domicile (- 3 mois)
""",
    'recours_refus': """
En cas de refus de crédit — vos droits et options :
- Droit à une explication motivée du refus (dans les 30 jours)
- Possibilité de recours auprès du service client ABB
- Médiateur bancaire ABB disponible gratuitement
- Possibilité de redéposer un dossier corrigé après 3 mois
- Options d'amélioration du dossier :
  * Réduire le montant demandé
  * Allonger ou réduire la durée
  * Apporter une caution ou garantie supplémentaire
  * Attendre stabilisation emploi (si ancienneté insuffisante)
  * Réduire les crédits en cours
""",
    'agences_maroc': """
Agences Al Barid Bank principales :
- Casablanca Centre : Bd Mohammed V — 05 22 XX XX XX
- Rabat Agdal : Av. Fal Ould Oumeir — 05 37 XX XX XX
- Marrakech Guéliz : Av. Mohammed VI — 05 24 XX XX XX
- Fès Centre : Bd Mohammed V — 05 35 XX XX XX
- Tanger Centre : Av. Mohammed VI — 05 39 XX XX XX
- Agadir : Av. Hassan II — 05 28 XX XX XX
- Oujda : Bd Mohammed V — 05 36 XX XX XX
- Meknes : Av. des FAR — 05 35 XX XX XX
Horaires : Lundi-Vendredi 8h30-15h30 | Samedi 8h30-12h30
""",
    'faq_credit': """
Questions fréquentes crédit ABB :
Q: Combien de temps pour avoir une réponse ?
R: 48-72h pour les cas standard, jusqu'à 15 jours pour les dossiers complexes.

Q: Puis-je rembourser par anticipation ?
R: Oui, remboursement anticipé possible avec indemnité selon contrat.

Q: Mon dossier a été refusé, puis-je en faire un nouveau ?
R: Oui, après 3 mois, avec un dossier amélioré.

Q: Quelle est la différence entre PD-PIT et PD-TTC ?
R: PD-PIT = probabilité de défaut à court terme. PD-TTC = sur tout le cycle économique.

Q: Que signifie ma note ABB ?
R: La note reflète votre profil de risque. BBB = très bon, B- = risque plus élevé.

Q: Puis-je négocier le taux ?
R: Le taux est fixé selon barème BAM, mais certains frais sont négociables.
""",
}


class RAGEngine:

    def __init__(self, docs_dir: str = 'rag_docs',
                 persist_dir: str = 'rag_db'):
        self.docs_dir    = docs_dir
        self.persist_dir = persist_dir
        self.collection  = None
        self.model       = None
        self._initialiser()

    def _initialiser(self):
        """Initialise ChromaDB + modèle d'embedding."""
        if not CHROMA_OK:
            return

        try:
            self.client = chromadb.PersistentClient(path=self.persist_dir)

            if ST_OK:
                self.model = SentenceTransformer(
                    'paraphrase-multilingual-MiniLM-L12-v2')
                ef = embedding_functions.SentenceTransformerEmbeddingFunction(
                    model_name='paraphrase-multilingual-MiniLM-L12-v2')
            else:
                ef = embedding_functions.DefaultEmbeddingFunction()

            self.collection = self.client.get_or_create_collection(
                name='abb_docs',
                embedding_function=ef,
                metadata={'hnsw:space': 'cosine'}
            )

            # Indexer la base de connaissance intégrée si vide
            if self.collection.count() == 0:
                self._indexer_base_connaissance()
                self._indexer_fichiers_docs()

        except Exception:
            self.collection = None

    def _indexer_base_connaissance(self):
        """Indexe la base de connaissance intégrée."""
        if not self.collection:
            return
        try:
            docs, ids, metas = [], [], []
            for key, texte in BASE_CONNAISSANCE.items():
                # Découper en chunks de ~300 mots
                chunks = self._chunker(texte, taille=300)
                for i, chunk in enumerate(chunks):
                    docs.append(chunk)
                    ids.append(f"{key}_{i}")
                    metas.append({'source': key, 'type': 'base'})

            if docs:
                self.collection.add(documents=docs, ids=ids, metadatas=metas)
        except Exception:
            pass

    def _indexer_fichiers_docs(self):
        """Indexe les fichiers du dossier rag_docs/ si présents."""
        if not self.collection or not os.path.exists(self.docs_dir):
            return
        try:
            for fname in os.listdir(self.docs_dir):
                if fname.endswith('.txt'):
                    fpath = os.path.join(self.docs_dir, fname)
                    with open(fpath, 'r', encoding='utf-8') as f:
                        contenu = f.read()
                    chunks = self._chunker(contenu, taille=300)
                    docs, ids, metas = [], [], []
                    for i, chunk in enumerate(chunks):
                        doc_id = f"file_{fname}_{i}"
                        # Vérifier si déjà indexé
                        existing = self.collection.get(ids=[doc_id])
                        if not existing['ids']:
                            docs.append(chunk)
                            ids.append(doc_id)
                            metas.append({'source': fname, 'type': 'fichier'})
                    if docs:
                        self.collection.add(documents=docs, ids=ids, metadatas=metas)
        except Exception:
            pass

    def _chunker(self, texte: str, taille: int = 300) -> list:
        """Découpe le texte en chunks de ~taille mots."""
        mots   = texte.split()
        chunks = []
        for i in range(0, len(mots), taille):
            chunk = ' '.join(mots[i:i + taille])
            if len(chunk.strip()) > 50:
                chunks.append(chunk)
        return chunks or [texte]

    def rechercher(self, question: str, n_resultats: int = 3) -> str:
        """
        Recherche les passages pertinents pour une question.
        Retourne le contexte concaténé.
        """
        # ChromaDB disponible → recherche vectorielle
        if self.collection:
            try:
                results = self.collection.query(
                    query_texts=[question],
                    n_results=min(n_resultats, self.collection.count())
                )
                docs = results.get('documents', [[]])[0]
                if docs:
                    return '\n\n---\n\n'.join(docs)
            except Exception:
                pass

        # Fallback — recherche par mots-clés dans la base intégrée
        return self._recherche_keywords(question)

    def _recherche_keywords(self, question: str) -> str:
        """Recherche par mots-clés dans BASE_CONNAISSANCE (fallback)."""
        question_lower = question.lower()
        resultats      = []

        mapping = {
            ('taux', 'endettement', 'règle', 'bam', 'limite'): 'regles_bam',
            ('immobilier', 'barid sakane', 'hypothèque', 'terrain'): 'produits_immo',
            ('consommation', 'personnel', 'conso'): 'produits_conso',
            ('document', 'pièce', 'apporter', 'agence', 'signer'): 'documents_accord',
            ('refus', 'recours', 'refusé', 'rejet'): 'recours_refus',
            ('agence', 'horaire', 'adresse', 'téléphone'): 'agences_maroc',
            ('question', 'faq', 'comment', 'combien', 'délai'): 'faq_credit',
            ('dossier', 'processus', 'étape', 'traitement'): 'processus_dossier',
        }

        for mots_cles, section in mapping.items():
            if any(mot in question_lower for mot in mots_cles):
                resultats.append(BASE_CONNAISSANCE[section])

        if not resultats:
            # Retourner FAQ par défaut
            resultats = [BASE_CONNAISSANCE['faq_credit']]

        return '\n\n'.join(resultats[:2])

    def ajouter_document(self, texte: str, nom: str, type_doc: str = 'externe'):
        """Ajoute un nouveau document à la base RAG (docs encadrant)."""
        if not self.collection:
            return False
        try:
            chunks = self._chunker(texte)
            docs, ids, metas = [], [], []
            for i, chunk in enumerate(chunks):
                docs.append(chunk)
                ids.append(f"custom_{nom}_{i}")
                metas.append({'source': nom, 'type': type_doc})
            self.collection.add(documents=docs, ids=ids, metadatas=metas)
            return True
        except Exception:
            return False

    def statut(self) -> dict:
        n = self.collection.count() if self.collection else 0
        return {
            'chroma_ok':  CHROMA_OK,
            'st_ok':      ST_OK,
            'n_docs':     n,
            'mode':       'vectoriel' if self.collection else 'keywords',
        }
