# explication_shap_decision_client_conseiller

## Description

Ce document explique comment interpréter les facteurs SHAP qui influencent la décision de crédit, en langage accessible pour le client et en langage technique pour le conseiller interne.

## Qu'est-ce que l'analyse SHAP

SHAP est un outil mathématique qui explique pourquoi le modèle machine learning a pris une décision particulière. Il identifie les variables du profil client qui ont le plus influencé le résultat, positivement ou négativement.

Pour le client, ces variables sont traduites en explications humaines simples.
Pour le conseiller, elles sont présentées avec leur valeur numérique et leur direction d'influence.

## Les deux directions d'influence

Chaque variable SHAP a une direction :

Direction RISQUE (valeur positive) :
- La variable augmente la probabilité de défaut.
- Elle joue contre le client dans la décision.
- Elle est affichée en rouge dans l'interface conseiller.

Direction PROTECTEUR (valeur négative) :
- La variable réduit la probabilité de défaut.
- Elle joue en faveur du client.
- Elle est affichée en vert dans l'interface conseiller.

## Les variables SHAP les plus importantes — explication pour le client

### Historique de crédit externe

Ce que ça signifie pour le client :
Votre comportement de remboursement passé auprès d'autres banques ou organismes financiers est une information clé. Un bon historique joue fortement en votre faveur. Un historique absent ou négatif crée une incertitude.

Ce que le conseiller peut demander :
Attestation de bonne conduite bancaire d'un autre établissement. Historique de remboursement d'un crédit précédent.

### Taux d'endettement

Ce que ça signifie pour le client :
La proportion de vos revenus déjà consacrée aux mensualités. Plus ce taux est proche ou supérieur à 40%, plus il pèse négativement sur votre dossier.

Ce que le conseiller peut demander :
Justificatifs de revenus complémentaires. Preuve de remboursement d'un crédit existant.

### Ancienneté dans l'emploi

Ce que ça signifie pour le client :
Depuis combien de temps vous travaillez dans votre poste actuel. Plus vous êtes en poste depuis longtemps, plus cela rassure la banque sur la stabilité de vos revenus.

Ce que le conseiller peut demander :
Contrat CDI ou attestation de travail avec date d'embauche. Bulletins de salaire sur plusieurs mois.

### Durée du crédit

Ce que ça signifie pour le client :
Une durée très longue augmente le risque perçu car la situation financière peut changer sur une longue période. Elle peut aussi poser problème avec la règle d'âge à la fin du crédit.

Ce que le conseiller peut proposer :
Réduire la durée du crédit si l'âge du client le permet. Ou réduire le montant pour conserver une durée raisonnable.

### Montant de la mensualité

Ce que ça signifie pour le client :
Plus la mensualité est élevée par rapport à votre revenu, plus le risque augmente. L'objectif est d'avoir une mensualité confortable qui ne dépasse pas 40% de vos revenus.

### Ancienneté bancaire chez Al Barid Bank

Ce que ça signifie pour le client :
Depuis combien de temps vous êtes client Al Barid Bank. Un client fidèle de longue date inspire davantage confiance. Un nouveau client est moins connu de la banque.

Ce que le conseiller peut noter :
Un client avec faible ancienneté bancaire mais bon profil global peut être accepté avec des garanties supplémentaires.

### Disponibilité de données externes

Ce que ça signifie pour le client :
Indique si des informations de crédit vous concernant sont disponibles auprès des organismes externes. L'absence de données crée une incertitude qui peut peser négativement.

### Genre du demandeur

Ce que ça signifie pour le conseiller :
Cette variable reflète une différence statistique observée dans les données historiques. Elle ne constitue pas un critère de discrimination mais une observation du modèle sur les données passées.

## Comment le conseiller lit les résultats SHAP

Le conseiller dispose dans son interface d'un tableau des 5 variables les plus influentes avec pour chacune :
- Le nom en langage humain.
- La valeur numérique SHAP.
- La direction RISQUE ou PROTECTEUR.
- Un document suggéré à demander si la variable est en RISQUE.

Exemple de lecture pour un dossier ALERTE :
- Taux d'endettement : +0.31 RISQUE → demander justificatifs revenus complémentaires.
- Ancienneté emploi : +0.18 RISQUE → vérifier contrat de travail.
- Historique crédit externe : -0.41 PROTECTEUR → point positif à valoriser.

## Ce que le client peut demander au chatbot

Questions fréquentes et ce que le chatbot peut expliquer :
- Pourquoi mon dossier est refusé ou en alerte → explication SHAP en langage simple.
- Quels documents peuvent améliorer ma situation → basé sur les variables RISQUE.
- Puis-je réduire le montant pour être accepté → simulation avec nouveaux calculs.
- Quel conseiller peut m'aider → mise en contact avec conseiller crédit.

## Ce que le chatbot ne peut pas faire

- Modifier la décision du modèle.
- Garantir un accord en cas de redépôt.
- Contourner les règles BAM.
- Donner des informations confidentielles du dossier d'un autre client.

## Mots-clés RAG

SHAP, explicabilité, variables crédit, facteurs décision, taux endettement SHAP, ancienneté emploi SHAP, historique crédit, risque protecteur, explication décision, conseiller crédit, documents suggérés, amélioration dossier, scoring ML explication, transparence crédit, intelligence artificielle crédit
