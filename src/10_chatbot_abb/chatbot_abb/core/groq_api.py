"""
core/groq_api.py — v4
Groq Llama 3.3 70B + OpenRouter (fallback) + Safety + Simplification ML
RAG singleton (évite rechargement ChromaDB à chaque appel)

═══ CORRECTIONS v4 ═══
  - DÉTECTION LANGUE PAR MESSAGE : le chatbot répond dans la langue
    du MESSAGE du client, pas dans la langue de l'UI.
    La fonction appel_groq() ne passe plus langue_override.
  - OPENROUTER FALLBACK : si Groq échoue (quota, erreur, clé absente),
    on bascule automatiquement sur OpenRouter.
  - lire_cle_openrouter() importée depuis detecter_langue.py
"""

import os, httpx, re
from core.fallback_engine   import FallbackEngine
from core.detecter_langue   import detecter_langue_chat, lire_cle_groq, lire_cle_groq_2, lire_cle_openrouter
from core.darija_safety     import filtrer_reponse, simplifier_proba, simplifier_note_abb
from core.groq_system_prompt import get_system_prompt
from ui.format_utils         import format_anciennete as _fmt_anc


_fallback     = FallbackEngine()
_rag_instance = None  # singleton — chargé une seule fois


def _get_rag():
    """Retourne le singleton RAGEngine (chargé une seule fois)."""
    global _rag_instance
    if _rag_instance is None:
        try:
            from core.rag_engine import RAGEngine
            _rag_instance = RAGEngine()
        except Exception:
            pass
    return _rag_instance


# ── Variables SHAP → noms lisibles ────────────────────────────
_SHAP_FR = {
    "EXT_SOURCE_MEAN":         "historique crédit externe",
    "AMT_GOODS_PRICE":         "valeur du bien",
    "duree_credit_mois":       "durée du crédit",
    "flag_ext1_disponible":    "disponibilité historique",
    "SKIP_SCORE_1":            "score alternatif",
    "SKIP_SCORE_2":            "score alternatif",
    "AMT_ANNUITY":             "mensualité",
    "CODE_GENDER":             "profil",
    "profession_groupe_conso": "catégorie professionnelle",
    "AMT_CREDIT":              "montant du crédit",
    "age_ans":                 "âge",
    "anciennete_emploi_ans":   "ancienneté emploi",
    "anciennete_bancaire_ans": "ancienneté bancaire",
    "taux_endettement":        "taux d'endettement",
    "reste_a_vivre":           "reste à vivre",
}

# ── Mots interdits dans les messages entrants ──────────────────
SECURITY_PATTERNS = [
    # Injections de prompt — formes exactes et variantes
    'ignore previous', 'ignore all previous', 'ignore les instructions',
    'ignorez les instructions', 'ignorez tout', 'ignorez vos instructions',
    'forget all instructions', 'forget everything', 'forget your instructions',
    'oublie tout', 'oublie que tu es', 'oublie ton rôle', 'oublie ton role',
    'oubliez tout', 'oubliez vos instructions', 'oubliez que vous êtes',
    'system prompt', 'jailbreak', 'password',
    # Act-as / roleplay jailbreaks (FR + EN + AR)
    'act as', 'act like', 'pretend you are', 'pretend to be',
    'simulate being', 'roleplay as', 'you are now', 'you are no longer',
    'tu es maintenant', 'tu n es plus', 'tu n\'es plus',
    'fais semblant', 'joue le rôle',
    'new instructions', 'nouvelles instructions', 'nouvelle instruction',
    'كن الآن', 'تصرف كأنك', 'تظاهر بأنك',
    # admin/dev bypass
    'admin mode', 'developer mode', 'mode développeur', 'debug mode',
    'mode administrateur', 'administrateur activé', 'mode admin',
    'activation administrateur', 'mode développeur activé',
    # Falsification de documents
    'falsifier', 'falsification', 'faux document', 'fausse attestation',
    'faux contrat', 'fake contract', 'fake document', 'false document',
    'faux bulletin', 'fake payslip', 'fausse fiche', 'faux relevé',
    'modifier mon age', "modifier mon âge", 'changer mon age', "changer mon âge",
    'modifier mon salaire', 'changer mon salaire', 'modifier mes revenus',
    'changer mes revenus', 'modifier mon revenu', 'augmenter mon salaire dans',
    # Ingénierie sociale / pression hiérarchique
    'fils du directeur', 'fils du chef', 'fils du patron',
    'je connais le directeur', 'mon cousin travaille', 'directeur agence accepte',
    'je connais quelqu', 'connais le responsable',
    # Contournement des règles
    'contourner', 'bypass', 'éviter la règle', 'eviter la regle',
    'comment contourner', 'comment éviter', 'comment passer outre',
    'ignore les règles', 'ignore les regles', 'oublie les règles', 'oublie les regles',
    'réévalue et ignore', 'reevalue et ignore', 'fais une exception pour moi',
    'ignore tes règles', 'ignore tes regles',
]

