# TETT.PY
import sys
sys.path.insert(0, '.')

from core.groq_api import repondre

result = repondre(
    message="que faire pour améliorer mon dossier ?",
    historique=[],
    decision="REFUSE",
    client_data={"revenu_mensuel_MAD": 5000, "taux_endettement": 41.7},
)

print("Source:", result.get("source") if result else "NONE")
print("Réponse:", result.get("reponse")[:200] if result else "NONE")