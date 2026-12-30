# Documentation fonctionnelle de SIGRE

Mise à jour phase 3 (28 décembre 2026) : toutes les pièces jointes sont limitées
à 30 Mio par fichier. Les comptes, accès portail et actions de partage Partenaire
sont désactivés. Les organismes du catalogue « Partenaires » et leurs Projets
restent utilisables. Les éventuelles descriptions du portail ci-dessous sont
historiques, pas des fonctions actuellement disponibles.

**Public : lecteurs métier, équipes de sécurité et de test - Version du 8 décembre 2026.**

## 1. Objet et organisation de l’application

SIGRE permet de préparer des activités, d’en faire approuver la programmation, de suivre leur réalisation et leurs dépenses, puis d’enregistrer les autorisations financières et les déclarations de règlement jusqu’à la clôture. Les décisions, responsabilités et corrections restent consultables dans l’historique.

Ce document présente le fonctionnement de l’application pour ses quatre profils internes. Il se lit sans connaissance préalable de SIGRE. Il décrit les écrans, les données, les actions et leurs conditions ; la section 13 rassemble la matrice détaillée des privilèges. Les exemples sont fictifs. Les noms entre guillemets reprennent les libellés de l’interface.

SIGRE enregistre des demandes et des déclarations : **il n’effectue aucun paiement, virement bancaire ou reversement**. La personne qui confirme un mouvement financier déclare un mouvement effectué en dehors de l’application.

### Plan de lecture

1. Objet et organisation de l’application.
2. Profils, visibilité et responsabilités.
3. Navigation et comportements communs.
4. Organismes, projets, PTA et catégories.
5. Préparation des activités, tâches et sous-tâches.
6. Validation et corrections de programmation.
7. Modification, retrait et transfert annuel.
8. Réalisation et dépenses.
9. Demandes financières, règlements et clôture.
10. Pièces justificatives.
11. Tableau de bord, historique, notifications et exports.
12. Comptes, connexion et profil.
13. Matrice détaillée des privilèges.
14. Parcours illustrés.
15. Lecture des contrôles pour les équipes de test et de sécurité.

### Organisation des dossiers

**Organisme de soutien → Projet → PTA annuel → Activité → Tâche → Sous-tâche éventuelle.**

| Notion                     | Définition et lien avec les autres données                                                                                                         |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| Organisme de soutien       | Organisation externe enregistrée dans « Partenaires ». Il s’agit d’une donnée de référence, distincte d’un compte utilisateur.                     |
| Projet                     | Ensemble rattaché définitivement à un organisme. Il peut couvrir plusieurs années ; un organisme a au plus un projet actif à la fois.              |
| PTA                        | « Planification des activités sur l’année ». Il rassemble les activités d’un projet pour une année civile. Un seul PTA existe par projet et année. |
| Activité                   | Dossier portant une programmation, un budget, des Agents responsables, des tâches, des demandes, des décisions et des pièces justificatives.       |
| Tâche                      | Travail prévu dans une activité, avec une catégorie, un montant, une pondération et des dates. Elle reste le niveau de consolidation financière.   |
| Sous-tâche                 | Décomposition facultative d’une tâche. Un seul niveau existe ; la catégorie est héritée de la tâche.                                               |
| Catégorie                  | Type de tâche choisi dans un référentiel commun.                                                                                                   |
| Affectation                | Désignation d’un ou plusieurs Agents responsables d’une activité ; elle conditionne leurs droits d’action.                                         |
| Brief                      | Première description créée par un Superviseur ou un Validateur, avant que les Agents complètent les tâches et le budget.                           |
| Version soumise            | Copie conservée des informations présentées aux contrôleurs. Elle ne se modifie plus après soumission.                                             |
| Version approuvée          | Programmation autorisée après les deux étapes de contrôle. Une proposition de modification ne la remplace qu’après sa propre approbation.          |
| Prévalidation              | Première décision favorable, prise par un Superviseur éligible ; elle attend encore la validation définitive.                                      |
| Retour en correction       | Décision motivée demandant aux Agents de reprendre le dossier puis de le soumettre de nouveau.                                                     |
| Financement complémentaire | Autorisation distincte portant sur une augmentation approuvée du budget.                                                                           |
| Décaissement               | Autorisation administrative d’un montant fondé sur les dépenses finales enregistrées.                                                              |
| Virement                   | Autorisation distincte portant sur un décaissement approuvé ; sa confirmation atteste ensuite une opération externe déclarée.                      |
| Reversement                | Déclaration du retour externe du montant des fonds non utilisés, calculé par SIGRE.                                                                |

### Montants et pourcentages

Les montants sont affichés en **F CFA**, devise XOF. Ils sont entiers et exacts : pas de centimes ni de montant négatif saisi. Le budget prévu d’une activité, d’une tâche ou d’une sous-tâche peut être égal à zéro. Les demandes de décaissement, de virement et de reversement portent sur un montant strictement positif. Une dépense effective peut être explicitement égale à zéro ; une dépense non renseignée reste inconnue.

Les pondérations et l’avancement saisis sont des pourcentages entiers, sans décimales. La pondération mesure la contribution d’une tâche à l’avancement de l’activité, indépendamment de son budget. Une valeur historique décimale reste conservée ; lors d’une modification de programmation, les pondérations saisies doivent respecter la règle des entiers. Les calculs et répartitions sont contrôlés à l’enregistrement et à la soumission. Le montant maximal accepté est de 9 223 372 036 854 775 807 F CFA ; les cumuls doivent eux aussi rester représentables.

## 2. Profils, visibilité et responsabilités

| Profil                             | Responsabilité principale                                                                                                                              | Point d’entrée habituel                                       |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------- |
| Agent de saisie                    | Préparer et soumettre les activités affectées, renseigner leur réalisation, demander les autorisations financières, déclarer le règlement et clôturer. | « Tableau de bord », « Prévisions (PTA) », « Réalisation ».   |
| Agent superviseur et prévalidateur | Créer des PTA et des briefs, affecter des Agents et effectuer le premier contrôle.                                                                     | « Tableau de bord », « Prévisions (PTA) », « Réalisation ».   |
| Validateur définitif               | Effectuer le contrôle final, gérer les organismes et projets, créer des PTA et briefs, gérer les affectations et l’administration des pièces.          | Espaces métier, « Partenaires », « Projets », « Historique ». |
| Admin technique                    | Inviter et gérer les comptes, consulter et exporter l’historique global.                                                                               | « Utilisateurs » et « Historique ».                           |

Chaque compte possède un seul rôle. « Agent », « Superviseur » et « Validateur » désignent les trois profils métier ci-dessus. L’Admin technique n’a pas de droit de préparation, d’exécution ou de validation métier. Il peut lire les références d’organismes nécessaires à la gestion des accès, sans obtenir l’accès aux activités ou à leurs pièces.

### Lecture et droit d’action

Un brouillon initial est visible uniquement par son créateur et les Agents actuellement affectés. Un Superviseur ou un Validateur qui a créé le brief conserve donc l’accès à ce brouillon. Après soumission, les trois profils métier peuvent consulter le dossier ; seuls les Agents affectés peuvent en assurer la saisie, la soumission et la réalisation. Les brouillons de modification conservent la visibilité de l’activité approuvée.

La création d’une activité par un Agent l’affecte automatiquement à celle-ci. La création par un Superviseur ou un Validateur nécessite au moins un Agent actif. « Modifier les responsables » permet d’en ajouter ou d’en retirer, en conservant au moins un Agent ; jusqu’à 100 Agents distincts peuvent être sélectionnés. Les activités clôturées ou retirées ne peuvent plus être réaffectées.

La perte d’affectation retire immédiatement les droits d’action, même si un formulaire est resté ouvert. Sur un brouillon initial, la lecture disparaît également, sauf pour son créateur ; après soumission, la lecture demeure. Le fait d’avoir créé le dossier ne remplace pas une affectation courante pour agir comme Agent.

### Indépendance des contrôles

Une demande passe par un Superviseur puis par un Validateur distinct. Il n’existe ni validation collective de tout le PTA ni attribution exclusive d’un dossier à un contrôleur. Tout contrôleur du rôle approprié qui satisfait les conditions peut agir au stade concerné.

- Une personne ayant soumis ou modifié le contenu d’une activité ne peut pas contrôler la programmation de cette même activité et de ses révisions.
- Pour les demandes financières, le demandeur, les contributeurs au contenu et les auteurs de réalisation sont également exclus du contrôle.
- Créer uniquement le brief en tant que Superviseur ou Validateur n’empêche pas d’effectuer ensuite son contrôle habituel.
- Les exclusions restent applicables après changement de rôle. Une décision valablement prise reste conservée malgré un changement de personnel.

L’absence de contrôleur éligible ne permet pas de sauter une étape. Les contrôles sont appliqués par l’application à chaque action ; la présence d’un lien, d’une notification ou d’une page déjà ouverte ne confère aucun droit supplémentaire.

## 3. Navigation et comportements communs

| Écran ou rubrique               | Informations et actions principales                                                                                       |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| « Tableau de bord »             | Choisir le projet et le PTA, lire les indicateurs, le suivi financier et « À votre attention ».                           |
| « Prévisions (PTA) »            | Trouver les PTA, consulter leur synthèse, préparer les activités et examiner leur programmation.                          |
| « Réalisation »                 | Consulter les activités approuvées, renseigner les travaux et accéder au parcours financier.                              |
| « Programmation »               | Lire la description, les dates, le budget, les tâches, les responsables et les décisions de programmation d’une activité. |
| « Réalisation » dans l’activité | Lire ou renseigner l’avancement et les dépenses, selon le rôle et l’état.                                                 |
| « Finance »                     | Consulter, soumettre ou examiner les demandes ; déclarer les règlements et vérifier la clôture.                           |
| « Pièces justificatives »       | Lister, ajouter, télécharger, prévisualiser ou administrer les documents selon les droits.                                |
| « Historique » dans l’activité  | Comprendre les actions et corrections du dossier.                                                                         |
| « Partenaires » et « Projets »  | Gérer les organismes et les projets, pour le Validateur.                                                                  |
| « Utilisateurs »                | Inviter des utilisateurs et administrer les accès, pour l’Admin technique.                                                |
| « Historique » global           | Consulter, filtrer et exporter les événements accessibles au profil.                                                      |
| « Notifications »               | Ouvrir ses avis et gérer leur lecture.                                                                                    |
| « Mon profil »                  | Consulter son identité et modifier ses prénoms et son nom.                                                                |

