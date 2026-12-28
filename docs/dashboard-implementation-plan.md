# SIGRE : plan du Dashboard consolidé

Plan approuvé et implémentation autorisée le 28 décembre 2026. Candidat isolé
sur `feature/consolidated-dashboard`, worktree `/tmp/mjl-consolidated-dashboard`,
base `d1fa4efd3c69f658223fc5848eeb224f3af1db42`. Aucun changement dans l'arbre
principal ni dans les travaux concurrents. La phase 3 d'accès/pièces jointes
n'est pas incluse dans cette branche ; sa désactivation Partenaire reste une
dépendance d'intégration, sans réactivation introduite ici. Aucun déploiement.

## 1. Conclusion et périmètre

Le Dashboard peut consolider les PTA et les opérations financières datées avec
les données existantes. Il ne peut pas reconstruire honnêtement les dépenses
mensuelles à partir des montants cumulés actuels. La livraison proposée conserve
les quatre indicateurs de période, mais affiche explicitement l'indisponibilité
historique des dépenses enregistrées et acceptées. Aucune migration n'est
nécessaire pour ce périmètre.

Deux consultations : **Suivi des PTA**, ouverte par défaut, et **Bilan financier
par période**. Par défaut, tous les projets autorisés sont inclus. Le suivi
emploie l'exercice courant et les appartenances PTA approuvées ; le bilan emploie
les dates des opérations, indépendamment des exercices PTA.

Le mode présentation est supprimé : aucun bouton, paramètre, contrat, projection,
intersection de permissions, état d'entrée/sortie, phase ou scénario de test
spécifique. Aucun export Dashboard, génération de rapport ou impression dédiée.
Les exports des autres écrans et les notifications latérales restent inchangés.
La consolidation reste soumise aux autorisations ordinaires du serveur.

### Livraison Git et pull request

Décision utilisateur : les changements Dashboard seront développés sur une
branche de fonctionnalité dédiée, par exemple `feature/consolidated-dashboard`,
et ne seront pas fusionnés dans `main`. Une PR vers `main` sera créée une fois
le périmètre autorisé terminé, les vérifications effectuées et les constats
bloquants de revue résolus. La PR restera ouverte, sans fusion ni auto-merge.
Sa création en fin de travail est demandée ; elle ne nécessite pas une nouvelle
confirmation de principe. Elle n'autorise ni fusion ni déploiement.

Avant l'implémentation, identifier le commit de base de `main` et les dépendances
déjà intégrées. Utiliser une branche/un worktree isolé pour ne pas emporter les
modifications locales des autres tranches ; ne pas les stasher, committer ou
copier implicitement. Si une dépendance indispensable n'est pas encore intégrée,
la signaler dans le plan/PR plutôt que l'inclure silencieusement. La PR doit
décrire les changements de KPI, API et disponibilité, citer les commandes et
résultats liés au candidat, ainsi que les limites et la revue indépendante.
Les étapes de livraison autonome ci-dessous sont des points de vérification de
la branche, pas des autorisations de fusion intermédiaire.

Le démarrage a ensuite été autorisé explicitement. L'état d'implémentation et les
preuves du candidat figurent à la fin de ce document ; les relectures antérieures
restent identifiées comme des contrôles documentaires.

### Sources et décisions arrêtées

- Les captures à zoom normal dans [inspiration/dashboard](inspiration/dashboard/)
  gouvernent la disposition, les tailles et les espacements. Les neuf captures
  agent/superviseur/validateur des deux consultations ont été examinées.
- [mjl-prototype.html](inspiration/mjl-prototype.html), notamment ses dernières
  redéfinitions `reportScope`, `reportTotal`, `reportFinance`, `physicalRows`,
  `reportDetails`, `personalQueue` et `dashboardNew`, explique les interactions.
  Les jeux `registrationExamples`/`illustrativeReports`, les dates, les calculs
  et les permissions simulées ne sont pas des faits métier.
- [Règles métier](business-rules.md), [ingénierie](engineering.md),
  [sécurité](security.md), [design](design.md) et [état du projet](project-status.md)
  définissent le cadre. Le nouveau taux Dashboard ne remplace pas implicitement
  les anciennes métriques annuelles ou les exports.
- Arbitrages confirmés dans l'échange : reversement possible après clôture ;
  compatibilité Partenaire préparée sans réactivation ; dépenses historiques
  indisponibles affichées comme telles ; retard = travaux non terminés après
  la date de fin approuvée ; une ligne d'attention par activité ; maintien d'un
  seul projet actif par partenaire, avec plusieurs projets historiques possibles.

Ces arbitrages résolvent les contradictions du texte initial sur le reversement
avant clôture et sur l'activation du portail. L'attention visible dans certaines
captures du bilan est également écartée par la dernière décision explicite.
Pas d'agrandissement typographique fondé sur les anciennes captures dézoomées.

### Différences avec les analyses précédentes

Ce document consolide les plans précédemment fournis dans la conversation ; aucun
autre plan Dashboard dédié n'a été trouvé dans le dépôt. Il retire les travaux de
présentation, sépare les dates financières du périmètre annuel, précise les valeurs
incomplètes, conserve le constat de calcul erroné des reversements partiels et
intègre les six arbitrages. Il ne crée aucun nouveau circuit financier.

### Continuité des indicateurs visibles

| Affichage actuel | Dashboard proposé | Conséquence |
| --- | --- | --- |
| Budget approuvé, dépenses renseignées, restant à reverser et reversement confirmé | Conservés avec leurs libellés cibles et disponibilité explicite | Pas de suppression de ces informations ; correction du calcul des reversements partiels |
| Taux financier fondé sur les dépenses des activités clôturées | Taux fondé sur les dépenses enregistrées éligibles | Changement de définition approuvé, pas simple renommage |
| Taux physique fondé sur clôturées/approuvées | Moyenne physique des activités approuvées ; nombre clôturé séparé | Le taux administratif n'est plus la carte physique |
| Montant « Dépenses des activités clôturées » | Pas de ligne distincte dans le nouveau tableau ; « Dépenses acceptées » à sa place | Ce sont deux concepts différents : l'acceptation peut précéder la clôture |

Les métriques annuelles et exports existants gardent leurs définitions. Restaurer
un KPI supplémentaire sur le Dashboard demanderait une modification du périmètre
visuel approuvé ; aucune carte additionnelle n'est introduite par cette revue.

## 2. Architecture actuelle et preuves

Les chemins ci-dessous sont relatifs à la racine du dépôt.

| Couche | Éléments inspectés | Comportement vérifié et conséquence |
| --- | --- | --- |
| Page | `frontend/src/pages/Dashboard/WorkspaceOverview.jsx`, `BusinessOverview`, `FinanceSummary`, `AttentionSummary` | Sélection d'un projet puis d'un PTA, avec recours au premier choix disponible. Cartes liées à ce PTA. Le navigateur calcule encore les deux anciens pourcentages. |
| État et transport | `frontend/src/App/router.jsx`, `frontend/src/hooks/usePTADashboard.js`, `usePTAs.js` | Route Dashboard avec `project`/`pta`, clé Query `['planning', userId, 'pta-dashboard', ptaId]`, transport RestClient/useAPI ; aucune consultation consolidée existante. |
| API | `backend/app/webapi/ptas.py`, `backend/app/query/ptas.py`, `backend/app/serializers/ptas.py` | Métriques et Dashboard exigent un identifiant PTA ; `DashboardOutput` assemble physical, financial, finance et attention. |
| Plan approuvé | `backend/app/planning/core/presentation.py`, `approved_plans`, `annual_metrics_data` | Dernière révision approuvée, dates couvrant l'exercice, retraits exclus. Agrégation déjà groupée par projet/année. `as_of` filtre le plan, pas un instantané historique de toute l'exécution. |
| Finance Dashboard | `backend/app/planning/dashboard.py`, `dashboard_finance_data` | Somme des tâches approuvées non supprimées dont `actual_spent` est connu, avec compte connu/attendu. Calcul des reversements divergent du détail lorsque plusieurs virements existent. |
| Exécution | `backend/app/planning/operations/execution.py`, `execution_detail`, `closure_blockers`, `reversement_status`, `closed_reversement_statuses` | Sources fiables pour réalisation validée, autorité effective, rapprochement des paiements et obligations de reversement. Le détail complet comporte de nombreuses lectures, à ne pas appeler en boucle. |
| Finance | `backend/app/planning/finance/disbursement.py`, `approved_sources`, `verified_financial_basis` ; `finance/expense_correction.py` ; contrôleurs `activity_disbursements.py`, `activity_virements.py`, `activity_execution.py`, `activity_review.py` | Requêtes partielles, corrections motivées, décisions immuables, plafond effectif après correction et contrôles de clôture. |
| Physique | `backend/app/planning/core/task_hierarchy.py`, `activity_progress`, `manual_task_progress` | Pondérations internes tâche/sous-tâche, précision en points de base, traitement des anciennes pondérations absentes. |
| Périmètre | `backend/app/planning/core/service.py`, `principal`, `locked_read`, `activity_in_pta`, `visible_activity_condition` | Trois rôles métier internes, contexte et visibilité des brouillons ; une activité pluriannuelle appartient à chaque année couverte par ses dates approuvées. |
| Partenaire | `backend/app/partner_portal/access.py`, `presentation.py`, `visibility.py` ; `backend/app/controllers/authentication.py` | Projections historiques liées au partenaire, activités approuvées et finance après clôture. La phase 3 bloque maintenant connexion et sessions Partenaire en amont ; ces projections conservées ne prouvent pas un accès actif. Activation exclue ici. |
| Modèle | `backend/app/planning/core/models.py` | Partner → Project → AnnualPTA ; Activity et révisions ; Operation et Subtask ; demandes/décisions ; confirmations et reversements versionnés. Aucun budget autonome du PTA, aucun journal de mouvements de dépenses datés. |