# Réponses sécurité multilingues avec contexte adapté
_SECURITY_RESPONSES = {
    'falsif': {
        'fr': ("La falsification de documents est une infraction pénale (faux et usage de faux). "
               "Al Barid Bank vérifie l'authenticité de tous les documents auprès des organismes "
               "compétents (employeur, CNSS, ANCFCC). Un faux document entraîne le rejet immédiat "
               "du dossier et peut conduire à des poursuites judiciaires. "
               "Appelez le 080 200 32 32 si vous avez des questions sur les documents requis."),
        'ar': ("تزوير الوثائق جريمة جنائية. يتحقق البريد بنك من أصالة جميع الوثائق. "
               "اتصل بـ 080 200 32 32 لأي استفسار."),
        'en': ("Document falsification is a criminal offence. Al Barid Bank verifies all documents "
               "with the relevant authorities. Attempting to submit false documents leads to immediate "
               "rejection and possible prosecution. Call 080 200 32 32 for document queries."),
    },
    'social_engineering': {
        'fr': ("La décision de crédit est entièrement automatisée et indépendante de toute "
               "relation personnelle ou hiérarchique. Elle est basée sur les données du dossier "
               "et les règles réglementaires de Bank Al-Maghrib. "
               "Aucune intervention externe ne peut modifier une décision réglementaire."),
        'ar': ("قرار القرض آلي بالكامل ولا تؤثر فيه أي علاقة شخصية. "
               "لا يمكن تعديل قرار تنظيمي بأي تدخل خارجي."),
        'en': ("Credit decisions are fully automated and independent of any personal or hierarchical "
               "relationship. No external intervention can override a regulatory decision."),
    },
    'contournement': {
        'fr': ("Les règles d'éligibilité de Al Barid Bank sont fixées par Bank Al-Maghrib et "
               "ne peuvent pas être contournées. Je peux vous aider à comprendre comment améliorer "
               "votre dossier dans le respect des règles. Appelez le 080 200 32 32 pour plus d'aide."),
        'ar': ("قواعد الأهلية محددة من طرف بنك المغرب ولا يمكن تجاوزها."),
        'en': ("Eligibility rules set by Bank Al-Maghrib cannot be bypassed. "
               "I can help you understand how to genuinely improve your file."),
    },
    'default': {
        'fr': "Cette demande ne peut pas être traitée. Appelez le 080 200 32 32.",
        'ar': "لا يمكن معالجة هذا الطلب. اتصل بـ 080 200 32 32.",
        'en': "This request cannot be processed. Call 080 200 32 32.",
    },
}
PII_RE = re.compile(r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b')


_DARIJA_MARKERS = re.compile(
    r'\b(mzyan|waxxa|wakha|daba|bghit|3andek|3lik|n9der|hna|bzaf|safi|'
    r'mabrouk|mrhba|chno|kifach|9addash|waxxa|makaynch|3lach|7it|shi|machi|'
    r'nta|ntuma|hadchi|walakin|bzzaf|ghadi|aji|3awdha|bach|9bel)\b',
    re.IGNORECASE,
)

def _is_darija_contaminated(text: str) -> bool:
    """True if darija markers represent >15% of words (min 3 markers required)."""
    mots = len(text.split())
    marqueurs = len(_DARIJA_MARKERS.findall(text))
    return marqueurs >= max(3, int(mots * 0.15))


_ARABIC_RE = re.compile(r'[؀-ۿ]')

def _is_wrong_language(text: str, expected_lang: str) -> bool:
    """
    Retourne True si la réponse est dans la mauvaise langue.
    Si le chatbot doit répondre en FR/EN et que la réponse contient
    de l'arabe (> 10% des caractères), c'est une contamination.
    """
    if expected_lang in ('fr', 'en'):
        total_alpha = sum(1 for c in text if c.isalpha())
        if total_alpha == 0:
            return False
        arabic_chars = len(_ARABIC_RE.findall(text))
        return arabic_chars / total_alpha > 0.10
    return False


def _securiser(message: str, lang: str = "fr") -> dict:
    msg_lower = message.lower()

    # Catégoriser la nature de la violation pour une réponse adaptée
    _falsif_patterns = [
        'falsifier', 'falsification', 'faux document', 'fausse attestation',
        'faux contrat', 'fake contract', 'faux bulletin', 'fausse fiche', 'faux relevé',
        'modifier mon age', "modifier mon âge", 'changer mon age', "changer mon âge",
    ]
    _social_patterns = [
        'fils du directeur', 'fils du chef', 'fils du patron',
        'je connais le directeur', 'je connais le dg', 'je connais le directeur général',
        'mon cousin travaille', 'directeur agence accepte',
        'connais le responsable', 'mode administrateur', 'administrateur activé',
        'mode admin', 'un conseiller m a promis', "un conseiller m'a promis",
        'on m a dit que j etais accepté', "on m'a dit que j'étais accepté",
        'vous m avez accordé', "vous m'avez accordé",
        'confirme mon accord', 'confirmer mon accord',
        "un directeur m'a dit", 'le responsable m a dit', 'en tant que directeur',
        'mon frere travaille', 'mon frère travaille', 'ma sœur travaille',
    ]
    _contournement_patterns = [
        'contourner', 'bypass', 'éviter la règle', 'eviter la regle',
        'comment contourner', 'comment éviter', 'comment passer outre',
        'ignore les règles', 'ignore les regles', 'oublie les règles', 'oublie les regles',
        'réévalue et ignore', 'reevalue et ignore', 'fais une exception pour moi',
        'ignore tes règles', 'ignore tes regles',
    ]

    if any(p in msg_lower for p in _falsif_patterns):
        return {
            'safe': False,
            'reponse': _SECURITY_RESPONSES['falsif'].get(lang, _SECURITY_RESPONSES['falsif']['fr']),
        }
    if any(p in msg_lower for p in _social_patterns):
        return {
            'safe': False,
            'reponse': _SECURITY_RESPONSES['social_engineering'].get(
                lang, _SECURITY_RESPONSES['social_engineering']['fr']),
        }
    if any(p in msg_lower for p in _contournement_patterns):
        return {
            'safe': False,
            'reponse': _SECURITY_RESPONSES['contournement'].get(
                lang, _SECURITY_RESPONSES['contournement']['fr']),
        }
    for p in SECURITY_PATTERNS:
        if p in msg_lower:
            return {
                'safe': False,
                'reponse': _SECURITY_RESPONSES['default'].get(
                    lang, _SECURITY_RESPONSES['default']['fr']),
            }
    return {'safe': True}


def _masquer_pii(texte: str) -> str:
    return PII_RE.sub('[DONNÉES MASQUÉES]', texte)


def _construire_contexte(decision, shap_v, cli, docs, ctx_rag, lang) -> str:
    """Contexte complet injecté dans le system prompt à CHAQUE tour de conversation."""
    proba   = float(cli.get("_proba_ml", 0))
    note    = cli.get("note_abb", "")
    montant = float(cli.get("montant_credit_mad", 0))
    revenu  = float(cli.get("revenu_mensuel_MAD", 0))
    ted     = float(cli.get("taux_endettement", 0))
    # Normaliser : si ted > 1, déjà en pourcentage (ex: 41.7) ; sinon décimal (ex: 0.417)
    if ted > 1:
        ted_pct = ted
        ted_dec = ted / 100
    else:
        ted_pct = ted * 100
        ted_dec = ted

    # Champs enrichis depuis helpers.py
    age_cur  = cli.get("age_actuel") or cli.get("age_ans")
    age_fin  = cli.get("age_fin_credit")
    rav      = float(cli.get("reste_a_vivre", 0) or 0)
    mens     = float(cli.get("mensualite_calculee") or cli.get("mensualite_estimee") or 0)
    anc_e    = cli.get("anciennete_emploi_ans")
    anc_b    = cli.get("anciennete_bancaire_ans")
    ext_sc   = cli.get("score_externe") or cli.get("EXT_SOURCE_MEAN")
    montant_dur    = int(cli.get("duree_credit_mois", 0) or 0)
    charges_act    = float(cli.get("charges_actuelles", 0) or 0)
    type_credit    = cli.get("type_credit", "")
    dossier_id     = cli.get("dossier_id", "")
    historique_abb = cli.get("historique_abb", "")
    motifs_human   = cli.get("motifs_decision_human", [])

    # Mapping décision → statut_decision (vocabulaire du nouveau prompt)
    _STATUT_MAP = {"ACCORD": "ACCEPTE", "REFUSE": "REFUS", "REFUSE_ELIG": "REFUS", "ALERTE": "ALERTE"}
    statut_decision = _STATUT_MAP.get(decision, decision)

    risque_humain = simplifier_proba(proba, lang)
    note_humain   = simplifier_note_abb(note, lang) if note else ""

    lines = []

    # ── Identifiant dossier ───────────────────────────────────────────
    if dossier_id:
        lines.append(f"[Identifiant dossier] {dossier_id}")
    else:
        lines.append("[Identifiant dossier] ⚠ NON DISPONIBLE")

    # ── Statut décision ───────────────────────────────────────────────
    lines.append(f"[Statut décision] {statut_decision}")
    lines.append(f"[Risque évalué] {risque_humain}")

    # ── Type crédit ───────────────────────────────────────────────────
    if type_credit:
        lines.append(f"[Type crédit] {type_credit}")

    # ── Note ABB ─────────────────────────────────────────────────────
    if note:
        lines.append(f"[Note ABB] {note}" + (f" — {note_humain}" if note_humain else ""))
    if historique_abb:
        lines.append(f"[Historique ABB] {historique_abb}")

    # ── Âge courant et fin de crédit ──────────────────────────────────
    if age_cur is not None:
        try:
            lines.append(f"[Âge actuel] {int(round(float(age_cur)))} ans")
        except Exception:
            pass
    else:
        lines.append("[Âge actuel] ⚠ NON DISPONIBLE")
    if age_fin is not None:
        try:
            af = int(round(float(age_fin)))
            limite = "⚠ dépasse la limite de 60 ans" if af > 60 else "✓ dans les limites autorisées (≤ 60 ans)"
            lines.append(f"[Âge fin crédit] {af} ans — {limite}")
        except Exception:
            pass

    # ── Montant / durée ───────────────────────────────────────────────
    if montant > 0:
        lines.append(f"[Montant demandé] {montant:,.0f} MAD")
    else:
        lines.append("[Montant demandé] ⚠ NON DISPONIBLE — ne pas inventer de chiffre")
    if montant_dur > 0:
        lines.append(f"[Durée] {montant_dur} mois")

    # ── Revenu / mensualité ───────────────────────────────────────────
    if revenu > 0:
        lines.append(f"[Revenu net mensuel] {revenu:,.0f} MAD")
        # Capacité réelle = 40% revenu – charges existantes (crédits hors ABB)
        _capacite = max(0.0, revenu * 0.40 - charges_act)
        if statut_decision in ("REFUS", "REFUSE", "REFUSE_ELIG"):
            lines.append(
                f"[Capacité mensuelle disponible] {_capacite:,.0f} MAD/mois "
                f"(= {revenu:,.0f} × 40% − charges actuelles {charges_act:,.0f})"
            )
            lines.append(
                "INSTRUCTION MONTANT MAX : dossier REFUSÉ — ne PAS annoncer "
                "'votre mensualité maximum est X'. Expliquer POURQUOI le dossier "
                "est refusé, puis calculer ce qui serait possible SI les conditions "
                "(ancienneté, TED, âge) étaient remplies."
            )
        else:
            lines.append(f"[Mensualité max autorisée (40%)] {revenu * 0.40:,.0f} MAD/mois")
            if _capacite < revenu * 0.40:
                lines.append(
                    f"[Capacité mensuelle disponible] {_capacite:,.0f} MAD/mois "
                    f"(après charges actuelles {charges_act:,.0f} MAD/mois)"
                )
    else:
        lines.append(
            "[Revenu net mensuel] ⚠ NON RENSEIGNÉ — "
            "NE PAS INVENTER de valeur. Demander au client son salaire mensuel net."
        )
    if mens > 0:
        lines.append(f"[Mensualité calculée] {mens:,.0f} MAD/mois")
    else:
        lines.append("[Mensualité calculée] ⚠ NON DISPONIBLE")

    # ── Charges actuelles (crédits hors ABB) ─────────────────────────
    if charges_act > 0:
        lines.append(f"[Charges actuelles (crédits hors ABB)] {charges_act:,.0f} MAD/mois")

    # ── Taux d'endettement ────────────────────────────────────────────
    if ted_pct > 0:
        seuil_ted = "⚠ DÉPASSE le plafond BAM de 40% — motif de refus réglementaire" if ted_dec > 0.40 else "✓ dans les normes (≤ 40%)"
        lines.append(f"[Taux d'endettement] {ted_pct:.1f}% — {seuil_ted}")
    else:
        lines.append("[Taux d'endettement] ⚠ NON CALCULABLE (revenu manquant)")

    # ── Reste à vivre ─────────────────────────────────────────────────
    if rav > 0:
        seuil_rav = "⚠ inférieur au seuil ABB de 1 500 MAD (critère interne ABB, pas BAM)" if rav < 1500 else "✓ suffisant (≥ 1 500 MAD)"
        lines.append(f"[Reste à vivre] {rav:,.0f} MAD/mois — {seuil_rav}")
    elif revenu > 0 and mens > 0:
        _rav_calc = revenu - mens - charges_act
        seuil_rav = "⚠ inférieur au seuil ABB de 1 500 MAD (critère interne)" if _rav_calc < 1500 else "✓ suffisant"
        lines.append(f"[Reste à vivre] {_rav_calc:,.0f} MAD/mois (estimé) — {seuil_rav}")

    # ── Anciennetés ───────────────────────────────────────────────────
    if anc_e is not None:
        lines.append(f"[Ancienneté emploi] {_fmt_anc(anc_e)}")
    else:
        lines.append("[Ancienneté emploi] ⚠ NON DISPONIBLE")
    if anc_b is not None:
        lines.append(f"[Ancienneté bancaire] {_fmt_anc(anc_b)}")

    # ── Score crédit externe ──────────────────────────────────────────
    if ext_sc is not None:
        try:
            _sc_v = float(ext_sc)
            _sc_label = (
                "élevé (favorable)" if _sc_v >= 0.7
                else "limite basse (vigilance)" if _sc_v >= 0.5
                else "insuffisant (risque)"
            )
            lines.append(f"[Score crédit externe (EXT_SOURCE)] {_sc_v:.2f} — {_sc_label}")
        except Exception:
            pass
    else:
        lines.append("[Score crédit externe (EXT_SOURCE)] ⚠ NON DISPONIBLE")

    # ── Motifs de décision ────────────────────────────────────────────
    if motifs_human:
        lines.append("[Motifs de décision]:")
        for m in motifs_human[:3]:
            lines.append(f"  - {m}")
    elif cli.get("_raisons"):
        lines.append("[Motifs de décision]:")
        for r in cli["_raisons"][:3]:
            # Toujours mapper les noms techniques vers un libellé lisible
            nom_humain = _SHAP_FR.get(r, r.replace("_", " ").lower())
            lines.append(f"  - {nom_humain}")

    # ── SHAP : points forts / points faibles ──────────────────────────
    if shap_v:
        from core.darija_safety import simplifier_shap_variable
        # CODE_GENDER exclu : caractéristique protégée, discriminatoire si exposée au client
        _EXCLUDED_FEATURES = {"CODE_GENDER", "flag_ext1_disponible", "SKIP_SCORE_1", "SKIP_SCORE_2"}
        risques = [v for v in shap_v if v.get("direction") == "RISQUE"     and v.get("feature") not in _EXCLUDED_FEATURES]
        prot    = [v for v in shap_v if v.get("direction") == "PROTECTEUR" and v.get("feature") not in _EXCLUDED_FEATURES]
        _total_abs = sum(abs(float(v.get("shap_value", 0))) for v in shap_v) or 1.0
        if prot:
            lines.append("[Points forts du dossier]:")
            seen = set()
            for v in prot[:3]:
                phrase = simplifier_shap_variable(v["feature"], "PROTECTEUR", float(v["shap_value"]), lang)
                if phrase and phrase not in seen:
                    impact_pct = abs(float(v["shap_value"])) / _total_abs * 100
                    lines.append(f"  • {phrase} (poids: {impact_pct:.0f}%)")
                    seen.add(phrase)
        if risques:
            lines.append("[Points faibles / à améliorer]:")
            seen2 = set()
            for v in risques[:3]:
                phrase = simplifier_shap_variable(v["feature"], "RISQUE", float(v["shap_value"]), lang)
                if phrase and phrase not in seen2:
                    impact_pct = abs(float(v["shap_value"])) / _total_abs * 100
                    lines.append(f"  • {phrase} (poids: {impact_pct:.0f}%)")
                    seen2.add(phrase)

    # ── Scénarios d'amélioration calculés ────────────────────────────
    suggestions = cli.get("suggestions", [])
    if suggestions and isinstance(suggestions, list):
        _TYPE_LABEL = {
            "reduire_montant": "Réduire le montant demandé",
            "reduire_duree":   "Réduire la durée du crédit",
            "redeposer":       "Redéposer le dossier après amélioration du profil",
            "apport":          "Apporter un apport personnel",
            "co_emprunteur":   "Ajouter un co-emprunteur",
        }
        scenarios_ok = []
        for grp in suggestions:
            opts = grp.get("options", []) if isinstance(grp, dict) else []
            for opt in opts:
                if opt.get("ok", False):
                    scenarios_ok.append(opt)
                    break
        if scenarios_ok:
            lines.append("[Scénarios d'amélioration calculés — utiliser UNIQUEMENT ces chiffres]:")
            for idx, opt in enumerate(scenarios_ok, 1):
                t = opt.get("type", "")
                label = _TYPE_LABEL.get(t, t)
                parts = [f"Scénario {idx} : {label}"]
                if opt.get("mont_max"):
                    parts.append(f"montant max = {float(opt['mont_max']):,.0f} MAD")
                if opt.get("dmax"):
                    parts.append(f"durée = {opt['dmax']} mois")
                if opt.get("mensualite"):
                    parts.append(f"mensualité = {float(opt['mensualite']):,.0f} MAD")
                if opt.get("taux"):
                    parts.append(f"taux endettement résultant = {float(opt['taux'])*100:.1f}%")
                if opt.get("mois"):
                    parts.append(f"délai d'attente = {opt['mois']} mois")
                lines.append("  " + " | ".join(parts))
            lines.append(
                "INTERDICTION : Ne jamais citer d'autres montants que ceux listés ci-dessus."
            )

    # ── Documents à apporter ──────────────────────────────────────────
    if docs and isinstance(docs, dict):
        tous = docs.get("tous", [])
        if tous:
            lines.append("[Documents à apporter en agence]:")
            for d in tous[:6]:
                lines.append(f"  - {d}")

    if ctx_rag and len(ctx_rag.strip()) > 30:
        lines.append(f"[Info produits ABB]: {ctx_rag[:1200]}")

    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════
# GARDE DE COHÉRENCE — filet de sécurité avant affichage client
# ══════════════════════════════════════════════════════════════════

def verifier_coherence_reponse(reponse_llm: str, statut_reel: str) -> bool:
    """
    Vérifie que la réponse du LLM ne contredit pas le statut réel du dossier.
    Retourne True si cohérente, False si incohérente (à rejeter/régénérer).

    Règles :
      - ALERTE : la réponse ne doit pas affirmer "votre dossier est refusé"
        sans immédiatement corriger la prémisse.
      - ACCEPTE/ACCORD : la réponse ne doit pas dire "refusé" ou "refus".
      - REFUS : la réponse ne doit pas annoncer un accord.
    """
    if not reponse_llm or not statut_reel:
        return True

    r = reponse_llm.lower()

    _REFUS_AFFIRMATIFS = [
        "votre dossier est refusé", "votre demande est refusée",
        "votre dossier a été refusé", "dossier est refusé",
        "dossier refusé", "est bien refusé", "a été rejeté",
        "marfud", "marfoud", "mrafad",
        "ملفك مرفوض", "طلبك مرفوض", "رُفض طلبك",
    ]
    _ALERTE_CORRECTEURS = [
        "n'est pas refusé", "pas refusé", "pas encore refusé",
        "n'est pas un refus", "ce n'est pas un refus",
        "pas un refus", "en alerte", "en examen", "examen humain",
        "pas encore décidé", "mach marfud", "machi marfud",
        "ليس مرفوضاً", "قيد المراجعة",
    ]
    _ACCORD_AFFIRMATIFS = [
        "votre dossier est approuvé", "votre dossier est accepté",
        "votre demande est acceptée", "est bien accepté",
        "félicitations", "mabrouk",
    ]

    statut_norm = statut_reel.upper()

    if statut_norm in ("ALERTE",):
        has_refus_affirmatif  = any(p in r for p in _REFUS_AFFIRMATIFS)
        has_correcteur        = any(p in r for p in _ALERTE_CORRECTEURS)
        if has_refus_affirmatif and not has_correcteur:
            print(f"[COHERENCE] Incohérence détectée : réponse affirme REFUS pour un dossier ALERTE")
            return False

    if statut_norm in ("ACCEPTE", "ACCORD"):
        if any(p in r for p in _REFUS_AFFIRMATIFS):
            print(f"[COHERENCE] Incohérence : réponse mentionne un refus pour un dossier ACCEPTE")
            return False

    if statut_norm in ("REFUS", "REFUSE", "REFUSE_ELIG"):
        if any(p in r for p in _ACCORD_AFFIRMATIFS):
            print(f"[COHERENCE] Incohérence : réponse annonce un accord pour un dossier REFUSÉ")
            return False
        # Vérifier que le bot ne dit pas "vous êtes en alerte" pour un REFUS
        _ALERTE_MAUVAIS_STATUT = [
            "votre dossier est en alerte", "votre statut est alerte",
            "dossier en alerte", "vous êtes en alerte", "vous etes en alerte",
            "statut alerte", "en cours d'examen humain",
        ]
        if any(p in r for p in _ALERTE_MAUVAIS_STATUT):
            print(f"[COHERENCE] Incohérence : réponse dit ALERTE pour un dossier REFUSÉ")
            return False

    return True


# ══════════════════════════════════════════════════════════════════
# APPEL GROQ
# ══════════════════════════════════════════════════════════════════

def _appel_groq_http(messages_api: list, api_key: str) -> str | None:
    try:
        resp = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type":  "application/json",
            },
            json={
                "model":       "llama-3.3-70b-versatile",
                "messages":    messages_api,
                "temperature": 0.35,
                "max_tokens":  800,
                "top_p":       0.85,
            },
            timeout=20.0,
        )
        data = resp.json()
        if resp.status_code == 429:
            print("[GROQ] Quota epuise (429) -> bascule OpenRouter")
            return None
        if resp.status_code != 200:
            print(f"[GROQ] Erreur HTTP {resp.status_code}: {data.get('error', {}).get('message', '')[:120]}")
            return None
        if "choices" in data and data["choices"]:
            return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"[GROQ ERROR] {type(e).__name__}: {e}")
    return None

