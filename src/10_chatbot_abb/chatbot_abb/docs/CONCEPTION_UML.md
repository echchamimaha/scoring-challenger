# Conception UML — Chatbot Al Barid Bank (Espace Crédit Intelligent)

Documentation de l'architecture logicielle du chatbot, à jour du code présent dans `chatbot_abb/`. Cinq diagrammes couvrent les besoins fonctionnels, la structure des composants, les classes/modules métier, un scénario d'exécution et le déploiement.

> Rendu : ces diagrammes sont en syntaxe [Mermaid](https://mermaid.live) — ils s'affichent nativement dans GitHub et dans VS Code (extension *Markdown Preview Mermaid Support*). Pour les exporter en image (slides de soutenance), coller le bloc sur [mermaid.live](https://mermaid.live) et exporter en PNG/SVG.

---

## 1. Diagramme de cas d'utilisation

Deux applications Streamlit distinctes partagent le même back-end métier : l'espace **Client** (nouveau ou déjà client ABB) et l'espace **Conseiller** (agent + superviseur).

```mermaid
flowchart LR
    ClientNouveau((Client nouveau))
    ClientExistant((Client déjà ABB))
    Conseiller((Conseiller ABB))
    Superviseur((Superviseur))
    LLM[/Service LLM externe/]

    subgraph SYS["Système Chatbot ABB"]
        UC1([S'authentifier])
        UC2([Remplir formulaire éligibilité complet])
        UC3([Répondre au parcours 3 questions])
        UC4([Dialoguer avec l'assistant])
        UC5([Uploader des documents - OCR])
        UC6([Consulter le résultat de scoring])
        UC7([Demander un rendez-vous conseiller])
        UC8([Se connecter espace conseiller])
        UC9([Consulter le tableau de bord dossiers])
        UC10([Consulter un dossier client])
        UC11([Valider / Refuser / Escalader un dossier])
        UC12([Consulter les documents OCR])
        UC13([Consulter l'historique de conversation])
        UC14([Générer une réponse via LLM])
    end

    ClientNouveau --> UC1
    ClientNouveau --> UC2
    ClientExistant --> UC1
    ClientExistant --> UC3
    ClientNouveau --> UC4
    ClientExistant --> UC4
    ClientNouveau --> UC5
    ClientExistant --> UC5
    ClientNouveau --> UC6
    ClientExistant --> UC6
    ClientNouveau --> UC7
    ClientExistant --> UC7

    Conseiller --> UC8
    Conseiller --> UC9
    Conseiller --> UC10
    Conseiller --> UC11
    Conseiller --> UC12
    Conseiller --> UC13
    Superviseur --> UC9
    Superviseur --> UC11

    UC4 -.include.-> UC14
    UC14 --> LLM
```

---

## 2. Diagramme de composants

Vue statique des modules et de leurs dépendances. Les deux apps ne communiquent **jamais directement** entre elles : elles s'intègrent uniquement via des fichiers partagés sur disque (`shared/dossiers.json`, `shared/uploads/`).

```mermaid
flowchart TB
    subgraph ClientApp["app_client.py — Streamlit :8501"]
        PLanding[page_landing.py]
        PAuth[page_auth.py]
        P3Q[page_3q.py]
        PElig[page_eligibilite.py]
        PResult[page_resultat.py]
        UIHelpers["ui/helpers.py\nrepondre_chat() — orchestrateur chat"]
    end

    subgraph ConseillerApp["app_conseiller.py — Streamlit :8502"]
        CLogin[pages_c/login.py]
        CDash[pages_c/dashboard.py]
        CDossier[pages_c/dossier.py]
    end

    subgraph Core["core/ — moteurs métier"]
        ConvMgr[ConversationManager]
        ConvMem[ConversationMemory]
        Scoring[scoring_pipeline]
        GroqAPI[groq_api]
        RAG[RAGEngine]
        Fallback[FallbackEngine]
        SHAP[SHAPEngine]
        Router[ConseillerRouter]
        OCRHandler[ocr_handler]
        Darija[darija_safety]
        Lang[detecter_langue]
        Explainer[explainer]
    end

    subgraph Persistence["Persistance partagée (fichiers)"]
        Dossiers[("shared/dossiers.json")]
        Uploads[("shared/uploads/*")]
        ChromaDB[("rag_db/ — ChromaDB")]
        Model[("models/lgbm_cw.pkl")]
    end

    subgraph External["Services externes"]
        Groq[["Groq API"]]
        OpenRouter[["OpenRouter API (fallback)"]]
    end

    PElig --> Scoring
    P3Q --> Scoring
    Scoring --> Model
    PElig --> Dossiers
    P3Q --> Dossiers
    PLanding --> UIHelpers
    PResult --> UIHelpers
    UIHelpers --> ConvMgr
    UIHelpers --> ConvMem
    UIHelpers --> GroqAPI
    UIHelpers --> SHAP
    UIHelpers --> Router
    UIHelpers --> OCRHandler
    UIHelpers --> Explainer
    UIHelpers --> Dossiers
    OCRHandler --> Uploads

    GroqAPI --> Fallback
    GroqAPI --> RAG
    GroqAPI --> Darija
    GroqAPI --> Lang
    GroqAPI --> ConvMgr
    GroqAPI --> Groq
    GroqAPI --> OpenRouter
    Fallback --> RAG
    RAG --> ChromaDB

    CDash --> Dossiers
    CDossier --> Dossiers
    CDossier --> Uploads
    CDossier --> OCRHandler
```

**Dette technique à noter** : `ui_c/app_client.py` et `ui_c/app_conseiller.py` sont des copies obsolètes des points d'entrée racine (imports cassés si lancés directement — `ui_c/` n'a pas de sous-dossiers `ui/`/`pages/`). Le correctif d'ordre CSS présent dans `ui_c/app_conseiller.py` (report de `inject_css_conseiller()` après l'authentification pour ne pas écraser le style de login) **n'a pas été reporté** dans `app_conseiller.py` racine, qui est pourtant le point d'entrée réellement utilisé.

