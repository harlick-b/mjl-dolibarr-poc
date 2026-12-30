# Plan des livrables documentaires de SIGRE

Décisions arrêtées le 8 décembre 2026. Ce document organise la production des
livrables ; il ne constitue pas une attestation de conformité ou de recette.

## 1. Décisions et règles de rédaction

Tous les livrables sont rédigés en français pour des lecteurs qui ne connaissent
pas encore SIGRE. Chaque document explique son objectif, son public, le contexte
nécessaire et les termes employés. Les phrases restent directes ; les sigles sont
définis à leur première utilisation. Les libellés des écrans sont repris exactement.
Utiliser le tiret simple plutôt que le tiret cadratin.

Les documents remis doivent rester compréhensibles sans accès au dépôt. Une
référence à un fichier interne ne remplace jamais une explication. La documentation
de maintenance peut indiquer les chemins utiles pour retrouver le code, en
expliquant aussi la responsabilité des composants concernés.

La documentation décrit le fonctionnement existant. Les écarts découverts sont
signalés au responsable du projet et suivis dans le plan ou le suivi interne ; ils
ne sont pas présentés comme des fonctionnalités disponibles dans les guides.
Les documents de contrôle et les rapports de tests conservent, eux, leurs constats
et limites : un résultat non vérifié ne devient pas un résultat réussi.

Les documents sont préparés sur `main`. Leur diffusion vers les branches
d’environnement se fera par fusion de `main`, sans procédure de synchronisation
supplémentaire. Aucune fusion ni mise en production n’est réalisée par ce plan.

Les décisions de périmètre sont les suivantes :

- L’intégrité porte sur les demandes, décisions et dépenses enregistrées dans
  SIGRE. Aucun grand livre comptable ni nouveau système d’écritures n’est demandé.
- Aucune donnée historique n’est à importer. Une note d’absence de reprise est
  requise ; aucun outil d’import ou de nettoyage n’est à développer.
- Le raccordement SSO, c’est-à-dire la connexion par le service d’identité du MJL,
  reste différé. La [note Keycloak](sso-keycloak.md), reprise de `preprod` le
  24 décembre 2026, identifie les paramètres connus et le parcours local déjà
  développé sur cette branche. Elle distingue ce travail de la connexion réelle,
  encore désactivée, et du code disponible sur `main`.
- SPD est interprété provisoirement comme « Schéma physique des données ».
  Cette interprétation est cohérente avec les modèles conceptuel et logique
  demandés, mais sa portée contractuelle reste à confirmer avec le client.
- Le cahier de tests existe selon le responsable du projet. Son examen est
  différé jusqu’à sa transmission ; il ne sera ni recréé ni déclaré incomplet
  sans lecture.
- Un guide utilisateur unique réunit les parcours communs, l’administration et
  les parcours métier : Admin technique, Agent de saisie, Superviseur et Validateur.
  Il ne couvre pas le portail externe. Les captures sont réservées près des procédures.

## 2. État des livrables

« Existant » signifie que le document est disponible, pas qu’il est accepté par
le client. « À produire » signifie qu’aucun livrable correspondant n’a été trouvé
dans le périmètre du dépôt examiné.

