# Simulations Crédit — Scénarios Avancés Al Barid Bank

## Formules de base (Bank Al-Maghrib — réglementation marocaine)

```
Mensualité max autorisée = Revenu mensuel net × 40%
Montant max empruntable  = Mensualité max × Durée (mois)
Taux d'endettement       = Mensualité ÷ Revenu × 100
Reste à vivre minimum    = 1 500 MAD/mois (seuil ABB)
Âge maximum fin de crédit = 60 ans (crédit consommation) | 63 ans (crédit immobilier)
```

---

## Scénario 1 — "Si je réduis le montant demandé"

**Formule :**
- Nouvelle mensualité = Nouveau montant ÷ Durée
- Nouveau taux = Nouvelle mensualité ÷ Revenu × 100

**Exemple :**
- Revenu : 8 000 MAD | Durée : 60 mois | Montant initial : 250 000 MAD | Taux actuel : 52%
- Réduction de 30 000 MAD → Nouveau montant : 220 000 MAD
- Nouvelle mensualité : 220 000 ÷ 60 = 3 667 MAD
- Nouveau taux : 3 667 ÷ 8 000 × 100 = **45.8%** (encore au-dessus de 40%)
- Pour atteindre exactement 40% : montant max = 8 000 × 40% × 60 = **192 000 MAD**

---

## Scénario 2 — "Si j'augmente la durée"

**Formule :**
- Mensualité corrigée = Montant ÷ Nouvelle durée
- Vérifier : Nouveau taux ≤ 40% ET Âge actuel + Nouvelle durée/12 ≤ 60 ans

**Exemple :**
- Revenu : 7 500 MAD | Montant : 300 000 MAD | Âge : 38 ans
- Sur 60 mois : mensualité = 5 000 MAD → taux = 66.7% ❌
- Sur 84 mois : mensualité = 3 571 MAD → taux = 47.6% ❌
- Sur 120 mois : mensualité = 2 500 MAD → taux = 33.3% ✓ | Âge fin = 48 ans ✓

---

## Scénario 3 — "Si mon salaire augmente"

**Formule :**
- Nouveau taux = Mensualité actuelle ÷ Nouveau salaire × 100
- Nouveau montant max = Nouveau salaire × 40% × Durée

**Exemple :**
- Mensualité actuelle : 3 000 MAD | Salaire actuel : 6 500 MAD → taux = 46.2% ❌
- Si salaire passe à 8 000 MAD : nouveau taux = 3 000 ÷ 8 000 × 100 = **37.5%** ✓
- Nouveau montant max sur 60 mois : 8 000 × 40% × 60 = 192 000 MAD

---

## Scénario 4 — "Avec un co-emprunteur"

**Principe :**
Le co-emprunteur (conjoint, parent, proche) peut combiner son revenu avec le vôtre.
Le taux d'endettement est calculé sur le revenu combiné.

**Conditions pour le co-emprunteur :**
- Avoir un emploi stable (CDI ou fonctionnaire) ou retraite
- Ne pas dépasser le taux d'endettement à 40% avec ses propres engagements
- Âge acceptable (fin du crédit avant 60 ans pour lui aussi)

**Formule :**
- Revenu combiné = Revenu demandeur + Revenu co-emprunteur
- Nouveau taux = Mensualité ÷ Revenu combiné × 100
- Nouveau montant max = Revenu combiné × 40% × Durée

**Exemple :**
- Demandeur : 6 000 MAD | Co-emprunteur (conjoint) : 4 000 MAD → Combiné : 10 000 MAD
- Mensualité max = 10 000 × 40% = 4 000 MAD
- Sur 120 mois : montant max = 4 000 × 120 = **480 000 MAD**

---

## Scénario 5 — "Durée optimale pour mon profil"

**Algorithme :**
1. Mensualité max = Revenu × 40%
2. Durée minimale nécessaire = ceil(Montant ÷ Mensualité max)
3. Durée maximale autorisée par âge = (60 − Âge) × 12
4. Durée optimale = max(Durée minimale, min(Durée souhaitée, Durée max par âge))

**Bornes produit Al Barid Bank :**
- Crédit consommation : 12 à 84 mois
- Crédit immobilier Salaflik Habitat : jusqu'à 25 ans (300 mois)
- Crédit fonctionnaires POSEF : jusqu'à 180 mois

---

## Scénario 6 — "Si je rembourse d'abord une dette existante"

**Formule :**
- Taux d'endettement actuel = Somme de toutes les mensualités ÷ Revenu × 100
- Si on rembourse une dette de X MAD/mois :
  - Nouveau taux = (Total mensualités − X) ÷ Revenu × 100
  - Capacité supplémentaire = X × Durée crédit souhaité

**Exemple :**
- Revenu : 9 000 MAD | Mensualités existantes : 2 000 MAD (voiture) + 1 000 MAD (conso)
- Taux actuel : 33.3%
- Capacité restante pour nouveau crédit : (40% × 9 000) − 3 000 = 600 MAD/mois
- Si on rembourse la voiture (2 000 MAD/mois) : capacité = 600 + 2 000 = 2 600 MAD/mois
- Sur 60 mois : peut emprunter 2 600 × 60 = **156 000 MAD** supplémentaires

---

## Produits crédit Al Barid Bank — Plafonds et conditions

| Produit | Montant max | Durée max | Public cible |
|---------|------------|-----------|--------------|
| Salaflik Conso | 500 000 MAD | 84 mois | Salariés secteur privé |
| Salaflik Habitat | 2 000 000 MAD | 300 mois | Achat/construction immobilier |
| POSEF Fonctionnaires | 500 000 MAD | 180 mois | Fonctionnaires et assimilés |
| Salaflik Retraités | 200 000 MAD | 84 mois | Pensionnés CMR/RCAR |
| Salaflik MRE | 3 000 000 MAD | 300 mois | Marocains résidant à l'étranger |

---

## Points de vigilance ABB spécifiques

- **Reste à vivre minimum :** 1 500 MAD/mois après toutes mensualités confondues
- **Âge maximum :** crédit doit se terminer avant les 60 ans du demandeur (conso) ou 63 ans (immobilier)
- **Ancienneté emploi :** minimum 6 mois pour conso, 12 mois recommandés pour dossier solide
- **Domiciliation de salaire :** obligatoire chez Al Barid Bank pour la plupart des produits
