# -*- coding: utf-8 -*-
"""
RAG Retrieval Benchmark - Al Barid Bank Chatbot
Usage: python rag_benchmark.py  (depuis src/10_chatbot_abb/)
"""
import io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import sys, os, time, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "chatbot_abb"))

# ── test cases : (query, expected_source_contains, category) ───
TEST_CASES = [

    # ═══ FAILING CASES (from user report) ═══
    ("comment faire un paiement internet",
     "paiement", "FAILING"),
    ("comment faire un paiement sns contact",
     "sans_contact", "FAILING"),
    ("quels sont les offres que vous faite a la generation Z jeune entre 18 - 30 ans",
     "ezy", "FAILING"),
    ("vous avez un plateforme de barid bank mobil ?",
     "bbm", "FAILING"),
    ("je suis etudiante et je veux une carte guichet sans frais",
     "carte", "FAILING"),
    ("j ai dis sans aucun frais",
     "carte", "FAILING"),
    ("c quoi les regels d eligibilite",
     "eligibilite_credit_complet", "FAILING"),
    ("c est quoi l age maximal pour un refus de credit",
     "eligibilite_credit_complet", "FAILING"),
    ("c quoi un taux d endettement max chez vous",
     "eligibilite_credit_complet", "FAILING"),

    # ═══ BBM document ═══
    ("fonctionnalites disponibles sur votre application mobile",
     "bbm", "BBM"),
    ("comment telecharger barid bank mobile",
     "bbm", "BBM"),
    ("appli bancaire sur iphone android",
     "bbm", "BBM"),
    ("je veux consulter mon solde sur mon telephone",
     "bbm", "BBM"),
    ("comment recevoir western union sur telephone",
     "bbm", "BBM"),
    ("je nsit code bbm kifach nreini",
     "bbm", "BBM"),   # darija

    # ═══ EZY Jeunes ═══
    ("compte pour jeune 18 ans",
     "ezy", "EZY"),
    ("offre etudiante al barid bank",
     "ezy", "EZY"),
    ("banque digitale sans frais pour jeune",
     "ezy", "EZY"),
    ("carte bancaire gratuite pour etudiant",
     "ezy", "EZY"),
    ("ouvrir compte sans aller en agence",
     "ezy", "EZY"),
    ("bghit compte gratuit ana tamin f 20 ans",
     "ezy", "EZY"),  # darija

    # ═══ Paiement sans contact ═══
    ("comment payer sans mettre la carte",
     "sans_contact", "PAIEMENT"),
    ("NFC comment ca marche",
     "sans_contact", "PAIEMENT"),
    ("je recois pas le code otp pour payer en ligne",
     "sans_contact", "PAIEMENT"),
    ("3d secure c est quoi",
     "sans_contact", "PAIEMENT"),
    ("comment payer sur internet avec ma carte",
     "paiement", "PAIEMENT"),

    # ═══ Cartes bancaires ═══
    ("quelles cartes propose al barid bank",
     "cartes_bancaires", "CARTES"),
    ("visa classic vs visa gold difference",
     "cartes_bancaires", "CARTES"),
    ("carte prepayee sans compte courant",
     "cartes_bancaires", "CARTES"),
    ("quelle carte pour etudiant boursier",
     "cartes_bancaires", "CARTES"),
    ("frais annuels carte bancaire",
     "cartes_bancaires", "CARTES"),

    # ═══ Compte chèque / ouverture ═══
    ("comment ouvrir un compte cheque",
     "ouverture_compte_cheque", "COMPTE"),
    ("quels documents pour ouvrir compte bancaire",
     "ouverture_compte_cheque", "COMPTE"),
    ("cout ouverture compte al barid bank",
     "tarification", "COMPTE"),
    ("frais tenue de compte",
     "tarification", "COMPTE"),

    # ═══ Règles éligibilité crédit ═══
    ("taux endettement maximum credit",
     "eligibilite_credit_complet", "CREDIT"),
    ("age limite credit immobilier",
     "eligibilite_credit_complet", "CREDIT"),
    ("conditions pour avoir un credit",
     "eligibilite_credit_complet", "CREDIT"),
    ("reste a vivre minimum abb",
     "eligibilite_credit_complet", "CREDIT"),
    ("anciennete emploi requise pour credit",
     "eligibilite_credit_complet", "CREDIT"),

    # ═══ GAB / Guichets ═══
    ("comment retirer argent au distributeur",
     "guichets_automatiques", "GAB"),
    ("ma carte est retenue par le gab",
     "carte_retenue", "GAB"),
    ("code pin carte bancaire oublie",
     "code_pin", "GAB"),

    # ═══ Virements ═══
    ("comment faire un virement bancaire",
     "virements", "VIREMENT"),
    ("virement vers maroc depuis etranger",
     "western_union", "VIREMENT"),
    ("transfert international al barid bank",
     "western_union", "VIREMENT"),

    # ═══ MRE ═══
    ("compte pour marocains residant a letranger",
     "mre", "MRE"),
    ("avantages ouverture compte mre",
     "mre", "MRE"),
    ("package rawabit mre",
     "mre", "MRE"),

    # ═══ Documents bancaires ═══
    ("comment obtenir mon rib",
     "certificat_rib", "DOCS"),
    ("demander attestation bancaire",
     "certificat_rib", "DOCS"),
    ("releve de compte comment telecharger",
     "historique_releves", "DOCS"),

    # ═══ FAQ / Reclamations ═══
    ("comment contester une decision de credit",
     "recours", "FAQ"),
    ("faire reclamation al barid bank",
     "reclamation", "FAQ"),
    ("que faire en cas de fraude carte",
     "fraude", "FAQ"),

    # ═══ Crédit consommation ═══
    ("credit conso montant maximum",
     "credit_conso_salaflik", "CREDIT_CONSO"),
    ("salaflik credit consommation conditions",
     "salaflik", "CREDIT_CONSO"),
    ("credit fonctionnaire posef",
     "fonctionnaires", "CREDIT_CONSO"),
    ("credit retraite conditions",
     "retraites", "CREDIT_CONSO"),

    # ═══ Simulation ═══
    ("calculer mensualite credit",
     "calcul_mensualite", "SIMULATION"),
    ("simulation credit 100000 dh",
     "calcul_mensualite", "SIMULATION"),

    # ═══ Packages ═══
    ("package assassi al barid bank",
     "packages", "PACKAGES"),
    ("package laky avantages",
     "packages", "PACKAGES"),

    # ═══ PARAPHRASE TESTS (same concept, different wording) ═══
    ("est ce que vous avez une appli pour le telephone",
     "bbm", "PARAPHRASE_BBM"),
    ("votre appli marche sur iphone",
     "bbm", "PARAPHRASE_BBM"),
    ("banque sur smartphone",
     "bbm", "PARAPHRASE_BBM"),

    ("je veux pas payer de frais de tenue de compte",
     "tarification", "PARAPHRASE_FRAIS"),
    ("combien ca coute d avoir un compte chez vous",
     "tarification", "PARAPHRASE_FRAIS"),
    ("les frais du compte cheque",
     "tarification", "PARAPHRASE_FRAIS"),

    # ═══ TYPO TESTS ═══
    ("comnet faire un paiament sans cotact",      # typos
     "sans_contact", "TYPO"),
    ("aplication moibil barid bank",               # typos
     "bbm", "TYPO"),
    ("cart guicet sans frais pour etduiant",       # typos
     "cartes_bancaires", "TYPO"),
    ("c koi le tox dendettament maxi",             # informal + typos
     "eligibilite_credit_complet", "TYPO"),
]