### Contrats existants : conservation et réutilisation

Toutes les routes ci-dessous sont préfixées par `/api/v1`. Les collections
utilisent le contrat de pagination du dépôt ; les identifiants des détails sont
obligatoires. La consolidation ne sera pas reconstruite côté navigateur.

| GET existant | Paramètres/consommateurs/retour | Autorisation et impact proposé |
| --- | --- | --- |
| `/projects/` ; `/partners/` | Listes Planning, sélecteurs ; projets filtrables par état, sans filtre partenaire actuel. Projet résumé avec nom du partenaire, pas son identifiant. | Préserver ces contrats et consommateurs. Ne pas étendre les droits Dashboard à ceux de la liste administrative des partenaires. Options Dashboard dédiées et bornées ci-dessous. |
| `/ptas/` ; `/projects/{id}/ptas/` | Liste globale ou projet obligatoire ; tableaux Planning, choix Exécution/Dashboard. | Conserver ; les listes ne constituent pas une API de consolidation financière. |
| `/projects/{id}/ptas/{year}/` ; `/ptas/{id}/metrics/` | Détail/métriques, `as_of` là où accepté ; physical = closed/approved, financial = closed_spending/approved_allocation. | Trois rôles métier/contexte. Conserver le sens et les champs pour les anciens consommateurs et rapports. Ne pas promettre de reconstitution historique complète. |
| `/ptas/{id}/dashboard/` | `DashboardOutput`, attention `{count, items}` limitée à trois, finance avec montants nullable et compte des tâches. Consommateur : `usePTADashboard`. | Maintenir la forme ; corriger le calcul de reversement dans cette lecture lorsque la nouvelle agrégation est intégrée. Le nouvel écran utilisera le nouveau contrat. |
| `/ptas/{id}/activities/` ; `/ptas/{id}/execution/` | Listes : recherche, état, agent, dates prévues ; `review=mine` côté planification. PTA obligatoire. | Réutiliser les destinations existantes quand elles expriment exactement le filtre ; ne pas présenter leurs filtres de dates prévues comme dates financières. |
| `/activities/{id}/execution/` ; `/execution/history/` sous l'activité | Détail de réalisation et historique, utilisés dans Exécution. | Réutiliser les règles de calcul, pas le chargement du détail pour chaque activité. Aucun nouveau droit ni mutation. |
| Collections/détails `disbursement-requests`, `virement-requests`, `funding-requests`, `reversement-requests`, `zero-spending-declarations` sous l'activité | Demandes, états et décisions ; détails Finance. | Inchangés ; sources des lectures groupées, pas cinq nouvelles séries d'appels frontend. |
| `/activities/{id}/virement-requests/{request_id}/confirmation/history/` et `/reversement/history/` | Versions des déclarations et dates ; chronologie Finance. | Dernière version pertinente par demande/obligation ; ne pas additionner les versions. |
| `/partner-portal/…` | Routes/projections historiques conservées, accès bloqué par la phase 3 dans l'arbre de travail. | Conserver le refus d'accès et l'isolation historique ; aucune réactivation dans cette tranche. Ne pas brancher le portail sur une réponse interne enrichie. |

Les tests de chaque lecture modifiée doivent couvrir son refus d'accès, sa forme
et ses anciens consommateurs. La lecture groupée doit éviter l'accroissement
linéaire du nombre de requêtes actuellement possible avec `execution_detail`.

## 3. Populations et inventaire des indicateurs

**Population S (suivi)** : activités approuvées visibles dans les PTA existants de
l'année choisie, selon la dernière révision effective, hors retrait. Une activité
est comptée une fois par identifiant dans une consolidation. Un amendement en
attente ne remplace pas le plan approuvé. Les brouillons initiaux n'y entrent pas.
Un transfert approuvé change les appartenances selon ses dates ; aucun historique
d'appartenance n'est inventé. Une activité couvrant plusieurs années porte son
budget et ses dépenses entiers dans chacune : ne jamais sommer les totaux annuels
pour obtenir un total de projet. Une dépense en 2027 d'une activité encore membre
du PTA 2026 reste dans son suivi cumulatif 2026.

**Population P (période)** : événements financiers autorisés à la consultation,
dans les projets choisis, sans condition sur l'année ou les dates prévues du PTA.
Les opérations historiques valides restent consultables même si le statut courant
du dossier a changé ; les autorisations de lecture courantes restent obligatoires.

Tous les montants : entier XOF exact, transmis en chaîne décimale ; aucun calcul
monétaire flottant. Un montant négatif de dépense n'est pas supporté ; une
correction réduit/remplace un cumul sans créer de faux mouvement négatif.

| Indicateur / libellé actuel | Définition, source et états | Date et nature | Usage cible / couverture existante |
| --- | --- | --- | --- |
| Budget prévu | Allocations de plan/candidat ; pas une enveloppe PTA indépendante | État du plan, pas flux | Pas de nouvelle carte ; ne pas mélanger brouillon et approuvé |
| Budget approuvé du PTA | Somme des `snapshot.allocation` de S, une dernière approbation par activité | Cumul courant du plan approuvé | Carte + ligne ; tests `pta_metrics`, révisions/transferts/retraits |
| Décaissements demandés | Montants des demandes ; submitted/prevalidated distincts, returned/cancelled ne sont pas une autorité | `submitted_at` est la soumission | Pas de ligne cible ; ne pas additionner toutes les resoumissions |
| Décaissements autorisés | `approved_sources`, demandes approuvées applicables, plafonnées à la dépense corrigée lorsque la règle l'exige | Autorité effective courante en S ; décisions en P | Ligne S, carte/ligne P ; tests de demandes partielles et correction |
| Virements demandés | Demandes de paiement soumises/prévalidées, distinctes des autorisations | Soumission, pas transfert bancaire | Pas de ligne cible |
| Virements autorisés | Demandes approuvées encore effectives en S ; annulations de correction exclues de l'autorité courante | Décision finale pour P | Ligne des deux vues ; tests partiels/correction |
| Virements externes confirmés | Somme de la dernière confirmation par **request_id**, montant exact de la demande approuvée | `transfer_date` corrigée, pas `recorded_at` | Carte P, lignes S/P ; tests de clôture partielle ; anciens tests portail comme preuve de base seulement |
| Dépenses renseignées / enregistrées | Somme des `Operation.actual_spent` connus parmi les tâches du plan approuvé, non retirées ; tâches avec enfants consolidées au parent seulement | Cumul courant remplaçable, pas flux daté | Carte S, ligne S ; P indisponible. Tests Dashboard et hiérarchie |
| Dépenses soumises | Pas de stock autonome : dépenses gelées comme base d'une demande financière | Soumission de demande ≠ date de dépense | Pas de nouvel indicateur ; préserver les faits de demande |
| Dépenses prévalidées | Pas de champ de dépenses distinct ; première décision sur une demande | `decided_at` de prévalidation ≠ acceptation finale | Pas de nouvel indicateur |
| Dépenses acceptées | Dépenses des activités dont `realization_validated` est vrai : zéro approuvé ou totalité connue positive égale aux décaissements effectifs approuvés | État courant en S ; historique agrégé d'acceptation non disponible comme flux fiable | Ligne S ; carte/ligne P indisponible. Ne pas confondre avec clôture ou autorisations partielles |
| Dépenses des activités clôturées | Somme actuelle des tâches des activités `closed`, ancien numérateur financier | État courant de clôture | Anciennes métriques conservées, pas le nouveau numérateur ; tests `pta_metrics` |
| Restant à reverser / reversements en attente | Somme des obligations formellement établies restant à déclarer, selon le rapprochement complet et la base gelée | Stock courant, sans date de flux | S seulement ; aucune obligation inventée pendant l'exécution |
| Reversement confirmé / effectué | Dernière déclaration valide de chaque obligation, une fois ; zéro de réalisation ne crée aucune déclaration | `return_date`, versions conservées | S cumul, P flux daté ; tests clôture après/puis reversement |
| Taux financier actuel | Ancien écran : dépenses clôturées / budget approuvé | Cumul courant | Nouveau Dashboard : dépenses enregistrées / budget approuvé ; anciens rapports inchangés |
| Avancement actuel | Ancien Dashboard : activités clôturées / approuvées | Indicateur administratif courant | Remplacé sur Dashboard par moyenne physique simple de S |
| Activités approuvées | Nombre distinct d'activités de S | Appartenance courante | Dénominateur physique ; tests métriques |
| Non démarrées | Aucun fait de démarrage/exécution ; progression réelle zéro si calculable | État physique courant | Distribution ; pas une déduction du seul pourcentage affiché |
| En cours | Démarrées et travaux non terminés, même si progression affichée zéro | État physique courant | Distribution ; complémente les deux autres catégories |
| Physiquement terminées | Toutes les tâches requises physiquement terminées | Faits de complétion | Distribution ; ni validation financière ni clôture implicite |
| Clôturées | `Activity.state == closed` | Clôture administrative actuelle | Compteur administratif séparé, chevauchement permis |
| En retard | Fin approuvée strictement avant aujourd'hui à Porto-Novo et travaux non terminés | Date approuvée, jour courant | Compteur séparé ; travaux terminés non clôturés exclus |

