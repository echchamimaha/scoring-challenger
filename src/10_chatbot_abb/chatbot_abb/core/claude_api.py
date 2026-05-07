"""
claude_api.py — Appel Claude API + Fallback local intelligent
Architecture hybride : API pour la conversation, local pour la sécurité
"""

import os
import re

try:
    import anthropic
    ANTHROPIC_OK = True
except ImportError:
    ANTHROPIC_OK = False

# ══════════════════════════════════════════════════════════════════
# FALLBACK LOCAL — réponses intelligentes sans API
# ══════════════════════════════════════════════════════════════════

FALLBACK_PATTERNS = {
    # Questions sur les documents
    ('document', 'pièce', 'papier', 'dossier', 'fichier', 'apporter',
     'wra9', 'wraq', 'papye'):
        {
            'fr': "Pour votre dossier, voici les documents essentiels à nous fournir. "
                  "Je vous les ai listés ci-dessus. N'hésitez pas à les uploader "
                  "directement ici — c'est plus rapide qu'un déplacement en agence.",
            'darija': "L-wra9 li khassek, katban f-fuq. "
                      "Qder t-uploadihom hna directly — hiya ash'al men tmchi l-agence.",
            'ar': "المستندات المطلوبة مدرجة أعلاه. يمكنك رفعها مباشرة هنا.",
            'en': "The required documents are listed above. "
                  "You can upload them directly here — faster than visiting a branch.",
        },
    # Questions sur les délais
    ('délai', 'combien', 'temps', 'quand', 'réponse', 'waghtash', '9adash'):
        {
            'fr': "Pour les dossiers en examen comme le vôtre, notre délai habituel "
                  "est de 48 à 72 heures ouvrées. Si des documents complémentaires "
                  "sont nécessaires, je vous contacte dès que possible.",
            'darija': "Dossier dyalek, 3adatan kaydiru 48-72h. "
                      "Ila khassna shi 7aja zayda, ghankhabruk mn daba.",
            'ar': "عادةً ما يستغرق معالجة ملفك 48 إلى 72 ساعة عمل.",
            'en': "Processing time for your file is usually 48-72 business hours.",
        },
    # Questions sur le refus
    ('refus', 'refusé', 'rejeté', 'pourquoi', 'raison', 'l3lach', '3lach', 'pourquoi'):
        {
            'fr': "Je comprends que cette situation peut être décevante. "
                  "Permettez-moi de vous expliquer les points qui ont bloqué votre "
                  "dossier et surtout ce qu'on peut faire ensemble pour y remédier.",
            'darija': "3arfa had l-7al y9der ykun s3ib. "
                      "Khassni nshrhlek wash momkin dir besh n9dru nsawbu dossier dyalek.",
            'ar': "أفهم أن هذا الوضع قد يكون محبطاً. دعني أشرح لك ما يمكن فعله.",
            'en': "I understand this can be disappointing. "
                  "Let me explain what we can do together to improve your application.",
        },
    # Questions sur le montant/mensualité
    ('montant', 'mensualité', 'réduire', 'alternative', 'autre', 'simulation',
     'mablagh', 'qist'):
        {
            'fr': "Bonne question. Voici les alternatives que nous pouvons explorer : "
                  "réduire le montant demandé, ajuster la durée, ou apporter "
                  "des garanties supplémentaires. Laquelle vous intéresse ?",
            'darija': "Mzyan suwlt. 3andna bzzaf d-les options : "
                      "n9ellu l-mablagh, nbeddlu l-mudda, wla njibru daman akhur. "
                      "Ash katkhtar?",
            'ar': "يمكننا استكشاف عدة بدائل: تخفيض المبلغ، تعديل المدة، أو تقديم ضمانات إضافية.",
            'en': "Good question. We can explore: reducing the amount, "
                  "adjusting the term, or adding guarantees. Which interests you?",
        },
    # Questions sur l'agence / conseiller
    ('agence', 'agence', 'conseiller', 'rencontrer', 'venir', 'bureau',
     'agansa', 'jibu', 'tjini'):
        {
            'fr': "Bien sûr, nous pouvons organiser un rendez-vous en agence. "
                  "Si vous préférez, je peux vous rappeler directement — "
                  "dites-moi vos disponibilités et je planifie ça.",
            'darija': "Wakha, n9dru ndiru rendez-vous f-agence. "
                      "Wla ila bghi, n9der n3awdek ana — "
                      "goliya mta wqtek u ndir l-maw3id.",
            'ar': "بالطبع، يمكننا ترتيب موعد في الوكالة أو يمكنني الاتصال بك.",
            'en': "Of course, we can arrange a branch meeting. "
                  "Or I can call you directly — just tell me your availability.",
        },
}

