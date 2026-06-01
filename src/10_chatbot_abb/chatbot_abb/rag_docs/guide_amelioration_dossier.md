# Guide Complet : Améliorer son Dossier de Crédit — Al Barid Bank

> **Usage RAG** : Ce document est la source de référence pour toutes les questions relatives à l'amélioration d'un dossier refusé, aux délais de ré-éligibilité, aux leviers d'action concrets et aux critères de scoring interne. Priorité haute sur tout fallback LLM pour ces topics.

---

## Contexte : Pourquoi un refus n'est pas définitif

Chez Al Barid Bank, une décision de refus signifie que, **au moment de la demande**, le profil financier présente un ou plusieurs critères qui dépassent les seuils de sécurité définis par la politique de crédit de la banque (conformément aux directives de Bank Al-Maghrib).

Un refus n'est **pas** :
- Une décision permanente
- Un jugement sur la personne
- Irrévocable si les conditions changent

Un refus **est** :
- Une photographie de la situation financière à un instant T
- Un signal sur les leviers à corriger
- Réversible avec des actions ciblées sur 3 à 6 mois

---

## Levier 1 — Réduire le Taux d'Endettement (règle des 40%)

### Comprendre la règle
Le taux d'endettement est calculé ainsi :
```
Taux d'endettement = (Total mensualités crédit / Revenu net mensuel) × 100
```
**Seuil maximum autorisé : 40%**
Exemple : Revenu 5 000 MAD → mensualités totales ≤ 2 000 MAD

### Actions concrètes

**Action 1.1 — Réduire le montant demandé**
- Chaque tranche de 10 000 MAD retirée du capital réduit la mensualité d'environ 40 à 80 MAD selon la durée
- Formule rapide : `nouveau_montant = revenu × 0.40 / taux_mensuel × (1+taux_mensuel)^duree / ((1+taux_mensuel)^duree - 1)`
- Simulation recommandée : tester des réductions de 5%, 10%, 15% du montant initial

**Action 1.2 — Allonger la durée de remboursement**
- Passer de 15 ans à 20 ans peut réduire la mensualité de 15 à 20%
- Contrainte absolue : **âge en fin de crédit ≤ 63 ans** pour l'immobilier, **≤ 70 ans** pour la consommation
- Exemple : client de 45 ans → durée max immobilier = 18 ans (45 + 18 = 63)

**Action 1.3 — Solder les petits crédits en cours**
- Un crédit consommation de 300 MAD/mois soldé libère 300 MAD de capacité de remboursement
- Priorité : solder les crédits à mensualité élevée relative (taux > 8%)
- Délai d'effet : immédiat à la prochaine demande si justifié par attestation de solde

**Action 1.4 — Ajouter un co-emprunteur**
- Les revenus du co-emprunteur sont cumulés : `revenu_foyer = revenu_principal + revenu_coemprunteur`
- Le co-emprunteur doit remplir les mêmes critères d'éligibilité (ancienneté, SKIP, âge)
- Impact : peut diviser le taux d'endettement par 1,5 à 2 selon les profils

---

## Levier 2 — Le Reste à Vivre (Minimum Vital)

### Définition et seuil
Après paiement de **toutes** les charges (loyer, crédits, nouvelle mensualité) :
```
Reste à vivre = Revenu net - Total charges - Nouvelle mensualité
```
**Seuil minimum : 1 500 MAD par membre du foyer**

Exemple : Famille de 3 personnes → reste à vivre minimum = 4 500 MAD

### Actions concrètes

**Action 2.1 — Déclarer tous les revenus stables**
Revenus acceptés par Al Barid Bank :
- Salaire net (justifié par 3 dernières fiches de paie)
- Primes régulières contractuelles (mentionnées dans le contrat de travail)
- Revenus locatifs (justifiés par contrat de bail + relevé fiscal)
- Pension de retraite
- Revenus d'activité secondaire déclarée (auto-entrepreneur avec bilan)

Revenus **non** pris en compte :
- Revenus informels non déclarés
- Primes exceptionnelles non contractuelles
- Aide familiale