| Livrable                                           | État                                 | Travail restant                                                                                                         |
| -------------------------------------------------- | ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| Document Technique d’Architecture                  | Existant                             | Conserver sa forme courte ; corriger uniquement les écarts avérés avec la version livrée.                               |
| Documentation fonctionnelle, rôles et privilèges   | Existante                            | Réutiliser comme référence détaillée ; maintenir les règles et les libellés.                                            |
| Fiche des fonctionnalités par rôle                 | Existante                            | Réutiliser pour les parcours, sans recopier les mêmes descriptions dans plusieurs références.                           |
| Cahier de tests                                    | Existant, non examiné                | Attendre sa transmission ; vérifier ensuite la couverture et la présence éventuelle de résultats.                       |
| Référentiel des données                            | Rédigé et revu                       | 39 tables et 443 champs décrits ; vérification des sources, sans contrôle d’une base déployée.                          |
| Documentation API et maintenance                   | Rédigée et revue                     | Guide français et contrat OpenAPI généré ; parcours internes et reprise technique.                                      |
| Note de migration sans reprise                     | Rédigée et revue                     | Absence de reprise, initialisation, mises à niveau, sauvegarde, restauration et contrôles de mise en service.           |
| Guide utilisateur commun, administration et métier | Rédigé et revu                       | Un document unique avec procédures et 17 emplacements de captures ; images à fournir.                                   |
| Dossier de sécurité                                | Base interne existante               | Préparer le livrable français, les responsabilités et les preuves associées, sans déclarer une conformité non vérifiée. |
| Déploiement et exploitation                        | Scripts et procédure existants       | Préparer le dossier français de la version livrée et vérifier les opérations sur l’environnement cible.                 |
| Rapports de sécurité et de charge                  | Rapports de livraison non identifiés | Définir les scénarios, exécuter les contrôles autorisés et consigner les résultats réels.                               |
| Formation et transfert de compétences              | À préparer                           | Préparer les exercices et le support, puis consigner les séances et la remise des livrables.                            |

## 3. Lots et critères de fin

L’ordre ci-dessous est retenu. Chaque lot fait l’objet d’une revue indépendante
avant de passer au suivant. Les ajouts s’appuient sur les documents existants ;
aucun nouveau guide ne doit simplement recopier une référence déjà disponible.

### Lot 1. Référentiel des données

Produire `referentiel-donnees.md` pour expliquer les données métier et leur
organisation, puis leur traduction dans PostgreSQL :

- Le dictionnaire précise le sens des champs, les unités, les valeurs admises,
  les conditions obligatoires et les règles de calcul ou de conservation.
- Le modèle conceptuel des données (MCD) montre les objets métier et leurs liens.
- Le modèle logique des données (MLD) montre les tables et leurs relations.
- Le schéma physique des données (SPD) précise les types PostgreSQL, clés,
  contraintes, index et protections importantes, y compris les déclencheurs
  qui empêchent les modifications interdites.
- La gouvernance décrit les responsabilités, les accès, les corrections et le
  cycle de vie des données. Les durées de conservation non décidées ne sont
  pas inventées.

La lecture commence par les concepts métier, puis présente les détails techniques.
Les grands schémas sont répartis par domaine pour rester lisibles. Le document
explique notamment la différence entre une donnée courante et une décision
historique conservée.

Critère de fin : les objets, relations et règles documentés sont confrontés aux
modèles, migrations et traitements de la version étudiée. Un simple diagramme
issu des classes ne suffit pas à prouver les contraintes présentes en base.
Les limites de vérification sont consignées dans le suivi du lot.

### Lot 2. Documentation API et maintenance

Produire un guide français détaillé accompagné du contrat OpenAPI de la même
version. Il doit permettre à une autre équipe technique de comprendre SIGRE,
diagnostiquer un problème et préparer une modification.

Le guide couvre le vocabulaire métier, les parcours, l’installation et la
configuration, l’organisation du backend, l’authentification, les cookies et la
protection anti-CSRF, les autorisations, les points d’accès, les champs, les
réponses, les erreurs, la pagination et des exemples complets. Il explique aussi
les transactions, les conflits de version, l’audit, les protections financières,
les migrations, les tests et les procédures de diagnostic.

Les exemples utilisent des données fictives et aucun secret réel. Les capacités
d’intégration futures sont distinguées des accès actuellement disponibles ; aucun
nouveau mécanisme d’authentification externe n’est ajouté pour rédiger le guide.

Les commentaires du code sont examinés sur les mécanismes décrits. Les ajouts
justifiés expliquent la raison d’une règle, d’un ordre d’opérations ou d’une
protection difficile à comprendre. Ils ne répètent pas les instructions et ne
justifient pas une refonte du code. Toute modification de comportement découverte
reste un travail distinct à proposer.

