# guide_conseiller_interne_scoring

## Description

Ce document est destiné exclusivement aux conseillers internes Al Barid Bank. Il explique comment lire, interpréter et traiter un dossier de crédit dans l'interface interne, comment utiliser les résultats SHAP, et comment prendre une décision éclairée.

## Structure d'un dossier dans l'interface interne

Chaque dossier soumis par un client depuis l'interface digitale apparaît automatiquement dans l'espace conseiller avec les informations suivantes.

### Informations client anonymisées

- Identifiant du dossier.
- Date et heure de soumission.
- Type de crédit demandé.
- Montant et durée.

### Indicateurs financiers clés

- Revenu mensuel net.
- Mensualité calculée.
- Taux d'endettement calculé.
- Reste à vivre calculé.
- Âge actuel et âge à la fin du crédit.

### Résultats de scoring

- Probabilité de défaut ML entre 0 et 100%.
- Seuil de décision à 56%.
- Marge entre la probabilité et le seuil.
- Décision du modèle ML : BON PAYEUR ou DÉFAUT.
- Note ABB officielle.
- PD-PIT et PD-TTC.

### Décision hybride finale

- ACCORD : ML et ABB favorables ensemble.
- ALERTE : divergence entre ML et ABB, ou valeurs proches des seuils.
- REFUS : ML et ABB défavorables, ou règle d'éligibilité violée.
- NON ÉLIGIBLE : une règle BAM ou ABB bloquante a été détectée avant le scoring.

## Comment lire les résultats SHAP

Le tableau SHAP présente les 5 variables les plus influentes du dossier.

Lecture du tableau :
- Colonne variable : nom lisible de la variable (exemple : Taux d'endettement).
- Colonne valeur SHAP : un nombre positif ou négatif indiquant l'influence.
- Colonne direction : RISQUE si la variable augmente le risque, PROTECTEUR si elle le réduit.
- Colonne document suggéré : le document à demander au client si la variable est en RISQUE.

### Règle d'interprétation

Un dossier avec plusieurs variables RISQUE ayant des valeurs SHAP élevées (supérieures à 0.20) est un dossier à surveiller même si la décision finale est ACCORD.

Un dossier avec une variable PROTECTEUR dominante (inférieure à -0.40) est un dossier avec un atout fort qui peut compenser des points faibles.

## Les décisions du conseiller

Le conseiller dispose de trois boutons de décision.

### VALIDER

Utiliser quand :
- Le dossier est ACCORD ou ALERTE avec documents complets.
- Les variables SHAP ne révèlent pas de risque caché.
- Le profil client est cohérent avec les revenus déclarés.

### DOCS MANQUANTS

Utiliser quand :
- Le dossier est ALERTE et des documents complémentaires sont nécessaires.
- Une variable SHAP RISQUE suggère un document non encore fourni.
- Les relevés de compte montrent des irrégularités à clarifier.

Le client est automatiquement notifié pour fournir les documents manquants.

### REFUSER

Utiliser quand :
- Les documents fournis ne correspondent pas aux déclarations.
- Une fraude documentaire est suspectée.
- Le dossier ACCORD ou ALERTE révèle des informations cachées.
- Le conseiller dispose d'informations supplémentaires non capturées par le modèle.

## Signaux d'alerte à vérifier manuellement

Ces situations nécessitent une vérification humaine même si le modèle dit ACCORD :

Signal 1 — Revenu élevé avec ancienneté très courte :
Vérifier la cohérence entre le salaire déclaré et l'ancienneté. Un revenu de 15 000 MAD avec 2 mois d'ancienneté mérite vérification.

Signal 2 — Taux d'endettement exactement à 40% :
Vérifier que toutes les charges existantes ont bien été déclarées. Les clients omettent parfois certains crédits en cours.

Signal 3 — Âge fin crédit à 59 ou 60 ans :
Vérifier que la règle R1b est bien respectée. S'assurer que la durée n'a pas été artificiellement réduite pour passer sous la limite.

Signal 4 — Variable SHAP RISQUE sur l'historique externe très élevée :
Contacter le bureau de crédit ou demander attestation bonne conduite autre banque.

Signal 5 — Montant très proche du maximum autorisé :
Pour crédit immobilier proche de 2 000 000 MAD ou crédit conso proche de 500 000 MAD, vérification renforcée recommandée.

## Planification du rappel téléphonique

Lorsqu'un rappel est nécessaire :
- Vérifier les créneaux disponibles dans l'interface.
- Noter le numéro du client.
- Confirmer le créneau choisi.
- Mentionner dans les notes internes l'objet de l'appel.

Créneaux standard proposés : du lundi au vendredi entre 9h00 et 15h30.

## Notes internes — bonnes pratiques

Les notes internes sont confidentielles et ne sont pas visibles par le client.

Bonnes pratiques :
- Mentionner toujours la variable SHAP principale qui a motivé la décision.
- Noter les documents demandés et ceux reçus.
- Indiquer la date du prochain contact prévu.
- En cas de refus manuel, indiquer la raison précise.

## Conformité et obligations légales

Le conseiller doit s'assurer que :
- Toutes les vérifications KYC ont été effectuées.
- Les règles anti-blanchiment sont respectées.
- La décision est justifiée et traçable.
- Le client peut accéder à l'explication de la décision sous 30 jours.
- Le médiateur bancaire est mentionné en cas de refus contesté.

## Mots-clés RAG

conseiller interne, espace conseiller, lecture dossier, décision crédit, valider dossier, refuser dossier, docs manquants, variables SHAP conseiller, signaux alerte, vérification manuelle, notes internes, rappel téléphonique, conformité KYC, traçabilité décision, interface interne Al Barid Bank