---

## 3. Diagramme de classes (moteurs métier simplifiés)

Certains modules `core/*.py` exposent des fonctions et non des classes (`scoring_pipeline`, `shared_store`, `ocr_handler`, `darija_safety`, `detecter_langue`) : ils sont représentés avec le stéréotype `<<module>>`.

```mermaid
classDiagram
    class ConversationManager {
        +analyser(message, historique, decision) dict
        -_detecter_intent(msg) str
        -_agence_mentionnee(texte) dict
        -_etat_rdv(...) str
        -_veut_conseiller(msg) bool
    }

    class ConversationMemory {
        +extract_from_message(msg) dict
        +extract_from_scoring(scoring) void
        +build_memory_context() str
        +simulate_montant(montant) dict
        +get_montant_max() float
    }

    class RAGEngine {
        -docs_dir
        -persist_dir
        +rechercher(question, n) str
        +rechercher_avec_sources(question, n) dict
        +reindexer() void
        +statut() dict
        -_indexer_fichiers() void
        -_chunker(texte, taille) list
    }

    class FallbackEngine {
        +generer_reponse(message, decision, variables, client_data, documents, historique, langue) str
    }

    class SHAPEngine {
        -shap_csv_path
        -importance_csv_path
        +top_variables_client(idx, n) list
        +top_variables_globales(n) list
        +documents_requis(variables, type_credit) dict
        +brief_conseiller(...) str
        +explication_decision(decision, variables, client_data, langue) str
    }

    class ConseillerRouter {
        +CONSEILLERS list
        +trouver_conseiller(type_credit, langue) dict
        +proposer_rappel(conseiller) dict
        +formater_carte_conseiller(conseiller, langue) dict
    }

    class GroqClient {
        <<facade>>
        +repondre(message, historique, decision, variables_critiques, client_data, documents_requis, contexte_rag, langue) dict
    }

    class ScoringPipeline {
        <<module>>
        +executer_scoring_complet(champs) dict
        +scorer_ml(client, ressources) dict
        +verifier_eligibilite(client) dict
        +decision_hybride(ml, abb) dict
        +shap_individuel(proba, ressources, n) list
    }

    class SharedStore {
        <<module>>
        +sauvegarder_dossier(id, scoring, champs) void
        +charger_dossiers() list
        +mettre_a_jour_dossier(id, updates) void
        +ajouter_action(id, action, conseiller, motif) void
        +verrouiller_dossier(id, conseiller_id, nom) void
        +sauvegarder_conversation(id, messages) void
    }

    class OCRHandler {
        <<module>>
        +sauvegarder_fichier(id, nom, contenu, type_doc) str
        +extraire_texte_ocr(chemin) dict
        +extraire_champs_metier(texte, type_doc, revenu) dict
    }

    class DarijaSafety {
        <<module>>
        +simplifier_proba(proba, langue) str
        +simplifier_note_abb(note, langue) str
        +filtrer_reponse(reponse, langue) str
    }

    class ChatOrchestrator {
        <<orchestrateur>>
        +repondre_chat(message, historique, decision, ...) dict
    }

    note for ScoringPipeline "core/scoring_pipeline.py"
    note for SharedStore "core/shared_store.py"
    note for OCRHandler "core/ocr_handler.py"
    note for DarijaSafety "core/darija_safety.py"
    note for GroqClient "core/groq_api.py"
    note for ChatOrchestrator "ui/helpers.py : repondre_chat()"

    ChatOrchestrator --> ConversationManager : analyse l'intention
    ChatOrchestrator --> ConversationMemory : mémorise le contexte
    ChatOrchestrator --> GroqClient : génère la réponse
    ChatOrchestrator --> SHAPEngine : explique la décision
    ChatOrchestrator --> ConseillerRouter : propose un conseiller
    ChatOrchestrator --> OCRHandler : gère les documents
    ChatOrchestrator --> SharedStore : persiste la conversation

    GroqClient --> FallbackEngine : si API indisponible
    GroqClient --> RAGEngine : contexte métier
    GroqClient --> DarijaSafety : filtre la réponse
    GroqClient --> ConversationManager : détection agence/RDV
    FallbackEngine --> RAGEngine : recherche documentaire

    ScoringPipeline --> SharedStore : sauvegarde le dossier
```

