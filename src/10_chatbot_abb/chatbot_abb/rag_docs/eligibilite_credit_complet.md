# Éligibilité Crédit Al Barid Bank — Guide Complet

Référence unique pour toutes les questions crédit : règles BAM, motifs de refus, amélioration dossier, scoring, FAQ.

---

## SECTION 1 — Règles BAM et Critères d'Éligibilité

### Règle R1 — Âge minimum et âge fin de crédit

| Produit | Âge minimum | Âge max à l'entrée | Âge max fin de crédit |
|---|---|---|---|
| Barid Salaf (consommation) | 20 ans | 65 ans | 70 ans |
| Salaflik Habitat (immobilier) | 25 ans | 58 ans | 63 ans |
| Retraités | — | — | 70 ans sous conditions |

**Formule de vérification :** âge actuel + durée du crédit (en années) ≤ seuil fin de crédit.

Exemples :
- Client 35 ans → durée max consommation = 35 ans (35 + 35 = 70)
- Client 45 ans demande 20 ans → âge fin = 65 ans → OK consommation / REFUS immobilier (65 > 63)
- Client 48 ans, durée 20 ans → âge fin = 68 ans → REFUS (dépasse 70 uniquement pour conso)

**Pourquoi 60-70 ans ?** L'âge légal de retraite est 60 ans (secteur privé) ou 63 ans (fonction publique depuis 2016). Après la retraite, les revenus baissent de 30 à 50%. La banque protège le client contre l'endettement à la retraite.

**Solutions si ce critère bloque :**
- Réduire la durée du crédit (mensualité augmente → combiner avec réduction du montant)
- Ajouter un co-emprunteur plus jeune
- Opter pour le crédit consommation (limite 70 ans) si le besoin s'y prête

### Règle R2 — Taux d'endettement (TED) maximum

**Formule :**
```
TED = (Total mensualités crédit en cours + nouvelle mensualité) ÷ Revenu mensuel net × 100
```

| Type de crédit | Seuil max | Texte réglementaire |
|---|---|---|
| Immobilier (Salaflik Habitat) | **40%** | Instruction BAM n°01/2019 — obligatoire toutes banques |
| Consommation (Barid Salaf) | **40%** (ABB) | Circulaire BAM, profil stable requis |
| Militaires / Forces de sécurité | **20%** | Prélèvement direct sur solde |

La limite de 40% est une **règle nationale**, pas une politique interne ABB. Elle s'applique à toutes les banques marocaines.

**Ce qui est inclus dans le TED :** mensualités immobilier, mensualités consommation, nouvelle mensualité demandée, engagements de caution ou co-emprunt actifs.

**Ce qui N'est PAS inclus :** loyer actuel, électricité, eau, dépenses courantes.

**Formule de capacité maximale :**
```
Mensualité max autorisée = Revenu net × 40%
Montant max empruntable = Mensualité max × Durée (en mois)
```

Exemple : Revenu 5 000 MAD → mensualité max = 2 000 MAD. Sur 120 mois = 240 000 MAD max.

### Règle R3 — Reste à vivre minimum

**Formule :**
```
Reste à Vivre = Revenu net mensuel − Total mensualités crédit
Minimum requis = 1 500 MAD × Nombre de personnes du foyer
```

| Composition du foyer | Minimum requis |
|---|---|
| 1 personne | 1 500 MAD |
| 2 personnes | 3 000 MAD |
| 3 personnes | 4 500 MAD |
| 4 personnes | 6 000 MAD |
| 5 personnes | 7 500 MAD |
| 6 personnes | 9 000 MAD |

Un client peut avoir un TED de 38% (sous seuil) mais être quand même refusé si son foyer est nombreux et le reste à vivre insuffisant. C'est un filet de sécurité complémentaire.

### Règle R4 — Emploi stable et revenus déclarés