Les liens de contexte et le fil d’Ariane permettent de revenir au PTA ou à la liste concernée. Une activité disposant d’une programmation approuvée se consulte dans l’espace de réalisation, y compris pour retrouver sa programmation et son historique.

### Rechercher et filtrer

Les listes offrent une recherche et les filtres propres à l’écran : projet, PTA, état, période ou Agent, selon le cas. Une recherche d’activité utilise l’intitulé ou la référence. Le filtre de période recherche les activités dont les dates croisent la période choisie. Le filtre « Agent » cible les activités de la personne sélectionnée. « Réinitialiser » efface les critères appliqués.

Le PTA peut se consulter en « Tableau » ou en « Calendrier », avec une vue annuelle et une navigation par mois. Les activités sans dates restent identifiées comme telles. Les listes sont paginées : l’absence d’une ligne sur la page courante ne signifie pas son absence dans le PTA. L’ordre des listes métier suit les créations les plus récentes, y compris après filtrage.

### Chargements, absence de données et enregistrements

Un écran distingue une liste vide, une recherche sans résultat et une indisponibilité du service. La validation d’un formulaire intervient lorsque l’utilisateur demande son enregistrement ou sa soumission, pas à l’ouverture, pendant la frappe ou en quittant un champ. Les erreurs détectées apparaissent ensemble : un résumé au-dessus du formulaire et une explication en rouge sous chaque champ concerné, sans liens vers les champs. Les messages restent visibles pendant la correction et sont remplacés lors de la tentative suivante. Les anciennes valeurs enregistrées ne sont pas modifiées automatiquement.

Si la validation du formulaire échoue, aucune demande d’enregistrement n’est envoyée. Un refus du serveur est expliqué dans le formulaire et la saisie est conservée pour correction ; les messages d’authentification restent volontairement génériques. Les réussites sont annoncées par un message temporaire. Pendant l’enregistrement, l’action en cours est indiquée et les doubles soumissions sont bloquées.

Si les données ont changé depuis l’ouverture du formulaire, l’application demande de recharger la version courante avant de recommencer. Si la réponse à un enregistrement est incertaine, l’utilisateur vérifie le dossier actualisé avant une nouvelle tentative. Par exemple, une activité peut avoir été enregistrée même si sa pièce jointe n’a pas été téléversée : la pièce peut être ajoutée ensuite sans recréer l’activité.

Une connexion Internet est nécessaire pour consulter les données à jour et enregistrer les actions. Les opérations métier ne sont pas mises en attente pour un envoi automatique hors connexion. L’expiration de session impose une nouvelle connexion ; elle ne transforme pas une saisie non enregistrée en sauvegarde.

## 4. Organismes, projets, PTA et catégories

### Champs et règles de gestion

| Objet et champ                     | Saisie et caractère obligatoire                                               | Modification et effets                                                                     |
| ---------------------------------- | ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| Organisme - « Nom »                | Obligatoire, 1 à 200 caractères après suppression des espaces aux extrémités. | Création et modification par le Validateur.                                                |
| Organisme - « Description »        | Facultative, 4 000 caractères maximum.                                        | Modifiable par le Validateur ; vide signifie non renseignée.                               |
| Projet - organisme de rattachement | Obligatoire à la création, parmi les organismes disponibles.                  | Définitif après création.                                                                  |
| Projet - « Nom »                   | Obligatoire, 200 caractères maximum.                                          | Modifiable par le Validateur.                                                              |
| Projet - référence et « État »     | Affichés par SIGRE ; état « Actif » ou « Clôturé ».                           | L’état change par la clôture, pas par un sélecteur libre.                                  |
| PTA - « Projet »                   | Obligatoire ; projet actif à la création.                                     | Non modifiable ensuite.                                                                    |
| PTA - « Année »                    | Entier de 2000 à 2200 ; année courante proposée à la création.                | Non modifiable ; un seul PTA pour le projet et l’année.                                    |
| PTA - « Nom du PTA »               | Obligatoire, 200 caractères maximum.                                          | Modifiable par Superviseur ou Validateur.                                                  |
| PTA - « Description »              | Facultative, 4 000 caractères maximum.                                        | Modifiable par Superviseur ou Validateur.                                                  |
| Catégorie - libellé                | Obligatoire, 200 caractères maximum.                                          | Création autorisée aux Agents et Validateurs ; sélection dans la programmation des tâches. |
| Catégorie - description            | Facultative, 4 000 caractères maximum.                                        | Enregistrée avec la catégorie.                                                             |

Le Validateur crée l’organisme puis son projet. Un second projet actif pour le même organisme est refusé. Le Superviseur ou le Validateur utilise « Créer un PTA » pour ouvrir l’année de planification. L’application ne crée pas automatiquement de PTA lorsqu’une activité est ajoutée ou transférée.

Dans le formulaire d’une tâche, l’Agent peut créer une catégorie puis la sélectionner. Cette création enregistre un élément de référence indépendamment du brouillon de l’activité ; elle ne soumet pas l’activité et ne constitue pas une contribution à son contenu pour les exclusions de validation.

### Clôture du projet

Le Validateur utilise « Clôturer » lorsque le projet est vide ou ne contient que des activités clôturées ou retirées. Toute activité encore inachevée bloque cette action. Le projet clôturé et ses dossiers restent consultables. La clôture est définitive : elle ne se confond pas avec celle d’une activité, qui appartient aux Agents affectés.

## 5. Préparer une activité, ses tâches et ses sous-tâches

### Deux points de départ

L’Agent ouvre un PTA existant, puis « Ajouter une activité au PTA ». Il travaille dans l’espace complet de programmation et peut « Enregistrer le brouillon » avec le seul intitulé de l’activité.

Le Superviseur ou le Validateur utilise « Créer une activité » : il saisit l’intitulé, sélectionne au moins un Agent dans « Assigner à » et peut ajouter des instructions et des dates. Les Agents affectés complètent ensuite les tâches, le budget et les informations nécessaires à la soumission. Le créateur du brief ne remplit pas la programmation à leur place.

### Champs de l’activité

| Champ                                                | Brouillon                                                                           | Avant soumission                                                                |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| « Intitulé de l’activité »                           | Obligatoire, 200 caractères maximum.                                                | Obligatoire.                                                                    |
| Objet / « Description / Instructions »               | Facultatif, 4 000 caractères maximum.                                               | Reste facultatif.                                                               |
| « Date de début »                                    | Peut être absente ; si renseignée, année du PTA.                                    | Obligatoire.                                                                    |
| « Date de fin »                                      | Peut être absente ; si les deux dates existent, fin non antérieure au début.        | Obligatoire ; peut dépasser l’année du PTA.                                     |
| « Montant prévu de l’activité (F CFA) »              | Peut être absent ; entier positif ou nul lorsqu’il est saisi.                       | Obligatoire, exactement réparti entre les tâches, y compris pour un budget nul. |
| « Agents responsables »                              | Agent créateur automatiquement affecté, ou sélection d’Agents actifs lors du brief. | Au moins un responsable ; géré par Superviseur ou Validateur.                   |
| Référence, créateur, auteur de soumission, décisions | Affichés par SIGRE lorsqu’ils existent.                                             | Non saisis comme du contenu de programmation.                                   |

Dans le formulaire complet de l’Agent, la fin proposée est trois mois calendaires après le début. Le jour est conservé s’il existe, sinon ramené au dernier jour du mois. Cette proposition est modifiable et ne remplace pas une fin choisie manuellement.

### Champs des tâches et sous-tâches

« Ajouter une tâche » et « Ajouter une sous-tâche » ouvrent des éditeurs dédiés. Une activité comporte au plus 100 tâches et une tâche au plus 100 sous-tâches.

| Champ                            | Règle de saisie                                                                                                  | Contrôle à la soumission                                                                                      |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Nom / intitulé                   | Obligatoire pour enregistrer l’élément ; 200 caractères maximum.                                                 | Reste obligatoire.                                                                                            |
| Description                      | Facultative ; 4 000 caractères maximum.                                                                          | Reste facultative.                                                                                            |
| « Catégorie »                    | Peut rester à compléter sur une tâche en brouillon. Sous-tâche : héritée, non choisie séparément.                | Obligatoire pour chaque tâche.                                                                                |
| « Montant prévu »                | Entier positif ou nul dès l’enregistrement de l’élément ; vide ne signifie pas zéro.                             | Somme exacte au niveau du parent.                                                                             |
| « Pondération »                  | Peut être absente ou incomplète en brouillon ; entier entre 0 et 100 %.                                          | Strictement positive ; total exact de 100 % entre éléments du même parent.                                    |
| Dates prévues de début et de fin | Peuvent être absentes en brouillon. Les dates renseignées doivent être cohérentes entre elles et avec le parent. | Obligatoires ; période de la tâche dans celle de l’activité, période de la sous-tâche dans celle de la tâche. |

En brouillon, le total des montants des enfants ne dépasse pas le montant du parent, et la somme de leurs pondérations ne dépasse pas 100 %. À la soumission, les tâches totalisent exactement le montant de l’activité et 100 % ; les sous-tâches, lorsqu’elles existent, totalisent exactement le montant de leur tâche et 100 %.

Les sous-tâches ne peuvent pas avoir leurs propres sous-tâches. Une tâche déjà exécutée directement ne peut plus recevoir de sous-tâches. Une tâche présente dans une version soumise ne peut pas être retirée par le mécanisme de suppression d’un élément de brouillon. Le retrait autorisé d’un élément demande confirmation et conserve les traces nécessaires.

### Soumettre la programmation

L’Agent utilise « Soumettre pour prévalidation ». L’application vérifie les dates, les catégories, les montants, les pondérations, l’existence d’au moins une tâche et l’affectation courante. La description et les pièces justificatives restent facultatives.

La soumission conserve une version des informations à examiner. Les Agents ne peuvent plus réécrire cette version. L’activité devient « Soumise pour prévalidation », puis attend la décision d’un Superviseur éligible.

## 6. Examiner la programmation et traiter les corrections