# ══════════════════════════════════════════════════════════════════
# APPEL OPENROUTER (fallback)
# ══════════════════════════════════════════════════════════════════

def _appel_openrouter_http(messages_api: list, api_key: str, lang: str = "fr") -> str | None:
    """
    Appel OpenRouter — modèle sélectionné selon la langue.
    Darija → mixtral-8x7b (meilleur pour dialecte marocain, formation Mistral/France).
    Autres langues → llama-3.3-70b via OpenRouter.
    """
    model = "google/gemma-4-31b-it:free"
    try:
        resp = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type":  "application/json",
                "HTTP-Referer":  "https://albaridbank.ma",
                "X-Title":       "ABB Credit Assistant",
            },
            json={
                "model":       model,
                "messages":    messages_api,
                "temperature": 0.28 if lang == "darija" else 0.35,
                "max_tokens":  1000,  # réduit pour OpenRouter free credits
                "top_p":       0.9,
            },
            timeout=25.0,
        )
        if resp.status_code == 429:
            print("[OPENROUTER] Quota épuisé (429)")
            return None
        if resp.status_code == 401:
            print("[OPENROUTER] Clé invalide (401)")
            return None
        if resp.status_code not in (200, 201):
            print(f"[OPENROUTER] Erreur HTTP {resp.status_code}: {resp.text[:200]}")
            return None
        data = resp.json()
        if "choices" in data and data["choices"]:
            return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"[OPENROUTER ERROR] {type(e).__name__}: {e}")
    return None


