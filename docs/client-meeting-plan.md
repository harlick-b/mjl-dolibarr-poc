# Plan des changements après la réunion client

24 décembre 2026. **S1–S5 réalisées et revues localement ; S6/SSO reste séparée sur preprod.**
La révision A–G du 28 décembre ci-dessous remplace les anciennes étapes restantes.
Elle a été revue avant S1, puis S2 a été autorisée séparément. La phase 1 a été revue et corrigée.
La phase 2 a été complétée après les constats de revue ; vérification et revues
indépendantes terminées le 28 décembre, sans constat bloquant restant.
La phase 3 est commitée dans `f936eb3b`. La phase 4 a ensuite été autorisée et
a commencé par le droit d’entrée indépendant. La documentation SSO a été
transférée et `.local/` est ignoré par Git. Mise à jour du 28 décembre :
Observateur et PTF rejoignent la phase 4 comme catégories configurables en lecture
seule. Le rattachement PTF et l'accès documentaire remplacent les exclusions
initiales correspondantes ; les preuves de livraison de phase 3 restent historiques.

## Passage au SSO unique — impact et plan, 30 décembre

**Décision utilisateur : le SSO devient le seul mode de connexion.** Ce chapitre
remplace la cible hybride pour les travaux à venir ; aucune implémentation,
activation, fusion ni modification de configuration n’est réalisée ici. Les
sections historiques décrivant des comptes standard restent des preuves de l’ancien
périmètre, pas une exception à cette décision. Le raccordement et le déploiement
restent dans la session `preprod` ; cette session prépare les adaptations des
écrans et de l’administration des permissions.

### Ce qui reste acquis

Keycloak/DSI gère toutes les identités, la connexion, l’admission `sigre`, le rôle
unique affecté et le cycle des comptes, y compris Admin et PTF. SIGRE conserve son
catalogue de rôles, leurs permissions, les exceptions individuelles, affectations
métier, lien Partenaire et audit. Les slices S1–S4 et l’essentiel de S5 restent
utiles ; il ne faut pas reconstruire les permissions dans Keycloak. Aucun
Authorization Services, import d’annuaire, portail PTF ou workflow de conversion
n’est ajouté. Les huit clés déjà confirmées restent valides.

Une définition de rôle créée dans SIGRE ne l’affecte pas à une personne : son
identifiant stable est transmis à la DSI pour création/affectation dans Keycloak.
Le premier Admin arrive avec `sigre` et `sigre_admin`, comme les autres identités
vérifiées, sans bootstrap local utilisable pour se connecter. Pas de secours par
mot de passe implicite. Les règles de refus, attente sans rôle, plafonds protégés,
exceptions et non-auto-validation restent inchangées.

### Changements nécessaires

Inventaire global d’impact : la répartition entre cette session et la session
d’authentification est définie plus bas ; toutes ces lignes ne sont pas du travail
à réaliser dans cette session.

| Surface | Effet pour l’utilisateur / changement proposé | Seams constatés |
| --- | --- | --- |
| Connexion | Une seule entrée vers la connexion du ministère. Retirer email/mot de passe SIGRE, OTP local, activation par invitation et récupération locale. Conserver retour après connexion, erreurs, refus, attente et déconnexion. Réutiliser le cadre auth partagé et les règles existantes ; appliquer les adaptations SSO-only directement, sans attendre de nouveaux visuels. | `frontend/src/pages/Auth/AuthView.jsx`, route loader, routes/Urls, coordinateur d’accès ; adaptateur Keycloak de `preprod` |
| Utilisateurs | Retirer « Inviter un utilisateur », invitations/renvois/révocations, modification locale du rôle, gestion locale de l’accès et désactivation locale. Conserver consultation, Permissions et association PTF quand autorisée ; masquer le menu lorsqu’il est vide. | `AccessView.jsx`, `AccountActions`, contrôleurs/projections account_administration |
| Liste et drawer | Supprimer entièrement le bloc filtre Authentification, la colonne Authentification du tableau Utilisateurs et la section Authentification du drawer (libellé et valeur). Ne pas les remplacer par un badge ou une phrase SSO : il n’existe plus de choix de source. Conserver recherche, filtre rôle et admission, rôle/partenaire et distinction état du compte/droit d’entrée. Ces états sont des informations vérifiées connues de SIGRE, pas une promesse d’annuaire temps réel. Garder la provenance dans le modèle et l’audit. | Filtres, serializers, `UserPermissions.jsx`, tableau vide et rempli |
| Profil personnel | Identité professionnelle consultable, non modifiable dans SIGRE. Retirer Enregistrer et l’édition des noms ; refuser le PATCH correspondant côté serveur. | `ProfileView.jsx`, `controllers/profile.py` ; `preprod` possède déjà un refus de modification pour les comptes non standard |
| Rôles et permissions | Garder création vide/copie, configuration, restauration et cycle autorisé des rôles, identifiant DSI et exceptions Selon le rôle/Autoriser/Refuser. Retirer l’action locale devenue inopérante `accounts.manage` du catalogue actif/affichage, sans supprimer ses preuves historiques ni la transformer en commande Keycloak. Garder `accounts.read`, `roles.manage`, `permissions.manage`, `accounts.link_partner`. | Catalogue `auth/permissions.py`, rôle/drawer Admin, stockage et projections de permissions |
| Serveur d’authentification | Rendre inopérantes les entrées standard et toute délivrance de session locale, pas seulement les formulaires. Invalider les anciennes sessions standard et challenges/proofs lors de la bascule ; laisser les sessions SSO vérifiées suivre leur contrat. | `webapi/authentication.py`, `controllers/authentication.py`, policy/context, tâche `bootstrap_admin.py` |
| Emails | Cesser les emails SIGRE d’invitation, OTP et récupération ; conserver tous les emails métier autorisés. Découpler le démarrage de connexion/session SSO des prérequis propres à l’OTP/récupération locale dans AuthService/policy ; conserver la configuration et le transport nécessaires aux emails métier. La politique MFA relève du fournisseur et sa vérification reste nécessaire. | Initialisation AuthService/policy, templates et envois partagés |
| Données et tests | Aucun utilisateur à convertir selon la décision existante. Préserver IDs métier, attribution et audit ; examiner les éventuelles lignes techniques/de test avant migration, sans purge implicite. Adapter les fixtures d’intégration et parcours E2E qui se connectent par mot de passe ; utiliser le fournisseur simulé en tests isolés, sans voie locale de secours livrée. | Modèles/migrations, tests auth et fixtures des autres modules |

### Conséquences concrètes et points d’attention

- Un utilisateur n’apparaît dans SIGRE qu’après sa première authentification SSO
  vérifiée : les exceptions et le lien PTF se configurent ensuite. Les comptes
  créés seulement dans Keycloak ne sont pas importés. Les listes, candidats aux
  affectations et compteurs de rôles portent sur les comptes connus localement.
  Sans lien Partenaire, PTF ne voit aucune donnée métier.
- Les retraits externes et changements de rôle dépendent du mécanisme de
  revalidation du SSO : vérifier la borne réelle avant de la promettre. Le changement
  autoritatif de rôle efface les exceptions ; le retrait d’admission seul les
  conserve. Les affectations métier ne bloquent jamais un retrait externe.
- Une panne Keycloak empêche une nouvelle connexion. Les sessions existantes
  suivent les durées et vérifications définies ; ni maintien illimité ni coupure
  immédiate systématique ne sont déduits du choix SSO unique. Les erreurs de
  renouvellement, le logout et le retour d’accès doivent être testés.
- Ne pas réutiliser le bootstrap local comme Admin de secours. Vérifier qu’un
  Admin SSO DSI peut effectivement administrer SIGRE avant la bascule. La récupération
  d’identité appartient à la DSI ; aucun nouvel écran d’administration Keycloak.
- Corriger le tri « comptes récents » : `query/account_administration.py` dérive
  actuellement la date de `bootstrap`/`invitation_create`, pas de la création SSO.
  Vérifier aussi compteurs, filtres et candidats pour les comptes provisionnés SSO.
- La branche courante porte `identity_source` ; `preprod` utilise aussi `auth_type`
  dans ses contrats. Réconcilier les contrats et migrations sur le candidat de
  livraison ; ne pas fusionner aveuglément ni renuméroter une migration déployée.
- Décision utilisateur : appliquer les adaptations SSO-only directement dans
  l’interface, sans mise à jour des visuels ni attente d’Online Work. Les références
  existantes restent utiles pour composition/espacement ; les retraits explicites
  ci-dessus les corrigent. Redistribuer l’espace des filtres et colonnes restants
  avec les composants/tokens existants, sans emplacement vide ni nouveau variant.
  Retirer aussi le critère caché `identity_source` des URL/requêtes de cette liste :
  un ancien lien ne doit pas conserver un filtre invisible. Garder la provenance
  serveur et l’audit ; ce retrait UI ne supprime pas une propriété de sécurité.

### Périmètre révisé de cette session — deux lots de correction S5

