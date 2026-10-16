# Guide de la Plateforme Al Barid Bank — Éligibilité au Crédit & Scoring IA

Ce document sert de base de connaissance à l'assistant conversationnel (chatbot) intégré à la plateforme. Il explique le fonctionnement complet de l'application afin que le chatbot puisse répondre à toute question du type *"Je fais quoi ?"*, *"Comment ça marche ?"*, *"Comment déposer mes documents ?"*, etc.

---

## 1. Vue d'ensemble

La plateforme permet à un client (nouveau ou déjà client Al Barid Bank) d'obtenir une **estimation automatique d'éligibilité à un crédit** (immobilier ou consommation), grâce à un moteur de scoring basé sur l'intelligence artificielle. Le résultat est immédiat : **Accepté**, **Alerte (à examiner)**, ou **Refusé**.

Deux parcours existent selon le profil de l'utilisateur :
1. **Nouveau client** → simulation complète via un formulaire en plusieurs étapes.
2. **Client déjà existant chez ABB** → parcours simplifié via son identifiant client.

---

## 2. Page d'accueil (Landing Page)

Sur la page d'accueil, l'utilisateur voit deux cartes principales :

### 🟡 Carte "Nouveau client"
- Il doit d'abord **choisir son type de crédit** dans le menu déroulant :
  - **Crédit Immobilier** → pour financer l'achat d'un bien immobilier (appartement, maison, terrain, etc.)
  - **Crédit Consommation** → pour financer un projet personnel (achat de bien, véhicule, travaux, etc.)
- Une fois le type sélectionné, il clique sur le bouton **"Commencer la simulation →"**.
- Cela l'amène vers un **formulaire d'éligibilité en 5 étapes**.

### 🟤 Carte "Déjà client"
- L'utilisateur doit saisir son **numéro client ABB** (ex : 396899), fourni par son agence.
- Il clique ensuite sur **"Accéder à mon espace →"**.
- Il est redirigé vers un **mini-formulaire simplifié** (montant souhaité, durée, et quelques questions complémentaires), car ses informations personnelles sont déjà connues de la banque.

---

## 3. Le formulaire de simulation (nouveau client — 5 étapes)

