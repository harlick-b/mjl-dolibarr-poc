# Guide de l’API et de maintenance de SIGRE

> Périmètre daté : ce livrable décrit les sources du 8 décembre 2026, et non
> l’ensemble de la configuration VM actuelle. Les ajouts MinIO et Vault ne sont
> pas tous décrits ici. Actualiser ce document avant remise au client selon le
> [plan documentaire](plan-livrables-documentaires.md). L’[état du projet](project-status.md)
> et le [guide VM](../deploy/vm/README.md) décrivent les limites actuelles.

## 1. Objet et périmètre

Ce guide s’adresse à l’équipe technique qui reprend le développement ou le support
de SIGRE. L’application permet de programmer des activités, de les faire approuver,
de suivre leur réalisation et de traiter les demandes financières associées.
Elle enregistre les déclarations de paiement ; elle n’effectue aucune opération bancaire.

Version étudiée : sources du commit `2c0f8cd9`, au 8 décembre 2026, avec les migrations
jusqu’à `0059_reviewer_summary_delivery`. La description OpenAPI des pièces jointes financières a été corrigée dans cette
tranche documentaire ; les routes et leur comportement restent inchangés. Aucune base déployée n’a été interrogée pour
rédiger ce guide. Les exemples sont fictifs ; ils ne prouvent pas un essai en production.

Le guide décrit les parcours internes. Le contrat joint `api/openapi.json` est
l’export intégral généré par l’application : ses identifiants, valeurs codées et
libellés techniques restent ceux du logiciel. Il ne constitue pas une API publique
ouverte aux systèmes tiers. Une interconnexion externe et le SSO demandent un
travail distinct ; le SSO attend encore son raccordement au service de la DSI et sa vérification.

Le guide explique les règles d’utilisation ; le contrat joint donne les formes
exactes des paramètres, des corps JSON et des réponses. Pour comprendre un appel :

1. Lire le parcours et les autorisations ci-dessous.
2. Retrouver la méthode et le chemin dans le catalogue.
3. Ouvrir l’entrée correspondante de `paths` dans le contrat.
4. Suivre les références `$ref` vers `components.schemas` pour les champs imbriqués.

Dans un schéma, `required` indique les propriétés obligatoires ; une propriété
obligatoire peut autoriser `null`. `enum` donne les valeurs admises, `pattern` le
format, et `additionalProperties: false` interdit les champs supplémentaires.
Les contrôles métier peuvent ajouter des conditions que ces schémas ne peuvent
pas exprimer, par exemple le montant encore disponible ou l’identité du prévalidateur.

## 2. Vocabulaire et formats

| Terme        | Sens dans SIGRE                                                                        |
| ------------ | -------------------------------------------------------------------------------------- |
| Projet       | Ensemble d’activités rattaché à un organisme financeur.                                |
| PTA          | Planification des activités sur l’année ; un PTA par projet et année.                  |
| Activité     | Dossier planifié, approuvé puis exécuté.                                               |
| Tâche        | Unité de travail ; `task` dans l’API.                                                  |
| Sous-tâche   | Décomposition d’une tâche sur un seul niveau ; `subtask`.                              |
| Catégorie    | Type de tâche, désigné par `type_id`.                                                  |
| Révision     | Copie de la programmation soumise à décision, conservée dans l’historique.             |
| Décaissement | Autorisation financière portant sur les dépenses finales enregistrées.                 |
| Virement     | Demande liée à un décaissement autorisé, suivie d’une déclaration de paiement externe. |
| Reversement  | Restitution du reliquat calculé par SIGRE, avec demande puis déclaration.              |

Les montants sont des **chaînes de chiffres en XOF**, par exemple `"125000"`,
sans séparateur, symbole monétaire ni décimales. Ne pas les convertir en nombres
à virgule flottante. `null` signifie inconnu, `"0"` signifie zéro explicitement
renseigné. Le stockage utilise des entiers exacts ; les limites métier et de
stockage restent applicables même si un schéma ne donne qu’une expression régulière.

Les dates de programmation sont au format `YYYY-MM-DD`. Les horodatages portent
un fuseau ; l’affichage humain doit les convertir explicitement dans le fuseau
souhaité. Les poids et les progrès saisis sont des chaînes représentant un
pourcentage entier, par exemple `"50"`. Les calculs internes conservent une
précision au centième de pourcentage ; ne pas réécrire les valeurs historiques.

Les identifiants techniques sont distincts des références lisibles d’activité.
Conserver les identifiants retournés par le serveur. Les noms de champs sont en
`snake_case`. Respecter les barres finales des URL indiquées au catalogue.

## 3. Connexion et protection des appels

### 3.1. Adresse et session

Les routes métier commencent par `/api/v1`. Les sondes sont sous `/api/health`.
Le navigateur appelle la même origine que l’application, par exemple
`https://sigre.example.org/api/v1/auth/session`. Ce domaine est un exemple.
En développement, Vite relaie `/api` vers FastAPI.

L’API utilise un cookie de session, pas un jeton Bearer. En HTTPS, le cookie est
`__Host-mjl`, avec `Secure`, `HttpOnly`, `SameSite=Lax` et le chemin `/`.
Le cookie local HTTP s’appelle `mjl_local`. Le navigateur conserve le cookie ;
le JavaScript de l’application ne doit pas chercher à le lire.

Pour les opérations de modification, transmettre également :

- `Origin` correspondant exactement à l’origine configurée ; le navigateur le fournit.
- `X-CSRF-Token` contenant la valeur `csrf` de la session courante.
- Le `Content-Type` attendu par la route.

Le contrôle CSRF empêche un autre site de faire agir le navigateur à l’insu de
l’utilisateur. Il s’applique aussi aux étapes de connexion qui modifient un état.
Le serveur vérifie également `Host`. Une origine incorrecte ne se corrige pas en
désactivant ces protections.

### 3.2. Séquence de connexion

| Étape                     | Appel                                              | Résultat attendu                                                 |
| ------------------------- | -------------------------------------------------- | ---------------------------------------------------------------- |
| Préparer le contexte      | `GET /api/v1/auth/session`                         | État `anonymous`, valeur `csrf`, cookie si nécessaire.           |
| Vérifier les identifiants | `POST /api/v1/auth/login` avec `email`, `password` | HTTP 202, état `pending` ; envoi du code OTP.                    |
| Relire le contexte        | `GET /api/v1/auth/session`                         | État `pending` et jeton CSRF courant.                            |
| Vérifier le code          | `POST /api/v1/auth/otp/verify` avec `code`         | État `verified`, `user`, `csrf`, `expires_at` et nouveau cookie. |
| Utiliser l’application    | Appels métier avec la session vérifiée             | Accès selon le rôle, la ressource et l’état du dossier.          |
| Se déconnecter            | `POST /api/v1/auth/logout` avec `{}`               | HTTP 204 ; suppression du cookie.                                |

Conserver le nouveau `csrf` après la vérification OTP. Le code est une chaîne :
un zéro initial doit être conservé. L’envoi d’un code ne signifie pas que la
connexion est terminée. Le renvoi utilise `POST /api/v1/auth/otp/resend` avec `{}`.

Le code expire après dix minutes ; cinq tentatives échouées déclenchent un blocage
de dix minutes. Les renvois sont espacés d’au moins 60 secondes et limités à trois.
Les sessions ont des limites d’inactivité et de durée totale de 24 heures ; les
lectures automatiques ne prolongent pas l’inactivité. Plusieurs appareils sont
possibles, chacun avec sa session.

L’invitation et la récupération de mot de passe utilisent un `selector` et un
`verifier` reçus dans le lien. L’acceptation ou la réinitialisation ne connecte pas
l’utilisateur. La réponse à une demande de récupération reste neutre pour éviter
de révéler l’existence d’un compte. Les mots de passe ne sont ni tronqués ni
nettoyés automatiquement.

### 3.3. Exemple d’appel depuis l’application

Ce fragment s’exécute dans une page de même origine, après connexion. `csrf`
est la valeur de la session vérifiée. Il illustre le protocole ; dans le projet,
utiliser le client HTTP partagé plutôt que recopier cette fonction.

```javascript
const response = await fetch("/api/v1/notifications/" + notification.id + "/", {
  method: "PATCH",
  credentials: "same-origin",
  headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
  body: JSON.stringify({ expected_version: notification.version }),
});
const result = await response.json();
if (!response.ok) {
  // Conserver le formulaire et présenter result.message et result.fields.
  throw result;
}
// result contient la notification mise à jour, dont read_at et version.
```