---

## 4. Diagramme de séquence — parcours nouveau client, du formulaire à la réponse du chatbot

```mermaid
sequenceDiagram
    actor Client
    participant PageElig as page_eligibilite.py
    participant Scoring as scoring_pipeline
    participant Store as shared_store
    participant PageResult as page_resultat.py
    participant Orchestrator as ui.helpers.repondre_chat
    participant ConvMgr as ConversationManager
    participant GroqAPI as groq_api
    participant RAG as RAGEngine
    participant Fallback as FallbackEngine
    participant Groq as Groq API
    participant OR as OpenRouter API

    Client->>PageElig: Soumet le formulaire (revenu, charges, montant...)
    PageElig->>Scoring: executer_scoring_complet(champs)
    Scoring->>Scoring: charger_ressources() [modèle LightGBM, encoders, SHAP]
    Scoring->>Scoring: scorer_ml() + verifier_eligibilite() + decision_hybride()
    Scoring-->>PageElig: decision, proba, variables_critiques, documents_requis
    PageElig->>Store: sauvegarder_dossier(id, scoring, champs)
    PageElig->>PageResult: Affiche le résultat (jauge + SHAP)

    Client->>PageResult: Pose une question au chatbot
    PageResult->>Orchestrator: repondre_chat(message, historique, decision)
    Orchestrator->>ConvMgr: analyser(message, historique, decision)
    ConvMgr-->>Orchestrator: intent, agence détectée, état RDV
    Orchestrator->>GroqAPI: repondre(message, decision, variables, client_data)
    GroqAPI->>RAG: rechercher_avec_sources(question)
    RAG-->>GroqAPI: contexte documentaire (rag_docs/)
    GroqAPI->>Groq: POST /chat/completions
    alt Groq disponible
        Groq-->>GroqAPI: réponse LLM
    else Groq indisponible
        GroqAPI->>OR: POST /chat/completions (fallback)
        alt OpenRouter disponible
            OR-->>GroqAPI: réponse LLM
        else Tout indisponible
            GroqAPI->>Fallback: generer_reponse(message, decision, ...)
            Fallback-->>GroqAPI: réponse locale (règles + RAG)
        end
    end
    GroqAPI->>GroqAPI: filtrer_reponse() [darija_safety]
    GroqAPI-->>Orchestrator: réponse finale
    Orchestrator->>Store: sauvegarder_conversation(id, messages)
    Orchestrator-->>PageResult: affiche la réponse
    PageResult-->>Client: réponse affichée
```

---

## 5. Diagramme de déploiement

```mermaid
flowchart TB
    subgraph PosteClient["Poste Client"]
        Browser1[Navigateur Web]
    end
    subgraph PosteConseiller["Poste Conseiller"]
        Browser2[Navigateur Web]
    end

    subgraph ServeurApp["Serveur applicatif (même hôte)"]
        subgraph StreamlitClient["Streamlit Server :8501"]
            AppClient[app_client.py]
        end
        subgraph StreamlitConseiller["Streamlit Server :8502"]
            AppConseiller[app_conseiller.py]
        end
        FS[("Fichiers partagés\nshared/dossiers.json\nshared/uploads/")]
        VecDB[("ChromaDB persisté\nrag_db/")]
        MLModel[("Modèle LightGBM\nmodels/lgbm_cw.pkl")]
    end

    subgraph Cloud["Services cloud externes"]
        GroqCloud[["api.groq.com"]]
        OpenRouterCloud[["openrouter.ai (fallback)"]]
    end

    Browser1 -- HTTP --> AppClient
    Browser2 -- HTTP --> AppConseiller
    AppClient -- lit/écrit --> FS
    AppConseiller -- lit/écrit --> FS
    AppClient --> VecDB
    AppClient --> MLModel
    AppClient -- HTTPS --> GroqCloud
    AppClient -- HTTPS fallback --> OpenRouterCloud
```

---

## Synthèse des patterns identifiés

| Pattern | Où | Rôle |
|---|---|---|
| **Facade** | `groq_api.repondre()` | Point d'entrée unique masquant RAG, fallback, filtrage langue, appel LLM |
| **Chain of Responsibility** | Groq → OpenRouter → FallbackEngine local | Dégradation progressive si un service externe échoue |
| **Repository (fichier)** | `shared_store.py` | Accès CRUD aux dossiers via `dossiers.json`, seul point d'intégration entre les deux apps |
| **Singleton (session)** | `conversation_manager.get_manager()`, `ConversationMemory` sur `st.session_state` | Un état conversationnel par session utilisateur Streamlit |
| **Strategy (implicite)** | `decision_hybride()` combine règles métier ABB + score ML | Deux stratégies de décision fusionnées |