Les indicateurs sans carte existante sont explicitement des concepts investigués,
pas des capacités déjà livrées. Chaque agrégat est calculé après filtrage des
autorisations, y compris ses effectifs et ses métadonnées de disponibilité.

### Dépenses enregistrées et acceptées

Une saisie remplace le cumul précédent. Une tâche partiellement réalisée compte
dès que son montant est connu ; elle n'attend ni soumission, ni prévalidation, ni
virement. Une demande retournée n'efface pas cette dépense. Une correction motivée
remplace la valeur courante en conservant la preuve antérieure. Le brouillon d'une
activité non approuvée n'entre pas dans S. Le brouillon d'un amendement n'ajoute
pas ses tâches candidates au plan approuvé.

Avec des sous-tâches, le parent n'a un montant connu que lorsque tous ses enfants
ont un montant connu. Ne pas ajouter les enfants à ce parent ni récupérer leurs
montants partiels pour changer la définition existante de « dépenses enregistrées ».
La couverture du Dashboard compte donc les tâches financières, pas les sous-tâches.

Il n'existe pas de validation séparée de chaque fraction de dépense. Une
autorisation partielle est bien une autorisation, mais ne rend pas toute la
réalisation acceptée. La clôture vient plus tard. Une correction financière
approuvée avant transfert ajuste la dépense et l'autorité effective sans réécrire
la décision originale ; après transfert ou clôture, ce circuit est interdit.
Aucune réouverture n'est supportée.

### Constat financier et défaut à corriger dans les lectures

Des dépenses de 9 850 000 F CFA peuvent légitimement dépasser 7 200 000 F CFA
autorisés et 4 800 000 F CFA confirmés : la saisie précède le circuit financier et
les demandes peuvent être partielles. Ce n'est pas une preuve de déficit bancaire,
SIGRE n'étant pas une comptabilité de trésorerie. Les chiffres UNICEF du prototype
ne prouvent cependant ni l'existence ni la cohérence de ses dépenses acceptées ou
reversements : seules les activités contributrices et leurs états peuvent le faire.
Ne pas plafonner la dépense aux virements pour faire concorder la maquette.

`dashboard_finance_data` choisit actuellement une confirmation par **activity_id**,
puis soustrait son montant de l'allocation. Deux virements de 80 000 et 120 000
pour une dépense finale de 200 000 sur budget 300 000 doivent conduire à une
obligation de 100 000 après rapprochement. La lecture actuelle peut produire
180 000 ou 220 000, et l'ordre est ambigu si les révisions sont égales.
Réutiliser les règles de `reversement_status`/`closed_reversement_statuses` et les
dernières confirmations par demande dans une lecture groupée. Corriger aussi
l'ancien Dashboard, à forme de réponse inchangée. Ne pas modifier la clôture.

Les étapes budget, autorisation, transfert et dépense décrivent souvent les mêmes
fonds. Aucun « total financier » ne doit les additionner. Un solde d'exécution
n'est pas une obligation de reversement. Zéro validé ne crée ni faux virement ni
faux reversement ; une obligation positive peut être déclarée après clôture.

## 4. Périodes : faisabilité et dates

Le bilan proposé est une vue des événements **selon leurs informations corrigées
actuelles**, pas une reproduction de ce que l'utilisateur voyait à une ancienne
date. Cette distinction doit apparaître dans l'aide du bilan.

| Indicateur P | Source et sélection exacte proposée | Faisabilité / limite |
| --- | --- | --- |
| Décaissements autorisés | Décision finale `approved`, une fois par demande/stage, date `DisbursementDecision.decided_at`, montant original de la demande | Fiable comme événement d'autorisation ; différent de l'autorité effective actuelle plafonnée après correction. Ne pas filtrer seulement sur l'état courant de la demande. |
| Virements autorisés | Décision finale `approved`, une fois par demande, `VirementDecision.decided_at`, montant approuvé original | Fiable comme décisions de la période ; une autorisation ensuite annulée reste un événement historique. Le détail doit rendre l'annulation visible, sans prétendre calculer un flux net. |
| Virements externes confirmés | Dernière version de chaque confirmation par demande **avant** filtrage par `transfer_date` | Fiable selon date effective déclarée ; une correction peut déplacer l'opération entre deux périodes. Ne pas compter l'ancienne version. |
| Dépenses enregistrées | `actual_spent` actuel, audit des remplacements/corrections | Impossible à reconstruire comme flux économique fiable. Aucune date métier ni distinction complète mouvement/correction. Retourner indisponible. |
| Dépenses acceptées | État de réalisation validée déduit de plusieurs décisions et corrections | Traçabilité des décisions existante, mais pas un flux autonome de dépenses acceptées par période. Retourner indisponible dans cette tranche. |
| Reversements effectués | Dernière déclaration valide par obligation, puis filtre `return_date` | Fiable selon déclaration corrigée, y compris après clôture. Pas la date de création de la demande. |

Les libellés restent ceux approuvés ; l'explication précise « Autorisations
accordées pendant la période » pour éviter la confusion avec les montants encore
payables. Les demandes retournées sans approbation et les prévalidations seules
ne comptent jamais. Les révisions et resoumissions ont des identités distinctes ;
on compte les décisions réelles, pas une jointure multipliée par leur historique.

Dates civiles inclusives. Pour une décision horodatée : début à 00:00
Africa/Porto-Novo inclus, lendemain de la fin à 00:00 exclu, conversion UTC pour
la requête. Pour `transfer_date`/`return_date` : comparaison de dates inclusives.
Valider début ≤ fin. Valeurs par défaut proposées : 1er janvier à aujourd'hui,
calculées dans le fuseau métier, sans année 2026 codée en dur.

L'exemple 200 000 puis 350 000 en janvier puis 500 000 en février ne vaut ni
1 050 000 de dépenses, ni automatiquement 350 000 puis 150 000. Le dernier
changement pourrait corriger une erreur antérieure. Les timestamps d'audit
établissent une action de saisie, pas la date économique d'une dépense.

### Modèle et migrations

Aucun changement de schéma dans le plan retenu. Les dates de décisions et
déclarations suffisent aux quatre lignes datables. Une future demande de dépenses
périodiques complètes nécessiterait au minimum des mouvements identifiés avec
montant exact, date métier, rattachement à la tâche et lien explicite de correction,
ainsi qu'un événement d'acceptation défini. Ce serait un périmètre métier distinct,
à approuver avant de prescrire une table ou une migration. Les anciens cumuls
resteraient indisponibles sans preuve externe ; aucun backfill inventé.

## 5. Zéro, absence et calculs incomplets

Contrat proposé commun aux cellules, cartes et totaux : `value` chaîne ou null,
`availability` (`complete`, `partial`, `unavailable`, `not_calculable`),
`reason` nullable et `coverage` avec unité, connu et attendu lorsque mesurable.
Une valeur partielle est le **sous-total connu**, jamais un total complet.
Un refus d'accès n'est pas un état de disponibilité : les données non autorisées
ne sont pas projetées, même dans les comptes de couverture.

| Situation | Affichage et calcul |
| --- | --- |
| Montant explicitement enregistré zéro | `0 F CFA`, connu ; distinguer zéro accepté et zéro simplement saisi |
| Aucune opération dans une source complète sur le périmètre et la période | `0 F CFA`, complete ; ne promet aucune complétude d'une autre source |
| Tâches connues et inconnues | Sous-total connu + « Données partielles, x/y tâches renseignées » ; total partenaire/global également partial |
| Aucune tâche renseignée dans une population non vide | `value: null`, unavailable ; jamais zéro |
| Source historique non reconstructible | `value: null`, reason `historical_data_unavailable` ; « Indisponible » avec explication courte, même si le cumul courant vaut zéro |
| Projet hors filtre | Absent du tableau, pas une colonne à zéro |
| Aucun projet/aucune activité éligible | État vide explicite ; agrégats dénombrables à zéro et ratios sans dénominateur, sans inventer de transactions |
| Budget nul | Taux mathématiquement non calculable ; préserver la convention Dashboard `0 %` avec explication « Aucun budget approuvé » et statut non calculable dans les données |
| Dépense ou budget incomplet | Taux indisponible ; ne pas calculer avec seulement les projets connus |

