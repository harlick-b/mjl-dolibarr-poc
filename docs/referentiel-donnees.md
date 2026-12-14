# Référentiel des données de SIGRE

> Périmètre daté : ce livrable décrit les sources du 8 décembre 2026, et non
> l’ensemble de la configuration VM actuelle. Les ajouts MinIO et Vault ne sont
> pas tous décrits ici. Actualiser ce document avant remise au client selon le
> [plan documentaire](plan-livrables-documentaires.md). L’[état du projet](project-status.md)
> et le [guide VM](../deploy/vm/README.md) décrivent les limites actuelles.

Version du 8 décembre 2026.

## 1. Objet et plan de lecture

SIGRE permet de programmer des activités, d’en faire approuver le contenu, de
suivre leur réalisation et d’enregistrer leurs demandes financières. Il conserve
les décisions et les corrections afin d’expliquer comment un dossier a évolué.
Il n’effectue pas de paiement bancaire et ne tient pas de grand livre comptable.

Ce référentiel s’adresse aux équipes métier, de test, de sécurité et de maintenance.
Il réunit le dictionnaire des données, le modèle conceptuel (MCD), le modèle logique
(MLD), le schéma physique (SPD) et les responsabilités de gestion des données.
Ici, SPD signifie « Schéma physique des données » : la traduction des données dans
PostgreSQL. Les noms techniques sont conservés pour permettre à une équipe de
maintenance de retrouver les structures sans devoir deviner leur correspondance.

Commencer par les sections 2 à 4 pour comprendre les objets et leur histoire.
Les sections 5 et 6 expliquent leur organisation et leurs protections en base.
La section 7 donne les champs table par table ; la section 8 décrit leur gestion.

La description porte sur le code de référence `2c0f8cd9` et les migrations jusqu’à
`0059_reviewer_summary_delivery`. Les 39 tables applicatives sont recensées dans
les modèles et les créations de tables des migrations. Le catalogue décrit les
colonnes déclarées par les modèles ; les protections décrites en section 6 sont
recoupées avec les migrations et les traitements. Il ne s’agit pas d’un relevé
d’une base de production ni d’un script SQL à exécuter. La table technique
`alembic_version` conserve séparément l’identifiant de migration appliqué.

Le périmètre expliqué est celui des utilisateurs internes. Certains noms de
colonnes historiques ou réservés à un périmètre externe apparaissent dans le
catalogue pour ne pas masquer la structure physique ; aucun parcours externe
n’est décrit. Les documents et leurs octets sont conservés dans PostgreSQL.

## 2. Vocabulaire et règles de lecture

| Terme                    | Sens dans SIGRE                                                                                               |
| ------------------------ | ------------------------------------------------------------------------------------------------------------- |
| Organisme                | Structure à laquelle sont rattachés les projets. Son nom technique est `pta_partner`.                         |
| Projet                   | Ensemble d’activités d’un organisme, organisé en plans annuels.                                               |
| PTA                      | Planification des activités sur l’année : un projet et une année.                                             |
| Activité                 | Dossier portant une référence stable, une programmation, des tâches et un historique.                         |
| Tâche                    | Élément de réalisation d’une activité. Le nom technique historique est `operation`.                           |
| Sous-tâche               | Élément détaillé d’une tâche.                                                                                 |
| Affectation              | Période pendant laquelle un Agent est responsable d’une activité ou un Superviseur est affecté à un projet.   |
| Contribution             | Trace d’une participation au dossier, utilisée notamment pour empêcher les contrôles non indépendants.        |
| Révision                 | Copie datée des faits soumis à validation ; plusieurs révisions peuvent concerner une même activité.          |
| Décision                 | Prévalidation, approbation ou retour, conservé avec son auteur et sa date.                                    |
| Déclaration de règlement | Enregistrement dans SIGRE d’un virement ou reversement effectué hors de l’application.                        |
| Retrait logique          | Conservation de la ligne et de son histoire, avec une date de retrait qui la distingue des éléments courants. |

### Montants, pourcentages et dates

Les montants sont des entiers exacts en francs CFA, devise XOF, sans centimes.
Le stockage `BIGINT` permet des valeurs jusqu’à 9 223 372 036 854 775 807 ; les
montants métier et leurs cumuls restent soumis aux contrôles de borne. Un budget
prévu peut être nul. Une demande financière porte sur un montant strictement
positif. Une dépense inconnue (`NULL`) ne doit jamais être confondue avec une
dépense renseignée à zéro.

Les pondérations et avancements sont stockés en points de base : 100 représente
1 %, 2 500 représente 25 % et 10 000 représente 100 %. Les nouvelles saisies
acceptent des pourcentages entiers ; des données historiques peuvent conserver
une précision plus fine. Une tâche avec sous-tâches est calculée à partir de ses
enfants ; il ne faut pas additionner sa valeur agrégée et celles des sous-tâches.

Une date prévue ou déclarée utilise `DATE`, sans heure. Un événement enregistré
utilise un horodatage avec fuseau (`TIMESTAMP WITH TIME ZONE`) : le fuseau
d’affichage ne change pas l’instant conservé. La date quotidienne des
récapitulatifs est calculée dans le fuseau Africa/Porto-Novo.

### Budgets et avancement calculés

Au stade du brouillon, la somme des budgets des tâches ne peut pas dépasser le
budget de l’activité lorsqu’il est renseigné. La somme des budgets des sous-tâches
ne peut pas dépasser celui de leur tâche. À la soumission, les égalités deviennent
obligatoires : budget de l’activité = somme des budgets des tâches ; budget d’une
tâche détaillée = somme des budgets de ses sous-tâches.

Les pondérations renseignées ne peuvent pas dépasser 100 % au total, même en
brouillon. À la soumission, chaque tâche et sous-tâche a une pondération strictement
positive ; la somme vaut exactement 100 % entre les tâches, et exactement 100 %
entre les sous-tâches d’une même tâche.

L’avancement d’une tâche détaillée est la moyenne des avancements de ses
sous-tâches, pondérée par leurs poids. Celui de l’activité est calculé de la même
façon à partir des tâches. Le calcul utilise les poids de la programmation
approuvée, pas ceux d’une modification encore en préparation.

Exemple : une tâche pesant 60 % est réalisée à 100 %, une autre pesant 40 % est
réalisée à 25 %. L’activité avance à `60 × 100 / 100 + 40 × 25 / 100 = 70 %`.
Le budget ne sert pas de poids dans ce calcul.

Pour reproduire le calcul exact, convertir poids et avancements en points de
base, calculer `S = somme(poids × avancement)`, puis prendre la partie entière de
`(S + 5 000) / 10 000`, plafonnée à 10 000. Cet arrondi conserve deux décimales
de pourcentage. Si le résultat atteint 10 000 alors qu’au moins un élément n’est
pas à 10 000, il est ramené à 9 999 : l’arrondi seul ne doit pas annoncer 100 %.

Un avancement manuel renseigné est utilisé en priorité. À défaut, pour un élément
pondéré, le calcul utilise 100 % s’il est marqué terminé et 0 % sinon. Pour une
ancienne donnée non pondérée sans avancement manuel, l’avancement reste inconnu.
Si une pondération ou un avancement nécessaire manque, l’avancement agrégé de
l’activité est indisponible ; aucune pondération égale n’est inventée.

Le total des dépenses connues ne prouve pas que toutes les dépenses sont connues.
Le solde est calculé comme budget approuvé moins dépenses retenues uniquement
lorsque toutes les dépenses nécessaires sont renseignées. L’écart d’une tâche
est sa dépense moins son budget approuvé ; il reste inconnu sans dépense saisie.
Une correction approuvée peut fournir le total effectif retenu, sans modifier les
copies historiques. Le calcul d’un reliquat ne suffit pas à autoriser un
reversement : les approbations et déclarations exigées restent nécessaires.

### Identité, état et version

Une référence comme celle d’une activité sert à retrouver un dossier. Son
identifiant technique sert aux relations entre tables. La plupart des identifiants
sont des identifiants universellement uniques (UUID) représentés dans des colonnes texte de 36 caractères, pas dans le
type natif PostgreSQL `UUID`.

L’état indique où en est le traitement. La version détecte qu’un autre utilisateur
a modifié le dossier entre sa lecture et son enregistrement. Le numéro de
révision, lui, identifie les faits soumis au circuit de validation : ces trois
notions ne sont pas interchangeables.

## 3. Modèle conceptuel des données (MCD)

### Organisation et réalisation

```mermaid
erDiagram
    ORGANISME ||--o{ PROJET : regroupe
    PROJET ||--o{ PTA : organise
    PROJET ||--o{ ACTIVITE : porte
    ACTIVITE ||--o{ TACHE : comprend
    TACHE ||--o{ SOUS_TACHE : detaille
    CATEGORIE o|--o{ TACHE : classe
    COMPTE ||--o{ AFFECTATION_AGENT : recoit
    ACTIVITE ||--o{ AFFECTATION_AGENT : conserve
```

`||` signifie exactement un ; `o|` zéro ou un ; `o{` zéro à plusieurs.
Un brouillon peut encore ne contenir aucune tâche ou ne pas avoir de catégorie.
Les conditions de soumission sont plus strictes que ces cardinalités de stockage.
Un organisme ne peut avoir qu’un projet actif à la fois, mais conserve ses projets
clôturés. Un projet possède au plus un PTA pour une même année.

Une activité appartient au même projet pendant sa vie. Son affichage dans les
PTA suit les années couvertes par sa période approuvée. Le brouillon d’une
modification ne change pas cette appartenance avant approbation.

### Programmation, décisions et finances

```mermaid
erDiagram
    ACTIVITE ||--o{ REVISION : conserve
    REVISION ||--o{ DECISION_PROGRAMMATION : recoit
    COMPTE ||--o{ DECISION_PROGRAMMATION : prend
    ACTIVITE ||--o{ DEMANDE_FINANCIERE : concerne
    DEMANDE_FINANCIERE ||--o{ DECISION_FINANCIERE : recoit
    COMPTE ||--o{ DECISION_FINANCIERE : prend
    ACTIVITE ||--o{ PIECE : documente
    PIECE ||--o| RETRAIT_PIECE : conserve
```

« Demande financière » regroupe ici plusieurs objets distincts : financement
complémentaire, décaissement, virement, reversement et déclaration sans dépense.
Ce regroupement facilite la lecture ; il n’existe pas de table générique unique
pour ces demandes.

La déclaration d’un règlement est distincte de l’autorisation. Par exemple,
l’approbation d’un virement autorise son traitement ; sa déclaration enregistre
ensuite le montant et la date effectivement déclarés. Une correction de cette
déclaration crée une nouvelle version avec un motif.

## 4. Données courantes et faits conservés

### Programmation et contrôle

L’activité porte ses valeurs courantes. À chaque soumission, une révision conserve
les valeurs examinées, les tâches, les sous-tâches, les affectations et les faits
nécessaires au contrôle. Les décisions visent cette révision précise. Les
révisions et décisions passées ne sont pas réécrites pour ressembler au dossier
courant.

| Code d’état de l’activité | Sens                                                       |
| ------------------------- | ---------------------------------------------------------- |
| `draft`                   | Brouillon initial.                                         |
| `amendment_draft`         | Modification en préparation d’une activité déjà approuvée. |
| `submitted`               | Soumise au Superviseur.                                    |
| `prevalidated`            | Prévalidée, en attente de décision définitive.             |
| `returned_supervisor`     | Retournée par le Superviseur.                              |
| `returned_validator`      | Retournée par le Validateur.                               |
| `approved`                | Programmation approuvée.                                   |
| `withdrawn`               | Activité retirée définitivement.                           |
| `closed`                  | Activité clôturée.                                         |

Les identifiants de modification, de retrait et de transfert indiquent la nature
du circuit en cours ; ils n’impliquent pas trois tables de demandes supplémentaires.
Les demandes financières utilisent `submitted`, `prevalidated`, `returned`,
`approved` et `cancelled`. Une décision conserve `prevalidated`, `approved` ou
`returned`. Une annulation conserve son auteur, sa date et son motif.

### Comptes, connexion et messages

| Donnée                           | Valeurs et signification                                                                                                                                                                                                        |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| État du compte                   | `pending` : invitation en attente ; `active` : compte actif ; `inactive` : compte désactivé.                                                                                                                                    |
| Profil interne                   | `ADMIN_PLATEFORME` : Admin technique ; `AGENT_SAISIE` : Agent ; `AGENT_VERIFICATEUR` : Superviseur ; `VALIDATEUR_DEFINITIF` : Validateur.                                                                                       |
| Contexte de connexion            | `anonymous` : non authentifié ; `pending` : vérification en cours ; `verified` : authentifié ; `revoked` : révoqué.                                                                                                             |
| Invitation, récupération ou code | `prepared` : préparé ; `delivered` : envoi enregistré comme réussi ; `consumed` : utilisé. Une invitation peut aussi être `revoked`, révoquée. L’expiration est contrôlée par sa date et n’est pas un état supplémentaire.      |
| Tentative de courriel            | `unconfirmed` : résultat non confirmé ; `delivered` : envoi signalé comme réussi ; `failed` : échec ; `uncertain` : résultat incertain ; `skipped` : envoi écarté. Aucun de ces codes ne prouve la lecture dans une boîte mail. |