| Statut | Condition |
|---|---|
| Fonctionnaire titulaire | Emploi public confirmé |
| Salarié CDI secteur privé | Contrat CDI actif |
| Salarié CDD | Renouvellement justifié, 24 mois de continuité |
| Profession libérale / indépendant | Activité déclarée depuis 3 ans minimum |
| Artisan / commerçant | Patente + bilans 3 ans |
| Retraité | Pension régulière justifiée |
| Sans emploi | Dossier non recevable |

**Revenus pris en compte :** salaire net (3 fiches de paie), revenus locatifs (contrat bail + fiscal), pension de retraite, primes contractuelles régulières, revenus du co-emprunteur.

**Revenus NON pris en compte :** revenus informels, primes exceptionnelles, aide familiale, revenus à l'étranger non rapatriés.

### Règle R5 — Ancienneté minimum dans le poste actuel

| Profil | Ancienneté minimale |
|---|---|
| Salarié CDI secteur privé | **12 mois** dans l'entreprise actuelle |
| Fonctionnaire titulaire | **6 mois** (statut protégé) |
| Contractuel CDD | **24 mois** avec justificatifs de renouvellement |
| Profession libérale | **3 ans** d'exercice |
| Artisan / commerçant | **3 ans** + bilans comptables certifiés |

L'ancienneté compte depuis la date d'embauche chez l'employeur **actuel**, pas depuis le début de la carrière. Un salarié qui vient de changer d'employeur il y a 8 mois sera refusé même si son salaire est attractif.

### Règle R6 — Ancienneté de la relation bancaire et flux

- **Ancienneté client ABB :** minimum **3 mois** de relation bancaire.
- **Flux mensuels :** mouvements créditeurs moyens **> 3 000 MAD/mois** sur les 3 derniers relevés.
- **Incidents :** zéro incident bancaire sur les 90 derniers jours (découvert, rejet de chèque, virement retourné).

**Solution :** domicilier son salaire sur le compte Al Barid Bank au moins 3 mois avant la demande.

### Ce qui se passe si une règle est violée

Le dossier est **automatiquement refusé** (décision REFUS ou NON ÉLIGIBLE) avant même d'aller au scoring ML. La décision est binaire : pas de compensation possible par d'autres facteurs positifs.

---

## SECTION 2 — Motifs de Refus Détaillés

### Ordre d'impact typique des facteurs

| Rang | Facteur | Fréquence |
|---|---|---|
| 1 | Taux d'endettement trop élevé | ~60% des refus |
| 2 | Âge en fin de crédit hors seuil | 2e cause, souvent avec durée longue |
| 3 | Reste à vivre insuffisant | Familles nombreuses + revenus moyens |
| 4 | Ancienneté professionnelle insuffisante | Jeunes actifs, changements d'emploi récents |
| 5 | Flux bancaire faible ou irrégulier | Domiciliation partielle, revenus informels |
| 6 | Historique crédit dégradé (SKIP) | Retards, impayés dans d'autres banques |
| 7 | Ancienneté relation client insuffisante | Moins de 3 mois chez ABB |

### Incidents de paiement et fichage BAM

**Les fichiers consultés :**
- **CIP (Centrale des Incidents de Paiement) BAM :** chèques sans provision, effets impayés, interdictions bancaires.
- **SKIP :** historique de tous les crédits dans toutes les banques marocaines.

**Situations → refus automatique :**
- Interdiction bancaire en cours (chèques sans provision non régularisés)
- Impayés de crédit en cours dans n'importe quelle banque marocaine
- Dossier contentieux ou judiciaire bancaire non soldé

**Types d'incidents SKIP :**
| Type | Impact | Délai de régularisation visible |
|---|---|---|
| Retard régularisé | Moyen | 3 à 6 mois après solde |
| Impayé en cours | Bloquant | Non éligible tant que non régularisé |
| Contentieux soldé | Très fort | 12 mois minimum post-régularisation |
| Incident soldé > 2 ans | Faible | Généralement effacé de l'analyse |