Le total reçoit la qualité de l'ensemble de ses contributeurs, pas celle de la
page visible du tableau. Un mélange connu/inconnu produit un sous-total partiel ;
aucun montant connu produit null. Une somme complète peut être zéro. L'absence
d'obligation établie donne zéro obligation en attente avec une aide qui ne promet
pas que les travaux futurs n'en créeront aucune.

Taux financier : `100 × somme(dépenses enregistrées) / somme(budgets approuvés)`
sur S, jamais moyenne des taux projets. Montants exacts avant division ; affichage
à une décimale, arrondi half-up avec `formatPercentage`. Pas de plafond 100 %.
Les dépassements conservés avant régularisation restent visibles.

Avancement : moyenne arithmétique des progressions des **activités**, conservant
le calcul pondéré existant à l'intérieur de chacune. Ne pas refaire l'arrondi des
sous-tâches ni pondérer par budget. Conserver la somme entière des points de base
et le nombre d'activités jusqu'à l'arrondi final : pour une somme S et un nombre N,
le pourcentage entier half-up est `floor((S + 50 × N) / (100 × N))`. Préserver la
garde d'affichage sous 100 si la moyenne exacte est inférieure à 100. Étendre le
helper de format avec ces entrées exactes, ou lui transmettre le résultat final,
sans arrondir d'abord la moyenne à deux décimales : `formatPhysicalProgress`
n'accepte actuellement que deux décimales. Une activité
approuvée non démarrée calculable contribue zéro. Une progression ancienne
incalculable ne disparaît pas du dénominateur : moyenne indisponible, couverture
explicite ; les comptes physiques restent possibles selon les faits de démarrage
et de complétion. Population vide : aucune moyenne calculable.

La distribution physique est exhaustive et exclusive : non démarrée, en cours,
terminée. Les compteurs clôturée et en retard peuvent chevaucher cette distribution.
Les pourcentages affichés ne déterminent jamais les états : un arrondi à zéro ne
signifie pas « non démarrée », et un 100 % ne clôture rien.

## 6. Choix backend et contrats proposés

| Option | Correction, droits et historique | Compatibilité, coût et entretien |
| --- | --- | --- |
| A. Réutiliser uniquement les routes PTA | Ne fournit ni population globale ni dates fiables manquantes ; agrégations frontend dangereuses | Nombreux appels et calculs dupliqués ; rejetée |
| B. Rendre le PTA facultatif dans les routes existantes | Mélangerait deux sens de métriques et deux populations | Risque pour les anciens consommateurs ; ne suffit pas à la période |
| C + D. Lecture consolidée dédiée avec modes explicitement séparés | Une politique d'accès et des définitions distinctes S/P ; indisponibilité explicite | Ajout limité, anciennes routes conservées ; retenue |
| E. Attention indépendante | Nécessaire pour tous projets indépendamment des filtres et pour pagination réelle | Retenue pour ce besoin, pas simplement pour masquer une section |

### Responsabilités et fichiers

Prévoir un module `backend/app/planning/reporting.py` de lectures groupées :
population autorisée, faits financiers/physiques, agrégation et disponibilité.
Interface réduite pour rapport, options et contributeurs ; pas de framework de
repositories ou de moteur analytique. Extraire seulement les calculs partagés
nécessaires avec `operations/execution.py` et `dashboard.py`, sans importer un
contrôleur de mutation. Les helpers de persistance ne font aucun commit.

Prévoir `backend/app/webapi/dashboard.py`, `query/dashboard.py` et
`serializers/dashboard.py` suivant les conventions existantes. Routes pour
validation/autorisation, lectures sous la protection de cycle de vie existante.
Les noms ci-dessous sont **proposés**, aucune route n'est créée par cette étude.

| Nouvelle lecture GET | Paramètres | Réponse et justification |
| --- | --- | --- |
| `/api/v1/dashboard/` | `view=pta`, `year` ; ou `view=period`, `from`, `to` ; `partner`, `project` optionnels ; `group_by` parmi project/partner, `limit`, `cursor` | Un rapport : scope normalisé, KPI, physique en mode PTA, liste paginée des colonnes comparées, total de tout le périmètre. Pas d'attention dans cette réponse. |
| `/api/v1/dashboard/options/` | `kind` parmi partner/project/year, mode et filtres parents, recherche et pagination | Choix autorisés, nombre exact et sélection unique éventuelle ; évite de charger toutes les activités ou de changer les listes Planning. Pas de sélecteur PTA indépendant lorsque projet+année désignent déjà son unique PTA. |
| `/api/v1/dashboard/contributions/` | Même scope, `metric` autorisé dans ce mode, groupe optionnel ; ou catégorie physique ; pagination | Tiroir des activités/demandes contributrices, montants/disponibilité, dates pertinentes et destination autorisée. Sert les filtres que les listes mono-PTA n'expriment pas. |
| `/api/v1/dashboard/attention/` | `limit=3` pour aperçu ; `limit=60` et curseur pour tous ; **aucun filtre analytique** | Collection des activités éligibles de l'utilisateur, une action prioritaire par activité, nombre total réel. |

Pagination des collections : enveloppe `object`, `count`, `data`, `next`,
`previous`, limite par défaut 60, maximum 100, paramètres invalides 422. Les
collections imbriquées de comparaisons suivent la même forme. L'aperçu attention
demande explicitement trois. `count` mesure les colonnes pour la comparaison,
les contributeurs pour le tiroir, les activités distinctes pour l'attention.
Tri des listes ordinaires selon création persistée décroissante et identifiant ;
attention conserve son classement métier existant priorité/date/identifiant.
Le curseur est lié aux filtres et à l'ordre ; il reste dans l'état de page.

Scopes incohérents refusés, pas de repli silencieux vers un autre projet. Renvoyer
422 pour une combinaison invalide de choix accessibles ; pour une ressource hors
droits, appliquer la politique de refus/non-divulgation du dépôt. L'API ne prend
ni rôle simulé ni identifiant d'utilisateur à consulter.

Exemple de requête : `GET /api/v1/dashboard/?view=pta&year=2026&group_by=project`.
Extrait de réponse **illustratif**, pas des données de déploiement :

```json
{
  "object": "dashboard_report",
  "scope": {"view": "pta", "year": 2026, "partner": null, "project": null},
  "metrics": {
    "approved_budget": {"value": "300000", "availability": "complete", "reason": null},
    "recorded_spending": {
      "value": "120000", "availability": "partial", "reason": "missing_task_spending",
      "coverage": {"unit": "task", "known": 2, "expected": 3}
    },
    "financial_rate": {"value": null, "availability": "unavailable", "reason": "incomplete_inputs"},
    "mean_physical_progress": {
      "value": "40.00", "availability": "complete", "reason": null,
      "sum_basis_points": "8000", "activity_count": 2
    }
  }
}
```

L'extrait omet volontairement `comparison`, `total` et les faits physiques ; dans
une réponse réelle, `comparison.count` et `data` reflètent les groupes du périmètre.
Les clés des lignes sont stables : `approved_budget`, `authorized_disbursements`,
`authorized_transfers`, `confirmed_transfers`, `recorded_spending`,
`accepted_spending`, `pending_returns`, `completed_returns`, `financial_rate`.
Chaque colonne contient son identifiant, nom, partenaire et ces mêmes métriques ;
`total` reprend les métriques agrégées globales. Les quatre cartes référencent
ces mêmes faits, sans deuxième calcul frontend. La réponse physique porte comptes,
effectif total et couverture de la moyenne ; les ratios peuvent fournir leurs
numérateurs/dénominateurs exacts pour les explications. La moyenne physique fournit
obligatoirement `sum_basis_points` et `activity_count` ; une chaîne décimale
approchée éventuelle n'est jamais la source de son arrondi affiché.

Exemple de période :
`GET /api/v1/dashboard/?view=period&from=2027-01-01&to=2027-01-31&partner=ID`.
Le champ dépense est alors :

```json
{"value": null, "availability": "unavailable", "reason": "historical_data_unavailable"}
```

Exemple d'absence établie de virement sur une source complète :
`{"value":"0","availability":"complete","reason":null}`.
Ne pas renvoyer `physical`, budget annuel, taux annuel ou obligations courantes
dans la réponse période. Les champs non autorisés ne sont jamais présents.

### Attention : portée et limites

Généraliser `dashboard_attention_data` à la population autorisée tous projets,
sans modifier ses conditions de contribution, affectation et non-auto-validation.
Conserver les familles actuellement prises en charge : corrections/planification,
revues financières existantes et reversement à déclarer pour l'agent éligible.
Le prototype ne justifie pas d'ajouter une validation autonome de réalisation.
La revue des demandes de reversement n'est pas couverte par toutes les branches
du helper actuel : limitation à garder explicite, pas ajout silencieux de workflow.

