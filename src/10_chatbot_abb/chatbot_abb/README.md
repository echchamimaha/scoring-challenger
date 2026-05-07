# Chatbot Al Barid Bank — Espace Crédit Intelligent
## PFE Master Data Science & IA 2025/2026

---

## Installation

```bash
# 1. Installer les dépendances Python
pip install -r requirements.txt

# 2. Installer Tesseract OCR (Windows)
# Télécharger : https://github.com/UB-Mannheim/tesseract/wiki
# Installer et noter le chemin (ex: C:\Program Files\Tesseract-OCR\)

# 3. Créer le fichier .env à la racine du projet scoring-challenger/
# Contenu :
# ANTHROPIC_API_KEY=sk-ant-VOTRE_CLE_ICI

# 4. Copier le dossier chatbot_abb/ dans scoring-challenger/

# 5. Lancer l'interface client
streamlit run chatbot_abb/app_client.py

# 6. Lancer l'interface conseiller (interne)
streamlit run chatbot_abb/app_conseiller.py --server.port 8502
```

---

## Architecture

```
chatbot_abb/
├── app_client.py          ← Interface client (port 8501)
├── app_conseiller.py      ← Interface interne conseiller (port 8502)
├── core/
│   ├── shap_engine.py     ← Lecture SHAP → brief + docs requis
│   ├── ocr_engine.py      ← OCR PDF/photos (Tesseract local)
│   ├── rag_engine.py      ← RAG ChromaDB (règles BAM + docs ABB)
│   ├── claude_api.py      ← Claude API + fallback local
│   └── conseiller_router.py ← Matching conseiller + rappel
├── rag_docs/              ← Ajouter les docs de l'encadrant ici (.txt)
├── requirements.txt
└── README.md
```

---

## Fonctionnalités

### Interface Client
- [x] Multilingue : FR / Darija / Arabe / Anglais (détection automatique)
- [x] 3 scénarios : Accord / Alerte / Refus
- [x] Upload documents PDF/photo (OCR local)
- [x] Conversation naturelle via Claude API
- [x] Fallback local si API indisponible
- [x] Planification rappel téléphonique
- [x] Suggestions de recalibrage dossier

### Interface Conseiller (interne)
- [x] Vue temps réel des conversations en ALERTE
- [x] Dossier complet avec valeurs SHAP
- [x] Documents uploadés par le client
- [x] Résumé automatique par dossier

---

## Ajouter des documents RAG (docs encadrant)

Placer les fichiers `.txt` dans `rag_docs/` — ils seront indexés automatiquement
au prochain démarrage de l'application.

Format recommandé : texte brut UTF-8, un document par fichier.

---

## Sécurité & RGPD

- Les données client brutes ne quittent **jamais** le système local
- Seul un **résumé anonymisé** est envoyé à l'API Claude
- L'OCR tourne entièrement en local (Tesseract)
- Les embeddings RAG sont stockés localement (ChromaDB)