**Action 2.2 — Optimiser la composition du dossier**
- Fournir le contrat de travail complet (pas seulement la fiche de paie) pour prouver la stabilité
- Attestation de travail récente (< 3 mois) avec mention du salaire
- Relevés bancaires des 3 derniers mois montrant des flux réguliers

---

## Levier 3 — Stabilité Professionnelle

### Critère d'ancienneté
**Seuil minimum : 12 mois d'ancienneté dans l'emploi actuel**

Statuts et traitement :
| Statut | Condition d'éligibilité |
|--------|------------------------|
| Fonctionnaire titulaire | Éligible dès titularisation |
| Salarié CDI secteur privé | 12 mois minimum dans l'entreprise actuelle |
| Salarié CDD | Non éligible en général (cas par cas) |
| Auto-entrepreneur | 24 mois de bilans positifs consécutifs |
| Artisan / Commerçant | 24 mois de bilans + régularité démontrée |
| Retraité | Éligible (pension = revenu stable) |

### Actions concrètes

**Action 3.1 — Patienter jusqu'à l'ancienneté requise**
- Si ancienneté actuelle = 8 mois → attendre 4 mois avant de re-soumettre
- Utiliser ce délai pour travailler les autres leviers (solder crédits, améliorer flux bancaires)

**Action 3.2 — Pour les indépendants**
- Présenter les bilans comptables des 2 dernières années certifiés par un expert-comptable
- Éviter de demander un crédit dans les 3 mois suivant une période de faible activité
- La régularité des revenus pèse plus que le niveau absolu

---

## Levier 4 — Assainir la Relation Bancaire Al Barid Bank

### Critères vérifiés par le système

**Flux mensuel minimum : 3 000 MAD/mois** en dépôts sur le compte Al Barid Bank
- Calculé sur la moyenne des 3 derniers mois
- Inclut virements salaire, dépôts espèces réguliers

**Incidents bancaires : zéro sur 90 jours**
Incidents rédhibitoires :
- Découvert non autorisé
- Rejet de chèque
- Virement retourné
- Saisie sur compte

**Ancienneté du compte : minimum 3 mois**
- Un compte récent = historique insuffisant pour l'analyse comportementale

### Actions concrètes

**Action 4.1 — Gérer son compte sans incident pendant 3 mois**
- Mettre en place des alertes SMS/app pour éviter les découverts
- Constituer un matelas de sécurité d'au moins 1 000 MAD en permanence
- Éviter les chèques si le solde n'est pas garanti

**Action 4.2 — Augmenter les flux entrants déclarés**
- Domicilier son salaire sur le compte Al Barid Bank si ce n'est pas le cas
- Les virements réguliers sont mieux valorisés que les dépôts espèces sporadiques

---

## Levier 5 — Situation SKIP (Bank Al-Maghrib)

### Qu'est-ce que le SKIP ?
Le **Système de Gestion des Informations de Crédit** (SKIP) est la centrale des risques de Bank Al-Maghrib. Toutes les banques marocaines y reportent les incidents de paiement. Al Barid Bank le consulte **systématiquement** à chaque demande de crédit.

### Types d'incidents SKIP
| Type | Impact sur le score | Délai de régularisation visible |
|------|--------------------|---------------------------------|
| Retard de paiement régularisé | Moyen | 3 à 6 mois après solde |
| Impayé en cours | Bloquant | Non éligible tant que non régularisé |
| Contentieux (crédit cédé) | Très fort | 12 mois minimum après régularisation |
| Incident soldé > 2 ans | Faible | Généralement effacé de l'analyse |

### Actions concrètes

**Action 5.1 — Consulter son propre SKIP**
- Possible auprès de Bank Al-Maghrib en personne (siège ou agences régionales)
- Document requis : CIN + demande écrite
- Délai : quelques jours ouvrables

**Action 5.2 — Régulariser les impayés**
- Contacter directement la banque créancière pour négocier un plan d'apurement
- Obtenir une **attestation de régularisation** datée et signée
- Fournir cette attestation dans le dossier Al Barid Bank