Ne jamais copier de cookie réel, de mot de passe ou d’OTP dans la documentation,
les tickets ou les journaux. Pour une reproduction, utiliser un compte de test
sur une base isolée et collecter uniquement les faits nécessaires.

## 4. Autorisations et concurrence

### 4.1. Rôles internes

| Rôle affiché                       | Valeur API             | Responsabilités principales                                                                                                                   |
| ---------------------------------- | ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Admin                              | `ADMIN_PLATEFORME`     | Inviter, consulter les comptes, désactiver les comptes éligibles, consulter l’audit. Aucune mutation métier.                                  |
| Agent de saisie                    | `AGENT_SAISIE`         | Préparer, soumettre et exécuter les activités auxquelles il est affecté ; demander les opérations financières.                                |
| Agent superviseur et prévalidateur | `AGENT_VERIFICATEUR`   | Créer les PTA et les fiches initiales d’activité, gérer les affectations, prévalider ou retourner.                                            |
| Validateur définitif               | `VALIDATEUR_DEFINITIF` | Gérer les organismes et projets, créer les PTA et les fiches initiales d’activité, approuver ou retourner, administrer les pièces autorisées. |

Un rôle ne suffit pas : le serveur contrôle aussi l’affectation, les contributions,
les décisions antérieures, la version et l’état du dossier. Les deux étapes de
validation nécessitent des personnes distinctes. Les exclusions des contributeurs
financiers et de l’auteur de la soumission restent applicables.

Les propriétés `allowed_actions` indiquent les actions actuellement proposées pour
la ressource et l’utilisateur. Elles servent à présenter l’interface ; le serveur
recontrôle l’autorisation lors de l’appel. Une ancienne réponse ne constitue donc
pas une permission permanente. Une notification ne donne aucun droit supplémentaire.

Le changement de rôle est désactivé. `PATCH /access/users/{identifier}` accepte
la désactivation avec `deactivate: true`, pas une modification de rôle ni une
réactivation. Le choix initial du rôle reste possible dans l’invitation.

### 4.2. Versions et répétition d’une commande

`expected_version` est la version lue avant l’action. Pour les opérations sur
l’activité, y compris les demandes financières et leurs décisions, c’est la version
de **l’activité**, et non un numéro de décision. Les réponses financières exposent
`activity_version`. Pour les comptes, invitations et notifications, utiliser la
version de l’objet concerné.

`expected_approved_revision_id` désigne la programmation approuvée qui sert de
base à l’action. Ce champ ne se remplace pas par l’identifiant d’une révision
encore en examen. Certaines commandes portent aussi `expected_revision_id` pour
identifier exactement la demande en cours.

Si quelqu’un intervient entre la lecture et l’enregistrement, un conflit peut
être retourné. Conserver la saisie, relire le dossier et demander à l’utilisateur
de vérifier les différences avant de soumettre à nouveau. Ne pas remplacer
silencieusement la version et répéter l’action.

La création d’activité utilise un `request_key` UUID. Conserver la même clé pour
la même tentative de création ; ne pas la régénérer lors d’un simple problème
réseau. Cette protection est propre à cette commande : l’API n’offre pas de clé
d’idempotence générale pour toutes les mutations. Après une réponse perdue,
relire le dossier et son historique avant de décider d’une nouvelle commande.

## 5. Parcours métier

### 5.1. Préparer et approuver une activité

Le projet et le PTA annuel doivent exister avant la création de l’activité.
Le Validateur crée le projet ; le Superviseur ou le Validateur crée le PTA.
La création utilise la même URL, mais le corps dépend du rôle connecté :

| Rôle                                | Modèle d’entrée       | Affectation et contenu                                                                            |
| ----------------------------------- | --------------------- | ------------------------------------------------------------------------------------------------- |
| Agent de saisie                     | `ActivityCreate`      | Programmation avec `tasks` ; le créateur est automatiquement affecté. Ne pas envoyer `agent_ids`. |
| Superviseur ou Validateur définitif | `ActivityBriefCreate` | Fiche initiale avec au moins un Agent actif dans `agent_ids` ; ni `allocation` ni `tasks`.        |

Ces deux modèles ne sont pas interchangeables : un corps valide selon OpenAPI
peut être refusé en 403 si son modèle ne correspond pas au rôle connecté.
Le rôle est celui de la session, pas un champ à ajouter à la requête.

Exemple de fiche initiale créée par un Superviseur ou un Validateur :

```json
{
  "request_key": "10000000-0000-4000-8000-000000000002",
  "name": "Formation des agents",
  "description": "Préparer la programmation de la session régionale.",
  "agent_ids": ["40000000-0000-4000-8000-000000000001"]
}
```

Remplacer l’identifiant fictif par celui d’un Agent actif. Les dates sont
facultatives dans cette fiche ; si elles sont fournies, elles doivent respecter
la période admissible. L’Agent affecté complète ensuite la programmation.

Pour une création directement par l’Agent, le parcours est le suivant :

1. Lire le PTA, les catégories et les agents disponibles si nécessaire.
2. Créer l’activité par `POST /projects/{identifier}/ptas/{year}/activities/`.
3. Enregistrer la programmation par `PATCH /activities/{identifier}/`.
4. Soumettre par `POST /activities/{identifier}/submissions/`.
5. Un Superviseur envoie une décision `prevalidate` sur la révision retournée.
6. Un Validateur distinct envoie une décision `approve` sur cette même révision.

Une décision `return` exige un motif. L’Agent corrige puis soumet une nouvelle
révision ; il ne modifie pas la copie déjà soumise. Les versions doivent être
relues entre chaque intervention.

Le corps de programmation contient `name`, `description`, `planned_start`,
`planned_end`, `allocation` et `tasks`. Chaque tâche comporte `id` si elle existe,
`type_id`, `name`, `description`, `allocation`, `weight`, ses dates et `subtasks`.
Les sous-tâches ont les mêmes données de programmation sans `type_id` et sans
niveau enfant supplémentaire. La catégorie est héritée de la tâche.

**Le PATCH de programmation transmet la programmation complète**, pas seulement
le champ modifié. Les valeurs par défaut et les listes absentes peuvent remplacer
le contenu courant. Reprendre les identifiants des tâches et sous-tâches existantes
pour conserver leur identité. Ne pas envoyer la réponse complète du serveur,
qui contient des propriétés en lecture seule.

Un brouillon peut rester incomplet. La soumission exige notamment les dates,
les catégories, un total des poids de 100 %, l’équilibre des montants et des
périodes contenues dans celles des parents. Les plafonds sont de 100 tâches par
activité et 100 sous-tâches par tâche dans le contrat d’entrée.

Exemple de corps de création pour un Agent, dans un PTA 2027 existant.
La catégorie doit être remplacée par un identifiant réellement lu dans cet environnement.

```json
{
  "request_key": "10000000-0000-4000-8000-000000000001",
  "name": "Formation des agents",
  "description": "Session de formation régionale",
  "planned_start": "2027-03-01",
  "planned_end": "2027-03-31",
  "allocation": "100000",
  "tasks": [
    {
      "type_id": "20000000-0000-4000-8000-000000000001",
      "name": "Organiser la session",
      "description": "",
      "allocation": "100000",
      "weight": "100",
      "planned_start": "2027-03-01",
      "planned_end": "2027-03-31",
      "subtasks": []
    }
  ]
}
```

La réponse de création est un `ActivityOutput` avec notamment `id`, `reference`,
`version`, `state`, `tasks` et `allowed_actions`. Une création nouvelle répond 201 ;
un résultat de création déjà reconnu peut répondre 200. Pour soumettre, le corps
est `{"expected_version": 1}` si la version actuellement lue est bien 1.
Le résultat est une révision, pas une simple confirmation textuelle.

### 5.2. Modifier, retirer ou transférer

Une activité déjà approuvée passe par une modification contrôlée via `amendments`.
Le motif et l’identifiant de la révision approuvée sont fournis. Un brouillon de
modification ne remplace pas encore la programmation approuvée ; sa soumission
engage le circuit de décision.

Le retrait utilise `withdrawals`. Il exige l’absence de réalisation, y compris
un montant nul saisi, un progrès physique ou une fin de tâche, ainsi que l’absence
de traitement financier et de modification concurrente de programmation.
Son approbation est définitive ; l’historique est conservé.

Le transfert utilise `transfers`, avec `target_pta_id`, `reason`, les versions
attendues, les dates de l’activité et la liste des tâches/sous-tâches concernées.
La destination est un PTA existant d’une année ultérieure du même projet.
L’activité conserve son identité et les réalisations enregistrées. Tant qu’aucune
réalisation n’existe, sa date de début peut être déplacée ; après démarrage, elle
est conservée. Les travaux terminés gardent leurs dates. Les travaux commencés
mais inachevés conservent leur début et reçoivent une nouvelle fin saisie par l’Agent.