### Transfert et appartenance annuelle

Une activité conserve un seul `pta_id` enregistré, ainsi qu’une `placement_year`.
Il n’existe pas de table d’association activité-PTA. Pour les activités approuvées,
la présence dans chaque PTA du projet est calculée à partir de la période de la
révision approuvée. Tous les PTA des années couvertes doivent exister avant la
soumission correspondante.

Exemple : une activité commencée en 2026 et prolongée jusqu’en 2027 peut apparaître
dans les deux PTA. Une activité entièrement reportée en 2027 avec un début approuvé
en 2027 n’appartient plus au PTA actif 2026, mais son ancienne programmation reste
dans l’historique. Les réalisations déjà enregistrées ne sont pas effacées par le
transfert. Les montants ne sont pas ventilés automatiquement entre années ; les
vues annuelles concernées signalent les risques de double comptage.

Les demandes financières non encore validées sont annulées à l’approbation du
transfert selon leur état. Les approbations conservées restent liées à la même
activité ; l’année de création de la demande n’est pas réécrite.

### Dépenses et corrections

Les dépenses courantes des tâches ou sous-tâches servent au suivi de réalisation.
Une correction approuvée peut modifier ce montant courant. Les faits initiaux,
les montants avant et après correction, les auteurs et les décisions restent
conservés dans les révisions. Il serait donc incorrect de dire que toute colonne
de dépense est définitivement immuable dès sa première saisie.

La correction n’est pas une écriture comptable d’annulation dans un grand livre.
C’est un traitement contrôlé des données financières de SIGRE. Les décisions
approuvées et leur base historique restent protégées. Le montant de reversement
requis repose sur la différence positive entre allocation et dépenses retenues ;
les reliquats ne sont pas redistribués à une autre activité.

### Contenu des données structurées JSONB

`JSONB` stocke des objets et listes structurés dans PostgreSQL. Ces données ne sont
pas un champ libre à réinterpréter par chaque lecteur.

| Donnée                                 | Contenu et rôle                                                                                                                                                                                                                                                                                                |
| -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Révision de programmation : `snapshot` | Organisme, projet, PTA, activité, programmation, liste `operations` des tâches et leurs `subtasks`, catégories, Agents, soumissionnaire, contributions et instant de soumission. Une modification ajoute sa base approuvée et son motif ; un retrait, un transfert ou une correction ajoute ses faits propres. |
| Demande financière : `snapshot`        | Faits financiers au moment de la soumission et exclusions de contrôle. Le financement conserve notamment les allocations ancienne et nouvelle ; les autres familles conservent les faits nécessaires à leur examen.                                                                                            |
| `amendment_expense_facts`              | Montants totaux avant/après, éléments corrigés avec identifiants de tâche et sous-tâche, montants individuels, états avant/après et comptes exclus de la décision.                                                                                                                                             |
| `excluded_reviewer_ids`                | Identifiants des comptes qui ne peuvent pas examiner le dossier. Cette liste figée n’est pas une simple liste des Agents affectés aujourd’hui.                                                                                                                                                                 |
| Audit : `business`                     | Contexte métier de l’événement : dossier, action et faits utiles à la lecture de l’historique. Son contenu dépend du type d’action.                                                                                                                                                                            |
| Audit : `details`                      | Informations techniques bornées de l’événement ; ne doit pas contenir de secrets.                                                                                                                                                                                                                              |
| Récapitulatif : `item_ids`             | Identités des demandes retenues lors de la tentative d’envoi, pour distinguer les dossiers déjà présentés.                                                                                                                                                                                                     |

Les montants des copies structurées sont fréquemment représentés par des chaînes
décimales pour préserver leur exactitude. Les consommateurs doivent respecter le
contrat de chaque objet ; il ne faut pas remplacer un montant inconnu par zéro.

## 5. Modèle logique des données (MLD)

Les noms techniques ci-dessous désignent des tables. Les liens dessinés donnent
les relations principales ; les clés composées et relations complémentaires sont
précisées ensuite et dans le dictionnaire.

```mermaid
erDiagram
    pta_partner ||--o{ pta_project : partner_id
    pta_project ||--o{ pta_annual : project_id
    pta_annual ||--o{ pta_activity : pta_id
    pta_activity ||--o{ pta_operation : activity_id
    pta_operation ||--o{ pta_subtask : task_id
    pta_activity ||--o{ pta_activity_revision : activity_id
    pta_activity_revision ||--o{ pta_activity_revision_decision : revision_id
    pta_project ||--o{ pta_project_supervisor : project_id
    auth_user ||--o{ pta_project_supervisor : supervisor_id
    auth_user ||--o{ pta_activity_agent_assignment : agent_id
    pta_activity ||--o{ pta_activity_agent_assignment : activity_id
```

Le lien `pta_annual` vers `pta_activity` représente le rattachement enregistré,
pas toutes les présences calculées dans les rapports annuels.

```mermaid
erDiagram
    pta_activity ||--o{ pta_disbursement_request : activity_id
    pta_disbursement_request ||--o{ pta_disbursement_decision : request_id
    pta_disbursement_request ||--o{ pta_virement_request : disbursement_request_id
    pta_virement_request ||--o{ pta_virement_decision : request_id
    pta_virement_request ||--o{ pta_virement_confirmation : request_id
    pta_virement_confirmation ||--o{ pta_reversement_declaration : confirmation_id
    pta_activity ||--o{ pta_reversement_request : activity_id
    pta_reversement_request ||--o{ pta_reversement_decision : request_id
    pta_reversement_request o|--o{ pta_reversement_declaration : reversement_request_id
    pta_activity ||--o{ pta_funding_request : activity_id
    pta_funding_request ||--o{ pta_funding_decision : request_id
    pta_activity ||--o{ pta_zero_spending_declaration : activity_id
    pta_zero_spending_declaration ||--o{ pta_zero_spending_decision : declaration_id
```

Le lien d’une déclaration de reversement vers sa demande peut être absent pour
les déclarations historiques. Cela ne permet pas de contourner l’approbation
exigée pour les nouvelles demandes.

Les comptes portent les invitations, récupérations, contextes de connexion et
codes à usage unique (OTP). Les notifications référencent leur destinataire et le dossier concerné.
`pta_financial_workflow_notification.request_kind` sélectionne la famille de
`request_id` : cette relation est contrôlée par l’application, pas par une clé
étrangère vers une table générique inexistante.

### Relations composites à conserver

| Relation                                       | Colonnes liées et protection                                                                                                                                                    |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Projet vers organisme                          | `context_id` et `partner_id` doivent viser le même organisme dans le même contexte.                                                                                             |
| PTA vers projet                                | `context_id` et `project_id` doivent viser le même projet.                                                                                                                      |
| Activité vers PTA                              | `context_id`, `pta_id`, `request_project_id`, `placement_year` doivent correspondre au contexte, identifiant, projet et année du PTA.                                           |
| Activité vers révision                         | Le couple identifiant d’activité / identifiant de révision empêche d’utiliser la révision d’un autre dossier comme révision courante ou approuvée.                              |
| Sous-tâche vers tâche                          | Le contexte, l’activité et la tâche doivent rester cohérents ; une sous-tâche ne peut pas être déplacée vers la tâche d’une autre activité par simple changement d’identifiant. |
| Révision expliquant l’annulation d’un virement | La révision indiquée par `cancelled_by_revision_id` appartient à la même activité ; elle explique l’annulation lors d’une correction soumise ou d’un transfert approuvé.        |

Le champ historique `pta_project.supervisor_id` désigne le destinataire des
courriels. Les affectations de plusieurs Superviseurs sont représentées par
`pta_project_supervisor`. Confondre ces deux données ferait perdre la distinction
entre le droit d’examiner et la réception d’un récapitulatif.

## 6. Schéma physique et protections PostgreSQL (SPD)

### Conditions de saisie et données conservées

| Donnée                             | Conditions à respecter                                                                                                                                                                                                    |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Noms et libellés                   | Les objets métier utilisent généralement une limite de 200 caractères ; les noms de comptes se répartissent en prénom et nom de 100 caractères chacun. Les champs et leurs limites exactes figurent dans le dictionnaire. |
| Description, motif et observation  | Les colonnes concernées sont généralement limitées à 4 000 caractères. Un motif de retour ou d’annulation requis ne peut pas être vide après suppression des espaces en bordure.                                          |
| Programmation initiale             | Un brouillon peut conserver des dates ou catégories absentes. La soumission exige les champs métier complets, des dates cohérentes et les PTA des années couvertes.                                                       |
| Budgets des éléments               | Le budget de l’activité correspond à la somme des tâches ; les tâches détaillées sont cohérentes avec leurs sous-tâches. Les contrôles de soumission ne se limitent pas à vérifier chaque montant isolément.              |
| Pondérations                       | Chaque valeur stockée est comprise entre 0 et 10 000 quand elle est renseignée. La somme des éléments d’un même niveau et les règles de saisie sont contrôlées par l’application.                                         |
| Pièces et justificatifs financiers | PDF, JPEG ou PNG, taille strictement positive, maximum 20 Mio. Pour un justificatif financier présent, nom, type, taille, empreinte et contenu sont fournis ensemble.                                                     |
| Décisions                          | Étape Superviseur : prévalidation ou retour ; étape Validateur : approbation ou retour. Le profil enregistré doit correspondre à l’étape. Les conditions de prévalidation et d’indépendance dépendent du circuit.         |
| Déclarations correctives           | Numéro de version strictement positif. La première déclaration n’a pas de motif de correction ; une version suivante en exige un.                                                                                         |

### Types et objets de stockage

| Type                       | Utilisation                                                     |
| -------------------------- | --------------------------------------------------------------- |
| `VARCHAR(n)`               | Texte de longueur bornée : identifiants, noms, motifs et codes. |
| `BIGINT`                   | Montants XOF et identifiant séquentiel du journal d’audit.      |
| `INTEGER`                  | Années, positions, versions, compteurs et points de base.       |
| `BOOLEAN`                  | Indicateurs, par exemple réalisation terminée.                  |
| `DATE`                     | Dates prévues ou déclarées sans heure.                          |
| `TIMESTAMP WITH TIME ZONE` | Instants des opérations.                                        |
| `JSONB`                    | Faits structurés conservés lors des soumissions et événements.  |
| `BYTEA`                    | Octets des pièces justificatives et logos.                      |

Les séquences `pta_project_reference_seq` et `pta_activity_reference_seq` servent
à la génération des références. Les clés primaires et contraintes d’unicité
créent aussi des index ; elles sont distinctes des index explicitement listés
dans le catalogue. Le catalogue ne constitue pas un inventaire d’index mesuré
sur un serveur en fonctionnement.

### Contrôles qui protègent les données

| Protection                                | Effet concret                                                                                                                                                              |
| ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Clés étrangères et contraintes composites | Empêchent les références à des lignes inexistantes et les associations incohérentes entre dossiers. Elles ne remplacent pas les autorisations.                             |
| Unicités conditionnelles                  | Empêchent notamment plusieurs projets actifs pour le même organisme et les demandes simultanées interdites dans une même famille.                                          |
| Bornes et cohérence des champs            | Montants non négatifs ou positifs selon le cas, dates ordonnées, états admis, motif d’annulation requis et cohérence des indicateurs de clôture.                           |
| Copies de programmation                   | Numéro unique par activité, contenu borné à 1 Mio et interdiction de réécrire ou supprimer la révision enregistrée.                                                        |
| Décisions conservées                      | Les décisions de programmation et financières ne sont pas modifiées ni supprimées ; l’approbation repose sur la prévalidation correspondante.                              |
| Demandes financières                      | Les faits soumis sont protégés, mais l’état et les métadonnées d’annulation évoluent dans les transitions permises. Une ligne de demande n’est donc pas entièrement figée. |
| Correction de dépenses approuvée          | Le changement du montant effectif est lié à une nouvelle correction approuvée, à sa base précédente et aux montants des éléments concernés.                                |
| Déclarations de règlement                 | Une correction ajoute une version motivée ; les déclarations déjà enregistrées sont conservées.                                                                            |
| Audit et contributions                    | Des déclencheurs refusent les modifications et suppressions des faits protégés.                                                                                            |
| Récapitulatifs                            | L’unicité destinataire + date locale évite deux lignes de tentative pour la même journée. Elle ne garantit pas la réception du courriel.                                   |

Un déclencheur est un contrôle exécuté par PostgreSQL lors d’une opération sur
une table. Certains contrôles sont différés jusqu’à la fin de la transaction,
afin de vérifier ensemble l’état du dossier et les décisions enregistrées.
L’absence de ces déclencheurs dans une représentation des classes ne signifie
pas qu’ils sont facultatifs dans la base.

L’application vérifie aussi les permissions, les sommes de budgets et de
pondérations, les dates par rapport aux parents et l’éligibilité au traitement.
Toutes ces règles ne sont pas des contraintes SQL. Le serveur applique les
contrôles métier et enregistre les changements et leur audit dans la même
transaction. Un administrateur de base disposant de privilèges permettant de
supprimer les protections n’est pas empêché techniquement de le faire par ces
seuls déclencheurs : les privilèges d’exploitation doivent être séparés.