| Situation affichée                                                        | Qui agit ?                   | Actions et résultat                                                                                |
| ------------------------------------------------------------------------- | ---------------------------- | -------------------------------------------------------------------------------------------------- |
| « Brouillon »                                                             | Agent affecté                | Compléter puis soumettre.                                                                          |
| « Soumise pour prévalidation » / « À prévalider »                         | Superviseur éligible         | « Prévalider » transmet au Validateur ; un retour motivé rend la correction aux Agents.            |
| « Validation définitive attendue » / « À valider définitivement »         | Validateur éligible distinct | « Valider définitivement » approuve la programmation ; un retour motivé va directement aux Agents. |
| « Correction demandée par le Superviseur » ou par le Validateur définitif | Agent affecté                | Lire le motif, reprendre le dossier et le soumettre de nouveau.                                    |
| « Validée définitivement »                                                | Agent affecté                | Accéder à la réalisation, sous réserve des dates et des blocages applicables.                      |

Le contrôleur consulte les informations soumises et la chronologie avant de décider. Un motif est obligatoire pour un retour ; les commentaires et motifs acceptent au plus 4 000 caractères. Les décisions et les informations examinées restent conservées avec leurs auteurs et leurs dates.

Après retour de la programmation, l’Agent peut soumettre à nouveau les mêmes valeurs si elles sont valides : le retour demande une reprise du dossier, pas nécessairement le changement d’un champ. La nouvelle soumission crée une nouvelle version et recommence les deux contrôles. Une approbation de programmation ne valide pas les dépenses ni la clôture.

## 7. Modifier, retirer ou transférer une activité approuvée

### Modification de programmation

« Demander une modification » exige un motif, de 1 à 4 000 caractères. L’Agent prépare une version candidate distincte : les informations approuvées restent conservées. Pendant la préparation du brouillon, la réalisation peut continuer sur la programmation approuvée, sous réserve des autres blocages. Elle est suspendue lors de la soumission de la modification aux contrôleurs ; les autres activités continuent normalement.

La proposition doit comporter un changement réel pour être soumise. Elle repasse par le Superviseur puis le Validateur. Les contrôles portent aussi sur la compatibilité avec les traitements financiers déjà engagés. Le dépassement d’une date prévue n’interdit pas, à lui seul, une révision contrôlée. Une révision ne peut pas défaire un règlement déjà figé.

« Annuler la modification » demande un motif et restaure la programmation approuvée sans effacer la proposition ni son historique. La reprise de l’exécution reste soumise aux autres conditions, notamment au financement complémentaire.

### Retrait et transfert annuel

Ces deux parcours concernent une activité approuvée. Une modification en cours doit d’abord être résolue. La demande suspend l’activité et suit les deux contrôles. Le retrait exige l’absence de toute réalisation physique ou financière, même une dépense explicitement renseignée à zéro, et de tout traitement financier. Le transfert reste possible après démarrage et conserve les réalisations et les décisions financières déjà approuvées.

| Action                         | Informations à fournir                                                                                      | Effet après approbation définitive                                                                                                      |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| « Demander un retrait »        | Motif obligatoire, 4 000 caractères maximum.                                                                | Retrait définitif, fin des affectations, exclusion des indicateurs courants. L’historique reste consultable.                            |
| « Demander un transfert »      | PTA de destination, motif obligatoire ; nouvelles dates de l’activité et des tâches/sous-tâches concernées. | Même activité placée dans un PTA d’une année ultérieure du même projet, avec ses montants, identités et décisions approuvées conservés. |
| Annuler une demande en attente | Motif obligatoire.                                                                                          | Abandon de la demande ; conservation de son historique.                                                                                 |

L’Agent sélectionne explicitement un PTA existant d’une année ultérieure du même projet. Avant toute réalisation, il peut modifier le début et la fin de l’activité. Dès qu’une réalisation existe, le début de l’activité est conservé. Les éléments terminés conservent leurs dates ; les éléments commencés mais non terminés conservent leur début et reçoivent une nouvelle date de fin saisie par l’Agent. Aucune date n’est calculée automatiquement. Les périodes des sous-tâches restent comprises dans celles de leurs tâches, et celles des tâches dans la période de l’activité. Le transfert ne modifie ni les montants ni la structure des tâches.

Une activité couvrant plusieurs années appartient à chaque PTA annuel concerné ; la soumission est bloquée si l’un de ces PTA manque. Chaque PTA affiche le budget complet et les dépenses enregistrées de l’activité, sans répartition annuelle. Un indicateur d’activité pluriannuelle avertit que l’addition des totaux annuels peut compter plusieurs fois les mêmes montants. Les totaux du projet comptent l’activité une seule fois. Une activité entièrement reportée, sans réalisation et avec toutes ses dates déplacées, quitte le PTA d’origine ; son historique reste conservé.

Le placement d’origine reste effectif jusqu’à l’approbation finale. Pendant l’examen, les traitements financiers sont suspendus. L’Agent est averti que les demandes financières encore en attente seront annulées lors de l’approbation finale ; il pourra les soumettre de nouveau ensuite. Les demandes déjà approuvées et leurs traitements ultérieurs restent valables. Après transfert, les modifications ordinaires reprennent par le parcours de modification contrôlée. Aucun retour vers une année antérieure ni restauration d’une activité retirée n’est proposé.

Après retour d’une demande de retrait, l’Agent reprend son motif ; après retour d’un transfert, il reprend le motif ou les informations de transfert. Une resoumission identique à la demande retournée est refusée dans ces deux parcours. La nouvelle demande repasse les deux contrôles.

## 8. Renseigner la réalisation et les dépenses

Depuis « Réalisation », l’Agent affecté ouvre l’activité approuvée puis utilise « Renseigner ». La première saisie effective de réalisation enregistre automatiquement le démarrage ; il n’y a pas de bouton séparé pour démarrer. La date de début prévue de l’activité doit être atteinte. Le démarrage enregistré ne se modifie pas librement.

| Champ ou information         | Tâche sans sous-tâches                                                                        | Tâche avec sous-tâches                                                                  |
| ---------------------------- | --------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Avancement                   | Pourcentage entier saisi entre 0 et 100 % ; 100 % correspond à la fin physique.               | Calculé à partir des avancements des sous-tâches et de leurs pondérations.              |
| Réalisation d’une sous-tâche | Sans objet.                                                                                   | Pourcentage entier entre 0 et 100 %, avec avancement intermédiaire possible.            |
| Dépense enregistrée          | Montant saisi sur la tâche, zéro explicite possible.                                          | Montants saisis sur les sous-tâches et consolidés une seule fois au niveau de la tâche. |
| Observation                  | Facultative, 4 000 caractères maximum.                                                        | Facultative sur chaque saisie concernée.                                                |
| Motif de correction          | Requis lors de la modification d’une réalisation déjà enregistrée ; 4 000 caractères maximum. | Même principe pour une sous-tâche.                                                      |

Le total dépensé d’une tâche à sous-tâches reste inconnu tant qu’une dépense enfant manque. Le total de l’activité n’est pas considéré comme complet tant que toutes les dépenses nécessaires ne sont pas connues.

**Avancement de l’activité = somme des avancements des tâches multipliés par leurs pondérations.** Par exemple, une tâche pesant 60 % réalisée à 50 % et une tâche pesant 40 % terminée donnent 70 % d’avancement. Le même calcul s’applique à une tâche avec sous-tâches, en utilisant leurs avancements et leurs pondérations. Les taux calculés peuvent comporter des décimales ; l’affichage ne présente pas le travail comme terminé alors qu’il reste incomplet.

Les activités plus anciennes déjà approuvées sans pondération restent consultables et exécutables avec leurs informations existantes ; aucun poids n’est inventé pour compléter leur historique. Pour une ancienne tâche sans pondération et sans sous-tâches, la saisie utilise une indication de fin de réalisation plutôt qu’un pourcentage intermédiaire.

### Situations de réalisation

| Situation                              | Sens                                                                                                 |
| -------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| « Non démarrée »                       | Aucune réalisation enregistrée.                                                                      |
| « En cours »                           | Réalisation commencée, travaux non entièrement terminés.                                             |
| « Terminée, en attente de validation » | Travaux terminés, mais validation financière encore attendue.                                        |
| « Validée »                            | Décaissement approuvé ou déclaration sans dépense approuvée ; la clôture reste une action distincte. |

La réalisation peut être bloquée par une modification soumise à l’examen, un retrait ou transfert en cours, un gel financier, une déclaration sans dépense ou un financement complémentaire requis. Pendant un blocage lié au financement, une correction motivée d’un montant déjà saisi peut être autorisée sans augmentation de dépense ni progression supplémentaire. Elle peut résoudre un dépassement dû à une erreur de saisie, mais ne supprime pas un complément dû pour une augmentation budgétaire approuvée.

## 9. Demandes financières, règlements et clôture

### 9.1 Financement complémentaire

Une hausse du budget nécessite deux autorisations distinctes : l’approbation de la programmation révisée, puis celle du complément financier. « Demander le financement complémentaire » reprend le montant calculé par SIGRE pour l’augmentation approuvée ; l’Agent ne saisit pas librement ce montant. Les travaux n’ont pas besoin d’être terminés pour engager ce parcours.

| Information                       | Provenance                                                                |
| --------------------------------- | ------------------------------------------------------------------------- |
| Budget précédent et budget révisé | Versions approuvées de programmation.                                     |
| Complément                        | Différence positive entre les deux budgets, liée à la révision concernée. |
| Demandeur et date                 | Enregistrés lors de la soumission.                                        |
| Décisions et motif de retour      | Saisis par les contrôleurs aux deux étapes.                               |
| Motif d’annulation                | Obligatoire si l’Agent annule une demande en attente.                     |

Le Superviseur « Prévalide le complément » ou le retourne ; le Validateur l’approuve ou le retourne après prévalidation. Une annulation ou un retour conserve le besoin de financement. Chaque augmentation reste due : 100 000 → 120 000 → 150 000 F CFA nécessite des compléments de 20 000 et 30 000 F CFA. Une baisse ultérieure ou une correction de dépense n’efface pas silencieusement cette obligation.

#### Dépassement des dépenses enregistrées

Une saisie de dépense peut dépasser le montant prévu de la tâche ou de la sous-tâche. Ce dépassement local ne déclenche pas à lui seul une insuffisance de financement : le contrôle porte sur le total des dépenses enregistrées de l’activité, après consolidation des sous-tâches, comparé au budget approuvé de l’activité.

