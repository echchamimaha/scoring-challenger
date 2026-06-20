"""
core/rag_engine.py — Moteur RAG Local
Lit les fichiers .txt ET .md du dossier rag_docs/
Nettoie les balises markdown avant indexation pour des embeddings propres
ChromaDB + sentence-transformers multilingue FR/AR/Darija/EN
"""

import os
import re
import hashlib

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
# BASE DE CONNAISSANCE INTÉGRÉE (fallback si pas de fichiers)
# ══════════════════════════════════════════════════════════════════
BASE_CONNAISSANCE = {
    'regles_bam': """
Règles BAM crédit particuliers :
Taux endettement maximum : 40% revenu net mensuel crédit immobilier.
Taux endettement maximum : 50% revenu net mensuel crédit consommation.
Reste à vivre minimum : 1 500 MAD par mois après toutes mensualités.
Âge maximum fin de crédit immobilier Al Barid Bank : 60 ans.
Ancienneté emploi minimum : 1 an dans le poste actuel.
Documents obligatoires : CIN, justificatif domicile, bulletins salaire 3 mois, relevés compte 3 mois.
Délai réponse réglementaire : 30 jours maximum.
Droit rétractation : 7 jours après accord.
""",
    'produits_immo': """
Crédit Immobilier Al Barid Bank BARID SAKANE :
Montant : 100 000 à 2 000 000 MAD.
Durée : 60 à 300 mois soit 5 à 25 ans.
Taux fixe ou variable selon dossier.
Population cible : fonctionnaires, salariés, retraités.
Garantie : hypothèque sur le bien financé.
Assurance décès-invalidité obligatoire.
Financement possible jusqu'à 100% du prix du bien.
Documents : CIN, titre foncier ou compromis, bulletins salaire, attestation travail.
""",
    'produits_conso': """
Crédit Consommation Al Barid Bank :
Montant : 5 000 à 500 000 MAD.
Durée : 6 à 84 mois.
Taux selon barème en vigueur.
Population cible : tous segments.
Garantie : domiciliation salaire.
Assurance optionnelle.
Documents : CIN, bulletins salaire, attestation travail, relevés compte.
""",
    'processus_dossier': """
Processus traitement dossier crédit ABB :
1. Dépôt dossier complet en agence ou en ligne.
2. Vérification éligibilité règles BAM et critères ABB.
3. Scoring ML et Notation ABB officielle.
4. Décision : Accord, Alerte ou Refus.
5. Accord : signature contrat en agence sous 30 jours.
6. Alerte : vérification complémentaire conseiller 48-72h.
7. Refus : notification écrite avec motifs et délai 30 jours pour recours.
""",
    'documents_accord': """
Documents à apporter en agence lors de la signature pour crédit immobilier :
CIN original et copie.
Compromis de vente signé ou titre foncier.
3 derniers bulletins de salaire originaux.
Attestation de travail en cours de validité.
Relevés de compte des 3 derniers mois.
Justificatif de domicile moins de 3 mois.
Assurance vie à souscrire si non existante.

Pour crédit consommation :
CIN original et copie.
3 derniers bulletins de salaire originaux.
Attestation de travail en cours de validité.
Relevés de compte des 3 derniers mois.
Justificatif de domicile moins de 3 mois.
""",
    'recours_refus': """
En cas de refus de crédit droits et options :
Droit à explication motivée du refus dans les 30 jours.
Possibilité de recours auprès du service client ABB.
Médiateur bancaire ABB disponible gratuitement.
Possibilité de redéposer dossier corrigé après 3 mois.
Options amélioration dossier :
Réduire le montant demandé.
Allonger ou réduire la durée.
Apporter caution ou garantie supplémentaire.
Attendre stabilisation emploi si ancienneté insuffisante.
Réduire les crédits en cours.
""",
    'faq_credit': """
Questions fréquentes crédit ABB :
Combien de temps pour avoir une réponse : 48-72h pour cas standard, 15 jours pour dossiers complexes.
Remboursement anticipé possible avec indemnité selon contrat.
Dossier refusé peut être redéposé après 3 mois avec dossier amélioré.
PD-PIT est probabilité de défaut à court terme.
PD-TTC est probabilité de défaut sur tout le cycle économique.
Note BBB signifie très bon profil. Note B- signifie risque plus élevé.
""",
    'chequier_info': """
Chéquier Al Barid Bank :
Conditions pour obtenir un chéquier : posséder un compte chèque actif, dossier bancaire conforme, absence d'interdiction bancaire liée aux chèques.
Pièces à fournir : CIN valide, demande chéquier, signature spécimen.
Procédure : ouvrir un compte chèque, demander le chéquier en agence, validation bancaire, fabrication, retrait en agence.
Délivrance chéquier : généralement gratuite selon la formule bancaire.
Types de chèques : chèque ordinaire, chèque barré (encaissement uniquement sur compte bancaire), chèque certifié (montant garanti temporairement).
En cas de perte ou vol du chéquier : faire opposition immédiatement via BBM ou en agence ou au 0800 00 11 00.
Chèque sans provision : peut entraîner incidents bancaires et sanctions réglementaires.
Commander un chéquier : se rendre en agence Al Barid Bank avec CIN et signature spécimen.
""",
}