`context_id` n’implémente pas une politique de sécurité PostgreSQL par ligne.
Les droits d’accès sont contrôlés par le serveur applicatif ; les contraintes
relationnelles garantissent la cohérence des références.

## 7. Dictionnaire physique des champs

Chaque section correspond à une table. « Requis » signifie `NOT NULL` en base, et non « à saisir par l’utilisateur ». Les champs générés restent requis. « Facultatif » signifie que la base autorise `NULL` ; les règles métier peuvent l’imposer dans certains états. Les valeurs par défaut appliquées par le code ne sont pas des valeurs par défaut PostgreSQL.

Une clé primaire identifie une ligne. Une clé étrangère impose l’existence de la ligne visée ; elle ne donne aucun droit d’accès. Les relations composites contrôlent plusieurs colonnes ensemble et ne doivent pas être remplacées par des liens indépendants.

### 7.1. Comptes (`auth_user`)

Identités, profil et état des comptes. Le mot de passe est conservé sous forme d’empreinte Argon2id.

Clé primaire : `id`.

| Champ           | Type PostgreSQL | Présence en base | Signification                                                                                                 |
| --------------- | --------------- | ---------------- | ------------------------------------------------------------------------------------------------------------- |
| `id`            | `VARCHAR(36)`   | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                        |
| `email`         | `VARCHAR(254)`  | Requis           | Adresse du compte, conservée en minuscules et unique.                                                         |
| `full_name`     | `VARCHAR(200)`  | Facultatif       | Nom complet conservé pour l’affichage et les comptes historiques.                                             |
| `first_name`    | `VARCHAR(100)`  | Facultatif       | Prénom du compte.                                                                                             |
| `last_name`     | `VARCHAR(100)`  | Facultatif       | Nom de famille du compte.                                                                                     |
| `role`          | `VARCHAR(32)`   | Requis           | Profil du compte ; les droits sont contrôlés par le serveur.                                                  |
| `state`         | `VARCHAR(16)`   | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                                    |
| `password_hash` | `VARCHAR(255)`  | Facultatif       | Empreinte protégée du mot de passe ; jamais le mot de passe en clair.                                         |
| `version`       | `INTEGER`       | Requis           | Compteur utilisé pour détecter une modification concurrente.                                                  |
| `partner_id`    | `VARCHAR(36)`   | Facultatif       | Rattachement technique du périmètre externe ; absent pour les comptes internes. Référence : `pta_partner.id`. |

Valeurs codées : `state` : `pending`, `active`, `inactive`.

Unicité supplémentaire : `email`.

### 7.2. Invitations (`auth_invitation`)

Invitation d’un compte ; une seule ligne par compte. Les générations distinguent les émissions successives.

Clé primaire : `id`.

| Champ        | Type PostgreSQL            | Présence en base | Signification                                                                                  |
| ------------ | -------------------------- | ---------------- | ---------------------------------------------------------------------------------------------- |
| `id`         | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                         |
| `user_id`    | `VARCHAR(36)`              | Requis           | Compte concerné. Référence : `auth_user.id`.                                                   |
| `verifier`   | `VARCHAR(64)`              | Requis           | Valeur de vérification dérivée du secret ; ce n’est pas le code à communiquer à l’utilisateur. |
| `generation` | `VARCHAR(36)`              | Requis           | Identifiant de génération ; permet d’écarter les anciens secrets.                              |
| `expires_at` | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant limite de validité.                                                                    |
| `state`      | `VARCHAR(16)`              | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                     |
| `version`    | `INTEGER`                  | Requis           | Compteur utilisé pour détecter une modification concurrente.                                   |

Valeurs codées : `state` : `prepared`, `delivered`, `consumed`, `revoked`.

Unicité supplémentaire : `user_id`.

### 7.3. Récupération de compte (`auth_recovery`)

Récupération du mot de passe ; une seule ligne par compte.

Clé primaire : `id`.

| Champ        | Type PostgreSQL            | Présence en base | Signification                                                                                  |
| ------------ | -------------------------- | ---------------- | ---------------------------------------------------------------------------------------------- |
| `id`         | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                         |
| `user_id`    | `VARCHAR(36)`              | Requis           | Compte concerné. Référence : `auth_user.id`.                                                   |
| `verifier`   | `VARCHAR(64)`              | Requis           | Valeur de vérification dérivée du secret ; ce n’est pas le code à communiquer à l’utilisateur. |
| `generation` | `VARCHAR(36)`              | Requis           | Identifiant de génération ; permet d’écarter les anciens secrets.                              |
| `expires_at` | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant limite de validité.                                                                    |
| `state`      | `VARCHAR(16)`              | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                     |
| `user_proof` | `VARCHAR(64)`              | Requis           | Preuve liée à l’état du compte lors de la récupération.                                        |

Valeurs codées : `state` : `prepared`, `delivered`, `consumed`.

Unicité supplémentaire : `user_id`.

### 7.4. Contextes de connexion (`auth_context`)

Contexte anonyme, connexion en cours ou session authentifiée. Un compte peut disposer de plusieurs contextes.

Clé primaire : `id`.

| Champ           | Type PostgreSQL            | Présence en base | Signification                                                                                                                                                                     |
| --------------- | -------------------------- | ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`            | `VARCHAR(64)`              | Requis           | Empreinte calculée à partir du secret transmis dans le cookie de session ; sert d’identifiant du contexte. Ce n’est pas la valeur du cookie.                                      |
| `csrf`          | `VARCHAR(64)`              | Requis           | Empreinte du jeton anti-CSRF, utilisée pour vérifier les requêtes de modification. Ce n’est pas le jeton transmis par le navigateur et elle ne peut pas être utilisée à sa place. |
| `state`         | `VARCHAR(16)`              | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                                                                                                        |
| `user_id`       | `VARCHAR(36)`              | Facultatif       | Compte concerné. Référence : `auth_user.id`.                                                                                                                                      |
| `proof`         | `VARCHAR(64)`              | Facultatif       | Preuve du contexte de sécurité associée au compte.                                                                                                                                |
| `created_at`    | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                                                                                              |
| `last_activity` | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de dernière activité de la session.                                                                                                                                       |
| `expires_at`    | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant limite de validité.                                                                                                                                                       |

Valeurs codées : `state` : `anonymous`, `pending`, `verified`, `revoked`.

### 7.5. Codes de connexion (`auth_otp`)

État de la vérification du code à usage unique ; une ligne par compte, liée à un contexte.

Clé primaire : `user_id`.

| Champ          | Type PostgreSQL            | Présence en base | Signification                                                                                  |
| -------------- | -------------------------- | ---------------- | ---------------------------------------------------------------------------------------------- |
| `user_id`      | `VARCHAR(36)`              | Requis           | Compte concerné. Référence : `auth_user.id`.                                                   |
| `context_id`   | `VARCHAR(64)`              | Requis           | Contexte de connexion auquel le code est lié. Référence : `auth_context.id`.                   |
| `generation`   | `VARCHAR(36)`              | Requis           | Identifiant de génération ; permet d’écarter les anciens secrets.                              |
| `verifier`     | `VARCHAR(64)`              | Requis           | Valeur de vérification dérivée du secret ; ce n’est pas le code à communiquer à l’utilisateur. |
| `state`        | `VARCHAR(16)`              | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                     |
| `expires_at`   | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant limite de validité.                                                                    |
| `sent_at`      | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant enregistré pour l’envoi du code.                                                       |
| `attempts`     | `INTEGER`                  | Requis           | Nombre d’essais de code.                                                                       |
| `resends`      | `INTEGER`                  | Requis           | Nombre de renvois de code.                                                                     |
| `locked_until` | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Fin de la période de blocage temporaire.                                                       |

Valeurs codées : `state` : `prepared`, `delivered`, `consumed`.

### 7.6. Limitation des tentatives (`auth_abuse`)

Compteurs techniques des fenêtres de limitation ; ce ne sont pas des événements métier.

Clé primaire : `id`.

| Champ        | Type PostgreSQL            | Présence en base | Signification                                            |
| ------------ | -------------------------- | ---------------- | -------------------------------------------------------- |
| `id`         | `VARCHAR(64)`              | Requis           | Clé technique dérivée du sujet et du type de limitation. |
| `started_at` | `TIMESTAMP WITH TIME ZONE` | Requis           | Début de la fenêtre de limitation des tentatives.        |
| `count`      | `INTEGER`                  | Requis           | Nombre d’événements comptabilisés dans cette fenêtre.    |

### 7.7. Historique des événements (`auth_audit`)

Journal des actions, de leur auteur, de leur résultat et du contexte métier.

Clé primaire : `id`.

| Champ         | Type PostgreSQL            | Présence en base | Signification                                                                                        |
| ------------- | -------------------------- | ---------------- | ---------------------------------------------------------------------------------------------------- |
| `details`     | `JSONB`                    | Facultatif       | Détails techniques structurés de l’événement, limités à 2 048 octets lorsqu’ils sont renseignés.     |
| `business`    | `JSONB`                    | Facultatif       | Contexte métier structuré de l’événement d’audit.                                                    |
| `id`          | `BIGINT`                   | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                               |
| `occurred_at` | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de l’événement d’audit.                                                                      |
| `action`      | `VARCHAR(48)`              | Requis           | Code de l’action enregistrée.                                                                        |
| `actor`       | `VARCHAR(80)`              | Requis           | Identité ou désignation de l’acteur dans l’audit ; ce champ n’est pas une clé étrangère utilisateur. |
| `target`      | `VARCHAR(64)`              | Facultatif       | Identifiant ou désignation de la cible d’audit ; pas de clé étrangère générique.                     |
| `outcome`     | `VARCHAR(32)`              | Requis           | Résultat de la décision ou de l’événement, selon la table.                                           |
| `request_id`  | `VARCHAR(36)`              | Requis           | Identifiant de corrélation de la requête HTTP, sans lien avec une demande financière.                |

Index explicitement déclarés :

- `auth_bootstrap_once` : `action` ; unique ; limité aux lignes où `action = 'bootstrap'`.

### 7.8. Contexte MJL (`mjl_ownership_context`)

Ligne propriétaire unique identifiée par MJL ; contient aussi le destinataire global des récapitulatifs.

Clé primaire : `id`.

| Champ                    | Type PostgreSQL            | Présence en base | Signification                                                                    |
| ------------------------ | -------------------------- | ---------------- | -------------------------------------------------------------------------------- |
| `id`                     | `VARCHAR(3)`               | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.           |
| `reviewer_version`       | `INTEGER`                  | Requis           | Version des réglages des destinataires de récapitulatifs. Défaut en base : `1`.  |
| `validator_recipient_id` | `VARCHAR(36)`              | Facultatif       | Validateur désigné pour recevoir les récapitulatifs. Référence : `auth_user.id`. |
| `created_at`             | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                             |

### 7.9. Organismes (`pta_partner`)

Organismes auxquels les projets sont rattachés. Le nom technique de la table ne doit pas être confondu avec un profil utilisateur.

Clé primaire : `id`.

| Champ             | Type PostgreSQL            | Présence en base | Signification                                                                                                |
| ----------------- | -------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------ |
| `id`              | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                       |
| `context_id`      | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `mjl_ownership_context.id`. |
| `name`            | `VARCHAR(200)`             | Requis           | Nom affiché de l’objet.                                                                                      |
| `description`     | `VARCHAR(4000)`            | Facultatif       | Description de l’objet ; une chaîne vide n’est pas une valeur NULL.                                          |
| `logo_content`    | `BYTEA`                    | Facultatif       | Contenu binaire du logo de l’organisme.                                                                      |
| `logo_media_type` | `VARCHAR(32)`              | Facultatif       | Type MIME du logo de l’organisme.                                                                            |
| `logo_byte_size`  | `INTEGER`                  | Facultatif       | Taille en octets du logo de l’organisme.                                                                     |
| `logo_sha256`     | `VARCHAR(64)`              | Facultatif       | Empreinte SHA-256, sans chiffrement du logo de l’organisme.                                                  |
| `logo_version`    | `INTEGER`                  | Requis           | Version du fichier du logo de l’organisme. Défaut en base : `1`.                                             |
| `active`          | `BOOLEAN`                  | Requis           | Indicateur d’activation de la référence.                                                                     |
| `creator_id`      | `VARCHAR(36)`              | Requis           | Compte ayant créé l’objet. Référence : `auth_user.id`.                                                       |
| `created_at`      | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                         |
| `updated_at`      | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de dernière modification de cette ligne.                                                             |

Unicité supplémentaire : `context_id` + `id`.

### 7.10. Catégories de tâches (`pta_operation_type`)

Référentiel des catégories utilisables pour qualifier une tâche.

Clé primaire : `id`.

| Champ         | Type PostgreSQL            | Présence en base | Signification                                                                                                |
| ------------- | -------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------ |
| `id`          | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                       |
| `context_id`  | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `mjl_ownership_context.id`. |
| `label`       | `VARCHAR(200)`             | Requis           | Libellé de la catégorie.                                                                                     |
| `description` | `VARCHAR(4000)`            | Facultatif       | Description de l’objet ; une chaîne vide n’est pas une valeur NULL.                                          |
| `active`      | `BOOLEAN`                  | Requis           | Indicateur d’activation de la référence.                                                                     |
| `creator_id`  | `VARCHAR(36)`              | Requis           | Compte ayant créé l’objet. Référence : `auth_user.id`.                                                       |
| `created_at`  | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                         |
| `updated_at`  | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de dernière modification de cette ligne.                                                             |

Unicité supplémentaire : `context_id` + `id`.

### 7.11. Projets (`pta_project`)

Projet d’un organisme, avec référence propre et état actif ou clôturé.

Clé primaire : `id`.

| Champ           | Type PostgreSQL            | Présence en base | Signification                                                                                                                     |
| --------------- | -------------------------- | ---------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `id`            | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                            |
| `context_id`    | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_partner.context_id`.                        |
| `partner_id`    | `VARCHAR(36)`              | Requis           | Organisme de rattachement. Référence : `pta_partner.id`.                                                                          |
| `reference`     | `VARCHAR(32)`              | Requis           | Référence lisible et unique affichée dans l’application.                                                                          |
| `name`          | `VARCHAR(200)`             | Requis           | Nom affiché de l’objet.                                                                                                           |
| `state`         | `VARCHAR(16)`              | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                                                        |
| `version`       | `INTEGER`                  | Requis           | Compteur utilisé pour détecter une modification concurrente.                                                                      |
| `creator_id`    | `VARCHAR(36)`              | Requis           | Compte ayant créé l’objet. Référence : `auth_user.id`.                                                                            |
| `supervisor_id` | `VARCHAR(36)`              | Facultatif       | Superviseur destinataire des courriels ; les affectations multiples sont dans pta_project_supervisor. Référence : `auth_user.id`. |
| `created_at`    | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                                              |
| `updated_at`    | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de dernière modification de cette ligne.                                                                                  |

