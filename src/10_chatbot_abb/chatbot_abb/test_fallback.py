"""
test_fallback.py — Test complet du moteur local intelligent
Lance : python test_fallback.py
        (depuis src/10_chatbot_abb/chatbot_abb/)
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.fallback_engine import FallbackEngine, detecter_langue, classifier_intention

engine = FallbackEngine()

# ══════════════════════════════════════════════════════════════════
# DOSSIERS DE TEST — 3 profils réels
# ══════════════════════════════════════════════════════════════════

# Profil ALERTE — taux endettement élevé
CLIENT_ALERTE = {
    'montant_credit_mad':   150000,
    'revenu_mensuel_MAD':   6500,
    'mensualite_estimee':   3000,
    'taux_endettement':     0.46,
    'reste_a_vivre':        3500,
    'duree_credit_mois':    60,
    'age_ans':              38,
    'age_fin_credit':       43,
    'type_credit':          'consommation',
}
VARS_ALERTE = [
    {'feature': 'taux_endettement',      'shap_value': +0.32, 'direction': 'RISQUE'},
    {'feature': 'anciennete_emploi_ans', 'shap_value': +0.18, 'direction': 'RISQUE'},
    {'feature': 'EXT_SOURCE_MEAN',       'shap_value': -0.41, 'direction': 'PROTECTEUR'},
]
DOCS_ALERTE = {
    'base': ['CIN recto-verso','3 bulletins salaire',
             'Attestation travail','Relevés 3 mois'],
    'specifiques': ['Justificatifs revenus complémentaires',
                    'Contrat CDI + attestation travail'],
    'tous': [],
}

# Profil REFUS — âge fin crédit dépassé
CLIENT_REFUS = {
    'montant_credit_mad':   500000,
    'revenu_mensuel_MAD':   9000,
    'mensualite_estimee':   2083,
    'taux_endettement':     0.23,
    'reste_a_vivre':        6917,
    'duree_credit_mois':    240,
    'age_ans':              45,
    'age_fin_credit':       65,
    'type_credit':          'immobilier',
}
VARS_REFUS = [
    {'feature': 'age_ans',         'shap_value': +0.28, 'direction': 'RISQUE'},
    {'feature': 'duree_credit_mois','shap_value': +0.21,'direction': 'RISQUE'},
    {'feature': 'EXT_SOURCE_MEAN', 'shap_value': -0.35, 'direction': 'PROTECTEUR'},
]

# Profil ACCORD
CLIENT_ACCORD = {
    'montant_credit_mad':   300000,
    'revenu_mensuel_MAD':   12000,
    'mensualite_estimee':   2083,
    'taux_endettement':     0.17,
    'reste_a_vivre':        9917,
    'duree_credit_mois':    144,
    'age_ans':              35,
    'age_fin_credit':       47,
    'type_credit':          'immobilier',
}
VARS_ACCORD = [
    {'feature': 'EXT_SOURCE_MEAN',       'shap_value': -0.52, 'direction': 'PROTECTEUR'},
    {'feature': 'anciennete_emploi_ans', 'shap_value': -0.23, 'direction': 'PROTECTEUR'},
    {'feature': 'taux_endettement',      'shap_value': -0.18, 'direction': 'PROTECTEUR'},
]

# ══════════════════════════════════════════════════════════════════
# HELPER AFFICHAGE
# ══════════════════════════════════════════════════════════════════
W = 62

def sep(c='═'): print(c * W)
def section(t): print(f"\n{'─'*W}\n  {t}\n{'─'*W}")

def test_message(msg, decision, client, vars_crit, docs, attendu_intent, attendu_langue):
    langue  = detecter_langue(msg)
    intent  = classifier_intention(msg)
    reponse = engine.generer_reponse(
        message             = msg,
        decision            = decision,
        variables_critiques = vars_crit,
        client_data         = client,
        documents_requis    = docs,
    )
    ok_l = langue == attendu_langue
    ok_i = intent == attendu_intent or attendu_intent == '*'

    print(f"  Msg     : {msg[:55]}")
    print(f"  Langue  : {langue:<10} {'[OK]' if ok_l else f'[!!] attendu={attendu_langue}'}")
    print(f"  Intent  : {intent:<20} {'[OK]' if ok_i else f'[!!] attendu={attendu_intent}'}")
    print(f"  Réponse : {reponse[:120]}{'...' if len(reponse)>120 else ''}")
    return ok_l and ok_i


# ══════════════════════════════════════════════════════════════════
# SUITE DE TESTS
# ══════════════════════════════════════════════════════════════════
sep()
print("  TEST FALLBACK ENGINE — AL BARID BANK")
print("  Moteur local intelligent SHAP+RAG+Templates")
sep()

resultats = []

# ── BLOC 1 : Détection langue ─────────────────────────────────────
section("BLOC 1 — Détection langue")

tests_langue = [
    ("pourquoi vous avez refusé mon dossier ?",    'fr'),
    ("quels documents dois-je fournir ?",           'fr'),
    ("est-ce que je peux réduire le montant ?",     'fr'),
    ("3lach ma3tiwnilich l-credit ?",               'darija'),
    ("wach kayn chi solution okhra ?",              'darija'),
    ("what documents do i need?",                   'en'),
    ("how long will it take?",                      'en'),
    ("كيف يمكنني تحسين ملفي؟",                     'ar'),
    ("لماذا رُفض طلبي؟",                            'ar'),
]

for msg, attendu in tests_langue:
    langue = detecter_langue(msg)
    ok = langue == attendu
    statut = '[OK]' if ok else f'[!!] attendu={attendu}'
    print(f"  {statut:<22} {langue:<10} | {msg[:45]}")
    resultats.append(ok)

# ── BLOC 2 : Classification intention ────────────────────────────
section("BLOC 2 — Classification intention")

tests_intent = [
    ("pourquoi vous avez refusé mon dossier ?",    'explication'),
    ("3lach ma3tiwnilich ?",                        'explication'),
    ("quels documents dois-je fournir ?",           'document'),
    ("what documents do i need?",                   'document'),
    ("est-ce que je peux réduire le montant ?",     'simulation'),
    ("combien de temps pour avoir une réponse ?",   'delai'),
    ("je voudrais être rappelé par téléphone",      'rappel'),
    ("j'ai uploadé mon bulletin de salaire",        'upload_confirm'),
    ("j'ai envoyé mon relevé de compte",            'upload_confirm'),
    ("voici mon attestation de travail",            'upload_confirm'),
    ("j'ai déposé mon CIN",                         'upload_confirm'),
]

for msg, attendu in tests_intent:
    intent = classifier_intention(msg)
    ok = intent == attendu
    statut = '[OK]' if ok else f'[!!] attendu={attendu}'
    print(f"  {statut:<22} {intent:<22} | {msg[:40]}")
    resultats.append(ok)

# ── BLOC 3 : Réponses personnalisées ALERTE ───────────────────────
section("BLOC 3 — Réponses personnalisées — Profil ALERTE")

tests_alerte = [
    ("pourquoi mon dossier est en examen ?",
     'ALERTE', 'explication', 'fr'),
    ("quels documents dois-je apporter ?",
     'ALERTE', 'document',    'fr'),
    ("est-ce que je peux réduire le montant ?",
     'ALERTE', 'simulation',  'fr'),
    ("combien de temps pour avoir une réponse ?",
     'ALERTE', 'delai',       'fr'),
    ("je voudrais être rappelé",
     'ALERTE', 'rappel',      'fr'),
    ("j'ai uploadé mon attestation de travail",
     'ALERTE', 'upload_confirm','fr'),
    ("3lach ma3tiwnilich l-credit ?",
     'ALERTE', 'explication', 'darija'),
    ("wra9 ach khassni njib ?",
     'ALERTE', 'document',    'darija'),
    ("what documents do i need?",
     'ALERTE', 'document',    'en'),
]

for msg, decision, exp_intent, exp_lang in tests_alerte:
    print()
    ok = test_message(msg, decision, CLIENT_ALERTE,
                      VARS_ALERTE, DOCS_ALERTE,
                      exp_intent, exp_lang)
    resultats.append(ok)

# ── BLOC 4 : Réponses REFUS ───────────────────────────────────────
section("BLOC 4 — Réponses personnalisées — Profil REFUS")

tests_refus = [
    ("pourquoi suis-je refusé ?",    'REFUSE', 'explication', 'fr'),
    ("puis-je changer la durée ?",   'REFUSE', 'simulation',  'fr'),
]
for msg, decision, exp_intent, exp_lang in tests_refus:
    print()
    ok = test_message(msg, decision, CLIENT_REFUS,
                      VARS_REFUS, {'base':[],'specifiques':[],'tous':[]},
                      exp_intent, exp_lang)
    resultats.append(ok)

# ── BLOC 5 : Réponses ACCORD ──────────────────────────────────────
section("BLOC 5 — Réponses personnalisées — Profil ACCORD")

tests_accord = [
    ("quels documents apporter en agence ?", 'ACCORD', 'document', 'fr'),
    ("félicitations ! quelle est la suite ?", 'ACCORD', '*',        'fr'),
]
for msg, decision, exp_intent, exp_lang in tests_accord:
    print()
    ok = test_message(msg, decision, CLIENT_ACCORD,
                      VARS_ACCORD, {'base':[],'specifiques':[],'tous':[]},
                      exp_intent, exp_lang)
    resultats.append(ok)

# ══════════════════════════════════════════════════════════════════
# SCORE FINAL
# ══════════════════════════════════════════════════════════════════
sep()
n_ok    = sum(resultats)
n_total = len(resultats)
taux    = n_ok / n_total * 100

print(f"\n  SCORE FINAL : {n_ok}/{n_total} tests passés ({taux:.0f}%)")

if taux == 100:
    print("  [OK] Fallback engine opérationnel à 100%")
elif taux >= 80:
    print("  [>>] Bon niveau — quelques cas limites à surveiller")
else:
    print("  [!!] Des corrections sont nécessaires")

sep()