REPONSE_DEFAUT = {
    'fr': "Je suis là pour vous accompagner dans votre demande de crédit. "
          "Pouvez-vous me préciser votre question ? Je ferai de mon mieux pour "
          "vous répondre rapidement et clairement.",
    'darija': "Ana hna besh n3awnek f-dossier dyalek. "
              "9oliya ash bghi t3ref u ghanjawbek b-sra3a.",
    'ar': "أنا هنا لمساعدتك في طلبك. هل يمكنك توضيح سؤالك؟",
    'en': "I'm here to help with your credit application. "
          "Could you clarify your question? I'll answer as clearly as possible.",
}


def detecter_langue(message: str) -> str:
    """Détecte la langue du message."""
    # Arabe unicode
    if re.search(r'[\u0600-\u06FF]', message):
        return 'ar'
    # Darija markers
    darija_markers = ['wach', '3afak', 'wla', '9der', 'besh', 'daba',
                      'mazal', 'wakha', 'goliya', 'kayn', 'mkayn',
                      '3andek', '3andi', 'dyalek', 'ntiya', 'nta']
    if any(m in message.lower() for m in darija_markers):
        return 'darija'
    # Anglais
    english_markers = ['please', 'hello', 'what', 'when', 'how', 'why', 'can you']
    if any(m in message.lower() for m in english_markers):
        return 'en'
    return 'fr'


def fallback_local(message: str, variables_critiques: list = None) -> str:
    """Réponse locale intelligente si API indisponible."""
    langue     = detecter_langue(message)
    msg_lower  = message.lower()

    for mots_cles, reponses in FALLBACK_PATTERNS.items():
        if any(mot in msg_lower for mot in mots_cles):
            return reponses.get(langue, reponses.get('fr', ''))

    # Réponse par défaut
    return REPONSE_DEFAUT.get(langue, REPONSE_DEFAUT['fr'])


# ══════════════════════════════════════════════════════════════════
# APPEL CLAUDE API
# ══════════════════════════════════════════════════════════════════

class ClaudeClient:

    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.environ.get('ANTHROPIC_API_KEY', '')
        self.client  = None
        self.model   = 'claude-sonnet-4-20250514'
        self._init_client()

    def _init_client(self):
        if ANTHROPIC_OK and self.api_key and self.api_key.startswith('sk-ant'):
            try:
                self.client = anthropic.Anthropic(api_key=self.api_key)
            except Exception:
                self.client = None

    @property
    def disponible(self) -> bool:
        return self.client is not None

    def repondre(self,
                 message_client: str,
                 historique: list,
                 system_prompt: str,
                 contexte_rag: str = '',
                 max_tokens: int = 600) -> dict:
        """
        Appel Claude API avec fallback local automatique.
        historique : [{'role': 'user'/'assistant', 'content': str}]
        """
        # Enrichir le system prompt avec le contexte RAG
        system_final = system_prompt
        if contexte_rag:
            system_final += f"\n\n=== CONTEXTE RÉGLEMENTAIRE ===\n{contexte_rag}"

        # Construire les messages
        messages = []
        for turn in historique[-8:]:  # garder les 8 derniers tours
            messages.append({
                'role':    turn['role'],
                'content': turn['content']
            })
        messages.append({'role': 'user', 'content': message_client})

        # ── Tentative API Claude ─────────────────────────────────
        if self.client:
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=max_tokens,
                    system=system_final,
                    messages=messages,
                )
                texte = response.content[0].text
                return {
                    'reponse':   texte,
                    'source':    'claude_api',
                    'tokens':    response.usage.output_tokens,
                    'fallback':  False,
                }
            except anthropic.APIConnectionError:
                pass
            except anthropic.RateLimitError:
                pass
            except anthropic.AuthenticationError:
                self.client = None
            except Exception:
                pass

        # ── Fallback local ───────────────────────────────────────
        reponse_locale = fallback_local(message_client)
        return {
            'reponse':  reponse_locale,
            'source':   'fallback_local',
            'tokens':   0,
            'fallback': True,
        }

    def test_connexion(self) -> dict:
        """Teste la connexion API."""
        if not self.client:
            return {'ok': False, 'message': 'Client non initialisé (clé API manquante?)'}
        try:
            r = self.client.messages.create(
                model=self.model,
                max_tokens=10,
                messages=[{'role': 'user', 'content': 'Dis juste: OK'}]
            )
            return {'ok': True, 'message': f"API opérationnelle — modèle: {self.model}"}
        except Exception as e:
            return {'ok': False, 'message': str(e)}
