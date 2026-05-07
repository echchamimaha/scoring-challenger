"""
conseiller_router.py — Routing vers conseiller humain
Matching par type crédit + région + disponibilité simulée
"""

import json
import random
from datetime import datetime, timedelta

# ══════════════════════════════════════════════════════════════════
# BASE CONSEILLERS FICTIFS
# ══════════════════════════════════════════════════════════════════

CONSEILLERS = [
    {
        'id': 'YB001',
        'nom': 'Youssef BENNANI',
        'titre': 'Conseiller Crédit Senior',
        'specialite': 'immobilier',
        'agence': 'Hay Riad — Rabat',
        'telephone': '+212 5 37 XX XX 01',
        'email': 'y.bennani@albaridbank.ma',
        'photo_initiales': 'YB',
        'couleur': '#003087',
        'langues': ['fr', 'ar', 'darija'],
        'disponible': True,
    },
    {
        'id': 'SH002',
        'nom': 'Salma HAJJI',
        'titre': 'Conseillère Crédit',
        'specialite': 'consommation',
        'agence': 'Agdal — Rabat',
        'telephone': '+212 5 37 XX XX 02',
        'email': 's.hajji@albaridbank.ma',
        'photo_initiales': 'SH',
        'couleur': '#1a5276',
        'langues': ['fr', 'ar', 'darija', 'en'],
        'disponible': True,
    },
    {
        'id': 'KO003',
        'nom': 'Karim OUHADDOU',
        'titre': 'Conseiller Crédit Senior',
        'specialite': 'immobilier',
        'agence': 'Casa Centre — Casablanca',
        'telephone': '+212 5 22 XX XX 03',
        'email': 'k.ouhaddou@albaridbank.ma',
        'photo_initiales': 'KO',
        'couleur': '#1a5276',
        'langues': ['fr', 'darija'],
        'disponible': True,
    },
    {
        'id': 'NE004',
        'nom': 'Nadia ELHILALI',
        'titre': 'Responsable Crédit',
        'specialite': 'immobilier',
        'agence': 'Guéliz — Marrakech',
        'telephone': '+212 5 24 XX XX 04',
        'email': 'n.elhilali@albaridbank.ma',
        'photo_initiales': 'NE',
        'couleur': '#784212',
        'langues': ['fr', 'ar', 'darija'],
        'disponible': False,
    },
    {
        'id': 'MA005',
        'nom': 'Mohammed AARAB',
        'titre': 'Conseiller Crédit',
        'specialite': 'consommation',
        'agence': 'Centre — Fès',
        'telephone': '+212 5 35 XX XX 05',
        'email': 'm.aarab@albaridbank.ma',
        'photo_initiales': 'MA',
        'couleur': '#1e8449',
        'langues': ['fr', 'ar', 'darija'],
        'disponible': True,
    },
]


class ConseillerRouter:

    def __init__(self):
        self.conseillers = CONSEILLERS

    def trouver_conseiller(self, type_credit: str = 'immobilier',
                            langue: str = 'fr') -> dict:
        """
        Trouve le meilleur conseiller disponible
        selon le type de crédit et la langue.
        """
        # Filtrer par spécialité + disponibilité + langue
        candidats = [
            c for c in self.conseillers
            if c['disponible']
            and c['specialite'] == type_credit
            and langue in c['langues']
        ]

        # Fallback : spécialité seulement
        if not candidats:
            candidats = [
                c for c in self.conseillers
                if c['disponible'] and c['specialite'] == type_credit
            ]

        # Fallback total : n'importe quel conseiller disponible
        if not candidats:
            candidats = [c for c in self.conseillers if c['disponible']]

        if not candidats:
            return self.conseillers[0]  # toujours retourner quelqu'un

        return random.choice(candidats)

    def proposer_rappel(self, conseiller: dict) -> dict:
        """
        Génère des créneaux de rappel disponibles (prochains 2 jours ouvrés).
        """
        creneaux = []
        maintenant = datetime.now()
        jour = maintenant

        while len(creneaux) < 4:
            jour += timedelta(days=1)
            # Ignorer weekend
            if jour.weekday() >= 5:
                continue
            # Créneaux matin et après-midi
            for heure in ['09:00', '10:30', '14:00', '15:30']:
                creneaux.append({
                    'date':   jour.strftime('%A %d %B'),
                    'heure':  heure,
                    'label':  f"{jour.strftime('%a %d/%m')} à {heure}",
                })

        return {
            'conseiller': conseiller,
            'creneaux':   creneaux[:4],
        }

    def formater_carte_conseiller(self, conseiller: dict,
                                   langue: str = 'fr') -> dict:
        """Retourne les infos formatées pour l'affichage."""
        labels = {
            'fr': {
                'disponible':     '🟢 Disponible maintenant',
                'indisponible':   '🔴 Indisponible',
                'contact_direct': 'Contacter directement',
                'rappel':         'Demander un rappel',
            },
            'darija': {
                'disponible':     '🟢 Mwjud daba',
                'indisponible':   '🔴 Machi mwjud',
                'contact_direct': 'Contactiw directement',
                'rappel':         'T9lab rappel',
            },
            'ar': {
                'disponible':     '🟢 متاح الآن',
                'indisponible':   '🔴 غير متاح',
                'contact_direct': 'اتصل مباشرة',
                'rappel':         'طلب معاودة الاتصال',
            },
            'en': {
                'disponible':     '🟢 Available now',
                'indisponible':   '🔴 Unavailable',
                'contact_direct': 'Contact directly',
                'rappel':         'Request callback',
            },
        }
        l = labels.get(langue, labels['fr'])
        return {
            **conseiller,
            'statut_label': l['disponible'] if conseiller['disponible'] else l['indisponible'],
            'btn_contact':  l['contact_direct'],
            'btn_rappel':   l['rappel'],
        }