Critère de fin : une revue confronte les exemples et les contrats à la version
étudiée, et vérifie que le guide permet de retrouver les responsabilités, de
comprendre les refus et d’identifier les contrôles à exécuter avant modification.

### Lot 3. Note de migration et d’absence de reprise

Produire une note courte expliquant qu’aucun ancien dossier ni historique ne doit
être importé. Décrire la création du schéma, l’initialisation contrôlée des accès
et les vérifications avant utilisation. Distinguer cette situation des futures
migrations de schéma et de la sauvegarde des données qui seront ensuite saisies.

Critère de fin : la note couvre l’exigence de reprise sans inventer des sources,
un nettoyage, un import ou des opérations déjà exécutées.

### Lot 4. Guide utilisateur commun, administration et métier

Produire un guide unique, conformément à la décision de regrouper les deux guides.
La prise en main est commune ; une partie concerne les opérations de l’Admin
dans SIGRE et une autre les parcours de l’Agent, du Superviseur et du Validateur.
L’administration du serveur reste dans la documentation d’exploitation.
Reprendre les noms de pages et d’actions de l’interface.

Chaque procédure indique son objectif, le profil concerné, les conditions de
départ, le chemin dans les écrans, les étapes, le résultat attendu et la manière
de traiter les refus usuels. Les instructions restent utilisables avant insertion
des captures.

Prévoir un emplacement de capture au plus près de l’étape concernée, avec :

> **Capture à insérer : GU-MET-01**
>
> Écran attendu : nom exact de la page et profil utilisé.
>
> État à montrer : situation nécessaire pour comprendre l’action.
>
> Légende : ce que le lecteur doit repérer.

Les identifiants distinguent les parcours communs (`GU-COM`), l’administration
(`GU-ADM`) et les parcours métier (`GU-MET`) du même guide. Les captures seront réalisées avec des données de démonstration,
sans coordonnées personnelles ni secrets. Les espaces réservés restent visibles
jusqu’à l’ajout des images ; ils ne sont pas remplacés par des écrans inventés.

Critère de fin : parcours confrontés à l’interface, texte relu pour un débutant,
et liste des captures ajoutées ou encore à fournir. La rédaction peut être revue
avant les images ; la remise finale signale explicitement les captures manquantes.

### Lot 5. Sécurité, exploitation et preuves de vérification

Compléter les livrables français à partir du référentiel de sécurité et des
procédures existantes. Préparer les scénarios de contrôle et de charge sans lancer
une campagne ni modifier la production dans ce lot documentaire.

Les essais nécessitent une version identifiée, un environnement autorisé, des
volumes et seuils convenus, puis des résultats et des constats de correction.
La disponibilité de tests automatisés ne remplace pas un rapport d’exécution.
Le cahier de tests sera réutilisé dès sa transmission.

Les contrôles sur la VM incluent le déploiement, HTTPS, les accès techniques,
la protection du stockage et des sauvegardes, ainsi que la restauration. Le
chiffrement n’est pas déduit de la présence d’une somme de contrôle.

Critère de fin : documents et preuves disponibles sont identifiés séparément des
opérations encore à exécuter. Les essais réels et l’intégration SSO feront l’objet
de leurs propres lots lorsque leurs prérequis seront disponibles.

### Lot 6. Formation et remise

Préparer les exercices à partir des guides utilisateurs, puis le transfert
technique à partir du guide API et des procédures d’exploitation. Prévoir la
liste des documents remis, leurs versions, les participants, les questions
restantes et la confirmation de réception.

Critère de fin : distinguer les supports préparés des séances réellement tenues
et de l’acceptation du client. Aucune formation n’est déclarée réalisée sur la
seule base d’un support écrit.

## 4. Avancement et vérification