Toutes les années couvertes doivent avoir un PTA. Les montants ne sont pas
répartis entre années : chaque PTA concerné présente les montants complets,
avec le risque de double comptage en additionnant les totaux annuels. Le total
projet compte l’activité une seule fois.

Le transfert reste une demande jusqu’à l’approbation finale. À cette approbation,
les demandes financières non validées sont annulées ; les autorisations déjà
validées restent utilisables. L’Agent doit être informé de cette annulation avant
la soumission. Les décisions passent par les routes de révision ordinaires.

### 5.3. Corriger des dépenses déjà gelées financièrement

Une dépense couverte par un décaissement approuvé ne se corrige pas par le PATCH
de réalisation ni par une modification ordinaire de programmation. L’Agent
responsable ouvre une demande distincte en utilisant
`POST /api/v1/activities/{identifier}/amendments/` avec `expense_changes`.
Sans ce champ, le serveur applique le parcours de modification ordinaire et
refuse les dépenses gelées.

L’activité doit être approuvée, avec un décaissement approuvé, sans autre
modification, retrait ou transfert en cours. Aucun virement externe ne doit avoir
été confirmé et l’activité ne doit pas être clôturée. Les versions fournies doivent
correspondre à l’activité et à sa révision approuvée courantes.

Chaque correction cible une tâche sans sous-tâches, ou une sous-tâche avec
l’identifiant de sa tâche parente. Elle porte sur une dépense déjà renseignée.
`amount` est le **nouveau montant complet**, pas la différence à retrancher.
Les montants sont non négatifs ; le total corrigé ne peut pas dépasser le total
des dépenses antérieur. Au moins un montant doit effectivement changer.
Les éléments non mentionnés gardent leur montant. Ne pas corriger à la fois
une tâche totalisatrice et ses enfants.

Exemple : ramener la dépense d’une tâche sans sous-tâches de 80 000 à 75 000 F CFA.
Les identifiants et la version sont à reprendre de la lecture courante :

```json
{
  "expected_version": 8,
  "expected_approved_revision_id": "30000000-0000-4000-8000-000000000001",
  "reason": "Le justificatif confirme une dépense de 75 000 F CFA.",
  "expense_changes": [
    {
      "task_id": "50000000-0000-4000-8000-000000000001",
      "subtask_id": null,
      "amount": "75000"
    }
  ]
}
```

Le traitement suit ces étapes :

1. L’ouverture crée un brouillon de correction et conserve les dépenses courantes.
   La réponse contient l’activité mise à jour et sa nouvelle `version`.
2. L’Agent soumet par `POST /api/v1/activities/{identifier}/submissions/`, avec
   cette version attendue. Un décaissement encore en examen doit d’abord être
   traité ou annulé. La programmation ne se modifie pas dans cette correction.
3. À la **soumission**, les virements non exécutés, y compris ceux déjà approuvés,
   sont annulés avec conservation de leurs décisions et du lien vers la correction.
   Les traitements financiers concurrents sont suspendus pendant l’examen.
4. La révision suit les décisions ordinaires `prevalidate`, puis `approve`, sur
   `/activities/{identifier}/revisions/{revision_id}/decisions/`. Les auteurs de
   réalisation et contributeurs financiers exclus ne peuvent pas la valider.
5. L’approbation applique les nouveaux montants et ajuste la base financière
   utilisable. Les anciennes dépenses et autorisations restent dans l’historique ;
   elles ne sont pas réécrites. Un nouveau virement exige une nouvelle demande
   et de nouvelles décisions.

Un retour ou une annulation conserve les dépenses précédentes, mais ne réactive
pas les virements annulés à la soumission. Une correction approuvée à zéro permet
le parcours de clôture correspondant sans créer de paiement artificiel.

### 5.4. Enregistrer la réalisation

Lire `/activities/{identifier}/execution/` pour disposer de la programmation
approuvée, de la version et des actions disponibles. Utiliser la route de tâche
sans sous-tâches ou celle de la sous-tâche ; ne pas saisir un montant total de tâche
en plus des montants de ses enfants.

Exemple de corps pour une tâche sans sous-tâches :

```json
{
  "action": "record",
  "expected_version": 4,
  "expected_approved_revision_id": "30000000-0000-4000-8000-000000000001",
  "actual_spent": "80000",
  "execution_completed": true,
  "progress": "100",
  "execution_observation": "Session réalisée.",
  "correction_reason": null
}
```

Les valeurs de version et de révision sont à reprendre de la lecture courante.
L’enregistrement matérialise le début de réalisation ; il n’existe pas d’étape
API distincte « démarrer ». Une correction d’une dépense enregistrée demande un
motif selon l’état du dossier. La réalisation physique ne vaut pas approbation
financière. Les dépenses gelées ne se corrigent pas par une simple saisie.

### 5.5. Traiter les demandes financières

| Ressource sous `/activities/{identifier}/` | Conditions et effet                                                                                                            |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------ |
| `funding-requests/`                        | Financement complémentaire lié à une hausse budgétaire approuvée. Montant calculé sur l’augmentation, pas sur le budget total. |
| `disbursement-requests/`                   | Décaissement après achèvement des travaux approuvés ; montant positif dans le solde de dépenses admissible.                    |
| `virement-requests/`                       | Virement rattaché à un décaissement approuvé ; montant positif dans le solde disponible.                                       |
| `zero-spending-declarations/`              | Déclaration motivée lorsque tous les travaux sont terminés avec zéro dépense explicite.                                        |
| `reversement-requests/`                    | Demande de reversement du reliquat calculé après rapprochement des décaissements et virements.                                 |

Chaque demande passe par prévalidation puis validation distincte. Les routes
`decisions/` utilisent `decision` et, pour un retour, `reason`. Les routes
`cancellation/` exigent un motif et ne permettent pas d’effacer les décisions.
Un retour met fin à la demande concernée : une nouvelle soumission crée un
nouveau dossier de demande.

Exemple de décaissement sans pièce jointe :

```json
{
  "expected_version": 5,
  "expected_approved_revision_id": "30000000-0000-4000-8000-000000000001",
  "amount": "80000",
  "observation": "Dépenses de la session achevée."
}
```

La réponse comporte l’identifiant de demande, son montant, son état, ses décisions,
les actions permises et `activity_version`. Reprendre cette dernière version ou
relire l’activité avant l’action suivante. Les demandes financières n’ont pas
un brouillon sauvegardable : leur création les soumet directement à examen.

Les décaissements et virements peuvent être partiels. Une seule demande de chaque
type peut être en examen à la fois. Les demandes approuvées s’additionnent dans
la limite du solde ; ne pas considérer la dernière demande comme le total.

Après validation du virement, `confirmation/` enregistre `transfer_date` et
éventuellement `note`, avec la version attendue. Le montant est repris de
l’autorisation ; il n’est pas saisi à nouveau. Les corrections ont leur route
`confirmation/corrections/` et un `reason`. Le reversement déclaré utilise
`return_date`, `note` et la version attendue sur la route correspondante du virement.

La clôture utilise `POST /activities/{identifier}/closure/`. Elle vérifie les
travaux, les approbations et les rapprochements financiers ; un reversement requis
mais non encore déclaré ne bloque pas la clôture. À zéro dépense, la déclaration
zéro doit être approuvée, sauf lorsque la base financière résulte d’une correction
approuvée à zéro décrite en section 5.3. Aucune écriture SQL directe ne remplace
ces commandes.

## 6. Fichiers, exports et notifications

### 6.1. Pièces d’activité

L’ajout d’une pièce utilise le fichier brut dans le corps de la requête :
`Content-Type: application/pdf`, `image/jpeg` ou `image/png`, et `X-File-Name`.
Ce n’est pas un formulaire multipart. Le nom, l’extension, le type déclaré et
le contenu doivent être cohérents ; la limite est de 30 Mio. Le contrôle porte
aussi sur la structure réelle du fichier, pas seulement son extension.

`X-Document-Purpose: reversement` est réservé au justificatif de reversement
selon les conditions métier ; ne pas l’ajouter à un document ordinaire.
Les fichiers ne sont pas disponibles par URL publique. Le téléchargement
revérifie l’accès ; l’aperçu est proposé aux images JPEG/PNG, pas aux PDF.
Le retrait est motivé et conserve l’historique. Un remplacement est un nouveau
fichier, pas l’écrasement du contenu conservé.

Le partage externe et son retrait sont désactivés : la commande renvoie `403`.
Les métadonnées historiques restent conservées. Aucun compte Partenaire ne peut
se connecter ou utiliser les routes du portail.