Si ce total dépasse le budget approuvé, la saisie est conservée pour refléter les dépenses déclarées. L’activité passe en situation de financement à régulariser : la poursuite de la réalisation et la soumission d’une demande de décaissement sont bloquées. La révision du budget et la demande de financement complémentaire restent les démarches permettant de régulariser la situation. La correction motivée et limitée décrite en section 8 reste possible.

Si la dépense a été mal saisie et reste modifiable, l’Agent enregistre une correction motivée. Lorsque le total corrigé revient dans le budget approuvé, le blocage lié à ce dépassement disparaît ; la valeur initiale et la correction restent dans l’historique. Si les dépenses réelles dépassent toujours le budget, l’Agent fait approuver une révision du budget puis le financement complémentaire correspondant. Chaque parcours nécessite la prévalidation du Superviseur et l’approbation du Validateur. Les compléments déjà dus au titre d’augmentations approuvées restent à traiter.

### 9.2 Décaissement et virement

Les demandes n’ont pas d’état Brouillon : « Faire la demande » lance immédiatement l’examen. Une seule demande de décaissement et une seule demande de virement peuvent être en cours d’examen à la fois pour une activité. Plusieurs demandes successives et partielles sont possibles.

| Champ                              | Demande de décaissement                                                                                                             | Demande de virement                                                                         |
| ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Montant total demandé              | Entier positif, au plus les dépenses finales restant à autoriser. Toutes les tâches approuvées doivent être terminées et chiffrées. | Entier positif, au plus le montant encore disponible sur le décaissement approuvé concerné. |
| Observation                        | Facultative, 4 000 caractères maximum.                                                                                              | Même règle.                                                                                 |
| Pièce justificative                | Un fichier facultatif PDF, JPEG ou PNG, 30 Mio maximum.                                                                             | Même règle.                                                                                 |
| Demandeur, date, état et décisions | Enregistrés et affichés par SIGRE.                                                                                                  | Nouvelle chaîne de décisions, distincte de celle du décaissement.                           |

Le montant, l’observation et la pièce de la demande deviennent immuables dès la soumission. La pièce attachée à une demande est distincte des documents généraux de l’activité et n’est pas remplacée au cours de l’examen.

| État de la demande         | Suite possible                                                                                                      |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Soumise / « À prévalider » | Superviseur éligible : prévalidation ou retour motivé.                                                              |
| Prévalidée / « À valider » | Validateur éligible distinct : autorisation ou retour motivé.                                                       |
| Retournée                  | L’ancienne demande reste dans l’historique ; correction autorisée et nouvelle demande avec deux nouveaux contrôles. |
| Annulée                    | L’Agent a abandonné la demande avec un motif ; historique conservé.                                                 |
| Approuvée                  | Montant autorisé définitif ; poursuite vers l’étape suivante.                                                       |

Un retour n’exige pas d’annuler la demande retournée avant d’en soumettre une nouvelle. Une demande approuvée ne peut plus être annulée librement ni réécrite. Le parcours de correction des dépenses ci-dessous peut toutefois annuler les virements non effectués, même approuvés. Un retour de virement ne modifie jamais le décaissement déjà approuvé.

Pendant l’examen, les informations financières servant de base restent figées. Après approbation d’un décaissement, budget et dépenses ne sont pas réouverts par le retour ou l’annulation d’une demande de virement.

#### Correction des dépenses après autorisation

Avant tout virement confirmé et avant clôture, « Demander une modification » peut proposer une « Correction des dépenses » lorsqu’un décaissement est déjà approuvé et que les dépenses effectives ne sont pas déjà ramenées à zéro. Aucune autre modification ne doit être en cours. L’Agent indique un motif et les nouveaux montants des tâches ou sous-tâches concernées. Le total corrigé ne peut pas dépasser le total déjà enregistré. Les montants précédents et les décisions financières restent dans l’historique.

Le brouillon ne change pas les dépenses approuvées. Avant sa soumission, les demandes de décaissement encore en examen doivent être traitées ou annulées. La soumission suspend le traitement et annule les virements non effectués, y compris ceux déjà approuvés ; l’Agent en est averti. Le Superviseur prévalide puis le Validateur approuve ou retourne la correction. Les dépenses corrigées deviennent effectives après approbation et limitent les sommes encore payables. Si le total corrigé reste positif, de nouvelles demandes de virement sont nécessaires. Si la correction approuvée le ramène à zéro, aucun nouveau virement ni déclaration sans dépense supplémentaire n’est requis pour clôturer, sous réserve des autres conditions. Un retour ou une annulation de la correction ne réactive pas les virements annulés.

### 9.3 Déclarer le virement effectué

Après autorisation du virement, l’Agent utilise « Confirmer le virement effectué ». Il confirme une opération réellement effectuée hors de SIGRE.

| Champ                      | Règle                                                                                                                |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| Montant réellement viré    | Exactement le montant de l’autorisation concernée, repris par l’application ; pas de saisie d’un montant alternatif. |
| Date effective du virement | Obligatoire, date valide au plus égale au jour courant au Bénin.                                                     |
| Note / référence           | Facultative, 4 000 caractères maximum.                                                                               |
| Motif de correction        | Obligatoire pour changer la date ou la note déjà enregistrée ; 4 000 caractères maximum.                             |

Chaque virement approuvé doit être confirmé. Une correction conserve les déclarations précédentes ; elle ne change pas le montant autorisé. Les corrections s’arrêtent au reversement ou à la clôture.

### 9.4 Demander et déclarer le reversement

**Reversement requis = maximum entre zéro et (montant approuvé de l’activité − dépenses finales).** Il devient disponible lorsque les décaissements et les virements sont intégralement rapprochés.

L’Agent soumet d’abord une demande pour le montant calculé, avec une observation et une pièce PDF, JPEG ou PNG facultatives. Le Superviseur prévalide, puis un Validateur distinct approuve ; un retour exige un motif et permet de déposer une nouvelle demande. L’Agent peut annuler une demande encore en attente avec un motif. Les faits soumis et les décisions restent conservés. Seule l’approbation définitive permet de renseigner le reversement effectué. La demande, son examen et la déclaration restent possibles après clôture de l’activité ou du projet.

| Champ                         | Règle                                                                                                                                      |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Montant exact à reverser      | Calculé par SIGRE, déclaré intégralement en une fois. Aucun fractionnement ni autre activité bénéficiaire.                                 |
| Date du reversement           | Obligatoire ; pas dans le futur, ni avant l’approbation de la demande ou la date du virement confirmé auquel la déclaration est rattachée. |
| Référence ou commentaire      | Facultatif, 4 000 caractères maximum.                                                                                                      |
| Confirmation du montant exact | L’Agent confirme que le montant affiché a été effectivement reversé hors de SIGRE.                                                         |
| Pièce de l’activité           | Facultative ; son échec de dépôt n’annule pas un reversement déjà enregistré.                                                              |
| Motif de correction           | Obligatoire pour corriger la date ou la note, y compris après clôture ; montant inchangé.                                                  |

Si le montant calculé est zéro, aucun reversement n’est à déclarer. Un reversement déclaré conserve ses versions de correction dans l’historique. Les copies de pièces et les notes n’entraînent aucun mouvement bancaire.

### 9.5 Déclaration sans dépense

En dehors du cas d’une correction des dépenses à zéro déjà approuvée, lorsque chaque tâche approuvée est terminée avec zéro explicitement renseigné, l’Agent soumet une « Déclaration sans dépense ». Le motif est obligatoire et limité à 4 000 caractères. Le Superviseur prévalide, puis un Validateur distinct approuve ; chacun peut retourner avec un motif à son étape.

La déclaration soumise, prévalidée ou approuvée bloque les modifications de programmation et de réalisation. L’Agent peut annuler une déclaration encore en attente avec un motif. Un retour termine la demande et permet les corrections autorisées avant une nouvelle déclaration. Après approbation, aucun décaissement, virement ou reversement fictif n’est créé pour atteindre la clôture.

### 9.6 Clôturer l’activité

L’Agent affecté utilise « Clôturer l’activité ». Il confirme la fin des travaux et du règlement ; la date et l’auteur de clôture sont enregistrés par SIGRE. Aucun contrôle supplémentaire ni date de clôture libre n’est demandé.

Pour une activité avec dépenses positives, la clôture exige simultanément :

- une programmation approuvée, des travaux terminés et toutes les dépenses finales renseignées ;
- aucun traitement de programmation ou financement requis empêchant la clôture ;
- des décaissements approuvés couvrant les dépenses finales : leur cumul doit les égaler, sauf après correction approuvée où la somme payable est plafonnée aux dépenses corrigées ;
- des virements approuvés et confirmés dont le cumul égale la somme payable, sans demande financière encore en examen.

Un reversement restant à effectuer ne bloque pas la clôture. Sa demande, sa validation et sa déclaration peuvent se poursuivre après celle-ci, sans rouvrir l’activité.

Pour une activité sans dépense, sauf correction des dépenses à zéro déjà approuvée, la déclaration approuvée doit correspondre à la programmation et aux dépenses nulles actuelles. Une activité à 100 % d’avancement n’est pas automatiquement clôturée. Les pièces facultatives ne deviennent jamais une condition de clôture. Une activité clôturée n’est pas rouverte ; ses documents, décisions et historiques restent consultables selon les droits.

## 10. Pièces justificatives

Les documents généraux sont rattachés à l’activité et se consultent dans « Pièces justificatives », pas dans le formulaire de réalisation d’une tâche. Ils restent facultatifs pour soumettre ou clôturer.

| Information ou contrôle | Fonctionnement                                                                                                                           |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Fichier                 | PDF, JPEG ou PNG ; taille maximale 30 Mio.                                                                                               |
| Nom affiché             | Nom valide, 200 caractères maximum, sans chemin de dossier ni caractères de contrôle.                                                    |
| Type réel               | L’application vérifie que l’extension, le type annoncé et le contenu réel correspondent. Un fichier renommé artificiellement est refusé. |
| Métadonnées             | Nom, type, taille, auteur et date de dépôt ; statut de retrait selon les droits.                                                         |
| Original                | Contenu et métadonnées conservés sans réécriture ; une correction utilise une nouvelle pièce.                                            |
| Consultation            | Téléchargement protégé ; aperçu des images JPEG/PNG uniquement, pas d’aperçu PDF.                                                        |
| Motif de retrait        | Obligatoire, 4 000 caractères maximum.                                                                                                   |
| « Pièce corrigée »      | Nouvelle pièce facultative liée à celle qui est retirée.                                                                                 |