| Étape                                  | Situation                                                                                                                                                              |
| -------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Décisions de périmètre et de rédaction | Consignées dans ce plan.                                                                                                                                               |
| Inventaire initial                     | Réalisé sur les documents et le code disponibles ; cahier de tests différé.                                                                                            |
| Lot 1                                  | Terminé pour la rédaction : `referentiel-donnees.md`, dictionnaire, MCD, MLD, SPD, calculs et gouvernance. Deux revues indépendantes, constats corrigés et revérifiés. |
| Lot 2                                  | Terminé pour la rédaction : guide API et maintenance, contrat OpenAPI généré et validé ; corrections confirmées par deux revues indépendantes.                         |
| Lot 3                                  | Terminé pour la rédaction : `note-migration-sans-reprise.md`, revue indépendante sans constat bloquant. Aucune opération sur une base.                                 |
| Lot 4                                  | Terminé pour la rédaction : `guide-utilisateur.md`, deux revues indépendantes et constats corrigés ; 17 captures à fournir.                                            |
| Lots 5 et 6                            | Planifiés ; aucune exécution déclarée.                                                                                                                                 |
| SSO                                    | Configuration de `preprod` reprise dans `sso-keycloak.md` ; DSI responsable des comptes SSO, accès et rôles ; permissions fines à vérifier, raccordement différé.      |

Après chaque lot, mettre à jour ce tableau avec les livrables produits, les
vérifications réalisées et les seuls points encore ouverts. Une personne ou un
agent distinct de l’auteur relit les exigences, le document et les éléments de
preuve ; les constats bloquants sont corrigés avant clôture du lot.

Pour les changements documentaires seuls, vérifier les différences, les liens,
les fichiers nouveaux et la cohérence des affirmations avec les sources. Ne pas
lancer de suites applicatives pour un simple changement de texte. Les commentaires
ou exemples exécutables modifiés ultérieurement reçoivent les contrôles adaptés.

L’absence de données à importer et le périmètre financier sont décidés. Les
points externes restants sont la transmission du cahier de tests, la confirmation
du sens contractuel de SPD, les décisions de gouvernance, les objectifs de charge,
les informations d’identité du MJL et la disponibilité de l’environnement cible.
Ces points restent suivis pour les prochains lots et la remise finale.

### Vérification du lot 1

Référence applicative étudiée : commit `2c0f8cd9`, migrations jusqu’à
`0059_reviewer_summary_delivery`. Le fichier de données décrit les sources,
pas une base de production inspectée. Les deux relectures ont comparé les
39 tables et les 443 champs aux modèles, notamment leurs types et la possibilité
de conserver une valeur absente. Les créations de tables des migrations
correspondent au même ensemble ; les protections importantes ont été lues dans
les migrations et les traitements associés.

Les corrections de revue portent sur le sens de la révision d’annulation d’un
virement, le développement du sigle PTA, la présentation des états et étapes,
et l’explication complète des calculs. Une revue complémentaire a conduit à
préciser les empreintes de session et de protection anti-CSRF, ainsi que la date
de prise en charge des envois : celle-ci ne prouve pas leur achèvement.
La relecture indépendante a confirmé ces corrections et levé les deux constats.
Le contrôle `git diff --check`, le contrôle direct des fichiers nouveaux
et la vérification de couverture du dictionnaire complètent cette lecture.
Aucune suite applicative ni migration n’a été exécutée : seuls des documents
sont ajoutés ou modifiés. Les diagrammes ont été relus dans leur notation Mermaid ;
leur rendu final reste à vérifier lors de la mise en forme des livrables.

Pour les lots suivants, conserver la distinction entre une donnée courante,
une copie approuvée et une déclaration historique. Les règles de calcul doivent
être expliquées avec leurs cas de valeur absente, pas seulement nommées.

### Vérification du lot 2

Le guide `guide-api-maintenance.md` explique les parcours internes et répertorie
121 opérations. Le contrat `api/openapi.json` est généré intégralement depuis
les routes : 117 chemins et 228 schémas. Il reste un artefact dérivé, jamais
un contrat à modifier manuellement. Référence : `2c0f8cd9` et corrections
documentaires de ce lot, sans modification des règles ou du format des requêtes.