### 6.2. Pièce jointe à une demande financière

Les routes `with-attachment/` emploient un format propre à l’application :
**métadonnées JSON UTF-8 immédiatement suivies des octets du fichier**.
Les métadonnées contiennent exactement `name` et `observation`, même si cette
dernière vaut `null`. `X-Request-Metadata-Length` est la taille en octets de ce
JSON, entre 2 et 20 000 ; ce n’est pas le nombre de caractères.

Les autres en-têtes portent la version et la référence de base. Pour un décaissement :
`X-Expected-Version`, `X-Expected-Approved-Revision-Id`, `X-Request-Amount`.
Pour un virement, remplacer la référence de révision par
`X-Expected-Disbursement-Request-Id`. Pour un reversement, aucun montant n’est envoyé.
Les cookies, `Origin` et `X-CSRF-Token` restent nécessaires.

Exemple de construction du corps côté navigateur, pour un décaissement :

```javascript
const metadata = new TextEncoder().encode(
  JSON.stringify({
    name: file.name,
    observation: "Justificatif des dépenses.",
  }),
);
const headers = {
  "Content-Type": file.type,
  "X-CSRF-Token": csrf,
  "X-Request-Metadata-Length": String(metadata.byteLength),
  "X-Expected-Version": String(activity.version),
  "X-Expected-Approved-Revision-Id": activity.approved_revision_id,
  "X-Request-Amount": "80000",
};
const body = new Blob([metadata, file]);
// Envoyer headers et body à la route de décaissement with-attachment/.
```

Ne pas utiliser ce format pour les logos : leur route utilise un formulaire
`multipart/form-data` avec le champ `file`, et `expected_version` dans la requête.
Pour le logo, cette version est `logo_version` de l’organisme. Les formats sont
JPEG ou PNG, avec une limite de 5 Mio et de 40 millions de pixels. Le PUT retourne
`{"has_logo": true, "version": 2}` si la nouvelle version du logo est 2 ; le GET
retourne les octets de l’image, et le DELETE répond 204 sans corps.

### 6.3. Téléchargements et notifications

La Fiche récapitulative est disponible en PDF et Excel lorsque la révision approuvée
requise existe. Les exports annuels utilisent `POST /ptas/{identifier}/exports/`
avec `{"format":"xlsx"}`, `pdf` ou `csv`. Le résultat est un fichier, pas du JSON.
Vérifier le statut avant de traiter la réponse comme un fichier : un refus reste
une réponse d’erreur. Utiliser le nom proposé par `Content-Disposition`.

Les exports sont construits à partir des données autorisées au moment de l’appel.
Ils ne constituent pas une reconstruction automatique à une date passée. Les
montants inconnus ne deviennent pas zéro ; les textes fournis par l’utilisateur
sont neutralisés pour ne pas être interprétés comme des formules de tableur.

Les notifications sont propres au destinataire. `state=unread` sélectionne les
non-lues ; un PATCH avec leur `expected_version` les marque lues. `read_at`
indique la lecture ; `handled_at` indique que la demande métier n’attend plus de
traitement. Ces deux faits sont indépendants.

L’email est distinct de la notification interne. Les résumés des demandes à
examiner utilisent les destinataires désignés et la planification en semaine.
Une correction peut déclencher un email au responsable éligible. L’acceptation
par le prestataire ne prouve pas la réception dans la boîte de messagerie.

## 7. Listes, erreurs et expérience de formulaire

### 7.1. Pagination

Les listes métier utilisent `limit` (60 par défaut, de 1 à 100) et `cursor`.
La réponse contient `object: "list"`, `count`, `data`, `next` et `previous`.
`count` représente le total correspondant à la sélection, pas uniquement la page.
Les liens de pagination sont à reprendre tels quels dans le même contexte de
filtre. Le curseur est opaque ; ne pas le fabriquer ni le réutiliser après avoir
changé la sélection ou la taille de page.

Exception actuelle : les listes d’administration des comptes et invitations
utilisent `page` et `size`, avec une taille par défaut de 20 et un maximum de 50.
Leur réponse contient `items`, `total`, `page` et `size`. Ne pas imposer le format
des listes métier à ces deux routes.

Chaque route n’accepte que ses filtres documentés dans le contrat. Par exemple,
les activités d’un PTA utilisent `q`, `state`, `review`, `agent`, `from` et `to`.
Un paramètre disponible dans une liste ne doit pas être supposé disponible partout.

### 7.2. Erreurs

Le format usuel des refus applicatifs est :

```json
{
  "code": "input_invalid",
  "message": "Vérification refusée. Vérifiez votre demande et réessayez.",
  "fields": [
    {
      "path": ["name"],
      "code": "missing",
      "message": "Ce champ est obligatoire."
    }
  ]
}
```

`fields` est facultatif. `path` peut comporter des indices, par exemple
`["tasks", 0, "name"]`. Les erreurs de paramètres peuvent conserver le préfixe
`query` ou `header`. Ne pas parser le texte français pour décider du comportement :
utiliser `code` et le statut, puis présenter le message fourni à l’utilisateur.
Les réponses des sondes et les erreurs de routage ne suivent pas nécessairement
cette enveloppe.

| Statut | Interprétation et action                                                                                        |
| ------ | --------------------------------------------------------------------------------------------------------------- |
| 400    | Requête refusée ; examiner le code et la forme attendue.                                                        |
| 401    | Session absente ou expirée ; rétablir la connexion.                                                             |
| 403    | Origine, CSRF, rôle ou action non autorisés ; ne pas tenter de contourner le refus.                             |
| 404    | Ressource introuvable ou non accessible selon la route.                                                         |
| 409    | Version, état métier ou intégrité non compatibles avec l’action. Lire le code avant de proposer une correction. |
| 422    | Données ou paramètres invalides ; présenter toutes les erreurs disponibles.                                     |
| 429    | Limite de tentatives ou d’appels atteinte ; ne pas lancer une boucle de répétition.                             |
| 503    | Service ou base indisponible ; préserver la saisie, vérifier l’état du service.                                 |

`activity_stale` invite à relire la version de l’activité. `transfer_pending`
explique qu’un transfert bloque actuellement la modification. `cursor_invalid`
invite à repartir de la première page. `eligibility_unverified` peut signaler
qu’une vérification du schéma ou de son historique ne permet pas d’autoriser
l’action ; ce n’est pas une erreur de saisie à résoudre en modifiant un champ.

Dans les formulaires, valider à la soumission uniquement. En cas d’échec,
afficher un résumé au-dessus et les erreurs sous les champs concernés, en rouge,
sans liens de navigation imposés. Conserver les erreurs jusqu’à la soumission
suivante, puis refaire la validation. Ne pas appeler l’API si la validation locale
échoue. Conserver la saisie après un refus serveur et afficher les détails utiles
qu’il fournit. Les succès utilisent un toast ; les erreurs restent dans le formulaire.
Les erreurs d’authentification restent volontairement génériques.

## 8. Catalogue des points d’accès

Le catalogue ci-dessous couvre les routes internes de ce guide, sans le portail
externe ni les opérations de partage documentaire. Les chemins sont exacts ;
les noms de modèles sont des références techniques au contrat joint. Les sondes
ne requièrent pas de session. Les autres autorisations se lisent avec les sections
3 à 5 et les conditions de la ressource ; une méthode HTTP seule ne donne pas un droit.

Les colonnes d’entrée indiquent le corps, pas les en-têtes communs de sécurité.
Les paramètres et leurs contraintes détaillées restent dans `paths`. Pour un
modèle imbriqué, suivre ses `$ref` jusqu’aux propriétés de chaque sous-objet.

### Disponibilité

| Méthode et chemin       | Corps de requête | Succès déclaré  | Paramètres de requête |
| ----------------------- | ---------------- | --------------- | --------------------- |
| `GET /api/health/live`  | Aucun            | 200 : `Healthy` | -                     |
| `GET /api/health/ready` | Aucun            | 200 : `Healthy` | -                     |

### Connexion et profil