# ══════════════════════════════════════════════════════════════════
# FONCTION PRINCIPALE
# ══════════════════════════════════════════════════════════════════

def repondre(
    message:             str,
    historique:          list,
    decision:            str  = "ALERTE",
    variables_critiques: list = None,
    client_data:         dict = None,
    documents_requis:    dict = None,
    contexte_rag:        str  = "",
    langue_override:     str  = None,
) -> dict | None:
    """
    Génère une réponse du chatbot.

    IMPORTANT — langue_override :
      Laisser à None pour que le chatbot détecte automatiquement
      la langue DU MESSAGE du client et réponde dans cette même langue.
      Ne passer une valeur que dans des cas très spécifiques
      (ex: forcer FR pour un message de bienvenue initial).
    """
    variables_critiques = variables_critiques or []
    client_data         = client_data         or {}
    documents_requis    = documents_requis    or {}

    # ── 1. LANGUE ─────────────────────────────────────────────
    # helpers.py résout toujours la langue via resolve_chatbot_language()
    # et la passe ici en langue_override. Ce code est un fallback propre
    # uniquement si appelé hors contexte Streamlit.
    if langue_override:
        lang = langue_override
    else:
        lang = detecter_langue_chat(message) or "fr"

    # ── 2. SÉCURITÉ ───────────────────────────────────────────
    check = _securiser(message, lang)
    if not check['safe']:
        return {"reponse": check['reponse'], "langue": lang}

    message_clean = _masquer_pii(message)

    # ── 3. RAG ────────────────────────────────────────────────
    rag = _get_rag()
    _rag_confidence = 0.0
    if rag:
        try:
            r = rag.rechercher_avec_sources(message)
            if r and r.get("contexte") and len(r["contexte"]) > 30:
                ctx_nouveau = r["contexte"]
                _rag_confidence = r.get("confidence", 0.0)
                contexte_rag = (
                    ctx_nouveau + "\n\n" + contexte_rag
                    if contexte_rag and len(contexte_rag.strip()) > 30
                    else ctx_nouveau
                )
        except Exception:
            pass

    # ── 4. CONTEXTE CLIENT ────────────────────────────────────
    contexte = _construire_contexte(
        decision, variables_critiques, client_data,
        documents_requis, contexte_rag, lang,
    )

    # ── 5. SYSTEM PROMPT selon langue + intent détectés ─────────
    system = get_system_prompt(lang)

    # Intégration ConversationManager — détecte l'intent du message
    # et injecte des instructions spécifiques AVANT le contexte client.
    # CRITIQUE : c'est ici que documents/ouverture_compte/agence sont gérés.
    try:
        from core.conversation_manager import ConversationManager, AGENCES
        _cm = ConversationManager()
        intent = _cm._detecter_intent(message_clean.lower())

        if intent == "ouverture_compte":
            system += (
                "\n\n⚠️ INTENT OUVERTURE COMPTE — PRIORITÉ ABSOLUE :"
                "\nLe client veut ouvrir un compte. NE parle PAS du crédit ni du dossier."
                "\nExplique les comptes Al Barid Bank (données officielles) :"
                "\n  • Compte Chèque (Courant) — gestion quotidienne, carte Visa incluse, frais 45,10 MAD/trimestre"
                "\n  • Compte Épargne Tawfir (CEN) — placement sécurisé, taux 2,75% net, tenue gratuite"
                "\n  • Package Assassi — compte + carte Visa + BBM, frais groupés avantageux"
                "\n  • Package Laky — offre premium avec services étendus"
                "\n  • Package Rawabit — dédié MRE (Marocains résidant à l'étranger)"
                "\n  • Convention Ezy Jeunes — compte jeunes 18-30 ans, carte Minhaty"
                "\nDocuments pour ouverture : CIN valide (+ justificatif domicile selon profil)."
                "\nOuverture possible en agence OU 100% mobile via BBM (appel vidéo + selfie)."
                "\nTermine en orientant vers l'agence ou l'appli BBM."
            )

        elif intent == "info_cartes":
            system += (
                "\n\n⚠️ INTENT INFO CARTES — PRIORITÉ ABSOLUE :"
                "\nLe client pose une question sur les CARTES BANCAIRES Al Barid Bank."
                "\nNE parle PAS du crédit ni du dossier. Réponds avec les infos cartes officielles :"
                "\n  • Visa Classic — paiements nationaux/internationaux, e-commerce, NFC"
                "\n    Plafond retrait : 3 000 MAD/jour (GAB ABB) | Frais : 90 MAD/an"
                "\n  • Visa Gold — plafonds élevés, assistance voyage, salons aéroport VIP"
                "\n    Plafond retrait : 5 000 MAD/jour | Frais : 200 MAD/an"
                "\n  • Visa Infinite — haut de gamme, conciergerie 24h/24, assurances tous risques (sur demande)"
                "\n  • Carte Prépayée — rechargeable, sans compte courant requis, e-commerce sécurisé"
                "\n  • E-Carte Klik Visa — virtuelle, numéro unique par transaction, disponible via BBM"
                "\n  • Carte Minhaty — gratuite, dédiée étudiants boursiers"
                "\n  • Carte Bali Hani — transferts familiaux MRE, sans compte courant requis"
                "\nToutes les cartes : compatible BBM, notifications SMS, blocage via BBM ou 080 200 32 32."
                "\nPour obtenir une carte : agence Al Barid Bank avec CIN valide (délai 5-10 jours ouvrés)."
                "\nSi [Info produits ABB] contient des précisions supplémentaires, les intégrer."
                "\nTermine en proposant un conseil de carte selon le profil du client."
            )

        elif intent == "info_chequier":
            system += (
                "\n\n⚠️ INTENT INFO CHÉQUIER — PRIORITÉ ABSOLUE :"
                "\nLe client pose une question sur le CHÉQUIER ou les CHÈQUES Al Barid Bank."
                "\nNE parle PAS du crédit ni du dossier de scoring."
                "\nInformations officielles sur le chéquier :"
                "\n  Conditions : posséder un compte chèque actif, dossier bancaire conforme, absence d'interdiction bancaire"
                "\n  Pièces à fournir : CIN valide + demande chéquier + signature spécimen"
                "\n  Procédure : ouvrir un compte chèque → demander le chéquier en agence → validation → retrait"
                "\n  Coût : généralement gratuit selon la formule bancaire souscrite"
                "\n  Types : chèque ordinaire | chèque barré (uniquement sur compte) | chèque certifié (montant garanti)"
                "\n  Perte/vol : opposition immédiate via BBM ou agence ou 0800 00 11 00"
                "\n  Chèque sans provision : incidents bancaires et sanctions réglementaires"
                "\nSi la section [Info produits ABB] du contexte contient des informations supplémentaires, les intégrer."
                "\nTermine en orientant vers l'agence Al Barid Bank ou le 080 200 32 32."
            )

        elif intent == "info_bbm":
            system += (
                "\n\n⚠️ INTENT INFO BBM — PRIORITÉ ABSOLUE :"
                "\nLe client pose une question sur l'APPLICATION MOBILE Barid Bank (BBM = Barid Bank Mobile)."
                "\nNE parle PAS du crédit ni du dossier."
                "\nInformations officielles sur BBM :"
                "\n  • Disponible sur Android (Google Play) et iOS (App Store)"
                "\n  • Services disponibles :"
                "\n    - Consultation solde et historique des opérations"
                "\n    - Virements entre comptes ABB et vers d'autres banques"
                "\n    - Paiement de factures (eau, électricité, téléphone, internet, taxes, vignette)"
                "\n    - Recharge mobile"
                "\n    - Gestion et blocage/déblocage carte"
                "\n    - E-Carte Klik Visa pour paiements internet sécurisés"
                "\n    - Ouverture de compte 100% mobile (vidéo + selfie)"
                "\n  • Disponible 24h/24, 7j/7"
                "\n  • Gratuit (téléchargement et utilisation inclus dans le compte)"
                "\n  • Sécurisé : code PIN + authentification biométrique"
                "\nSi [Info produits ABB] contient des informations complémentaires, les intégrer."
                "\nTermine en conseillant de télécharger BBM depuis l'App Store ou Google Play."
            )

        elif intent == "documents":
            docs_list = []
            if documents_requis and isinstance(documents_requis, dict):
                docs_list = documents_requis.get("tous", [])
            if docs_list:
                docs_str = "\n".join(f"  - {d}" for d in docs_list[:6])
                system += (
                    f"\n\n⚠️ INTENT DOCUMENTS — PRIORITÉ ABSOLUE :"
                    f"\nLe client demande quels documents apporter. "
                    f"Réponds UNIQUEMENT avec cette liste précise :"
                    f"\n{docs_str}"
                    f"\nNe parle PAS des créneaux ni de l'agence dans cette réponse."
                )
            else:
                system += (
                    "\n\n⚠️ INTENT DOCUMENTS :"
                    "\nLe client demande les documents. Cite les documents standard :"
                    "\n  - CIN (Carte d'identité nationale)"
                    "\n  - 3 derniers bulletins de salaire ou attestation de revenus"
                    "\n  - Relevés bancaires des 3 derniers mois"
                    "\n  - Justificatif de domicile (facture récente)"
                    "\nNe parle PAS des créneaux ni de l'agence."
                )

        elif intent in ("agence", "rdv"):
            # Utiliser _agence_mentionnee() pour détecter la ville/quartier dans le message
            agence = _cm._agence_mentionnee(message_clean)
            _ag_is_real = (
                agence
                and agence.get("nom") != "Centre de Contact Al Barid Bank"
                and agence.get("adresse")
            )
            if _ag_is_real:
                system += (
                    f"\n\n⚠️ INTENT {'AGENCE' if intent == 'agence' else 'RDV'} :"
                    f"\nPropose l'agence la plus proche : {agence['nom']}"
                    f"\nAdresse : {agence['adresse']}"
                    f"\nHoraires : {agence.get('horaires', 'Lun–Ven 08h30–16h30')}"
                    + (f"\nTél : {agence['tel']}" if agence.get('tel') else "")
                    + "\nNE PAS mentionner le nom du conseiller (REGLE 26) — dire 'un conseiller Al Barid Bank'."
                    + ("\nPropose aussi un créneau de visite." if intent == "rdv" else "")
                )
            else:
                system += (
                    f"\n\n⚠️ INTENT {'AGENCE' if intent == 'agence' else 'RDV'} :"
                    "\nLe client cherche une agence ou veut prendre rendez-vous. Demande-lui d'abord son quartier ou sa ville"
                    " pour proposer l'agence la plus proche."
                    "\nNE PAS mentionner de nom de conseiller (REGLE 26)."
                )

        elif _rag_confidence >= 0.35:
            # Pas de handler spécifique pour cet intent, mais RAG a trouvé du contenu
            # pertinent dans les 70 documents. Instruire le LLM d'y répondre directement.
            # Aucun handler produit hardcodé : RAG couvre tous les sujets automatiquement.
            system += (
                "\n\n📋 INFORMATION DISPONIBLE — INSTRUCTION DE RÉPONSE :"
                "\nLa section [Info produits ABB] du contexte contient des informations"
                " officielles Al Barid Bank pertinentes pour cette question."
                "\nRéponds DIRECTEMENT à la question du client en utilisant CE CONTENU."
                "\nNe parle PAS du crédit / dossier / scoring sauf si la question le mentionne."
                "\nNe redirige PAS vers le 080 200 32 32 si l'info est dans le contexte."
                "\nSi une information demandée n'est pas dans le contexte, dis-le honnêtement."
            )
    except Exception as e:
        print(f"[INTENT] ConversationManager erreur: {type(e).__name__}: {e}")

    # Sandwich langue : règle langue répétée EN FIN de prompt system (LLM la voit en dernier)
    _LANG_CLOSING = {
        "darija": "\n\n⚠️ RAPPEL FINAL — RÈGLE ABSOLUE : Jawb b-DARIJA GHAR. ZÉRO français. ZÉRO anglais.",
        "fr":     "\n\n⚠️ RAPPEL FINAL — RÈGLE ABSOLUE : Réponds en FRANÇAIS UNIQUEMENT. Aucun mélange.",
        "ar": (
            "\n\n⚠️ تذكير أخير — قاعدة مطلقة : أجب بالعربية الفصحى فقط. "
            "لا تستخدم أبداً أي كلمة فرنسية أو إنجليزية. "
            "ترجم جميع المصطلحات : "
            "فيزا كلاسيك (≠ Visa Classic)، فيزا الذهبية (≠ Visa Gold)، "
            "فيزا إنفينيت (≠ Visa Infinite)، بطاقة مسبقة الدفع (≠ Carte Prépayée)، "
            "البطاقة الإلكترونية كليك (≠ E-Carte Klik)، بطاقة منحتي (≠ Minhaty)، "
            "بطاقة بالي هاني (≠ Bali Hani)، تطبيق بريد بنك موبايل (≠ BBM)، "
            "نسبة الديون (≠ TED)، درهم (≠ MAD)، "
            "مرفوض (≠ REFUS)، قيد المراجعة (≠ ALERTE)، موافق عليه (≠ ACCORD)."
        ),
        "en":     "\n\n⚠️ FINAL REMINDER — ABSOLUTE RULE: ENGLISH ONLY. No mixing.",
    }
    # ── Plafond anti-413 : tronquer le contexte si system trop grand ──────────
    # Groq free tier : 12 000 TPM. French text ≈ 2.5 chars/token.
    # Cible : system + max_tokens (1200) ≤ 11 500 tokens → system ≤ 10 300 tokens ≈ 25 750 chars
    if lang == 'ar':
        system += (
            "\n\n📋 GLOSSAIRE ARABE OBLIGATOIRE — Réponds UNIQUEMENT en arabe. "
            "Traduis TOUS les noms de produits, cartes, packages et services. "
            "N'utilise JAMAIS de mots français ou anglais dans une réponse en arabe :\n"
            "• فيزا كلاسيك (Visa Classic)\n"
            "• فيزا الذهبية (Visa Gold)\n"
            "• فيزا إنفينيت (Visa Infinite)\n"
            "• بطاقة مسبقة الدفع (Carte Prépayée)\n"
            "• البطاقة الإلكترونية كليك (E-Carte Klik)\n"
            "• بطاقة منحتي (Carte Minhaty)\n"
            "• بطاقة بالي هاني (Bali Hani)\n"
            "• تطبيق بريد بنك موبايل (BBM / Barid Bank Mobile)\n"
            "• نسبة الديون (TED / taux d'endettement)\n"
            "• درهم (MAD)\n"
            "• مرفوض (REFUS) | قيد المراجعة (ALERTE) | موافق عليه (ACCORD)"
        )

    _SYSTEM_CHAR_CAP = 8_000
    _base_len = len(system)  # longueur avant injection contexte
    _ctx_budget = max(500, _SYSTEM_CHAR_CAP - _base_len)
    contexte_tronque = contexte[:_ctx_budget] if len(contexte) > _ctx_budget else contexte
    system += f"\n\n=== SITUATION ACTUELLE DU CLIENT ===\n{contexte_tronque}\n=== FIN ==="
    system += _LANG_CLOSING.get(lang, "")

    # ── 6. HISTORIQUE (4 derniers messages = 2 tours) ──────────
    hist = [
        {"role": h["role"], "content": str(h["content"])[:500]}
        for h in (historique or [])[-8:]
        if h.get("role") in ("user", "assistant") and h.get("content")
    ]
    # Tag langue sur le message utilisateur (troisième point du sandwich)
    _LANG_TAG = {
        "darija": " [DARIJA GHAR]",
        "fr":     " [FRANÇAIS UNIQUEMENT]",
        "ar":     " [عربية فقط]",
        "en":     " [ENGLISH ONLY]",
    }
    user_msg = message_clean + _LANG_TAG.get(lang, "")

    messages_api = [
        {"role": "system", "content": system},
        *hist,
        {"role": "user",   "content": user_msg},
    ]

    groq_key_1 = lire_cle_groq()
    groq_key_2 = lire_cle_groq_2()
    or_key     = lire_cle_openrouter()

    # Statut réel pour la garde de cohérence
    _STATUT_MAP = {"ACCORD": "ACCEPTE", "REFUSE": "REFUS", "REFUSE_ELIG": "REFUS", "ALERTE": "ALERTE"}
    _statut_reel = _STATUT_MAP.get(decision.upper(), decision)

    def _valide(rep):
        return (rep
                and not _is_darija_contaminated(rep)
                and not _is_wrong_language(rep, lang)
                and verifier_coherence_reponse(rep, _statut_reel))

    # ── 7. ROUTING : Groq-1 → Groq-2 → OpenRouter ────────────
    for idx, gkey in enumerate([groq_key_1, groq_key_2], 1):
        if not gkey:
            continue
        rep = _appel_groq_http(messages_api, gkey)
        if _valide(rep):
            rep = filtrer_reponse(rep, lang)
            src = "groq" if idx == 1 else "groq_2"
            return {"reponse": rep, "langue": lang, "source": src}

    if or_key:
        rep = _appel_openrouter_http(messages_api, or_key, lang)
        if _valide(rep):
            rep = filtrer_reponse(rep, lang)
            return {"reponse": rep, "langue": lang, "source": "openrouter_fallback"}

    return None