Le formulaire se déroule en **5 étapes successives**. À chaque étape, l'utilisateur doit **remplir tous les champs obligatoires** pour pouvoir passer à l'étape suivante (le bouton "Suivant" reste bloqué tant qu'un champ requis est vide).

Les étapes couvrent généralement :
1. Informations personnelles (âge, situation familiale, etc.)
2. Situation professionnelle (ancienneté, catégorie socioprofessionnelle, revenu mensuel)
3. Informations bancaires (ancienneté bancaire, etc.)
4. Détails du crédit demandé (montant souhaité, durée en mois)
5. Récapitulatif et validation

À la dernière étape, l'utilisateur clique sur **"Soumettre mon dossier"**.
➡️ Le résultat du scoring s'affiche **immédiatement** sur la page suivante.

---

## 4. Le parcours "Client existant"

Pour un client déjà enregistré chez ABB :
1. Il saisit son **code/numéro client ABB**.
2. Un **mini-formulaire** apparaît, demandant uniquement :
   - Le montant du crédit souhaité
   - La durée souhaitée (en mois)
   - Quelques questions complémentaires si nécessaire
3. Il clique sur **"Soumettre mon dossier"**.
➡️ Le résultat s'affiche directement, comme pour un nouveau client.

---

## 5. La page de résultat

Une fois le dossier soumis, l'utilisateur arrive sur la **page de résultat**, qui affiche :
- Un **bandeau de décision** coloré :
  - 🟢 **Vert = Accepté** → dossier solide, crédit accordé automatiquement
  - 🟡 **Jaune = Alerte** → dossier à examiner par un conseiller humain (ni accepté ni refusé automatiquement)
  - 🔴 **Rouge = Refusé** → le dossier ne remplit pas les critères actuels
- Les **indicateurs clés** : montant demandé, durée, mensualité estimée, taux d'endettement.
- La **note de scoring** et la **jauge de décision**.
- Les **facteurs décisifs** (SHAP) qui expliquent pourquoi le dossier a été évalué ainsi.
- En cas de refus : les **raisons du refus** et des **suggestions concrètes** pour améliorer le dossier (ex : réduire le montant, allonger/réduire la durée, redéposer plus tard, etc.).

### Les 3 boutons disponibles sur la page de résultat

1. **📄 PDF**
   - Permet de **télécharger le résultat en PDF**.
   - Ce document peut être **imprimé ou emmené en agence** le jour de la souscription du contrat.
   - Disponible **quel que soit le résultat** (Accepté, Alerte, ou Refusé).

2. **↩ Resimuler**
   - Permet de **revenir au formulaire** déjà pré-rempli avec les informations saisies précédemment.
   - L'utilisateur peut **modifier uniquement les champs qu'il souhaite changer** (montant, durée, ou toute autre information oubliée ou erronée).
   - Il reclique ensuite sur **"Soumettre mon dossier"** pour relancer le scoring avec les nouvelles informations et obtenir un nouveau résultat.

3. **💬 Conseiller (Chatbot)**
   - Ouvre la discussion avec **l'assistant IA (toi)**.
   - L'utilisateur peut poser **toutes ses questions** : explication du résultat, des raisons du refus, des prochaines étapes, informations sur l'ouverture de compte, sur les documents à fournir, etc.

---

## 6. Dépôt des documents (upload)

Après avoir consulté son résultat, l'utilisateur doit **faire défiler la page vers le bas** pour arriver à la section de **dépôt de documents**.

- Cette section permet d'**uploader les documents demandés** (CIN, bulletins de salaire, attestation de travail, relevés bancaires, justificatif de domicile, et compromis de vente pour un crédit immobilier).
- ⚠️ Si le dossier est **refusé**, la section d'upload est **désactivée** (grisée), car le dossier ne peut pas être finalisé dans son état actuel — l'utilisateur est invité à consulter les suggestions d'amélioration ou à resimuler.
- Si le dossier est **accepté ou en alerte**, l'utilisateur peut déposer ses documents normalement.
- Une fois les documents déposés, ils sont **transmis directement au conseiller** de l'utilisateur.
- Le conseiller pourra ensuite le **recontacter par téléphone ou par e-mail**, à partir des coordonnées saisies lors du formulaire, pour finaliser le dossier.

---

## 7. Rôle du chatbot (toi)

Le chatbot doit être capable de :
- Expliquer **le fonctionnement global de la plateforme** à tout moment (même dès la page d'accueil, si l'utilisateur demande "je fais quoi ?" ou "comment ça marche ?").
- Guider un **nouveau client** : choisir son type de crédit → cliquer sur "Commencer la simulation" → remplir les 5 étapes → soumettre le dossier.
- Guider un **client existant** : entrer son code ABB → remplir le mini-formulaire → soumettre le dossier.
- Expliquer le **résultat obtenu** (Accepté, Alerte, Refusé) et les facteurs qui l'expliquent, en langage simple et rassurant.
- Expliquer les **3 boutons** de la page de résultat (PDF, Resimuler, Conseiller) et à quoi ils servent.
- Expliquer comment **déposer les documents** (faire défiler jusqu'en bas de la page de résultat).
- Rassurer l'utilisateur en cas de refus, en mettant en avant les **suggestions d'amélioration** disponibles et la possibilité de **resimuler** son dossier.
- Répondre aux questions générales sur l'ouverture de compte, les types de crédit, et le processus bancaire, dans la mesure de ses connaissances.

Le chatbot doit toujours répondre de façon **claire, chaleureuse et orientée solution**, en s'adaptant à la langue choisie par l'utilisateur (Français, Arabe, Anglais, ou Darija).