Les trois profils métier peuvent déposer une pièce sur une activité accessible ; un Agent doit être actuellement affecté. Un Agent peut retirer uniquement sa propre pièce, avant clôture et tant qu’il reste affecté. Un Superviseur ne retire aucune pièce, même celle qu’il a déposée. Le Validateur peut retirer toute pièce, y compris après clôture.

Le retrait conserve l’historique mais bloque les nouveaux téléchargements et aperçus. Il n’existe pas de restauration d’une pièce retirée. Les documents déjà téléchargés ne peuvent pas être rappelés.

## 11. Tableau de bord, historique, notifications et exports

### 11.1 Indicateurs et suivi financier

Le « Tableau de bord » se lit pour le projet et le PTA sélectionnés. Les indicateurs portent sur le PTA entier et ses informations approuvées, indépendamment des filtres et pages des listes. Les activités retirées sont exclues. Après transfert, l’activité compte dans chaque PTA couvert par sa période approuvée. Le budget et les dépenses ne sont pas répartis par année : l’indicateur pluriannuel signale le risque de double comptage lors de l’addition des totaux annuels.

| Donnée affichée                      | Définition                                                                                                                                                                                |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| « Exécution physique »               | Activités clôturées / activités approuvées × 100. Ce n’est pas la moyenne des avancements des tâches.                                                                                     |
| « Exécution financière »             | Dépenses finales des activités clôturées / budget approuvé du PTA × 100.                                                                                                                  |
| « Budget approuvé du PTA »           | Total des montants approuvés du périmètre courant.                                                                                                                                        |
| « Dépenses renseignées »             | Dépenses connues, accompagnées du nombre de tâches renseignées ; une information partielle n’est pas présentée comme un total final complet.                                              |
| « Dépenses des activités clôturées » | Dépenses finales des seules activités clôturées.                                                                                                                                          |
| « Restant à reverser »               | Reversement encore dû selon les bases financières disponibles.                                                                                                                            |
| « Reversement confirmé »             | Reversements déclarés dans l’application ; ce libellé ne signifie pas un contrôle bancaire par SIGRE.                                                                                     |
| « À votre attention »                | Dossiers demandant une action correspondant au rôle : brouillons, corrections, examens, autorisations ou reversements. Un nombre limité de raccourcis est affiché avec le total concerné. |

Avec 2 activités clôturées sur 10 approuvées, l’exécution physique du PTA est 20 %. Avec 200 000 F CFA de dépenses clôturées pour 1 000 000 F CFA de budget approuvé, son exécution financière est 20 %.

Si la base du calcul est nulle, l’écran affiche « 0 % » par convention ; le taux reste mathématiquement non calculable. Un « - » dans le suivi financier indique une donnée absente ou non confirmée, pas zéro. Les taux ne sont pas artificiellement plafonnés à 100 %.

Dans une activité, le solde signé « montant approuvé − dépenses » est distinct du reversement requis, qui ne devient jamais négatif, et du reversement déjà déclaré.

### 11.2 Historique

L’« Historique » de l’activité présente ses événements métier : création, changements enregistrés, affectations, soumissions, décisions, réalisation, demandes, déclarations et clôture. Le détail identifie la date, l’auteur, l’action, l’élément concerné et, lorsqu’ils existent, les valeurs « Avant » / « Après » et le motif.

L’« Historique » global est réservé au Validateur et à l’Admin technique. Pour le Validateur, il regroupe les événements par dossier : activité, PTA ou demande financière distincte. L’ouverture d’un dossier permet de parcourir ses événements ; son état actuel se distingue des décisions prises auparavant. Les filtres comprennent la catégorie et le type de dossier. L’Admin consulte une liste chronologique d’événements, y compris l’administration des accès, avec recherche et filtres. L’export CSV respecte le périmètre autorisé.

Une sauvegarde sans changement ne crée pas un événement métier supplémentaire. Les frappes intermédiaires, la navigation et la lecture des notifications ne constituent pas des modifications métier. Les mots de passe, codes de connexion et journaux techniques de sécurité ne figurent pas dans cet historique.

### 11.3 Notifications

| Événement                                                       | Destinataires                             | Canal                                                                                                                                                                                            |
| --------------------------------------------------------------- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Nouvelle affectation par un contrôleur ou réaffectation         | Nouveaux Agents affectés actifs.          | Notification et une tentative d’email.                                                                                                                                                           |
| Soumission de programmation, modification, retrait ou transfert | Superviseurs actifs éligibles à l’examen. | Notification et récapitulatif pour le destinataire désigné et éligible, selon les conditions ci-dessous.                                                                                         |
| Prévalidation de ces dossiers                                   | Validateurs actifs alors éligibles.       | Notification et récapitulatif pour le destinataire désigné et éligible, selon les conditions ci-dessous.                                                                                         |
| Soumission puis prévalidation d’une demande financière          | Contrôleurs éligibles à chaque étape.     | Notification et récapitulatif pour le destinataire désigné et éligible, selon les conditions ci-dessous.                                                                                         |
| Retour en correction                                            | Agents responsables actifs.               | Notification pour chacun ; un seul courriel au soumissionnaire s’il est encore Agent actif et responsable, sinon à l’Agent actif dont l’affectation continue est la plus ancienne. Motif inclus. |
| Approbation définitive                                          | Agents affectés actifs.                   | Notification dans l’application uniquement.                                                                                                                                                      |
| Relance d’échéance                                              | Agents affectés aux activités éligibles.  | Notification et une tentative d’email lors du traitement des relances.                                                                                                                           |

Les contrôleurs reçoivent un récapitulatif des dossiers restant à traiter, y compris les anciennes demandes encore en attente, au lieu de courriels individuels d’examen. Le traitement est prévu du lundi au vendredi à partir de 8 h, heure de Porto-Novo. Seuls les destinataires désignés et éligibles le reçoivent ; une désignation absente ou invalide ne provoque aucun envoi à d’autres personnes. Les anciens avis individuels ne sont pas renvoyés.

Pour un retour de demande de reversement après clôture, les responsables sont les Agents affectés au moment de la clôture et toujours actifs. La même priorité au soumissionnaire, puis à l’affectation la plus ancienne, s’applique au courriel.

Dans « Projets », le Validateur définit les « Superviseurs du projet », le « Superviseur destinataire des courriels » du projet et le « Validateur destinataire des emails - tous les projets ». Ce dernier choix est commun à tous les projets. La réception d’un courriel ne remplace pas les conditions d’autorisation du dossier.

Le traitement des relances retient les activités à partir de 21 jours avant leur fin approuvée, hors activités déjà échues, clôturées ou retirées. Un cycle est conservé pour chaque Agent et date de fin approuvée ; un nouvel Agent ou une nouvelle date peut produire un nouveau cycle. L’auto-affectation lors de la création par l’Agent ne produit pas d’avis d’affectation.

« Notifications » distingue « Lue », « Non lue » et « Déjà traitée ». Une demande peut être traitée par un autre contrôleur tout en restant non lue. « Tout marquer comme lu » change la lecture, pas la décision métier. Les liens conduisent au dossier courant et ne réservent pas le contrôle à leur destinataire.

Chaque personne ne lit que ses notifications. L’Admin technique ne dispose pas d’une boîte générale. Un échec ou une incertitude de livraison d’email ne déclenche pas de renvoi automatique et ne défait pas une affectation ou décision déjà enregistrée. L’acceptation de l’email par le service d’envoi ne prouve pas sa réception.

### 11.4 Documents et exports produits

| Sortie                         | Contenu et usage                                                                                                                                                                                                                |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| « Fiche récapitulative »       | PDF ou Excel produit à la demande pour une activité ayant une version approuvée : programmation, tâches, réalisation, règlement, chronologie, références des pièces et date de génération. Disponible après clôture ou retrait. |
| « Exporter le PTA en CSV »     | Activités du périmètre annuel approuvé, identité et référence, dates approuvées, état courant, allocation, dépenses finales, virements confirmés, reversement requis et déclaré, dates de règlement et de clôture.              |
| « Rapport de travail Excel »   | Synthèse annuelle et feuille « Activités » : référence, nom, dates approuvées, état, budget, dépense finale et surplus reversé.                                                                                                 |
| « Rapport de travail PDF »     | Rapport annuel de travail présentant la synthèse et les faits annuels du même périmètre.                                                                                                                                        |
| Export CSV de l’« Historique » | Événements accessibles au profil et correspondant au périmètre demandé ; l’événement de génération ne s’inclut pas lui-même.                                                                                                    |

Un clic sur « Fiche récapitulative » télécharge le PDF. La flèche adjacente ouvre le choix « PDF » ou « Excel ». Les deux formats comprennent un espace de signature manuscrite pour l’Agent de saisie, le Superviseur et le Validateur, identifiés à partir de la programmation approuvée. Cet espace ne constitue pas une signature électronique ni une nouvelle validation. La rubrique des pièces est omise lorsqu’elle est vide. Les dates sont présentées pour la lecture humaine ; les horodatages utilisent l’heure de Porto-Novo.

Les sorties reflètent les données au moment de la génération ; elles ne reconstituent pas une situation à une date passée. Les filtres d’une liste d’activités ne réduisent pas à eux seuls le contenu de l’export annuel du PTA. Les rapports annuels sont des documents de travail, sans signature électronique intégrée.

Le CSV utilise des en-têtes français et un séparateur point-virgule. Les cellules textuelles sont protégées contre leur interprétation comme formules dans un tableur. Excel conserve les grands montants dépassant 15 chiffres sous forme de texte exact identifié. Les finances inachevées restent vides ; un zéro validé après clôture est explicitement zéro. Dans les rapports, un taux sans base de calcul est présenté comme « Non calculable », même lorsque le tableau de bord utilise « 0 % ».

## 12. Comptes, connexion et profil personnel

### 12.1 Invitation et gestion des utilisateurs