def nettoyer_markdown(texte: str) -> str:
    """
    Supprime les balises Markdown pour obtenir du texte pur.
    Meilleur pour les embeddings ChromaDB.
    """
    # Supprimer les titres H1 (titre du document) complètement — jamais utiles dans un chunk
    texte = re.sub(r'^#\s+.+$', '', texte, flags=re.MULTILINE)
    # Supprimer le préfixe ## des titres H2-H6 (garder le texte pour la recherche sémantique)
    texte = re.sub(r'^#{2,6}\s+', '', texte, flags=re.MULTILINE)
    # Supprimer le gras **texte**
    texte = re.sub(r'\*\*(.*?)\*\*', r'\1', texte)
    # Supprimer l'italique *texte*
    texte = re.sub(r'\*(.*?)\*', r'\1', texte)
    # Supprimer les tirets de liste en début de ligne
    texte = re.sub(r'^[-*•]\s+', '', texte, flags=re.MULTILINE)
    # Supprimer les numéros de liste
    texte = re.sub(r'^\d+\.\s+', '', texte, flags=re.MULTILINE)
    # Supprimer les liens [texte](url)
    texte = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', texte)
    # Supprimer les blocs de code
    texte = re.sub(r'```.*?```', '', texte, flags=re.DOTALL)
    texte = re.sub(r'`([^`]+)`', r'\1', texte)
    # Supprimer les lignes horizontales
    texte = re.sub(r'^---+$', '', texte, flags=re.MULTILINE)
    texte = re.sub(r'^===+$', '', texte, flags=re.MULTILINE)
    # Nettoyer les lignes vides multiples
    texte = re.sub(r'\n{3,}', '\n\n', texte)
    return texte.strip()