| Méthode et chemin                           | Corps de requête     | Succès déclaré                               | Paramètres de requête |
| ------------------------------------------- | -------------------- | -------------------------------------------- | --------------------- |
| `GET /api/v1/auth/session`                  | Aucun                | 200 : `Anonymous` ou `Pending` ou `Verified` | -                     |
| `POST /api/v1/auth/invitations/inspect`     | `InvitationInput`    | 200 : `Invited`                              | -                     |
| `POST /api/v1/auth/invitations/accept`      | `Acceptance`         | 200 : `PasswordSet`                          | -                     |
| `POST /api/v1/auth/password-reset/requests` | `RecoveryRequest`    | 202 : `RecoveryRequested`                    | -                     |
| `POST /api/v1/auth/password-reset/inspect`  | `RecoveryProof`      | 200 : `Invited`                              | -                     |
| `POST /api/v1/auth/password-reset/complete` | `RecoveryCompletion` | 200 : `PasswordReset`                        | -                     |
| `POST /api/v1/auth/login`                   | `Login`              | 202 : `ChallengeSent`                        | -                     |
| `POST /api/v1/auth/otp/verify`              | `Code`               | 200 : `Verified`                             | -                     |
| `POST /api/v1/auth/otp/resend`              | `Input`              | 202 : `ChallengeSent`                        | -                     |
| `POST /api/v1/auth/logout`                  | `Input`              | 204 : sans corps                             | -                     |
| `GET /api/v1/auth/profile/`                 | Aucun                | 200 : `ProfileRead`                          | -                     |
| `PATCH /api/v1/auth/profile/`               | `ProfileUpdate`      | 200 : `ProfileRead`                          | -                     |

### Administration des comptes

| Méthode et chemin                                     | Corps de requête | Succès déclaré         | Paramètres de requête                         |
| ----------------------------------------------------- | ---------------- | ---------------------- | --------------------------------------------- |
| `GET /api/v1/access/users`                            | Aucun            | 200 : `Users`          | `page`, `size`, `q`, `email`, `role`, `state` |
| `GET /api/v1/access/invitations`                      | Aucun            | 200 : `Invitations`    | `page`, `size`, `email`, `state`              |
| `POST /api/v1/access/invitations`                     | `Invite`         | 201 : `InvitationItem` | -                                             |
| `POST /api/v1/access/invitations/{identifier}/resend` | `Version`        | 200 : `InvitationItem` | -                                             |
| `POST /api/v1/access/invitations/{identifier}/revoke` | `Version`        | 200 : `InvitationItem` | -                                             |
| `PATCH /api/v1/access/users/{identifier}`             | `Deactivation`   | 200 : `UserItem`       | -                                             |

### Catalogues et PTA

| Méthode et chemin                                            | Corps de requête                          | Succès déclaré                                                                                                        | Paramètres de requête                                            |
| ------------------------------------------------------------ | ----------------------------------------- | --------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| `POST /api/v1/projects/{identifier}/ptas/{year}/activities/` | `ActivityCreate` ou `ActivityBriefCreate` | 201 : `app__serializers__activity_detail__ActivityOutput` ; 200 : `app__serializers__activity_detail__ActivityOutput` | -                                                                |
| `GET /api/v1/assignment-agents/`                             | Aucun                                     | 200 : `AssignmentAgentList`                                                                                           | `q`, `role`, `limit`, `cursor`                                   |
| `POST /api/v1/ptas/{identifier}/exports/`                    | `AnnualPTAExport`                         | 200 : `text/csv`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, `application/pdf`              | -                                                                |
| `GET /api/v1/partners/`                                      | Aucun                                     | 200 : `PartnerList`                                                                                                   | `limit`, `cursor`                                                |
| `POST /api/v1/partners/`                                     | `PartnerWrite`                            | 201 : `PartnerRead`                                                                                                   | -                                                                |
| `PUT /api/v1/partners/{identifier}/`                         | `PartnerUpdate`                           | 200 : `PartnerRead`                                                                                                   | -                                                                |
| `PUT /api/v1/partners/{identifier}/logo/`                    | `multipart/form-data`                     | 200 : `has_logo`, `version` (JSON)                                                                                    | `expected_version`                                               |
| `DELETE /api/v1/partners/{identifier}/logo/`                 | Aucun                                     | 204 : sans corps                                                                                                      | `expected_version`                                               |
| `GET /api/v1/partners/{identifier}/logo/`                    | Aucun                                     | 200 : image JPEG ou PNG                                                                                               | -                                                                |
| `GET /api/v1/ptas/`                                          | Aucun                                     | 200 : `PTAList`                                                                                                       | `limit`, `cursor`                                                |
| `GET /api/v1/projects/{identifier}/ptas/`                    | Aucun                                     | 200 : `PTAList`                                                                                                       | `limit`, `cursor`                                                |
| `POST /api/v1/projects/{identifier}/ptas/`                   | `PTACreate`                               | 201 : `PTARead`                                                                                                       | -                                                                |
| `PUT /api/v1/ptas/{identifier}/`                             | `PTAUpdate`                               | 200 : `PTARead`                                                                                                       | -                                                                |
| `GET /api/v1/projects/{identifier}/ptas/{year}/`             | Aucun                                     | 200 : `PTAContextRead`                                                                                                | `as_of`                                                          |
| `GET /api/v1/ptas/{identifier}/metrics/`                     | Aucun                                     | 200 : `AnnualMetricsOutput`                                                                                           | -                                                                |
| `GET /api/v1/ptas/{identifier}/dashboard/`                   | Aucun                                     | 200 : `DashboardOutput`                                                                                               | -                                                                |
| `GET /api/v1/ptas/{identifier}/activity-agents/`             | Aucun                                     | 200 : `PTAActivityAgentList`                                                                                          | `q`, `selected`, `limit`, `cursor`                               |
| `GET /api/v1/ptas/{identifier}/activities/`                  | Aucun                                     | 200 : `PTAActivityList`                                                                                               | `q`, `state`, `review`, `agent`, `from`, `to`, `limit`, `cursor` |
| `GET /api/v1/ptas/{identifier}/execution/`                   | Aucun                                     | 200 : `PTAExecutionList`                                                                                              | `q`, `state`, `agent`, `from`, `to`, `limit`, `cursor`           |
| `GET /api/v1/ptas/{identifier}/execution/agents/`            | Aucun                                     | 200 : `PTAExecutionAgentList`                                                                                         | `q`, `selected`, `limit`, `cursor`                               |
| `GET /api/v1/projects/`                                      | Aucun                                     | 200 : `ProjectList`                                                                                                   | `state`, `limit`, `cursor`                                       |
| `POST /api/v1/projects/`                                     | `ProjectCreate`                           | 201 : `ProjectRead`                                                                                                   | -                                                                |
| `GET /api/v1/projects/reviewer-options/`                     | Aucun                                     | 200 : `ReviewerOptions`                                                                                               | -                                                                |
| `PUT /api/v1/projects/{identifier}/reviewer-settings/`       | `ReviewerSettings`                        | 200 : objet                                                                                                           | -                                                                |
| `GET /api/v1/projects/{identifier}/`                         | Aucun                                     | 200 : `ProjectRead`                                                                                                   | -                                                                |
| `PUT /api/v1/projects/{identifier}/`                         | `ProjectEdit` ou `ProjectClose`           | 200 : `ProjectRead`                                                                                                   | -                                                                |
| `GET /api/v1/task-categories/`                               | Aucun                                     | 200 : `TaskCategoryList`                                                                                              | `limit`, `cursor`                                                |
| `POST /api/v1/task-categories/`                              | `TaskCategoryWrite`                       | 201 : `TaskCategoryRead`                                                                                              | -                                                                |

### Activités