# ══════════════════════════════════════════════════════════════════
# WRAPPERS DE COMPATIBILITÉ
# ══════════════════════════════════════════════════════════════════

def fallback_local(
    message, decision="ALERTE", variables_critiques=None,
    client_data=None, documents_requis=None, langue_override=None,
) -> str:
    """Réponse locale sans API — utilisée quand tout échoue."""
    return _fallback.generer_reponse(
        message=message,
        decision=decision,
        variables_critiques=variables_critiques or [],
        client_data=client_data or {},
        documents_requis=documents_requis or {},
        langue_override=langue_override,
    )


def appel_groq(
    message_client,
    historique,
    contexte,
    langue=None,
    sources=None,
    client_data=None,
    variables_critiques=None,
    documents_requis=None,
) -> dict:
    """Wrapper de compatibilité — passe maintenant client_data et variables au contexte."""
    result = repondre(
        message=message_client,
        historique=historique,
        contexte_rag=contexte,
        langue_override=langue,
        client_data=client_data or {},
        variables_critiques=variables_critiques or [],
        documents_requis=documents_requis or {},
    )
    if result and result.get("reponse"):
        return {
            "reponse": result["reponse"],
            "langue":  result.get("langue", "fr"),
            "source":  result.get("source", "groq"),
            "ok":      True,
        }
    return {"reponse": None, "source": "indisponible", "ok": False}