Valeurs codées : `state` : `active`, `closed`.

Unicité supplémentaire : `reference`; `context_id` + `id`.

Index explicitement déclarés :

- `project_one_active_per_partner` : `context_id`, `partner_id` ; unique ; limité aux lignes où `state = 'active'`.

### 7.12. Superviseurs des projets (`pta_project_supervisor`)

Association des Superviseurs affectés à un projet ; un projet peut en avoir plusieurs.

Clé primaire : `context_id`, `project_id`, `supervisor_id`.

| Champ           | Type PostgreSQL            | Présence en base | Signification                                                                                              |
| --------------- | -------------------------- | ---------------- | ---------------------------------------------------------------------------------------------------------- |
| `context_id`    | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_project.context_id`. |
| `project_id`    | `VARCHAR(36)`              | Requis           | Projet de rattachement. Référence : `pta_project.id`.                                                      |
| `supervisor_id` | `VARCHAR(36)`              | Requis           | Superviseur concerné. Référence : `auth_user.id`.                                                          |
| `assigned_at`   | `TIMESTAMP WITH TIME ZONE` | Requis           | Début de l’affectation.                                                                                    |

### 7.13. PTA annuels (`pta_annual`)

Planification des activités d’un projet sur une année ; une seule ligne par projet et année.

Clé primaire : `id`.

| Champ         | Type PostgreSQL            | Présence en base | Signification                                                                                              |
| ------------- | -------------------------- | ---------------- | ---------------------------------------------------------------------------------------------------------- |
| `id`          | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                     |
| `context_id`  | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_project.context_id`. |
| `project_id`  | `VARCHAR(36)`              | Requis           | Projet de rattachement. Référence : `pta_project.id`.                                                      |
| `name`        | `VARCHAR(200)`             | Requis           | Nom affiché de l’objet.                                                                                    |
| `description` | `VARCHAR(4000)`            | Facultatif       | Description de l’objet ; une chaîne vide n’est pas une valeur NULL.                                        |
| `version`     | `INTEGER`                  | Requis           | Compteur utilisé pour détecter une modification concurrente.                                               |
| `year`        | `INTEGER`                  | Requis           | Année du PTA, de 2000 à 2200.                                                                              |
| `creator_id`  | `VARCHAR(36)`              | Requis           | Compte ayant créé l’objet. Référence : `auth_user.id`.                                                     |
| `created_at`  | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                       |

Unicité supplémentaire : `context_id` + `project_id` + `year`; `context_id` + `id` + `project_id` + `year`; `context_id` + `id`.

### 7.14. Activités (`pta_activity`)

Dossier courant et pointeurs vers ses révisions. La programmation en cours de modification ne remplace pas les faits déjà approuvés.

Clé primaire : `id`.