**Lots 1 et 2 implémentés et revus indépendamment. Lot 2 prêt et autorisé au commit.**
Cette session termine et corrige ce qu’elle a livré : Utilisateurs, Rôles, Permissions et liaison PTF.
Les références existantes et les retraits explicites suffisent ; aucun nouveau
visuel n’est requis. Les constats détaillés et leur couverture sont conservés dans
la [correction visuelle S5](#s5--correction-visuelle-utilisateurs-et-permissions-30-décembre).

1. **Utilisateurs et vocabulaire conservé.** Supprimer d’abord les contrôles retirés
   par la cible SSO-only : invitation/renvoi/révocation, changement local du rôle,
   accès/désactivation locale, bloc filtre et colonne Authentification. Retirer leur
   branchement UI devenu inutile et le filtre URL/requête `identity_source` ; garder
   la provenance serveur. Ne pas retoucher leurs modals, libellés ou styles pour les
   remettre ensuite à la corbeille. Réorganiser recherche/rôle/admission sans vide.
   Corriger les bandes de compteur/critères, l’en-tête Actions, l’emphase des noms,
   les colonnes communes aux états rempli/vide/sans résultat, les bordures et le
   texte redondant. Garder le compteur compact, une remise à zéro accessible et la
   distinction admission/état. Relire seulement les libellés de capacités conservées,
   notamment les deux exports d’historique. Retirer `accounts.manage` de la
   présentation active ; préserver sa clé/histoire jusqu’à la retraite serveur
   coordonnée avec la session d’authentification. Ne pas le renommer en commande DSI.
2. **Drawer, Rôles et vérification finale.** Supprimer la section Authentification
   avant d’ajuster sa composition. Corriger géométrie en retrait, titres de modules,
   sélection/contraste et emphase des exceptions, explications conditionnelles,
   footer de modification et feedback de sauvegarde. Admin protégé : consultation
   simple sans faux contrôles d’édition, avec restriction effective conservée si
   nécessaire ; distinguer cette présentation de celle d’un lecteur non éditeur.
   Garder les trois choix d’exception, les dépendances, erreurs/conflits et reprise
   après résultat incertain. Vérifier les libellés conservés dans Rôles et le header
   identifiant, sans refonte de ces pages. Préserver liaison PTF et sa confirmation
   séparée, menus utiles seulement, permissions et audit. Réutiliser les composants
   existants ; proposer tout nouveau variant matériel non déjà autorisé avant édition.

Le périmètre backend local se limite aux libellés/projections/tests des capacités
conservées et corrections nécessaires de ces écrans. Aucun changement de moteur
d’authentification, login, OTP, récupération, bootstrap, session, mail d’auth,
callback, configuration fournisseur, profil d’identité professionnelle ni migration
SSO dans cette session. Pas de nouveau fournisseur simulé : réutiliser les fixtures
existantes pour vérifier l’administration ; leur succès n’atteste pas le SSO.

### Avancement du lot 1 — 30 décembre

Candidat : diff de travail sur `feat/permission-foundation-s1`, base `b71a35fb`.
La liste Utilisateurs ne présente plus invitation, renvoi/révocation, changement
local de rôle/admission/désactivation ni filtre/colonne Authentification. Les
handlers/modals correspondants ont été retirés de cette page ; APIs, provenance,
audit et authentification restent inchangés. Les anciens liens `identity_source`
sont nettoyés sans filtrage invisible. Le filtre admission accepte aussi les
booléens issus du décodage URL et reste distinct de l’état du compte.

Compteur compact sous la table, remise à zéro dans les filtres, en-tête Actions
visible et noms en emphase ; mêmes colonnes dans les états rempli/vide/sans résultat.
Permissions/Consulter et liaison PTF autorisée restent accessibles. Les libellés du
catalogue conservé sont humanisés et les deux exports d’historique distingués ;
`accounts.manage` est seulement masqué dans les deux vues de permissions, sans
suppression de clé, grant, historique ou comportement serveur.

Références appliquées : `users-list.png`, `users-list-filtered.png` et
`users-list-possible-CTA.png` pour les régions conservées ; retraits explicites
prioritaires. Données du prototype illustratives, pas de données persistées.
Les captures de travail `/tmp/lot1-users-{desktop,filtered,empty,menu,mobile,reflow}.png`
proviennent de fixtures API jetables ; comparaison directe des captures avec les
références, desktop 1849×961, mobile 360×800 et reflow 924×480. Reflow signifie
viewport réduit, pas recette du zoom natif. Le drawer reste volontairement au lot 2.

Vérification ciblée :
- `cd frontend && npm run test:unit -- src/pages/Access/access.test.jsx src/pages/Access/user-permissions.test.jsx src/pages/Access/roles.test.jsx src/pages/Access/PartnerLinkModal.test.jsx` : **26/26**.
- `cd backend && .venv/bin/pytest tests/auth/permissions/test_evaluation.py tests/auth/permissions/test_split.py -q` : **6/6**, tests purs ; aucun changement de transaction/migration ne justifie un nouveau run PostgreSQL.
- `cd frontend && npm run build` : réussi ; ESLint ciblé et Prettier sur fichiers modifiés, `git diff --check`.
- `/tmp/lot1-browser.mjs` : liste/ancien lien/filtre/sans résultat/reset, ouverture PTF et retour du focus, containment mobile/reflow ; capacités obsolètes masquées dans les vues Admin. Aucun raccordement SSO réel testé.
- Revue indépendante `lot1_review` : aucun constat bloquant restant après correction
  de l’alignement Actions et reprise de la capture reflow en haut de page ; le
  réviseur a relancé directement Users/PTF/permissions individuelles (**23/23**)
  et inspecté diff/références/captures. Cette revue ne vaut pas acceptation utilisateur.

Revue complémentaire et corrections : le filtre Rôle résout désormais un rôle
sélectionné absent de la première page d’options, via l’API de détail existante.
Il affiche chargement/indisponibilité et reprise si nécessaire, sans bande de
critères ni doublon quand la page contenant ce rôle est chargée. Le statut obsolète
« planned, not implemented » a été corrigé. Leçon pour les contrôles conservés :
une suppression de résumé ne doit pas supprimer l’unique nom visible d’une valeur
sélectionnée provenant d’une liste paginée.

Vérification de ce correctif : régression observée avant correction, puis
`cd frontend && npm run test:unit -- src/pages/Access/access.test.jsx src/pages/Access/roles.test.jsx`
**21/21** ; ESLint et Prettier ciblés sur RoleOptions, access.test et le fichier de
libellés UserPermissions, `git diff --check` réussis. Reproduction Chromium avec
fixtures via `/tmp/lot1-role-fixed.mjs`, capture `/tmp/lot1-review-role-fixed.png`
inspectée : nom du rôle visible, filtre URL conservé. Les réviseurs initiaux
`lot1_standards_review2` et `lot1_spec_review2` ont contrôlé leurs constats corrigés ;
aucun blocage restant, relance indépendante Users **18/18**. La build et les suites
plus larges ci-dessus précèdent ce petit correctif ; elles n’ont pas été relancées.

Le lot 1 est commité dans `bf118e8e`. Le lot 2 est décrit ci-dessous.
Aucun travail sur les contrôles supprimés.
Le retrait des anciennes mutations côté serveur appartient à la session SSO.

### Avancement du lot 2 — 30 décembre

Candidat : lot UI suivant `bf118e8e`, revu et autorisé au commit. Drawer partagé conservé avec
composition locale en retrait 608 px / 24 px, largeur mobile disponible et actions
atteignables en faible hauteur. Section Authentification retirée. Modules et
exceptions mieux hiérarchisés, sélection bleue approuvée, explications limitées aux
choix explicites et blocages réels. Footer visible uniquement après modification,
progression dans le CTA. Admin protégé présenté en liste simple ; restriction
compte/admission conservée. Le lecteur GS reste distinct d’un Admin protégé.
Héritage, filtre personnalisé, prévisualisation, reprise après erreur et protection
contre une écriture incertaine sont conservés.

Régression PTF : la table transmettait son absence de retour à la ligne au modal.
Correction locale du retour à la ligne et de la largeur minimale du sélecteur ;
options longues lisibles, chevron et CTA contenus. Confirmation irréversible
séparée conservée. Aucune modification API, droit, composant partagé ou SSO.

Vérification du candidat : `npm run test:unit -- src/pages/Access/access.test.jsx
src/pages/Access/user-permissions.test.jsx src/pages/Access/roles.test.jsx
src/pages/Access/PartnerLinkModal.test.jsx` : **33/33**. ESLint ciblé et Prettier
réussis. Après la dernière correction de contenu long PTF :
`npm run test:unit -- src/pages/Access/PartnerLinkModal.test.jsx` **4/4**,
ESLint/Prettier ciblés, `npm run build` et `git diff --check` réussis.

Chromium local avec API simulée : `/tmp/lot2-browser.mjs`,
`/tmp/lot2-roles-browser.mjs`, `/tmp/lot2-native-zoom.mjs` et
`/tmp/lot2-long.mjs`. Comparaison directe des références drawer fermé/ouvert,
modifié, personnalisé replié, Admin ; contrôles du refus effectif Admin et du
catalogue réel. Mobile 360×800, dernier droit atteint à 924×480, focus clavier,
retour au déclencheur, sauvegarde et reprise après erreur vérifiés. Zoom natif
Chromium 200 % confirmé (`devicePixelRatio=2`, viewport 924×437). Rôles : libellés,
identifiant dans le header, création et restauration conservés. PTF : sélection,
confirmation séparée, annulation et nom long sans débordement horizontal vérifiés.
Captures `/tmp/lot2-*.png` inspectées ; fichiers temporaires non livrés.

Revue indépendante : `lot2_review` a levé les réserves de couverture sur les
prérequis refusés et le dernier droit atteignable ; `lot2_visual_review` a demandé
la correction PTF puis son contrôle avec contenu long. Les deux réviseurs ont
recontrôlé les corrections : aucun constat bloquant restant.
Ces preuves UI simulées ne valent ni recette connectée, ni acceptation utilisateur,
ni validation du SSO. Les leçons existantes couvrent le risque retrouvé : capturer
ne remplace pas comparer, et réutiliser un modal ne garantit pas sa composition.

### Frontière avec la session d’authentification séparée

Cette session transmet un delta précis : commandes locales retirées de l’UI,
absence de filtre/source d’authentification visible, capacités administratives
conservées, contrats consommés pour identité/rôle/admission et liaison PTF.
La session `preprod` possède les changements de connexion et profil, refus des
anciennes routes de login/invitation/récupération et des mutations locales de compte,
retrait des sessions/proofs/bootstrap standard, retraite effective de la capacité
locale obsolète, emails d’auth, revalidation/retrait/logout et recette de bascule.
Elle réconcilie aussi la provenance et les données du premier accès SSO ; le tri des
comptes et compteurs de cette UI doit être vérifié sur ce contrat intégré, sans
inventer ici une seconde projection de provisioning ou une nouvelle migration.

La correction UI peut être terminée et revue indépendamment, mais n’est pas une
bascule de sécurité. Le candidat livré doit réunir ses suppressions avec les refus
serveur de la session dédiée avant exposition comme application SSO-only. Aucun
raccordement, test fournisseur, déploiement ou fusion de branche n’est autorisé ici.

### Vérifications à prévoir et limites des preuves actuelles

Les contrôles de connexion, de retrait externe, de profil, de session et de
bascule ci-dessous relèvent de la session d’authentification et de la recette
intégrée. Cette session couvre les états UI conservés, les parcours de permissions/
PTF, leurs refus métier et les régressions de composants/libellés partagés.

- Toutes les anciennes entrées directes (login, OTP verify/resend, invitation
  inspect/accept, reset request/inspect/complete, commandes d’invitation/gestion
  locale et bootstrap) refusent de créer/activer un accès ; sessions standard déjà
  vérifiées et preuves anciennes ne contournent pas la bascule. Retrait SSO et
  cookies/CSRF restent couverts ; aucun jeton fournisseur exposé au frontend.
- Premier accès Admin, `sigre` absent, `sigre` seul, rôle inconnu/inactif/multiple,
  rôle personnalisé, GS/Observateur/PTF et refus d’écriture. Exceptions locales
  persistantes/révoquées selon le bon événement ; profil immuable ; PTF isolé.
- Connexion/retour, erreur fournisseur sans boucle, renouvellement/logout,
  navigation et cache après perte d’accès ; permissions métier/règles financières
  et emails métier non régressés. Contrats et migrations testés sur le même candidat.
- Comparaison UI par état avec les références existantes ajustées par les décisions
  explicites, focus/clavier et mobile ; absence du bloc filtre, de la colonne et
  de la section drawer Authentification, sans filtre URL invisible. Admin sans
  commandes obsolètes, empty states/compteurs corrects. Ne pas présenter
  des tests à API simulée comme preuve du raccordement réel.

Inspection en lecture seule : branche `feat/permission-foundation-s1`, candidat
applicatif `b71a35fb` ; `preprod` local `ba98cf8a` consulté par `git show`, sans
checkout, connexion réseau ni modification. Ce `preprod` contient encore les
routes locales login/OTP/reset en plus du SSO : sa présence ne prouve pas SSO-only.
Revue indépendante du plan : périmètre et séquence vérifiés, sans modification
par le réviseur ; précision du découplage mail intégrée. Cette revue ne remplace
pas les futurs essais de bascule.

Sa note SSO contient des responsabilités de permissions plus anciennes ; les
décisions métier actuelles ci-dessus priment. Aucun runtime ni essai VM/Keycloak
n’a été exécuté pour cette planification. L’inventaire de bascule et les tests du
candidat restent à réaliser, dans les lots autorisés ultérieurement.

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
| Accès et permissions    | `backend/app/auth/models.py`, contrats d’identité/invitation, `AuthService.principal`, contrôles métier, projections `allowed_actions`, `frontend/src/helpers/userRoles.js` et coordinateur d’accès. Le rôle fixe est aussi présent dans les contraintes et preuves historiques ; modifier seulement les boutons serait insuffisant. Le catalogue et les permissions sont communs dans SIGRE ; Keycloak reste maître de l’identité, de l’admission et du rôle affecté aux comptes SSO. |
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

Le raccordement SSO suit le socle modulaire dans le même cycle de livraison.
Le découpage suivant remplace l’ancien ordre interne ; il ne réautorise pas
l’implémentation. Les preuves historiques ci-après restent celles de leur candidat.

## Révision de phase 4 — stratégie approuvée du 28 décembre

### A. Réconciliation et état réel

Références : [règles métier](business-rules.md),
audit de départ local non versionné (`SIGRE_ROLES_PERMISSIONS_KEYCLOAK_AUDIT.md`),
[configuration SSO](sso-keycloak.md), [sécurité](security.md),
[engineering](engineering.md) et [design](design.md).
L’audit reste une photographie antérieure : ses recommandations ne remplacent
pas les décisions réconciliées ici. Base examinée : `a894f65e` sur `main`.

- Préserver phases 0–2 (`d1fa4efd`), pièces 30 MiB et blocage externe de phase 3
  (`f936eb3b`), admission indépendante (`da6e27c9`), affectation protégée des trois
  rôles standard (`cfb1977c`). Aucun catalogue configurable, exception, consultation
  GS/Observateur/PTF ou SSO opérationnel n’est livré par ces checkpoints.
- Décision remplacée : Keycloak ne gère plus les permissions détaillées SSO.
  SIGRE possède un catalogue commun et les exceptions des deux sources.
  Authorization Services et des claims de permissions ne sont pas requis.
- Décisions précisées : aucun utilisateur existant à convertir ; pas de conversion
  standard vers SSO ni de liaison automatique par email. Les profils opérationnels
  Agent, Superviseur et Validateur peuvent recevoir toute action métier existante,
  sous les protections du dossier ; aucune action administrative.
- L’audit F06 doit être relu avec cette nouvelle autorité ; les choix de profils
  et de cycle des exceptions F07 sont arrêtés ci-dessous. F02/F03/F04/F08
  restent des travaux d’adaptateur, migrations, visibilité et parcours SSO.
  F05 reçoit une règle explicite de suspension des emails métier sans admission ;
  F10 est corrigé dans le statut projet (affectation déjà commitée).
  F09 (destinataires de rappels) reste distinct : appliquer ici l’admission et
  les permissions, sans redéfinir la cadence ou la politique de rappel.
- Ni l’audit ni les tests historiques ne constituent acceptation, preuve de SSO
  réel ou disponibilité des fonctions à venir. Aucun déploiement ni fusion
  aveugle de `preprod` n’est autorisé.

### B. Modèle fonctionnel

| Responsabilité | Compte standard | Compte SSO |
| --- | --- | --- |
| Identité, authentification, admission, rôle affecté, cycle du compte | SIGRE | Keycloak / DSI |
| Définition du rôle, permissions, exceptions individuelles | SIGRE | SIGRE, même catalogue |
| Portée des dossiers, affectations, étapes métier, lien PTF | SIGRE | SIGRE |

Tous les Admins actuels administrent les rôles éligibles et les exceptions.
Ils ne remplacent pas localement l’identité, l’admission, le rôle affecté ou le
cycle professionnel d’un compte SSO. Aucun droit ne compense une admission
absente, un rôle absent/inactif ou un compte désactivé.

**Vocabulaire et cycle.** Un rôle est un ensemble configurable de permissions ;
son profil de référence fixe les limites métier, pas une copie permanente de ses
droits initiaux. Une personne détient au plus un rôle. Les sept catégories natives
sont Admin, Agent, Superviseur, Validateur, GS, Observateur et PTF.
Créer un rôle personnalisé à partir de zéro ou d’un modèle éligible : nom,
description, identifiant technique unique stable, profil immuable, permissions,
état actif. La copie est indépendante ; aucun héritage en cascade. Identifiant
et profil sont immuables. Admin n’est ni modèle ni profil de création.

Les rôles natifs ne sont ni supprimables ni désactivables. Hors Admin, ils sont
configurables et restaurables à leur baseline approuvée, avec confirmation,
impact et audit ; les exceptions compatibles restent conservées. Admin reste
consultable et immuable, sans exception individuelle. Un rôle personnalisé ne
se supprime pas : désactivation seulement sans affectation connue, puis
réactivation possible. Compter aussi les invitations en attente ; recontrôler
rôle actif et droits à l’acceptation, sans matrice de permissions dans l’invitation.

| Profil de référence | Compatibilité maximale, distincte des droits par défaut |
| --- | --- |
| Agent / Superviseur / Validateur | Toutes les actions métier existantes ; aucune administration des comptes/rôles. Affectation, auteur, étapes et séparation des décisions obligatoires. |
| Admin | Administration existante, invitations et audit autorisés ; immuable, aucune mutation/approbation métier. |
| GS | Lecture des dossiers soumis, documents et historique métier ; comptes et historique administratif autorisés ; téléchargement/export. Aucune écriture, brouillon non soumis ou notification/email métier. |
| Observateur | Lecture métier soumise, documents/historique, téléchargements/exports ; aucun compte/historique administratif, brouillon non soumis, écriture ou notification/email métier. |
| PTF | Lecture approuvée et projections assainies de son seul Partenaire ; finance définitive après clôture ; documents courants autorisés sans partage explicite. Aucun dossier sans lien, brouillon, contenu interne, retrait ou écriture. |

Les profils protégés hors Admin peuvent servir de modèles, sans élargir leur
plafond. Le profil ne réintroduit pas les droits fixes actuels comme limites
pour les trois profils opérationnels.

**Catalogue proposé pour implémentation.** Les identifiants ci-dessous sont des
choix techniques nouveaux, pas des permissions déjà persistées. Les libellés et
restrictions sont dérivés des actions existantes ; S1 vérifie leur couverture
route par route sans déplacer les décisions de produit. Chaque identifiant est
un réglage indépendant, même lorsque plusieurs figurent sur une ligne.

Légende des defaults : A = Agent, S = Superviseur, V = Validateur, ADM = Admin,
G = GS, O = Observateur, P = PTF. G/O/P sont les defaults **cibles** des nouveaux
lecteurs, pas des droits historiques livrés. Pour un rôle créé vide, aucune action
n’est accordée ; une copie reprend les grants du modèle à cet instant.
Compatibilité : M = les trois profils opérationnels ; L = M+G+O+P sous leurs
portées ; I = ADM seul (immuable). Toute action de mutation métier est compatible
M, sans devenir administrative. Les colonnes « contraintes » sont obligatoires,
pas des options de configuration. Pas de permission inconnue autorisée.

| Groupe / identifiant proposé | Libellé et portée de l’action | Defaults | Compatible | Dépendance / restriction principale |
| --- | --- | --- | --- | --- |
| Consultation `business.read` | Consulter Partenaires, Projets, PTA et activités | A,S,V,G,O,P | L | Portée de profil ; brouillon initial limité au créateur/affectés, aucun brouillon non soumis pour G/O/P. |
| Partenaires `partner.manage` | Créer/modifier les organismes partenaires | V | M | `business.read` ; aucune désactivation nouvelle. |
| Projets `project.manage` | Créer/modifier un Projet | V | M | `business.read` ; Partenaire immuable, un Projet actif. |
| Projets `project.close` | Clore un Projet | V | M | `business.read` ; aucun dossier inachevé, jamais réouvrir. |
| PTA `pta.manage` | Créer/modifier un PTA | S,V | M | `business.read` ; Projet/année fixes. |
| Programmation `category.create` | Créer une catégorie de tâche | A,V | M | `business.read` ; pas une contribution à l’activité. |
| Programmation `activity.create` | Créer une activité ou fiche initiale | A,S,V | M | `business.read` ; PTA existant ; fiche seule sans contribution au contenu. |
| Affectations `activity.assign` | Gérer les responsables de l’activité | S,V | M | `business.read` ; responsables éligibles à l’action et au périmètre, conserver au moins un responsable. |
| Programmation `planning.edit` | Saisir/corriger le plan et gérer tâches/sous-tâches | A | M | `business.read` ; affectation, état éditable, contribution tracée ; retrait d’items non commencés selon révision, jamais suppression globale d’activité. |
| Programmation `planning.submit` | Soumettre le plan | A | M | `business.read` ; affectation, complétude et équilibre ; soumission rend contributeur. |
| Programmation `planning.amend` | Proposer/modifier une révision approuvée | A | M | `planning.edit` ; préserver baseline, raison et gel financier. |
| Programmation `planning.transfer` | Demander le transfert vers un PTA ultérieur | A | M | `business.read` ; affectation, même Projet, dates et PTA existants. |
| Programmation `planning.withdraw` | Demander le retrait d’une activité | A | M | `business.read` ; affectation, ni exécution ni traitement financier. |
| Programmation `planning.cancel_request` | Annuler une demande de modification/transfert/retrait | A | M | `business.read` ; affectation, demande annulable et motif, preuves conservées. |
| Prévalidation `planning.prevalidate` | Prévalider la programmation et ses demandes | S | M | `business.read` ; étape et non-contribution, exception de fiche initiale. |
| Prévalidation `planning.return_first` | Retourner la programmation au premier examen | S | M | `business.read` ; mêmes restrictions d’éligibilité que le premier examen. |
| Validation `planning.approve` | Valider définitivement la programmation et ses demandes | V | M | `business.read` ; réviseur distinct du prévalidateur et non-contributeur. |
| Validation `planning.return_final` | Retourner la programmation à l’examen final | V | M | `business.read` ; mêmes restrictions d’éligibilité que l’examen final. |
| Réalisation `execution.progress` | Enregistrer l’avancement physique | A | M | `business.read` ; affectation, version approuvée et date de début atteinte. |
| Dépenses `expense.record` | Enregistrer/corriger les dépenses non figées | A | M | `business.read` ; affectation, exact XOF, motif de correction et gel respecté. |
| Dépenses `expense.correction_propose` | Préparer/soumettre une correction financière examinée | A | M | `business.read` ; affectation, avant virement effectif, plafonds et auteurs figés. |
| Financement `funding.request` | Demander un financement complémentaire | A | M | `business.read` ; affectation, incrément positif lié à révision approuvée. |
| Décaissements `disbursement.request` | Demander un décaissement | A | M | `business.read` ; affectation, dépenses finales et solde disponibles. |
| Virements `transfer.request` | Demander un virement | A | M | `business.read` ; affectation, décaissement approuvé disponible. |
| Virements `transfer.declare` | Déclarer le virement externe | A | M | `business.read` ; affectation, montant approuvé exact ; aucun paiement bancaire exécuté. |
| Virements `transfer.correct_declaration` | Corriger date/note de virement | A | M | `business.read` ; affectation, motif, avant Reversement/clôture. |
| Reversements `repayment.request` | Demander le Reversement calculé | A | M | `business.read` ; responsabilité actuelle ou à la clôture, montant serveur. |
| Reversements `repayment.declare` | Déclarer le Reversement externe | A | M | `business.read` ; approbation, responsable actuel/de clôture ; après clôture permis. |
| Reversements `repayment.correct_declaration` | Corriger date/note de Reversement | A | M | `business.read` ; motif, responsabilité conservée après clôture. |
| Finance `zero_spending.declare` | Soumettre une déclaration de dépense nulle | A | M | `business.read` ; affectation, tâches terminées et zéro explicite. |
| Finance `finance.cancel_request` | Annuler une demande financière annulable | A | M | `business.read` ; affectation ou exception Reversement, motif, état autorisé. |
| Finance `{funding,disbursement,transfer,repayment,zero_spending,expense_correction}.prevalidate` | Prévalider le type de demande financière indiqué | S | M | `business.read` ; règles du type, auteurs financiers exclus, premier examen. |
| Finance `{funding,disbursement,transfer,repayment,zero_spending,expense_correction}.return_first` | Retourner ce type de demande au premier examen | S | M | `business.read` ; mêmes exclusions et étape que sa prévalidation. |
| Finance `{funding,disbursement,transfer,repayment,zero_spending,expense_correction}.approve` | Approuver définitivement ce type de demande | V | M | `business.read` ; auteurs exclus, distinct du premier réviseur. |
| Finance `{funding,disbursement,transfer,repayment,zero_spending,expense_correction}.return_final` | Retourner ce type de demande à l’examen final | V | M | `business.read` ; mêmes exclusions et étape que son approbation finale. |
| Clôture `activity.close` | Clore l’activité | A | M | `business.read` ; affectation et contrôles financiers ; Reversement non bloquant. |
| Documents `document.read` | Consulter/télécharger les pièces autorisées | A,S,V,G,O,P | L | `business.read` ; provenance, état parent, retrait et Partenaire. |
| Documents `document.upload` | Ajouter une pièce ou correction documentaire | A,S,V | M | `business.read` ; affectation pour travail d’exécution, état ; exception Reversement post-clôture. |
| Documents `document.withdraw_own` | Retirer sa propre pièce | A,V | M | `document.read` ; motif, état et auteur ; pas de restauration. |
| Documents `document.withdraw_any` | Retirer une pièce autorisée de tout auteur | V | M | `document.read` ; motif, retrait après clôture selon règle de preuve. |
| Historique `history.activity_read` | Consulter l’historique métier interne du dossier | A,S,V,G,O | M,G,O | `business.read` ; projection filtrée par version/périmètre. PTF exclu de cet historique interne. |
| Historique `history.business_global` | Consulter/exporter les événements métier de l’audit global autorisé | ADM,V,G,O | ADM,M,G,O | Pour M/G/O : `business.read` et portée correspondante ; V garde sa projection restreinte. ADM conserve son audit global immuable sans dépendance à `business.read` ni accès aux pages métier. |
| Exports `business.export` | Exporter PTA/Fiche/rapports autorisés | A,S,V,G,O,P | L | `business.read` ; même périmètre et données admissibles que la lecture. |
| Tableau de bord `dashboard.read` | Consulter les synthèses autorisées | A,S,V,G,O,P | L | `business.read` ; filtrer avant agrégation, pas de nouveaux indicateurs. |
| Comptes `accounts.read` | Consulter les comptes sans secrets | ADM,G | ADM,G | Admission et plafond ; G ne modifie rien. |
| Comptes `accounts.manage` | Inviter/gérer les comptes standard et leur admission/rôle | ADM | I | `accounts.read` ; cible protégée, auto-modification, version et affectations. |
| Permissions `roles.manage` | Créer/configurer/restaurer/désactiver les rôles éligibles | ADM | I | `accounts.read` ; Admin immuable, native/custom et impact. |
| Permissions `permissions.manage` | Gérer les exceptions standard/SSO | ADM | I | `accounts.read` ; aucun Admin cible, plafond et dépendances. |
| Partenaire PTF `accounts.link_partner` | Rattacher le compte PTF à son organisme | ADM | I | `accounts.read` ; profil PTF, audit, zéro données sans lien. |
| Historique `history.administration_read` | Consulter/exporter l’historique administratif autorisé | ADM,G | ADM,G | Aucun secret, projection autorisée ; pas d’édition. |

La notation `{a,b}.action` développe des identifiants séparés (`a.action`,
`b.action`), jamais une syntaxe de politique évaluée en production. Les defaults
financiers restent S au premier examen et V au second, pour chaque type.
Le retrait de tâches/sous-tâches reste une édition du plan : confirmation,
interdiction pour un item commencé, preuves conservées ; un item déjà soumis ne
se supprime pas par simple retrait de brouillon hors révision contrôlée. S1
vérifie cette distinction entre la règle métier et `activity_edit.py`, dont le
contrôle explicite porte sur le démarrage ; ne pas inventer une suppression
d’activité pour compléter le catalogue.
Les actions de retour sont distinctes des approbations : retirer une approbation
ne doit pas implicitement ajouter ou supprimer un retour configuré séparément.

**Interprétations techniques proposées.** La navigation, recherche et filtres
dérivent de `business.read` et de la portée ; l’aperçu dérive de `document.read`.
La chronologie PTF assainie (faits approuvés et finance définitive après clôture)
dérive de sa consultation autorisée ; elle ne donne jamais accès à l’Historique
interne. L’audit global Admin conserve événements métier et administratifs, sans
ouvrir les pages métier ni accorder de mutation.
« À votre attention » et les notifications dérivent des actions de décision/
affectation actuelles ; aucun nouveau réglage indépendant de notifications.
Pas de grant de partage documentaire, réouverture, modification d’un montant
approuvé ni administration locale d’identité SSO. La forme fiche/plan lors de la
création dépend des actions `planning.edit`/`activity.assign` disponibles et des
règles d’affectation, sans redonner un droit par nom de rôle. Conserver le parcours
historique de chacun des trois rôles et tester les nouvelles combinaisons.

**Traçabilité et vérifications du catalogue.** Les groupes consultation/catalogue
se rattachent aux routes/query Partenaires, Projets, PTA et catégories ;
programmation/affectations aux contrôleurs `activity_creation`, `activity_review`
et aux règles `planning/core/service.py` ; réalisation/finance aux contrôleurs
correspondants et `planning/finance/reviewer_eligibility.py` ; pièces à
`controllers/activity_documents.py` et `partner_portal/visibility.py` ; comptes
à `controllers/account_administration.py` ; historique/export aux modules audit
et rapports. Le tableau D complète cette carte sans prescrire de nouvelles couches.
Pour chaque identifiant : grant puis refus explicite via API directe et UI,
héritage après suppression d’exception, plafond incompatible, prérequis absent,
dossier hors portée et état/auteur interdit. Ajouter les scénarios propres à sa
ligne (ex. post-clôture Reversement, approbations distinctes, retrait documentaire).
Cette matrice devient la baseline versionnée ; son adoption ne dispense pas de
signaler une divergence concrète entre code et règle pendant S1.

Rapprocher la baseline des règles et du code ; documenter toute divergence avant
implémentation, sans considérer le code comme acceptation. Restaurer cette
baseline versionnée, pas un ancien historique arbitraire de configuration.
Les dépendances doivent être identiques pour rôle, exception, restauration et
évaluation. Recommandation technique : refuser une configuration incohérente et
expliquer la dépendance ; ne jamais ajouter silencieusement un droit sensible.
Un refus individuel d’un prérequis rend aussi l’action dépendante indisponible.

**Exceptions.** Les valeurs sont exactement « Selon le rôle », « Autoriser »,
« Refuser ». Conserver les choix explicites même redondants aujourd’hui.
« Selon le rôle » supprime l’exception. Un refus l’emporte ; une autorisation
accorde l’action seulement sous plafond, dépendances et restrictions métier.
Sans exception, utiliser le rôle. Afficher réglage du rôle, choix individuel,
résultat général, origine et limites : ce résultat n’autorise pas tout dossier.

Modifier les droits d’un même rôle recalcule les droits, sans effacer les
exceptions compatibles. Une véritable réaffectation ou suppression autoritative
du rôle efface **toutes** les exceptions et l’audite, pour les deux sources ;
réattribuer l’ancien rôle ne les restaure pas. Un simple retrait d’admission
conserve les exceptions. Une panne, un claim incomplet/malformé ou un échec
d’authentification n’est pas une suppression autoritative du rôle.

### C. Stratégie technique proposée

Les invariants précèdent le schéma : un seul rôle courant, des identifiants
uniques durables, un catalogue d’actions contrôlé par le code, un choix explicite
par personne/action, audit atomique, aucune réécriture des preuves historiques.

- Étendre les seams existants de `backend/app/auth/models.py` et de
  `controllers/account_administration.py` : définitions de rôles persistées,
  permissions du rôle et exceptions utilisateur ; référence de profil et
  correspondance Keycloak uniques. Conserver les identifiants historiques ;
  ne pas remplacer les rôles figés dans les preuves par une jointure au rôle actuel.
  Les noms exacts de tables/routes restent une décision du lot technique, pas
  une exigence de produit. Pas de moteur de politiques générique.
- Migrer le rôle nullable et les contraintes fixes, le lien PTF actuellement
  obligatoire pour PARTENAIRE et le futur mot de passe facultatif pour SSO.
  Un PTF non lié doit pouvoir exister sans accès métier. Préserver comptes,
  invitations, affectations, documents, historique et partages existants.
  Aucune exception individuelle existante à reprendre ; aucune suppression de
  données sous prétexte que l’application n’est pas en production.
- Vérifier migration neuve et depuis le prédécesseur sur PostgreSQL jetable,
  contraintes et transactions, liées au même candidat final. `main` a
  `0061_application_access` ; `preprod` a une filiation différente et ses propres
  `auth_type`/migrations SSO : réconcilier, ne pas copier leurs numéros aveuglément.
- Un résolveur commun calcule admission, rôle actif, plafond, rôle/exception et
  dépendances ; les services métier gardent portée, état et auteur. Les lectures
  filtrent avant comptage/pagination ; `allowed_actions` utilise les mêmes règles.
  Route/contrat valide, cas d’usage possède transaction et audit, helper ne commit pas.
- Étendre l’API d’accès existante pour catalogue, rôles, impact/restauration,
  exceptions et lien PTF, avec contrôles Admin/GS, concurrence/version, erreurs
  explicites et contrats OpenAPI. Refuser côté serveur les changements locaux de
  propriétés SSO ; permettre leurs exceptions locales. Réutiliser listes curseur
  60/max100, RestClient/useAPI, cookie/CSRF et conventions des guides.
- Résoudre les permissions courantes à chaque requête protégée ; séparer leur
  révision de la preuve d’authentification/session. Un changement local s’applique
  aux requêtes suivantes sans déconnexion manuelle. Invalider les données Query
  protégées lors d’un refus/changement de portée ; ne pas faire confiance au cache
  de boutons. Revérifier une mutation sous transaction et les envois au dernier
  contrôle. Aucun délai de révocation externe immédiat n’est promis.
- Aucun flux de conversion de compte standard vers SSO. Identité professionnelle
  liée à issuer+subject vérifiés ; conflit d’email refusé sans liaison automatique.
  Provisionner/réconcilier la représentation locale après authentification vérifiée.
  Les exceptions SSO deviennent administrables après ce premier accès local ;
  pas d’import d’annuaire, utilisateur fictif ou synchronisation globale.
- Reprendre sélectivement `preprod` : le résolveur fournisseur n’est pas raccordé
  à la factory ; ses preuves ne valent pas connexion réelle. Respecter les huit
  clés de la note SSO. Sans `sigre`, page dédiée de refus ; `sigre` seul, attente
  partagée et logout ; un rôle reconnu actif, droits locaux ; plusieurs rôles
  conflictuels, rôle SIGRE inconnu/inactif : refus. Ignorer les rôles d’autres
  applications ; distinguer absence vérifiée et réponse technique invalide.
- Rôle personnalisé SSO : créer dans SIGRE, transmettre son identifiant stable
  `sigre_*` à la DSI, qui crée/attribue le rôle Keycloak correspondant. Résoudre
  dynamiquement par catalogue, sans déploiement ni auto-création. Réserver `sigre`
  et les huit correspondances, contrôler unicité et namespace. Une désactivation
  bloque les affectations connues ; les affectations Keycloak non observables
  nécessitent confirmation DSI de retrait. Garder l’identifiant inactif et refuser
  sa réception ultérieure, sans prétendre connaître tout l’annuaire.
- Auditer création/modification/restauration/activation de rôle, affectation ou
  retrait, exceptions et effacement, admission, lien PTF et changements SSO
  détectés : acteur/source, cible, avant/après, même transaction. Ne pas inventer
  l’identité de l’opérateur DSI. Réutiliser l’historique administratif existant.

### D. Impacts applicatifs et invariants à conserver

| Seam existant | Changement / régression à vérifier |
| --- | --- |
| `controllers/authentication.py`, modèles/serializers d’authentification, `controllers/account_administration.py` | Rôle dynamique, admission distincte, attente/refus, protections locales de cible et de soi, identité SSO et fraîcheur. |
| `planning/core/service.py`, création et examen d’activité | Remplacer les listes de rôles par actions sans contourner affectation/portée ; création de fiche seule reste compatible avec l’examen. |
| `planning/finance/reviewer_eligibility.py`, contrôleurs financiers | Auteurs figés, étapes distinctes, exact XOF, approbations immuables et concurrence. |
| Pièces d’activité, `partner_portal/visibility.py`, Fiche et exports | Provenance/version documentaire ; plafonds GS/Observateur et Partenaire PTF ; pas seulement suppression du filtre de partage. |
| Audit, recherches/listes, compteurs, pagination, tableaux de bord | Même portée avant agrégation/export ; pas de fuite par historique ou identifiant deviné. |
| Notifications d’examen, corrections, tâches et emails | Admission, action, affectation et éligibilité actuelles lors de sélection, préparation et juste avant envoi, y compris jobs. |
| `frontend/src/helpers/userRoles.js`, contexte d’accès, routes, vues métier et Access | Consommer droits effectifs et actions du dossier ; cacher mutations interdites, conserver navigation/recherche/filtres/downloads ; vider les caches interdits. |

Les affectations et notifications deviennent fondées sur les actions effectives,
sans attribuer automatiquement des responsabilités. Une permission ne suffit
jamais à s’auto-valider. Préserver l’exception de création initiale de fiche par
Superviseur/Validateur : seule cette création ne les exclut pas de l’examen de
planification ; contribuer au contenu/soumettre les exclut ensuite, même après
changement de rôle. Les exclusions financières restent inchangées.

Préserver Reversement : les droits spécifiques de l’Agent affecté à la clôture
survivent à la fin de son affectation ; un Reversement requis ne bloque pas la
clôture ; déclaration/pièces restent possibles après clôture Activité/Projet.
La permission ne remplace ni cette qualité historique ni les conditions du dossier.

Les changements locaux de rôle gardent les protections d’affectation en cours.
Une modification autoritative Keycloak ne peut être bloquée par ces affectations :
retirer les droits, conserver les preuves et rendre le travail restant récupérable
par le mécanisme existant de réaffectation. Pas de nouveau moteur de workflow.

Les documents actuels ne portent pas tous une provenance de révision suffisante.
Avant d’ouvrir les lectures protégées, définir un lien explicite aux versions/
états soumis ou approuvés ; masquer les pièces d’amendements non soumis et les
pièces retirées. Une pièce ancienne non classifiable ne reçoit pas une fausse
provenance : préserver le fichier et refuser sa nouvelle exposition jusqu’à
classification fiable. Vérifier aussi historiques et exports. Aucun partage
explicite requis pour les pièces PTF admissibles ; partager/retirer le partage
reste caché/désactivé et son histoire est conservée.

Le plan dashboard local non versionné (`dashboard-implementation-plan.md`) reste
un travail distinct :
intégrer les portées sans réimplémenter ses écrans. Préserver « À votre attention »
uniquement dans Suivi des PTA, finance par dates effectives sur plusieurs PTA,
aucun nouvel indicateur/statut. GS/Observateur n’ont pas de notifications métier.
Le retrait d’admission arrête notifications/emails métier ; les mails nécessaires
à l’authentification suivent leur propre parcours.

### E. Besoins des interfaces et validation visuelle ultérieure

Les captures fournies le 30 décembre définissent les références de composition
Utilisateurs/Rôles/Permissions ; voir la préparation visuelle S5 pour leur mapping
et les états manquants. Aucun prototype HTML supplémentaire n’est requis par cette
préparation. Réutiliser tokens, composants partagés et règles de design.

- **Utilisateurs** : source d’identité, admission, rôle/source d’affectation,
  permissions effectives et exceptions, Partenaire. Standard administrable selon
  protections ; propriétés SSO externes consultables, exceptions locales éditables.
  PTF lié/non lié via BusinessModal existant ; Admin protégé ; GS consultation.
- **Rôles et permissions** : natifs/personnalisés, actifs/inactifs, création vide
  ou copie, profil et plafond, permissions/dépendances, utilisateurs affectés,
  restauration native, désactivation/réactivation, identifiant pour la DSI.
  Admin consultable sans modification ; ne pas encombrer de contrôles désactivés.
- **Permissions individuelles** : réglage du rôle, les trois choix français,
  résultat/origine/limites, choix explicite redondant et retour à l’héritage.
- **Impact avant confirmation** : nombre d’utilisateurs affectés, droits ajoutés/
  retirés, conséquences simples ; réaffectation annonce l’effacement des exceptions.
  Restaurer un rôle conserve les exceptions ; distinguer ce résultat du défaut.
- **États à valider** : chargement/vide/erreur/conflit, attente sans rôle, refus
  d’admission, rôle inactif, SSO absent localement, PTF sans lien, dépendance refusée,
  Admin immuable, GS en lecture, mobile/zoom/clavier et libellés longs.
- Réutiliser l’historique existant pour rôle/exception/admission/lien, sans module
  d’audit supplémentaire. Aucun nouveau portail, partage ou action métier PTF.

### F. Feuille de route et vérification

**Six slices de réalisation dans la phase 4**, sans nouvelle phase produit.
Elles remplacent les cinq lots précédents. L’ordre corrige deux problèmes :
l’administration des permissions arrivait avant leur application partout, et
un seul lot regroupait presque tous les parcours métier et lecteurs protégés.
Les tests, documents et revues appartiennent à chaque slice ; ils ne sont pas
repoussés dans une dernière slice de « finition ».

| Slice | Résultat vérifiable | Dépendances | Disponibilité à la sortie |
| --- | --- | --- | --- |
| S1. Socle utilisé sur un parcours réel | Catalogue/baseline, stockage minimal et calcul des droits branchés sur une lecture existante, du serveur à l’interface. | Règles B–D ; aucune nouvelle maquette requise. | Rôles natifs actuels seulement ; aucune édition de droits. |
| S2. Programmation et décisions | Catalogue métier, PTA, planification, affectations, examens et notifications associés utilisent les actions et conditions du dossier. | S1. | Parcours historiques préservés ; combinaisons personnalisées vérifiées sur données jetables. |
| S3. Réalisation et finance | Exécution, dépenses, demandes, décisions financières, clôture et Reversement appliquent les mêmes droits. | S2, notamment affectations/auteurs et révisions. | Chaîne métier complète vérifiée, sans encore ouvrir la configuration. |
| S4. Consultation protégée et documents | GS/Observateur/PTF ont des projections cohérentes sur tous les canaux ; provenance documentaire et lien PTF vérifiés. | S3 ; visuels du modal PTF avant sa réalisation. | Parcours de lecture testables sur fixtures ; affectation/connexion publique des nouveaux profils encore fermée. |
| S5. Administration utilisable | Rôles, exceptions et lecteurs protégés deviennent administrables de bout en bout une fois leur enforcement complet. | S1–S4 revus ; visuels Utilisateurs/Rôles/Exceptions validés. | Fonction complète pour comptes standard ; contrat SSO prêt, aucune prétention de connexion professionnelle. |
| S6. SSO et recette intégrée | Keycloak raccordé au même catalogue ; scénarios locaux puis DSI, preuves et documentation consolidées. | S5 ; configuration et comptes DSI pour les essais réels. | Clôture locale distinguée de la recette externe ; livraison complète seulement lorsque ses critères sont satisfaits. |

**Frontière de mise à disposition.** S1–S4 sont des incréments techniques
vérifiables, pas des livraisons autonomes de permissions configurables. Les API
d’écriture de rôles/grants/exceptions, invitations/affectations de rôles
personnalisés et nouveaux profils restent indisponibles publiquement jusqu’à S5,
y compris par appel direct. Conserver les parcours natifs déjà livrés. Les états
nouveaux sont exercés avec fixtures isolées et teardown ; aucun compte caché,
seed de démonstration, contournement d’administration ni infrastructure générique
de feature flags. Ne pas publier une configuration « Refuser » qu’un endpoint
ou job non migré pourrait ignorer. Un commit revu n’autorise pas un déploiement.

#### S1 — Socle et première intégration réelle

- Livrer le catalogue B avec baseline vérifiée, références stables/profils,
  stockage nécessaire au calcul commun et migration des rôles existants sans
  perte de données. Règles Allow/Deny/héritage, plafonds, dépendances et révision
  des permissions sont testées au même endroit, préparées pour les deux sources.
- Brancher ce calcul sur le parcours existant de liste/détail PTA et ses droits
  de lecture affichés. Vérifier admission absente, attente sans rôle, lecture
  autorisée/refusée et cache après refus ; préserver les droits natifs.
- Ne pas construire tout le CRUD administratif ni un schéma SSO inutilisé :
  les API de gestion appartiennent à S5, provenance/lien à S4 et identité SSO à S6.
  Le schéma initial contient seulement ce que le résolveur consomme réellement.
  Les contraintes de mot de passe facultatif et les sessions/identités fournisseur
  restent en S6 ; aucun compte passwordless n’est activé par S1.
- Sortie : migration neuve/prédécesseur sur PostgreSQL jetable, vérité des
  priorités/plafonds, intégration API/UI de ce parcours et revue indépendante.
  La fraîcheur sur tous les autres parcours reste explicitement à vérifier en S2–S4.

##### Bilan S1 — 28 décembre 2026

Implémentation sur `feat/permission-foundation-s1`, base `a894f65e`. Catalogue
code-owned de 70 actions et 107 grants natifs, calcul commun Allow/Deny/héritage,
plafonds et dépendances. Les tables `auth_role`, `auth_role_permission` et
`auth_permission_exception` contiennent uniquement les données consommées par
ce calcul. Migration `0062_permission_foundation` : baseline figée, FK du rôle
utilisateur et refus du downgrade s’il perdrait des décisions configurées.
Le CHECK historique des rôles utilisateur reste en place : aucune affectation
publique de nouveau profil ni API de gestion des grants/exceptions n’est ouverte.

Le catalogue reprend les actions du contrat B ; les six types financiers ont
chacun leurs décisions distinctes. Les rôles opérationnels partagent le plafond
métier, sans pouvoirs administratifs. Admin conserve sa baseline immuable ; les
lecteurs gardent leurs plafonds. Une dépendance refusée ne peut pas être réparée
par l’autorisation de l’action dépendante. Le catalogue ne remplace jamais les
conditions de dossier, d’affectation ou d’auteur.

Seules les listes PTA (globale et Projet) et le contexte/détail PTA consomment
ce calcul dans S1, avant toute lecture de données. Les droits sont relus en base
à chaque requête : aucun compteur de révision ni cache durable supplémentaire.
Le refus vide les données protégées et affiche le composant partagé ; un refetch
après restauration rétablit la lecture dans la même session. Les mutations,
activités, métriques, exports et autres parcours restent à migrer en S2–S4.
Aucun écran nouveau, compte SSO ou lecteur protégé n’est activé.

Vérifications sur PostgreSQL jetable, sans base partagée :

- `python3 /tmp/s1_run.py .venv/bin/pytest tests/auth/permissions tests/webapi/ptas tests/auth/test_application_access.py tests/planning/test_planning.py::test_p24_weakened_schema_with_same_constraint_name_fails_closed -q` :
  **19 réussis**, deux avertissements (dépréciation Starlette/httpx et cycle FK
  historique lors de la comparaison ORM). Log `/tmp/s1-backend-final.log`.
  Couvre migration neuve/prédécesseur, conservation des comptes, parité du seed,
  refus de downgrade destructeur, tables touchées sans dérive ORM, plafonds,
  admission, refus sur curseur existant et restauration dans la même session.
- Manifeste mesuré de cette migration :
  `17b286894b7bc4139b57be4cb222cd77da2a81bc2abccc510981e6b229f5932d`.
  Le contrôle ORM global échoue sur l’unicité préexistante
  `pta_project_supervisor(context_id,project_id,supervisor_id)` ; échec reproduit
  séparément sur `a894f65e` (`/tmp/s1-baseline-schema.log`). Il n’est pas déclaré vert.
- Le groupe frontend élargi initial avait 32 réussis, un échec d’assertion de cache
  obsolète et quatre tests d’export déjà ignorés. L’assertion respecte désormais
  l’observateur Query conservé ; ce passage élargi n’est pas présenté comme vert.
- `npm run test:unit -- src/pages/Planning/pages/pta-permissions.test.jsx src/hooks/usePTAs.test.jsx` :
  **3 réussis** après la correction finale, `/tmp/s1-ui-recovery-final.log`.
- Ruff check/format, ESLint et Prettier sur les fichiers applicatifs/tests touchés :
  succès. `npm run build` : succès, artefact `index-DfcOBdjJ.js`,
  `/tmp/s1-build-final.log` ; avertissement de taille de bundle conservé.
- Sur cet artefact, `MJL_PLAYWRIGHT_PORT=4189 npx playwright test e2e/planning/project-selection.spec.js --reporter=line` :
  **2 réussis**, `/tmp/s1-browser.log` (navigation/sélection/récupération mobile
  Planning et Exécution avec transport simulé ; pas une recette SSO).
- Statut/diff inspectés, `git diff --check` et liens locaux des guides modifiés
  contrôlés. Les fichiers d’audit et dashboard préexistants restent inchangés.
  Aucun déploiement ni raccordement fournisseur. Commit autorisé après la revue
  finale ; les preuves ci-dessus ont été produites avant ce commit.

Deux revues indépendantes, code et standards/sécurité, ont réinspecté le candidat
corrigé et les preuves : aucun constat bloquant restant. **S1 terminée dans son
périmètre préparatoire. S2 attend une autorisation distincte.** Ceci ne constitue
ni la livraison des permissions configurables ni une acceptation utilisateur.

Revue : le refus mémorisé dans l’état local empêchait le retour après restauration.
Correction par l’état courant de Query, tests refus → restauration sur liste et
détail. Cette règle complète la leçon existante sur le maintien de l’observateur ;
aucune nouvelle procédure ni leçon dupliquée. Le libellé Partenaire attendu dans
un ancien test PTA a été aligné sur sa fixture existante, sans changement produit.

#### S2 — Programmation, responsabilités et examen

**Implémentée et revue.** Départ `812018f1`, branche
`feat/permission-foundation-s1`. SSO/déploiement continuent dans une session
séparée sur `preprod` ; aucune fusion ni activation fournisseur dans S2.
Invariants : responsabilité obligatoire pour le contenu, création de fiche seule
sans contribution, auteur conservé malgré changement de rôle, deux réviseurs
distincts, étapes et preuves immuables. Le calcul de droits doit alimenter API,
actions affichées, candidats d’affectation et destinataires avant envoi.

Seams touchés : contrôleurs/query/serializers de catalogue, PTA et programmation,
projections et session/frontend existants, notifications et résumé d’examen.
La contrainte SQL de décision de programmation doit séparer rôle historique et
étape, sans réécrire les décisions. Les contraintes financières restent S3.
Vérification progressive : grant/refus dans une session, actions et assignations
entre profils opérationnels, non-auto-validation et revue distincte, suppression
de notification après retrait, migrations PostgreSQL et UI existante. Revue
indépendante finale obligatoire. Aucun écran de gestion de droits ni lecteur
protégé activé ; S3 reste hors de cette autorisation.

- Livrer ensemble Partenaires/Projets/PTA/catégories, création de fiche et plan,
  tâches/sous-tâches, modifications/transferts/retraits, affectations, prévalidation,
  validation et retours. Contrôles serveur, projections `allowed_actions`, commandes
  frontend, historique/exports concernés et destinataires suivent la même règle.
- Inclure admission/actions dans sélection et pré-envoi des notifications de
  programmation, résumés d’examen et affectations. Les chemins communs de mail
  sont corrigés ici ; les cas financiers spécifiques suivent en S3. F09 reste
  un travail séparé, sans nouvelle fréquence ou politique de destinataires.
- Sortie : des combinaisons de droits compatibles sont vérifiées sur les profils
  opérationnels natifs et leurs exceptions sur données jetables ; attribution de
  rôles personnalisés et nouveaux profils reste S5. Les acteurs agissent seulement
  sur les dossiers autorisés ; retirer une action bloque UI/API et notification.
  Prouver affectations, auteur après changement de rôle, fiche initiale sans
  contribution et deux réviseurs distincts. Une demande de transfert qui touche
  la finance conserve ses décisions antérieures ; revérifier cette interaction en S3.
- Exclusions : aucun changement de règles métier, pas d’administration de grants
  publiquement disponible, pas d’ouverture des lecteurs protégés.

##### Bilan S2 — implémentation et vérification

Le catalogue métier, les PTA, le contenu de programmation, les affectations et
les décisions emploient les actions effectives, sans modifier les règles de dossier.
Les candidats sont filtrés en SQL avant pagination selon admission, plafonds,
exceptions et dépendances. Une responsabilité de programmation peut être attribuée
à quelqu’un capable de soumettre sans modifier ; le droit ne remplace jamais
l’affectation. Les choix d’examinateurs incluent les actions de retour de leur étape.
Les contributions de contenu restent exclusives de l’examen, y compris après un
changement de rôle ; créer seulement une fiche ne devient pas une contribution.

`0063_programming_permissions` conserve les décisions, leur acteur et leur rôle réel,
mais sépare le rôle historique de l’étape. Elle ajoute `brief_creation` sans convertir
les anciens marqueurs. Le downgrade refuse la perte de preuves devenues valides.
Les contrats de réponse et la Fiche utilisent ces faits. Aucun rôle personnalisé ou
lecteur protégé n’est attribuable publiquement à ce stade.

Les résumés relisent les actions et dossiers avant envoi, avec désignations inchangées ;
les notifications d’affectation/correction revérifient le destinataire courant.
Le choix des corrections financières conserve sa règle native plus admission jusqu’à
S3. La session expose les actions effectives ; après une réponse protégée, le
coordinateur existant regroupe une lecture de session, actualise les droits et
invalide les données métier si nécessaire, sans fermer les formulaires pour une
identité inchangée. Aucun polling, nouveau menu ou écran d’administration.

Vérifications sur le candidat non commité issu de `812018f1`, avec PostgreSQL
jetable (wrapper `/tmp/s1_run.py`, commandes depuis `backend`) :

- `/tmp/s2-final-backend.log` : **38 réussis, 1 échec** sur permissions, catalogue,
  migrations, projections et résumés. La fixture du mail supposait un ordre de
  destinataires ; elle retire maintenant l'accès au destinataire restant.
- `/tmp/s2-final-workflows.log` : **12 réussis, 1 échec** sur brouillons,
  amendements, transferts et concurrence. La fixture d'amendement affecte maintenant
  explicitement le second contributeur, comme l'exige le contrat.
- `/tmp/s2-final-rerun.log` : **les 2 cas corrigés réussissent**. Ces relances ciblées
  ferment les échecs ; elles ne transforment pas les deux exécutions précédentes
  en suites intégralement vertes.

```sh
python3 /tmp/s1_run.py .venv/bin/pytest tests/webapi/test_programming_permissions.py tests/auth/permissions tests/webapi/projects tests/webapi/task_categories tests/webapi/ptas/test_permissions.py tests/planning/test_activity_list_projection.py tests/tasks/test_reviewer_summary_workflows.py -q
python3 /tmp/s1_run.py .venv/bin/pytest tests/planning/test_activity_briefs.py::test_agent_saves_reopens_and_submits_a_title_only_draft tests/planning/test_activity_briefs.py::test_initial_drafts_are_visible_only_to_creator_and_assigned_agents tests/planning/test_activity_briefs.py::test_removed_agent_notification_does_not_reveal_current_private_draft tests/planning/test_activity_briefs.py::test_reviewer_brief_completed_by_assigned_agent_then_reviewed_by_creator tests/planning/test_activity_briefs.py::test_reviewer_creator_who_later_edits_cannot_review_after_role_change tests/planning/test_activity_briefs.py::test_brief_assignment_serializes_with_agent_deactivation tests/planning/test_amendments.py::test_m06_m08_amendment_requires_fresh_chain_and_activates_atomically tests/planning/test_amendments.py::test_m09_m10_cancel_and_approval_race_has_one_serial_winner tests/planning/test_transfers.py::test_transfer_preserves_source_until_distinct_two_stage_approval tests/planning/test_transfers.py::test_transfer_request_and_assignment_change_serialize -q
python3 /tmp/s1_run.py .venv/bin/pytest tests/webapi/test_programming_permissions.py::test_assignment_mail_rechecks_admission_before_each_delivery tests/planning/test_amendments.py::test_m06_m08_amendment_requires_fresh_chain_and_activates_atomically -q
```

Frontend, commandes depuis `frontend` :

```sh
npx vitest run src/context/AccessProvider.test.jsx src/helpers/userRoles.page-catalog.test.js src/pages/Planning/pages/planning-assignments.test.jsx src/pages/Planning/pages/planning-projects-ptas.test.jsx src/pages/Partners
npx vitest run src/pages/Planning/pages/planning-projects-ptas.test.jsx src/pages/Planning/pages/planning-activity-detail.test.jsx
npx vitest run src/pages/Planning/pages/planning-activity-detail.test.jsx -t 'an assigned Agent completes a start-only brief'
npm run build
```

- Groupe principal : **61 réussis, 4 skips existants** (`/tmp/s2-final-ui-tests.log`),
  notamment grant/refus dans la session, lectures regroupées, résultat tardif après
  déconnexion et affectation par un Agent autorisé.
- Groupe programmation élargi : **65 réussis, 4 skips, 1 timeout**
  (`/tmp/s2-ui-planning-final.log`). Le cas de formulaire isolé réussit avec son
  timeout normal, sans exécution backend concurrente
  (`/tmp/s2-ui-detail-default-final.log` : 1 réussi, 47 non sélectionnés).
- Build final réussi (`/tmp/s2-ui-build-final.log`, avertissement de taille de chunk
  existant). ESLint : aucune erreur, un avertissement existant de ref dans le
  coordinateur (`/tmp/s2-final-ui-lint.log`) ; dernière modification de PlanningView
  contrôlée séparément par `node_modules/.bin/eslint src/pages/Planning/pages/PlanningView.jsx`
  (`/tmp/s2-ui-file-lint-verified.log`). Prettier et Ruff check/format sur les fichiers
  touchés réussissent ; `git diff --check` réussi.

Migration testée : head `0063_programming_permissions`, parent `0062` ; SHA-256 du
fichier `d29f5b17564a3b5e36bb44cd008cc786ca54db6767440f8904386c58d46dda86`.
Empreinte attendue du schéma :
`7f9bf3c680d5cf2bb471956acb237c2c1f70640351693333c4c11dcebfa9865b`.
Les deux revues indépendantes (exigences/sécurité et standards) ne trouvent plus de
blocage de source après corrections ; elles contrôlent les preuves sans se substituer
à l'acceptation utilisateur ou à une validation de déploiement.

Limites hors périmètre : trois tests UI historiques de `planning-workflow`
ont également échoué sur `812018f1` intact (soumission avec fixture incomplète et deux
sélecteurs `planning-card` périmés). Quatre cas d’anciennes migrations dans
`test_activity_briefs` échouent aussi sur ce même commit : leurs descentes sont
bloquées par la conservation de l’historique Reversement. Ils restent hors du gate
migration S2, qui couvre création fraîche, upgrade depuis 0062 et refus de perte de
preuves 0063. Le test historique de changement de rôle a été adapté pour utiliser
un responsable autorisé sur le brouillon privé ; les fixtures de deux parcours
brouillon utilisent une période couverte par leur PTA.

S2 est commitée dans `39bceefe` après revue ; S3 est ensuite autorisée. Aucun
déploiement. Garder en S3 les contrats
SQL de décisions financières, l’éligibilité spécifique de chaque correction et les
interactions transfert/gel/clôture. SSO/déploiement continuent séparément sur `preprod`.

#### S3 — Exécution, finance et clôture

**Implémentée et revue**, après commit S2 `39bceefe` sur
`feat/permission-foundation-s1`. Les montants exacts, affectations (ou responsabilité
à la clôture pour Reversement), auteurs figés, deux étapes distinctes, gels et
preuves immuables restent obligatoires. Migrer les contrôleurs et projections
existants vers les actions du catalogue ; la saisie combinée d'exécution vérifie
séparément les champs de progression et de dépense réellement modifiés.
Les décisions gardent le rôle réel de leur acteur, sans le confondre avec l'étape.
Notifications et résumés revérifient l'action propre au type de demande avant envoi.
Aucun écran de configuration, nouveau lecteur, SSO ou déploiement dans cette slice.
Contrôles ciblés API/UI, migrations PostgreSQL, parcours de clôture et correction,
puis revue indépendante sans modification par le réviseur.

- Livrer ensemble progression/dépenses/corrections, financement complémentaire,
  décaissement, virement/déclaration, zéro dépense, Reversement, clôtures et
  notifications financières. Adapter leurs écrans, pièces de demande, exports,
  historique et jobs concernés ; le nouveau plafond documentaire des lecteurs
  protégés reste S4. Les affectations et auteurs viennent de S2.
- Sortie : parcours de la planification approuvée à la clôture, paiements partiels,
  gel/correction financière et transfert avec demandes en cours ; exact XOF,
  prévalidation/validation distinctes, auteurs figés et concurrence vérifiés.
  Prouver demande/déclaration/correction/pièce de Reversement après clôture et
  absence d’envoi après retrait d’admission ou de l’action requise.
- Ne pas scinder chaque type financier en livraison séparée : ils partagent
  solde, gel, contributeurs et décisions. Garder des commits/contrôles ciblés
  par parcours à l’intérieur de la slice. Aucun nouveau traitement bancaire.

##### Bilan S3 — candidat et vérification

S3 commitée dans `ab716788` sur `39bceefe` ; vérification ciblée et revues indépendantes terminées. Les changements
restent dans les contrôleurs, projections et composants existants. Le helper de
finance remplace les règles de décision répétées des cinq demandes ; le regroupement
SQL des permissions corrige un dépassement constaté du délai de recherche des
responsables. Aucun moteur de workflow, cache de droits ou écran supplémentaire.

Migration `0064_financial_permissions` : SHA-256
`2fd33b268c918ac7b1ee0268785cecb70af214eb2938eda19f00fc153703532e`.
Elle conserve les décisions historiques et leurs acteurs, sépare rôle et étape,
et refuse un retour à 0063 si une décision utilise un profil auparavant interdit.
Les tests couvrent base neuve et montée depuis 0063 avec preuve financière native.
Le contrôle global Alembic conserve l'écart ORM préexistant documenté en S1.

Vérification sur PostgreSQL 14 jetable, via `python3 /tmp/s1_run.py .venv/bin/pytest`
depuis `backend` (chaque cas crée et détruit sa base) :

- `tests/webapi/test_execution_permissions.py tests/auth/permissions/test_sql_selection.py
  tests/auth/permissions/test_financial_migration.py -q` : **10 réussis**
  (`/tmp/s3-permissions-final.log`). Actions distinctes, refus immédiats, auteurs,
  rôles réels, pièces et Reversement après clôture, retrait d'admission/action avant
  envoi et parité SQL/évaluateur sont couverts.
- Run élargi incluant notifications/résumés et contrats financiers : **32 réussis,
  1 erreur de préparation** (`/tmp/s3-backend-final.log`), création de table au-delà
  du délai existant de 3 secondes. Le cas concerné réussit dans le run de 10 ci-dessus.
- Risques financiers et concurrence : **16 réussis, 4 échecs**
  (`/tmp/s3-financial-risks.log`). Un test attendait 403 au lieu du contrat 401 après
  retrait d'accès (corrigé et passé ci-dessus) ; deux variantes omettaient la demande
  de Reversement approuvée (échec reproduit sur S2) ; une modification de valeur
  par défaut masquait les actions sans affectation précalculée (lookup restauré).
  Ces résultats mixtes ne sont pas présentés comme une suite intégralement verte.
- Relance post-correction ciblant paiement partiel, correction des dépenses et
  projections financement/décaissement/zéro dépense : **5 réussis, 2 échecs de
  fixture** (`/tmp/s3-post-restoration.log`). Les deux variantes avaient une date de
  Reversement antérieure à l’approbation ajoutée ; après correction de cette date,
  `tests/execution/test_expense_correction.py::test_reviewed_itemized_correction_updates_current_spending_not_old_approval -q`
  donne **2 réussis** (`/tmp/s3-correction-final.log`). Les cinq autres cas sont
  `test_execution_advances_external_confirmation_across_partial_virements`,
  `test_agent_submits_and_distinct_reviewers_authorize_disbursement`,
  `test_agent_cancels_pending_zero_declaration_and_can_submit_fresh` et les deux
  variantes de `test_return_cancel_retains_pause_and_requires_fresh_decisions`,
  dans les fichiers `tests/execution/test_{virement,disbursement,zero_spending,funding}.py`.

Frontend : `npx vitest run --config /tmp/s3-vitest.config.mjs` sur
`execution-realization.test.jsx`, `execution-finance.test.jsx`,
`execution-reversement.test.jsx` et `planning-projects-ptas.test.jsx` :
**79 réussis, 4 skips préexistants** (exports annuels masqués),
`/tmp/s3-ui-relaxed-waits.log`. Configuration temporaire : attente asynchrone 5 s,
test 20 s, sans changement des délais applicatifs. Les runs antérieurs comportaient
des échecs de libellés corrigés et de délai ; un run intermédiaire est incomplet.
Build, ESLint et Prettier passent. Mypy : **86 diagnostics dans 23 fichiers**, aucun
nouveau diagnostic par comparaison à S2 (112 dans 33), donc pas de réussite globale
revendiquée. Ruff check et format passent sur les 42 fichiers Python modifiés/ajoutés ;
`git diff --check` passe. Le manifeste `/tmp/s3-candidate.sha256` lie les sources
backend/frontend et tests au candidat : SHA-256
`61c93893cf965aea52be30a5ecf7bd27396241819e0bbdd213c2b3df24479d14`.
Les preuves ci-dessus concernent ce candidat ; seules la restauration du lookup
et la fixture ont changé après les premiers runs, avec les relances ciblées décrites.

Les deux réviseurs indépendants (spécification/sécurité et standards) ont examiné
exigences, diff, code adjacent, périmètre et preuves finales : aucun constat bloquant
restant. Ils ont vérifié les logs et manifeste sans modifier le code ni réexécuter
les suites. La revue technique ne constitue ni recette client ni aptitude production.
Leçon pour la suite : préserver la recherche d'affectation quand elle n'est pas
précalculée ; grouper les droits uniquement à plafond et dépendances identiques.
Les leçons existantes de `tasks/lessons.md` suffisent, sans nouvelle entrée générique.
S4 est ensuite autorisée ; S5 (configuration) et S6 (recette) restent
hors autorisation ; SSO/déploiement restent sur `preprod` dans l'autre session.

#### S4 — Projections protégées, pièces et portée Partenaire

**Implémentée et revue**, complément modal du 30 décembre prêt pour S5. Invariants : lectures limitées aux
versions soumises (GS/Observateur), approuvées et assainies du seul organisme (PTF),
aucune permission ne contourne la portée ; les pièces sans provenance fiable
restent conservées mais non exposées aux nouveaux lecteurs. Réutiliser les
projections, exports, contrôles et composants existants. Vérifier chaque seam
API/UI touchée avec fixtures isolées, migration et revue indépendante finale.
Les visuels du modal de rattachement PTF ont été fournis le 30 décembre. Le client
demande une confirmation séparée pour l’association irréversible ; la page et le
CTA seront définis en S5 et ne bloquent pas le composant S4.

- Livrer tous les contrôles documentaires : lecture, ajout, retrait de sa pièce/
  de toute pièce autorisée, y compris l’exception Reversement après clôture testée
  en S3. Migrer ici provenance et contrainte de lien PTF.
  Livrer provenance fiable des documents et projections GS/Observateur/PTF sur
  listes, détails, recherches, compteurs, historique, exports, Fiche et dashboard.
  Inclure explicitement la consultation GS des comptes et de l’historique
  administratif sur les écrans existants, sans aucune commande de mutation.
  Cacher tout contenu d’amendement non soumis, document retiré ou hors Partenaire.
  Maintenir l’audit global Admin et la seule chronologie assainie pour PTF.
  Les droits de lecture/historique/export/dashboard des profils opérationnels
  sont également couverts, y compris leur refus individuel ; ce contrôle ne
  concerne pas seulement les nouveaux lecteurs.
- Préparer le lien PTF et son modal partagé après validation de ses visuels ;
  le cas d’usage et son audit sont vérifiés sur fixtures. Son endpoint d’écriture
  public et l’attribution des nouveaux profils ne sont ouverts qu’en S5.
  Un PTF sans lien n’obtient aucune donnée ; tester deux organismes et IDs devinés.
- Sortie : parcours API/UI complets avec fixtures GS/Observateur/PTF, aucune
  mutation ou notification métier interdite, documents d’ancienne provenance
  traités sans exposition infondée ni suppression. Les lecteurs ne deviennent
  pas des comptes utilisables par invitation/affectation publique avant S5.
- Clore la carte de couverture des actions : chaque lecture/mutation/export,
  agrégation et job applicable a son contrôle serveur, sa projection UI et ses
  tests. Retirer les contrôles fixes remplacés ; aucune double autorité durable.
  Cette couverture est un prérequis à S5, pas un test reporté à S6.

**Point d’étape S4 — 28 décembre 2026.** Les contrôles serveur et les adaptations
conditionnelles des écrans existants sont implémentés ; le modal PTF reste en attente
du visuel fourni par le client. Aucun endpoint public de rattachement, invitation des
nouveaux profils, écran de permissions, SSO ou déploiement n’est ouvert ici.

- GS/Observateur : projections soumises, recherches/compteurs/options d’historique
  sans brouillons ; état d’amendement non soumis masqué dans Planning et Exécution.
  GS consulte les comptes et leur historique sans mutation ; Observateur n’y accède
  pas. Les boîtes de notifications métier sont interdites à ces lecteurs/PTF.
- Pièces : droits courants de lecture, ajout et retrait, y compris téléchargement
  et pièces jointes aux demandes financières. Les formulaires sans droit d’ajout
  restent utilisables sans fichier. La migration `0065_protected_documents` conserve
  les anciennes pièces sans inventer leur provenance ; elles restent accessibles
  aux lecteurs internes historiques, mais sont exclues des nouveaux lecteurs.
  La publication immuable suit les resoumissions, sans promouvoir les pièces d’un
  amendement annulé. Les retraits restent exclus des nouvelles projections.
- PTF : consultation préparée sur fixtures, du seul organisme lié et des activités
  approuvées, sans condition de partage documentaire. Le cas d’usage interne de
  premier rattachement est verrouillé, versionné et audité ; pas de changement
  d’organisme. La modification de version invalide la session précédente.
  Connexion standard et attribution publique PTF restent fermées jusqu’à S5.
- Droits de consultation/export/historique/dashboard contrôlés aussi pour les
  profils opérationnels ; leurs refus individuels sont reflétés dans les écrans.
  Une attention de déclaration de Reversement exige `repayment.declare` ; le
  demandeur seul conserve sa demande dans le parcours financier existant.

Vérification (PostgreSQL jetable, aucune donnée de production) :
`python3 /tmp/s1_run.py .venv/bin/pytest` depuis `backend`, avec les sélections
suivantes. Les sélections ci-dessous et logs locaux documentent les résultats ; ils ne sont
pas des livrables de production.

- `tests/webapi/test_reader_permissions.py tests/webapi/test_document_permissions.py`
  : **9 réussis, 1 échec de fixture** (`/tmp/s4-protected-final.log`) ; l’amendement
  du dernier cas n’avait pas été modifié. Après modification réelle, ce cas passe
  dans `/tmp/s4-final-rerun.log` (**1 réussi, 1 autre échec de fixture** : en-tête
  obligatoire de Virement absent dans le nouveau test de pièces financières).
  La dernière relance de ce test est consignée ci-dessous.
- Lectures + audit + dashboard : **18 réussis, 1 échec de fixture** dans
  `/tmp/s4-reader-adjacent.log` ; le test de rattachement attendait à tort la
  conservation de l’ancienne session. Corrigé et passé dans le run protégé ci-dessus.
- Régressions ciblées documents/migrations/dashboard : **6 réussis, 5 échecs** dans
  `/tmp/s4-final-backend.log`. Les cinq échecs se reproduisent tous sur `ab716788`
  dans `/tmp/s4-baseline-tests.log` : deux fixtures donnent accès à un brouillon
  non affecté ; un ancien downgrade est bloqué par l’historique de Reversement ;
  une déclaration manque d’approbation de Reversement ; une soumission de test
  traverse un PTA non créé. Ce run n’est pas déclaré vert.
- Migration : aller-retour `0064 → 0065`, conservation des octets anciens et refus
  du downgrade destructif vérifiés par le test de provenance. Empreinte de schéma
  actualisée : `bba19ac46e0e64122728992829fcf2715da6bd5f7bf3123dcdc2b36ae387ce45`.
  `alembic check` conserve le seul écart antérieur de contrainte unique
  `pta_project_supervisor` (`/tmp/s4-fingerprint.log`) ; pas de succès global revendiqué.
- UI : première sélection **86 réussis, 2 échecs**, puis corrections vérifiées
  ciblées (refus PTF désormais reconnu, affectation de document via `agent_ids`,
  assertions de libellés). Dernière relance documents/PTF : **3 réussis**, 8 hors
  sélection (`/tmp/s4-ui-rerun2.log`). Finance/Reversement : **41 réussis**
  (`/tmp/s4-financial-ui.log`). Même configuration temporaire d’attente que S3,
  sans modification des délais applicatifs. Le nouveau test sans upload est
  consigné ci-dessous. Aucun visuel de modal créé ni recette navigateur revendiquée.
- Ruff, ESLint ciblé, build et `git diff --check` passent. Mypy reste à
  **86 diagnostics dans 23 fichiers**, comme S3 ; aucun nouveau diagnostic S4.
  La comparaison des diagnostics normalisés à `/tmp/s3-mypy-restored.log` confirme
  zéro nouveau diagnostic (`/tmp/s4-mypy-final2.log`). Manifeste des 65 fichiers
  source/test S4 : `/tmp/s4-candidate.sha256`, SHA-256
  `6a5bb58bc7bee1221a613b3c71c7695a528890ceacd2671f4912bcf4b296e455`.
- Dernier test UI `execution-finance.test.jsx -t 'denying document upload'` :
  **1 réussi**, 36 hors sélection (`/tmp/s4-upload-ui-final.log`).
  Build final `/tmp/s4-final-build.log`, ESLint final `/tmp/s4-final-ui-lint.log`,
  Prettier `/tmp/s4-ui-format-check.log` : succès. Aucun délai applicatif modifié.
- La relance financière a rencontré successivement un timeout de migration de
  fixture, un disque plein (run sans résultat) et l’arrêt du PostgreSQL jetable.
  Aucune preuve positive n’est déduite de ces tentatives. Après retour d’espace,
  l’instance locale a été redémarrée ; la dernière relance utilise une base jetable
  neuve. Les logs des interruptions sont `/tmp/s4-attachment-final{,2,3}.log`.
  La relance finale donne **1 réussi** (`/tmp/s4-attachment-final4.log`) :
  `python3 /tmp/s1_run.py .venv/bin/pytest tests/webapi/test_reader_permissions.py::test_financial_attachments_require_upload_permission_without_blocking_plain_request -q`
  depuis `backend`, sur le candidat du manifeste ci-dessus.

Sélections reproductibles des runs adjacents :
`tests/webapi/test_reader_permissions.py tests/webapi/test_document_permissions.py
 tests/audit/test_audit_history.py tests/planning/test_dashboard_reads.py`.
Le run de régression documents/migrations/dashboard utilise
`tests/webapi/test_reader_permissions.py::test_unlinked_ptf_has_no_data_and_admin_can_link_once_with_audit`,
`tests/webapi/test_document_permissions.py::test_provenance_migration_preserves_legacy_bytes_and_blocks_destructive_downgrade`,
les quatre cas de `tests/execution/test_documents.py` nommés
`test_optional_attachment_upload_list_and_guarded_download`,
`test_withdrawal_roles_ownership_and_plain_history`,
`test_attachment_limit_migration_preserves_existing_document`,
`test_predecessor_documents_survive_withdrawal_migration`, puis
`tests/webapi/pta_dashboard/test_behavior.py`.
Le checkout temporaire S3 de comparaison a été supprimé après conservation du log ;
les sources restent reproductibles depuis `ab716788`.

Deux revues indépendantes ont inspecté les exigences, les diffs et les parcours
adjacents sans modifier le code. Les constats de fuite d’historique, de continuité
publication et de CTA après refus ont été corrigés et revus ; les deux revues
ont vérifié le candidat et les preuves finales, sans blocage restant sur le périmètre
implémenté. S4 reste incomplète en attente du visuel et du modal PTF.
Leçon utile pour S5 : réutiliser les projections
protégées sur chaque canal (y compris options et recherche), et renouveler la
session après rattachement versionné. Le modal fourni par le client reste le seul
travail de réalisation visuelle S4 en attente ; S5 nécessite toujours son autorisation.

**Complément modal S4 — 30 décembre 2026.** Le socle précédent est commité
(`960ccd41`). `PartnerLinkModal` reprend les captures fournies et `BusinessModal` :
identité du compte, recherche de Partenaire, sélection, portée de lecture et actions.
La phrase « Une fois confirmée, cette association ne pourra plus être modifiée. »
apparaît uniquement dans un second modal, avec le compte et le Partenaire choisis.
Annuler cette confirmation conserve la sélection ; une requête en cours empêche
les doubles envois et la fermeture de la confirmation. Les erreurs restent génériques.

Le composant reçoit le compte, la page de Partenaires, la recherche, les états
chargement/échec, la pagination et les callbacks de son hôte. Il se monte par compte
et par ouverture ; `onConfirm` reçoit `user_id`, `partner_id`, `version` et ne résout
qu’après succès de l’écriture. S5 fournit l’hôte autorisé, Query/RestClient, recherche
serveur, pagination, toast/invalidation, traitement des conflits et endpoint protégé.
Aucune page, CTA ou route API n’est ouverte ici. Ce composant préparé ne constitue
pas encore un parcours de rattachement utilisable dans l’application.

Revue visuelle corrective après retour client : le premier passage avait laissé
le nom en 16 px, les boutons trop gras et 8 px entre les lignes du sélecteur.
Ces écarts sont corrigés localement (nom 14 px, boutons normaux, lignes contiguës
40 px et arrondi de sélection 4 px), sans changer les composants partagés. Le message d’échec ne demande plus
une actualisation inexistante. Entrée dans la recherche ne soumet plus la sélection
précédente. Les séparateurs et la phrase de portée présents dans la référence restent.

Vérifications du candidat corrigé : `npx vitest run src/pages/Access/PartnerLinkModal.test.jsx`
(**4 réussis**, `/tmp/s4-modal-review-tests.log`), ESLint/Prettier ciblés, build Vite
(`/tmp/s4-modal-review-build.log`, avertissement de taille de chunk conservé) et
`git diff --check`. La sonde `/tmp/s4-modal-review-browser.mjs` vérifie les métriques
ci-dessus, le menu rouvert avec sélection, Entrée dans la recherche, la confirmation
séparée, Escape/retour du focus et le confinement à 360 px ; log
`/tmp/s4-modal-review-browser.log`. Captures desktop, sélection et mobile :
`/tmp/s4-modal-review-{desktop,picker-selected,mobile}.png`.
La fixture utilise un callback simulé, sans écriture serveur. Aucun test backend
relancé : aucun comportement serveur modifié. Le premier contrôle visuel était
insuffisant ; ces preuves remplacent ses affirmations de fidélité, sans valoir
acceptation humaine. Deux revues indépendantes ont relevé les écarts ci-dessus ;
leur vérification du candidat corrigé est terminée, sans constat bloquant restant.
Manifeste source/test : `/tmp/s4-modal-review-candidate.sha256`.
S5 n’est pas démarrée ; ce complément est préparé pour commit.

#### S5 — Gestion des rôles et exceptions, ouverture contrôlée

- Livrer ensemble API et UI validée : création vide/copie, profil/ID immuables,
  permissions/dépendances, impact, restauration native, désactivation/réactivation,
  invitations, affectation standard, trois choix individuels, droits effectifs,
  effacement lors de réaffectation/retrait, audit et lien PTF. Admin reste immuable.
- Ouvrir ces opérations et l’attribution des nouveaux profils seulement après
  revue de couverture S1–S4. Vérifier par l’interface un grant/refus réellement
  appliqué aux parcours migrés, sans reconnexion manuelle, puis la restauration
  et la réaffectation. Une API seule ne termine pas cette slice.
- Le contrat source SSO interdit l’édition locale de l’identité/admission/rôle,
  mais permet ses exceptions ; le vérifier avec fixtures locales sans annoncer
  un SSO livré. Le premier vrai compte professionnel sera provisionné en S6.
- Sortie : parcours Admin et utilisateurs standard complets, deux comptes de
  même rôle avec une exception différente, invitations en attente/inactivité,
  concurrence, audit et protections Admin/GS/Observateur/PTF vérifiés ; revue
  indépendante. Le catalogue et les contrôles sont prêts pour le raccordement.

##### Préparation visuelle S5 — 30 décembre 2026

Plan uniquement : les 17 captures initiales de `docs/inspiration/users/`, puis
les deux captures complémentaires décrites ci-dessous, ont été inspectées.
Les skills visuels sont commités dans `276108ac`, le modal PTF dans `c22f7e56`.
Aucun code S5 n’est livré ici. Les références guident la composition, jamais
l’ajout implicite de pouvoirs ou la suppression d’actions existantes.

| Surface | Captures locales | Application prévue |
| --- | --- | --- |
| Utilisateurs, filtres et menu | `users-list.png`, `users-list-filtered.png`, `users-list-possible-CTA.png` | Onglets Administration, identité, source, rôle/partenaire, accès et commandes autorisées. Préserver état du compte et invitations. |
| Invitation | `user-add-edit-modal.png` | Conserver Prénoms/Nom séparés et le contrat existant ; le nom du fichier n’autorise pas l’édition d’identité. |
| Rôles | `role-list.png`, `admin-role.png`, `agent-role.png`, `superviseur-role.png`, `custom-role.png` | Liste réelle, consultation Admin, configuration par groupes/recherche ; aucune donnée d’exemple à créer. |
| Création vide/copie | `add-role-modal.png`, `create-new-role.png`, `create-new-role-2.png` | Brouillon puis configuration, création seulement à la confirmation finale. « Modifier les informations » revient au brouillon ; pas de nouvelle édition de rôle sauvegardé. |
| Exceptions | `user-permission-drawer.png`, `user-permission-colapse-drawer.png`, `user-permission-changed-drawer.png`, `user-permission-custom-drawer.png`, `user-permission-drawer-admin.png` | Panneau latéral, recherche/filtre des exceptions, trois choix, résultat/origine, sauvegarde explicite ; Admin sans commande de mutation. |

**Décisions utilisateur pendant cette préparation.**

- Planifier séparément la division des permissions illustrées : aujourd’hui
  `business.read` regroupe Partenaires/Projets/PTA/activités et `pta.manage`
  création/modification. Ne pas effectuer cette évolution sous couvert de copie
  visuelle. Avant sa réalisation, présenter une correspondance exhaustive ancien/
  nouveau catalogue, dépendances, migration des grants et exceptions, contrôles
  S1–S4 affectés et tests. Les images ne suffisent pas à définir ce contrat.
  La proposition détaillée ci-dessous précède S5 ; aucune fausse case indépendante
  ne représente un droit encore regroupé.
- Inclure dans S5 les ajouts API pour filtre d’authentification, filtre d’admission
  et comptes par rôle avec lien vers la liste filtrée. `UserFilters` possède
  actuellement q/email/rôle/état ; les nouveaux filtres sont exécutés au serveur,
  avant pagination. Compter les comptes affectés de tous états, sans compter deux
  fois leur invitation ; les invitations en attente restent aussi un verrou
  distinct pour désactiver un rôle. Accès accordé/retiré reste distinct de
  compte en attente/actif/inactif.
- Omettre la description facultative du rôle. Conserver le libellé et l’identifiant
  stable nécessaires aux rôles personnalisés. Pas d’édition de métadonnées d’un
  rôle sauvegardé déduite de « Modifier les informations ».

**Différences intentionnelles et réutilisation.**

- Conserver renvoi/révocation des invitations, désactivation du compte, changement
  de rôle et retrait/restauration de l’admission, avec leurs protections. Ne pas
  ajouter de réactivation de compte. Aucun contrôle local d’identité/admission/
  rôle SSO ; exceptions locales permises. GS consulte sans mutation ; Admin est
  immuable. Les cases d’exemple ne limitent pas les actions métier compatibles
  des profils opérationnels et ne remplacent pas le catalogue serveur complet.
- `design.md` et `engineering-standards-ui.md` priment sur pixels et textes.
  Réutiliser BusinessModal, BusinessForm, Button, Select, Breadcrumbs, Pagination
  et états communs selon leur contrat ; examiner les primitives existantes avant
  le panneau latéral, sans nouveau système générique de formulaires.
- Aide uniquement utile au choix courant, sans sous-titre répétitif ni code brut.
  Erreurs rouges associées sous les champs après soumission, résumé bref, saisies
  préservées après échec. Ne pas supprimer les avertissements de décision utiles.
  Le lien PTF conserve sa confirmation séparée déjà approuvée.
- Ne pas reproduire chevauchements des titres au défilement, dimensions rigides
  ou barre de sauvegarde masquant le contenu. Prévoir focus, clavier, mobile/zoom.

**Références complémentaires et états déductibles — clarification utilisateur.**

- Les captures ajoutées `change-role-modal.png` et `disable-user.png` ont été
  inspectées : elles montrent respectivement « Modifier le rôle » et « Gérer
  l’accès », pas la restauration des permissions d’un rôle. Cette dernière est
  annoncée par l’utilisateur mais n’a pas été localisée dans les 19 fichiers du
  dossier ; ne pas prétendre l’avoir revue. Ce constat ne bloque pas le plan :
  confirmation dérivable du composant partagé, référence à reprendre si localisée.
- Renvoyer/révoquer une invitation, désactiver le compte et gérer l’admission
  conservent leur comportement et leurs dialogues. Une capture « Gérer l’accès »
  ne transforme pas la désactivation du compte en simple retrait d’admission.
- Restauration native, désactivation/réactivation d’un rôle, impact de sauvegarde
  et effacement des exceptions à la réaffectation sont déjà au périmètre. Leurs
  confirmations sont déductibles des composants et références fournis : aucune
  nouvelle maquette ni page d’impact n’est demandée.
- Le choix manuel de profil est supprimé. Depuis zéro : rôle métier interne,
  toutes les permissions métier décochées, aucun droit administratif. Une copie
  conserve les frontières du rôle source ; Admin exclu. Ni rôle ni grant n’est
  persisté avant la confirmation finale sur la page des permissions. Le sélecteur
  de copie ne sert pas de sélecteur de profil au parcours depuis zéro.
- L’identifiant est affiché uniquement dans l’en-tête de la page de permissions
  du rôle, selon `docs/inspiration/users/role-header-role-id.png` inspecté le
  30 décembre : titre du rôle, nombre réel d’utilisateurs, libellé « Identifiant
  du rôle », valeur en lecture seule et action « Copier ». Copier la valeur
  exacte, avec le retour de succès/échec partagé. Aucune saisie ou modification
  de l’identifiant ; aucun affichage dans la liste, l’invitation, le modal de
  création ou le panneau des permissions individuelles. Un rôle non sauvegardé
  n’affiche pas d’identifiant fictif.
  La valeur est la clé stable de correspondance Keycloak, par exemple
  `sigre_agent_verificateur`, pas le code interne `AGENT_VERIFICATEUR` ni un UUID.
  Les clés natives confirmées sont conservées ; la clé personnalisée est générée
  lors de la création. Ce choix remplace la proposition de masquer totalement
  l’identifiant. **Seul l’en-tête de cette image fait référence** : ignorer son
  organisation des permissions, navigation latérale, compteurs de cases, pied de
  page et commandes de démonstration. Les autres références restent applicables.
- Vues GS/Observateur/PTF, origine/limites/dépendances, mobile, erreurs, conflit,
  chargement et rôle inactif se déduisent des pages et règles partagées. Pas de
  nouvelle capture exigée ; vérification des rendus lors de l’implémentation.
  Le vide Utilisateurs existe dans `docs/inspiration/empty/users-empty.png`.
- `components/shared/BusinessModal.jsx` fournit déjà le dialogue, le drawer,
  focus/retour au déclencheur et blocage de fermeture pendant sauvegarde. Aucun
  composant de confirmation partagé n’a été trouvé : PTF compose localement sa
  confirmation et ActivityForm possède un `ConfirmRemoval` local. Prévoir un petit
  `ConfirmationModal` sur BusinessModal (titre, contenu, annuler/confirmer, erreur,
  attente, déclencheur), réutilisé pour les confirmations S5 et le lien PTF touché.
  Le propriétaire conserve mutation et données ; aucune migration générale des
  dialogues métier hors périmètre, aucune deuxième gestion du focus.

**Trois étapes dans S5, sans ajouter de phases produit.**

1. **Rôles de bout en bout** : API/données nécessaires, catalogue/projections,
   liste, consultation, création vide/copie et configuration ; audit atomique,
   versions, dépendances, plafonds et impact. Confirmations partagées dérivées des
   références ; aucun changement de catalogue implicite.
2. **Utilisateurs et exceptions** : liste/filtres/comptages, invitation et actions
   existantes, affectation S5, panneau individuel et droits effectifs, effacement
   transactionnel à la réaffectation ; brancher le modal PTF sur le use case existant
   via une API publique protégée. Contrat source SSO vérifié localement, sans
   raccordement réel ni déploiement dans cette session.
3. **Ouverture et revue intégrée** : grant/refus sur les parcours S1–S4 sans
   reconnexion, restauration conservant les exceptions, réaffectation les effaçant,
   invitations/inactivité, audit et concurrence ; plafonds Admin/GS/OBS/PTF et
   partenaire lié/non lié. Comparer les rendus aux références desktop puis vérifier
   mobile, clavier et zoom. Agent indépendant sans édition, corrections et retour
   au même réviseur ; preuves du candidat et mise à jour de ce plan/statut.

##### S5 — correction visuelle Utilisateurs et permissions, 30 décembre

**Cible révisée :** appliquer ce lot avec les retraits définis dans le
[plan SSO unique](#passage-au-sso-unique--impact-et-plan-30-décembre). Les constats
de captures mixtes ci-dessous restent des preuves de revue ; ne pas réimplémenter
leurs invitations, filtre/source d’authentification ni commandes locales de compte.

**Statut : lots 1 et 2 implémentés ; voir les preuves et limites ci-dessus.** La revue visuelle rouvre
la conformité des écrans Utilisateurs/drawer ; les résultats fonctionnels de S5
ci-dessous restent des preuves techniques, pas une validation de leur présentation.
Périmètre : liste Utilisateurs, drawer des permissions, libellés affichés et
régressions de leurs composants partagés, avec les suppressions UI SSO-only
explicites. Authentification et profil, nouveaux contrats API, clés/découpage des
permissions, règles métier et nouveaux parcours restent hors de ce lot local.

**Pourquoi la revue précédente a manqué ces défauts.** La production de captures
et les contrôles d’interaction ont été considérés comme une couverture visuelle
suffisante sans bilan des états de référence. La réutilisation de BusinessModal
a masqué l’écart de variante ; les libellés issus du catalogue serveur n’ont pas
été relus comme du contenu produit. Les skills `visual-reference-review` et
`design-system-guardian` exigent désormais une couverture explicite, une décision
pour chaque écart matériel et la lecture du texte rendu quelle que soit sa source.
Leçon durable consignée dans `tasks/lessons.md`.

**Constats consolidés et ordre de correction proposé :**

1. **Liste et vocabulaire.** Retirer les bandes supplémentaires de critères et de
   compteur au-dessus du tableau. Garder un compteur discret près de la pagination
   (également sur une page unique) et une commande de réinitialisation compacte
   auprès des filtres actifs conservés (recherche, rôle, admission). Supprimer le
   bloc filtre et la colonne Authentification ainsi que le critère URL/requête
   invisible associé ; ne pas conserver ni retoucher ces éléments retirés.
   Rétablir l’en-tête Actions visible et l’emphase des noms avec les tokens approuvés.
   Conserver des largeurs de contenu et la distinction Accès à SIGRE / État.
   Retirer « Géré par la DSI » répété dans chaque ligne ; conserver les restrictions
   et les explications au point d’action lorsqu’elles sont utiles.
   L’état vide utilise aujourd’hui les anciennes colonnes Nom/Rôle/Rattachement/État
   (`AccessView.jsx:506`) et la recherche sans résultat supprime les en-têtes :
   utiliser les mêmes colonnes que la liste remplie, une seule bordure et le message
   vide partagé ; conserver la sortie « Effacer les filtres » quand pertinente.
   Relire les libellés du catalogue serveur affichés ici et dans les pages Rôles :
   « Consulter les comptes utilisateurs », « Gérer les rôles » et « Gérer les
   permissions individuelles » remplacent les formulations techniques conservées.
   La capacité de gestion locale des comptes disparaît de la présentation active :
   ne pas travailler un nouveau libellé pour une commande retirée.
   Distinguer « Exporter l’historique métier » et « Exporter l’historique administratif »
   (deux clés distinctes affichent actuellement « Exporter cet historique »).
   Garder la portée exacte des actions et les clés existantes ; aucun nouveau droit.
2. **Drawer et états.** Supprimer entièrement la section Authentification, sans
   texte/badge de remplacement. Adapter le modal partagé à la
   composition desktop en retrait (environ 24 px et largeur proche de 608 px dans
   la référence), coins arrondis, en conservant tokens, fond superposé approuvé,
   focus et fermeture. Ne pas modifier globalement les autres drawers. Sur mobile,
   privilégier l’espace utile et garder liste défilante et actions atteignables.
   Renforcer les titres de module à la taille fonctionnelle, appliquer le fond de
   sélection approuvé aux lignes ouvertes et l’emphase aux résultats personnalisés.
   Admin protégé : liste simple de capacités, sans recherche, filtre de
   personnalisations, chevrons ni indicateurs répétés Autorisé/Refusé ; conserver
   toutes les capacités réelles même si leur catalogue diffère du prototype. Si
   le compte ou son admission est désactivé, conserver une explication concise
   au niveau du compte issue de l’état serveur : la liste décrit ses capacités,
   sans suggérer qu’elles sont actuellement utilisables. Ne pas déduire cette présentation du seul
   `editable=false` : distinguer l’Admin protégé d’une consultation par un lecteur.
   Conserver Selon le rôle / Autoriser / Refuser. Supprimer seulement l’explication
   systématique d’héritage ; garder l’effet d’un choix explicite et les raisons
   utiles de refus/dépendance. L’explication doit identifier le blocage concret.
   Afficher les actions Enregistrer/Annuler lorsque des choix ont changé comme
   dans la référence modifiée ; garder la fermeture disponible sans changement.
   Pendant vérification/enregistrement, feedback en ligne dans le CTA approprié,
   sans phrase de chargement ajoutant une section. Conserver saisie, reprise après
   erreur, conflits et protection contre un résultat d’écriture incertain.

Les constats ci-dessous décrivent l’audit initial ; les corrections et leur
vérification sont consignées dans les avancements des lots 1 et 2.

**Couverture du nouvel audit avec les skills révisés :**

| Surface / référence | Preuve et limite | Résultat / suite |
| --- | --- | --- |
| `users-list.png`, `users-list-filtered.png` | Captures actuelles 1849×961, données simulées ; filtre de recherche au lieu du rôle de l’exemple | Bandes ajoutées, hiérarchie à corriger ; filtre rôle exact à comparer à la correction |
| Vide / aucun résultat | Captures actuelles ; règle des états vides de `docs/design.md` | Colonnes périmées, en-têtes absents après filtrage |
| `user-permission-drawer.png`, `user-permission-colapse-drawer.png`, `user-permission-changed-drawer.png` | Captures actuelles fermé/ouvert, héritage/exception ; Agent au lieu du Superviseur de l’exemple | Géométrie, hiérarchie et texte ; ne pas supprimer les actions du vrai catalogue pour égaler la hauteur du prototype |
| `user-permission-drawer-admin.png` | Capture actuelle Admin | Contrôles de personnalisation inadaptés et libellés techniques |
| `user-permission-custom-drawer.png` | Comparaison dédiée non effectuée dans ce passage | À couvrir avant clôture : filtre actif, exceptions redondantes et retour à l’héritage |
| `user-add-edit-modal.png` | Preuve historique de l’invitation | Exclue de la correction future : contrôle retiré, aucune retouche visuelle |
| Mobile 360×800 et reflow 924×480 | Parcours drawer exécuté ; capture mobile inspectée | Revalider fermeture, défilement, radios et footer après correction ; pas de preuve nouvelle de zoom natif |
| Menus et liaison PTF | Comparaison de leurs états conservés à refaire | Vérifier Permissions/Consulter, menu utile et association/confirmation PTF ; changement local de rôle, accès et désactivation exclus car retirés |
| Références Rôles, création/restauration et en-tête identifiant | Hors du réaudit complet des écrans Utilisateurs/drawer | Vérifier seulement l’impact des libellés et composants partagés ; seul l’en-tête de `role-header-role-id.png` s’applique |

Candidat audité : `b71a35fb`, code applicatif inchangé. Commande de capture :
`node /tmp/s5-audit-browser.mjs`, Vite local sur 5183, API simulée, aucune donnée
persistante. Captures `/tmp/s5-audit-{empty,filtered,no-results,inherited}.png`,
`/tmp/s5-review-admin-drawer.png` et `/tmp/s5-users-*.png` : preuves locales temporaires,
pas une recette serveur. Le script confirme les interactions, la comparaison est
une inspection distincte des images. Les vérifications de code de ce passage sont
limitées aux documents/skills ; aucune suite runtime applicative nécessaire.

**Critères de clôture de la correction future.** Comparer directement les états
conservés ci-dessus après correction (incluant les retraits approuvés), vérifier
l’absence des anciens contrôles plutôt que tester leurs anciens parcours. Contrôler navigation
clavier, focus, noms accessibles, sélection sans dépendre seulement de la couleur,
texte long et mobile. Réutiliser les tests ciblés Access/UserPermissions et les
contrôles de libellés/catalogue affectés ; vérifier les autres consommateurs du
modal uniquement si leur variante change. Une revue indépendante sans édition
inspecte diff, exigences et captures ; l’implémenteur corrige les constats puis
renvoie le même candidat au réviseur. Pas de clôture visuelle avec états pertinents
non vérifiés ; pas de revendication de recette client ou de readiness production.

**Revue senior UX indépendante du plan.** Périmètre, hiérarchie, états et
préservation métier réinspectés sans édition par le réviseur ; aucun blocage.
Les précisions sur la consultation Admin et son accès désactivé sont intégrées.
Validation des deux skills par `quick_validate.py` : succès ; contrôle du diff
et des références locales : succès. Il reste à implémenter puis comparer le résultat.

##### S5 étape 3 — revue intégrée, 30 décembre

Autorisation « review changes … when ready go for next » ; étape 2 commitée dans
`f5f3bb78`. Périmètre : vérifier les parcours existants via l’API publique de gestion
des permissions, la conservation des exceptions à la restauration, les conflits
concurrents et les frontières protégées. Réutiliser les scénarios S1–S4 : leur helper
accorde maintenant les exceptions par l’API, au lieu d’écrire directement en base.
Ajouter uniquement le scénario concurrent manquant et les assertions de restauration
utiles. Aucun nouvel écran, catalogue, contrat métier ou raccordement SSO.
Vérification : PostgreSQL jetable, scénarios permissions/lecteurs/documents/rôles,
UI ciblée, rendu desktop/mobile/clavier/reflow ; revue indépendante finale.

Résultats locaux, candidat applicatif `f5f3bb78` inchangé et tests du manifeste
`/tmp/s5-integrated-candidate.sha256`, SHA-256 `a47e85b8bf277da3622b491ca70433a4da5928821596c696d9050ff2c59df4c5`.
Migration 0068 inchangée : `719a3b33dc8220b7e802adbc9cdf8c8241838224792e09b22af726ec8937ada6`.
- `TEST_DATABASE_URL=… .venv/bin/pytest -q tests/webapi/test_roles.py
  tests/webapi/test_user_permissions.py tests/webapi/test_programming_permissions.py
  tests/webapi/test_execution_permissions.py tests/webapi/test_document_permissions.py
  tests/webapi/test_reader_permissions.py tests/webapi/test_split_permissions.py
  tests/auth/permissions/test_user_migration.py` : **36 réussites, 3 échecs,
  1 erreur de préparation**, `/tmp/s5-integrated-backend.log` (391,40 s).
- Deux longs parcours financiers dépassaient le quota de requêtes de leur IP
  synthétique commune après passage des grants par API. Le premier ajustement
  d’`auth.policy` était inefficace : le middleware conserve la politique chargée
  à la construction. La fixture locale au module configure maintenant son fichier
  temporaire avant création de l’app ; limites de production/auth inchangées.
  Le test de retrait de document attend désormais l’action indépendante de
  téléchargement conservée. Le timeout de migration provenait du délai SQL de
  3 secondes ; aucun délai applicatif n’a été modifié.
- Rerun des quatre cas affectés : **2 réussites, 2 échecs** (ancienne correction
  de quota inefficace), `/tmp/s5-integrated-rerun.log`. Document et migration passent.
  Une collecte suivante a échoué sur une faute d’import de la fixture, corrigée.
  Rerun final du module financier : **6 réussites, 1 erreur de préparation SQL**,
  `/tmp/s5-integrated-finance-final.log`. Rerun du dernier parcours
  `test_financial_only_responsible_can_handle_repayment_after_closure` : **1 réussite**,
  `/tmp/s5-integrated-repayment-final.log` (14,70 s). Tous les cas initialement
  en échec/erreur passent leurs reruns ciblés ; le run complet reste rapporté
  avec ses échecs, sans le requalifier en réussite globale.
- Concurrence/restauration ciblées : **2 réussites**,
  `/tmp/s5-integrated-concurrency.log`. Une écriture concurrente gagne, l’autre
  reçoit 409 ; un seul audit, droits effectifs cohérents. Un brouillon individuel
  antérieur à une modification des permissions du rôle est refusé. La restauration garde les choix
  Autoriser et Refuser de deux comptes du même rôle.
- Les downgrades de ces parcours refusent désormais au garde-fou **0068**, car les
  écritures API avancent les versions d’exceptions. Ils ne revendiquent pas un
  passage jusqu’aux garde-fous historiques 0063/0064.
- `npm run test:unit -- src/pages/Access/access.test.jsx
  src/pages/Access/user-permissions.test.jsx src/pages/Access/roles.test.jsx
  src/pages/Access/PartnerLinkModal.test.jsx src/pages/Profile/ProfileView.test.jsx` :
  **37 réussites**, `/tmp/s5-integrated-ui.log`. `npm run build` réussit,
  `/tmp/s5-integrated-build.log`. Ruff contrôle/format et diff --check réussissent.
- Desktop/mobile et clavier : `/tmp/s5-users-browser.mjs`. Le premier essai de
  zoom CSS n’est **pas** retenu comme preuve de zoom navigateur. Vérification native
  Chromium par `chrome.tabs.setZoom(2)` dans un profil/extension temporaires :
  `/tmp/s5-integrated-native-zoom.mjs`, log du même nom ; viewport CSS 924×437,
  DPR 2. En-tête et boutons contenus dans le viewport, choix et focus clavier
  vérifiés ; capture `/tmp/s5-users-native-zoom200.png` inspectée indépendamment.
  API navigateur simulée ; API métier vérifiée sur PostgreSQL jetable. Pas de
  parcours navigateur connecté complet, recette humaine, SSO externe ou déploiement.

Les deux réviseurs indépendants ont clos leurs constats après inspection du
candidat final et des reruns. **S5 étape 3 terminée localement** ; les changements
de cette étape portent uniquement sur les tests et les guides. Aucun raccordement
SSO ni déploiement. La suite reste S6 sur `preprod` dans la session dédiée.
Leçon pour les prochains parcours : changer les permissions par l’API expose aussi
les quotas d’accès ; configurer les fixtures isolées avant création de l’application,
sans changer les protections de production ni confondre quota et autorisation.

##### S5 étape 2 — Utilisateurs et exceptions, 30 décembre

L’autorisation « ok start » ouvre cette étape uniquement. Livraison UI/API : filtres
source/admission, invitations et affectations au catalogue actif, consultation et
exceptions individuelles, aperçu des droits calculé par le serveur, liaison PTF via
le modal approuvé. Le compte garde un rôle ; les exceptions ne modifient ni son
profil ni ses limites. Les changements de rôle effacent les exceptions et les
consignent avec les noms lisibles ; les changements de permissions seuls conservent
la session et prennent effet dès la requête suivante. Les comptes SSO restent
gérés par Keycloak pour identité, admission, affectation et cycle de vie ; leurs
exceptions et leur périmètre partenaire sont locaux. Aucun raccordement externe.

Migration `0068_user_permissions` : retrait de la contrainte de rôles fixes au
profit de la FK existante, liaison partenaire contrôlée par profil et immuable,
version des exceptions distincte de la version de sécurité du compte. Le downgrade
refuse de perdre des affectations personnalisées ou des versions de permissions.
Le profil de référence remplace les comparaisons au rôle natif dans les lectures
protégées et les rappels ; noms de rôles personnalisés disponibles dans la session,
la liste et le profil personnel. Ces adaptations rendent l’affectation utilisable
sans nouvelle abstraction de permissions.

La revue a fait corriger : rappel des Agents personnalisés, audit de réaffectation,
cache des options partagé avec Rôles, profil personnel personnalisé, conservation
du brouillon après échec de rafraîchissement/aperçu, message de reprise, états vides
filtrés, erreurs des champs nom/prénom et retour du focus. Les rendus utilisent
les composants approuvés ; l’affichage mobile conserve les mots et le défilement
local du tableau, sans largeur fixe de cellule.

Restent hors de cette étape : **S5 étape 3**, revue intégrée des parcours S1–S4
(incluant restauration, concurrence et interactions complètes), puis SSO/recette
externe sur `preprod`. Les tests de contrats SSO locaux ne sont pas une connexion
Keycloak ni une validation de déploiement.

Preuves du candidat applicatif : manifeste `/tmp/s5-users-candidate.sha256`,
SHA-256 `2cc19dba7c4cb0729bdf4f726dcda2abf92212ac4398153815e268e59ed672d0`.
Migration 0068 : SHA-256
`719a3b33dc8220b7e802adbc9cdf8c8241838224792e09b22af726ec8937ada6`.

- PostgreSQL 14 jetable, fixture `TEST_DATABASE_URL` ; chaque test crée et détruit
  sa propre base. `pytest -q tests/webapi/test_user_permissions.py
  tests/auth/permissions/test_user_migration.py tests/auth/permissions/test_migration.py
  tests/auth/test_access.py tests/auth/test_application_access.py
  tests/partner_portal/test_disabled_access.py tests/webapi/test_reader_permissions.py`
  : **28 réussites, 22 échecs**, 313,93 s (`/tmp/s5-users-adjacent.log`). Les tests
  dédiés aux exceptions, invitation personnalisée, PTF, lecteurs copiés et migration
  passent ; aucune réussite globale de cette commande n’est revendiquée.
- Comparaison isolée avec `340d8b9f` par `git archive HEAD backend` :
  `pytest -q tests/auth/test_access.py --tb=short` donne **9 réussites, 16 échecs**
  (`/tmp/s5-users-access-baseline.log`). Le test d’invitation standard et
  `tests/auth/test_application_access.py` donnent **5 réussites, 4 échecs**
  (`/tmp/s5-users-baseline.log`). **19 des 22 identifiants d’échec reproduisent
  le commit précédent** : fixtures non provisionnées, ancien contrat de session
  ou ancienne migration. Aucun contrôle serveur n’a été affaibli pour les faire passer.
- Les trois échecs propres au candidat sont corrigés : première affectation garde
  une ancienne valeur de rôle `null` dans l’audit ; le test de liaison reconnaît
  désormais le message exact du trigger de profil. Rerun ciblé des contrats natifs,
  de ces trois cas et des quatre nouveaux tests API : **7 réussites, 3 échecs**
  (`/tmp/s5-users-contract-rerun.log`). Les trois cas corrigés passent. Les trois
  contrats natifs exposaient ensuite leur fixture sans environnement vérifié ;
  ils provisionnent maintenant explicitement leur base via le mécanisme existant.
  Dernier rerun `pytest -q tests/auth/test_access.py::test_each_business_role_accepts_and_authenticates_but_cannot_admin` :
  **3 réussites** (`/tmp/s5-users-native-contract.log`).
- `pytest -q tests/execution/test_reminders.py -k exact_due_cycle` : **2 réussites**
  native/copie, 18,22 s (`/tmp/s5-users-reminder-final.log`), après correction d’un
  contexte synthétique périmé. Run précédent de huit tests : 7 réussites, cette
  seule fixture en échec (`/tmp/s5-users-backend-final.log`). Les lecteurs copiés
  avaient aussi passé le run ciblé 5/5 (`/tmp/s5-users-readers.log`).
- `npm run test:unit -- src/pages/Access/access.test.jsx
  src/pages/Access/user-permissions.test.jsx src/pages/Access/roles.test.jsx
  src/pages/Access/PartnerLinkModal.test.jsx src/pages/Profile/ProfileView.test.jsx` :
  **35 réussites** (`/tmp/s5-users-ui-final.log`). Après correction de reprise de
  rafraîchissement et ajout de son scénario : rerun Access/drawer **25 réussites**
  (`/tmp/s5-users-ui-rerun.log`). Les premiers runs UI échouaient sur attentes
  anciennes et état offline de fixture ; ces résultats ne sont pas masqués.
- `node /tmp/s5-users-browser.mjs` : desktop 1849×961, mobile 360×800 et viewport
  924×480 ; drawer, reprise d’aperçu conservant les choix, focus du modal,
  invitation et hôte PTF. Style calculé de retour à la ligne vérifié. API simulée,
  aucune donnée persistante ; reflow étroit et non zoom natif 200 %.
- `npm run build`, Ruff contrôle/format, Prettier et diff --check réussissent.
  ESLint des fichiers touchés : zéro erreur, un avertissement préexistant dans
  AccessProvider. Mypy : **88 erreurs de référence**, aucune nouvelle ; pas de
  succès global du typage. Logs `/tmp/s5-users-{build,ruff,prettier,eslint,mypy}.log`.
- Revues indépendantes sécurité et UI, sans édition par les réviseurs : corrections
  réinspectées ; la revue UI a également comparé les captures finales. Revue locale
  seulement, sans recette client, lecteur d’écran, SSO externe ou déploiement.

Revue avant commit du 30 décembre : identifiants de rôles personnalisés remplacés
par leurs noms dans les projections d’audit et de fiche ; résultat de sauvegarde
incertain traité par rechargement explicite, sans perdre le brouillon ; titre du
drawer mobile corrigé. Les deux réviseurs indépendants ont clos leurs constats.
Candidat final : `/tmp/s5-users-reviewed-candidate.sha256`, SHA-256 `71c54b9c3764802e3a8920071ea41d3245b47de5ec6c533ead6a589d7b8c15cd`.
Migration 0068 inchangée. Vérifications ciblées finales :
- `pytest -q tests/reports/test_fiche.py::test_custom_reviewer_role_is_readable_in_history_and_exports` :
  **1 réussite**, `/tmp/s5-review-fiche-rerun.log`, après correction de la fixture de reconnexion.
- Le contrôle adjacent `test_closed_activity_fiche_contains_authoritative_history_and_is_audited`
  échoue sur `reversement_approval_required`, reproduit à l’identique sur `340d8b9f`
  (`/tmp/s5-review-fiche-baseline.log`) ; aucune réussite globale revendiquée.
- `npm run test:unit -- src/pages/Access/user-permissions.test.jsx` : **3 réussites**,
  `/tmp/s5-review-ui-final.log`, incluant réponse perdue après commit serveur.
- `node /tmp/s5-users-browser.mjs` réussit ; nouvelle capture mobile inspectée.
  API simulée ; `npm run build` réussi, Ruff ciblé et `git diff --check` réussis.

##### S5 étape 1 — réalisation du 30 décembre

Le préalable de division est commité dans `5beadac6`. L’autorisation « go for next »
ouvre uniquement l’étape Rôles : liste et consultation, création vide/copie sans
écriture avant confirmation finale, configuration, impact, restauration native,
désactivation/réactivation des rôles personnalisés inutilisés. API et interface
réutilisent les contrôles existants ; Admin immuable, plafonds, dépendances,
exceptions conservées, audit atomique et conflits de version restent obligatoires.
Migration `0067_role_administration` ajoute nom, clé annuaire stable, date et version.
Le rôle technique apparaît seulement dans l’en-tête des permissions. La confirmation
partagée remplace aussi celle du modal PTF préparé, sans ouvrir son API.

Restent à l’étape 2 : Utilisateurs, filtres source/accès, exceptions, invitation et
affectation personnalisée, API de liaison PTF. L’ancienne contrainte d’affectation
`auth_user_role_check` reste intentionnellement présente ; ne pas la supprimer pour
faire passer une fixture. Le scénario de désactivation d’un rôle personnalisé déjà
affecté sera vérifié après ouverture des affectations à l’étape 2. Le contrôle serveur
est présent, mais cette interaction n’est pas revendiquée comme vérifiée ici.
Étape 3 intégrée, S6 et déploiement restent hors de cette autorisation.

Les revues indépendantes ont fait corriger la reprise d’une copie périmée (version
source rafraîchie sans perdre les choix), les erreurs de dépendance masquées par la
recherche, l’ordre de pagination, et la protection du downgrade. La comparaison
rendue a corrigé la largeur du champ de recherche et la typographie locale. Le
catalogue étendu et les composants/tokens existants priment sur les données fictives
des références. Les captures navigateur utilisent une API simulée et aucun compte
persistant ; elles ne constituent pas une recette client.

Preuves du candidat et limites :
Candidat applicatif : manifeste `/tmp/s5-roles-candidate.sha256`, SHA-256
`7e91a91331576666f7271a474afd7f54855ddc6544bf47697988b0034bb83718`.
Migration 0067 testée : SHA-256
`d0e206527bcc5da0362b8744cf90ac6ab7970f407f779f0196096fdc64e04abe`.

- Dernier candidat : `pytest -q tests/webapi/test_roles.py tests/auth/permissions/test_migration.py`
  — 6 réussites en 72,97 s (`/tmp/s5-backend-candidate.log`), dont compatibilité
  schéma/métadonnées, roundtrip et refus de perte de données. Deux avertissements
  existants : TestClient/httpx et cycle de clés étrangères dans compare_metadata.
- Run antérieur `pytest -q tests/webapi/test_roles.py` : 4 réussites, une fixture invalide ;
  le scénario de comptages/ordre corrigé passe son rerun ciblé (1 réussite).
- `pytest -q tests/webapi/test_roles.py tests/auth/permissions/test_split_migration.py` :
  5 réussites et la même ancienne fixture invalide ; le test de migration 0066 passe.
  Le roundtrip 0066→0067 et le refus de downgrade destructif passent dans la suite Rôles.
- Contrôle migration/métadonnées : 1 réussite (`/tmp/s5-migration.log`).
- `npm run test:unit -- src/pages/Access/roles.test.jsx src/pages/Access/PartnerLinkModal.test.jsx src/pages/Access/access.test.jsx` :
  30 réussites ; création réellement visible en liste, dépendance filtrée et copie
  périmée couvertes. `npm run build` et ESLint des fichiers touchés réussissent.
- `node /tmp/s5-browser.mjs` : desktop 1849×961, mobile 360×800, modal, restauration,
  recherche, Escape/retour du focus et reflow 924×480 équivalent 200 %, sans erreur JS.
  Ce dernier contrôle n’est pas une simulation du zoom natif du navigateur.
- `.venv/bin/mypy` : 88 erreurs de référence, aucune nouvelle après correction
  des annotations et du mapping ORM ; pas de succès global du typage.
- Ruff contrôle/format, Prettier des nouveaux composants, ESLint et diff --check
  réussissent. Les deux revues indépendantes ont réinspecté les corrections et
  les rendus sans nouveau défaut ; clôture après contrôle du résultat final ci-dessus.
- Les leçons existantes couvrent déjà les fixtures et la vérification rendue ; pas
  de nouvelle règle générale. Aucune suite globale ni acceptation externe revendiquée.

Les nouvelles listes suivent le contrat cursor 60/100. La liste comptes actuelle
est page/size : ne pas convertir silencieusement son contrat pour copier le visuel.
Présenter toute migration nécessaire avant exécution. Réutiliser RestClient/Query,
les contrôles serveur et les composants ; pas de filtrage de la seule page chargée
ni d’évaluateur de droits parallèle côté interface. La division des permissions
est proposée comme un lot préalable à S5 ci-dessous, soumis à revue du contrat ;
elle n’est pas autorisée à l’implémentation par cette préparation documentaire.

Vérification de cette préparation : diff, références et revue documentaire ; pas
de suite runtime ni de comparaison avec une interface S5 encore absente.

##### Proposition de division des permissions — à approuver avant réalisation

**Principe.** Une permission représente une action métier complète, pas chaque
bouton. « Modifier » puis « Enregistrer » utilisent le même droit ; une commande
identique en liste et détail aussi. Recherche, filtre, pagination, annulation de
formulaire et ouverture de modal ne deviennent pas des permissions. En revanche,
consulter est une permission même sans CTA. Ce découpage conserve les workflows,
les étapes de revue et toutes les actions actuelles ; aucune nouvelle soumission
ou validation de réalisation n’est inventée à partir des captures.

**Catalogue exact proposé.** Les clés ci-dessous servent à la revue technique,
jamais de libellés affichés. Les droits conservés gardent leurs frontières et
restrictions ; les droits divisés héritent des plafonds de leur source. État
inspecté : `backend/app/auth/permissions.py` à `cc07d3e1`.

| Permission actuelle | Cible proposée et libellé humain |
| --- | --- |
| `business.read` | `partner.read` — Consulter les partenaires<br>`project.read` — Consulter les projets<br>`pta.read` — Consulter les PTA<br>`activity.read` — Consulter les activités et leur programmation<br>`execution.read` — Consulter les réalisations<br>`expense.read` — Consulter les dépenses<br>`finance.read` — Consulter les demandes et règlements financiers |
| `partner.manage` | `partner.create` — Créer un partenaire<br>`partner.edit` — Modifier un partenaire |
| `project.manage` | `project.create` — Créer un projet<br>`project.edit` — Modifier un projet |
| `project.close` | Conserver `project.close` — Clore un Projet |
| `pta.manage` | `pta.create` — Créer un PTA<br>`pta.edit` — Modifier un PTA |
| `category.create` | Conserver `category.create` — Créer une catégorie de tâche |
| `activity.create` | Conserver `activity.create` — Créer une activité ou fiche initiale |
| `activity.assign` | Conserver `activity.assign` — Gérer les responsables de l’activité |
| `planning.edit` | Conserver `planning.edit` — Saisir/corriger le plan et gérer tâches/sous-tâches |
| `planning.submit` | Conserver `planning.submit` — Soumettre le plan |
| `planning.amend` | Conserver `planning.amend` — Proposer/modifier une révision approuvée |
| `planning.transfer` | Conserver `planning.transfer` — Demander le transfert vers un PTA ultérieur |
| `planning.withdraw` | Conserver `planning.withdraw` — Demander le retrait d’une activité |
| `planning.cancel_request` | Conserver `planning.cancel_request` — Annuler une demande de modification/transfert/retrait |
| `planning.prevalidate` | Conserver `planning.prevalidate` — Prévalider la programmation et ses demandes |
| `planning.return_first` | Conserver `planning.return_first` — Retourner la programmation au premier examen |
| `planning.approve` | Conserver `planning.approve` — Valider définitivement la programmation et ses demandes |
| `planning.return_final` | Conserver `planning.return_final` — Retourner la programmation à l’examen final |
| `execution.progress` | Conserver `execution.progress` — Enregistrer l’avancement physique |
| `expense.record` | `expense.record` — Enregistrer une dépense<br>`expense.correct` — Corriger une dépense non figée |
| `expense.correction_propose` | `expense_correction.edit` — Préparer une correction financière examinée<br>`expense_correction.submit` — Soumettre cette correction |
| `funding.request` | Conserver `funding.request` — Demander un financement complémentaire |
| `disbursement.request` | Conserver `disbursement.request` — Demander un décaissement |
| `transfer.request` | Conserver `transfer.request` — Demander un virement |
| `transfer.declare` | Conserver `transfer.declare` — Déclarer le virement externe |
| `transfer.correct_declaration` | Conserver `transfer.correct_declaration` — Corriger date/note de virement |
| `repayment.request` | Conserver `repayment.request` — Demander le Reversement calculé |
| `repayment.declare` | Conserver `repayment.declare` — Déclarer le Reversement externe |
| `repayment.correct_declaration` | Conserver `repayment.correct_declaration` — Corriger date/note de Reversement |
| `zero_spending.declare` | Conserver `zero_spending.declare` — Soumettre une déclaration de dépense nulle |
| `finance.cancel_request` | `funding.cancel_request` — Annuler : financement complémentaire<br>`disbursement.cancel_request` — Annuler : décaissement<br>`transfer.cancel_request` — Annuler : virement<br>`repayment.cancel_request` — Annuler : reversement<br>`zero_spending.cancel_request` — Annuler : dépense nulle<br>`expense_correction.cancel_request` — Annuler : correction financière |
| `activity.close` | Conserver `activity.close` — Clore l’activité |
| `document.read` | `document.read` — Consulter la liste et les informations des pièces<br>`document.download` — Ouvrir ou télécharger le contenu d’une pièce |
| `document.upload` | Conserver `document.upload` — Ajouter une pièce ou correction documentaire |
| `document.withdraw_own` | Conserver `document.withdraw_own` — Retirer sa propre pièce |
| `document.withdraw_any` | Conserver `document.withdraw_any` — Retirer une pièce autorisée de tout auteur |
| `history.activity_read` | Conserver `history.activity_read` — Consulter l’historique métier interne du dossier |
| `history.business_global` | `history.business_global` — Consulter l’historique métier global autorisé<br>`history.business_export` — Exporter cet historique |
| `business.export` | `pta.export` — Exporter un PTA / rapport annuel<br>`activity.export` — Exporter une fiche activité |
| `dashboard.read` | `dashboard.execution_read` — Consulter les synthèses de programmation et réalisation<br>`dashboard.finance_read` — Consulter les synthèses financières |
| `accounts.read` | Conserver `accounts.read` — Consulter les comptes sans secrets |
| `accounts.manage` | Conserver `accounts.manage` — Inviter/gérer les comptes standard et leur admission/rôle |
| `roles.manage` | Conserver `roles.manage` — Créer/configurer/restaurer/désactiver les rôles éligibles |
| `permissions.manage` | Conserver `permissions.manage` — Gérer les exceptions standard/SSO |
| `accounts.link_partner` | Conserver `accounts.link_partner` — Rattacher le compte PTF à son organisme |
| `history.administration_read` | `history.administration_read` — Consulter l’historique administratif<br>`history.administration_export` — Exporter cet historique |
| `funding.prevalidate` | Conserver `funding.prevalidate` — Prévalider : financement complémentaire |
| `funding.return_first` | Conserver `funding.return_first` — Retourner au premier examen : financement complémentaire |
| `funding.approve` | Conserver `funding.approve` — Valider définitivement : financement complémentaire |
| `funding.return_final` | Conserver `funding.return_final` — Retourner à l’examen final : financement complémentaire |
| `disbursement.prevalidate` | Conserver `disbursement.prevalidate` — Prévalider : décaissement |
| `disbursement.return_first` | Conserver `disbursement.return_first` — Retourner au premier examen : décaissement |
| `disbursement.approve` | Conserver `disbursement.approve` — Valider définitivement : décaissement |
| `disbursement.return_final` | Conserver `disbursement.return_final` — Retourner à l’examen final : décaissement |
| `transfer.prevalidate` | Conserver `transfer.prevalidate` — Prévalider : virement |
| `transfer.return_first` | Conserver `transfer.return_first` — Retourner au premier examen : virement |
| `transfer.approve` | Conserver `transfer.approve` — Valider définitivement : virement |
| `transfer.return_final` | Conserver `transfer.return_final` — Retourner à l’examen final : virement |
| `repayment.prevalidate` | Conserver `repayment.prevalidate` — Prévalider : reversement |
| `repayment.return_first` | Conserver `repayment.return_first` — Retourner au premier examen : reversement |
| `repayment.approve` | Conserver `repayment.approve` — Valider définitivement : reversement |
| `repayment.return_final` | Conserver `repayment.return_final` — Retourner à l’examen final : reversement |
| `zero_spending.prevalidate` | Conserver `zero_spending.prevalidate` — Prévalider : dépense nulle |
| `zero_spending.return_first` | Conserver `zero_spending.return_first` — Retourner au premier examen : dépense nulle |
| `zero_spending.approve` | Conserver `zero_spending.approve` — Valider définitivement : dépense nulle |
| `zero_spending.return_final` | Conserver `zero_spending.return_final` — Retourner à l’examen final : dépense nulle |
| `expense_correction.prevalidate` | Conserver `expense_correction.prevalidate` — Prévalider : correction de dépense |
| `expense_correction.return_first` | Conserver `expense_correction.return_first` — Retourner au premier examen : correction de dépense |
| `expense_correction.approve` | Conserver `expense_correction.approve` — Valider définitivement : correction de dépense |
| `expense_correction.return_final` | Conserver `expense_correction.return_final` — Retourner à l’examen final : correction de dépense |

Le catalogue courant contient 70 permissions ; cette proposition en
contient 91. Les permissions administratives restent réservées/protégées,
jamais proposées à un rôle métier depuis zéro. Le découpage de l’historique
administratif conserve la lecture/export GS et l’autorité Admin immuable.

**Regroupement visible par module, indépendant des clés techniques.**

- Partenaires : partner.* ; Projets : project.* ; PTA : pta.*.
- Programmation : activity.read/create/assign, category.create et planning.*,
  y compris les quatre décisions de revue (pas de modules « Prévalidation » et
  « Validation » séparés). activity.close reste dans Réalisation.
- Réalisation : execution.*, activity.close ; Dépenses : expense.* et
  expense_correction.* (préparation, soumission, annulation et quatre décisions).
- Demandes financières : finance.read puis sous-groupes Financement, Décaissements,
  Virements, Reversements et Dépense nulle, avec leurs commandes et décisions.
- Documents : document.* ; Historique : history.* dans les plafonds permis ;
  Tableau de bord : dashboard.* ; fiche exportable : activity.export dans Activités.
- Administration : accounts.*, roles.manage et permissions.manage, consultation
  des capacités protégées, pas des cases transférables aux rôles métier.

**Ce qui reste volontairement ensemble.** planning.edit couvre la saisie du plan
et ses tâches/sous-tâches ; planning.amend couvre la préparation d’une révision.
Les décisions de programmation gardent leurs variantes de demande existantes.
execution.progress couvre la saisie/correction de l’avancement. document.upload
couvre ajout/correction documentaire. Les formats PDF/Excel/CSV d’un même rapport
ne créent pas de permissions différentes. Les demandes financières soumises par
une seule commande restent une action, sans inventer de brouillon. Ces choix
évitent une permission par champ ou par bouton tout en séparant les commandes
indépendantes existantes. La création et correction de dépense sont distinguées
selon l’existence d’une déclaration, pas selon le montant zéro/non zéro.

**Dépendances et données croisées — contrat proposé.**

- project.read dépend de partner.read ; pta.read de project.read ; activity.read
  de pta.read. execution.read et finance.read dépendent de activity.read ;
  expense.read dépend de execution.read. Ce choix explicite conserve les chemins
  de navigation actuels ; consulter les ancêtres n’autorise pas leurs mutations.
- Les mutations Partenaire/Projet/PTA dépendent de la consultation du même module.
  category.create, activity.create/assign et planning.* dépendent d’activity.read
  (activity.create requiert donc la lecture du PTA via la chaîne). Les dépendances
  métier existantes comme planning.amend → planning.edit sont conservées.
- execution.progress dépend d’execution.read ; expense.record/correct dépendent
  d’expense.read. Les droits expense_correction.* dépendent d’expense.read et
  finance.read. Toutes les commandes et décisions des cinq autres familles
  (funding.*, disbursement.*, transfer.*, repayment.*, zero_spending.* de la table,
  y compris demande/déclaration, correction, annulation et quatre décisions de
  revue lorsqu’elles existent) dépendent de finance.read et expense.read. Ce choix
  permet de consulter le dossier financier sans détail des dépenses, mais exige
  la lecture de ces preuves avant d’agir dessus ; aucun nouveau bouton n’en découle.
  activity.close requiert
  execution.read, expense.read et finance.read pour lire le bilan de clôture.
- document.read dépend d’activity.read, puis de la lecture de son parent réel
  (programmation, réalisation ou demande financière) contrôlée par ressource.
  document.download dépend de document.read. Un aperçu transmet les octets : il
  requiert lui aussi document.download ; aucune promesse de « voir sans pouvoir
  enregistrer ». Upload garde les lectures du parent sans nouvelle dépendance à
  document.read ; retrait dépend de document.read comme aujourd’hui. Auteur,
  état et affectation restent contrôlés. La consultation seule montre les métadonnées
  autorisées, pas le fichier. Les règles de retrait/partenaire ne changent pas.
- Les historiques métier demandent activity.read puis filtrent chaque événement
  selon son module ; leurs exports demandent aussi la lecture correspondante.
  Admin garde sa projection immuable sans dépendance nouvelle aux pages métier.
  GS garde l’historique administratif ; OBS/PTF n’y accèdent pas.
- Les deux droits dashboard demandent respectivement execution.read et
  finance.read + expense.read. Chaque bloc/chiffre est calculé uniquement avec
  les lectures nécessaires, avant agrégation. Aucun indicateur nouveau.
- pta.export et activity.export demandent la lecture de leur cible et des sections
  obligatoires du rapport existant. Préserver les exclusions facultatives actuelles,
  notamment la fiche sans documents quand document.read est refusé et les limites
  d’historique : ne pas transformer ces exports actuellement possibles en refus.
  Pour une section obligatoire couverte par une nouvelle lecture, refuser si cette
  lecture manque plutôt que fabriquer un rapport trompeur. Les exports PTF gardent
  leur projection et leurs sections existantes, pas celles du rapport interne.
- Les projections mixtes Activity/PTA/Execution, historiques, notifications,
  exports et pièces doivent appliquer les nouvelles lectures avant sérialisation.
  Retirer finance.read ne doit pas laisser montants/détails de règlement dans un
  autre écran ou email. Masquer le bloc concerné, pas fabriquer des zéros ; le
  contrat API doit distinguer section interdite et section vide. Ce changement
  est inclus dans la proposition, pas une simple retouche de checkbox.
- Aucun grant implicite lors d’un clic. Si une dépendance manque, expliquer le
  droit requis dans la ligne ; l’Admin le sélectionne explicitement. Une exception
  Autoriser avec dépendance Refuser reste enregistrée mais non effective, avec
  motif lisible. Aucun bouton ne contourne affectation, auteur, étape ou plafond.

**Migration et compatibilité.**

1. Pour chaque droit source divisé, copier son grant vers tous ses descendants ;
   absence de grant reste absence. Reproduire chaque exception explicite Allow/
   Deny vers tous les descendants, y compris quand elle était redondante. Ne pas
   convertir en grants les droits seulement effectifs et ne pas inventer des
   exceptions héritées. Les clés conservées restent inchangées.
2. Recalculer les defaults natifs avec la même correspondance, préserver rôles,
   profils, admission, affectations et plafonds. La restauration utilise ensuite
   cette baseline migrée ; elle ne supprime pas les exceptions. Les audits passés
   conservent leurs anciennes clés, avec libellés historiques interprétables.
3. Attention aux dépendances ajoutées : une exception Allow ancienne pouvait
   être bloquée par business.read. Le nouveau graphe ne doit ni l’activer ni
   bloquer une action auparavant effective uniquement par migration. Comparer les
   résultats avant/après pour les combinaisons de grants/denials réelles et les
   dépendances, y compris l’exception Admin. Si une combinaison ne peut être
   conservée, revoir le graphe avant livraison plutôt qu’accorder des droits.
4. Effectuer migration et bascule des consommateurs ensemble, sans faire cohabiter
   ancien business.read comme passe-partout et nouveaux droits. Les contraintes
   sur clés, anciens clients et réponses de session doivent rester cohérents.
   Aucun cache durable ni double moteur d’autorisation à introduire.
5. Un rôle depuis zéro reste un rôle métier interne sans grants. Proposition
   minimale : utiliser en interne le profil opérationnel AGENT_SAISIE déjà
   compatible avec toutes les actions métier, sans ses defaults et sans exposer
   ce choix à l’Admin. Vérifier ses portées avant adoption ; aucune nouvelle
   catégorie visible. Les contrôles encore fondés sur les codes de rôle natifs
   doivent résoudre le profil de référence pour les rôles personnalisés avant
   leur ouverture (notamment portées GS/OBS/PTF et ajout documentaire) : une copie
   ne doit jamais perdre son plafond à cause d’un nouvel identifiant.
   Copie = profil source conservé, permissions indépendantes,
   limites GS/OBS/PTF inchangées, aucun modèle Admin.

**Autorisation et avancement — 30 décembre 2026.** Le découpage ci-dessus est
approuvé et implémenté comme lot distinct ; les écrans S5 ne sont pas commencés.
La migration `0066_action_permissions` porte le catalogue à 91 actions et copie
les décisions stockées sans inventer de grants ; elle refuse un downgrade qui
perdrait des choix divergents. API, notifications, sections/actions React et
projections des lectures mixtes utilisent les nouvelles clés. Les refus de
lecture masquent aussi les agrégats, pièces financières, corrections exposées
via la programmation et leur historique ; les finances restent consultables sans
lecture des réalisations. Les règles d’affectation, d’auteur et de validation
restent obligatoires.

La revue indépendante a fait corriger les pièces financières sans droit
documentaire, les corrections visibles par l’historique, l’accès financier seul,
les CTA d’export et le logo lors d’une création sans droit d’édition. Les contrôles affectés sont terminés. La revue indépendante finale a vérifié le
candidat, les hashes et les résultats : aucun constat bloquant restant pour ce
lot. Aucun déploiement ni acceptation utilisateur n’est revendiqué.

Preuves sur PostgreSQL 14 UTF-8 jetable, bases par test avec teardown, et Node :

- Depuis `backend`, `TEST_DATABASE_URL=<base jetable> .venv/bin/pytest -q
  tests/webapi/test_execution_permissions.py::test_expense_correction_is_independent_from_programming_permissions
  tests/webapi/ptas/test_permissions.py tests/webapi/test_split_permissions.py
  tests/auth/permissions/test_split_migration.py` : **7 réussis**. Migration neuve
  via les fixtures et montée depuis `0065`, choix explicites conservés, refus de
  downgrade destructif ; métadonnées/documents et finances isolés.
- Depuis `backend`, `TEST_DATABASE_URL=<base jetable> .venv/bin/pytest -q
  tests/auth/permissions tests/webapi/test_execution_permissions.py
  tests/webapi/test_reader_permissions.py tests/webapi/test_programming_permissions.py
  tests/planning/test_activity_list_projection.py tests/webapi/audit_history
  tests/webapi/audit_export` : **54 réussis**, deux avertissements (dépendance
  Starlette et comparaison Alembic). Après la dernière correction du contexte
  groupé, relance de `tests/webapi/test_execution_permissions.py::test_expense_correction_is_independent_from_programming_permissions
  tests/webapi/audit_history/test_groups.py` : **6 réussis**. Ces résultats sont
  des runs et relances ciblés, pas une suite globale du dépôt.
- Depuis `frontend`, `npm run test:unit -- src/pages/AuditHistory
  src/pages/Partners src/pages/Execution src/pages/Dashboard
  src/pages/Planning/pages/planning-projects-ptas.test.jsx` : **131 réussis,
  4 ignorés** (exports PTA déjà masqués). Après les derniers ajustements des
  lectures financières et du CTA PTF, `npm run test:unit --
  src/pages/Execution/execution-realization.test.jsx
  src/pages/PartnerPortal/partner-documents.test.jsx` : **29 réussis**, dont
  l’accès aux demandes sans lecture physique. Une fixture a été complétée pour
  la lecture des déclarations sans dépense ; les tentatives échouées précédentes
  ne constituent pas une preuve finale.
- `npm run build` réussit (avertissement de taille du bundle conservé).
  Ruff contrôle/format et ESLint des fichiers modifiés réussissent.
- `.venv/bin/mypy` : **88 erreurs préexistantes**, contre 89 sur l’archive de
  `cc07d3e1`, aucune nouvelle erreur après comparaison sans numéros de ligne.
  Le contrôle global n’est donc pas vert.
- La suite dashboard/historique intermédiaire a **30 réussites et 4 échecs** :
  les refus PTA et corrections sont corrigés et retestés ; les deux tests
  `test_dashboard_finance_uses_current_pta_execution_and_settlement_facts` et
  `test_dashboard_attention_follows_existing_planning_review_roles` échouent
  identiquement sur `cc07d3e1` (approbation de reversement manquante dans la
  fixture et réviseur inéligible). Ils restent des limites connues hors lot.
- Le premier run large permissions a été perturbé par un disque plein et la
  chute du PostgreSQL temporaire (**30 réussites, 1 échec, 5 erreurs**). Il n’est
  pas présenté comme une suite réussie ; le mauvais chemin documentaire a été
  corrigé et les parcours affectés sont rejoués sur le cluster rétabli.

Migration vérifiée, SHA-256 :
`78cceeff1a7be037e212254e4fbb14ebef5d0d5669441b3b01d1c3a59b5f5f0f`.
Candidat initial source/test vérifié : manifeste `/tmp/split-final-candidate.sha256`
(98 fichiers backend/frontend modifiés ou nouveaux, triés, une ligne SHA-256 et
chemin par fichier), empreinte du manifeste
`b2e358d25775f6c0f7e52597ac73b4d72429d67e33cf9a250c30f905f70cc506`.
Prettier des sources UI modifiées, `git diff --check` et liens locaux des guides
modifiés vérifiés. Aucun parcours navigateur connecté ni recette client n’a été
réalisé pour ce lot ; les quatre tests d’export masqués restent ignorés.

**Revue complémentaire demandée — 30 décembre 2026.** Cinq constats corrigés :
le total des révisions paginées utilise uniquement les événements autorisés ;
les filtres d’état et résumés PTA utilisent la même projection que le détail
lorsque les corrections financières sont masquées ; les métadonnées PTA restent
lisibles sans exposer les résumés/agents des activités interdites ; la navigation
Projet/PTA et les requêtes enfants suivent leurs propres droits (y compris
l’attente de chargement) ; le filtre des agents reste disponible en lecture
financière seule. Le contexte PTA renvoie `summary` et `approved_plan` à `null`
sans lecture des activités. Aucun changement du périmètre PTF n’était nécessaire.
Les deux revues indépendantes, exigences et standards, ont clos leurs constats
après inspection des corrections et preuves, sans blocage restant.

Preuves complémentaires sur le candidat corrigé, sans assimiler une relance
ciblée à une suite globale réussie :

- Depuis `backend`, `TEST_DATABASE_URL=<base jetable> .venv/bin/pytest -q
  tests/webapi/test_execution_permissions.py::test_expense_correction_is_independent_from_programming_permissions
  tests/webapi/test_split_permissions.py tests/webapi/ptas
  tests/planning/test_activity_list_projection.py` : **10 réussis, 1 échec de
  fixture** (`placement_year` absent de la projection de préparation). Après
  correction de la fixture, relance du premier test seul : **1 réussi**,
  couvrant aussi les compteurs, filtres et résumés masqués.
- Depuis `backend`, `TEST_DATABASE_URL=<base jetable> .venv/bin/pytest -q
  tests/webapi/test_reader_permissions.py` : **6 réussis**, un avertissement
  de dépendance Starlette. Les portées GS/Observateur/PTF restent vérifiées.
- Depuis `frontend`, `npm run test:unit --
  src/pages/Planning/pages/planning-projects-ptas.test.jsx
  src/pages/Planning/pages/pta-metadata.test.jsx src/context/AccessProvider.test.jsx` :
  **62 réussis, 2 échecs, 4 ignorés**. Les deux cas `denied Project reads`
  (403/404) échouent aussi sur l’archive de `cc07d3e1` ; ils restent hors lot.
  Les deux nouveaux parcours sans lecture d’activité réussissent également
  dans une relance ciblée (`-t 'without activity access'`, 38 cas non sélectionnés).
- `npm run build`, Ruff contrôle/format, ESLint et Prettier des fichiers
  modifiés réussissent. `.venv/bin/mypy` reste à **88 erreurs**, aucune nouvelle
  par comparaison avec les 89 diagnostics du HEAD sans numéros de ligne.

Candidat corrigé : manifeste `/tmp/split-review-candidate.sha256`, **102 fichiers**
source/test backend/frontend, même méthode que ci-dessus ; SHA-256 du manifeste
`ac2e8f6c10cd17e369258ddbc09e67779b79909bc893ff7178aedac4efc1cc3f`.
La migration est inchangée ; sa preuve de compatibilité ci-dessus reste applicable.

La leçon utile pour S5 : afficher séparément les permissions ne suffit pas ; les
réponses composites et les contrôles de navigation doivent suivre les mêmes
lectures autorisées. Les formulaires S5 se brancheront sur ce catalogue, sans
réintroduire les anciennes clés regroupées.

**Ordre et preuves proposés.** Réaliser le découpage comme lot distinct avant
les formulaires S5 pour éviter de livrer puis remanier les cases. Son approbation
porte sur catalogue/dépendances/projections ; pas sur une refonte des workflows.
Seams : auth/permissions et authorization (évaluateur + prédicat SQL), modèles/
migration ; query et controllers Partenaires/Projets/PTA/Activity/Execution/Finance/
Documents/Audit ; rapports internes/PTF, dashboard et notifications ; allowed_actions,
helpers de navigation et lectures React. Réutiliser les seams S1–S4.

Vérifier sur PostgreSQL jetable migration neuve et depuis 0065, grants et exceptions
avant/après, refus API direct, protections et affectations, droits de création/
correction distincts, lectures mixtes et octets des pièces, agrégats/exports/email,
parcours après changement sans reconnexion. Les anciennes assertions S1–S4 sont
adaptées aux nouvelles clés avec conservation des résultats métier, pas remplacées
par tests de cases cochées. L’Admin S5 doit ensuite démontrer ces résultats via
l’interface. Revue indépendante du lot puis de S5 ; preuves du candidat ci-dessus.

#### S6 — Keycloak et clôture du cycle

- Reprendre sélectivement le scaffold `preprod`, réconcilier migrations et
  identité, raccorder l’adaptateur réel. Vérifier admission/refus/attente, compte
  provisionné sans conversion, rôle unique et dynamique, exceptions locales,
  retrait externe, refresh/silent SSO/logout et reprise des travaux affectés.
- **Point de contrôle local** : tests de contrat du fournisseur, cookies/CSRF,
  absence de liaison email, custom rôle sans déploiement, rôle retiré versus panne,
  migration du candidat et non-régression standard. Il peut être revu sans accès
  Ministère, mais ne ferme ni l’essai réel SSO ni cette slice entière.
- **Point de contrôle DSI** : parcours sur environnement autorisé avec claims et
  comptes réels de test, délai mesuré de retrait d’accès et critères contractuels
  ci-dessous. Si un apport DSI manque, consigner précisément le blocage ; conserver
  la distinction « implémentation locale vérifiée / recette externe en attente ».
  Aucun accès fournisseur ou déploiement n’est implicitement autorisé ici.
- Consolider les preuves déjà acquises, vérifier les interactions standard/SSO
  de bout en bout et les migrations du candidat final, finaliser les guides DSI/
  utilisateur et la recette. Ne pas reporter à cette slice la documentation
  des API/data ni les tests spécifiques des slices précédentes.

**Travaux préparables en parallèle, sans nouvelle slice.** La préparation des
captures/prototype HTML des écrans Utilisateurs, Rôles, Exceptions et du modal PTF
peut avancer pendant S1–S3 après autorisation dédiée ; leur validation précède
leur réalisation en S4/S5. Cette revue ne produit aucun prototype. Rassembler les
entrées DSI documentées peut aussi avancer avant S6 sans raccorder le service.
L’exécution recommandée reste S1 → S2 → S3 → S4 → S5 → S6 ; ne pas paralléliser
les migrations ou les modifications des mêmes helpers d’autorisation.

**Contrat de clôture commun.** Chaque slice comprend ses migrations nécessaires,
contrats API/data, contrôles serveur, interface concernée, audit, documentation
et vérifications ciblées ; elle met à jour ce plan avec état et travail restant.
Le périmètre préparatoire de S1–S4 est explicite ci-dessus. Conserver des commits
cohérents, sans compter les commits comme de nouvelles slices. Une autorisation
porte sur la slice nommée ; sa fin n’autorise pas la suivante.

Chaque slice se termine par un agent de revue indépendant qui n’a pas implémenté
le changement et n’édite pas ses propres constats. Après correction, retourner
le candidat au même réviseur. Consigner commandes, résultats, skips/interruption
et source/artefact exact ; migrations sur PostgreSQL jetable, tests API/transactions
et UI adaptés aux risques. Aucun ancien résultat ne devient une preuve du
candidat modifié. La revue ne vaut ni recette Ministère ni production.

La matrice de tests doit croiser source standard/SSO, admission absente/présente,
rôle absent/actif/inactif, droits hérités/autorisés/refusés, dépendances,
réaffectation/effacement/restauration, mutation concurrente, cache/session et
changement sans reconnexion. Inclure invitation en attente, conflit email sans
liaison, claims multiples/inconnus/malformés, perte autoritative de rôle versus
panne, custom rôle sans déploiement et suppression externe d’accès.

Côté métier : directe API et interface, identifiants devinés, listes/comptages/
recherches/exports/historique, deux Partenaires, documents d’amendement/retirés,
PTF non lié, création de fiche sans contribution puis contribution, auteurs
financiers, décisions distinctes, rôle changé, Reversement post-clôture et
emails préparés avant retrait de droit. Les scénarios standard restent valides
quand Keycloak est indisponible. Aucune donnée persistante de démonstration.

**Matrice de recette contractuelle.** Il s’agit de critères à prouver, pas de
résultats obtenus. « Local » signifie tests isolés/contrats et parcours navigateur ;
« DSI » signifie environnement réel autorisé et validation Ministère.

| Exigence | Résultat observable attendu | Slice | Preuve / dépendance |
| --- | --- | --- | --- |
| 1. Authentification professionnelle | Un compte professionnel entre via Keycloak et retrouve la portée SIGRE autorisée. | S6 | Local : callback/claims/session ; DSI : configuration, compte et parcours réel. |
| 2. Création de rôle | Un Admin crée un rôle personnalisé, profil/ID stables et droits initiaux explicites. | S1,S5 | Local : API, stockage et UI après visuels ; recette Admin. |
| 3. Modification de rôle | Un Admin modifie les grants éligibles ; les droits changent sans altérer profil/ID ni preuves. | S5 | Local : transaction/audit, concurrence et parcours utilisateur. |
| 4. Permission par action | Retirer une action masque la commande et refuse l’appel direct, sans modifier les autres droits. | S1–S5 | Local : chaque identifiant, dépendances et limites métier. |
| 5. Exception individuelle | Autoriser/Refuser prime sur rôle dans le plafond ; Selon le rôle retire l’exception. | S1,S5 | Local : persistance des choix redondants, affichage et résultat réel. |
| 6. Exception SSO | Une exception locale change l’action disponible sans changer le rôle affecté dans Keycloak. | S5–S6 | Local : contrat SSO ; DSI : compte provisionné et rôle externe inchangé. |
| 7. Catalogue commun | Deux comptes standard/SSO du même rôle, sans exception, ont les mêmes droits généraux. | S1,S6 | Local : même résolveur ; DSI : parcours SSO. Les portées/affectations restent distinctes. |
| 8. Rôle SSO personnalisé | DSI attribue l’ID créé dans SIGRE ; le prochain parcours le reconnaît sans déploiement. | S5–S6 | Local : mapping dynamique ; DSI : création/claims et essai réel. |
| 9. Préservation des capacités historiques | Après migration, les rôles natifs conservent leurs actions approuvées et restrictions, indépendamment de la conservation physique des preuves. | S1–S4,S6 | Local : migration neuve/prédécesseur et scénarios baseline sur données jetables ; aucun flux de conversion requis. |
| 10. Garde des Sceaux | GS consulte dossiers soumis, pièces, comptes et audit autorisés ; aucun brouillon, écriture ou email métier. | S4–S5 | Local : parcours/exports et API négative ; recette fonctionnelle Ministère. |
| 11. Traçabilité administrative | Création/grants/exceptions/effacement et changements SSO détectés montrent source et avant/après utiles. | S1–S6 | Local : atomicité, projection autorisée ; recette de lecture historique. |
| 12. Révocation | Retrait local agit à la requête suivante et bloque envoi métier ; retrait SSO agit au contrôle fournisseur selon délai mesuré. | S1–S6 | Local : cache/session/jobs ; DSI : retrait `sigre`, rôle et compte, refresh/logout et mesure réelle. |

Les tests de concurrence, appels directs, contraintes SQL, héritage, deux
Partenaires, preuves immuables et scénarios de panne sont des garde-fous internes
supplémentaires. Ils soutiennent la recette sans être présentés comme des clauses
contractuelles textuelles. Le catalogue final reliera exigences, cas et résultats
au candidat, séparant tests locaux et acceptation Ministère.

À la livraison, mettre à jour matrice fonctionnelle, guides Admin/utilisateur et
DSI, architecture, OpenAPI, dictionnaire des données, procédure SSO/rôles
personnalisés, migrations/exploitation et catalogue d’acceptation. Aujourd’hui,
ces documents ne doivent pas prétendre les fonctions livrées. Les essais DSI et
la recette Ministère restent distincts des tests locaux.

### G. Risques, dépendances et prochains pas

Pas de question métier supplémentaire après les deux confirmations : pas de
conversion ; compatibilité de toutes les actions métier pour les trois profils
opérationnels. Les choix techniques proposés restent à vérifier dans leurs lots.
Les principaux risques concrets sont contraintes SQL fixes, droits dispersés,
provenance documentaire insuffisante, migrations divergentes, invalidation de
session actuellement liée au rôle et destinataires métier fondés sur les rôles.

La DSI doit fournir/vérifier les claims réellement transmis (realm/client,
identifiant des rôles personnalisés, identité/email fiable), version/configuration
fournisseur et parcours enregistrés, callback, refresh/silent SSO/logout,
comportement/délai de révocation et comptes de test. Utiliser la configuration
documentée ; ne pas redemander les huit clés confirmées. Vérifier la conformité
au guide SSO MJL et l’acceptation du parcours backend confidentiel avec cookie,
sans exposer jetons/secret au navigateur. Aucun accès réel ni changement DSI
n’a lieu pendant cette révision. Les Authorization Services ne sont pas un blocage.

Après clôture de S3, prochain travail sous autorisation distincte : **S4**,
consultation protégée et documents. Les bilans S1–S3 ci-dessus distinguent les capacités livrées des parcours restants. Les visuels peuvent être préparés séparément avant
S4/S5. Aucun choix métier supplémentaire n’est nécessaire ; seules les preuves
techniques/visuelles et les entrées DSI décrites restent attendues. Le raccordement
réel est S6 dans le même cycle complet. La révision documentaire n’autorisait pas l’exécution ; S1 puis S2 ont été
autorisées séparément. La session SSO/déploiement sur `preprod` reste indépendante.

### Vérification du découpage en slices

28 décembre, revue limitée à cette demande : comparaison des trois documents
(plan, note SSO et statut) avec leur copie de début de tâche dans
`/tmp/sigre-plan-slices-before`, pour distinguer ces edits des changements déjà
présents dans le worktree. Diff/stat et statut inspectés ; `git diff --check`
réussi ; aucun lien local vers un fichier manquant. Aucun nouveau fichier,
prototype, changement applicatif, test runtime ou commit. Les preuves de la
révision stratégique précédente restent consignées ci-dessous séparément.

Les deux revues indépendantes (exigences et standards) sont terminées sans
constat bloquant restant. La revue du découpage vérifie les frontières API/UI, l’absence d’ouverture
partielle des grants, les migrations par propriétaire et les critères de sortie.
Les exigences métier ne changent pas. À cette revue, S1 était la prochaine slice à autoriser ;
les autres ne sont pas implicitement lancées par cette mise à jour du plan.

### Vérification documentaire de la révision stratégique précédente

28 décembre, comparaison à `a894f65e` : cinq guides modifiés seulement (présent
plan, règles métier, note SSO, sécurité et statut). `git diff --check` : réussi ;
`git diff --stat` et `git status --short` inspectés ; contrôle des liens locaux :
aucun fichier cible manquant. Aucun nouveau fichier créé ; dossier d’audit et
plan dashboard préexistants laissés inchangés. Aucune suite runtime exécutée,
car aucun comportement, migration ou composant n’a changé.

Revues indépendantes des exigences et de la cohérence/source terminées, avec
retour du candidat corrigé aux mêmes réviseurs : aucun constat bloquant restant.
Corrections intégrées : séquence SSO, catalogue par action, matrice de recette,
qualification F05, audit métier Admin, exclusion de l’Historique interne PTF et
retrait de tâches/sous-tâches sans inventer une suppression globale de brouillon.
Cette revue valide la cohérence du plan, pas l’implémentation, la recette ou la
production. Aucun commit, prototype ou raccordement n’a été effectué.

## Avancement et revue

Les entrées ci-dessous conservent les preuves historiques de chaque candidat.
Leur ancien ordre de travail et leurs autorisations ne remplacent pas la révision
A–G ci-dessus ; les fonctions restantes demeurent en pause.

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


### Revue avant commit de S1 — 28 décembre 2026

Comparaison du worktree à `a894f65e` : sources/tests S1, migration et guides
modifiés, y compris les décisions de plan déjà présentes avant l’implémentation.
Les deux documents locaux non versionnés (audit et dashboard) restent exclus.
Deux réviseurs indépendants ont réinspecté le candidat et les preuves : aucun
nouveau défaut runtime. Les mentions de pause périmées et les liens vers ces
fichiers exclus ont été corrigés. Contrôle final du diff et des références sur
le contenu destiné au commit ; pas de nouvelle suite runtime pour ces seules
corrections documentaires. Les résultats S1 ci-dessus restent ceux du candidat
applicatif inchangé. La possibilité d’avancer le SSO est une proposition discutée,
pas un changement du séquencement approuvé ni une autorisation de déploiement.

### Corrections de l’administration des rôles — 31 décembre 2026

Périmètre autorisé après recette UI : trois corrections, sans changement d’API,
identifiant de rôle, règle métier ou configuration de déploiement.

- Une création dont la réponse est incertaine conserve le brouillon et bloque
  une nouvelle soumission, même après modification de ses informations. Le
  message invite à consulter les rôles. Un refus de validation explicite reste
  corrigeable. Cette protection UI ne garantit pas l’unicité entre onglets ou
  nouvelles sessions ; une API idempotente reste une proposition distincte.
- Un échec temporaire du rechargement du rôle ou du catalogue conserve l’éditeur.
  Après conflit, les écritures restent bloquées jusqu’au rechargement réussi,
  annoncé comme remplaçant les modifications. Les refus d’accès restent appliqués.
  La création recharge aussi son catalogue pour permettre la reprise.
- Une soumission avec prérequis manquant révèle et focalise la permission concernée,
  en retirant le filtre de recherche si nécessaire. Aucun droit n’est ajouté
  automatiquement.

Candidat : arbre de travail sur `2fefe6c5`. Vérification locale : 12 parcours
Chromium contre FastAPI/PostgreSQL jetable réussis, dont les trois défauts
reproduits avant correction, sans erreur JavaScript capturée. Commande backend :
`.venv/bin/python -m pytest -p tests.conftest /tmp/test_permission_fixed.py -s -q --confcutdir=/tmp`,
avec base jetable fournie par `TEST_DATABASE_URL` ; résultats détaillés dans
`/tmp/permission-ui-fixed-results.json` (le succès du harnais seul ne suffit pas).
Frontend : `vitest run src/pages/Access/roles.test.jsx` : 7 réussis après correction
du test de reprise du catalogue. Le passage précédent incluant `access.test.jsx`
et `user-permissions.test.jsx` avait 32 réussis et ce test en échec ; les 26 tests
adjacents avaient réussi. ESLint des fichiers modifiés et `git diff --check` réussis.
Revue indépendante finale : aucun constat bloquant restant pour ces corrections.
La vérification mobile ciblée à 390 × 844 a aussi réussi : contrôle invalide focalisé
et prérequis dans la zone visible (`/tmp/permission-mobile-focus-results.json`,
2 assertions réussies). Empreinte SHA-256 du diff frontend testé :
`fd03daacb0452f80dd9c4f8df1bd048d1de35c7b50c775e3cec3ec2d71e4be43`.

Recette UI SSO distincte : `/tmp/test_sso_ui.py`, même commande pytest et base
jetable, déclenche Chromium sans simuler les réponses de l’application. Seul le
fournisseur est synthétique ; ses jetons signés sont vérifiés par le vrai client
OIDC. L’adresse de retour HTTP locale est une adaptation du harnais, pas une
configuration de déploiement. Le premier passage avait une mauvaise attente sur
le libellé du bouton SSO ; il n’est pas une preuve de réussite. Le passage corrigé
comptait 8 scénarios réussis et 1 échoué (déconnexion fournisseur). Le contrôle ciblé
avec attente de navigation a reproduit cet échec, confirmé indépendamment : réponse
204 privée de ses en-têtes par RestClient. Correction autorisée : conserver
l’enveloppe demandée pour 204, sans changer le `null` des appels ordinaires.
Le test de régression a échoué avant correction, puis les 49 tests ciblés ont réussi :
`vitest run src/helpers/RestClient/rest-client.test.js src/helpers/RestClient/rest-client-adapter.test.js src/pages/Auth/index.test.jsx src/App/sso-navigation.test.jsx`.
Le nouveau passage Chromium compte 9 scénarios réussis (`/tmp/sso-ui-results.json`,
`/tmp/sso-ui-fixed-run.log`), dont logout fournisseur et refus de navigation protégée
après logout. Revue indépendante : aucun constat bloquant. Les refus
GS/Observateur/PTF/personnalisé restent des limites attendues du mapper actuel,
pas des connexions réussies. Aucun compte client ni réglage Keycloak modifié.

L’intégration des rôles ne nécessite pas de nouvelle décision métier : ajouter
`sigre_gs`, `sigre_obs`, `sigre_ptf` et résoudre les identifiants des rôles
personnalisés actifs depuis le catalogue SIGRE. Conserver le refus des rôles
inconnus/inactifs ou multiples, les plafonds protégés, la portée partenaire,
l’effacement des exceptions lors d’un changement de rôle et la cohérence entre
callback et renouvellement. La DSI crée/affecte les clés correspondantes dans
Keycloak. Cette intégration reste distincte du correctif logout.

### Recette UI des demandes financières — 31 décembre 2026

Candidat : même arbre de travail sur `2fefe6c5`, incluant le correctif logout ;
aucun code financier modifié. Chromium utilise FastAPI et PostgreSQL jetable,
avec comptes et activités synthétiques supprimés en fin de passage. Les mutations
financières sont effectuées par l’interface ; les lectures API vérifient la
persistance. Commande : `.venv/bin/python -m pytest -p tests.conftest /tmp/test_finance_ui.py -s -q --confcutdir=/tmp`,
avec `TEST_DATABASE_URL` jetable. Le passage final (`/tmp/finance-ui-run6.log`,
`/tmp/finance-ui-results.json`) réussit les 7 scénarios, sans erreur JavaScript capturée :

- Montants nuls/hors plafond refusés, pièce dépassant 30 MiB refusée, création puis
  annulation motivée persistée.
- Retour du Superviseur avec motif obligatoire, motif consultable par l’Agent,
  nouvelle demande après retour.
- Décaissement partiel prévalidé et autorisé par deux intervenants distincts ;
  l’Agent ne dispose pas des actions de revue.
- Réponse de création perdue après enregistrement réel : interception attestée,
  récupération de la demande, une seule demande en attente et total final exact.
- Virement plafonné au reliquat d’un décaissement approuvé, puis les deux étapes
  de revue. Deux décaissements de 100 000 ne permettent pas de rattacher un
  virement de 200 000 à un seul d’entre eux.
- Confirmation du virement externe de 100 000 : date et confirmation explicite
  obligatoires, déclaration persistée après rechargement.
- Déclaration sans dépense à 390 px : absence de débordement horizontal, motif
  obligatoire, soumission et deux étapes de revue, état approuvé persisté sans
  décaissement artificiel. Capture examinée : `/tmp/finance-mobile.png`.

Les passages précédents ne sont pas déclarés réussis. Les attentes ont été
corrigées pour la récupération de demande et le plafond par décaissement.
L’audit ultérieur constate toutefois que les navigations directes et rechargements
systématiques contournent le parcours naturel : ils ne permettent pas d’exclure
un défaut de mise à jour de l’interface. L’attribution antérieure de tous ces
échecs au harnais était trop large.
Aucun défaut fonctionnel confirmé sur les parcours ci-dessus. Limites : règlement
partiel seulement ; reversement, financement complémentaire, clôture complète,
téléchargement d’une pièce valide et vraie configuration client restent à tester.
Observation UX mineure : la modale sans dépense répète son titre dans un surtitre
et un second titre ; simplification à prévoir, sans modifier ici l’interface.
La première revue a confirmé les résultats consignés. L’audit indépendant de la
fidélité des parcours a ensuite identifié des limites : résultats souvent vérifiés
par API plutôt que sur l’écran, sélection du premier élément à examiner, sélection
de fichier sans passer par le bouton et harnais qui ne propage pas les scénarios
en échec à son code de sortie. Le JSON du passage 6 confirme bien sept réussites,
mais celles-ci restent des contrôles d’intégration ciblés, pas une recette complète
d’usage réel. Ces limites doivent guider une future correction des tests.

### Corrections ciblées des tests rôles/permissions et SSO — 31 décembre 2026

Périmètre : tests uniquement sur `a79206a8` + modifications locales. Aucun
changement applicatif, de contrat API ou de configuration SSO. Application de
`skills/confidence-review-loop/SKILL.md` : inspection statique avant exécution,
correction de la couche responsable, puis contrôles ciblés et revue indépendante.

- Les parcours d’invitation, attribution locale de rôle et retrait local d’accès
  sont retirés : leurs boutons ont été supprimés par la décision SSO unique.
  Le parcours PTF actuel conserve sélection au clavier, focus de retour,
  confirmation séparée, annulation, reprise après refus 503, verrou pendant la
  requête et résultat visible dans la ligne sans rechargement, à 390 et 1280 px.
  Le serveur est simulé avec réponse 204 conforme ; cela ne prouve ni persistance
  réelle ni provisionnement Keycloak. Les contrôles API de refus restent en place.
- Les tests voisins conservent refus d’accès (`navigation-transitions.spec.js`,
  `access.test.jsx`), hors ligne/invalidation (`admin-presentation.spec.js`),
  cache (`auth.spec.js`) et maintien du workspace (`dashboard-profile.spec.js`).
  Les validations propres aux invitations retirées ne sont pas transposées
  artificiellement à d’autres formulaires. Les scénarios connectés qui dépendent
  d’un environnement isolé ne sont pas déclarés exécutés ici.
- La copie d’un rôle est modifiée avec succès puis les deux rôles sont relus ;
  un refus de permission PTF préserve le refus de téléchargement et sa version.
  Le compte SSO est créé directement dans le jeu de données, sans conversion
  interdite. Ce test ne vérifie pas la connexion des rôles PTF/personnalisés.
- Le test logout exige l’enveloppe HTTP demandée par l’appelant ; le parcours
  d’attente revient à la connexion ministère sans champs d’identifiants locaux.

Les premières exécutions ont révélé des attentes/fixtures anciennes : lien
sidebar renommé, endpoint d’historique groupé avec slash final, libellé du bouton
SSO seul, conversion de compte interdite et refus `409 account_ineligible` déjà
établi pour une modification locale du rôle SSO. Les tests sont alignés sur ces
contrats existants ; aucun comportement applicatif n’est modifié pour les faire
réussir. Le montage PostgreSQL temporaire a aussi nécessité UTF-8 et une URL
complète ; ces erreurs de préparation ne sont pas des défauts produit.

Vérification de ce candidat (aucune suite générale rejouée) :

- Frontend : `vitest run src/App/sso-navigation.test.jsx src/helpers/RestClient/rest-client-adapter.test.js`
  — 9 réussites ; build Vite réussi (avertissement de taille de bundle existant).
- Chromium : `playwright test e2e/auth/access.spec.js e2e/auth/admin-presentation.spec.js e2e/auth/application-access.spec.js e2e/auth/sso-waiting.spec.js --reporter=line`
  — premier passage : 7 réussites, 4 échecs, aucun skip. Après corrections, reprise
  ciblée des six scénarios concernés (`--grep 'links the intended|account and history|history shows|admitted ministry'`)
  — 5 réussites, 1 échec de fixture slash final. Dernière reprise uniquement
  `admin-presentation.spec.js --grep 'history shows'` — 1 réussite.
  Les cinq autres scénarios ont donc une dernière preuve ciblée réussie ; cela
  ne transforme pas le premier passage de onze tests en passage complet réussi.
  Artifacts : `/tmp/sigre-test-corrections-browser-final` et
  `/tmp/sigre-test-corrections-history-final`.
- Backend PostgreSQL 14 jetable :
  `pytest -q tests/webapi/test_roles.py::test_roles_pagination_copy_and_inactive_lifecycle tests/webapi/test_user_permissions.py::test_sso_exceptions_and_ptf_link_preserve_source_boundary`
  — copie réussie ; fixture/refus SSO échoué puis corrigé. Dernière reprise de
  `test_sso_exceptions_and_ptf_link_preserve_source_boundary` seule — 1 réussite.
  Journaux : `/tmp/sigre-test-corrections-backend-final.log` (1 réussite, 1 échec)
  et `/tmp/sigre-test-corrections-backend-ptf-final.log` (1 réussite).
  Les clusters temporaires sont arrêtés après chaque passage. Les migrations
  sont exécutées jusqu’à la tête pour ces tests, sans prétendre à une nouvelle
  validation de toutes les trajectoires de migration.
- ESLint/Prettier ciblés, Ruff/format ciblés et `git diff --check` vérifiés.

La revue indépendante a demandé de remplacer la réponse JSON simulée de liaison
PTF par le vrai contrat 204 ; correction appliquée et parcours rejoué avec succès.
Aucun défaut applicatif déduit des attentes anciennes. Les limites de mapping SSO,
la validation client/VM et l’audit financier restent hors de cette correction.
Leçons déjà intégrées au skill : relire contrat/fixture avant de modifier le produit,
préserver les contrôles utiles et ne rejouer que le périmètre affecté.

### Correction ciblée des tests de demandes financières — 31 décembre 2026

Premier lot accepté après l’audit des tests financiers, du cycle d’activité et de
l’exécution/clôture. Candidat : `cecca4ae` + modifications de
`frontend/src/pages/Execution/execution-finance.test.jsx`. Tests uniquement ;
aucun changement produit, API, SSO ou déploiement.

- Après prévalidation, la liste affiche « À valider » ; rouvrir la demande via
  « Consulter » montre cet état sans nouvelle action de prévalidation.
- Après refus puis reprise de l’annulation, la liste et la demande rouverte
  affichent « Annulée », sans nouvelle action d’annulation.
- La perte de réponse distingue absence d’enregistrement et enregistrement
  simulé réussi : le bouton reste bloqué pendant la réconciliation. Dans le
  second cas, la demande récupérée est consultable avec son observation, sans
  rechargement forcé ni seconde soumission (un seul POST).

Les premiers essais ont révélé des fixtures incomplètes (collections annexes),
un blocage simulé de toutes les lectures au lieu de la seule réconciliation et
une assertion de motif non affiché par les détails existants. Ces attentes ont
été corrigées sans changer l’application. Le motif saisi reste conservé après le refus ;
ce lot n’affirme pas vérifier son affichage dans l’historique.

Vérification ciblée, sans suite générale :

- `npx vitest run src/pages/Execution/execution-finance.test.jsx -t 'Agent submits finalized spending|uncertain virement submission'`
  — dernier passage : 3 réussites, 35 non sélectionnés ; journal
  `/tmp/financial-corrections-final.log`. Les passages précédents ont échoué
  sur les fixtures/attentes décrites ci-dessus ; le résultat ne vaut pas passage
  complet des 38 tests du fichier.
- `npx vitest run src/pages/Execution/execution-finance.test.jsx -t 'virement review uses the shared decision composition'`
  — 1 réussite, 37 non sélectionnés ; `/tmp/financial-review-final.log`.
- Prettier et ESLint ciblés réussis. Revue indépendante du diff et du résultat
  des trois scénarios : aucun blocage.

Ces interactions utilisent les contrôles rendus avec serveur simulé ; elles ne
prouvent ni persistance réelle ni parcours navigateur connecté. Les tests API
existants restent inchangés. Le skill `confidence-review-loop` couvre déjà les
leçons de fixture et de portée des preuves ; aucune nouvelle règle ajoutée.

Restent les lots séparés : actualiser le parcours connecté du cycle d’activité,
puis les tests d’exécution/financement et clôture identifiés par l’audit. Pas de
commit, push, intégration préproduction ou extension applicative dans ce lot.

### Correction ciblée du parcours connecté d’activité — 31 décembre 2026

Lot suivant autorisé : tests uniquement. Le scénario CI existant
`frontend/e2e/planning/activity-submission.spec.js` est prolongé jusqu’au retour
motivé du Superviseur, à la modification et nouvelle soumission par l’Agent,
puis à la prévalidation et à l’approbation par deux personnes distinctes.
Chaque mutation utilise les boutons/formulaires réels ; son résultat visible et
la disparition de l’action devenue indisponible sont vérifiés avant de continuer.
Les lectures API complémentaires vérifient les deux révisions, la conservation
exacte de la première et l’approbation de la description corrigée dans la seconde.

Le montage existant prépare les comptes et le plan via les helpers synthétiques
isolés. Les entrées par URL directe ne prouvent pas la recherche/navigation ;
ce parcours n’est pas une validation SSO. Aucune mise à jour temps réel entre
utilisateurs n’est supposée : chaque relecteur ouvre le dossier au début de son
intervention, sans recharger artificiellement après sa propre mutation.

Le monolithe historique `planning.spec.js` est explicitement signalé comme
non représentatif de l’interface actuelle ; il n’est pas supprimé, car ses autres
scénarios dépassent ce lot. Les tests récents dédiés aux avenants, transferts et
retraits restent inchangés. Le nom du scénario connecté conserve le préfixe
utilisé par CI pour éviter de l’exécuter deux fois.

Vérification du candidat `cecca4ae` + diff local de ce scénario :

- Build Vite réussi ; ESLint/Prettier ciblés et `git diff --check` réussis.
- PostgreSQL 17 jetable, backend construit depuis ce candidat et migrations
  jusqu’à la tête appliquées dans cette base seulement. Aucun test de compatibilité
  de toutes les trajectoires de migration n’est revendiqué.
- `npx playwright test e2e/planning/activity-submission.spec.js --reporter=line --output=/tmp/sigre-activity-lifecycle/browser-final`
  avec `MJL_REQUIRE_CONNECTED_PLANNING=1`, conteneur
  `mjl-activity-lifecycle-backend-1`, base `mjl_test_activity_lifecycle`, port
  navigateur 4186 et proxy API 8016 : **1 réussite, aucun skip, 50,6 s**.
  Journal : `/tmp/sigre-activity-lifecycle/browser-final.log`.
- Premier passage : échec par timeout sur un ancien libellé de bouton ajouté au
  test (« Enregistrer »). Correction vers le contrôle réel « Enregistrer le
  brouillon », relecture des autres sélecteurs puis reprise sur données neuves.
  Journal initial conservé : `/tmp/sigre-activity-lifecycle/browser.log`.
  Aucun changement applicatif pour obtenir la réussite ; aucune suite générale
  ni matrice API déjà couverte rejouée.
- Revue indépendante du diff, des règles, des contrats et des journaux finaux :
  aucun blocage restant. Les services et données jetables sont
  supprimés après vérification. La leçon sur les sélecteurs/fixtures est déjà
  couverte par le skill ; pas de nouvelle règle redondante.

Le prochain lot demeure l’exécution, le financement et la clôture. Aucun commit,
push, merge ou changement applicatif dans ce lot.

### Correction ciblée des tests d’exécution, financement et clôture — 31 décembre 2026

Lot autorisé : tests uniquement, sans modification applicative. Le parcours
navigateur de réalisation utilise désormais les tâches actuelles : saisie de
40 %, achèvement à 100 %, puis correction motivée de 100 000 à 90 000 F CFA.
Il vérifie les résultats dans la liste et à la réouverture du formulaire, les
versions transmises et l’absence de nouvelle écriture après reconnexion.
Le clavier sélectionne/remplace les montants déjà formatés comme un utilisateur.

Les trois actions de financement (soumission, prévalidation, approbation) utilisent
les URL et corps exacts, affichent le résultat et rouvrent le dossier. La consigne
de pause reste visible avant approbation, puis disparaît : la vérification couvre
aussi la réconciliation de l’exécution, pas seulement le nombre de requêtes.
La clôture utilise une réalisation validée et une chaîne financière cohérente,
avec virement approuvé et confirmé. Le test conserve confirmation, clavier,
résultat terminal et absence d’action de clôture pour le relecteur.
Les fixtures communes restent des données de tests ; les appels inattendus ne
sont plus acceptés par un serveur simulé permissif.

Preuves sur `cecca4ae` + diff local des tests, frontend construit au lot précédent
(application inchangée). Commandes exécutées depuis `frontend`, port Playwright
4186, serveur API simulé et service workers bloqués pour ces scénarios :

- `npx vitest run src/pages/Execution/execution-finance.test.jsx -t 'funding .* uses the exact basis'` :
  **3 réussites, 35 non sélectionnés** ; `/tmp/sigre-funding-unit-final.log`.
- `npx playwright test e2e/execution/funding.spec.js e2e/execution/execution.spec.js --grep 'funding .*reconciles|Agent records Task progress|PTA-3F eligible' --reporter=line` :
  premier passage interrompu après erreurs de fixtures (3 échecs, 1 interrompu,
  4 non exécutés, `/tmp/sigre-execution-browser-initial.log`). Après correction,
  **3 réussites desktop financement, 5 échecs** (fixtures/sélecteurs et largeur
  mobile), `/tmp/sigre-execution-browser-corrected.log`.
- Reprise ciblée avec `--grep 'funding .*390px|Agent records Task progress|PTA-3F eligible'` :
  **clôture réussie, 4 échecs** (attente de format numérique du parcours tâche
  et 3 débordements mobiles), `/tmp/sigre-execution-browser-final.log`.
- Reprises de la seule tâche : échec de remplacement du champ numérique formaté
  (`/tmp/sigre-task-browser-final.log`), lancement supplémentaire interrompu
  avant correction effective (`/tmp/sigre-task-browser-keyboard.log`), puis
  `npx playwright test e2e/execution/execution.spec.js --grep 'Agent records Task progress' --reporter=line` :
  **1 réussite, 3,6 s**, `/tmp/sigre-task-browser-keyboard-final.log`.
- ESLint et Prettier ciblés, `git diff --check` : réussis. Aucun nouveau passage
  général, test backend ou preuve SSO/persistance réelle revendiqué. Les anciens
  scénarios non touchés du fichier d’exécution restent hors de cette validation.

**Constat applicatif ouvert :** les trois parcours financement à 390 px passent
leurs interactions et assertions métier, mais échouent sur la largeur du document
mesurée à **618–620 px**. Les assertions restent actives ; ce lot n’est pas un
passage entièrement vert. Le défilement interne du tableau ne constitue pas à lui
seul le défaut : l’origine du débordement du document reste à diagnostiquer dans
un lot applicatif distinct. Captures et traces de contexte :
`/tmp/sigre-execution-browser-final/`. Ces artefacts locaux ne sont pas archivés
par Git ; les commandes et le constat sont conservés ici.

La revue indépendante a fait corriger la preuve de réconciliation après financement
et les prérequis financiers de clôture, puis a levé les blocages du lot de tests.
Le constat applicatif mobile reste ouvert. Le skill couvre déjà les leçons sur les
fixtures et les limites des preuves ; aucune règle supplémentaire redondante.
Aucun commit, push ou changement applicatif dans ce lot.
