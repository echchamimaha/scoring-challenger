"""
diagnostic_chatbot.py
=====================
Lance depuis le dossier chatbot_abb/ :
    python diagnostic_chatbot.py

Teste chaque composant du chatbot dans l'ordre et indique exactement
où ça casse. Montre la sortie à Claude pour avoir le fix précis.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK  = "✅"
WARN = "⚠️ "
FAIL = "❌"
SEP  = "─" * 60

def titre(s): print(f"\n{SEP}\n{s}\n{SEP}")

# ══════════════════════════════════════════════════════════════════
# TEST 1 — Clé API Groq
# ══════════════════════════════════════════════════════════════════
titre("TEST 1 — Clé API Groq")
api_key = os.environ.get("GROQ_API_KEY", "")

# Essai depuis secrets.toml
if not api_key:
    try:
        import tomllib
        with open(".streamlit/secrets.toml", "rb") as f:
            secrets = tomllib.load(f)
        api_key = secrets.get("GROQ_API_KEY", "")
        if api_key:
            print(f"{OK} secrets.toml trouvé, clé présente")
    except FileNotFoundError:
        print(f"{FAIL} .streamlit/secrets.toml INTROUVABLE")
        print("   → Crée le fichier .streamlit/secrets.toml avec :")
        print('   GROQ_API_KEY = "gsk_xxxxxxxxxxxxxxxxxxxx"')
    except Exception as e:
        print(f"{WARN} Erreur lecture secrets.toml : {e}")

if not api_key:
    try:
        import tomllib
        with open(".streamlit/secrets.toml", "rb") as f:
            secrets = tomllib.load(f)
        api_key = secrets.get("GROQ_API_KEY", "")
    except Exception:
        pass

if not api_key:
    print(f"{FAIL} GROQ_API_KEY VIDE — C'EST PROBABLEMENT LE BUG PRINCIPAL")
    print("   Sans clé API, Groq retourne None → fallback générique")
else:
    print(f"{OK} Clé API trouvée : {api_key[:12]}...")

# ══════════════════════════════════════════════════════════════════
# TEST 2 — Groq répond-il vraiment ?
# ══════════════════════════════════════════════════════════════════
titre("TEST 2 — Appel Groq réel")
if api_key:
    try:
        import httpx
        resp = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
            json={"model": "llama-3.3-70b-versatile",
                  "messages": [{"role":"user","content":"Dis juste 'ok' en 2 mots."}],
                  "max_tokens": 20},
            timeout=15,
        )
        data = resp.json()
        if "choices" in data:
            rep = data["choices"][0]["message"]["content"]
            print(f"{OK} Groq répond : '{rep.strip()}'")
        elif "error" in data:
            print(f"{FAIL} Groq erreur : {data['error']}")
    except httpx.ConnectTimeout:
        print(f"{FAIL} Timeout — pas de connexion internet ou Groq indisponible")
    except Exception as e:
        print(f"{FAIL} Exception : {e}")
else:
    print(f"{WARN} Skippé (pas de clé API)")

# ══════════════════════════════════════════════════════════════════
# TEST 3 — RAG : rag_db existe et a des documents ?
# ══════════════════════════════════════════════════════════════════
titre("TEST 3 — Base RAG (rag_db/)")
rag_db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rag_db")
if os.path.exists(rag_db_path):
    fichiers = os.listdir(rag_db_path)
    print(f"{OK} Dossier rag_db/ existe : {len(fichiers)} fichier(s)")
    print(f"   Contenu : {fichiers[:5]}")
else:
    print(f"{FAIL} rag_db/ INTROUVABLE")
    print("   → Le RAG n'a jamais été construit. Exécute :")
    print("   python -c \"from core.rag_engine import RAGEngine; RAGEngine()\"")

# ══════════════════════════════════════════════════════════════════
# TEST 4 — RAG : recherche effective
# ══════════════════════════════════════════════════════════════════
titre("TEST 4 — Recherche RAG sur 'ouvrir un compte'")
try:
    from core.rag_engine import RAGEngine
    rag = RAGEngine()
    try:
        result = rag.rechercher_avec_sources("comment ouvrir un compte", n_resultats=2)
        ctx   = result.get("contexte", "")
        conf  = result.get("low_conf", False)
        if ctx and len(ctx.strip()) > 20:
            print(f"{OK} RAG trouve du contexte ({len(ctx)} chars)")
            print(f"   low_conf={conf}")
            print(f"   Extrait : {ctx[:150]}...")
        else:
            print(f"{WARN} RAG retourne contexte VIDE ou très court")
            print("   → rag_docs/ ne contient pas d'info sur l'ouverture de compte")
            print("   → Ajoute un doc dans rag_docs/ et reconstruit le RAG")
    except AttributeError:
        ctx = rag.rechercher("comment ouvrir un compte")
        if ctx and len(ctx) > 20:
            print(f"{OK} RAG (ancienne API) trouve : {ctx[:120]}...")
        else:
            print(f"{WARN} RAG retourne vide")
except ImportError as e:
    print(f"{FAIL} Impossible d'importer RAGEngine : {e}")
except Exception as e:
    print(f"{FAIL} Erreur RAG : {e}")

# ══════════════════════════════════════════════════════════════════
# TEST 5 — Fallback engine : que répond-il ?
# ══════════════════════════════════════════════════════════════════
titre("TEST 5 — Fallback engine sur 'comment ouvrir un compte'")
try:
    from core.fallback_engine import FallbackEngine
    fb = FallbackEngine()
    rep = fb.generer_reponse(
        message="comment ouvrir un compte",
        decision="ACCORD",
        variables_critiques=[],
        client_data={},
        documents_requis={"tous": []},
        langue_override="fr",
    )
    print(f"Réponse fallback : '{rep[:200]}'")
    if "préciser" in rep.lower() or "accompagner" in rep.lower():
        print(f"{WARN} → C'est bien LA réponse générique que tu vois dans le chat")
        print("   → Le fallback n'a pas d'intent 'ouverture compte'")
except Exception as e:
    print(f"{FAIL} Erreur fallback : {e}")

# ══════════════════════════════════════════════════════════════════
# TEST 6 — Détection langue
# ══════════════════════════════════════════════════════════════════
titre("TEST 6 — Détection langue")
try:
    from core.detecter_langue import detecter_langue_chat
    tests = [
        ("3lach refusa liya", "darija"),
        ("kifach bb+",        "darija"),
        ("why refused",       "en"),
        ("pourquoi refus",    "fr"),
    ]
    for msg, expected in tests:
        got = detecter_langue_chat(msg)
        icon = OK if got == expected else FAIL
        print(f"{icon} '{msg}' → {got} (attendu: {expected})")
except ImportError:
    print(f"{FAIL} detecter_langue.py pas encore placé dans core/")

# ══════════════════════════════════════════════════════════════════
# RÉSUMÉ
# ══════════════════════════════════════════════════════════════════
titre("RÉSUMÉ — montre ce résultat à Claude")
print("""
Ce diagnostic montre exactement où ça casse.
Copie-colle tout le résultat dans le chat pour que Claude te donne le fix exact.
""")