class RAGEngine:

    def __init__(self, docs_dir: str = None, persist_dir: str = None):
        # Trouver les chemins automatiquement
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.docs_dir    = docs_dir    or os.path.join(base, 'rag_docs')
        self.persist_dir = persist_dir or os.path.join(base, 'rag_db')
        self.collection  = None
        self._init()

    def _init(self):
        if not CHROMA_OK:
            return
        try:
            client = chromadb.PersistentClient(path=self.persist_dir)
            if ST_OK:
                ef = embedding_functions.SentenceTransformerEmbeddingFunction(
                    model_name='paraphrase-multilingual-MiniLM-L12-v2')
            else:
                ef = embedding_functions.DefaultEmbeddingFunction()

            self.collection = client.get_or_create_collection(
                name='abb_docs_v2',
                embedding_function=ef,
                metadata={'hnsw:space': 'cosine'}
            )

            if self.collection.count() == 0:
                self._indexer_base()
            # Toujours appeler _indexer_fichiers — la méthode gère les doublons
            # par ID et ajoute uniquement les nouveaux fichiers/chunks.
            self._indexer_fichiers()
        except Exception as e:
            self.collection = None

    def _indexer_base(self):
        """Indexe la base de connaissance intégrée."""
        if not self.collection:
            return
        try:
            docs, ids, metas = [], [], []
            for key, texte in BASE_CONNAISSANCE.items():
                for i, chunk in enumerate(self._chunker(texte)):
                    docs.append(chunk)
                    ids.append(f"base_{key}_{i}")
                    metas.append({'source': key, 'type': 'base_integree'})
            if docs:
                self.collection.add(documents=docs, ids=ids, metadatas=metas)
        except Exception:
            pass

    def _indexer_fichiers(self):
        """
        Indexe tous les fichiers .txt et .md du dossier rag_docs/.
        Détecte les fichiers modifiés via hash MD5 et les réindexe automatiquement.
        """
        if not self.collection or not os.path.exists(self.docs_dir):
            return

        formats_supportes = ('.txt', '.md', '.markdown')

        for fname in sorted(os.listdir(self.docs_dir)):
            ext = os.path.splitext(fname)[1].lower()
            if ext not in formats_supportes:
                continue

            fpath = os.path.join(self.docs_dir, fname)
            try:
                with open(fpath, 'r', encoding='utf-8') as f:
                    contenu_brut = f.read()

                # Nettoyer le markdown si fichier .md
                if ext in ('.md', '.markdown'):
                    contenu = nettoyer_markdown(contenu_brut)
                else:
                    contenu = contenu_brut

                if len(contenu.strip()) < 50:
                    continue

                # Hash du contenu actuel pour détecter les modifications
                content_hash = hashlib.md5(contenu.encode('utf-8')).hexdigest()[:12]
                first_chunk_id = f"file_{fname}_0"

                # Vérifier si le fichier a changé depuis la dernière indexation
                needs_reindex = True
                try:
                    existing = self.collection.get(ids=[first_chunk_id])
                    if existing['ids']:
                        stored_hash = existing['metadatas'][0].get('content_hash', '')
                        if stored_hash == content_hash:
                            needs_reindex = False  # Fichier inchangé — skip
                except Exception:
                    pass

                if not needs_reindex:
                    continue

                # Supprimer les anciens chunks si le fichier a changé
                try:
                    old = self.collection.get(where={'source': fname})
                    if old['ids']:
                        self.collection.delete(ids=old['ids'])
                        print(f"  [RAG] Réindexation : {fname} (contenu modifié)")
                except Exception:
                    pass

                chunks = self._chunker(contenu, taille=300)
                docs, ids, metas = [], [], []
                topic = fname.replace('.md','').replace('.txt','').split('_')[0]

                for i, chunk in enumerate(chunks):
                    docs.append(chunk)
                    ids.append(f"file_{fname}_{i}")
                    metas.append({
                        'source':       fname,
                        'type':         ext.replace('.',''),
                        'language':     'fr',
                        'bank':         'al_barid_bank',
                        'topic':        topic,
                        'content_hash': content_hash,
                    })

                if docs:
                    self.collection.add(documents=docs, ids=ids, metadatas=metas)
                    print(f"  [RAG] Indexé : {fname} ({len(docs)} chunks)")

            except Exception as e:
                print(f"  [RAG] Erreur {fname}: {e}")

    def _chunker(self, texte: str, taille: int = 300) -> list:
        """Découpe le texte en chunks de ~taille mots."""
        # Découper par paragraphes d'abord pour garder la cohérence
        paragraphes = [p.strip() for p in texte.split('\n\n') if p.strip()]
        chunks = []
        chunk_courant = []
        mots_courant  = 0

        for para in paragraphes:
            mots = len(para.split())
            if mots_courant + mots > taille and chunk_courant:
                chunks.append('\n\n'.join(chunk_courant))
                chunk_courant = [para]
                mots_courant  = mots
            else:
                chunk_courant.append(para)
                mots_courant += mots

        if chunk_courant:
            chunks.append('\n\n'.join(chunk_courant))

        return [c for c in chunks if len(c.strip()) > 50] or [texte]

    def rechercher(self, question: str, n_resultats: int = 3) -> str:
        """
        Recherche vectorielle avec confidence score et reranking.
        Retourne le contexte filtré et annoté.
        """
        if self.collection and self.collection.count() > 0:
            try:
                n = min(max(n_resultats, 5), self.collection.count())
                results = self.collection.query(
                    query_texts=[question],
                    n_results=n,
                    include=['documents', 'metadatas', 'distances']
                )
                docs      = results.get('documents', [[]])[0]
                metas     = results.get('metadatas',  [[]])[0]
                distances = results.get('distances',  [[]])[0]

                if not docs:
                    return self._recherche_keywords(question)

                # Confidence score : distance cosine → similarité 0-1
                # ChromaDB distance cosine : 0=identique, 2=opposé
                scored = []

                for doc, meta, dist in zip(docs, metas, distances):

                    # distance ChromaDB :
                    # 0 = très proche
                    # 2 = très loin
                    similarity = max(0, 1 - dist / 2)

                    # Seuil abaissé à 0.40 pour les requêtes informelles (darija, typos, abréviations)
                    if similarity >= 0.40:
                        scored.append((
                            similarity,
                            doc,
                            meta.get('source', ''),
                            meta.get('type', '')
                        ))

                
                if not scored:
                    return self._recherche_keywords(question)

                # Trier par score décroissant + garder top 3
                scored.sort(key=lambda x: x[0], reverse=True)
                top3 = scored[:3]

                # Construire le contexte avec scores et sources
                parties = []
                for score, doc, src, typ in top3:
                    confidence = "Haute" if score > 0.7 else ("Moyenne" if score > 0.5 else "Correcte")
                    parties.append(
                        f"[Source: {src} | Pertinence: {confidence} ({score:.2f})]\n{doc}"
                    )

                return '\n\n---\n\n'.join(parties)

            except Exception:
                pass

        return self._recherche_keywords(question)

    def rechercher_avec_sources(self, question: str, n_resultats: int = 3) -> dict:
        """
        Retourne le contexte ET la liste des sources pour citation.
        """
        if self.collection and self.collection.count() > 0:
            try:
                n = min(max(n_resultats, 5), self.collection.count())
                results = self.collection.query(
                    query_texts=[question],
                    n_results=n,
                    include=['documents', 'metadatas', 'distances']
                )
                docs      = results.get('documents', [[]])[0]
                metas     = results.get('metadatas',  [[]])[0]
                distances = results.get('distances',  [[]])[0]

                scored = []
                for doc, meta, dist in zip(docs, metas, distances):
                    score = max(0, 1 - dist / 2)
                    if score >= 0.40:
                        scored.append((score, doc, meta.get('source', '')))

                scored.sort(key=lambda x: x[0], reverse=True)
                top3 = scored[:3]

                # Keyword fallback si aucun résultat vectoriel ne dépasse le seuil
                if not top3:
                    ctx = self._recherche_keywords(question)
                    return {'contexte': ctx, 'sources': [], 'confidence': 0.3, 'low_conf': True}

                contexte = '\n\n---\n\n'.join(
                    f"[Source: {src}]\n{doc}" for _, doc, src in top3
                )
                sources = [src for _, _, src in top3]
                confidence = top3[0][0] if top3 else 0

                return {
                    'contexte':   contexte,
                    'sources':    sources,
                    'confidence': confidence,
                    'low_conf':   confidence < 0.40,
                }
            except Exception:
                pass

        ctx = self._recherche_keywords(question)
        return {'contexte': ctx, 'sources': [], 'confidence': 0.3, 'low_conf': True}

    def _recherche_keywords(self, question: str) -> str:
        """Fallback recherche par mots-clés si ChromaDB indisponible ou score trop faible."""
        q = question.lower()
        mapping = {
            ('chequier', 'chéquier', 'chèque', 'cheque', 'carnet cheque', 'carnet chèque',
             'opposition chèque', 'opposition cheque', 'chèque sans provision',
             'commander chequier', 'commander chéquier'): 'chequier_info',
            ('taux', 'endettement', 'règle', 'bam', 'limite', 'plafond'): 'regles_bam',
            ('immobilier', 'barid sakane', 'hypothèque', 'logement'): 'produits_immo',
            ('consommation', 'personnel', 'conso', 'salaflik'): 'produits_conso',
            ('document', 'pièce', 'apporter', 'agence', 'signer', 'signature'): 'documents_accord',
            ('refus', 'recours', 'refusé', 'rejet', 'pourquoi'): 'recours_refus',
            ('question', 'combien', 'délai', 'temps', 'durée'): 'faq_credit',
            ('dossier', 'processus', 'étape', 'traitement', 'procédure'): 'processus_dossier',
        }
        resultats = []
        for mots_cles, section in mapping.items():
            if any(m in q for m in mots_cles):
                resultats.append(BASE_CONNAISSANCE.get(section, ''))
        return '\n\n'.join(resultats[:2]) or BASE_CONNAISSANCE['faq_credit']

    def reindexer(self):
        """Force la réindexation complète (à appeler si tu ajoutes de nouveaux fichiers)."""
        if not CHROMA_OK:
            return
        try:
            import chromadb
            client = chromadb.PersistentClient(path=self.persist_dir)
            client.delete_collection('abb_docs_v2')
        except Exception:
            pass
        self.collection = None
        self._init()
        print("[RAG] Réindexation complète terminée")

    def statut(self) -> dict:
        n = self.collection.count() if self.collection else 0
        # Compter les fichiers dans rag_docs
        n_files = 0
        if os.path.exists(self.docs_dir):
            n_files = len([f for f in os.listdir(self.docs_dir)
                           if f.endswith(('.txt','.md','.markdown'))])
        return {
            'chroma_ok':  CHROMA_OK,
            'st_ok':      ST_OK,
            'n_chunks':   n,
            'n_fichiers': n_files,
            'docs_dir':   self.docs_dir,
            'mode':       'vectoriel ChromaDB' if self.collection else 'keywords fallback',
        }