La validation par `openapi_spec_validator.validate` a d’abord signalé une
description placée au mauvais niveau dans les métadonnées des pièces jointes
financières. Cette description a été déplacée dans `requestBody`, puis le contrat
a été régénéré et sa validation a réussi. Aucun appel à la base ni démarrage
de serveur n’est nécessaire à cette génération. La couverture des 121 opérations
internes par le catalogue a été contrôlée automatiquement.

Les commentaires des mécanismes présentés ont été examinés. Le commentaire
du début d’activité lors d’un transfert a été corrigé pour distinguer activité
commencée et activité non commencée. Les autres commentaires utiles sont
conservés sans ajout répétitif. Un commentaire explique désormais pourquoi la
prise en charge d’un email est enregistrée avant l’appel au prestataire : éviter
un second envoi après une interruption ou un résultat incertain. Le README indique maintenant `/openapi.json`
à la place de l’interface `/docs`, désactivée dans cette version.

La revue métier a signalé une description incorrecte du téléchargement de logo.
Le catalogue et l’explication du format, de la version et des limites des logos
ont été corrigés. La revue des standards a confirmé la génération et la validité
du contrat. Les deux relectures indépendantes ont confirmé le candidat corrigé,
sans constat bloquant restant.

Contrôles finaux exécutés sur le candidat :

- `git diff --check` et `git diff --no-index --check /dev/null` pour chacun des
  nouveaux fichiers documentaires : aucune erreur d’espacement.
- Génération par la commande du guide, comparaison exacte de `app.openapi()`
  avec le fichier livré et `openapi_spec_validator.validate` : réussies.
- Analyse des exemples JSON, validation directe par `ActivityCreate`,
  `ExecutionMutation`, `DisbursementSubmit` et `ErrorResponse`, contrôle des
  blocs de code et des liens locaux : réussis. Ces contrôles ne soumettent aucune
  commande métier et n’établissent pas l’éligibilité d’un dossier réel.
- `backend/.venv/bin/ruff check backend/app/planning/finance/request_attachments.py backend/app/serializers/activity_planning.py` : réussi.

La première validation OpenAPI avait échoué avant la correction décrite ci-dessus ;
la validation finale porte sur le contrat régénéré après cette correction.
Aucune suite métier, migration ou opération sur une base déployée n’a été lancée.
Les prochaines évolutions de contrat doivent régénérer l’artefact et vérifier
sa validité, en complément de la lecture des schémas : la présence d’un JSON
généré ne suffit pas à établir sa conformité OpenAPI.

Une revue complémentaire du lot 2 a relevé deux explications manquantes : le choix
du corps de création d’activité selon le rôle et la correction des dépenses déjà
gelées. Le guide précise maintenant les variantes, leurs conditions et des exemples,
ainsi que les effets de la soumission et de l’approbation d’une correction.
La relecture indépendante a confirmé ces ajouts, sans constat bloquant restant.
La règle de clôture à zéro a également été précisée pour rappeler l’exception
de la correction financière approuvée à zéro.

Contrôles ciblés après ces ajouts : les six exemples JSON ont été validés par
leurs modèles d’entrée ou de réponse, dont `ActivityBriefCreate` et `AmendmentInput` ;
le contrat généré est inchangé. Ruff sur `workflow_notifications.py`, les blocs
Markdown, la ponctuation et les contrôles d’espacement ont réussi. Aucun test
métier ni accès à une base n’a été exécuté pour ces textes et commentaires.
Pour les prochaines révisions du guide, expliciter les conditions qui sélectionnent
un modèle ou un parcours : une union OpenAPI ne décrit pas, à elle seule, le rôle
requis ou les effets financiers de l’opération.

### Vérification du lot 3