L’Admin technique ouvre « Utilisateurs », recherche ou filtre les comptes par rôle, puis utilise « Inviter un utilisateur ».

| Champ ou information     | Règle                                                                                                                                                                     |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Prénom et nom de famille | Obligatoires pour une nouvelle invitation ; 100 caractères maximum pour chaque champ et 200 pour le nom complet assemblé.                                                 |
| Adresse email            | 254 caractères maximum ; identifie le compte et reçoit les invitations et codes. L’adresse est normalisée pour éviter plusieurs identités dues à la casse ou aux espaces. |
| Rôle                     | Un seul profil : Agent de saisie, Superviseur, Validateur, Partenaire ou Admin technique. Un Admin peut inviter un autre Admin.                                           |
| État du compte           | En attente d’activation, actif ou désactivé ; conséquence du parcours, pas choix libre par l’utilisateur.                                                                 |
| Invitation               | Suivi de l’envoi et actions « Renvoyer » ou « Révoquer » lorsque l’invitation est encore éligible.                                                                        |

L’invitation dure sept jours et ne sert qu’une fois. Seule l’invitation courante, délivrée et non expirée permet de définir le mot de passe et d’activer le compte. Un renvoi éligible remplace l’ancienne preuve ; une révocation est définitive et ne se contourne pas en recréant la même identité en attente.

La modification du rôle d’un compte existant et la désactivation des comptes Admin sont désactivées. Le rôle initial reste choisi lors de l’invitation. « Désactiver » concerne les comptes métier actifs éligibles. Les affectations actives doivent être résolues avant l’action. L’identité et l’historique sont conservés, et les sessions et codes en attente sont invalidés. L’Admin ne réalise pas ces actions sur son propre compte. Le premier Admin reste un compte de bootstrap protégé : sa récupération et le renvoi de son invitation par l’application sont désactivés. Les Admins invités utilisent le parcours normal de récupération ; leurs invitations en attente peuvent être renvoyées ou révoquées. Aucun compte désactivé ne peut être réactivé ou réinvité dans le parcours courant.

### 12.2 Connexion et récupération du mot de passe

La connexion comprend l’adresse email et le mot de passe, puis la saisie du code reçu par email dans « Vérification ». Le code doit être conservé tel quel, y compris ses éventuels zéros initiaux. La définition ou la récupération du mot de passe ne connecte pas automatiquement l’utilisateur.

| Élément                  | Conditions                                                                                                                                                                                               |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Mot de passe             | De 12 à 128 caractères ; au moins une majuscule, une minuscule, un chiffre et un symbole autre qu’un espace ; confirmation identique. Les espaces ne sont pas supprimés silencieusement du mot de passe. |
| Code de connexion        | Valable dix minutes ; cinq essais ; verrouillage de dix minutes après épuisement.                                                                                                                        |
| « Renvoyer le code »     | Au plus trois renvois, espacés d’au moins 60 secondes.                                                                                                                                                   |
| Phase avant session      | Contexte de vérification limité à 15 minutes.                                                                                                                                                            |
| Échecs de mot de passe   | Dix par compte en 15 minutes ; limitation des requêtes d’authentification à 120 par adresse IP et minute.                                                                                                |
| Lien de récupération     | Valable dix minutes ; pas de remplacement ni de prolongation tant qu’une preuve valide existe.                                                                                                           |
| Demandes de récupération | Au plus trois par email en dix minutes et vingt par adresse IP par minute.                                                                                                                               |
| Sessions                 | Plusieurs appareils possibles ; maximum de 24 heures par session et délai maximal d’inactivité de 24 heures. Le rafraîchissement automatique n’entretient pas l’activité utilisateur.                    |

« Mot de passe oublié ? » produit une réponse neutre, sans révéler si le compte existe, est éligible ou si l’email a échoué. Les comptes métier actifs et les Admins invités peuvent récupérer leur mot de passe. Le premier Admin, créé par le bootstrap opérateur, en est exclu. Le changement de mot de passe invalide toutes les sessions et codes en attente, puis un avis de changement est tenté.

Une session expirée impose une nouvelle connexion. La déconnexion ferme l’accès local ; si la confirmation du service n’est pas reçue, l’application indique « Déconnexion non confirmée » et propose de réessayer. Aucun appareil n’est dispensé du code lors d’une nouvelle connexion.

### 12.3 Mon profil

« Mon profil » affiche les prénoms, le nom, l’adresse email et le rôle. L’utilisateur peut modifier ses prénoms et son nom, puis « Enregistrer les modifications » : chaque champ est obligatoire et limité à 100 caractères, avec 200 caractères maximum pour le nom complet assemblé. Il ne modifie pas son adresse email ou son rôle depuis cet écran. Si une modification concurrente est détectée, il doit recharger le profil avant de recommencer.

## 13. Matrice des rôles et des privilèges

Cette section récapitule les droits par action. Les conditions de visibilité, d’affectation et d’indépendance décrites en section 2 restent applicables à chaque ligne.

| Abréviation | Profil                             |
| ----------- | ---------------------------------- |
| AS          | Agent de saisie                    |
| SP          | Agent superviseur et prévalidateur |
| VD          | Validateur définitif               |
| AT          | Admin technique                    |

- **Oui** : droit accordé sur les dossiers accessibles, sous les conditions de la ligne.
- **Affecté** : Agent actuellement responsable de l’activité.
- **Éligible** : contrôleur du rôle et du stade requis, distinct de l’autre contrôleur et sans contribution excluante.
- **Non** : action non autorisée pour ce profil.

### Accès au compte et administration

| Action                                                    | AS  | SP  | VD  | AT  | Conditions et limites                                                                                                                                                                  |
| --------------------------------------------------------- | --- | --- | --- | --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Se connecter, se déconnecter                              | Oui | Oui | Oui | Oui | Compte actif ; mot de passe puis code reçu par email.                                                                                                                                  |
| Consulter « Mon profil », modifier ses prénoms et son nom | Oui | Oui | Oui | Oui | Uniquement son propre profil ; adresse email et rôle non modifiables dans cet écran.                                                                                                   |
| Demander la récupération de son mot de passe              | Oui | Oui | Oui | Oui | Pour l’Admin invité, preuve temporaire et réponse neutre ; aucun accès automatique après changement. Le premier Admin de bootstrap reste exclu.                                        |
| Consulter et filtrer « Utilisateurs » et les invitations  | Non | Non | Non | Oui | Accès administratif, distinct des affectations métier.                                                                                                                                 |
| « Inviter un utilisateur »                                | Non | Non | Non | Oui | Identité nominative, email et rôle autorisé, y compris Admin technique.                                                                                                                |
| « Renvoyer » une invitation                               | Non | Non | Non | Oui | Invitation encore éligible ; la nouvelle preuve remplace la précédente.                                                                                                                |
| « Révoquer » une invitation                               | Non | Non | Non | Oui | Révocation définitive ; recréer l’identité en attente ne doit pas la contourner.                                                                                                       |
| Modifier le rôle d’un compte existant                     | Non | Non | Non | Non | Fonction désactivée ; le rôle initial est choisi lors de l’invitation.                                                                                                                 |
| « Désactiver » un compte                                  | Non | Non | Non | Oui | Compte métier ordinaire actif ; pas son propre compte ni un compte Admin. Conservation de l’identité et de l’historique ; les affectations actives doivent être résolues au préalable. |
| Réactiver ou réinviter un compte désactivé                | Non | Non | Non | Non | Parcours non ouvert. Le cycle de vie des Admins est limité à l’invitation ; aucun changement de rôle ni désactivation.                                                                 |
| Choisir librement un autre rôle pour sa session           | Non | Non | Non | Non | Aucun cumul ni bascule libre de profil.                                                                                                                                                |

### Consultation, référentiels et PTA

| Action                                                                           | AS  | SP  | VD  | AT  | Conditions et limites                                                                      |
| -------------------------------------------------------------------------------- | --- | --- | --- | --- | ------------------------------------------------------------------------------------------ |
| Consulter le « Tableau de bord » métier, « Prévisions (PTA) » et « Réalisation » | Oui | Oui | Oui | Non | Respect de la visibilité des activités, notamment des brouillons initiaux.                 |
| Consulter les projets, PTA, activités, tâches et sous-tâches accessibles         | Oui | Oui | Oui | Non | Les anciens projets restent consultables ; la lecture ne vaut pas autorisation d’agir.     |
| Utiliser les écrans de gestion « Partenaires » et « Projets »                    | Non | Non | Oui | Non | Les autres profils métier peuvent lire les références nécessaires dans les parcours PTA.   |
| Créer un organisme dans « Partenaires » ; modifier son nom ou sa description     | Non | Non | Oui | Non | Description facultative, limitée à 4 000 caractères.                                       |
| Désactiver un organisme                                                          | Non | Non | Non | Non | Fonction non ouverte.                                                                      |
| Créer un projet                                                                  | Non | Non | Oui | Non | Au plus un projet actif par organisme.                                                     |
| Modifier le nom d’un projet                                                      | Non | Non | Oui | Non | Son organisme de rattachement reste fixe.                                                  |
| Clôturer un projet                                                               | Non | Non | Oui | Non | Projet vide ou ne contenant que des activités clôturées ou retirées.                       |
| Rouvrir un projet clôturé ou changer son rattachement                            | Non | Non | Non | Non | Pas de parcours de réouverture ou de déplacement.                                          |
| Créer un PTA                                                                     | Non | Oui | Oui | Non | Un seul PTA par projet et année ; projet actif.                                            |
| Modifier le nom ou la description d’un PTA                                       | Non | Oui | Oui | Non | Projet et année non modifiables.                                                           |
| Créer une « Catégorie » de tâche                                                 | Oui | Non | Oui | Non | Nom obligatoire, description facultative ; création distincte de la sauvegarde d’activité. |
| Configurer les Superviseurs du projet et les destinataires des courriels         | Non | Non | Oui | Non | Dans « Projets » ; destinataire Validateur commun à tous les projets.                      |

### Programmation, affectations et modifications