| Champ                                | Type PostgreSQL            | Présence en base | Signification                                                                                                                                                |
| ------------------------------------ | -------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `id`                                 | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée. Référence : `pta_activity_revision.activity_id`, `pta_activity_revision.activity_id`. |
| `context_id`                         | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_annual.context_id`.                                                    |
| `pta_id`                             | `VARCHAR(36)`              | Requis           | PTA de rattachement enregistré ; voir la règle d’appartenance annuelle. Référence : `pta_annual.id`.                                                         |
| `reference`                          | `VARCHAR(32)`              | Requis           | Référence lisible et unique affichée dans l’application.                                                                                                     |
| `name`                               | `VARCHAR(200)`             | Requis           | Nom affiché de l’objet.                                                                                                                                      |
| `description`                        | `VARCHAR(4000)`            | Requis           | Description de l’objet ; une chaîne vide n’est pas une valeur NULL.                                                                                          |
| `planned_start`                      | `DATE`                     | Facultatif       | Date de début prévue, sans heure.                                                                                                                            |
| `planned_end`                        | `DATE`                     | Facultatif       | Date de fin prévue, sans heure.                                                                                                                              |
| `allocation`                         | `BIGINT`                   | Facultatif       | Budget prévu, en francs CFA XOF entiers ; zéro est autorisé.                                                                                                 |
| `state`                              | `VARCHAR(32)`              | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                                                                                   |
| `current_revision_id`                | `VARCHAR(36)`              | Facultatif       | Dernière révision soumise ou révision courante selon l’état. Référence : `pta_activity_revision.id`.                                                         |
| `approved_revision_id`               | `VARCHAR(36)`              | Facultatif       | Révision approuvée servant de référence au dossier. Référence : `pta_activity_revision.id`.                                                                  |
| `amendment_id`                       | `VARCHAR(36)`              | Facultatif       | Identifiant du cycle de modification ; ce n’est pas une table séparée.                                                                                       |
| `amendment_reason`                   | `VARCHAR(4000)`            | Facultatif       | Motif de la modification de programmation.                                                                                                                   |
| `amendment_correction_amount`        | `BIGINT`                   | Facultatif       | Montant total corrigé proposé dans une modification avec correction de dépenses.                                                                             |
| `amendment_original_spending_amount` | `BIGINT`                   | Facultatif       | Montant de dépenses initial conservé pour la proposition de correction.                                                                                      |
| `amendment_expense_facts`            | `JSONB`                    | Facultatif       | Détail structuré des dépenses avant et après correction proposée.                                                                                            |
| `effective_spending_amount`          | `BIGINT`                   | Facultatif       | Total effectif après correction approuvée ; les faits antérieurs restent dans les copies historiques.                                                        |
| `withdrawal_id`                      | `VARCHAR(36)`              | Facultatif       | Identifiant du cycle de demande de retrait, sans table dédiée.                                                                                               |
| `transfer_id`                        | `VARCHAR(36)`              | Facultatif       | Identifiant du cycle de demande de transfert, sans table dédiée.                                                                                             |
| `placement_year`                     | `INTEGER`                  | Requis           | Année du PTA de rattachement enregistré ; distincte de l’année initiale de la demande. Référence : `pta_annual.year`.                                        |
| `version`                            | `INTEGER`                  | Requis           | Compteur utilisé pour détecter une modification concurrente.                                                                                                 |
| `creator_id`                         | `VARCHAR(36)`              | Requis           | Compte ayant créé l’objet. Référence : `auth_user.id`.                                                                                                       |
| `request_actor_id`                   | `VARCHAR(36)`              | Requis           | Compte ayant initié la création de l’activité. Référence : `auth_user.id`.                                                                                   |
| `request_project_id`                 | `VARCHAR(36)`              | Requis           | Projet de la demande de création, conservé pour identifier le dossier et ses PTA. Référence : `pta_annual.project_id`.                                       |
| `request_year`                       | `INTEGER`                  | Requis           | Année demandée à la création ; elle n’est pas réécrite lors d’un transfert.                                                                                  |
| `request_key`                        | `VARCHAR(36)`              | Requis           | Clé de répétition de la création : un nouvel envoi de la même demande ne doit pas créer un second dossier.                                                   |
| `request_fingerprint`                | `VARCHAR(64)`              | Requis           | Empreinte des données de création, permettant de détecter la réutilisation d’une clé avec d’autres données.                                                  |
| `created_at`                         | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                                                                         |
| `updated_at`                         | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de dernière modification de cette ligne.                                                                                                             |
| `closed_at`                          | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de clôture.                                                                                                                                          |
| `closed_by_id`                       | `VARCHAR(36)`              | Facultatif       | Compte ayant clôturé l’activité. Référence : `auth_user.id`.                                                                                                 |

Valeurs codées : `state` : `draft`, `amendment_draft`, `submitted`, `prevalidated`, `returned_supervisor`, `returned_validator`, `approved`, `withdrawn`, `closed`.

Unicité supplémentaire : `context_id` + `id`; `reference`; `context_id` + `request_actor_id` + `request_project_id` + `request_year` + `request_key`.

### 7.15. Tâches (`pta_operation`)

Une ligne représente une tâche, malgré le nom technique operation.

Clé primaire : `id`.

| Champ                          | Type PostgreSQL            | Présence en base | Signification                                                                                                                                |
| ------------------------------ | -------------------------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                           | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                       |
| `context_id`                   | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`, `pta_operation_type.context_id`. |
| `activity_id`                  | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity.id`.                                                                                           |
| `type_id`                      | `VARCHAR(36)`              | Facultatif       | Catégorie de la tâche. Référence : `pta_operation_type.id`.                                                                                  |
| `name`                         | `VARCHAR(200)`             | Requis           | Nom affiché de l’objet.                                                                                                                      |
| `description`                  | `VARCHAR(4000)`            | Requis           | Description de l’objet ; une chaîne vide n’est pas une valeur NULL.                                                                          |
| `allocation`                   | `BIGINT`                   | Requis           | Budget prévu, en francs CFA XOF entiers ; zéro est autorisé.                                                                                 |
| `weight_basis_points`          | `INTEGER`                  | Facultatif       | Pondération stockée en centièmes de pourcentage : 10 000 représente 100 %.                                                                   |
| `manual_progress_basis_points` | `INTEGER`                  | Facultatif       | Avancement manuel stocké en centièmes de pourcentage ; NULL signifie non renseigné.                                                          |
| `planned_start`                | `DATE`                     | Facultatif       | Date de début prévue, sans heure.                                                                                                            |
| `planned_end`                  | `DATE`                     | Facultatif       | Date de fin prévue, sans heure.                                                                                                              |
| `position`                     | `INTEGER`                  | Requis           | Ordre d’affichage, entier strictement positif.                                                                                               |
| `creator_id`                   | `VARCHAR(36)`              | Requis           | Compte ayant créé l’objet. Référence : `auth_user.id`.                                                                                       |
| `updated_by_id`                | `VARCHAR(36)`              | Requis           | Compte ayant effectué la dernière modification de l’élément. Référence : `auth_user.id`.                                                     |
| `created_at`                   | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                                                         |
| `updated_at`                   | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de dernière modification de cette ligne.                                                                                             |
| `removed_at`                   | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de retrait logique de la tâche ou sous-tâche ; l’enregistrement reste conservé.                                                      |
| `removed_by_id`                | `VARCHAR(36)`              | Facultatif       | Compte ayant retiré l’élément. Référence : `auth_user.id`.                                                                                   |
| `execution_started_at`         | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant du premier enregistrement de réalisation, distinct du début prévu.                                                                   |
| `execution_completed`          | `BOOLEAN`                  | Requis           | Indique si la réalisation de l’élément est terminée.                                                                                         |
| `actual_spent`                 | `BIGINT`                   | Facultatif       | Dépense enregistrée en XOF entiers ; NULL signifie inconnue, zéro signifie une dépense renseignée égale à zéro.                              |
| `execution_observation`        | `VARCHAR(4000)`            | Requis           | Observation de réalisation.                                                                                                                  |

Unicité supplémentaire : `context_id` + `activity_id` + `id`; `context_id` + `id`.

Index explicitement déclarés :

- `operation_current_position` : `activity_id`, `position` ; unique ; limité aux lignes où `removed_at IS NULL`.

### 7.16. Sous-tâches (`pta_subtask`)

Éléments d’une tâche ; le lien d’activité permet de contrôler la cohérence du parent.

Clé primaire : `id`.

| Champ                          | Type PostgreSQL            | Présence en base | Signification                                                                                                                           |
| ------------------------------ | -------------------------- | ---------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                           | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                  |
| `context_id`                   | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`, `pta_operation.context_id`. |
| `activity_id`                  | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity.id`, `pta_operation.activity_id`.                                                         |
| `task_id`                      | `VARCHAR(36)`              | Requis           | Tâche parente de la sous-tâche. Référence : `pta_operation.id`.                                                                         |
| `name`                         | `VARCHAR(200)`             | Requis           | Nom affiché de l’objet.                                                                                                                 |
| `description`                  | `VARCHAR(4000)`            | Requis           | Description de l’objet ; une chaîne vide n’est pas une valeur NULL.                                                                     |
| `allocation`                   | `BIGINT`                   | Requis           | Budget prévu, en francs CFA XOF entiers ; zéro est autorisé.                                                                            |
| `weight_basis_points`          | `INTEGER`                  | Facultatif       | Pondération stockée en centièmes de pourcentage : 10 000 représente 100 %.                                                              |
| `manual_progress_basis_points` | `INTEGER`                  | Facultatif       | Avancement manuel stocké en centièmes de pourcentage ; NULL signifie non renseigné.                                                     |
| `planned_start`                | `DATE`                     | Facultatif       | Date de début prévue, sans heure.                                                                                                       |
| `planned_end`                  | `DATE`                     | Facultatif       | Date de fin prévue, sans heure.                                                                                                         |
| `position`                     | `INTEGER`                  | Requis           | Ordre d’affichage, entier strictement positif.                                                                                          |
| `creator_id`                   | `VARCHAR(36)`              | Requis           | Compte ayant créé l’objet. Référence : `auth_user.id`.                                                                                  |
| `updated_by_id`                | `VARCHAR(36)`              | Requis           | Compte ayant effectué la dernière modification de l’élément. Référence : `auth_user.id`.                                                |
| `created_at`                   | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                                                    |
| `updated_at`                   | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de dernière modification de cette ligne.                                                                                        |
| `removed_at`                   | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de retrait logique de la tâche ou sous-tâche ; l’enregistrement reste conservé.                                                 |
| `removed_by_id`                | `VARCHAR(36)`              | Facultatif       | Compte ayant retiré l’élément. Référence : `auth_user.id`.                                                                              |
| `execution_started_at`         | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant du premier enregistrement de réalisation, distinct du début prévu.                                                              |
| `execution_completed`          | `BOOLEAN`                  | Requis           | Indique si la réalisation de l’élément est terminée.                                                                                    |
| `actual_spent`                 | `BIGINT`                   | Facultatif       | Dépense enregistrée en XOF entiers ; NULL signifie inconnue, zéro signifie une dépense renseignée égale à zéro.                         |
| `execution_observation`        | `VARCHAR(4000)`            | Requis           | Observation de réalisation.                                                                                                             |

Unicité supplémentaire : `context_id` + `id`.

Index explicitement déclarés :

- `subtask_current_position` : `task_id`, `position` ; unique ; limité aux lignes où `removed_at IS NULL`.

### 7.17. Affectations des Agents (`pta_activity_agent_assignment`)

Historique des périodes de responsabilité ; une fin d’affectation ne supprime pas la ligne.

Clé primaire : `id`.

| Champ            | Type PostgreSQL            | Présence en base | Signification                                                                                               |
| ---------------- | -------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------- |
| `id`             | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                      |
| `context_id`     | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`. |
| `activity_id`    | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity.id`.                                                          |
| `agent_id`       | `VARCHAR(36)`              | Requis           | Agent concerné par l’affectation ou la notification. Référence : `auth_user.id`.                            |
| `assigned_by_id` | `VARCHAR(36)`              | Requis           | Compte ayant effectué l’affectation. Référence : `auth_user.id`.                                            |
| `assigned_at`    | `TIMESTAMP WITH TIME ZONE` | Requis           | Début de l’affectation.                                                                                     |
| `ended_at`       | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Fin de l’affectation ; NULL indique une affectation en cours.                                               |
| `ended_by_id`    | `VARCHAR(36)`              | Facultatif       | Compte ayant mis fin à l’affectation. Référence : `auth_user.id`.                                           |

Index explicitement déclarés :

- `assignment_one_current` : `activity_id`, `agent_id` ; unique ; limité aux lignes où `ended_at IS NULL`.

### 7.18. Contributions (`pta_activity_contributor`)

Faits utilisés pour déterminer les exclusions de contrôle ; distincts des affectations actuelles.

Clé primaire : `id`.

| Champ            | Type PostgreSQL            | Présence en base | Signification                                                                                               |
| ---------------- | -------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------- |
| `id`             | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                      |
| `context_id`     | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`. |
| `activity_id`    | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity.id`.                                                          |
| `user_id`        | `VARCHAR(36)`              | Requis           | Compte concerné. Référence : `auth_user.id`.                                                                |
| `kind`           | `VARCHAR(32)`              | Requis           | Nature de la contribution ou notification ; voir les valeurs de la table.                                   |
| `contributed_at` | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de la contribution conservée pour l’indépendance des contrôles.                                     |

Valeurs codées : `kind` : `content`, `supervisor_creation`, `validator_creation`.

Unicité supplémentaire : `activity_id` + `user_id` + `kind`.

### 7.19. Révisions de programmation (`pta_activity_revision`)

Copie de la programmation au moment d’une soumission. Le JSON conserve les faits et libellés de ce moment.

Clé primaire : `id`.

| Champ             | Type PostgreSQL            | Présence en base | Signification                                                                                               |
| ----------------- | -------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------- |
| `id`              | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                      |
| `context_id`      | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`. |
| `activity_id`     | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity.id`.                                                          |
| `revision_number` | `INTEGER`                  | Requis           | Numéro croissant de révision pour une activité.                                                             |
| `snapshot`        | `JSONB`                    | Requis           | Copie structurée des faits soumis à décision ; son contenu est décrit séparément.                           |
| `fingerprint`     | `VARCHAR(64)`              | Requis           | Empreinte du contenu figé de la révision.                                                                   |
| `submitter_id`    | `VARCHAR(36)`              | Requis           | Compte ayant soumis la demande. Référence : `auth_user.id`.                                                 |
| `submitted_at`    | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de soumission.                                                                                      |

Unicité supplémentaire : `activity_id` + `id`; `context_id` + `activity_id` + `id`; `activity_id` + `revision_number`.

### 7.20. Décisions de programmation (`pta_activity_revision_decision`)

Prévalidations, approbations et retours attachés à une révision précise.

Clé primaire : `id`.

| Champ                       | Type PostgreSQL            | Présence en base | Signification                                                                                                                                            |
| --------------------------- | -------------------------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                        | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                                   |
| `context_id`                | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity_revision.context_id`, `pta_activity_revision.context_id`. |
| `activity_id`               | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity_revision.activity_id`, `pta_activity_revision.activity_id`.                                                |
| `revision_id`               | `VARCHAR(36)`              | Requis           | Révision d’activité concernée. Référence : `pta_activity_revision.id`.                                                                                   |
| `stage`                     | `VARCHAR(16)`              | Requis           | Étape de décision : supervisor pour le Superviseur, validator pour le Validateur.                                                                        |
| `outcome`                   | `VARCHAR(16)`              | Requis           | Résultat de la décision ou de l’événement, selon la table.                                                                                               |
| `actor_id`                  | `VARCHAR(36)`              | Requis           | Compte auteur de la décision ou de la déclaration. Référence : `auth_user.id`.                                                                           |
| `actor_role`                | `VARCHAR(32)`              | Requis           | Profil de l’auteur au moment de la décision.                                                                                                             |
| `decided_at`                | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de décision.                                                                                                                                     |
| `reason`                    | `VARCHAR(4000)`            | Facultatif       | Motif de retour, de retrait ou de déclaration ; obligations détaillées par contexte.                                                                     |
| `requested_amount`          | `BIGINT`                   | Facultatif       | Montant demandé lors d’un retour du Validateur sur la programmation ; peut être égal à zéro.                                                             |
| `prevalidation_revision_id` | `VARCHAR(36)`              | Facultatif       | Révision dont la prévalidation soutient l’approbation définitive. Référence : `pta_activity_revision.id`.                                                |

Valeurs codées : `stage` : `supervisor`, `validator`.

Unicité supplémentaire : `revision_id` + `stage`.

### 7.21. Demandes de décaissement (`pta_disbursement_request`)

Demande et faits financiers conservés au moment de sa soumission.

Clé primaire : `id`.

| Champ                   | Type PostgreSQL            | Présence en base | Signification                                                                                               |
| ----------------------- | -------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------- |
| `id`                    | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                      |
| `context_id`            | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`. |
| `activity_id`           | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity_revision.activity_id`, `pta_activity.id`.                     |
| `approved_revision_id`  | `VARCHAR(36)`              | Requis           | Révision approuvée servant de référence au dossier. Référence : `pta_activity_revision.id`.                 |
| `snapshot`              | `JSONB`                    | Requis           | Copie structurée des faits soumis à décision ; son contenu est décrit séparément.                           |
| `amount`                | `BIGINT`                   | Requis           | Montant de la demande ou déclaration, en XOF entiers strictement positifs.                                  |
| `observation`           | `VARCHAR(4000)`            | Facultatif       | Observation complémentaire de la demande.                                                                   |
| `attachment_name`       | `VARCHAR(200)`             | Facultatif       | Nom du fichier du justificatif de la demande.                                                               |
| `attachment_media_type` | `VARCHAR(32)`              | Facultatif       | Type MIME du justificatif de la demande.                                                                    |
| `attachment_size`       | `INTEGER`                  | Facultatif       | Taille en octets du justificatif de la demande.                                                             |
| `attachment_sha256`     | `VARCHAR(64)`              | Facultatif       | Empreinte SHA-256, sans chiffrement du justificatif de la demande.                                          |
| `attachment_content`    | `BYTEA`                    | Facultatif       | Contenu binaire du justificatif de la demande.                                                              |
| `submitter_id`          | `VARCHAR(36)`              | Requis           | Compte ayant soumis la demande. Référence : `auth_user.id`.                                                 |
| `submitted_at`          | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de soumission.                                                                                      |
| `state`                 | `VARCHAR(16)`              | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                                  |
| `cancelled_by_id`       | `VARCHAR(36)`              | Facultatif       | Compte associé à l’annulation. Référence : `auth_user.id`.                                                  |
| `cancelled_at`          | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant d’annulation.                                                                                       |
| `cancellation_reason`   | `VARCHAR(4000)`            | Facultatif       | Motif d’annulation ; obligatoire pour une demande annulée.                                                  |

Valeurs codées : `state` : `submitted`, `prevalidated`, `returned`, `approved`, `cancelled`.

Unicité supplémentaire : `activity_id` + `id`.

Index explicitement déclarés :

- `disbursement_one_open_per_activity` : `activity_id` ; unique ; limité aux lignes où `state IN ('submitted', 'prevalidated')`.

### 7.22. Demandes de virement (`pta_virement_request`)

Demande issue d’un décaissement ; elle conserve ses propres exclusions de contrôle.

Clé primaire : `id`.

| Champ                      | Type PostgreSQL            | Présence en base | Signification                                                                                                                                         |
| -------------------------- | -------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                       | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                                |
| `context_id`               | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`.                                           |
| `activity_id`              | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity_revision.activity_id`, `pta_activity.id`, `pta_disbursement_request.activity_id`.                       |
| `disbursement_request_id`  | `VARCHAR(36)`              | Requis           | Demande de décaissement approuvée à l’origine du virement. Référence : `pta_disbursement_request.id`.                                                 |
| `cancelled_by_revision_id` | `VARCHAR(36)`              | Facultatif       | Révision à l’origine de l’annulation : soumission d’une correction de dépenses ou approbation d’un transfert. Référence : `pta_activity_revision.id`. |
| `amount`                   | `BIGINT`                   | Requis           | Montant de la demande ou déclaration, en XOF entiers strictement positifs.                                                                            |
| `observation`              | `VARCHAR(4000)`            | Facultatif       | Observation complémentaire de la demande.                                                                                                             |
| `attachment_name`          | `VARCHAR(200)`             | Facultatif       | Nom du fichier du justificatif de la demande.                                                                                                         |
| `attachment_media_type`    | `VARCHAR(32)`              | Facultatif       | Type MIME du justificatif de la demande.                                                                                                              |
| `attachment_size`          | `INTEGER`                  | Facultatif       | Taille en octets du justificatif de la demande.                                                                                                       |
| `attachment_sha256`        | `VARCHAR(64)`              | Facultatif       | Empreinte SHA-256, sans chiffrement du justificatif de la demande.                                                                                    |
| `attachment_content`       | `BYTEA`                    | Facultatif       | Contenu binaire du justificatif de la demande.                                                                                                        |
| `excluded_reviewer_ids`    | `JSONB`                    | Requis           | Liste figée des comptes exclus du contrôle pour préserver l’indépendance de la décision.                                                              |
| `submitter_id`             | `VARCHAR(36)`              | Requis           | Compte ayant soumis la demande. Référence : `auth_user.id`.                                                                                           |
| `submitted_at`             | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de soumission.                                                                                                                                |
| `state`                    | `VARCHAR(16)`              | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                                                                            |
| `cancelled_by_id`          | `VARCHAR(36)`              | Facultatif       | Compte associé à l’annulation. Référence : `auth_user.id`.                                                                                            |
| `cancelled_at`             | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant d’annulation.                                                                                                                                 |
| `cancellation_reason`      | `VARCHAR(4000)`            | Facultatif       | Motif d’annulation ; obligatoire pour une demande annulée.                                                                                            |

Valeurs codées : `state` : `submitted`, `prevalidated`, `returned`, `approved`, `cancelled`.

Unicité supplémentaire : `activity_id` + `id`.

Index explicitement déclarés :

- `virement_one_open_per_activity` : `activity_id` ; unique ; limité aux lignes où `state IN ('submitted', 'prevalidated')`.

### 7.23. Financements complémentaires (`pta_funding_request`)

Demande liée à une augmentation de budget approuvée.

Clé primaire : `id`.

| Champ                  | Type PostgreSQL            | Présence en base | Signification                                                                                               |
| ---------------------- | -------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------- |
| `id`                   | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                      |
| `context_id`           | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`. |
| `activity_id`          | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity_revision.activity_id`, `pta_activity.id`.                     |
| `approved_revision_id` | `VARCHAR(36)`              | Requis           | Révision approuvée servant de référence au dossier. Référence : `pta_activity_revision.id`.                 |
| `snapshot`             | `JSONB`                    | Requis           | Copie structurée des faits soumis à décision ; son contenu est décrit séparément.                           |
| `amount`               | `BIGINT`                   | Requis           | Montant de la demande ou déclaration, en XOF entiers strictement positifs.                                  |
| `submitter_id`         | `VARCHAR(36)`              | Requis           | Compte ayant soumis la demande. Référence : `auth_user.id`.                                                 |
| `submitted_at`         | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de soumission.                                                                                      |
| `state`                | `VARCHAR(16)`              | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                                  |
| `cancelled_by_id`      | `VARCHAR(36)`              | Facultatif       | Compte associé à l’annulation. Référence : `auth_user.id`.                                                  |
| `cancelled_at`         | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant d’annulation.                                                                                       |
| `cancellation_reason`  | `VARCHAR(4000)`            | Facultatif       | Motif d’annulation ; obligatoire pour une demande annulée.                                                  |

Valeurs codées : `state` : `submitted`, `prevalidated`, `returned`, `approved`, `cancelled`.

Unicité supplémentaire : `activity_id` + `id`.

Index explicitement déclarés :

- `funding_one_open_per_activity` : `activity_id`, `approved_revision_id` ; unique ; limité aux lignes où `state NOT IN ('returned', 'cancelled')`.

### 7.24. Demandes de reversement (`pta_reversement_request`)

Demande de restitution soumise à une prévalidation puis une décision définitive.

Clé primaire : `id`.

| Champ                   | Type PostgreSQL            | Présence en base | Signification                                                                                               |
| ----------------------- | -------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------- |
| `id`                    | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                      |
| `context_id`            | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`. |
| `activity_id`           | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity.id`, `pta_activity_revision.activity_id`.                     |
| `approved_revision_id`  | `VARCHAR(36)`              | Requis           | Révision approuvée servant de référence au dossier. Référence : `pta_activity_revision.id`.                 |
| `snapshot`              | `JSONB`                    | Requis           | Copie structurée des faits soumis à décision ; son contenu est décrit séparément.                           |
| `amount`                | `BIGINT`                   | Requis           | Montant de la demande ou déclaration, en XOF entiers strictement positifs.                                  |
| `observation`           | `VARCHAR(4000)`            | Facultatif       | Observation complémentaire de la demande.                                                                   |
| `submitter_id`          | `VARCHAR(36)`              | Requis           | Compte ayant soumis la demande. Référence : `auth_user.id`.                                                 |
| `submitted_at`          | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de soumission.                                                                                      |
| `state`                 | `VARCHAR(16)`              | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                                  |
| `cancelled_by_id`       | `VARCHAR(36)`              | Facultatif       | Compte associé à l’annulation. Référence : `auth_user.id`.                                                  |
| `cancelled_at`          | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant d’annulation.                                                                                       |
| `cancellation_reason`   | `VARCHAR(4000)`            | Facultatif       | Motif d’annulation ; obligatoire pour une demande annulée.                                                  |
| `attachment_name`       | `VARCHAR(200)`             | Facultatif       | Nom du fichier du justificatif de la demande.                                                               |
| `attachment_media_type` | `VARCHAR(32)`              | Facultatif       | Type MIME du justificatif de la demande.                                                                    |
| `attachment_size`       | `INTEGER`                  | Facultatif       | Taille en octets du justificatif de la demande.                                                             |
| `attachment_sha256`     | `VARCHAR(64)`              | Facultatif       | Empreinte SHA-256, sans chiffrement du justificatif de la demande.                                          |
| `attachment_content`    | `BYTEA`                    | Facultatif       | Contenu binaire du justificatif de la demande.                                                              |

Valeurs codées : `state` : `submitted`, `prevalidated`, `returned`, `approved`, `cancelled`.

Unicité supplémentaire : `activity_id` + `id`.

Index explicitement déclarés :

- `reversement_request_one_open_per_activity` : `activity_id` ; unique ; limité aux lignes où `state IN ('submitted','prevalidated')`.

### 7.25. Déclarations sans dépense (`pta_zero_spending_declaration`)

Déclaration motivée d’une activité sans dépense, soumise à examen.

Clé primaire : `id`.

| Champ                  | Type PostgreSQL            | Présence en base | Signification                                                                                               |
| ---------------------- | -------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------- |
| `id`                   | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                      |
| `context_id`           | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`. |
| `activity_id`          | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity.id`, `pta_activity_revision.activity_id`.                     |
| `approved_revision_id` | `VARCHAR(36)`              | Requis           | Révision approuvée servant de référence au dossier. Référence : `pta_activity_revision.id`.                 |
| `snapshot`             | `JSONB`                    | Requis           | Copie structurée des faits soumis à décision ; son contenu est décrit séparément.                           |
| `reason`               | `VARCHAR(4000)`            | Requis           | Motif de retour, de retrait ou de déclaration ; obligations détaillées par contexte.                        |
| `submitter_id`         | `VARCHAR(36)`              | Requis           | Compte ayant soumis la demande. Référence : `auth_user.id`.                                                 |
| `submitted_at`         | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de soumission.                                                                                      |
| `state`                | `VARCHAR(16)`              | Requis           | État du dossier ; valeurs expliquées dans le cycle de vie.                                                  |
| `cancelled_by_id`      | `VARCHAR(36)`              | Facultatif       | Compte associé à l’annulation. Référence : `auth_user.id`.                                                  |
| `cancelled_at`         | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant d’annulation.                                                                                       |
| `cancellation_reason`  | `VARCHAR(4000)`            | Facultatif       | Motif d’annulation ; obligatoire pour une demande annulée.                                                  |

Valeurs codées : `state` : `submitted`, `prevalidated`, `returned`, `approved`, `cancelled`.

Unicité supplémentaire : `activity_id` + `id`.

Index explicitement déclarés :

- `zero_spending_one_current_per_activity` : `activity_id` ; unique ; limité aux lignes où `state NOT IN ('returned','cancelled')`.

### 7.26. Virements déclarés (`pta_virement_confirmation`)

Enregistrement administratif du virement effectué. SIGRE n’exécute pas de transfert bancaire.

Clé primaire : `id`.

| Champ               | Type PostgreSQL            | Présence en base | Signification                                                                                          |
| ------------------- | -------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------ |
| `id`                | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                 |
| `activity_id`       | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_virement_request.activity_id`.                                    |
| `request_id`        | `VARCHAR(36)`              | Requis           | Demande concernée ; voir la relation précisée pour cette table. Référence : `pta_virement_request.id`. |
| `revision`          | `INTEGER`                  | Requis           | Numéro de version d’une déclaration de règlement ; une correction crée une nouvelle ligne.             |
| `amount`            | `BIGINT`                   | Requis           | Montant de la demande ou déclaration, en XOF entiers strictement positifs.                             |
| `transfer_date`     | `DATE`                     | Requis           | Date de virement déclarée par l’utilisateur.                                                           |
| `note`              | `VARCHAR(4000)`            | Facultatif       | Note accompagnant la déclaration de règlement.                                                         |
| `actor_id`          | `VARCHAR(36)`              | Requis           | Compte auteur de la décision ou de la déclaration. Référence : `auth_user.id`.                         |
| `recorded_at`       | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant d’enregistrement de la déclaration dans SIGRE.                                                 |
| `correction_reason` | `VARCHAR(4000)`            | Facultatif       | Motif obligatoire d’une déclaration corrective après la première version.                              |

