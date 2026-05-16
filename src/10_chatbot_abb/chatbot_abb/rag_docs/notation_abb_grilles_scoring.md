# notation_abb_grilles_scoring

## Description

Ce document explique la notation officielle Al Barid Bank appliquée à chaque dossier de crédit, ce que chaque note signifie concrètement pour le client et le conseiller, et comment interpréter la probabilité de défaut.

## Qu'est-ce que la notation ABB

La notation ABB est un système de classement du risque crédit, similaire à une note scolaire. Elle est calculée automatiquement à partir du profil financier du client selon un modèle mathématique officiel validé par Al Barid Bank.

Elle complète le scoring machine learning pour donner une décision hybride plus fiable.

Deux modèles distincts existent :
- Modèle crédit immobilier (Barid Sakane).
- Modèle crédit consommation.

## Échelle de notation complète

### Crédit immobilier — du meilleur au moins bon

- BB- : profil excellent, risque très faible, crédit facilement accordé.
- B+ : profil très bon, risque faible, crédit généralement accordé.
- B : profil correct, risque modéré, vérification possible.
- B- : profil à surveiller, risque élevé, documents complémentaires requis.
- CCC+ : profil risqué, crédit difficile à obtenir.

### Crédit consommation — du meilleur au moins bon

- BBB : profil exceptionnel, risque minimal.
- BBB- : profil excellent, très faible risque.
- BB+ : profil très bon, risque faible, crédit facilement accordé.
- BB : profil bon, risque acceptable.
- BB- : profil moyen, quelques vérifications nécessaires.
- B+ : profil à risque modéré, dossier examiné de près.
- B : profil risqué, documents complémentaires souvent requis.
- B- : profil très risqué, crédit difficile.

## Probabilité de défaut PD-PIT

La probabilité de défaut PD-PIT est un pourcentage qui indique la probabilité statistique que le client ne rembourse pas son crédit dans les 12 prochains mois.

Explication pour le client :
- PD-PIT de 1% signifie que sur 100 clients avec ce profil, 1 seul ne rembourse pas. Vous avez 99% de chances de rembourser sans problème.
- PD-PIT de 5% signifie que 5 clients sur 100 ont des difficultés. Profil acceptable avec garanties.
- PD-PIT de 9% signifie un risque plus élevé nécessitant des vérifications supplémentaires.
- PD-PIT supérieur à 10% signifie un risque élevé, le crédit est difficile à obtenir.

Explication pour le conseiller :
- PD-PIT est calculé à court terme sur l'année en cours.
- PD-TTC est calculé sur tout le cycle économique, légèrement supérieur.
- Les deux valeurs sont utilisées ensemble pour la décision finale.

## Correspondance note et probabilité de défaut

Pour le crédit immobilier :
- BB- : PD-PIT entre 1.22% et 1.60%.
- B+ : PD-PIT entre 2.20% et 3.49%.
- B : PD-PIT entre 4.92% et 5.62%.
- B- : PD-PIT entre 7.00% et 9.17%.
- CCC+ : PD-PIT supérieur à 11%.

Pour le crédit consommation :
- BBB : PD-PIT 0.20%.
- BB+ : PD-PIT 0.52%.
- BB : PD-PIT 0.75%.
- BB- : PD-PIT 1.40%.
- B+ : PD-PIT entre 2.37% et 3.80%.
- B : PD-PIT entre 4.33% et 6.30%.
- B- : PD-PIT 7.74%.

## Décision hybride ML plus notation ABB

La décision finale combine deux analyses :
- Le modèle machine learning calcule une probabilité de défaut entre 0 et 100%.
- La notation ABB donne une note de risque indépendante.

Règles de décision combinée :
- ML favorable et ABB favorable → ACCORD.
- ML défavorable et ABB défavorable → REFUS.
- ML favorable mais ABB risqué → ALERTE, vérification conseiller requise.
- ML défavorable mais ABB favorable → REFUS avec prudence.

## Comment améliorer sa note ABB

Les facteurs qui améliorent la note ABB :
- Augmenter l'ancienneté bancaire chez Al Barid Bank.
- Réduire la durée du crédit demandé.
- Augmenter les revenus déclarés avec justificatifs.
- Avoir un historique de remboursement positif.
- Être fonctionnaire ou avoir un statut d'emploi stable.

Les facteurs qui dégradent la note ABB :
- Durée de crédit très longue.
- Revenus faibles par rapport au montant demandé.
- Ancienneté bancaire récente.
- Profession à revenus variables.

## Mots-clés RAG

notation ABB, note crédit, BBB, BB+, BB, BB-, B+, B, B-, CCC+, probabilité défaut, PD-PIT, PD-TTC, score crédit, grille notation, risque crédit, évaluation dossier, modèle scoring, immobilier notation, consommation notation, décision hybride, ML ABB
