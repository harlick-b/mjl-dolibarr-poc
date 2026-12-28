# Plan des changements après la réunion client

24 décembre 2026. **Phases 1 à 4 autorisées.** La phase 1 a été revue et corrigée.
La phase 2 a été complétée après les constats de revue ; vérification et revues
indépendantes terminées le 28 décembre, sans constat bloquant restant.
La phase 3 est commitée dans `f936eb3b`. La phase 4 a ensuite été autorisée et
a commencé par le droit d’entrée indépendant. La documentation SSO a été
transférée et `.local/` est ignoré par Git. Mise à jour du 28 décembre :
Observateur et PTF rejoignent la phase 4 comme catégories configurables en lecture
seule. Le rattachement PTF et l'accès documentaire remplacent les exclusions
initiales correspondantes ; les preuves de livraison de phase 3 restent historiques.

## Contrat et limites

Les décisions acceptées appartiennent aux
[règles métier](business-rules.md#client-meeting-decisions--2026-12-24) ; les
corrections de présentation appartiennent au [guide de design](design.md).
Le [transfert SSO depuis preprod](sso-keycloak.md) distingue configuration connue,
code présent sur cette branche et raccordement futur. Ne pas réécrire ces choix
dans plusieurs plans, ni présenter les exigences comme déjà disponibles.

Les garde-fous restent les mêmes : montants XOF exacts, décisions approuvées
immuables, étapes de validation distinctes, absence d’auto-validation,
affectations et accès aux dossiers contrôlés par le serveur. Le catalogue de
permissions représente les actions existantes ; la configuration des rôles ne
crée pas de nouveaux traitements métier ni un moteur de workflows.

La préparation du SSO n’autorise pas son raccordement. Ce plan n’autorise aucune
fusion de branche, modification du ministère, mise en production ou donnée de
démonstration persistante. Les organismes partenaires restent utilisés par les
projets. La phase 3 a désactivé les accès externes ; la phase 4 doit désormais
permettre la consultation PTF limitée au Partenaire rattaché. Aucune nouvelle
page, aucun portail ni aucune action métier dédiée aux PTF : réutiliser les
surfaces de consultation existantes. Les écrans de gestion des rôles/exceptions
et le modal Admin de rattachement Partenaire restent demandés. Le modal réutilise
[BusinessModal et le style établi](design.md#shared-business-dialogs).

## Impacts constatés avant implémentation

| Domaine                 | Points à faire évoluer dans la phase correspondante                                                                                                                                                                                                                                                                                                                                                                                                         |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Accès et permissions    | `backend/app/auth/models.py`, contrats d’identité/invitation, `AuthService.principal`, contrôles métier, projections `allowed_actions`, `frontend/src/helpers/userRoles.js` et coordinateur d’accès. Le rôle fixe est aussi présent dans les contraintes et preuves historiques ; modifier seulement les boutons serait insuffisant. Les droits standard sont administrés dans SIGRE, les droits SSO par la DSI dans Keycloak, sans cumul des deux sources. |
| Comptes sans rôle       | Le contrat de session et le frontend refusent actuellement un rôle inconnu/absent. Autoriser seulement l’état d’attente vérifié, avec `FallbackState` et déconnexion ; conserver les autres refus et ne jamais choisir un rôle par défaut.                                                                                                                                                                                                                  |
| Garde des Sceaux (GS)   | Lectures des dossiers, projections sans brouillon non soumis, comptes, historique, documents et exports. L’absence de notifications doit couvrir les destinataires et les emails, pas seulement la cloche.                                                                                                                                                                                                                                                  |
| Partenaires externes    | Catalogue des rôles, invitations/affectation du rôle, portail et API associées, partage/retrait du partage, indicateurs et exports externes. Conserver les données métier et l’historique existants.                                                                                                                                                                                                                                                        |
| Navigation mobile       | `ApplicationSidebar.jsx` transforme actuellement toute la navigation en bloc au-dessus du contenu sous 762 px.                                                                                                                                                                                                                                                                                                                                              |
| Tables                  | `PlanningActivities.jsx` et `ExecutionList.jsx` imposent `table-fixed`, des proportions et des largeurs minimales élevées. Revoir aussi les autres listes, leurs en-têtes et les libellés longs.                                                                                                                                                                                                                                                            |
| Sélecteurs et dialogues | Les sélecteurs Projet/PTA de Prévisions et Réalisation, `FinancialRequestDetails.jsx`, les sections financières et leurs dictionnaires présentent du contexte répété et des libellés joints par `·`.                                                                                                                                                                                                                                                        |
| Pièces jointes          | Le plafond actuel de 20 MiB existe dans la validation frontend, le lecteur/validateur serveur partagé et plusieurs contraintes PostgreSQL. Le passage à 30 MiB demande une migration et la vérification des limites du transport utilisé.                                                                                                                                                                                                                   |

Ces constats initiaux proviennent de la lecture des sources. Les vérifications
navigateur de la phase 1 et leurs limites sont consignées ci-dessous.

## Phases consolidées

Plan regroupé le 28 décembre 2026 : **5 phases au total (0 à 4), dont 0 à 2
terminées dans `d1fa4efd`**. La phase 3 est désormais implémentée et revue dans
le commit `f936eb3b` ; la phase 4 est en cours. La phase 3 regroupe les anciennes
phases 3 et 4 ; la phase 4 regroupe les anciennes 5a, 5b, 5c et 6. Ce regroupement
ne modifie aucune exigence et ne démarre pas l’implémentation. Chaque phase
s’arrête à son périmètre ; sa clôture n’autorise pas automatiquement la suivante.

Les étapes internes restent vérifiées séparément, avec une revue indépendante
consolidée avant la clôture de chaque phase.

| Phase                                     | Résultat attendu                                                                                                                                                                                        | Vérifications ciblées avant clôture                                                                                                                                                                                                                             |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0. Cadrage et documentation               | Décisions consignées, configuration SSO connue sur `main`, `.local/` ignoré, rôle du ministre de la Justice nommé **Garde des Sceaux (GS)**.                                                            | Différences, liens, lecture des nouveaux fichiers, distinction entre branches et preuves historiques, revue indépendante.                                                                                                                                       |
| 1. Navigation et mise en page             | Navigation mobile compacte, tables adaptées au contenu, en-têtes lisibles et badges arrondis. Proposition : menu latéral ouvrable sur mobile.                                                           | Pages peuplées/vides, libellés longs, téléphone/tablette/desktop, zoom et clavier ; débordement contenu sans masquer les actions utiles.                                                                                                                        |
| 2. Sélecteurs et contenu                  | Sélection Projet/PTA cohérente, dialogues financiers utiles à la décision, retrait des assemblages par `·` sans autre séparateur décoratif ; suppression des seuls sous-titres et répétitions inutiles. | Changement Projet/PTA, retour navigation, choix au-delà de la première page, erreurs/chargement ; demandes, examen, retour et consultation avec conservation des montants, pièces et motifs utiles.                                                             |
| 3. Pièces jointes et accès Partenaire     | 30 MiB par fichier pour toutes les pièces jointes d’activité et de demandes financières, y compris reversement ; rôle Partenaire, accès et actions associés cachés/désactivés.                          | Limite exacte et dépassement, annonce/taille réelle, formats, accès et téléchargement ; migration sans altérer les pièces existantes ; refus des appels directs et routes externes, absence des contrôles de partage/invitation, catalogues internes préservés. |
| 4. Accès, permissions et Garde des Sceaux | Droit d’entrée distinct, rôles métier configurables, exceptions individuelles et consultation GS/Observateur/PTF ; rattachement Partenaire, lecture seule et source des droits standard/SSO conservés.  | Parcours complets décrits ci-dessous, contrôles serveur et interface, migrations sur PostgreSQL jetable, sessions/caches, affectations, validations, notifications, documents et exports.                                                                       |

Le raccordement SSO vient dans un lot ultérieur, à partir du code existant de
`preprod` et du contrat réconcilié ; il ne fait pas partie des phases applicatives
à lancer maintenant.
Le droit d’entrée absent doit refuser l’accès ; le droit présent sans rôle métier
doit ouvrir l’écran d’attente. L’adaptateur de `preprod` refuse actuellement ce
second cas : sa reprise devra corriger et vérifier cette différence.
La DSI reste responsable de la création et de l’accès des utilisateurs SSO,
de leurs rôles et de la gestion des droits côté Keycloak. La configuration
documentée fait référence ; les vérifications techniques du raccordement sont
décrites dans la
[note Keycloak](sso-keycloak.md#faisabilité-de-la-gestion-des-permissions-dans-keycloak).

### Ordre interne et critères de clôture

La phase 3 traite d’abord la limite de fichiers, puis la désactivation des accès
Partenaire. Ces changements restent séparables dans les commits et les contrôles ;
la phase n’est terminée que lorsque les deux sont vérifiés. Les organismes
Partenaires et les Projets internes restent utilisables.

La phase 4 suit cet ordre, sans nouvelle phase ni demande d’autorisation entre
les étapes une fois son implémentation autorisée :

1. **Accès à SIGRE** : un Admin autorise ou retire l’entrée d’un compte standard
   indépendamment du rôle. Vérifier le refus sans droit d’entrée même avec un rôle,
   l’attente sans données métier avec déconnexion, le retrait en session et la
   conservation de l’accès des comptes existants autorisés.
2. **Rôles et actions** : tous les Admins actuels peuvent créer/modifier les rôles
   métier et les affecter aux comptes standard, un rôle par personne. Vérifier les
   actions autorisées/refusées dans l’interface et par appel direct, les droits
   initiaux, les affectations, les étapes de validation, l’absence
   d’auto-validation et l’intégrité des preuves historiques sur PostgreSQL jetable.
   Inclure Observateur et PTF dans les catégories configurables et conserver les
   écrans de gestion. Admin reste administratif sans édition ni approbation
   métier ; GS, Observateur et PTF restent en lecture seule.
3. **Exceptions individuelles** : Selon le rôle / Autoriser / Refuser ; refus
   explicite prioritaire et retour à l’héritage sans exception résiduelle.
   Vérifier les changements de rôle, sessions/caches et garde-fous
   Admin/GS/Observateur/PTF. « Selon le rôle » retire l’exception ; « Autoriser »
   accorde l’action dans les limites protégées ; « Refuser » prévaut sur le rôle.
   Aucun remplacement local des droits SSO ; catalogue préparé pour la DSI.
4. **Consultation GS, Observateur et PTF** : vérifier les périmètres approuvés
   dans les règles métier, les refus serveur des écritures et les permissions
   réellement proposées dans les écrans existants. GS conserve comptes et
   historique d’administration ; Observateur n’y a pas accès. Tous deux excluent
   les brouillons non soumis et ne reçoivent ni notification ni email métier.
   Ajouter le rattachement d’un compte PTF à un Partenaire par un Admin via le
   modal partagé, sans nouvelle page PTF. Avant rattachement, aucune donnée métier.
   Vérifier l’isolation entre deux Partenaires dans listes, recherches, détails,
   documents, téléchargements et exports, y compris les appels directs.
   PTF consulte seulement les faits approuvés autorisés et la finance définitive
   après clôture. Les documents courants des activités approuvées de son
   Partenaire sont accessibles même sans indicateur de partage ; pièces retirées,
   brouillons et pièces d’un autre Partenaire restent refusés. Les contrôles de
   partage restent cachés/désactivés et l’historique existant est conservé.
   Auditer atomiquement le rattachement ; vérifier concurrence et sessions/caches
   pour qu’un ancien état d’accès ne contourne pas le périmètre courant.

Chaque étape comprend stockage, contrôles serveur et interface correspondant à
son résultat ; le backend seul ne la termine pas. Les nouvelles
permissions doivent aussi gouverner les affectations, l’éligibilité des réviseurs
et les notifications correspondantes, sans changer les règles de destinataires
et de fréquence. Aucune ancienne preuve d’approbation ne doit être réinterprétée
à partir d’un rôle modifié aujourd’hui.

L’exclusion des brouillons pour GS et Observateur couvre les créations et les modifications
non soumises, y compris leurs pièces jointes et leur contenu dans les historiques,
recherches et exports. La version approuvée reste consultable lorsqu’elle existe.
L’ouverture des documents PTF n’autorise pas le contenu d’un brouillon de
modification non soumis. La suppression du filtre de partage ne supprime aucun
contrôle sur l’activité parente, le Partenaire, le retrait ou le droit d’entrée.

La clôture de phase 4 exige une revue indépendante, par un agent qui n’a pas
implémenté les changements, des règles, du diff réel et des preuves finales.
Corriger les constats bloquants et retourner le candidat au même réviseur avant
clôture. Cette mise à jour du plan ne démarre aucune implémentation.

### Conséquences du regroupement

Deux clôtures de livraison remplacent les six restantes du découpage précédent.
Le volume fonctionnel et les vérifications ne diminuent pas ; moins de passages
entre lots peut réduire la coordination, sans garantir un délai plus court.
La phase 4 livre un ensemble cohérent, mais devient plus longue et plus sensible :
un défaut d’accès ou de permissions peut retarder toute sa clôture. Les contrôles
ciblés et commits cohérents limitent la difficulté de diagnostic ; les migrations
restent vérifiées contre le candidat final, sans promettre un retour arrière
simple après modification des données. Aucune migration globale unique n’est imposée.
Une revue indépendante de fin de phase couvre aussi les interactions entre étapes.
Le raccordement SSO effectif reste dans un lot ultérieur.

## Clés SSO confirmées et suite

Les huit clés Keycloak et leur correspondance sont confirmées le 28 décembre ;
le client les indique déjà activées. La table de référence appartient à la
[note SSO](sso-keycloak.md#clés-keycloak-confirmées-et-préparation-des-essais).
Aucune valeur de rôle ni question de périmètre Observateur/PTF ne reste ouverte.
Les deux catégories et leurs protections sont définies dans les règles métier ;
leur implémentation fait désormais partie de la phase 4. L’accès PTF est encore
bloqué dans le code livré en phase 3, pas dans le nouveau périmètre cible.

Terminer la phase 4 avant le raccordement et les essais SSO : rôles et actions,
exceptions individuelles, puis GS/Observateur/PTF et rattachement Partenaire,
avec les contrôles de clôture ci-dessus.
Préparer la correspondance et le catalogue des actions pour la DSI. La note SSO
énumère les prérequis des essais réels (intégration réconciliée avec `main`,
configuration documentée, comptes de test et transmission effective des droits).
Cette mise à jour documentaire ne raccorde pas Keycloak et ne modifie pas le
service du client. La vérification documentaire de ce périmètre actualisé est
consignée ci-dessous ; les résultats antérieurs ne valent pas revue de ce nouveau
périmètre. Le document dashboard indépendant reste exclu.

Rédaction livrée pour l’écran partagé d’attente : « Votre accès est en préparation » puis
« Votre compte est activé. Un administrateur doit encore vous attribuer un rôle. »

## Avancement et revue

Mise à jour Observateur/PTF du 28 décembre, base `da6e27c9` : plan, règles métier,
note SSO, statut projet et exigences de sécurité alignés sur les dernières
décisions. `git diff --stat`, `git diff --check`, Prettier sur ces cinq fichiers
et contrôle de 30 cibles documentaires locales : succès. Un agent indépendant
a relu le diff réel et les références, sans modification : aucun constat
bloquant. Aucun test runtime exécuté, car aucun comportement applicatif n’a
changé. Les constats historiques ci-dessous restent rattachés à leur candidat.
Les leçons existantes couvrent la distinction entre cible, code livré et preuve
de vérification ; aucune nouvelle leçon durable à ajouter.

Regroupement du 28 décembre : seuls ce plan et le statut projet sont modifiés.
`git diff --check`, Prettier et contrôle des 13 cibles Markdown locales : succès.
Un agent indépendant a relu le diff et confirmé la conservation des exigences,
des contrôles et des limites, sans constat bloquant. Aucun test runtime relancé :
ce changement est uniquement documentaire.

Les règles ont été confrontées au code de `main` et à la documentation SSO de
`preprod`. Les choix acceptés sont consignés dans leurs guides. L’utilisateur a
ensuite autorisé le démarrage par phases, puis demandé la revue et la correction
de la phase 1. Aucune connexion au ministère ni mise en production n’est engagée.

Vérification documentaire initiale du 24 décembre, avant la présente revue, sur le diff de travail de `main`
à partir de `a17c8a3a`, avec les deux nouveaux fichiers lus intégralement :

- `git diff --check` : aucune erreur ; statut et statistiques du diff examinés.
- Contrôle Python des liens Markdown locaux dans les fichiers modifiés et les
  deux nouveaux documents : 50 références, dont 7 ancres inter-fichiers,
  aucune cible ni ancre absente ; aucun blanc final dans les nouveaux fichiers.
- `git check-ignore -v .local/` : règle `/.local/` confirmée ;
  `git ls-files -- .local/` : aucun fichier suivi. Contenu de ce répertoire intact.
- Un agent distinct a examiné le diff, les deux documents complets, les règles
  voisines et les extraits sources fournis : aucun constat bloquant. Son accès
  aux outils étant indisponible, il n’a pas relu le disque ni réexécuté les
  commandes ; la revue porte explicitement sur les matériaux transmis.
- Aucun test runtime exécuté : aucun code applicatif ni schéma n’a changé.

Revue du plan après confirmation du libellé GS et clôture du cadrage SSO :

- Comparaison avec une copie des fichiers prise avant cette revue : seules
  les règles métier, le statut projet, ce plan et la note SSO ont changé.
- Corrections : libellé définitif, valeurs de rôles seules encore attendues,
  différence explicite entre refus d’entrée et attente sans rôle, et découpage
  de la phase 5 en trois parcours complets.
- Contrôles relancés : `git diff --check`, statut/statistiques, vérification
  Python 3 des liens (51 cibles locales, 8 ancres, aucune erreur), lecture des
  deux nouveaux documents, `git check-ignore -v .local/` et
  `git ls-files -- .local/` (ignoré, aucun fichier suivi).
- Deux relectures indépendantes ont relevé les décisions obsolètes et l’écart
  du parcours SSO. Les mêmes relecteurs ont confirmé les corrections sans
  constat bloquant dans les matériaux transmis. Leur revue porte sur ces
  textes et différences, sans accès aux fichiers ni réexécution des contrôles.
- Aucun test runtime : cette revue ne modifie ni code applicatif ni schéma.

### Phase 1 — corrections après revue

Le menu mobile est repliable, se ferme après navigation et avec Échap, et rend le
focus au bouton d’ouverture. Échap dans le menu de compte ferme ce sous-menu
sans fermer aussi la navigation. Sur desktop, le compte reste en bas et la
navigation défile si la hauteur manque. La grille mobile ne dilate plus l’en-tête.

Les tables d’activités prévues, de réalisation, de répartition et de tâches
utilisent des colonnes automatiques. Retrait de `min-w-max`, qui empêchait les
libellés longs de revenir à la ligne ; dates, montants et boutons restent lisibles.
Les noms de tâches gardent un minimum de 16 caractères typographiques de largeur
dans les deux tables de détail, sans largeur fixe. Le défilement horizontal reste
dans les tables et les filtres tiennent sur 320 px. L’en-tête d’action de la table
de réalisation contient désormais son libellé masqué accessible : celui-ci
provoquait à lui seul un débordement de page sur mobile. Le test de fermeture du
dialogue partenaire a été corrigé pour utiliser son bouton accessible et constater
le retrait réel du dialogue, sans dépendre d’un ancien conteneur CSS.

Les badges existants conservent le rayon approuvé de **6 px**, vérifié dans le
navigateur sur Prévisions, Réalisation et Comptes. L’anomalie carrée signalée n’a
pas été reproduite sur ces parcours ; aucun changement de badge n’est revendiqué.

Preuves du candidat de travail sur `main` (base `a17c8a3a`), 24 décembre :

- `npm run build` : succès ; artefacts `index-DBPqBfQJ.css` et
  `index-4MZ2wKlR.js`. Avertissement existant de taille de bundle, sans erreur.
- ESLint et `prettier --check` sur les dix fichiers JS/JSX modifiés : succès.
- `npm run test:unit -- src/App/app.test.jsx src/pages/Planning/pages/planning-projects-ptas.test.jsx src/pages/Execution/execution-list.test.jsx src/pages/Execution/execution-realization.test.jsx` :
  4 fichiers réussis, **57 tests réussis, 4 ignorés**. Les quatre tests ignorés
  préexistaient ; aucun contournement ajouté.
- Après le minimum de largeur des noms de tâches, relance ciblée des mêmes suites
  Prévisions et réalisation : **34 réussis, 4 ignorés**. La correction finale de
  positionnement du libellé masqué est vérifiée par la sonde navigateur ci-dessous.
- `MJL_PLAYWRIGHT_PORT=4186 MJL_PLAYWRIGHT_NO_SERVER=1 npx playwright test e2e/auth/mobile-navigation.spec.js` :
  **1 test réussi** : navigation clavier, retour du focus, navigation vers le profil
  et Échap imbriqué ; exécuté avant le dernier changement CSS limité à la table.
- Sondes visuelles locales `/tmp/phase1-visual.mjs` et
  `/tmp/phase1-detail-visual.mjs`, sur le preview de production avec réponses API
  contrôlées jetables : tables peuplées, textes longs, états vides des deux listes,
  320/390/768/1440 px ; commandes accessibles après défilement horizontal.
  Vérification complémentaire à 720 px avec texte à 200 % (pas un zoom navigateur),
  et navigation desktop à 350 px de hauteur. Captures temporaires `/tmp/phase1-*`.
  Les deux sondes ont réussi sur l’artefact final, y compris les sous-tâches
  développées, l’ouverture/fermeture de l’éditeur de réalisation et les actions
  des quatre tables après défilement. Aucun débordement du document constaté.
- Aucun changement backend, schéma ou contrat API ; aucune suite PostgreSQL lancée.
- `git diff --check` : succès ; statut et différences relus. Contrôle documentaire :
  61 cibles locales dans 13 fichiers Markdown, aucune cible absente. `.local/`
  toujours ignoré et aucun fichier de ce répertoire suivi.

Les deux agents indépendants ont relu le diff réel, les sources voisines, les
captures et le dossier de vérification ; aucun constat bloquant restant. Ils
n’ont pas réexécuté les suites runtime. Cette vérification technique ne constitue
pas une recette utilisateur. L’enseignement pour la suite : vérifier le retour à la
ligne et l’accès aux actions dans le navigateur ; `table-auto` seul ne garantit
pas un tableau lisible si sa largeur minimale ou ses cellules le contredisent.

### Phase 2 — sélecteurs et contenu

Les constats de la première revue ont été corrigés : les deux parcours utilisent
`ProjectPTASelector` pour la présentation, avec les mêmes libellés Projet et Année
du PTA, un partenaire identifié et une grille repliée sur téléphone. Les routes
conservent leurs chargements, erreurs, pagination et sélection. Le projet courant
reste sélectionnable lorsqu’il ne figure pas sur la page du catalogue affichée ;
l’année ne peut pas changer pendant un changement de projet.

Les demandes financières ne répètent plus leur type sous le titre. Les historiques
vides et séparateurs décoratifs du détail commun sont omis ; montants, documents,
auteurs, dates, observations et motifs restent accessibles. Les assemblages `·`
ont été retirés des parcours internes Prévisions/Réalisation, filtres, documents,
calendrier et résumés. Le portail Partenaire reste hors de cette phase : son retrait
est prévu en phase 3 du plan consolidé. La normalisation de l’historique conserve les anciens textes
en entrée et retire déjà ces séparateurs à l’affichage.

Les vérifications navigateur ont révélé deux défauts adjacents corrigés dans ce lot :
un filtre invisible conservait son écouteur Échap et empêchait les dialogues de se
fermer ; les valeurs de filtre restent dans le parent, mais le popover fermé est
démonté. Le raccourci de création des réviseurs relançait sa navigation à chaque
rendu ; une synchronisation à dépendances stables mène désormais au PTA attendu.
Les tests navigateur ont aussi été alignés sur les routes API avec slash final,
les champs financiers actuels, le port configurable et les libellés existants.
Aucun changement backend, stockage, permission ou limite de pièce jointe.

Vérification finale du 28 décembre 2026, candidat sur `main` (base `a17c8a3a`) :

- `npm run build` : succès ; artefacts `index--QHHYViE.css` et
  `index-Dczb7nmE.js`. Avertissement de taille du bundle conservé.
- `npm run test:unit -- src/pages/Planning/pages/planning-projects-ptas.test.jsx src/pages/Planning/pages/planning-activity-detail.test.jsx src/pages/Execution/execution-list.test.jsx src/pages/Execution/execution-realization.test.jsx src/pages/Execution/execution-finance.test.jsx src/pages/Dashboard/dashboard.test.jsx src/pages/Dashboard/pta-selection.test.jsx` :
  **7 fichiers réussis, 132 tests réussis, 4 ignorés**, en 97,93 s. Les tests ignorés
  préexistaient. Le simulateur signale `Window.scrollTo` non implémenté.
- `MJL_PLAYWRIGHT_PORT=4187 npx playwright test e2e/planning/planning-design.spec.js e2e/planning/project-selection.spec.js e2e/execution/activity-detail.spec.js e2e/auth/mobile-navigation.spec.js --reporter=line` :
  **17 tests réussis**, en 48,5 s, sur le build ci-dessus : navigation, dialogues,
  sélection Projet/PTA, pagination, changement d’année, erreur/reprise, rechargement,
  retour navigateur et absence de débordement mobile.
- Les captures des sélecteurs et du dialogue financier ont été inspectées ; les
  montants, documents et décisions restent lisibles. Aucun test backend ou
  PostgreSQL : ni code serveur, ni migration, ni contrat API modifié.
- Les tentatives interrompues et les échecs intermédiaires ne sont pas comptés
  comme réussis. Les commandes ci-dessus ont été relancées intégralement sur le
  candidat final ; journaux temporaires `/tmp/phase2-{unit,browser-final,build-final}.log`.

ESLint et Prettier sur les fichiers JS/JSX modifiés et ajoutés : succès ; Prettier
sur les documents modifiés et ajoutés : succès. `git diff --check` : succès.
Contrôle documentaire : 61 cibles locales dans 13 fichiers Markdown, aucune
absente. `.local/` reste ignoré et ne contient aucun fichier suivi.

Les deux agents indépendants (exigences et standards) ont revu le candidat final,
les sources voisines, les nouveaux fichiers, les captures et les journaux : aucun
constat bloquant restant. Ils n’ont pas réexécuté les suites runtime. L’enseignement
pour les prochains écrans : vérifier les interactions réelles des overlays fermés
et préserver la propriété des chargements dans les routes lors du partage visuel.

Chaque phase se termine par un agent distinct, chargé uniquement de relire les
exigences, le diff réel, le code voisin et les commandes/résultats. Il n’édite pas
les fichiers. L’auteur corrige les constats retenus et lui renvoie le candidat ;
aucun constat bloquant ne reste ouvert à la clôture. Cette revue n’est ni une
recette utilisateur ni une autorisation de production ou de phase suivante.

### Phase 3 — pièces jointes et accès Partenaire

Implémentation autorisée le 28 décembre après regroupement du plan. Le serveur
partage la limite de 31 457 280 octets entre documents d’activité et pièces des
demandes de décaissement, virement et reversement. Les formulaires valident avant
mutation et conservent le fichier avec une erreur associée au champ. La migration
`0060_attachment_limit` relève les quatre contraintes et actualise la preuve de
schéma attendue, sans modifier les pièces ni l’historique. Un retour au plafond
précédent échoue transactionnellement si une pièce dépasse 20 MiB.

Le rôle Partenaire disparaît des choix de navigation/invitation ; le serveur
refuse sa création, sa connexion et ses contextes existants. Les commandes de
partage/retrait du partage sont refusées et leurs contrôles/indicateurs masqués.
Les organismes Partenaires, Projets et preuves historiques restent intacts. Les
anciens tests de parcours portail réussis sont remplacés par des tests de refus ;
les tests de rendu et de migration pertinents sont conservés.

Les tests runtime utilisent
PostgreSQL local jetable, sans accès à une base de développement ou de production.
Le transport API direct est vérifié ; aucune limite de proxy déployé n’est attestée
et aucune configuration de production n’est modifiée. Les demandes financières
ajoutent au fichier jusqu’à 20 000 octets de métadonnées, à prévoir dans le plafond
HTTP du proxy lors d’un déploiement autorisé.

Vérification du 28 décembre 2026, candidat non commité sur `main`, base
`d1fa4efd` ; migration `0060_attachment_limit` et manifeste de schéma
`a9357019f1f4bcfa5cdb93b2a3808d1bce6330759913f0d9a242cf4745b04c8a` :

- Backend, depuis `backend/`, avec `TEST_DATABASE_URL` pointant exclusivement
  vers PostgreSQL jetable : `.venv/bin/pytest -q` sur
  `tests/partner_portal/test_disabled_access.py`, `test_partner_documents.py`,
  `test_partner_fiche.py`, les cinq dossiers `tests/webapi/partner_{profile,projects,ptas,activities,activity_detail}`,
  `tests/auth/test_auth.py`, `tests/auth/test_access.py` et les six cas ciblés ci-dessous :
  **47 réussis, 3 échecs et 1 erreur de préparation** (243,72 s), journal
  `/tmp/phase3-backend-final.log`. Ce groupe n’est donc pas présenté comme réussi.
- Les six cas ciblés réussis :
  `test_attachment_limit_migration_preserves_existing_document`,
  `test_attachment_limit_accepts_30_mib_and_rejects_one_byte_more`,
  `test_streaming_limit_rejects_before_accumulating_an_unbounded_body`
  dans `tests/execution/test_documents.py` ;
  `test_agent_enters_bounded_disbursement_details_and_optional_attachment`
  dans `test_disbursement.py` ;
  `test_agent_enters_virement_no_greater_than_approved_disbursement`
  dans `test_virement.py` ;
  `test_reversement_attachment_accepts_30_mib_and_rejects_oversize`
  dans `test_reversement_requests.py`. Ils vérifient notamment les téléchargements
  à 30 MiB, le rejet au-delà, la migration des pièces existantes et le refus
  transactionnel du retour à 20 MiB lorsqu’une grande pièce existe.
- Relance séparée `.venv/bin/pytest -q tests/webapi/partner_profile tests/webapi/partner_projects tests/webapi/partner_ptas tests/webapi/partner_activities tests/webapi/partner_activity_detail --maxfail=1` :
  **10 réussis** (43,30 s), `/tmp/phase3-contract.log`. Elle inclut le cas PTA
  dont la préparation avait dépassé le délai SQL dans le groupe précédent.
- Les trois échecs sont reproduits sur une archive de `d1fa4efd`, avec les mêmes
  commandes ciblées et PostgreSQL jetable : le rendu fiche Partenaire attend deux
  pages au lieu d’une (`test_template_uses_the_six_approved_sections_and_excludes_description`),
  le schéma d’erreur ignore son champ existant `fields`
  (`test_public_errors_omit_internal_correlation_ids`) et un ancien test descend
  sous la migration 0058, qui refuse déjà de supprimer l’historique
  (`test_upgrade_existing_a1_pending_proof_requires_deliberate_reissue`). Journaux
  `/tmp/phase3-fiche-baseline.log` (1 échec, 2 réussis) et
  `/tmp/phase3-auth-baseline.log` (2 échecs).
- Une tentative antérieure du fichier complet `test_documents.py` a été
  interrompue après 12 cas : 7 échecs, 5 réussis. Les 7 échecs ont été reproduits
  séparément sur `d1fa4efd` (`/tmp/phase3-baseline.log`) : anciennes attentes de
  visibilité des brouillons, clôture sans reversement approuvé, fiche et scénarios
  concurrents fondés sur ces anciennes attentes. Cette suite complète reste non
  validée ; ses échecs ne sont pas masqués par les réussites ciblées.
- Frontend : `npm run test:unit -- src/helpers/userRoles.page-catalog.test.js src/pages/PartnerPortal/partner-portal.test.jsx src/pages/Access/access.test.jsx src/pages/Execution/execution-finance.test.jsx src/pages/Execution/execution-reversement.test.jsx src/pages/Planning/pages/planning-activity-detail.test.jsx` :
  **6 fichiers réussis, 116 tests réussis, 1 ignoré préexistant** (104,09 s),
  `/tmp/phase3-ui-final.log`. Avertissements jsdom `Window.scrollTo` conservés.
- `npm run build` : succès ; artefacts `index-BD66rArE.js` et
  `index--QHHYViE.css`, `/tmp/phase3-build.log`. Avertissement de taille conservé.
  `MJL_PLAYWRIGHT_PORT=4187 npx playwright test e2e/partner-portal/partner-portal.spec.js e2e/planning/planning-design.spec.js e2e/execution/activity-detail.spec.js --reporter=line` :
  **14 réussis, 1 échec de fixture** ; après ajout de la réponse simulée de
  notifications, relance du seul fichier `e2e/partner-portal/partner-portal.spec.js`
  avec les mêmes options : **1 réussi** (8,1 s). Journaux
  `/tmp/phase3-browser.log` et `/tmp/phase3-partner-browser-final.log`.
- Ruff (contrôle et format), ESLint et Prettier sur les fichiers modifiés/ajoutés :
  succès. `mypy app` conserve **85 erreurs dans 21 fichiers**, exactement les mêmes
  diagnostics que `d1fa4efd` après normalisation des numéros de ligne ; ce contrôle
  global n’est pas vert. Journaux `/tmp/phase3-mypy{,-baseline}.log`.

Les deux agents indépendants ont relu le diff réel, les nouveaux fichiers, les
sources voisines et les journaux : aucun constat bloquant restant dans cette
phase. Ils n’ont ni modifié le code ni relancé les suites runtime.
`git diff --check` et le contrôle de 45 cibles documentaires locales réussissent.
`.local/` reste ignoré et aucun de ses fichiers n’est suivi. Le document de plan
dashboard apparu séparément dans le répertoire de travail est exclu de ce lot.
Les limites de vérification ci-dessus restent ouvertes hors de cette phase ;
aucune recette utilisateur ni mise en production n’est déclarée. Les leçons existantes couvrent ce lot : vérifier les
refus côté serveur autant que l’absence de boutons et rattacher les erreurs de
pièce au champ sans perdre la saisie. Aucun nouveau mécanisme général n’est ajouté.

### Phase 4 — accès, permissions et Garde des Sceaux

Autorisée le 28 décembre après revue et commit de la phase 3 (`f936eb3b`).
L’étape d’entrée ajoute un droit `application_access` indépendant du rôle nullable
et une source d’identité `standard`/`keycloak`, sans raccorder le SSO. La migration
`0061_application_access` conserve l’accès et le rôle des comptes existants ; elle
refuse un retour arrière qui supprimerait une décision d’accès ou un compte sans
rôle. Le manifeste de schéma est recalculé sur PostgreSQL jetable.

Un compte admis sans rôle peut terminer la connexion et se déconnecter, mais
aucune page métier ni requête de profil ne s’ouvre. Le composant partagé affiche
« Votre accès est en préparation » et explique qu’un administrateur doit encore
attribuer un rôle. La page Utilisateurs distingue l’accès autorisé/retiré et
permet sa modification pour les comptes standard actifs. Le retrait garde le
compte actif et son historique, mais invalide ses sessions et ses OTP en cours ;
une restauration demande une nouvelle connexion. La concurrence utilise la
version du compte et chaque changement est audité atomiquement. Les comptes
Admin protégés et les droits Keycloak ne sont pas modifiables par ce contrôle.

Trois constats corrigés : la désactivation d’un compte sans rôle n’émet plus de
valeur de rôle absente dans l’audit scalaire ; la réponse de cycle de vie renvoie
les vrais droit d’entrée et source du compte ; la contrainte SQL interdit aussi
un rattachement Partenaire lorsque le rôle est absent. Le succès du nouveau
contrôle d’accès utilise le toast partagé.

Vérification du 28 décembre, candidat sur la base `f936eb3b`, migration
`0061_application_access`, manifeste
`598916317bd516b63761731ecbe8b74fd2e452679c9002259cf741257806bd00` :

- Depuis `backend/`, `TEST_DATABASE_URL` vers PostgreSQL jetable uniquement :
  `.venv/bin/pytest -q tests/auth/test_application_access.py` : **6 réussis**
  (20,78 s), `/tmp/phase4-admission-final.log`. Connexion sans rôle, refus métier,
  retrait/restauration, session révoquée, conflit de version, audit, désactivation,
  protection Admin/Keycloak, conservation des comptes à la migration, refus de
  retour arrière destructif et contrainte de rattachement sont couverts.
  Les premiers essais du nouveau cas de contrainte ont révélé des fixtures
  incomplètes et un manifeste chargé avant sa mise à jour ; le groupe final
  complet ci-dessus remplace ces essais, sans modifier les contrôles applicatifs.
- Régression adjacente `tests/auth/test_auth.py tests/auth/test_access.py`, hors
  les deux échecs préexistants documentés en phase 3 : **22 réussis, 5 échecs,
  2 désélectionnés** (116,69 s), `/tmp/phase4-auth-regression.log`. Les cinq
  attentes de contrat devenues obsolètes (champs d’identité et nouveau chemin)
  ont été corrigées ; leur relance ciblée donne **5 réussis, 20 désélectionnés**
  (21,87 s), `/tmp/phase4-auth-contract-rerun.log`. Le groupe large n’a pas été
  relancé intégralement et n’est pas présenté comme vert.
- Frontend : groupe ciblé initial **54 réussis, 1 échec de fixture de dialogue,
  1 ignoré préexistant**. Après correction de la fixture et ajout du toast,
  `npm run test:unit -- src/pages/Access/access.test.jsx` : **20 réussis,
  1 ignoré préexistant** (12,66 s), `/tmp/phase4-access-ui-final.log`.
- `npm run build` : succès, artefact `index-D8NquoNy.js`,
  `/tmp/phase4-admission-build.log`. Avertissement de taille conservé.
  `MJL_PLAYWRIGHT_PORT=4187 npx playwright test e2e/auth/application-access.spec.js --reporter=line` :
  **2 réussis**, `/tmp/phase4-admission-browser.log`, sur cette construction.
  Le passage précédent avec `e2e/auth/mobile-navigation.spec.js` avait **3 réussis**.
  Écran d’attente et contrôle d’accès inspectés à 390 px.
- Ruff contrôle/format et Prettier sur les fichiers du lot : succès.
  ESLint : aucune erreur, un avertissement préexistant de nettoyage de référence
  dans `AccessProvider`. `mypy app` : **82 erreurs dans 20 fichiers** ; aucun
  diagnostic nouveau par rapport au lot précédent après normalisation des lignes
  (`/tmp/phase4-mypy3.log`). Ce contrôle global reste non validé.

Les deux revues indépendantes ont inspecté le code réel et les preuves de cette
étape sans modifier l’implémentation. Aucun blocage restant pour le droit d’entrée.
Le document dashboard indépendant reste exclu. Aucun déploiement ni raccordement
SSO effectué.

Rôles configurables, catalogue d’actions, exceptions individuelles,
éligibilité/notifications par permission, GS, Observateur et PTF avec rattachement
Partenaire restent à réaliser : cette étape
ne clôt pas la phase 4. La prochaine étape doit remplacer les contrôles par noms
de rôles jusque dans les affectations et notifications, sans réinterpréter les
preuves d’approbation historiques. Les pièces d’un brouillon de modification
nécessitent aussi une provenance explicite pour respecter les exclusions
GS/Observateur/PTF ; le
modèle actuel ne les distingue pas des pièces déjà publiques en interne.

#### Étape intermédiaire — affecter les trois rôles existants

Candidat de travail sur `da6e27c9`, le 28 décembre. Le contrôle « Modifier le rôle »
et le PATCH existants sont réactivés pour les comptes standard actifs et éligibles,
y compris un compte admis sans rôle. Les protections Admin, Keycloak, Partenaire,
auto-modification, compte non vérifié et affectations métier restent en place.
Le droit d’entrée est conservé ; la version protège les modifications concurrentes,
les sessions sont révoquées et l’audit enregistre aussi la première affectation
avec un ancien rôle absent. Le modal partagé exige un choix explicite, conserve
la saisie après erreur et annonce le succès par Sonner. Aucun nouveau rôle, droit
configurable, rattachement PTF ou connexion SSO n’est livré dans ce point d’étape.

Vérification ciblée, sans migration supplémentaire (tête `0061_application_access`
et manifeste inchangés) :

- Backend PostgreSQL jetable, depuis `backend/` :
  `.venv/bin/pytest -q tests/auth/test_lifecycle.py::test_role_change_and_deactivation_revoke_contexts tests/auth/test_lifecycle.py::test_each_role_exclusive_and_nonadmin_denied tests/webapi/account_administration/test_contract.py` :
  **10 réussis**, `/tmp/phase4-role-first.log`.
- Groupe admission/concurrence/contrat/planning : **21 réussis, 1 échec** dans
  `/tmp/phase4-role-guards.log`. La fixture de concurrence de revue partageait
  le cycle de vie applicatif et demandait une année sans PTA ; elle utilise
  désormais un client indépendant et une période couverte. Les règles métier
  n’ont pas été assouplies. Le groupe large n’a pas été relancé intégralement.
- `.venv/bin/pytest -q tests/planning/test_planning.py::test_v16_role_change_and_review_are_serial_in_both_orders tests/auth/test_lifecycle.py::test_late_otp_delivery_never_restores_authority` :
  **5 réussis**, `/tmp/phase4-role-race-final.log`.
- Les deux cas `test_admin_assigns_waiting_account_without_changing_admission`
  vérifient accès maintenu/retiré, session révoquée, historique détaillé et refus
  Keycloak : **2 réussis** dans `/tmp/phase4-role-fixes.log` (ce même passage
  contenait encore l’échec de fixture corrigé ci-dessus). L’assertion d’historique
  a d’abord échoué deux fois, puis a validé la correction du constat de revue.
- Frontend : `npm run test:unit -- src/pages/Access/access.test.jsx` :
  **22 réussis**, `/tmp/phase4-role-ui-verified.log`. `npm run build` : succès,
  `/tmp/phase4-role-build-verified.log`, avertissement de taille conservé.
  `MJL_PLAYWRIGHT_PORT=4187 npx playwright test e2e/auth/application-access.spec.js` :
  **3 réussis** sur cette construction, `/tmp/phase4-role-browser-verified.log`.
  Le modal et son erreur de champ ont été inspectés à 390 px. Cette relance
  remplace le passage navigateur initial dont le nouveau test cherchait un
  libellé de bouton erroné.
- `mypy app` : **82 erreurs dans 20 fichiers**, aucun diagnostic nouveau après
  comparaison normalisée avec `/tmp/phase4-mypy3.log` ; le contrôle global reste
  non validé. Aucune suite globale d’authentification n’est annoncée verte.

La suite de la phase reste le catalogue d’actions et les rôles configurables,
les exceptions et les consultations GS/Observateur/PTF, puis la préparation SSO.
Ce point d’étape ne clôt pas la phase 4. Les enseignements de fixtures sont déjà
consignés dans les leçons existantes ; aucune règle générale supplémentaire.

Les revues indépendantes spécification et standards ont réexaminé le candidat
final sans modifier le code : aucun blocage restant pour cette étape. Ruff
(contrôle et format des huit fichiers Python), ESLint des quatre fichiers
JavaScript/JSX, Prettier des guides modifiés et `git diff --check` réussissent.
Les références locales des guides modifiés sont résolues. Le document dashboard
indépendant est préservé et `.local/` reste ignoré. Aucun déploiement effectué.