Unicité supplémentaire : `request_id` + `revision`.

### 7.27. Reversements déclarés (`pta_reversement_declaration`)

Enregistrement du reversement effectué et de ses corrections, sans effacement des déclarations précédentes.

Clé primaire : `id`.

| Champ                    | Type PostgreSQL            | Présence en base | Signification                                                                                                                     |
| ------------------------ | -------------------------- | ---------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `id`                     | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                            |
| `activity_id`            | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_reversement_request.activity_id`, `pta_virement_request.activity_id`.                        |
| `request_id`             | `VARCHAR(36)`              | Requis           | Demande de virement à laquelle le règlement est rattaché. Référence : `pta_virement_request.id`.                                  |
| `reversement_request_id` | `VARCHAR(36)`              | Facultatif       | Demande de reversement approuvée ; peut être absente dans les déclarations historiques. Référence : `pta_reversement_request.id`. |
| `confirmation_id`        | `VARCHAR(36)`              | Requis           | Déclaration de virement sur laquelle repose le reversement. Référence : `pta_virement_confirmation.id`.                           |
| `revision`               | `INTEGER`                  | Requis           | Numéro de version d’une déclaration de règlement ; une correction crée une nouvelle ligne.                                        |
| `amount`                 | `BIGINT`                   | Requis           | Montant de la demande ou déclaration, en XOF entiers strictement positifs.                                                        |
| `return_date`            | `DATE`                     | Requis           | Date de reversement déclarée par l’utilisateur.                                                                                   |
| `note`                   | `VARCHAR(4000)`            | Facultatif       | Note accompagnant la déclaration de règlement.                                                                                    |
| `actor_id`               | `VARCHAR(36)`              | Requis           | Compte auteur de la décision ou de la déclaration. Référence : `auth_user.id`.                                                    |
| `recorded_at`            | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant d’enregistrement de la déclaration dans SIGRE.                                                                            |
| `correction_reason`      | `VARCHAR(4000)`            | Facultatif       | Motif obligatoire d’une déclaration corrective après la première version.                                                         |

Unicité supplémentaire : `request_id` + `revision`.

### 7.28. Pièces justificatives (`pta_activity_document`)

Métadonnées et octets du document. Les téléchargements restent soumis aux autorisations du serveur.

Clé primaire : `id`.

| Champ             | Type PostgreSQL            | Présence en base | Signification                                                                                                                 |
| ----------------- | -------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `partner_shared`  | `BOOLEAN`                  | Requis           | Indicateur technique du périmètre externe ; son usage n’est pas décrit dans ce référentiel interne. Défaut en base : `false`. |
| `sharing_version` | `INTEGER`                  | Requis           | Version technique du réglage d’accès externe. Défaut en base : `0`.                                                           |
| `id`              | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                        |
| `context_id`      | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`.                   |
| `activity_id`     | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity.id`.                                                                            |
| `display_name`    | `VARCHAR(200)`             | Requis           | Nom présenté à l’utilisateur pour la pièce.                                                                                   |
| `media_type`      | `VARCHAR(32)`              | Requis           | Type du fichier : PDF, JPEG ou PNG pour une pièce justificative.                                                              |
| `byte_size`       | `INTEGER`                  | Requis           | Taille du fichier en octets.                                                                                                  |
| `sha256`          | `VARCHAR(64)`              | Requis           | Empreinte SHA-256 du fichier ; contrôle d’intégrité, pas chiffrement.                                                         |
| `content`         | `BYTEA`                    | Requis           | Contenu binaire du document conservé dans PostgreSQL.                                                                         |
| `uploaded_by_id`  | `VARCHAR(36)`              | Requis           | Compte ayant déposé le document. Référence : `auth_user.id`.                                                                  |
| `uploaded_at`     | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant du dépôt.                                                                                                             |

Index explicitement déclarés :

- `document_activity_uploaded` : `activity_id`, `uploaded_at`, `id`.

### 7.29. Retraits de pièces (`pta_activity_document_withdrawal`)

Une ligne de retrait par document, avec auteur, motif et éventuel remplacement.

Clé primaire : `document_id`.

| Champ                     | Type PostgreSQL            | Présence en base | Signification                                                                               |
| ------------------------- | -------------------------- | ---------------- | ------------------------------------------------------------------------------------------- |
| `document_id`             | `VARCHAR(36)`              | Requis           | Pièce justificative retirée. Référence : `pta_activity_document.id`.                        |
| `replacement_document_id` | `VARCHAR(36)`              | Facultatif       | Nouvelle pièce associée au retrait, si elle existe. Référence : `pta_activity_document.id`. |
| `reason`                  | `VARCHAR(4000)`            | Requis           | Motif de retour, de retrait ou de déclaration ; obligations détaillées par contexte.        |
| `withdrawn_by_id`         | `VARCHAR(36)`              | Requis           | Compte ayant retiré la pièce. Référence : `auth_user.id`.                                   |
| `withdrawn_at`            | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant du retrait de la pièce.                                                             |

### 7.30. Relances d’échéance (`pta_activity_reminder`)

État des relances par activité, Agent et fin prévue ; la date de lecture est indépendante de l’envoi.

Pour les relances et les notifications d’affectation, de programmation et financières
décrites ci-dessous, un `email_completed_at` renseigné avec un `email_status` encore
à `unconfirmed` ne signifie pas que le message n’a pas été envoyé : la tentative
a pu commencer sans que son résultat soit enregistré. Elle n’est pas relancée
automatiquement.

Clé primaire : `id`.

| Champ                  | Type PostgreSQL            | Présence en base | Signification                                                                                                                                                                                                                                                                |
| ---------------------- | -------------------------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                   | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                                                                                                                                                       |
| `context_id`           | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`.                                                                                                                                                                  |
| `activity_id`          | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity_revision.activity_id`, `pta_activity.id`.                                                                                                                                                                                      |
| `approved_revision_id` | `VARCHAR(36)`              | Requis           | Révision approuvée servant de référence au dossier. Référence : `pta_activity_revision.id`.                                                                                                                                                                                  |
| `agent_id`             | `VARCHAR(36)`              | Requis           | Agent concerné par l’affectation ou la notification. Référence : `auth_user.id`.                                                                                                                                                                                             |
| `planned_end`          | `DATE`                     | Requis           | Date de fin prévue, sans heure.                                                                                                                                                                                                                                              |
| `due_on`               | `DATE`                     | Requis           | Date d’entrée dans la fenêtre de relance, 21 jours avant la fin prévue.                                                                                                                                                                                                      |
| `created_at`           | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                                                                                                                                                                                         |
| `read_at`              | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de lecture dans SIGRE ; NULL signifie non lu.                                                                                                                                                                                                                        |
| `email_status`         | `VARCHAR(16)`              | Requis           | Résultat connu de la tentative d’envoi, distinct de la lecture ou de la réception réelle.                                                                                                                                                                                    |
| `email_completed_at`   | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de prise en charge de la tentative d’envoi ou de décision de ne pas envoyer le message. Renseigné avant l’appel au prestataire, il empêche une nouvelle tentative ; il ne prouve ni la fin de l’envoi ni sa réception. Le résultat connu figure dans `email_status`. |
| `version`              | `INTEGER`                  | Requis           | Compteur utilisé pour détecter une modification concurrente.                                                                                                                                                                                                                 |

Valeurs codées : `email_status` : `unconfirmed`, `delivered`, `failed`, `uncertain`, `skipped`.

Unicité supplémentaire : `activity_id` + `agent_id` + `planned_end`.

Index explicitement déclarés :

- `reminder_recipient_created` : `agent_id`, `created_at`, `id`.

### 7.31. Notifications d’affectation (`pta_activity_assignment_notification`)

Notification liée à une affectation déterminée.

Clé primaire : `id`.

| Champ                | Type PostgreSQL            | Présence en base | Signification                                                                                                                                                                                                                                                                |
| -------------------- | -------------------------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                 | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                                                                                                                                                       |
| `context_id`         | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`.                                                                                                                                                                  |
| `activity_id`        | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity.id`.                                                                                                                                                                                                                           |
| `assignment_id`      | `VARCHAR(36)`              | Requis           | Affectation à l’origine de la notification. Référence : `pta_activity_agent_assignment.id`.                                                                                                                                                                                  |
| `agent_id`           | `VARCHAR(36)`              | Requis           | Agent concerné par l’affectation ou la notification. Référence : `auth_user.id`.                                                                                                                                                                                             |
| `assigned_by_id`     | `VARCHAR(36)`              | Requis           | Compte ayant effectué l’affectation. Référence : `auth_user.id`.                                                                                                                                                                                                             |
| `created_at`         | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                                                                                                                                                                                         |
| `read_at`            | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de lecture dans SIGRE ; NULL signifie non lu.                                                                                                                                                                                                                        |
| `email_status`       | `VARCHAR(16)`              | Requis           | Résultat connu de la tentative d’envoi, distinct de la lecture ou de la réception réelle.                                                                                                                                                                                    |
| `email_completed_at` | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de prise en charge de la tentative d’envoi ou de décision de ne pas envoyer le message. Renseigné avant l’appel au prestataire, il empêche une nouvelle tentative ; il ne prouve ni la fin de l’envoi ni sa réception. Le résultat connu figure dans `email_status`. |
| `version`            | `INTEGER`                  | Requis           | Compteur utilisé pour détecter une modification concurrente.                                                                                                                                                                                                                 |

Valeurs codées : `email_status` : `unconfirmed`, `delivered`, `failed`, `uncertain`, `skipped`.

Unicité supplémentaire : `assignment_id`.

Index explicitement déclarés :

- `assignment_notification_recipient_created` : `agent_id`, `created_at`, `id`.

### 7.32. Notifications de programmation (`pta_activity_workflow_notification`)

Notification par destinataire, révision et étape de traitement.

Clé primaire : `id`.

| Champ                | Type PostgreSQL            | Présence en base | Signification                                                                                                                                                                                                                                                                |
| -------------------- | -------------------------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                 | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                                                                                                                                                       |
| `context_id`         | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`.                                                                                                                                                                  |
| `activity_id`        | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity_revision.activity_id`, `pta_activity.id`.                                                                                                                                                                                      |
| `revision_id`        | `VARCHAR(36)`              | Requis           | Révision d’activité concernée. Référence : `pta_activity_revision.id`.                                                                                                                                                                                                       |
| `recipient_id`       | `VARCHAR(36)`              | Requis           | Compte destinataire du message. Référence : `auth_user.id`.                                                                                                                                                                                                                  |
| `kind`               | `VARCHAR(32)`              | Requis           | Nature de la contribution ou notification ; voir les valeurs de la table.                                                                                                                                                                                                    |
| `stage`              | `VARCHAR(16)`              | Requis           | Étape du circuit : supervisor, validator, ou agent pour une notification.                                                                                                                                                                                                    |
| `reason`             | `VARCHAR(4000)`            | Facultatif       | Motif de retour, de retrait ou de déclaration ; obligations détaillées par contexte.                                                                                                                                                                                         |
| `created_at`         | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                                                                                                                                                                                         |
| `read_at`            | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de lecture dans SIGRE ; NULL signifie non lu.                                                                                                                                                                                                                        |
| `handled_at`         | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant où le traitement métier associé n’est plus en attente ; distinct de la lecture.                                                                                                                                                                                      |
| `email_status`       | `VARCHAR(16)`              | Requis           | Résultat connu de la tentative d’envoi, distinct de la lecture ou de la réception réelle.                                                                                                                                                                                    |
| `email_completed_at` | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de prise en charge de la tentative d’envoi ou de décision de ne pas envoyer le message. Renseigné avant l’appel au prestataire, il empêche une nouvelle tentative ; il ne prouve ni la fin de l’envoi ni sa réception. Le résultat connu figure dans `email_status`. |
| `version`            | `INTEGER`                  | Requis           | Compteur utilisé pour détecter une modification concurrente.                                                                                                                                                                                                                 |

Valeurs codées : `email_status` : `unconfirmed`, `delivered`, `failed`, `uncertain`, `skipped`; `kind` : `activity_review`, `activity_correction`, `activity_approved`; `stage` : `supervisor`, `validator`, `agent`.

Unicité supplémentaire : `revision_id` + `recipient_id` + `kind` + `stage`.

Index explicitement déclarés :

- `activity_workflow_notification_recipient_created` : `recipient_id`, `created_at`, `id`.

### 7.33. Notifications financières (`pta_financial_workflow_notification`)

Notification par destinataire et demande ; la famille précise quelle demande est concernée.

Clé primaire : `id`.

| Champ                | Type PostgreSQL            | Présence en base | Signification                                                                                                                                                                                                                                                                |
| -------------------- | -------------------------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                 | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                                                                                                                                                       |
| `context_id`         | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct. Référence : `pta_activity.context_id`.                                                                                                                                                                  |
| `activity_id`        | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_activity.id`.                                                                                                                                                                                                                           |
| `request_kind`       | `VARCHAR(24)`              | Requis           | Famille de demande financière ; détermine la table de request_id.                                                                                                                                                                                                            |
| `request_id`         | `VARCHAR(36)`              | Requis           | Identifiant de la demande désignée par request_kind ; pas de clé étrangère polymorphe.                                                                                                                                                                                       |
| `recipient_id`       | `VARCHAR(36)`              | Requis           | Compte destinataire du message. Référence : `auth_user.id`.                                                                                                                                                                                                                  |
| `kind`               | `VARCHAR(32)`              | Requis           | Nature de la contribution ou notification ; voir les valeurs de la table.                                                                                                                                                                                                    |
| `stage`              | `VARCHAR(16)`              | Requis           | Étape du circuit : supervisor, validator, ou agent pour une notification.                                                                                                                                                                                                    |
| `reason`             | `VARCHAR(4000)`            | Facultatif       | Motif de retour, de retrait ou de déclaration ; obligations détaillées par contexte.                                                                                                                                                                                         |
| `created_at`         | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                                                                                                                                                                                         |
| `read_at`            | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de lecture dans SIGRE ; NULL signifie non lu.                                                                                                                                                                                                                        |
| `handled_at`         | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant où le traitement métier associé n’est plus en attente ; distinct de la lecture.                                                                                                                                                                                      |
| `email_status`       | `VARCHAR(16)`              | Requis           | Résultat connu de la tentative d’envoi, distinct de la lecture ou de la réception réelle.                                                                                                                                                                                    |
| `email_completed_at` | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de prise en charge de la tentative d’envoi ou de décision de ne pas envoyer le message. Renseigné avant l’appel au prestataire, il empêche une nouvelle tentative ; il ne prouve ni la fin de l’envoi ni sa réception. Le résultat connu figure dans `email_status`. |
| `version`            | `INTEGER`                  | Requis           | Compteur utilisé pour détecter une modification concurrente.                                                                                                                                                                                                                 |