Compter et paginer après dédoublonnage par activité. Un dossier peut nécessiter
plusieurs opérations, mais son action prioritaire représente une seule ligne.
Afficher « Tous projets confondus », puis jusqu'à trois dossiers, et
« Voir toutes les actions (N) » si nécessaire. L'aide peut préciser que N compte
les activités à traiter. Tiroir paginé pour le reste, sans module de tâches.

## 7. Droits, confidentialité et dépendances

| Profil | Population et présentation | Limite |
| --- | --- | --- |
| Agent | Données métier consultables ; attention selon affectations/éligibilité | Lecture plus large que modification ; aucune attribution implicite d'actions |
| Superviseur | Périmètre métier autorisé, décisions seulement si éligible | Contributions et étapes distinctes conservées |
| Validateur | Périmètre métier autorisé ; finance avant physique puis attention | Autorisation finale n'autorise pas l'auto-validation |
| Admin technique | Accès administratif existant | Aucun accès financier du seul fait d'être Admin |
| Lecture seule / GS | Cartes, finance, physique quand les permissions approuvées existent | Pas d'attention opérationnelle ni action ; dépend de la phase d'accès/permissions |
| Partenaire | Projet lié, activités approuvées, progression ; finance close selon politique historique | Désactivé dans la livraison demandée ; préparation sans réactivation |

Les rôles configurables, exceptions individuelles et entitlement « Accès à SIGRE »
sont une cible du [plan de réunion](client-meeting-plan.md), pas une capacité
présumée du code inspecté. Le Dashboard doit consommer la politique effective
lorsqu'elle sera livrée, sans créer une seconde matrice de droits locale.
Le support GS/custom doit rester un lot dépendant explicitement de cette phase.
Une livraison interne préalable peut utiliser les trois rôles existants sans
prétendre avoir livré GS ou les exceptions individuelles.

Filtrer avant agrégation et avant pagination : partenaires, projets, PTA,
activités, champs, contributeurs et coverage. Aucun montant caché ne doit être
reconstituable par un total, un pourcentage ou une différence de colonnes.
À la réactivation future du Partenaire, utiliser une projection conforme à la
visibilité normale du portail, y compris finance des activités closes uniquement ;
ne pas exposer le ratio interne des dépenses ouvertes. Ce n'est pas un mode de
présentation et sa réactivation n'est pas un lot de ce plan.

## 8. Frontend, états et référence visuelle

Faire évoluer uniquement la branche `screen === 'dashboard'` de
`WorkspaceOverview.jsx` vers l'orchestration du Dashboard métier, en conservant
les vues d'administration/accès appropriées. `router.jsx` utilise aussi ce composant
pour `screen='planning'` et `screen='execution'` ; conserver leurs comportements
et la sélection PTA mémorisée d'Exécution. Une extraction ciblée du Dashboard
peut isoler son nouvel état sans remplacer l'orchestration des autres écrans.
Extraire des ensembles
cohérents : filtres, bandeau KPI, tableau financier, synthèse physique, attention
et tiroir de contributeurs. Pas un fichier par cellule ni copies du HTML autonome.

Réutiliser `ProjectPTASelector` pour ses primitives/patterns compatibles, sans
imposer sa sélection mono-projet ; `DatePicker`, `QueryFilterSelect`, `Pagination`,
`BusinessModal`, panneaux, états Loading/RetryableError et helpers de navigation
d'activité. Conserver RestClient/useAPI, Router/Query, traductions françaises,
Helmet, Sonner pour les erreurs qui le nécessitent et les helpers de format.
Aucune dépendance graphique supplémentaire.

| Élément | Implémentation prévue |
| --- | --- |
| Onglets | Suivi par défaut ; bilan exclusivement analytique. Commandes accessibles au clavier, état sélectionné annoncé. |
| Filtres | Année/partenaire/projet en suivi ; dates/partenaire/projet en bilan. Tous autorisés par défaut ; choisir un partenaire restreint les projets. Résolution automatique si le serveur confirme exactement un projet éligible. |
| Choix réduits | Masquer un sélecteur sans choix utile, afficher le contexte. Aucun PTA supplémentaire lorsque projet+année suffisent. Regroupement partenaire proposé seulement si plusieurs projets éligibles du même partenaire rendent la comparaison différente. |
| État | URL validée pour onglet, année, dates, partenaire, projet, groupement ; année et dates conservées séparément, scope organisationnel commun. Conserver les choix encore valides, nettoyer les descendants incompatibles. Réinitialiser le scope de l'onglet courant aux valeurs par défaut. |
| Retour navigation | Retour navigateur retrouve filtres/onglet ; destinations métier canoniques conservées. Pas de paramètre artificiel modifiant la destination d'une activité selon la liste d'origine. |
| Anciens liens Dashboard | Pour `?project=…&pta=…`, résoudre le PTA autorisé en projet/année avant de normaliser l'URL avec remplacement de l'entrée courante. Refuser un projet incompatible, signaler un PTA absent/interdit ; ne jamais ignorer `pta` et afficher silencieusement l'année courante. Si anciens et nouveaux paramètres se contredisent, afficher une erreur de sélection, pas un choix arbitraire. |
| Cartes suivi | Budget approuvé, Dépenses enregistrées, Taux d'exécution financière, Avancement physique moyen. Bandeau horizontal et séparateurs fins. |
| Cartes période | Décaissements autorisés, Virements externes confirmés, Dépenses enregistrées, Dépenses acceptées ; conserver les cartes indisponibles et leur aide. |
| Ordre suivi | Agent/superviseur : KPI, attention, physique, finance ; validateur : KPI, finance, physique, attention ; lecture seule : KPI, finance, physique. Ordre ≠ autorisation. |
| Tableau | Colonne Indicateur, projets avec nom du partenaire, Total ; chiffres alignés à droite, groupements des étapes et total discret. Aucun total dupliqué si un seul projet du périmètre, même si pagination active. |
| Lignes suivi | Budget, décaissements autorisés, virements autorisés, confirmés, dépenses enregistrées, acceptées, reversements en attente, effectués, taux financier. |
| Lignes période | Décaissements autorisés, virements autorisés, confirmés, dépenses enregistrées, acceptées, reversements effectués. |
| Physique | Bande de distribution des trois états et comptes ; clôture/retard dans un ensemble administratif distinct. Tiroir filtré ou liste existante lorsque ses filtres sont équivalents. |
| Aide | « Dépenses enregistrées rapportées au budget approuvé. » et « Moyenne des taux d’avancement physique des activités approuvées. » accessibles au focus/toucher, pas seulement au survol. |
| États | Chargement ciblé, erreur avec relance, accès refusé avec purge des données, vide explicite, zéro distinct du manque, sous-total partiel annoncé. Ne pas afficher les anciens totaux sous un nouveau filtre en chargement. |
| Responsive | Captures normales comme référence desktop ; Inter, navy `#16324f`, action `#164f7a`, surfaces blanches, séparateurs légers. Tableau accessible par défilement contrôlé ou présentation empilée aux faibles largeurs, sans débordement global. Vérifier tablette et mobile, textes longs et zoom clavier. |

Nouveaux hooks de rapport/options/contributeurs/attention avec clés incluant
l'identité, le mode et tous les filtres normalisés ; conserver le namespace
`['planning', userId, …]` pour les invalidations existantes ou les compléter
explicitement dans `ExecutionView.jsx` et les mutations Planning/Finance.
Annuler les requêtes devenues inutiles via le transport existant, ignorer leurs
réponses tardives. Purge des caches protégés au changement d'identité/droits,
403/404 selon le mécanisme existant ; aucune persistance locale des données métier.

Le hook attention est activé seulement en suivi pour un profil éligible. Ouvrir
directement le bilan ne le déclenche pas. Les notifications latérales conservent
leurs appels/counters indépendants. Au retour en suivi ou après décision pertinente,
invalider/rafraîchir attention et faits financiers sans recharger tous les détails.

## 9. Requêtes et performance

Le portefeuille déclaré de deux projets/deux partenaires ne justifie aucun
entrepôt, microservice, cache supplémentaire, job d'agrégation ou vue matérialisée.
Conserver SQLAlchemy/PostgreSQL et des requêtes groupées par faits : population,
dernière révision, dépenses, décisions, dernières déclarations. Agréger chaque
relation un-à-plusieurs avant jointure pour éviter un produit demandes × tâches
× versions. Dédupliquer les activités pluriannuelles avant la somme globale.

Les contraintes/index vérifiés dans `models.py` comprennent l'unicité
projet/année du PTA, un projet actif par partenaire, les identités de révision,
une décision par demande/stage, une version par demande de confirmation et les
index partiels de demandes ouvertes. Ils protègent l'intégrité ; ils ne prouvent
pas que les nouvelles recherches par date seront optimales. Mesurer les requêtes
ciblées et leur plan lors de l'implémentation ; proposer un index seulement sur
preuve, sans migration anticipée dans cette étude.

Résumé et totaux calculés sur tout le scope, colonnes et tiroirs bornés. Pas de
chargement des binaires/documents ni de tous les snapshots historiques. Préserver
une lecture cohérente des faits liés sous les mécanismes de transaction/verrou
du dépôt ; un simple timestamp `generated_at` ne garantit pas un snapshot.
Pas de promesse de benchmark : aucun n'a été exécuté.