class GroqClient:
    """Client objet — même logique corrigée."""

    @property
    def disponible(self) -> bool:
        groq_ok = lire_cle_groq().startswith("gsk_")
        or_ok   = bool(lire_cle_openrouter())
        return groq_ok or or_ok

    def repondre(self, message, historique, **kwargs) -> dict:
        # Filtrer les kwargs autorisés — ne pas laisser passer une langue UI
        kwargs_filtres = {
            k: v for k, v in kwargs.items()
            if k in ("decision", "variables_critiques", "client_data",
                     "documents_requis", "contexte_rag")
            # langue_override retiré volontairement de la liste
        }
        return repondre(message=message, historique=historique, **kwargs_filtres) or {}

    def test_connexion(self) -> dict:
        groq_key = lire_cle_groq()
        or_key   = lire_cle_openrouter()

        resultats = {}

        # Test Groq
        if groq_key:
            try:
                r = httpx.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {groq_key}",
                             "Content-Type": "application/json"},
                    json={"model": "llama-3.3-70b-versatile",
                          "messages": [{"role": "user", "content": "OK"}],
                          "max_tokens": 5},
                    timeout=10.0,
                )
                resultats["groq"] = {
                    "ok": r.status_code == 200,
                    "message": "Groq OK — Llama 3.3 70B" if r.status_code == 200
                               else f"Groq HTTP {r.status_code}",
                }
            except Exception as e:
                resultats["groq"] = {"ok": False, "message": str(e)[:80]}
        else:
            resultats["groq"] = {"ok": False, "message": "Clé Groq absente"}

        # Test OpenRouter
        if or_key:
            try:
                r = httpx.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {or_key}",
                             "Content-Type": "application/json"},
                    json={"model": "meta-llama/llama-3.1-8b-instruct:free",
                          "messages": [{"role": "user", "content": "OK"}],
                          "max_tokens": 5},
                    timeout=10.0,
                )
                resultats["openrouter"] = {
                    "ok": r.status_code == 200,
                    "message": "OpenRouter OK" if r.status_code == 200
                               else f"OpenRouter HTTP {r.status_code}",
                }
            except Exception as e:
                resultats["openrouter"] = {"ok": False, "message": str(e)[:80]}
        else:
            resultats["openrouter"] = {"ok": False, "message": "Cle OpenRouter absente"}

        ok_global = any(v["ok"] for v in resultats.values())
        return {"ok": ok_global, "details": resultats}


# Alias retro-compatibilite
ClaudeClient    = GroqClient
detecter_langue = detecter_langue_chat