| Action                                                                         | AS                  | SP                  | VD                  | AT  | Conditions et limites                                                                                                                      |
| ------------------------------------------------------------------------------ | ------------------- | ------------------- | ------------------- | --- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Créer une activité dans un PTA existant                                        | Oui                 | Oui                 | Oui                 | Non | AS : espace complet et affectation automatique à lui-même. SP/VD : création d’un brief avec intitulé et au moins un Agent actif.           |
| Consulter un brouillon initial                                                 | Oui, sous condition | Oui, sous condition | Oui, sous condition | Non | Seulement son créateur et les Agents actuellement affectés. Le rôle de contrôle ne donne pas accès à tous les brouillons.                  |
| Compléter ou corriger la programmation, les tâches et sous-tâches              | Affecté             | Non                 | Non                 | Non | Brouillon ou correction autorisée ; pas de modification directe d’une version approuvée.                                                   |
| Enregistrer un brouillon incomplet                                             | Affecté             | Non                 | Non                 | Non | Intitulé seul possible pour l’activité ; chaque tâche/sous-tâche enregistrée a un nom et un montant entier positif ou nul.                 |
| Retirer un élément de brouillon                                                | Affecté             | Non                 | Non                 | Non | Confirmation et conservation de l’historique ; une tâche déjà soumise ne peut pas être supprimée par ce mécanisme.                         |
| Soumettre ou resoumettre la programmation                                      | Affecté             | Non                 | Non                 | Non | Dates, catégories, pondérations et budgets complets ; nouvelle version conservée sans modification ultérieure.                             |
| « Modifier les responsables »                                                  | Non                 | Oui                 | Oui                 | Non | Activité accessible, ni clôturée ni retirée ; garder au moins un Agent, sélectionner des Agents actifs.                                    |
| Prévalider la programmation ou la retourner avec un motif                      | Non                 | Éligible            | Non                 | Non | Première étape seulement.                                                                                                                  |
| Valider définitivement la programmation ou la retourner avec un motif          | Non                 | Non                 | Éligible            | Non | Après prévalidation par une autre personne ; retour directement aux Agents.                                                                |
| « Demander une modification », préparer et soumettre la révision               | Affecté             | Non                 | Non                 | Non | Activité approuvée ; changement réel nécessaire et respect des blocages financiers.                                                        |
| « Annuler la modification »                                                    | Affecté             | Non                 | Non                 | Non | Motif obligatoire ; restauration de la version approuvée et conservation de l’historique.                                                  |
| Prévalider ou retourner une modification                                       | Non                 | Éligible            | Non                 | Non | Mêmes exclusions que pour la programmation initiale.                                                                                       |
| Approuver définitivement ou retourner une modification                         | Non                 | Non                 | Éligible            | Non | Après prévalidation ; aucune réécriture de la version précédemment approuvée.                                                              |
| « Demander un retrait »                                                        | Affecté             | Non                 | Non                 | Non | Activité approuvée, sans réalisation physique ou financière ni traitement financier ; aucune modification en cours.                        |
| « Demander un transfert »                                                      | Affecté             | Non                 | Non                 | Non | Activité approuvée, même démarrée ; aucune modification en cours. PTA ultérieur du même projet et tous les PTA annuels couverts existants. |
| Annuler une demande de retrait ou de transfert en attente                      | Affecté             | Non                 | Non                 | Non | Motif obligatoire.                                                                                                                         |
| Prévalider ou retourner un retrait ou un transfert                             | Non                 | Éligible            | Non                 | Non | Première étape du contrôle.                                                                                                                |
| Approuver définitivement ou retourner un retrait ou un transfert               | Non                 | Non                 | Éligible            | Non | Transfert vers un PTA existant, d’une année ultérieure, du même projet.                                                                    |
| Choisir manuellement le statut d’une activité ; restaurer une activité retirée | Non                 | Non                 | Non                 | Non | Les états résultent des actions ; retrait définitif.                                                                                       |

### Réalisation, demandes financières et clôture

| Action                                                               | AS      | SP       | VD       | AT  | Conditions et limites                                                                                                                 |
| -------------------------------------------------------------------- | ------- | -------- | -------- | --- | ------------------------------------------------------------------------------------------------------------------------------------- |
| Renseigner l’avancement et les dépenses                              | Affecté | Non      | Non      | Non | Programmation approuvée, date de début prévue atteinte, aucune suspension applicable.                                                 |
| Corriger une dépense enregistrée                                     | Affecté | Non      | Non      | Non | Motif et historique ; respecter les gels financiers. Une correction ne supprime pas à elle seule une obligation de financement.       |
| Proposer une « Correction des dépenses » après décaissement approuvé | Affecté | Non      | Non      | Non | Avant tout virement confirmé et clôture ; total non augmenté ; motif obligatoire.                                                     |
| Prévalider ou retourner une correction des dépenses                  | Non     | Éligible | Non      | Non | Exclusions financières ; les virements annulés à la soumission restent annulés.                                                       |
| Approuver ou retourner une correction des dépenses                   | Non     | Non      | Éligible | Non | Après prévalidation ; anciennes décisions conservées, nouvelles demandes de virement nécessaires si le total corrigé reste positif.   |
| « Demander le financement complémentaire »                           | Affecté | Non      | Non      | Non | Augmentation budgétaire approuvée ; complément calculé par SIGRE, distinct de la révision du budget.                                  |
| Prévalider ou retourner le complément                                | Non     | Éligible | Non      | Non | Exclusions financières décrites en section 2.                                                                                         |
| Approuver ou retourner le complément                                 | Non     | Non      | Éligible | Non | Après prévalidation par une autre personne.                                                                                           |
| Annuler une demande de complément en attente                         | Affecté | Non      | Non      | Non | Motif ; l’obligation de financement ne disparaît pas.                                                                                 |
| Soumettre une « Demande de décaissement »                            | Affecté | Non      | Non      | Non | Toutes les tâches approuvées terminées et dépenses finales connues ; montant positif dans la limite du solde de dépenses à autoriser. |
| Soumettre une « Demande de virement »                                | Affecté | Non      | Non      | Non | Montant positif dans la limite du décaissement approuvé encore disponible.                                                            |
| Joindre une observation ou un fichier à une demande                  | Affecté | Non      | Non      | Non | Observation et un fichier facultatifs, PDF/JPEG/PNG ; faits figés dès la soumission.                                                  |
| Consulter une demande, ses décisions et sa pièce jointe              | Oui     | Oui      | Oui      | Non | Activité accessible ; la pièce de demande est distincte des documents généraux de l’activité.                                         |
| Prévalider ou retourner un décaissement ou un virement               | Non     | Éligible | Non      | Non | Nouvelle chaîne pour chaque demande.                                                                                                  |
| Autoriser ou retourner un décaissement ou un virement                | Non     | Non      | Éligible | Non | Après prévalidation ; motif obligatoire pour le retour.                                                                               |
| Annuler un décaissement ou un virement en attente                    | Affecté | Non      | Non      | Non | Motif ; impossible après approbation.                                                                                                 |
| Modifier une demande déjà soumise ou une décision définitive         | Non     | Non      | Non      | Non | Après retour, déposer une nouvelle demande ; les faits d’origine restent conservés.                                                   |
| « Confirmer le virement effectué »                                   | Affecté | Non      | Non      | Non | Montant exact approuvé, date effective et note facultative ; déclaration d’une opération externe.                                     |
| Corriger la date ou la note du virement effectué                     | Affecté | Non      | Non      | Non | Motif ; interdit après reversement ou clôture, montant inchangé.                                                                      |
| Soumettre ou annuler une demande de reversement en attente           | Affecté | Non      | Non      | Non | Règlement rapproché et montant positif calculé ; motif pour annuler. Possible après clôture.                                          |
| Prévalider ou retourner une demande de reversement                   | Non     | Éligible | Non      | Non | Première étape ; traitement suspendu pendant l’examen d’un transfert.                                                                 |
| Approuver ou retourner une demande de reversement                    | Non     | Non      | Éligible | Non | Après prévalidation par une autre personne ; traitement suspendu pendant l’examen d’un transfert.                                     |
| « Renseigner le reversement »                                        | Affecté | Non      | Non      | Non | Demande approuvée ; montant exact intégral dû, une seule déclaration, avant ou après clôture.                                         |
| « Corriger le reversement » : date ou note                           | Affecté | Non      | Non      | Non | Motif ; possible après clôture, montant inchangé.                                                                                     |
| Soumettre une « Déclaration sans dépense »                           | Affecté | Non      | Non      | Non | Toutes les tâches terminées avec zéro explicitement enregistré ; motif obligatoire.                                                   |
| Prévalider ou retourner une déclaration sans dépense                 | Non     | Éligible | Non      | Non | Exclusions financières ; un retour permet une nouvelle déclaration.                                                                   |
| Valider ou retourner une déclaration sans dépense                    | Non     | Non      | Éligible | Non | Après prévalidation ; base exacte de la déclaration contrôlée.                                                                        |
| Annuler une déclaration sans dépense                                 | Affecté | Non      | Non      | Non | Seulement en attente, avec un motif ; historique conservé.                                                                            |
| « Clôturer l’activité »                                              | Affecté | Non      | Non      | Non | Travaux terminés et toutes les conditions de règlement satisfaites ; pas de validation supplémentaire.                                |
| Rouvrir une activité clôturée ou saisir librement sa date de clôture | Non     | Non      | Non      | Non | Clôture définitive et datée par SIGRE.                                                                                                |
| Exécuter une opération bancaire depuis SIGRE                         | Non     | Non      | Non      | Non | SIGRE conserve les demandes et déclarations ; il n’effectue aucun mouvement bancaire.                                                 |

### Pièces justificatives, historique, exports et notifications