Valeurs codées : `request_kind` : `funding`, `disbursement`, `virement`, `zero_spending`, `reversement`; `kind` : `financial_review`, `financial_correction`, `financial_approved`; `stage` : `supervisor`, `validator`, `agent`; `email_status` : `unconfirmed`, `delivered`, `failed`, `uncertain`, `skipped`.

Unicité supplémentaire : `request_kind` + `request_id` + `recipient_id` + `kind` + `stage`.

Index explicitement déclarés :

- `financial_workflow_notification_recipient_created` : `recipient_id`, `created_at`, `id`.

### 7.34. Récapitulatifs des contrôleurs (`pta_reviewer_summary_delivery`)

Trace de la tentative quotidienne par destinataire, avec les demandes retenues.

Clé primaire : `id`.

| Champ          | Type PostgreSQL            | Présence en base | Signification                                                                                                                     |
| -------------- | -------------------------- | ---------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `id`           | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                            |
| `context_id`   | `VARCHAR(3)`               | Requis           | Contexte propriétaire MJL ; ne représente pas un organisme distinct.                                                              |
| `recipient_id` | `VARCHAR(36)`              | Requis           | Compte destinataire du message. Référence : `auth_user.id`.                                                                       |
| `local_date`   | `DATE`                     | Requis           | Date du récapitulatif dans le fuseau Africa/Porto-Novo.                                                                           |
| `item_ids`     | `JSONB`                    | Requis           | Identités des demandes effectivement retenues dans le récapitulatif.                                                              |
| `item_count`   | `INTEGER`                  | Requis           | Nombre total de dossiers en attente au moment du récapitulatif ; peut dépasser la liste item_ids, limitée aux éléments présentés. |
| `status`       | `VARCHAR(16)`              | Requis           | Résultat connu du traitement du récapitulatif.                                                                                    |
| `created_at`   | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de création.                                                                                                              |
| `completed_at` | `TIMESTAMP WITH TIME ZONE` | Facultatif       | Instant de fin de traitement du récapitulatif.                                                                                    |
| `version`      | `INTEGER`                  | Requis           | Compteur utilisé pour détecter une modification concurrente.                                                                      |

Valeurs codées : `status` : `unconfirmed`, `delivered`, `failed`, `uncertain`, `skipped`.

Unicité supplémentaire : `recipient_id` + `local_date`.

Index explicitement déclarés :

- `reviewer_summary_recipient_created` : `recipient_id`, `created_at`.

### 7.35. Décisions de décaissement (`pta_disbursement_decision`)

Décisions conservées pour chaque étape du dossier ; elles ne sont pas remplacées par la décision suivante.

Clé primaire : `id`.