## 10. Phases proposées et critères d'acceptation

Ces phases décrivent la tranche désormais autorisée. Chaque phase se termine
par vérification ciblée puis revue par un agent indépendant qui n'a pas implémenté
la phase ; corrections par l'auteur puis retour au même reviewer. Les résultats
doivent être liés au candidat réel, sans assimiler revue et acceptation client.

| Phase | Livrable et fichiers principaux | Dépendances, complexité / risque | Acceptation et vérification |
| --- | --- | --- | --- |
| 1. Faits fiables et suivi consolidé | Lectures dans `planning/reporting.py`, partage ciblé avec `dashboard.py`/`execution.py`, schémas et rapport mode PTA | Présent plan approuvé ; élevée / élevé financier | Deux projets, activités pluriannuelles une fois, budgets approuvés, dépenses connues, corrections, ratios et physique exacts ; reversements partiels corrigés aussi dans ancienne réponse sans casser son contrat. Tests PostgreSQL de lectures et parcours financier existant. |
| 2. Période et disponibilité | Mode période, dates de décisions/déclarations, métadonnées communes | Phase 1 ; moyenne / élevé historique | Ancien PTA avec opération ultérieure inclus ; dernière déclaration avant filtre ; décisions annulées ultérieurement expliquées ; historique de dépenses null, jamais faux zéro ; bornes locales testées. Aucune migration. |
| 3. Scope, options, contributeurs et attention | Routes/hook de choix et détails, généralisation de `dashboard_attention_data` | Phase 1 ; moyenne / élevé droits | Tous projets autorisés par défaut, combinaisons invalides refusées, pagination et total exact ; une activité par ligne attention, trois puis tous, indépendant des filtres ; pas de fuite par compte/options. |
| 4a. Suivi PTA intégré | `WorkspaceOverview.jsx`, composants Dashboard cohérents, hooks, router, locales, invalidations | Phases 1 et 3 seulement ; moyenne / moyen | Suivi livrable indépendamment de la période : ordre approuvé, tableau transposé/single projet, reset/retour, aides accessibles, états incomplets. Parcours E2E et comparaison aux captures suivi. |
| 4b. Bilan intégré | Second onglet, dates, cartes/tableau de période et disponibilité | Phases 2 et 4a ; moyenne / moyen | Deux onglets, état conservé, aucune requête attention à l'ouverture directe du bilan ; comparaison aux captures bilan selon la décision supprimant l'attention. |
| 5. Compatibilité et clôture de la tranche | Régression anciens consommateurs, revue permissions disponibles, documentation des capacités réelles | Phases 1–4 ; moyenne / élevé accès | Admin sans élargissement, Partner reste désactivé, anciennes règles isolées ; GS/custom uniquement après phase 4 du plan de réunion et tests effectifs. Anciennes métriques/exports/notifications inchangés. Revue indépendante finale et limites restantes consignées. |

Chemin de livraison autonome du suivi : 1 → 3 → 4a, puis revue de régression
correspondante de la phase 5. L'intégration 2 → 4b peut suivre séparément ; ne pas
exposer un onglet bilan non opérationnel dans une livraison intermédiaire du suivi.
Le périmètre final reste les deux onglets, dont les dépenses historiques du bilan
explicitement indisponibles selon l'arbitrage.

Ne pas faire dépendre les phases internes de la future connexion SSO. Si les
permissions modulaires arrivent pendant l'implémentation, intégrer leur contrat
accepté plutôt que maintenir deux politiques ; faire une vérification d'accès
sur le candidat résultant. Pas de date de livraison estimée.

## 11. Vérification prévue, non exécutée

Réutiliser/étendre les suites existantes :

- `backend/tests/webapi/pta_dashboard/test_behavior.py` et
  `backend/tests/webapi/pta_metrics/test_behavior.py` : anciens contrats,
  null/zéro, approbations, transfert/retrait et refus Admin.
- `backend/tests/planning/test_dashboard_reads.py` : lectures groupées et
  protection de cycle de vie ; nouvelles collections et pagination.
- `backend/tests/execution/test_closure.py` : demandes partielles, plusieurs
  virements, obligation unique, clôture avant reversement et batch des statuts.
- Suites de correction de dépenses et tâches pondérées sous
  `backend/tests/execution/` : autorité corrigée sans réécriture d'approbation,
  correction à zéro, parent financier compté une fois, poids historiques absents.
- `backend/tests/partner_portal/test_disabled_access.py` : refus de connexion et
  d'accès aux anciennes routes, invitations/partages bloqués, catalogues internes
  préservés. Les anciens tests de finance close du portail inspectés à `d1fa4efd`
  sont une preuve de base, pas une suite actuelle : la phase 3 supprime notamment
  `test_partner_portal.py` et `test_partner_export.py`. Ne pas les restaurer ni
  réactiver le portail pour vérifier le Dashboard.
- `frontend/src/pages/Dashboard/` : sélection, erreurs, accès refusé, cache,
  attention/liens ; E2E `frontend/e2e/reports/metrics.spec.js` et parcours Dashboard
  existants à adapter en conservant les attentes des anciens rapports.
  `frontend/src/pages/Dashboard/pta-selection.test.jsx` doit rester une couverture
  de la sélection d'Exécution ; ajouter les vérifications de liens Dashboard
  historiques et de non-régression des branches Planning/Exécution partagées.

Scénarios d'acceptation prioritaires :

1. Deux partenaires/deux projets, un partenaire avec projet actif et projet clos,
   utilisateur avec un seul projet, aucun projet, PTA vide ; choix dépendants et
   remise à zéro. Les fixtures respectent l'unicité du projet actif.
2. Budget 100/900 et dépenses 50/90 : taux global 14 %, pas moyenne 30 %.
   Tâche connue zéro, tâche inconnue, sous-tâche inconnue, dépenses corrigées,
   budget nul et taux supérieur à 100 %. Aucun faux total complet.
3. Une activité à 100 % dans un projet et trois à zéro dans un autre : moyenne
   25 %, indépendamment des budgets. Démarrage à zéro, travaux terminés non clos,
   retard strict après date, ancien poids absent. Progressions 49,49 % et 49,50 % :
   moyenne exacte 49,495 %, affichée 49 %, sans arrondi intermédiaire à 49,50 %.
4. Parcours saisie → demandes partielles → autorisations → deux confirmations →
   clôture → reversement : le Dashboard et le détail convergent à chaque étape.
   Les dépenses peuvent précéder les paiements ; une approbation partielle ne
   devient pas une acceptation complète.
5. PTA antérieur, décision en décembre, transfert en janvier, correction de date
   et retour ultérieur : chacune des périodes conserve son sens ; une ancienne
   version ne compte pas deux fois. Cumul de dépenses jamais interprété en flux.
6. Action restante sur un autre projet après filtrage ; quatre dossiers dont un
   à plusieurs actions : aperçu trois, compteur quatre, pagination, décision puis
   rafraîchissement ; bilan sans attention pour chaque profil disponible.
7. Accès direct interdit, identifiant deviné, options/totaux/couverture/tiroirs
   sans fuite, changement d'utilisateur/révocation, réponse retardée après filtre.
   GS/permissions individuelles testés seulement avec leur infrastructure livrée.
8. Desktop/tablette/mobile, clavier et noms accessibles, chiffres longs exacts,
   absence de débordement, regroupement utile seulement, total non dupliqué pour
   un seul projet ; aucun export Dashboard ajouté.

Tests PostgreSQL jetables avec teardown, sans données persistantes ni comptes
partagés. Commencer par les tests des changements ; élargir seulement pour les
helpers partagés ou risques résiduels. Les parcours E2E doivent vérifier les faits
obtenus après des actions réelles, pas seulement des fixtures d'affichage.

## 12. Matrice de traçabilité

Statuts : **supporté**, **frontend**, **backend sans contrat**, **contrat API**,
**historique indisponible**, **dépendance métier**. Aucun changement de modèle
retenu ; les six clarifications métier ont été résolues.

