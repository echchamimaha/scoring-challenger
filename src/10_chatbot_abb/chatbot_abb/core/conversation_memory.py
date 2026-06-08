"""
core/conversation_memory.py
Mémoire conversationnelle persistante — évite l'amnésie entre les tours.
Stockée dans st.session_state['conv_memory'] pour survivre aux re-runs Streamlit.
"""

import re
import streamlit as st


class ConversationMemory:
    """
    Persiste les paramètres client (montant, durée, revenu…) dans st.session_state
    et les injecte dans chaque prompt pour une continuité inter-tours.
    """

    _DEFAULTS = {
        'montant':     None,   # Montant du crédit (MAD)
        'duree':       None,   # Durée en mois
        'revenu':      None,   # Revenu mensuel (MAD)
        'type_credit': None,   # 'immobilier' ou 'consommation'
        'taux_ted':    None,   # Taux d'endettement (décimal, ex: 0.43)
        'mensualite':  None,   # Mensualité actuelle (MAD)
    }

    # Montant "200k" → 200 000
    _AMOUNT_K_RE = re.compile(r'(\d+(?:\.\d+)?)\s*k\b', re.IGNORECASE)
    # Montant numérique standard : au moins 4 chiffres, éventuellement espacés
    _AMOUNT_RE = re.compile(
        r'(?:^|[\s,\(\[])(\d[\d\s]{3,9})(?:\s*(?:mad|dh|dirham[s]?))?(?=[\s,\.\)\]\?!]|$)',
        re.IGNORECASE,
    )
    _DUR_MOIS_RE = re.compile(r'(\d{2,3})\s*(?:mois|months?)\b', re.IGNORECASE)
    _DUR_ANS_RE  = re.compile(r'(\d{1,2})\s*(?:ans?|années?|years?)\b', re.IGNORECASE)
    _IMMO_RE     = re.compile(
        r'\b(immobili\w+|immo\b|maison|appartement|logement|dar\b)\b', re.IGNORECASE)
    _CONSO_RE    = re.compile(
        r'\b(consommation|conso\b|istihlak\w*|personnel)\b', re.IGNORECASE)

    def __init__(self):
        if 'conv_memory' not in st.session_state:
            st.session_state['conv_memory'] = dict(self._DEFAULTS)
        self.params: dict = st.session_state['conv_memory']

    # ── Extraction depuis un message texte ─────────────────────────────────

    def extract_from_message(self, msg: str) -> dict:
        """
        Extrait montant, durée, type crédit depuis le message courant.
        Ne remplace jamais une valeur déjà connue par None.
        Retourne uniquement les paramètres nouvellement détectés.
        """
        detected: dict = {}
        mc = msg.replace(' ', ' ').replace('\xa0', ' ')

        # Montant exprimé en K (200k → 200 000)
        for m in self._AMOUNT_K_RE.finditer(mc):
            val = float(m.group(1)) * 1000
            if 5_000 <= val <= 5_000_000:
                detected['montant'] = val
                break

        # Montant numérique classique
        if 'montant' not in detected:
            for m in self._AMOUNT_RE.finditer(mc):
                raw = m.group(1).replace(' ', '')
                try:
                    val = float(raw)
                    if 5_000 <= val <= 5_000_000:
                        detected['montant'] = val
                        break
                except ValueError:
                    pass

        # Durée
        dm = self._DUR_MOIS_RE.search(mc)
        if dm:
            detected['duree'] = int(dm.group(1))
        else:
            dy = self._DUR_ANS_RE.search(mc)
            if dy:
                detected['duree'] = int(dy.group(1)) * 12

        # Type de crédit
        if self._IMMO_RE.search(mc):
            detected['type_credit'] = 'immobilier'
        elif self._CONSO_RE.search(mc):
            detected['type_credit'] = 'consommation'

        # Persister — jamais écraser avec None
        for k, v in detected.items():
            if v is not None:
                self.params[k] = v
        st.session_state['conv_memory'] = self.params
        return detected

    def extract_from_scoring(self, scoring_dict: dict) -> None:
        """
        Initialise depuis st.session_state.scoring au premier message.
        Appelé une seule fois (conv_memory_initialized guard).
        """
        cli = scoring_dict.get('client', {})
        _map = [
            ('montant',     ['montant_credit_mad']),
            ('duree',       ['duree_credit_mois']),
            ('revenu',      ['revenu_mensuel_MAD']),
            ('type_credit', ['type_credit']),
            ('taux_ted',    ['taux_endettement']),
            ('mensualite',  ['mensualite_estimee', 'mensualite_calculee']),
        ]
        for param, keys in _map:
            if self.params.get(param) is None:
                for k in keys:
                    v = cli.get(k)
                    if v is not None:
                        try:
                            self.params[param] = (
                                str(v) if param == 'type_credit' else float(v)
                            )
                        except (TypeError, ValueError):
                            pass
                        break
        st.session_state['conv_memory'] = self.params

    # ── Contexte formaté pour injection dans les prompts ──────────────────

    def build_memory_context(self) -> str:
        """
        Retourne une ligne compacte avec les paramètres connus.
        Préfixée dans chaque prompt Groq pour éviter l'amnésie inter-tours.
        Retourne '' si aucun paramètre n'est connu.
        """
        p = self.params
        parts = []
        if p.get('montant'):
            parts.append(f"Montant: {p['montant']:,.0f} MAD")
        if p.get('duree'):
            parts.append(f"Durée: {int(p['duree'])} mois")
        if p.get('revenu'):
            parts.append(f"Revenu: {p['revenu']:,.0f} MAD")
        if p.get('type_credit'):
            parts.append(f"Type: {p['type_credit']}")
        if p.get('taux_ted') is not None:
            ted = float(p['taux_ted'])
            pct = ted if ted > 1 else ted * 100
            parts.append(f"Taux endettement: {pct:.1f}%")
        if p.get('mensualite'):
            parts.append(f"Mensualité: {p['mensualite']:,.0f} MAD")
        if not parts:
            return ""
        return "[Contexte mémorisé] " + " | ".join(parts)

    # ── Simulation rapide sans LLM ─────────────────────────────────────────

    def simulate_montant(self, nouveau_montant: float = None) -> dict:
        """
        Recalcule indicateurs pour un montant donné (ou le montant mémorisé).
        Formule simplifiée : mensualite = montant / duree (sans taux d'intérêt).
        Retourne dict vide si données manquantes.
        """
        montant = nouveau_montant or self.params.get('montant') or 0
        duree   = self.params.get('duree')  or 60
        revenu  = self.params.get('revenu') or 0

        if duree <= 0 or revenu <= 0 or montant <= 0:
            return {}

        mensualite  = montant / duree
        taux_ted    = mensualite / revenu
        eligible    = taux_ted <= 0.40
        rav         = revenu - mensualite
        montant_max = revenu * 0.40 * duree
        return {
            'mensualite':  mensualite,
            'taux_ted':    taux_ted,
            'eligible':    eligible,
            'rav':         rav,
            'montant_max': montant_max,
            'decision':    "ACCORD" if eligible else "REFUSE",
        }

    def get_montant_max(self) -> float | None:
        """Capacité d'emprunt maximale ou None si données insuffisantes."""
        revenu = self.params.get('revenu') or 0
        duree  = self.params.get('duree')  or 0
        if revenu > 0 and duree > 0:
            return revenu * 0.40 * duree
        return None