| Champ                       | Type PostgreSQL            | Présence en base | Signification                                                                                                                                      |
| --------------------------- | -------------------------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                        | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                             |
| `activity_id`               | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_disbursement_request.activity_id`.                                                                            |
| `request_id`                | `VARCHAR(36)`              | Requis           | Demande concernée ; voir la relation précisée pour cette table. Référence : `pta_disbursement_request.id`, `pta_disbursement_decision.request_id`. |
| `stage`                     | `VARCHAR(16)`              | Requis           | Étape de décision : supervisor pour le Superviseur, validator pour le Validateur.                                                                  |
| `outcome`                   | `VARCHAR(16)`              | Requis           | Résultat de la décision ou de l’événement, selon la table.                                                                                         |
| `actor_id`                  | `VARCHAR(36)`              | Requis           | Compte auteur de la décision ou de la déclaration. Référence : `auth_user.id`.                                                                     |
| `actor_role`                | `VARCHAR(32)`              | Requis           | Profil de l’auteur au moment de la décision.                                                                                                       |
| `decided_at`                | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de décision.                                                                                                                               |
| `reason`                    | `VARCHAR(4000)`            | Facultatif       | Motif de retour, de retrait ou de déclaration ; obligations détaillées par contexte.                                                               |
| `prevalidation_decision_id` | `VARCHAR(36)`              | Facultatif       | Décision de prévalidation à laquelle la décision finale est rattachée. Référence : `pta_disbursement_decision.id`.                                 |

Valeurs codées : `stage` : `supervisor`, `validator`.

Unicité supplémentaire : `request_id` + `id`; `request_id` + `stage`.

### 7.36. Décisions de virement (`pta_virement_decision`)

Décisions conservées pour chaque étape du dossier ; elles ne sont pas remplacées par la décision suivante.

Clé primaire : `id`.

| Champ                       | Type PostgreSQL            | Présence en base | Signification                                                                                                                              |
| --------------------------- | -------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| `id`                        | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                     |
| `activity_id`               | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_virement_request.activity_id`.                                                                        |
| `request_id`                | `VARCHAR(36)`              | Requis           | Demande concernée ; voir la relation précisée pour cette table. Référence : `pta_virement_request.id`, `pta_virement_decision.request_id`. |
| `stage`                     | `VARCHAR(16)`              | Requis           | Étape de décision : supervisor pour le Superviseur, validator pour le Validateur.                                                          |
| `outcome`                   | `VARCHAR(16)`              | Requis           | Résultat de la décision ou de l’événement, selon la table.                                                                                 |
| `actor_id`                  | `VARCHAR(36)`              | Requis           | Compte auteur de la décision ou de la déclaration. Référence : `auth_user.id`.                                                             |
| `actor_role`                | `VARCHAR(32)`              | Requis           | Profil de l’auteur au moment de la décision.                                                                                               |
| `decided_at`                | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de décision.                                                                                                                       |
| `reason`                    | `VARCHAR(4000)`            | Facultatif       | Motif de retour, de retrait ou de déclaration ; obligations détaillées par contexte.                                                       |
| `prevalidation_decision_id` | `VARCHAR(36)`              | Facultatif       | Décision de prévalidation à laquelle la décision finale est rattachée. Référence : `pta_virement_decision.id`.                             |

Valeurs codées : `stage` : `supervisor`, `validator`.

Unicité supplémentaire : `request_id` + `stage`; `request_id` + `id`.

### 7.37. Décisions de financement complémentaire (`pta_funding_decision`)

Décisions conservées pour chaque étape du dossier ; elles ne sont pas remplacées par la décision suivante.

Clé primaire : `id`.

| Champ                       | Type PostgreSQL            | Présence en base | Signification                                                                                                                            |
| --------------------------- | -------------------------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                        | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                   |
| `activity_id`               | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_funding_request.activity_id`.                                                                       |
| `request_id`                | `VARCHAR(36)`              | Requis           | Demande concernée ; voir la relation précisée pour cette table. Référence : `pta_funding_decision.request_id`, `pta_funding_request.id`. |
| `stage`                     | `VARCHAR(16)`              | Requis           | Étape de décision : supervisor pour le Superviseur, validator pour le Validateur.                                                        |
| `outcome`                   | `VARCHAR(16)`              | Requis           | Résultat de la décision ou de l’événement, selon la table.                                                                               |
| `actor_id`                  | `VARCHAR(36)`              | Requis           | Compte auteur de la décision ou de la déclaration. Référence : `auth_user.id`.                                                           |
| `actor_role`                | `VARCHAR(32)`              | Requis           | Profil de l’auteur au moment de la décision.                                                                                             |
| `decided_at`                | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de décision.                                                                                                                     |
| `reason`                    | `VARCHAR(4000)`            | Facultatif       | Motif de retour, de retrait ou de déclaration ; obligations détaillées par contexte.                                                     |
| `prevalidation_decision_id` | `VARCHAR(36)`              | Facultatif       | Décision de prévalidation à laquelle la décision finale est rattachée. Référence : `pta_funding_decision.id`.                            |

Valeurs codées : `stage` : `supervisor`, `validator`.

Unicité supplémentaire : `request_id` + `id`; `request_id` + `stage`.

### 7.38. Décisions de reversement (`pta_reversement_decision`)

Décisions conservées pour chaque étape du dossier ; elles ne sont pas remplacées par la décision suivante.

Clé primaire : `id`.

| Champ                       | Type PostgreSQL            | Présence en base | Signification                                                                                                                                    |
| --------------------------- | -------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `id`                        | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                           |
| `activity_id`               | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_reversement_request.activity_id`.                                                                           |
| `request_id`                | `VARCHAR(36)`              | Requis           | Demande concernée ; voir la relation précisée pour cette table. Référence : `pta_reversement_decision.request_id`, `pta_reversement_request.id`. |
| `stage`                     | `VARCHAR(16)`              | Requis           | Étape de décision : supervisor pour le Superviseur, validator pour le Validateur.                                                                |
| `outcome`                   | `VARCHAR(16)`              | Requis           | Résultat de la décision ou de l’événement, selon la table.                                                                                       |
| `actor_id`                  | `VARCHAR(36)`              | Requis           | Compte auteur de la décision ou de la déclaration. Référence : `auth_user.id`.                                                                   |
| `actor_role`                | `VARCHAR(32)`              | Requis           | Profil de l’auteur au moment de la décision.                                                                                                     |
| `decided_at`                | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de décision.                                                                                                                             |
| `reason`                    | `VARCHAR(4000)`            | Facultatif       | Motif de retour, de retrait ou de déclaration ; obligations détaillées par contexte.                                                             |
| `prevalidation_decision_id` | `VARCHAR(36)`              | Facultatif       | Décision de prévalidation à laquelle la décision finale est rattachée. Référence : `pta_reversement_decision.id`.                                |

Valeurs codées : `stage` : `supervisor`, `validator`.

Unicité supplémentaire : `request_id` + `id`; `request_id` + `stage`.

### 7.39. Décisions de déclaration sans dépense (`pta_zero_spending_decision`)

Décisions conservées pour chaque étape du dossier ; elles ne sont pas remplacées par la décision suivante.

Clé primaire : `id`.

| Champ                       | Type PostgreSQL            | Présence en base | Signification                                                                                                                           |
| --------------------------- | -------------------------- | ---------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| `id`                        | `VARCHAR(36)`              | Requis           | Identifiant technique de la ligne ; distinct de la référence affichée.                                                                  |
| `activity_id`               | `VARCHAR(36)`              | Requis           | Activité concernée. Référence : `pta_zero_spending_declaration.activity_id`.                                                            |
| `declaration_id`            | `VARCHAR(36)`              | Requis           | Déclaration d’absence de dépense examinée. Référence : `pta_zero_spending_decision.declaration_id`, `pta_zero_spending_declaration.id`. |
| `stage`                     | `VARCHAR(16)`              | Requis           | Étape de décision : supervisor pour le Superviseur, validator pour le Validateur.                                                       |
| `outcome`                   | `VARCHAR(16)`              | Requis           | Résultat de la décision ou de l’événement, selon la table.                                                                              |
| `actor_id`                  | `VARCHAR(36)`              | Requis           | Compte auteur de la décision ou de la déclaration. Référence : `auth_user.id`.                                                          |
| `actor_role`                | `VARCHAR(32)`              | Requis           | Profil de l’auteur au moment de la décision.                                                                                            |
| `decided_at`                | `TIMESTAMP WITH TIME ZONE` | Requis           | Instant de décision.                                                                                                                    |
| `reason`                    | `VARCHAR(4000)`            | Facultatif       | Motif de retour, de retrait ou de déclaration ; obligations détaillées par contexte.                                                    |
| `prevalidation_decision_id` | `VARCHAR(36)`              | Facultatif       | Décision de prévalidation à laquelle la décision finale est rattachée. Référence : `pta_zero_spending_decision.id`.                     |

Valeurs codées : `stage` : `supervisor`, `validator`.

Unicité supplémentaire : `declaration_id` + `id`; `declaration_id` + `stage`.

## 8. Gouvernance, conservation et confidentialité

### Responsabilités

| Acteur                             | Responsabilité sur les données                                                                                                                        |
| ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| MJL, propriétaire de l’application | Définir les finalités, les responsables des données et les règles de conservation, puis décider de la remise et de l’acceptation.                     |
| Agent de saisie affecté            | Préparer et renseigner les dossiers autorisés, expliquer les corrections et déposer les justificatifs.                                                |
| Superviseur                        | Examiner et prévalider les dossiers éligibles sans modifier les faits de la décision à prendre.                                                       |
| Validateur                         | Prendre la décision définitive dans le respect de l’indépendance du contrôle et gérer les références autorisées.                                      |
| Admin technique                    | Gérer les comptes et leurs accès ; ce rôle ne confère pas de droit de validation métier.                                                              |
| Équipe d’exploitation autorisée    | Protéger les accès techniques, les clés, les sauvegardes et les opérations de restauration.                                                           |
| Équipe de maintenance              | Faire évoluer les structures par migrations contrôlées, préserver les faits historiques et vérifier les interactions avec les circuits de traitement. |

Ces fonctions décrivent les responsabilités à attribuer ; elles ne désignent pas
une personne nominative ni une durée légale de conservation. Le responsable
habilité doit arrêter les durées par catégorie, les conditions d’archivage et
les modalités de suppression autorisées. Aucune durée générale de conservation
des données métier n’est inventée ici.

### Catégories de données et précautions

| Catégorie                       | Exemples                                                       | Traitement                                                                                                                           |
| ------------------------------- | -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| Identité et accès               | Email, nom, profil, état du compte.                            | Accès limité aux fonctions autorisées ; désactivation distincte d’une suppression de l’historique.                                   |
| Secrets et preuves de connexion | Empreintes de mot de passe, vérificateurs, session, anti-CSRF. | Ne pas les exposer dans les exports, captures, rapports ou journaux. L’expiration d’un secret ne prouve pas sa suppression physique. |
| Programmation et réalisation    | Activités, budgets, dates, avancement et dépenses.             | Contrôle du profil, de l’affectation et de l’état ; corrections par les fonctions prévues.                                           |
| Décisions et traces             | Révisions, décisions, contributions et audit.                  | Conservation des faits initiaux ; pas de réécriture directe pour corriger un dossier.                                                |
| Pièces justificatives           | Contenu binaire, nom et empreinte du document.                 | Téléchargement autorisé par le serveur ; le retrait bloque les nouveaux accès sans rappeler les copies déjà téléchargées.            |
| Notifications                   | Destinataire, lecture, traitement, résultat d’envoi.           | Distinguer notification lue, dossier traité et envoi tenté ; aucun de ces faits ne prouve à lui seul les deux autres.                |

L’empreinte SHA-256 d’un fichier aide à vérifier qu’il n’a pas changé ; elle ne le
chiffre pas. Les données sensibles et les sauvegardes nécessitent une protection
de stockage et une gestion des clés adaptées à l’environnement. La présence de
champs `BYTEA` ou `JSONB` n’apporte pas de chiffrement à elle seule.

### Cycle de vie et reprise

Aucun ancien dossier n’est à importer pour le démarrage prévu. Les données sont
créées par les parcours autorisés de SIGRE. La suppression d’un brouillon, le
retrait d’un élément, la clôture et la désactivation d’un compte sont des opérations
différentes : elles ne doivent pas être remplacées par une suppression SQL
indifférenciée.

Une sauvegarde cohérente doit préserver les données métier, les comptes, les
révisions, les décisions et les pièces binaires nécessaires à leur lecture.
Une restauration se vérifie sur une cible distincte avant utilisation. La durée
de conservation des sauvegardes ne fixe pas celle des données métier.

Une modification du schéma doit maintenir la compréhension des anciennes
révisions et déclarations. Les champs historiques, notamment le lien facultatif
d’une ancienne déclaration de reversement, doivent être interprétés selon leur
contexte ; une valeur absente n’autorise pas à inventer une décision passée.

## 9. Utilisation et mise à jour du référentiel

Pour diagnostiquer un dossier, distinguer d’abord son état courant, la dernière
révision approuvée et la décision ou déclaration recherchée. Lire les montants
avec leurs unités et les dates avec leur fonction. Une décision historique reste
attachée à son dossier même si son PTA courant a changé.

Ce document décrit des structures et règles ; il ne donne pas d’autorisation de
modifier directement la base. Les changements passent par les traitements
applicatifs ou une migration explicitement préparée et vérifiée. Une équipe de
maintenance doit mettre à jour les champs, relations et explications concernés
quand une évolution modifie leur signification.

Les captures destinées aux autres guides et les exemples de diagnostic doivent
utiliser des données fictives ou correctement anonymisées. Le référentiel ne
contient ni identifiants de connexion réels, ni documents métier, ni export de
base de données.