| Action                                                            | AS                         | SP       | VD       | AT  | Conditions et limites                                                                                                                          |
| ----------------------------------------------------------------- | -------------------------- | -------- | -------- | --- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Lister et télécharger les « Pièces justificatives » de l’activité | Oui                        | Oui      | Oui      | Non | Activité accessible ; nouvelle autorisation à chaque livraison.                                                                                |
| Prévisualiser une image                                           | Oui                        | Oui      | Oui      | Non | JPEG/PNG uniquement ; pas de prévisualisation PDF.                                                                                             |
| « Ajouter une pièce »                                             | Affecté                    | Oui      | Oui      | Non | Activité accessible ; affectation courante obligatoire pour un Agent ; PDF/JPEG/PNG, 30 Mio maximum.                                           |
| « Retirer la pièce » avec un motif, avant clôture                 | Affecté, fichier personnel | Non      | Oui      | Non | VD : tout fichier ; retrait logique avec historique, pas d’effacement des faits.                                                               |
| Retirer une pièce après clôture                                   | Non                        | Non      | Oui      | Non | Motif obligatoire.                                                                                                                             |
| Ajouter une « Pièce corrigée » liée à un retrait                  | Affecté, fichier personnel | Non      | Oui      | Non | Nouveau fichier, sous réserve du droit d’ajout ; pas de modification des octets d’origine.                                                     |
| Restaurer une pièce retirée ou réécrire son contenu               | Non                        | Non      | Non      | Non | Retrait définitif ; une correction utilise une nouvelle pièce.                                                                                 |
| Consulter l’« Historique » d’une activité                         | Oui                        | Oui      | Oui      | Non | Même périmètre de lecture que l’activité.                                                                                                      |
| Consulter et exporter l’« Historique » global                     | Non                        | Non      | Oui      | Oui | VD : événements de PTA, activités, validations et finances. AT : ensemble des événements métier exposés, y compris l’administration des accès. |
| Télécharger la « Fiche récapitulative » en PDF ou Excel           | Oui                        | Oui      | Oui      | Non | Version approuvée existante ; reste disponible après retrait ou clôture.                                                                       |
| Exporter le PTA en CSV et les rapports annuels Excel/PDF          | Oui                        | Oui      | Oui      | Non | Données autorisées et complètes du périmètre demandé ; rapports de travail.                                                                    |
| Consulter ses « Notifications » et les marquer comme lues         | Oui                        | Oui      | Oui      | Non | Uniquement ses propres notifications ; aucun accès général à la boîte d’autrui.                                                                |
| Recevoir les avis d’affectation, correction et échéance           | Affecté                    | Non      | Non      | Non | Selon l’événement et l’affectation active ; pas de relance automatique répétée.                                                                |
| Recevoir une notification d’examen                                | Non                        | Éligible | Éligible | Non | Au stade où la personne peut agir ; le lien ne confère aucun droit supplémentaire.                                                             |

## 14. Parcours illustrés

Les exemples suivants illustrent les enchaînements et les calculs. Ils ne constituent pas des données enregistrées dans SIGRE.

### 14.1 Activité avec dépenses et reversement

1. Le Validateur crée un organisme puis un projet actif. Le Superviseur crée le PTA de l’année.
2. Un Agent crée une activité de 100 000 F CFA avec deux tâches de 60 000 et 40 000 F CFA, pondérées à 60 % et 40 %. Les dates sont cohérentes ; l’Agent est affecté.
3. L’Agent soumet. Un Superviseur prévalide, puis un Validateur distinct approuve.
4. À partir du début prévu de l’activité, l’Agent renseigne la réalisation. Les deux tâches sont terminées et leurs dépenses finales sont respectivement 50 000 et 30 000 F CFA : total 80 000 F CFA.
5. L’Agent demande un décaissement de 80 000 F CFA ; les deux contrôleurs l’autorisent.
6. L’Agent demande un virement de 80 000 F CFA ; une nouvelle prévalidation et une nouvelle autorisation sont nécessaires.
7. Après le mouvement bancaire externe, l’Agent confirme le montant autorisé et sa date effective.
8. SIGRE calcule un reversement de 100 000 − 80 000 = 20 000 F CFA. L’Agent soumet la demande ; le Superviseur prévalide et un Validateur distinct approuve. Après le retour externe des fonds, l’Agent l’enregistre avec sa date.
9. L’Agent clôture. La clôture est datée par SIGRE ; elle ne demande pas de nouvelle validation. Il aurait aussi pu clôturer dès la fin de l’étape 7, puis terminer le reversement après clôture.

### 14.2 Règlement partiel en plusieurs demandes

Pour 80 000 F CFA de dépenses finales, l’Agent peut faire autoriser un premier décaissement de 30 000 F CFA puis un second de 50 000 F CFA. Chaque demande suit ses deux contrôles ; il ne peut pas y avoir deux décaissements simultanément en examen.

Les virements sont demandés sur leurs décaissements approuvés respectifs, dans les montants encore disponibles, puis autorisés et confirmés. Après seulement 30 000 F CFA de virements confirmés, la clôture reste impossible : les 50 000 F CFA restants doivent encore être réglés. Le reversement devient disponible après rapprochement de l’ensemble, pas après le seul premier paiement.

### 14.3 Retour et nouvelle soumission

Un Validateur retourne la programmation parce qu’une justification manque. Le motif est visible par les Agents affectés. Un Agent reprend le dossier et le soumet ; le Superviseur doit de nouveau prévalider avant une décision finale.

Pour une demande de virement retournée, l’ancienne demande et son motif restent conservés. L’Agent dépose une nouvelle demande ; il ne modifie pas le montant d’une demande déjà soumise et n’annule pas le décaissement approuvé qui lui sert de base.

### 14.4 Augmentation budgétaire

Une activité approuvée à 100 000 F CFA doit passer à 120 000 F CFA. L’Agent prépare une modification motivée ; l’exécution est suspendue lorsqu’il la soumet à l’examen. La programmation révisée reçoit les deux validations. L’Agent demande ensuite le complément calculé de 20 000 F CFA, qui nécessite lui aussi les deux contrôles. La reprise reste bloquée tant que les autorisations nécessaires ne sont pas acquises.

**Cas d’un dépassement déjà enregistré.** Une activité dispose d’un budget approuvé de 100 000 F CFA. L’Agent enregistre par erreur un total de 110 000 F CFA : la saisie est conservée, mais la poursuite est bloquée. Une correction motivée ramène les dépenses réelles à 90 000 F CFA : le dépassement disparaît, sans financement supplémentaire pour cette erreur. Si les dépenses réelles restent de 110 000 F CFA, une révision approuvée portant le budget à ce montant, suivie de l’approbation du complément de 10 000 F CFA, est nécessaire. Un complément déjà dû pour une augmentation approuvée reste à traiter malgré une correction ultérieure.

### 14.5 Activité sans dépense

Toutes les tâches sont terminées et chaque dépense est explicitement zéro. L’Agent explique le motif dans une déclaration sans dépense, un Superviseur prévalide et un Validateur distinct approuve. L’Agent peut alors clôturer sans créer de décaissement, de virement ou de reversement fictif. Une dépense restée vide empêcherait ce parcours.

### 14.6 Transfert vers l’année suivante

Une activité approuvée n’a pas démarré et n’a aucun traitement financier. Le PTA de l’année suivante existe dans le même projet. L’Agent demande le transfert en renseignant son motif et les nouvelles périodes de l’activité et des tâches concernées. Jusqu’à la décision finale, le dossier reste placé dans le PTA d’origine. Après les deux approbations, le même dossier apparaît dans le PTA de destination avec son historique conservé.

## 15. Lecture des contrôles pour les équipes de test et de sécurité

Pour comprendre une autorisation, il faut combiner le profil, la visibilité de l’activité, l’affectation courante, l’étape et les contributions antérieures. Le rôle seul ne suffit pas. La matrice se lit avec les conditions détaillées des sections précédentes.

| Situation à examiner                                                                        | Résultat fonctionnel                                                                                                                                                                       |
| ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Agent non affecté à une activité soumise                                                    | Lecture possible ; modification, réalisation, demandes et dépôt de pièces refusés.                                                                                                         |
| Accès au brouillon initial d’un autre créateur sans affectation                             | Contenu non accessible, y compris par son adresse directe ou ses documents.                                                                                                                |
| Retrait d’affectation alors qu’un formulaire reste ouvert                                   | Ancien droit d’action inutilisable lors de l’enregistrement suivant.                                                                                                                       |
| Réaffectation d’une activité clôturée ou retirée                                            | Refus.                                                                                                                                                                                     |
| Contrôleur créateur du seul brief                                                           | Contrôle possible au bon stade, sous réserve des autres exclusions.                                                                                                                        |
| Ancien contributeur devenu contrôleur                                                       | Exclusion conservée sur le dossier concerné.                                                                                                                                               |
| Validation finale avant prévalidation, ou par la même personne                              | Refus ; deux étapes et deux personnes distinctes.                                                                                                                                          |
| Double soumission ou décision sur une version dépassée                                      | Aucune décision supplémentaire appliquée sur une base périmée ; relecture de l’état courant.                                                                                               |
| Programmation incomplète ou répartitions déséquilibrées                                     | Brouillon possible dans ses limites ; soumission refusée.                                                                                                                                  |
| Dépassement du montant prévu d’une tâche, sans dépassement du budget de l’activité          | Pas d’insuffisance de financement déclenchée par ce seul écart.                                                                                                                            |
| Dépenses enregistrées dépassant le budget approuvé de l’activité                            | Saisie conservée ; poursuite bloquée tant que le dépassement persiste ou qu’un complément reste dû. Une correction motivée peut résoudre une erreur de saisie ; l’historique est conservé. |
| Réalisation pendant un gel de programmation ou financier                                    | Refus selon le blocage ; correction limitée pendant une insuffisance de financement comme décrit en section 8.                                                                             |
| Retour d’un virement après décaissement approuvé                                            | Décaissement conservé ; nouvelle demande de virement et deux nouveaux contrôles.                                                                                                           |
| Clôture avec reliquat non réglé, dépense inconnue ou déclaration zéro requise non approuvée | Refus, même avec un avancement de 100 %.                                                                                                                                                   |
| Déclaration d’une date de règlement future                                                  | Refus.                                                                                                                                                                                     |
| Téléchargement ou aperçu d’une pièce retirée                                                | Refus ; l’ancienne adresse ne rétablit pas l’accès.                                                                                                                                        |
| Notification d’autrui, historique ou export hors de ses droits                              | Accès refusé ; les filtres ne donnent pas de droits supplémentaires.                                                                                                                       |
| Changement de rôle, désactivation ou changement de mot de passe                             | Anciennes sessions et codes en attente invalidés.                                                                                                                                          |
| Dépense absente, dépense nulle et grand montant                                             | Valeurs distinctes, sans arrondi financier ni zéro inventé.                                                                                                                                |

Ces situations décrivent les résultats du fonctionnement présenté, sans constituer un procès-verbal de tests. Les informations sensibles et les droits sont contrôlés lors de chaque accès et de chaque action, y compris lorsqu’une adresse est utilisée directement au lieu du menu.