**Action 5.3 — Respecter le délai post-régularisation**
- Même après régularisation, patienter 3 à 6 mois avant de re-soumettre
- Ce délai permet au score SKIP de se mettre à jour dans le système national

---

## Levier 6 — Agir sur le Critère d'Âge en Fin de Crédit

### Règle absolue
```
Âge actuel + Durée du crédit (en années) ≤ 63 ans (immobilier) ou 70 ans (consommation)
```

### Ce levier ne peut pas être contourné
L'âge en fin de crédit est une règle **non négociable**. Les seules solutions sont :

**Solution 6.1 — Réduire la durée du crédit**
- Si trop court → mensualité trop élevée → taux d'endettement dépasse 40%
- Dans ce cas, combiner avec réduction du montant ou ajout de co-emprunteur

**Solution 6.2 — Ajouter un co-emprunteur plus jeune**
- L'âge retenu est celui du co-emprunteur le plus jeune dans certains produits
- Vérifier les conditions spécifiques selon le type de crédit

**Solution 6.3 — Opter pour un produit différent**
- Crédit consommation (limite 70 ans) vs crédit immobilier (limite 63 ans)
- Si l'âge bloque le crédit immobilier, explorer si un crédit consommation couvre le besoin partiel

---

## Checklist de Ré-éligibilité — Avant de re-soumettre

Vérifier **tous** ces points avant une nouvelle demande :

```
□ Taux d'endettement (mensualités totales / revenu) < 40%
□ Reste à vivre > 1 500 MAD × nombre de personnes du foyer
□ Ancienneté professionnelle ≥ 12 mois
□ Aucun incident bancaire sur les 90 derniers jours
□ Flux mensuels moyens ≥ 3 000 MAD sur le compte Al Barid Bank
□ Ancienneté du compte ≥ 3 mois
□ Situation SKIP propre (impayés régularisés si applicable)
□ Âge + durée ≤ 63 ans (immobilier) ou 70 ans (consommation)
□ Justificatifs complets et récents (< 3 mois)
```

---

## Délais réalistes selon le problème

| Problème identifié | Action prioritaire | Délai minimum avant re-demande |
|-------------------|-------------------|-------------------------------|
| Taux d'endettement > 40% | Réduire montant ou solder crédit | Immédiat (recalcul) |
| Ancienneté insuffisante | Attendre | Selon mois manquants |
| Incident bancaire récent | Assainir le compte | 3 mois après dernier incident |
| SKIP négatif actif | Régulariser + attendre | 3 à 6 mois post-régularisation |
| Âge en fin de crédit | Réduire durée + montant | Immédiat (recalcul) |
| Flux bancaires faibles | Domicilier salaire | 3 mois de nouveaux relevés |
| Reste à vivre insuffisant | Ajouter co-emprunteur | Immédiat si co-emprunteur éligible |

---

## Questions fréquentes après un refus

**Q : Puis-je re-soumettre immédiatement ?**
R : Oui, techniquement. Mais sans modifier les paramètres bloquants, la décision sera identique. Il est fortement conseillé d'agir sur au moins un levier avant de re-soumettre.

**Q : Mon dossier restera-t-il dans le système ?**
R : La demande est enregistrée. Un délai de 3 à 6 mois entre deux demandes est recommandé pour ne pas accumuler les consultations SKIP négatives.

**Q : La banque peut-elle faire une exception ?**
R : Les critères de taux d'endettement (40%), d'âge maximum et de SKIP sont des règles fermes basées sur les directives de Bank Al-Maghrib. Il n'y a pas de marge de dérogation sur ces points spécifiques.

**Q : Est-ce que le simulateur en ligne reflète les vrais critères ?**
R : Oui. Le simulateur utilise les mêmes règles que l'algorithme de décision. Un scénario qui passe le simulateur a de très bonnes chances d'être accepté, sous réserve que les justificatifs correspondent aux données déclarées.

---

*Document interne RAG — Al Barid Bank Chatbot v1.0 — Mise à jour : 2025*
*Sources : Politique de crédit Al Barid Bank, Circulaire BAM 2/W/2019, procédures internes*