| Exigence | Existant / manque | Changement et responsabilité | Dépendance / acceptation |
| --- | --- | --- | --- |
| Tous projets autorisés | Dashboard mono-PTA | **Contrat API**, reporting + page/hook | Ph.1/3 : mêmes totaux filtrés côté serveur |
| Deux perspectives indépendantes | Ancien `as_of` incomplet | **Contrat API**, branches S/P | Ph.2/4 : dates d'opérations sans filtre exercice |
| Quatre cartes par vue | Anciens ratios clôturés | **Contrat API + frontend**, serializers/page | Ph.1/4 : formules approuvées, mêmes faits que tableau |
| Budget approuvé | `approved_plans` réutilisable | **Supporté**, lecture groupée | Ph.1 : révision effective, retraits exclus |
| Dépenses cumulées | `actual_spent`, parent consolidé | **Supporté**, agréger sans nouvelle éligibilité | Ph.1 : partiel/retourné/corrigé compté correctement |
| Dépenses acceptées | `realization_validated` dérivé | **Contrat API**, reporting | Ph.1 : distinctes de clôture et de demande partielle |
| Reversements fiables | Défaut confirmation par activité | **Backend sans contrat**, `dashboard.py` | Ph.1 : rapprochement partiel et zéro, forme ancienne conservée |
| Dépenses par période | Pas de mouvements datés | **Historique indisponible**, serializer/UI | Ph.2 : null explicite, pas de migration ni backfill |
| Zéro/incomplet | null et compte partiellement existants | **Contrat API + frontend**, disponibilité | Ph.1/2 : sous-total qualifié et ratios bloqués |
| Moyenne physique | Calcul pondéré interne existant, ancien KPI administratif | **Contrat API**, reporting/task_hierarchy ; UI | Ph.1 : moyenne des activités, poids internes conservés |
| Physique/admin séparés | États disponibles | **Frontend + API**, synthèse | Ph.4 : trois états exclusifs, clôture/retard séparés |
| Comparaison projet/partenaire | Liste non consolidée | **Contrat API + frontend**, tableau | Ph.1/4 : groupement historique utile, total exact global |
| Filtres dépendants | Choix mono-projet/année | **Contrat API + frontend**, options/router | Ph.3/4 : sole project exact, reset, restauration |
| Attention globale main seulement | Dépendance PTA, aperçu trois | **Contrat API + frontend**, dashboard_attention_data/hook | Ph.3/4 : count par activité, filtres ignorés, bilan ne charge pas |
| Ordre par rôle | Présentation existante différente | **Frontend**, page | Ph.4 : ordre selon captures, aucun droit créé |
| Droits et cache | Politiques internes et purge existantes | **Supporté à réutiliser**, query/auth/hooks | Ph.1–5 : exclusion avant chaque somme/compte |
| GS et permissions directes | Planifiés, non livrés | **Dépendance métier/technique**, plan de réunion | Ph.5 conditionnelle : pas de faux support |
| Partner normal | Projection historique isolée, accès désactivé dans l'arbre de travail phase 3 | **Supporté à préserver**, refus d'accès et contrats historiques | Aucune réactivation ; préparation compatible finance close |
| Branche et PR | Dashboard non implémenté | Branche dédiée, revue et PR finale vers `main` | Aucun merge, auto-merge ou déploiement ; autres travaux exclus de la PR |
| Pas de présentation ni export | Retirés du besoin | Exclusion du plan | Aucun travail dédié à ces fonctionnalités |
| Performance simple | Batch budgets, détail potentiellement N+1 | **Backend**, lectures groupées | Ph.1–3 : requêtes bornées, total indépendant des pages |
| Documents/notifications/autres rapports | Workflows existants | **Supporté, hors modification** | Ph.5 : régressions ciblées uniquement |

## 13. Risques, revue et état de préparation

Risques principaux : confondre décisions historiques et autorité effective,
additionner les versions/les années, perdre les restrictions dans une agrégation,
prendre une dépense inconnue pour zéro, recopier le défaut de reversement ou
promettre des rôles qui ne sont pas encore livrés. Les choix et contrôles ci-dessus
répondent à ces risques ; ils ne constituent pas encore une preuve d'exécution.

Aucune question métier supplémentaire bloquante identifiée après les six réponses.
Les propositions de contrat et le sens événementiel du bilan sont soumis à la
revue de ce plan avant exécution. Un besoin ultérieur de flux nets d'autorisation
ou de véritables dépenses mensuelles constituerait un changement de périmètre.

Évidence de cette étude : lecture des sources, guides et captures ; inspection
statique du HTML/CSS/JavaScript. La tentative de lancement Chromium via Playwright
a échoué au sandbox (`Operation not permitted`) avant ouverture du prototype.
Aucune interaction navigateur n'est revendiquée. Aucun test runtime ni benchmark
n'a été lancé pour cette modification documentaire. Les fichiers de tests cités
sont des preuves de couverture existante inspectée, pas des résultats rejoués.

### Préparation à l'implémentation

- Prêt à être autorisé : suivi consolidé, correction de la lecture des reversements,
  navigation/attention et bilan limité aux données fiables avec indisponibilités
  explicites. Le suivi dispose de son propre chemin de livraison.
- Contrats à créer : rapport consolidé, options dépendantes, contributeurs et
  attention globale. Aucun contrat existant n'est modifié par cette étude.
- Réutilisable : règles de finance/pondération, droits, transport, cache, formats
  et composants partagés. Aucun changement de persistance retenu.
- Bloqué hors tranche : véritables flux historiques de dépenses sans nouvelles
  données fiables ; GS/permissions configurables avant leur infrastructure ;
  activation Partenaire sans décision ultérieure. Aucune question métier ouverte
  supplémentaire n'est nécessaire pour le périmètre retenu.
- À vérifier pendant l'implémentation : coût réel des nouvelles requêtes, fidélité
  du rendu interactif et compatibilité avec les travaux d'accès concurrents.

### Contrôles et revue du document

Le 28 décembre 2026 : `git status --short`, `git diff --stat`, lecture directe du
nouveau fichier et `git diff --no-index --stat /dev/null
docs/dashboard-implementation-plan.md` distinguent ce document non suivi des
travaux applicatifs préexistants/concurrents. `git diff --no-index --check
/dev/null docs/dashboard-implementation-plan.md` ne relève aucun défaut d'espacement
dans le document. Un contrôle Python 3 en lecture seule confirme les huit liens
locaux, la syntaxe des deux exemples JSON et la cohérence du nombre de colonnes
des tableaux. Les chemins de modules non existants sont explicitement proposés.
Lors du premier contrôle, `git diff --check` avait signalé une ligne vide finale dans
`backend/tests/partner_portal/test_partner_portal.py`, hors de cette tâche ; elle
n'a pas été modifiée ici. La phase 3 a depuis supprimé ce fichier ; cette ancienne
observation n'est pas un résultat du candidat actuel. Aucun succès global des
travaux concurrents n'est revendiqué.

Deux reviewers indépendants, `final_document_audit` et `final_standards_audit`,
ont lu le document réel, les exigences et les sources pertinentes sans éditer.
Leurs constats sur la livraison indépendante du suivi et l'arrondi de la moyenne
ont été corrigés puis revérifiés. Aucun blocage documentaire restant identifié.
Les premières tentatives avec les anciens agents sans accès fichiers ne sont
pas utilisées comme preuve de cette revue. Les leçons pertinentes ont été lues ;
aucun ajout à `tasks/lessons.md` n'est nécessaire pour cette étude.

Relecture demandée après clarification des KPI/API et de la livraison Git : les
deux mêmes reviewers ont inspecté le candidat et le diff avec la copie avant
revue `/tmp/dashboard-plan-before-review.md`. Trois précisions ont été intégrées
et revérifiées : préserver les branches Planning/Exécution du composant partagé,
convertir explicitement les anciens liens PTA, et référencer les tests actuels
de désactivation Partenaire. Les clauses branche/PR sans fusion et le tableau de
continuité des KPI ont également été relus. Aucun blocage restant identifié.
Le contrôle `git diff --no-index --check` contre cette copie ne signale aucun
défaut ; les huit liens, deux exemples JSON et colonnes des tableaux ont été
revérifiés. Aucun test runtime requis pour cette relecture documentaire.

Ces contrôles antérieurs portaient uniquement sur le plan ; les changements
autorisés ensuite sont suivis ci-dessous.

## 14. Suivi de l'implémentation autorisée

- Phases 1–4 implémentées sur la branche : quatre lectures Dashboard, deux vues,
  filtres et anciens liens, contributions, attention globale, disponibilité
  explicite, calculs XOF exacts et physique distinct de la clôture.
- Aucun modèle/migration, mode présentation, export Dashboard ni droit nouveau.
  Les anciens rapports conservent leurs ratios de clôture ; leur lecture du
  reversement additionne désormais toutes les confirmations partielles.
- Adaptation justifiée après revue : les seuls candidats à reversement déjà
  confirmés et terminés conservent la relecture des révisions **approuvées**
  nécessaire à `verified_financial_basis`. Les brouillons historiques sont exclus,
  les autres activités ne chargent pas cet historique. Le loader groupé existant
  est déplacé vers `planning/operations/execution_read_facts.py`, partagé avec
  History et les lectures de reversement ; aucune vérification d'intégrité n'est
  remplacée par une simple égalité de montants.
- Les reviewers indépendants `dashboard_backend_audit` et `dashboard_ui_audit`
  ont inspecté les exigences, le diff et les nouveaux fichiers, sans éditer.
  Leurs corrections (keyset, batch, ordre Partenaire, couverture, unités, aide et
  noms accessibles, actualisation attention) ont été apportées puis revérifiées.
- Phase 5 : vérifications ciblées et revue indépendante effectuées ; livraison
  par PR sur `feature/consolidated-dashboard`, sans fusion ni déploiement.
  GS/permissions et l'intégration de la désactivation Partenaire restent hors
  de cette tranche. Le travail concurrent sur `main` n'a pas été modifié.

### Preuves du candidat — 28 décembre 2026