**Régularisation :** contacter la banque créancière, obtenir une attestation de régularisation, puis attendre 1 à 3 mois la mise à jour des fichiers BAM.

---

## SECTION 3 — Amélioration du Dossier

Un refus n'est pas définitif. Il reflète la situation à un instant T. Si cette situation change, la réponse peut changer.

### Levier 1 — Réduire le taux d'endettement

**Action 1.1 — Réduire le montant demandé**
Chaque tranche de 10 000 MAD retirée du capital réduit la mensualité de 40 à 80 MAD selon la durée. C'est la solution la plus directe.

**Action 1.2 — Allonger la durée de remboursement**
Passer de 15 à 20 ans peut réduire la mensualité de 15 à 20%. Contrainte : âge fin de crédit ≤ seuil autorisé. Inconvénient : coût total en intérêts plus élevé.

**Action 1.3 — Solder un crédit existant**
Rembourser un crédit en cours supprime sa mensualité du calcul. Délai d'effet : immédiat à la prochaine demande si justifié par attestation de solde.

**Action 1.4 — Ajouter un co-emprunteur**
Les revenus du co-emprunteur s'additionnent : base de calcul = revenu principal + revenu co-emprunteur. Le co-emprunteur doit remplir les mêmes critères (ancienneté, SKIP, âge). Peut diviser le TED par 1,5 à 2.

**Action 1.5 — Déclarer des revenus complémentaires**
Revenus locatifs (contrat bail + déclaration fiscale), pensions, dividendes justifiés. Ces revenus augmentent le dénominateur du calcul.

### Levier 2 — Améliorer le reste à vivre

- Réduire le montant ou la durée → mensualité plus faible → reste à vivre augmente.
- Ajouter un co-emprunteur → revenus combinés → reste à vivre augmente.
- Déclarer des revenus complémentaires stables et justifiés.

### Levier 3 — Stabilité professionnelle

Si ancienneté insuffisante : attendre d'atteindre le seuil requis.
- Si ancienneté actuelle = 8 mois → attendre 4 mois.
- Utiliser ce délai pour travailler les autres leviers (solder crédits, améliorer flux bancaires).

Pour les indépendants : présenter des bilans comptables certifiés des 2 dernières années. La régularité des revenus pèse plus que le niveau absolu.

### Levier 4 — Assainir la relation bancaire

- Domicilier son salaire sur le compte Al Barid Bank si ce n'est pas le cas.
- Gérer son compte sans incident pendant 3 mois (mettre en place des alertes SMS).
- Constituer un matelas de sécurité d'au moins 1 000 MAD en permanence.
- Les virements réguliers sont mieux valorisés que les dépôts espèces sporadiques.

### Levier 5 — Situation SKIP

1. Consulter son propre SKIP auprès de Bank Al-Maghrib (CIN + demande écrite).
2. Régulariser les impayés : contacter la banque créancière, négocier un plan d'apurement, obtenir une attestation de régularisation.
3. Patienter 3 à 6 mois après régularisation avant de re-soumettre.

### Délais réalistes selon le problème

| Problème | Action prioritaire | Délai min avant re-demande |
|---|---|---|
| TED > 40% | Réduire montant ou solder crédit | Immédiat (recalcul) |
| Ancienneté insuffisante | Attendre | Selon mois manquants |
| Incident bancaire récent | Assainir le compte | 3 mois après dernier incident |
| SKIP négatif actif | Régulariser + attendre | 3 à 6 mois post-régularisation |
| Âge fin crédit hors seuil | Réduire durée + montant | Immédiat (recalcul) |
| Flux bancaires faibles | Domicilier salaire | 3 mois de nouveaux relevés |
| Reste à vivre insuffisant | Ajouter co-emprunteur | Immédiat si co-emprunteur éligible |

### Ce qui ne change rien au résultat

- Simplement attendre sans changer sa situation financière.
- Déposer la même demande dans une autre agence.
- Présenter les mêmes documents en espérant un résultat différent.