| Méthode et chemin                                                                                | Corps de requête                               | Succès déclaré                                                            | Paramètres de requête |
| ------------------------------------------------------------------------------------------------ | ---------------------------------------------- | ------------------------------------------------------------------------- | --------------------- |
| `GET /api/v1/activities/{identifier}/`                                                           | Aucun                                          | 200 : `ActivityDetailOutput`                                              | -                     |
| `PATCH /api/v1/activities/{identifier}/`                                                         | `ActivityEdit`                                 | 200 : `app__serializers__activity_detail__ActivityOutput`                 | -                     |
| `GET /api/v1/activities/{activity_id}/documents/`                                                | Aucun                                          | 200 : `ActivityDocumentList`                                              | `limit`, `cursor`     |
| `POST /api/v1/activities/{activity_id}/documents/`                                               | `application/pdf` ; `image/jpeg` ; `image/png` | 201 : `ActivityDocumentRead`                                              | -                     |
| `GET /api/v1/activities/{activity_id}/documents/{document_id}/`                                  | Aucun                                          | 200 : `ActivityDocumentRead`                                              | -                     |
| `POST /api/v1/activities/{activity_id}/documents/{document_id}/withdrawal/`                      | `ActivityDocumentWithdrawal`                   | 201 : `ActivityDocumentRead`                                              | -                     |
| `GET /api/v1/activities/{activity_id}/documents/{document_id}/download/`                         | Aucun                                          | 200 : `application/octet-stream`                                          | -                     |
| `GET /api/v1/activities/{activity_id}/documents/{document_id}/preview/`                          | Aucun                                          | 200 : `image/jpeg`, `image/png`                                           | -                     |
| `GET /api/v1/activities/{identifier}/disbursement-requests/`                                     | Aucun                                          | 200 : `DisbursementList`                                                  | `limit`, `cursor`     |
| `POST /api/v1/activities/{identifier}/disbursement-requests/`                                    | `DisbursementSubmit`                           | 201 : `DisbursementMutationRead`                                          | -                     |
| `POST /api/v1/activities/{identifier}/disbursement-requests/with-attachment/`                    | `application/pdf` ; `image/jpeg` ; `image/png` | 201 : `DisbursementMutationRead`                                          | -                     |
| `GET /api/v1/activities/{identifier}/disbursement-requests/{request_id}/`                        | Aucun                                          | 200 : `DisbursementMutationRead`                                          | -                     |
| `GET /api/v1/activities/{identifier}/disbursement-requests/{request_id}/attachment/`             | Aucun                                          | 200 : sans modèle                                                         | -                     |
| `POST /api/v1/activities/{identifier}/disbursement-requests/{request_id}/decisions/`             | `DisbursementDecision`                         | 201 : `DisbursementMutationRead`                                          | -                     |
| `POST /api/v1/activities/{identifier}/disbursement-requests/{request_id}/cancellation/`          | `DisbursementCancellation`                     | 201 : `DisbursementMutationRead`                                          | -                     |
| `GET /api/v1/activities/{identifier}/execution/`                                                 | Aucun                                          | 200 : `ExecutionDetailOutput`                                             | -                     |
| `GET /api/v1/activities/{identifier}/execution/history/`                                         | Aucun                                          | 200 : `ExecutionHistoryList`                                              | `limit`, `cursor`     |
| `POST /api/v1/activities/{identifier}/closure/`                                                  | `ClosureInput`                                 | 200 : `ExecutionDetailOutput`                                             | -                     |
| `PATCH /api/v1/activities/{identifier}/tasks/{task_id}/execution/`                               | `ExecutionMutation`                            | 200 : `ExecutionDetailOutput`                                             | -                     |
| `PATCH /api/v1/activities/{identifier}/tasks/{task_id}/subtasks/{subtask_id}/execution/`         | `ExecutionMutation`                            | 200 : `ExecutionDetailOutput`                                             | -                     |
| `GET /api/v1/activities/{identifier}/fiche.pdf`                                                  | Aucun                                          | 200 : `application/pdf`                                                   | -                     |
| `GET /api/v1/activities/{identifier}/fiche.xlsx`                                                 | Aucun                                          | 200 : `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` | -                     |
| `GET /api/v1/activities/{identifier}/funding-requests/`                                          | Aucun                                          | 200 : `FundingList`                                                       | `limit`, `cursor`     |
| `POST /api/v1/activities/{identifier}/funding-requests/`                                         | `FundingSubmit`                                | 201 : `FundingMutationRead`                                               | -                     |
| `GET /api/v1/activities/{identifier}/funding-requests/{request_id}/`                             | Aucun                                          | 200 : `FundingMutationRead`                                               | -                     |
| `POST /api/v1/activities/{identifier}/funding-requests/{request_id}/decisions/`                  | `FundingDecisionInput`                         | 201 : `FundingMutationRead`                                               | -                     |
| `POST /api/v1/activities/{identifier}/funding-requests/{request_id}/cancellation/`               | `FundingCancellation`                          | 201 : `FundingMutationRead`                                               | -                     |
| `GET /api/v1/activities/{identifier}/reversement-requests/`                                      | Aucun                                          | 200 : `List`                                                              | `limit`, `cursor`     |
| `POST /api/v1/activities/{identifier}/reversement-requests/`                                     | `Submit`                                       | 201 : `MutationRead`                                                      | -                     |
| `POST /api/v1/activities/{identifier}/reversement-requests/with-attachment/`                     | `application/pdf` ; `image/jpeg` ; `image/png` | 201 : `MutationRead`                                                      | -                     |
| `GET /api/v1/activities/{identifier}/reversement-requests/{request_id}/`                         | Aucun                                          | 200 : `MutationRead`                                                      | -                     |
| `GET /api/v1/activities/{identifier}/reversement-requests/{request_id}/attachment/`              | Aucun                                          | 200 : sans modèle                                                         | -                     |
| `POST /api/v1/activities/{identifier}/reversement-requests/{request_id}/decisions/`              | `Decision`                                     | 201 : `MutationRead`                                                      | -                     |
| `POST /api/v1/activities/{identifier}/reversement-requests/{request_id}/cancellation/`           | `Cancellation`                                 | 201 : `MutationRead`                                                      | -                     |
| `GET /api/v1/activities/{identifier}/virement-requests/`                                         | Aucun                                          | 200 : `VirementList`                                                      | `limit`, `cursor`     |
| `POST /api/v1/activities/{identifier}/virement-requests/`                                        | `VirementSubmit`                               | 201 : `VirementMutationRead`                                              | -                     |
| `POST /api/v1/activities/{identifier}/virement-requests/with-attachment/`                        | `application/pdf` ; `image/jpeg` ; `image/png` | 201 : `VirementMutationRead`                                              | -                     |
| `GET /api/v1/activities/{identifier}/virement-requests/{request_id}/`                            | Aucun                                          | 200 : `VirementMutationRead`                                              | -                     |
| `GET /api/v1/activities/{identifier}/virement-requests/{request_id}/attachment/`                 | Aucun                                          | 200 : sans modèle                                                         | -                     |
| `POST /api/v1/activities/{identifier}/virement-requests/{request_id}/decisions/`                 | `VirementDecision`                             | 201 : `VirementMutationRead`                                              | -                     |
| `POST /api/v1/activities/{identifier}/virement-requests/{request_id}/cancellation/`              | `VirementCancellation`                         | 201 : `VirementMutationRead`                                              | -                     |
| `GET /api/v1/activities/{identifier}/history/`                                                   | Aucun                                          | 200 : `ActivityAuditList`                                                 | `limit`, `cursor`     |
| `GET /api/v1/activities/{identifier}/revisions/`                                                 | Aucun                                          | 200 : `ListOutput_HistoryOutput_`                                         | `limit`, `cursor`     |
| `GET /api/v1/activities/{identifier}/revisions/{revision_id}/`                                   | Aucun                                          | 200 : `RevisionOutput`                                                    | -                     |
| `PUT /api/v1/activities/{identifier}/assignments/`                                               | `AssignmentReplace`                            | 200 : `app__serializers__activity_detail__ActivityOutput`                 | -                     |
| `POST /api/v1/activities/{identifier}/amendments/`                                               | `AmendmentInput`                               | 201 : `app__serializers__activity_detail__ActivityOutput`                 | -                     |
| `GET /api/v1/activities/{identifier}/amendments/{amendment_id}/`                                 | Aucun                                          | 200 : `AmendmentDetailOutput`                                             | -                     |
| `POST /api/v1/activities/{identifier}/amendments/{amendment_id}/cancellation/`                   | `AmendmentInput`                               | 200 : `app__serializers__activity_detail__ActivityOutput`                 | -                     |
| `POST /api/v1/activities/{identifier}/withdrawals/`                                              | `WithdrawalInput`                              | 201 : `RevisionOutput`                                                    | -                     |
| `POST /api/v1/activities/{identifier}/withdrawals/{withdrawal_id}/cancellation/`                 | `WithdrawalCancellationInput`                  | 200 : `app__serializers__activity_detail__ActivityOutput`                 | -                     |
| `POST /api/v1/activities/{identifier}/transfers/`                                                | `TransferInput`                                | 201 : `RevisionOutput`                                                    | -                     |
| `POST /api/v1/activities/{identifier}/transfers/{transfer_id}/cancellation/`                     | `TransferCancellationInput`                    | 200 : `app__serializers__activity_detail__ActivityOutput`                 | -                     |
| `POST /api/v1/activities/{identifier}/revisions/{revision_id}/decisions/`                        | `DecisionInput`                                | 201 : `DecisionOutput`                                                    | -                     |
| `POST /api/v1/activities/{identifier}/virement-requests/{request_id}/confirmation/`              | `VirementConfirmationDeclaration`              | 201 : `VirementConfirmationMutationRead`                                  | -                     |
| `POST /api/v1/activities/{identifier}/virement-requests/{request_id}/confirmation/corrections/`  | `VirementConfirmationCorrection`               | 201 : `VirementConfirmationMutationRead`                                  | -                     |
| `GET /api/v1/activities/{identifier}/virement-requests/{request_id}/confirmation/history/`       | Aucun                                          | 200 : `VirementConfirmationList`                                          | `limit`, `cursor`     |
| `POST /api/v1/activities/{identifier}/virement-requests/{request_id}/reversement/`               | `ReversementDeclaration`                       | 201 : `ReversementMutationRead`                                           | -                     |
| `POST /api/v1/activities/{identifier}/virement-requests/{request_id}/reversement/corrections/`   | `ReversementCorrection`                        | 201 : `ReversementMutationRead`                                           | -                     |
| `GET /api/v1/activities/{identifier}/virement-requests/{request_id}/reversement/history/`        | Aucun                                          | 200 : `ReversementList`                                                   | `limit`, `cursor`     |
| `GET /api/v1/activities/{identifier}/zero-spending-declarations/`                                | Aucun                                          | 200 : `ZeroSpendingList`                                                  | `limit`, `cursor`     |
| `POST /api/v1/activities/{identifier}/zero-spending-declarations/`                               | `ZeroSpendingSubmit`                           | 201 : `ZeroSpendingMutationRead`                                          | -                     |
| `GET /api/v1/activities/{identifier}/zero-spending-declarations/{declaration_id}/`               | Aucun                                          | 200 : `ZeroSpendingDeclarationRead`                                       | -                     |
| `POST /api/v1/activities/{identifier}/zero-spending-declarations/{declaration_id}/decisions/`    | `ZeroSpendingDecision`                         | 201 : `ZeroSpendingMutationRead`                                          | -                     |
| `POST /api/v1/activities/{identifier}/zero-spending-declarations/{declaration_id}/cancellation/` | `ZeroSpendingCancellation`                     | 201 : `ZeroSpendingMutationRead`                                          | -                     |
| `POST /api/v1/activities/{identifier}/submissions/`                                              | `SubmissionInput`                              | 201 : `RevisionOutput`                                                    | -                     |