La note française `note-migration-sans-reprise.md` formalise l’absence de données
externes à importer et distingue cette décision de la préservation des données
SIGRE existantes. Elle décrit l’initialisation des accès, les mises à niveau du
schéma, la sauvegarde, le retour après incident et les preuves attendues.
Elle ne contient pas de commande à exécuter ni de résultat opérationnel inventé.

Sources examinées : décision du responsable du projet, exigences de sécurité,
README et procédure VM, commandes d’initialisation et modèles de stockage du
commit `2c0f8cd9`. Les fichiers d’exploitation présents sur `preprod` ont été
identifiés en lecture seule ; aucune activation VM n’en est déduite.
La compatibilité d’un futur candidat, la restauration et la recette restent à
vérifier sur les environnements concernés. Le cahier de tests reste différé.

La revue indépendante a confirmé la cohérence de la note, sans constat bloquant.
`git diff --check`, les contrôles directs des fichiers nouveaux avec
`git diff --no-index --check /dev/null`, ainsi que les contrôles des références,
de la ponctuation et des blocs Markdown ont réussi. Aucun test applicatif,
aucune migration, aucun email et aucun accès à une base n’ont été lancés pour ce lot.

### Vérification du lot 4

Le document unique `guide-utilisateur.md` réunit la prise en main, les procédures
administratives et les parcours métier. Il explique les rôles, les prérequis,
les chemins dans les écrans, les étapes, les résultats et les refus courants.
Les 17 emplacements de captures distinguent les écrans communs (3),
l’administration (2) et les parcours métier (12). Aucune image n’est encore fournie.

La rédaction a été confrontée aux composants et aux libellés de l’interface
présents dans l’arbre de travail sur `main`, à partir du commit `2c0f8cd9`, ainsi
qu’aux règles métier. Les modifications de code préexistantes ont été conservées ;
ce lot n’a modifié que le guide et le présent plan. Les procédures décrivent
l’interface examinée, sans déduire une validation d’environnement déployé.

Deux relectures indépendantes, métier et standards, ont relevé puis confirmé les
corrections du parcours de remplacement des pièces, de ses permissions, de
l’exception applicable au créateur de la description initiale et des libellés
exactement affichés. Aucun constat bloquant ne reste ouvert dans ce périmètre.

Contrôles : `git status --short`, `git diff --stat`, comparaison du plan avec sa
copie avant le lot, lecture directe du guide nouveau, `git diff --check` et
`git diff --no-index --check /dev/null` sur les deux documents. Les vérifications
Python des identifiants de captures, des références internes interdites dans le
guide, de la ponctuation et des blocs Markdown ont réussi. Aucun test applicatif,
accès à une base, envoi d’email ou parcours dans un navigateur n’a été exécuté :
ce lot ne change aucun comportement de l’application.

La remise illustrée nécessite encore les captures sur un environnement autorisé
et leur confrontation aux procédures. Pour les mises à jour, vérifier le libellé
de l’action dans le composant réellement affiché : le titre d’un formulaire peut
différer du choix qui permet de l’ouvrir. Les lots 5 et 6 ne sont pas commencés.

La revue complémentaire du guide utilisateur a conduit à quatre corrections :
la fin physique des tâches et sous-tâches s’enregistre normalement à 100 %, la
correction de dépenses passe par l’enregistrement d’un brouillon avant sa
soumission, le projet se choisit dans le formulaire de création du PTA, et les
contrôleurs ouvrent la création d’activité avec « Ajouter une activité au PTA ».
La procédure précise aussi le motif nécessaire à une modification de réalisation
et la distinction entre travail terminé et dépense encore inconnue. Les captures
prévues ont été conservées et leur légende adaptée lorsque nécessaire.

Les deux relecteurs indépendants ont confirmé ces corrections sans constat
restant dans les passages modifiés. Les contrôles d’espacement, de ponctuation,
de références et des 17 identifiants de captures ont été relancés avec succès.
La comparaison avec le guide avant correction a été lue directement. Aucun test
applicatif n’a été lancé pour ces seuls changements documentaires ; les captures
et la vérification dans un navigateur restent à réaliser.