### Checklist avant une nouvelle demande

```
□ TED (mensualités totales / revenu) < 40%
□ Reste à vivre > 1 500 MAD × nombre de personnes du foyer
□ Ancienneté professionnelle ≥ 12 mois
□ Aucun incident bancaire sur les 90 derniers jours
□ Flux mensuels moyens ≥ 3 000 MAD sur le compte Al Barid Bank
□ Ancienneté du compte ≥ 3 mois
□ Situation SKIP propre (impayés régularisés si applicable)
□ Âge + durée ≤ seuil autorisé selon le produit
□ Justificatifs complets et récents (< 3 mois)
```

---

## SECTION 4 — Scoring et Décision

### Les 4 décisions possibles

| Décision | Signification |
|---|---|
| **ACCORD** | ML et ABB favorables, règles respectées → approbation automatique |
| **ALERTE** | Divergence ML/ABB ou valeurs proches des seuils → examen humain (conseiller) |
| **REFUS** | ML et ABB défavorables ou règle d'éligibilité violée → refus automatique |
| **NON ÉLIGIBLE** | Règle BAM ou ABB bloquante détectée avant le scoring |

### Seuil de décision ML

- Probabilité de défaut calculée entre 0 et 100%.
- Seuil de décision interne : **56%**.
- Au-delà → risque de défaut élevé → tendance refus.
- En dessous → profil favorable → tendance accord.

### Co-emprunteur : impact et limites

Un co-emprunteur peut améliorer le TED (revenus cumulés) mais **ne supprime pas** :
- La contrainte d'âge fin de crédit
- La contrainte d'ancienneté (chaque emprunteur doit remplir les critères individuellement)
- Les incidents SKIP (vérification individuelle)

### Garantie immobilière

Une garantie (bien immobilier) peut réduire le risque perçu mais ne supprime pas les contraintes réglementaires BAM (TED ≤ 40%, âge fin crédit). La garantie est surtout utilisée en crédit immobilier — peu applicable au crédit consommation standard. Option à étudier en agence.

### Processus de recours

1. Demander une explication écrite motivée auprès du conseiller en agence.
2. Saisir le service Réclamations Al Barid Bank (délai de réponse : 10 jours ouvrables).
3. En cas de désaccord persistant : saisir le **Médiateur Bancaire** auprès de Bank Al-Maghrib.

Le client peut accéder à l'explication de la décision sous 30 jours.

---

## SECTION 5 — FAQ

**Q : Peut-on être refusé même avec un bon salaire ?**
R : Oui. Un salaire élevé ne garantit pas l'acceptation si les charges actuelles sont élevées (TED), si le foyer est nombreux (reste à vivre insuffisant), si les revenus ne sont pas traçables (flux bancaires faibles), ou si des incidents de paiement sont présents.

**Q : Pourquoi 41% est refusé mais 39% accepté ?**
R : La limite de 40% est un seuil réglementaire strict fixé par Bank Al-Maghrib. Comme une limite de vitesse : c'est une règle binaire, pas une question de gravité du dépassement.

**Q : Si j'attends 6 mois, mon dossier sera-t-il accepté automatiquement ?**
R : Non. L'attente seule n'améliore rien. Ce qui peut changer : une hausse de salaire, le remboursement d'un crédit existant, la réduction du montant demandé, ou l'atteinte de l'ancienneté requise.

**Q : Si j'ajoute un co-emprunteur, comment ça change les calculs ?**
R : Les revenus du co-emprunteur s'ajoutent au dénominateur. Exemple : vous gagnez 5 000 MAD et le co-emprunteur 4 000 MAD → base de calcul = 9 000 MAD → TED = mensualité ÷ 9 000. Cela permet souvent de ramener le TED sous 40%.