### Historique et audit

| Méthode et chemin                                            | Corps de requête   | Succès déclaré              | Paramètres de requête                                                                                   |
| ------------------------------------------------------------ | ------------------ | --------------------------- | ------------------------------------------------------------------------------------------------------- |
| `POST /api/v1/reports/audit/exports/`                        | `AuditExportInput` | 200 : `text/csv`            | `q`, `action`, `actor`, `activity`, `project`, `record_type`, `date_from`, `date_to`                    |
| `GET /api/v1/audit-events/filter-options/`                   | Aucun              | 200 : `FilterOptions`       | `kind`, `q`, `selected`, `limit`, `cursor`                                                              |
| `GET /api/v1/audit-events/`                                  | Aucun              | 200 : `AuditList`           | `limit`, `cursor`, `q`, `action`, `actor`, `activity`, `project`, `record_type`, `date_from`, `date_to` |
| `GET /api/v1/audit-groups/`                                  | Aucun              | 200 : `AuditGroupList`      | `record_type`, `limit`, `cursor`, `q`, `action`, `actor`, `activity`, `project`, `date_from`, `date_to` |
| `GET /api/v1/audit-groups/{record_type}/{record_id}/events/` | Aucun              | 200 : `AuditGroupEventList` | `limit`, `cursor`                                                                                       |
| `GET /api/v1/audit-groups/filter-options/`                   | Aucun              | 200 : `FilterOptions`       | `kind`, `record_type`, `limit`, `cursor`                                                                |

### Notifications

| Méthode et chemin                           | Corps de requête        | Succès déclaré           | Paramètres de requête      |
| ------------------------------------------- | ----------------------- | ------------------------ | -------------------------- |
| `GET /api/v1/notifications/`                | Aucun                   | 200 : `NotificationList` | `limit`, `cursor`, `state` |
| `PATCH /api/v1/notifications/{identifier}/` | `NotificationReadInput` | 200 : `NotificationRead` | -                          |

Pour les pièces jointes financières, la réponse réussie des routes `attachment/`
est le fichier et son type réel, même lorsque le contrat généré ne précise pas
un schéma de réponse binaire. Les en-têtes communs de mutation décrits plus haut
restent requis, y compris lorsqu’une route ne les énumère pas dans OpenAPI.

## 9. Prendre en main le développement

### 9.1. Préparer l’environnement

Le backend utilise Python 3.12 ou 3.13, FastAPI, SQLAlchemy 2 et PostgreSQL.
Le frontend utilise JavaScript/JSX avec React et Vite. Node doit être en version
22.12 ou ultérieure dans la série 22, ou dans la série 24. Les dépendances exactes
sont fixées par les fichiers de verrouillage livrés avec le projet.

L’installation locale est portée par le README livré avec le code. Le parcours
est le suivant : préparer un fichier d’environnement privé à partir du modèle,
configurer la base et le service d’email, installer les dépendances, appliquer
les migrations, initialiser le contexte MJL si la base est neuve, puis inviter
le premier administrateur. Il n’existe pas de compte par défaut.

Depuis la racine du dépôt, les installations sont :

```bash
npm --prefix frontend ci
(cd backend && uv sync --frozen --python 3.13)
```

`./scripts/dev.sh` lance les deux applications locales et applique les migrations
sur la base configurée avant démarrage. Il faut donc connaître la destination de
`DATABASE_URL` avant de le lancer. Les tests d’intégration utilisent une autre base,
jetable et isolée. Une base de développement partagée ne doit jamais servir de
cible de nettoyage ou de test de migration destructif.

Les variables ci-dessous concernent le développement et staging uniquement.
Pour la VM, tous les paramètres applicatifs et secrets doivent venir de Vault ;
leur récupération reste à intégrer.

| Paramètre                                        | Rôle                                                                                           |
| ------------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| `DATABASE_URL`                                   | Connexion PostgreSQL au format `postgresql+psycopg://…` ; secret privé.                        |
| `MJL_AUTH_MODE`                                  | Sélectionne la politique de connexion autorisée dans l’environnement.                          |
| `MJL_ENVIRONMENT`                                | Identifie l’environnement attendu par cette politique.                                         |
| `APP_BASE_URL`                                   | Origine utilisée pour les contrôles HTTP et les liens.                                         |
| `MJL_AUTH_KEY`                                   | Clé secrète de l’authentification ; une rotation non préparée invalide des preuves existantes. |
| `RESEND_API_KEY`, `EMAIL_FROM`, `EMAIL_REPLY_TO` | Accès au prestataire d’email, expéditeur et réponse facultative.                               |
| `MJL_FRONTEND_DIRECTORY`                         | Répertoire du frontend compilé quand FastAPI le sert.                                          |
| `MJL_SECURITY_LOG_MAX_PER_MINUTE`                | Plafond par processus des événements de sécurité ; ne définit pas leur conservation.           |

Ces paramètres ne suffisent pas à autoriser la production. Le déploiement VM
comprend Nginx avec terminaison HTTPS, le service applicatif et PostgreSQL.
Les certificats, sauvegardes, accès d’exploitation et choix d’hébergement sont
à configurer et vérifier dans l’environnement cible. Ne pas recopier une politique
de démonstration comme une politique de production.

### 9.2. Retrouver la responsabilité d’un traitement

Les chemins ci-dessous sont des repères pour l’équipe disposant du code. Les
responsabilités restent compréhensibles sans ouvrir ces fichiers.

| Emplacement                                                          | Responsabilité et point d’attention                                                                       |
| -------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| `backend/AppMain/asgi.py`                                            | Composition FastAPI, middleware, format commun des erreurs, en-têtes de sécurité.                         |
| `backend/app/webapi/`                                                | Routes HTTP, validation de forme et conversion des réponses. Commencer ici à partir d’une URL.            |
| `backend/app/serializers/`                                           | Contrats d’entrée/sortie. Une propriété stockée n’est pas nécessairement exposée.                         |
| `backend/app/controllers/`                                           | Commandes, contrôle de l’acteur et transactions ; suivre les imports de la route.                         |
| `backend/app/query/`                                                 | Lectures autorisées, filtres, pagination et projections.                                                  |
| `backend/app/planning/core/`                                         | Modèle de programmation, règles partagées, révisions, contraintes d’intégrité.                            |
| `backend/app/planning/operations/`                                   | Réalisation, pièces justificatives et Fiche.                                                              |
| `backend/app/planning/finance/`                                      | Demandes financières, corrections et rapprochements.                                                      |
| `backend/app/planning/notifications/`                                | Notifications internes et préparation des emails.                                                         |
| `backend/app/auth/`                                                  | Modèles et politique d’authentification, sécurité des sessions et des journaux.                           |
| `backend/app/tasks/`                                                 | Commandes d’exploitation : initialisation, invitations initiales, relances, résumés.                      |
| `backend/migrations/versions/`                                       | Évolution ordonnée du schéma, contraintes et protections PostgreSQL.                                      |
| `frontend/src/helpers/RestClient/` et `frontend/src/hooks/useAPI.js` | Appels API et traitement partagé des réponses.                                                            |
| `frontend/src/pages/`                                                | Écrans et formulaires métier ; les sections d’activité distinguent programmation, réalisation et finance. |
| `frontend/src/locales/fr/`                                           | Libellés français affichés aux utilisateurs.                                                              |

