# Plan des changements après la réunion client

24 décembre 2026. **Phases 1 et 2 autorisées.** La phase 1 a été revue et corrigée.
La phase 2 a été complétée après les constats de revue ; vérification et revues
indépendantes terminées le 28 décembre, sans constat bloquant restant.
Les phases suivantes ne commencent pas dans ce lot. La documentation SSO a été
transférée et `.local/` est ignoré par Git.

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
projets ; seul l’accès des utilisateurs externes et ses actions sont désactivés.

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

## Phases proposées

L’ordre ci-dessous reste une proposition. Chaque phase s’arrête à son périmètre ;
la clôture d’une phase n’autorise pas automatiquement la suivante.

| Phase                                    | Résultat attendu                                                                                                                                                                                        | Vérifications ciblées avant clôture                                                                                                                                                                                            |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 0. Cadrage et documentation              | Décisions consignées, configuration SSO connue sur `main`, `.local/` ignoré, rôle du ministre de la Justice nommé **Garde des Sceaux (GS)**.                                                            | Différences, liens, lecture des nouveaux fichiers, distinction entre branches et preuves historiques, revue indépendante.                                                                                                      |
| 1. Navigation et mise en page            | Navigation mobile compacte, tables adaptées au contenu, en-têtes lisibles et badges arrondis. Proposition : menu latéral ouvrable sur mobile.                                                           | Pages peuplées/vides, libellés longs, téléphone/tablette/desktop, zoom et clavier ; débordement contenu sans masquer les actions utiles.                                                                                       |
| 2. Sélecteurs et contenu                 | Sélection Projet/PTA cohérente, dialogues financiers utiles à la décision, retrait des assemblages par `·` sans autre séparateur décoratif ; suppression des seuls sous-titres et répétitions inutiles. | Changement Projet/PTA, retour navigation, choix au-delà de la première page, erreurs/chargement ; demandes, examen, retour et consultation avec conservation des montants, pièces et motifs utiles.                            |
| 3. Pièces jointes                        | 30 MiB par fichier pour toutes les pièces jointes d’activité et de demandes financières, y compris reversement.                                                                                         | Limite exacte et dépassement, annonce/taille réelle, formats existants, refus d’accès, téléchargement et migration des contraintes sans altérer les pièces existantes.                                                         |
| 4. Retrait temporaire du portail externe | Rôle Partenaire, accès et actions associés cachés/désactivés.                                                                                                                                           | Refus des appels directs et routes externes, absence des contrôles de partage/invitation ; catalogues Partenaires/Projets internes utilisables.                                                                                |
| 5a. Accès à SIGRE                        | Un Admin autorise ou retire l’entrée d’un compte standard indépendamment de son rôle ; une personne autorisée sans rôle voit l’écran d’attente partagé et peut se déconnecter.                          | Parcours Admin puis connexion ; refus sans droit d’entrée même avec un rôle, attente sans données métier, retrait d’accès en session et maintien de l’accès des comptes existants autorisés.                                   |
| 5b. Rôles et actions                     | Les Admins créent/modifient les rôles métier personnalisables et les affectent aux comptes standard ; un rôle par personne. Catalogue dérivé des actions actuelles, protections Admin/GS conservées.    | Configuration puis action autorisée/refusée dans l’interface et par appel direct ; préservation des droits initiaux, affectations, étapes distinctes, absence d’auto-validation et preuves historiques sur PostgreSQL jetable. |
| 5c. Exceptions individuelles             | Les Admins règlent chaque action sur Selon le rôle / Autoriser / Refuser pour un compte standard. Aucun remplacement local des droits SSO ; catalogue préparé pour la DSI.                              | Héritage, refus prioritaire, retour à l’héritage et changement de rôle ; actualisation des sessions/caches, garde-fous Admin/GS et métier toujours appliqués.                                                                  |
| 6. Garde des Sceaux                      | Le ministre de la Justice consulte les périmètres acceptés, documents/exports, sans brouillons non soumis, mutation ou notification métier.                                                             | Consultation, téléchargements et exports, refus serveur des écritures, absence de brouillons dans listes/détails/historiques/exports et d’envoi métier ; comptes et historique d’administration visibles sans secrets.         |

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

Les tranches 5a, 5b et 5c sont successives ; la phase 6 dépend de leur achèvement.
Chacune comprend stockage, contrôles serveur et interface correspondant à son
résultat ; le backend seul ne termine pas une tranche. Les nouvelles
permissions doivent aussi gouverner les affectations, l’éligibilité des réviseurs
et les notifications correspondantes, sans changer les règles de destinataires
et de fréquence. Aucune ancienne preuve d’approbation ne doit être réinterprétée
à partir d’un rôle modifié aujourd’hui.

L’exclusion des brouillons pour GS couvre les créations et les modifications
non soumises, y compris leurs pièces jointes et leur contenu dans les historiques,
recherches et exports. La version approuvée reste consultable lorsqu’elle existe.

## Seule donnée SSO encore attendue

Les valeurs réelles des rôles Keycloak, dont le droit d’entrée, et leur
correspondance avec le catalogue SIGRE restent à renseigner. Le libellé
**Garde des Sceaux (GS)** est définitif ; il ne permet pas d’inventer la valeur
technique du rôle. Aucune autre question SSO n’est ouverte : le guide MJL et
la documentation de `preprod` gouvernent la préparation du raccordement différé.

Rédaction proposée pour l’écran partagé d’attente : « Accès en attente » puis
« Votre compte est activé. Un administrateur doit encore vous attribuer un rôle. »

## Avancement et revue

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
est prévu en phase 4. La normalisation de l’historique conserve les anciens textes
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