def run_benchmark():
    print("\n" + "="*70)
    print("RAG RETRIEVAL BENCHMARK — Al Barid Bank")
    print("="*70)

    # ── Load RAGEngine ──────────────────────────────────────────────
    t0 = time.time()
    print("\n[1/3] Chargement RAGEngine...", end=" ", flush=True)
    try:
        from core.rag_engine import RAGEngine
        rag = RAGEngine()
        n_chunks = rag.collection.count() if rag.collection else 0
        print(f"OK — {n_chunks} chunks dans la collection ({time.time()-t0:.1f}s)")
    except Exception as e:
        print(f"ERREUR : {e}")
        return

    if not rag.collection or n_chunks == 0:
        print("Collection vide — arrêt.")
        return

    # ── Count documents ─────────────────────────────────────────────
    docs_dir = rag.docs_dir
    n_docs = len([f for f in os.listdir(docs_dir) if f.endswith(('.md','.txt'))])
    print(f"[2/3] Documents indexés : {n_docs} fichiers, {n_chunks} chunks")
    print(f"      Modèle embedding  : paraphrase-multilingual-MiniLM-L12-v2")
    print(f"      Seuil similarité  : 0.40")
    print(f"      n_results par requête : 5 (top-5 chunks)")

    # ── Run tests ───────────────────────────────────────────────────
    print(f"\n[3/3] Exécution {len(TEST_CASES)} requêtes de test...\n")

    results = []
    category_stats = {}

    for query, expected_kw, category in TEST_CASES:
        try:
            r = rag.rechercher_avec_sources(query, n_resultats=5)
            conf      = r.get("confidence", 0)
            sources   = r.get("sources", [])
            low_conf  = r.get("low_conf", True)
            ctx       = r.get("contexte", "")

            # Check if expected document is in retrieved sources
            hit = any(expected_kw.lower() in s.lower() for s in sources)
            # Also check context text (source tag might differ from filename)
            if not hit and ctx:
                hit = expected_kw.lower() in ctx.lower()

            results.append({
                "query":    query,
                "expected": expected_kw,
                "category": category,
                "hit":      hit,
                "conf":     conf,
                "sources":  sources,
                "low_conf": low_conf,
            })

            # Track by category
            if category not in category_stats:
                category_stats[category] = {"total": 0, "hits": 0, "confs": []}
            category_stats[category]["total"] += 1
            category_stats[category]["hits"]  += 1 if hit else 0
            category_stats[category]["confs"].append(conf)

            # Print each result
            status = "OK" if hit else "FAIL"
            print(f"{status} [{category:20s}] conf={conf:.2f}  {query[:60]}")
            if not hit:
                print(f"  >> attendu '{expected_kw}' | trouve : {sources}")

        except Exception as e:
            print(f"  ERREUR pour '{query[:40]}': {e}")

    # ── Summary ─────────────────────────────────────────────────────
    total     = len(results)
    total_hit = sum(1 for r in results if r["hit"])
    accuracy  = total_hit / total * 100 if total > 0 else 0

    print("\n" + "="*70)
    print("RÉSULTATS GLOBAUX")
    print("="*70)
    print(f"  Total requêtes      : {total}")
    print(f"  Réussites (hit@5)   : {total_hit}")
    print(f"  Échecs              : {total - total_hit}")
    print(f"  Accuracy globale    : {accuracy:.1f}%")

    # Confidence distribution
    all_confs = [r["conf"] for r in results]
    avg_conf  = sum(all_confs) / len(all_confs) if all_confs else 0
    below_40  = sum(1 for c in all_confs if c < 0.40)
    below_50  = sum(1 for c in all_confs if c < 0.50)
    print(f"\n  Confiance moyenne   : {avg_conf:.2f}")
    print(f"  Scores < 0.40       : {below_40}/{total} ({below_40/total*100:.0f}%) -> keyword fallback")
    print(f"  Scores < 0.50       : {below_50}/{total} ({below_50/total*100:.0f}%) -> zone critique")

    print("\n" + "─"*70)
    print("RÉSULTATS PAR CATÉGORIE")
    print("─"*70)
    for cat, stat in sorted(category_stats.items()):
        n    = stat["total"]
        h    = stat["hits"]
        avg  = sum(stat["confs"]) / n if n > 0 else 0
        pct  = h / n * 100
        bar  = "#" * h + "." * (n - h)
        print(f"  {cat:25s} {bar:10s} {h}/{n} ({pct:5.0f}%)  avg_conf={avg:.2f}")

    print("\n" + "─"*70)
    print("REQUÊTES ÉCHOUÉES (conf < 0.40 OU mauvais doc)")
    print("─"*70)
    fails = [r for r in results if not r["hit"]]
    for r in fails:
        print(f"  [conf={r['conf']:.2f}] {r['query'][:65]}")
        print(f"          → attendu: {r['expected']} | sources: {r['sources']}")

    # ── Root cause analysis ─────────────────────────────────────────
    print("\n" + "─"*70)
    print("ANALYSE CAUSES RACINES")
    print("─"*70)

    # Check specifically the originally failing queries
    failing_orig = [r for r in results if r["category"] == "FAILING"]
    fail_orig_n  = sum(1 for r in failing_orig if not r["hit"])
    print(f"\n  Requêtes du rapport utilisateur : {fail_orig_n}/{len(failing_orig)} encore en échec")

    typo_results = [r for r in results if r["category"] == "TYPO"]
    typo_acc = sum(1 for r in typo_results if r["hit"]) / len(typo_results) * 100 if typo_results else 0
    print(f"  Tolérance aux fautes de frappe  : {typo_acc:.0f}%")

    para_results = [r for r in results if "PARAPHRASE" in r["category"]]
    para_acc = sum(1 for r in para_results if r["hit"]) / len(para_results) * 100 if para_results else 0
    print(f"  Résistance aux paraphrases       : {para_acc:.0f}%")

    darija_results = [r for r in results if any(
        kw in r["query"] for kw in ["bghit", "kifach", "nsit", "ana tamin", "nkheless"]
    )]
    if darija_results:
        darija_acc = sum(1 for r in darija_results if r["hit"]) / len(darija_results) * 100
        print(f"  Requêtes en darija               : {darija_acc:.0f}%")

    print("\n" + "═"*70)
    print("DIAGNOSTIC PIPELINE")
    print("═"*70)
    print("""
  1. SEUIL SIMILARITE (0.40)
     -> Si accuracy < 70% et avg_conf < 0.50 : seuil trop eleve OU
       modele inadapte pour requetes informelles

  2. n_results=5 TROP FAIBLE
     -> Avec 65 docs x ~8 chunks = ~520 chunks total
     -> Recuperer seulement 5 chunks risque de rater le bon document

  3. TITRE H1 SUPPRIME
     -> nettoyer_markdown() supprime '# BARID BANK MOBILE (BBM)'
     -> L'identifiant le plus fort du document disparait

  4. CHUNKING
     -> taille=300 mots : sections 'Synonymes' et 'Mots-cles RAG'
       tombent dans des chunks tardifs qui peuvent ne jamais etre
       dans le top-5

  5. PREPROCESSING REQUETE = AUCUN
     -> Pas de normalisation : fautes, abbreviations, darija passent brut
""")
    print("="*70)

    return accuracy


if __name__ == "__main__":
    acc = run_benchmark()
    sys.exit(0 if acc and acc >= 70 else 1)