**Q : Mon conjoint a-t-il son mot à dire si je fais la demande seul ?**
R : Si vous faites la demande seul, les revenus du conjoint ne sont pas pris en compte (sauf s'il est co-emprunteur), mais la taille du foyer (pour le reste à vivre) est prise en compte.

**Q : Le refus signifie-t-il que je suis "interdit bancaire" ?**
R : Non. Un refus de crédit est une décision commerciale basée sur votre profil de risque. Ce n'est pas une interdiction bancaire. Vous conservez votre compte et pouvez redéposer quand votre situation s'améliore.

**Q : Est-ce que refuser l'assurance vie affecte la décision ?**
R : Pour le crédit immobilier, l'assurance décès-invalidité est obligatoire. Refuser de la souscrire empêche l'obtention du crédit.

**Q : Cette règle des 40% vient de BAM ou d'Al Barid Bank ?**
R : Elle vient de Bank Al-Maghrib (Instruction n°01/2019). Al Barid Bank est obligée de l'appliquer. Elle s'applique à toutes les banques marocaines.

**Q : La banque peut-elle faire une exception ?**
R : Les critères TED (40%), âge maximum et SKIP sont des règles fermes basées sur les directives BAM. Il n'y a pas de marge de dérogation sur ces points.

**Q : Y a-t-il des critères discriminatoires dans le scoring ?**
R : Non. Le système ne prend en compte aucun critère discriminatoire (sexe, origine, religion). Seules des données financières objectives sont analysées. C'est une obligation légale (Loi n°103-12 et directives BAM).

---

## SECTION 6 — Glossaire

| Terme | Définition |
|---|---|
| TED / Taux d'endettement | Part du revenu net mensuel consacrée aux remboursements crédit (max 40%) |
| Reste à vivre | Ce qui reste après toutes les mensualités — min 1 500 MAD/personne du foyer |
| SKIP | Bureau de crédit marocain centralisant l'historique de tous les crédits bancaires nationaux |
| CIP | Centrale des Incidents de Paiement — liste BAM des chèques sans provision et interdictions |
| Flux bancaire | Mouvements créditeurs mensuels sur le compte (min 3 000 MAD/mois) |
| Co-emprunteur | Personne s'engageant solidairement ; ses revenus sont intégrés au calcul TED |
| Scoring | Note calculée automatiquement à partir du profil financier du client |
| Instruction BAM n°01/2019 | Texte réglementaire fixant le plafond TED à 40% pour le crédit immobilier |
| Délai de rétractation | 7 jours après signature du contrat de crédit |

---

## SECTION 7 — Mots-clés et Synonymes RAG

éligibilité crédit, conditions crédit, taux endettement 40%, TED, reste à vivre 1500, âge fin crédit 60 ans 70 ans, emploi stable, ancienneté 1 an 12 mois, refus crédit, motif refus, SKIP, CIP, incidents de paiement, interdiction bancaire, améliorer dossier, que faire pour être accepté, comment passer, baisser mensualité, réduire montant, co-emprunteur, solder crédit, delai redepôt, recours refus, mediateur bancaire, règles BAM, Bank Al-Maghrib, R1 R2 R3 R4 R5, règles ABB, critères acceptation, dossier crédit Maroc, calcul éligibilité, être refusé, pourquoi refusé, solution refus, comment améliorer mon dossier, que faire pour améliorer mon dossier, augmenter mes chances, j'ai été refusé que faire, je suis refusé quoi faire, comment être accepté, ma demande est refusée, mon crédit est refusé, peut-on encore être accepté, délai minimum, attendre combien de temps, redéposer dossier, dossier refusé amélioration, levier amélioration crédit, montant maximum, capacité emprunt, mensualité maximum autorisée, formule TED, calcul mensualité

## Expressions Darija

- Ma3nditich khidma → règle R4 refus emploi
- L-mudda kbira → problème âge fin crédit
- L-qist kbir → problème taux endettement TED
- 3andek wach ybqa → reste à vivre
- Qadimiya ma kifaych → ancienneté insuffisante
- Kifach n7assen dossier → comment améliorer mon dossier
- Wach kayn 7al → y a-t-il une solution