Source : worktree isolé `/tmp/mjl-consolidated-dashboard`, branche
`feature/consolidated-dashboard`, base `d1fa4efd3c69f658223fc5848eeb224f3af1db42`.
`main` a avancé indépendamment pendant ce travail ; aucune réécriture ni reprise
de ses modifications concurrentes. Aucun schéma/migration ajouté ; les tests
utilisent les migrations existantes sur des bases PostgreSQL jetables propres
à cette tâche (socket privé, port 55439). Aucun test sur la base partagée.

- Backend : depuis `backend`, `python /tmp/run-dashboard-tests.py
  tests/webapi/pta_dashboard
  tests/webapi/audit_history/test_groups.py::test_activity_status_matches_execution_without_per_row_queries
  tests/webapi/audit_history/test_groups.py::test_group_navigation_and_unresolved_evidence
  tests/execution/test_expense_correction.py::test_correction_submission_cancels_approved_untransferred_payment
  -q --tb=short --show-capture=no` : **18 succès, 1 échec de fixture**.
  La fixture de transfert tentait de déplacer les dates de tâches déjà terminées.
  Après conservation de ces dates et choix explicite du PTA cible, la reprise
  ciblée du seul test History concerné : **1 succès** (14,40 s).
  Il ne s'agit pas d'une nouvelle exécution complète des 19 tests.
- Ces contrôles couvrent notamment montants partiels/inconnus/zéro, dépenses
  avant paiement, taux consolidé pondéré par budget, moyenne physique et
  sous-tâches, anciennes pondérations indisponibles, corrections de dates,
  autorité annulée versus décision historique, isolation Admin, keyset après
  traitement d'une ligne, ordre Partenaire et nombre de requêtes stable.
  Deux anciennes fixtures Dashboard ont été corrigées pour respecter
  l'approbation préalable du reversement et les PTA traversés par les dates.
- Frontend : `npx vitest run src/pages/Dashboard/dashboard.test.jsx
  src/pages/Dashboard/consolidated-dashboard.test.jsx
  src/pages/Dashboard/dashboard-metrics.test.js
  src/pages/Dashboard/pta-selection.test.jsx` : **4 fichiers, 17 tests réussis**.
  `MJL_PLAYWRIGHT_PORT=54882 npx playwright test
  e2e/auth/dashboard-profile.spec.js` : **3 tests réussis**. Les attentes
  obsolètes du navigateur ont été alignées sur la liste `/ptas` et le lien Admin
  qui ouvre Utilisateurs avant le bouton explicite d'invitation.
- Navigateur connecté aux vraies API avec données jetables :
  `python /tmp/run-dashboard-tests.py -p tests.conftest
  /tmp/test_dashboard_browser.py -q -s --tb=short --show-capture=no` : **1 succès**.
  Deux dépenses enregistrées via API depuis Chromium donnent exactement
  **14 % financier et 60 % physique** ; contributions, aide clavier, largeurs
  1440/768/390 et vue période indisponible sans requête attention vérifiées.
  Captures desktop/mobile inspectées directement. Ce harness temporaire local
  n'est pas une suite CI maintenue et aucune donnée de démonstration n'est livrée.
- `npm run build`, ESLint/Prettier sur les fichiers frontend modifiés,
  `ruff check` et `ruff format --check` sur les fichiers Python modifiés,
  validation du document OpenAPI et `git diff --check` : succès.
  Artifact navigateur : `frontend/dist/assets/index-B-Kpgqsd.js`, SHA-256
  `801bf3cd27106a7533ecbfe43f18d6c9963897bbd0cdf3fc605d70a9cad62716`.
- `mypy app AppMain` reste en échec : **82 diagnostics dans 20 fichiers**, contre
  **85 dans 21 fichiers** sur la base intacte. Comparaison sans numéros de ligne :
  aucun diagnostic nouveau. Ce défaut préexistant reste explicitement ouvert ;
  aucune réussite globale du typage n'est revendiquée.
- Documentation : état/diff/stat, lecture directe des nouveaux fichiers et
  vérification des liens locaux. Les inspirations ignorées par Git ont seulement
  été copiées dans le worktree pour cette vérification ; elles ne sont pas livrées.
  Les leçons pertinentes ont été évaluées, sans ajout redondant.

Les premières exécutions intermédiaires en échec sont conservées dans les logs
locaux `/tmp/dashboard-*.log` ; seules les preuves finales et reprises ciblées
ci-dessus qualifient ce candidat. Aucun test exhaustif, benchmark global,
acceptation métier ou validation de production n'est revendiqué. La revue
indépendante ne vaut pas autorisation de fusion ni d'implémenter la phase suivante.


## 15. Corrections après revue utilisateur

Demande du 28 décembre 2026 : corriger les deux constats P2, rapprocher le rendu
réel des inspirations et retirer les contrôles « ? ». Le candidat reste dans
`/tmp/mjl-consolidated-dashboard`, sur `feature/consolidated-dashboard`, au-dessus
de `83841ac4`. L’utilisateur a autorisé le commit et la mise à jour de la PR #2
le 28 décembre 2026. Livraison sur la branche dédiée, sans fusion ni déploiement.
Aucun changement dans le worktree concurrent.

- Année : après changement de projet/partenaire, vérifier la sélection via les
  options autorisées ; conserver une année disponible, revenir à l'année courante
  sinon. Attendre la résolution des anciens liens PTA avant de réconcilier.
- Disponibilité : le résumé du tiroir utilise le même rendu que les cartes et
  cellules, avec avertissement et couverture des montants partiels, indépendamment
  de la page de contributeurs visible.
- Visuel : onglets soulignés, filtres dimensionnés selon la référence, largeur
  Dashboard 1600 px sans modifier les autres pages, actions textuelles, en-tête
  et lignes d'attention compacts, légende physique avec nombres/pourcentages,
  séparateurs financiers et tableaux empilés aux petites largeurs selon le HTML.
  Aide accessible depuis le libellé, via le Popover existant ; aucun bouton « ? ».
  Typographie en rem et palette approuvée. Les faits métier restent prioritaires
  sur les chiffres de démonstration : pas d'attention en période et dépenses
  historiques toujours indisponibles.
- Références inspectées : captures Agent/Superviseur/Validateur dans
  `docs/inspiration/dashboard/` et règles finales `rd-*` du HTML
  `docs/inspiration/mjl-prototype.html`. Comparaison directe à 1848 px, puis
  captures à 768/390 px ; les fixtures navigateur restent isolées dans les tests.
- Régressions : ajout de deux cas de changement de projet (année valide/invalide)
  et d'un cas de résumé partiel avec contributeurs sur plusieurs pages. Les
  échecs attendus ont précédé les corrections. Une première tentative de test du
  tiroir manquait l'adaptation `showModal` de jsdom ; corrigée avant le vrai RED.
- Vérifications : `npx vitest run src/pages/Dashboard/consolidated-dashboard.test.jsx
  src/pages/Dashboard/dashboard.test.jsx src/pages/Dashboard/dashboard-metrics.test.js
  src/pages/Dashboard/pta-selection.test.jsx` : **20 tests réussis / 4 fichiers**.
  Une revue indépendante a reproduit ces 20 succès. `npm run build`, ESLint et
  Prettier sur les fichiers touchés passent. Le premier navigateur a échoué sur
  un nom de rôle erroné dans la nouvelle fixture ; le rôle réel
  `AGENT_VERIFICATEUR` est maintenant utilisé.
- `MJL_PLAYWRIGHT_PORT=54882 npx playwright test
  e2e/auth/dashboard-layout.spec.js e2e/auth/dashboard-profile.spec.js` :
  six scénarios Agent/Superviseur/Validateur, retour Planning, profil et Admin ;
  vérification du clavier, retour du focus, absence de « ? », ordre des sections,
  montants indisponibles et absence de débordement. **6 tests réussis en 11,6 s**
  après la correction rem (`/tmp/dashboard-corrections-rem-browser.log`).
  Build final : `/tmp/dashboard-corrections-rem-build.log` ; artifact
  `frontend/dist/assets/index-B8LTkzBX.js`, SHA-256
  `214363f873ae21c286321567b2b7b212a39f027e84a9de48ef532995762385c3`.
  Les 20 tests unitaires précèdent uniquement cette dernière conversion CSS ;
  ESLint/Prettier et les six tests navigateur ont été repris après celle-ci.
- Aucun backend, API, modèle ou migration modifié ; pas de nouvelle exécution
  backend ni de connexion à PostgreSQL pour cette correction frontend. Les limites
  de typage et d'intégration de la section 14 demeurent. La revue indépendante
  `fresh_spec_review` a levé les constats fonctionnels ; `fresh_standards_review`
  a confirmé la correction rem et les preuves finales. Aucun constat bloquant
  restant dans leurs périmètres. Documentation relue, liens locaux vérifiés et
  `git diff --check` réussi. Ces corrections sont livrées dans la PR #2 après
  autorisation explicite de l’utilisateur ; les vérifications runtime ci-dessus
  ne sont pas présentées comme de nouvelles exécutions lors du commit.