Pour modifier une demande de décaissement, par exemple, partir de la route
`activity_disbursements`, examiner son contrat, son contrôleur et les règles
financières appelées, puis la section de formulaire correspondante et ses tests.
Ne pas supposer qu’un fichier de route contient toutes les règles de décision.

### 9.3. Transactions, historique et effets externes

Une transaction regroupe la modification et sa preuve d’audit. Si une vérification
échoue, l’ensemble est annulé. Les contrôleurs possèdent cette frontière ; un
assistant de persistance ne doit pas valider la transaction de son côté.
Les mutations utilisent aussi des verrous pour sérialiser les décisions sensibles.
Les lectures autorisées ne dispensent pas d’une nouvelle vérification dans la
transaction de modification.

Les révisions soumises, décisions et événements historiques sont des preuves.
Une correction change l’état courant par le parcours prévu et conserve l’ancienne
valeur. Des contraintes et déclencheurs PostgreSQL complètent les contrôles Python.
Une évolution de règle doit examiner les deux niveaux, les projections et les
exports qui consomment cette règle.

Les emails sont tentés après l’enregistrement métier. Un échec de livraison ne
doit pas effacer une décision déjà enregistrée. Une tentative incertaine n’est
pas automatiquement répétée. Les horodatages de prise en charge des notifications
ne prouvent pas leur réception. Pour les résumés, un seul ordonnanceur doit agir
sur une même base ; deux environnements partageant la base ne doivent pas chacun
programmer les mêmes envois.

### 9.4. Générer le contrat OpenAPI

`/openapi.json` expose le contrat généré. Les interfaces interactives `/docs` et
`/redoc` sont désactivées dans cette version. Pour une remise documentaire,
générer le contrat depuis le code de la version remise ; ne pas le corriger à la
main ni maintenir un second contrat indépendant des routes.

Commande depuis la racine, avec l’environnement Python déjà installé :

```bash
MJL_AUTH_MODE=off PYTHONPATH=backend backend/.venv/bin/python - <<'PY'
import json
from pathlib import Path
from AppMain.asgi import create_app

app = create_app('postgresql+psycopg://unused:unused@127.0.0.1:1/unused')
Path('docs/api/openapi.json').write_text(
    json.dumps(app.openapi(), ensure_ascii=False, indent=2) + '\n',
    encoding='utf-8',
)
PY
```

L’adresse factice n’est pas utilisée pour ouvrir une connexion : cette commande
construit l’application et son contrat sans exécuter son démarrage. `MJL_AUTH_MODE=off`
est limité à cette génération hors service ; ne pas l’appliquer à un serveur
utilisé par des utilisateurs. Les valeurs `unused` ne sont pas des identifiants
d’exploitation.

Le contrat contient la forme déclarée par les routes. Ce guide complète les
conditions d’autorisation, les contrôles métier, les formats de fichier et les
erreurs possibles dans les traitements. Les commentaires ou titres techniques
générés peuvent rester en anglais ; la documentation explicative est en français.

### 9.5. Préparer une modification

1. Identifier le résultat attendu et la règle concernée.
2. Lire le contrat, la route, le traitement, ses consommateurs et les protections SQL.
3. Modifier ensemble les entrées/sorties nécessaires et leurs consommateurs UI.
4. Vérifier les parcours concernés avec des données minimales jetables.
5. Régénérer le contrat si l’interface change, puis actualiser le guide.
6. Faire relire les différences par une personne qui n’a pas réalisé le changement.

Les commentaires de code doivent expliquer une raison peu évidente : pourquoi
le verrou précède une lecture, pourquoi une autorisation historique reste valable
après transfert, ou pourquoi un email n’est pas retenté. Éviter les commentaires
qui répètent simplement l’instruction suivante. Une règle obsolète dans un
commentaire doit être corrigée avec sa source de vérité, sans modifier le contrat
par accident.

Pour une évolution SQL, créer une migration Alembic et conserver les identifiants
des migrations déjà publiées. Vérifier l’installation neuve et la mise à niveau
depuis le prédécesseur sur PostgreSQL jetable. Les migrations sont exécutées
explicitement par l’opérateur ; le démarrage normal du serveur ne répare pas
le schéma. Ne jamais contourner une garde d’intégrité pour faire passer un essai.

## 10. Diagnostic et vérification

### 10.1. Résoudre un incident

| Symptôme                               | Vérifications utiles                                                                                                                                                                                      |
| -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Tous les appels métier échouent en 409 | Lire `code`. Avec `eligibility_unverified`, comparer version applicative, tête Alembic et protections attendues ; vérifier la base réellement ciblée. Ne pas traiter cela comme un conflit de formulaire. |
| Connexion refusée en 403               | Vérifier l’origine, `Host`, le cookie utilisé, HTTPS et le jeton CSRF courant après OTP.                                                                                                                  |
| Formulaire refusé en 422               | Examiner `fields`, les champs inconnus, les montants sous forme de chaînes et les dates ; conserver la saisie.                                                                                            |
| Décision refusée après lecture         | Relire la version de l’activité, l’état de la demande et l’identité du prévalidateur ; quelqu’un peut avoir agi entre-temps.                                                                              |
| Pièce refusée                          | Vérifier format réel, taille, nom, type et, pour les demandes financières, taille UTF-8 des métadonnées.                                                                                                  |
| Email absent                           | Distinguer création de la notification, destinataire éligible, prise en charge, réponse du prestataire et réception. Vérifier la planification des résumés et éviter une relance aveugle.                 |
| Export inaccessible                    | Vérifier le rôle, la révision approuvée, l’état du dossier et le statut HTTP avant de lire le corps comme un fichier.                                                                                     |
| Service indisponible                   | Contrôler `/api/health/live`, puis `/api/health/ready`, puis les journaux protégés.                                                                                                                       |

La sonde `live` confirme que le processus répond. `ready` exécute `SELECT 1` :
elle vérifie l’accès à la base, pas la conformité complète du schéma, les emails
ou l’aptitude métier à traiter un dossier.

Collecter l’heure, la méthode, le chemin sans secrets, le statut, le code d’erreur,
la version applicative et les identifiants métier nécessaires. Les journaux de
sécurité sont distincts de l’historique métier et leur accès est réservé aux
personnes autorisées. Ne pas joindre de cookies, codes OTP, clés ou corps de
requêtes contenant des données personnelles à un ticket général.

### 10.2. Choisir les contrôles

| Changement                   | Contrôles à privilégier                                                                                                                        |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Texte documentaire           | Différences, liens, exemples, conformité aux routes et schémas ; pas de suite applicative sans changement de comportement.                     |
| Contrat API                  | Validation des entrées/sorties et d’OpenAPI, cas autorisé/refusé, consommateur frontend.                                                       |
| Règle métier                 | Parcours nominal, refus pertinent et étape suivante ; vérifier les interactions, par exemple transfert puis traitement financier puis clôture. |
| Transaction ou intégrité SQL | PostgreSQL jetable, annulation atomique, contraintes et conflits concurrents pertinents.                                                       |
| Formulaire                   | Validation uniquement à la soumission, erreurs sous les champs, conservation de la saisie, absence d’appel API en cas de faute locale.         |
| Migration                    | Base neuve et mise à niveau depuis le prédécesseur, protections et historique préservés.                                                       |

Les commandes disponibles comprennent `uv run pytest tests/webapi` depuis
`backend`, `uv run ruff check .`, `uv run mypy`, ainsi que
`npm --prefix frontend run test:unit`, `npm --prefix frontend run lint` et
`npm --prefix frontend run test:e2e`. Sélectionner les fichiers utiles au changement
et préparer les services de test requis ; une commande indiquée n’est pas une
preuve qu’elle a été exécutée.

Un résultat de tests est lié à une version précise du code et à son environnement.
Il ne vaut pas recette utilisateur, contrôle de production ou rapport de test de
sécurité. Le cahier de tests existant sera rapproché de ces vérifications lorsqu’il
sera transmis ; aucun contenu n’en est supposé ici.
