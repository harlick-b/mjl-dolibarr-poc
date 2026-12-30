# Configuration et reprise du SSO Keycloak

Décision ultérieure du 30 décembre 2026 : dans les déploiements VM, le SSO
ministère est l’unique méthode de connexion. Cette décision remplace les passages
ci-dessous qui décrivent une connexion locale parallèle pour `preprod`. Le
périmètre courant concerne l’authentification seulement ; les permissions et la
refonte des rôles sont suivies séparément.

Mise à jour : 28 décembre 2026. Cette note transfère dans la documentation de
`main` les informations SSO de la branche locale `preprod`, au commit
`566957b293c9c661787f5d64bdae3e3152e0dff0` du 17 décembre 2026. Elle ne transfère
aucun code, n’active aucune connexion et ne constitue pas une procédure de
déploiement pour `main`. Le démarrage local reste décrit dans le [README](../README.md).

## Sources et portée

Sources inspectées dans ce commit :

- `docs/production-cicd-plan.md`, section 2, « Integrate the existing ministry
  Keycloak service », et correction du routage du callback du 17 décembre ;
- `docs/project-status.md`, section « Keycloak integration » ;
- `docs/business-rules.md`, section « Client VM requirements » ;
- `backend/app/auth/keycloak_contract.py`, pour la correspondance des rôles.

Le plan source cite le guide client `ressources/guide-sso-keycloak.pdf`, version
1.0, sections 3.2 à 3.5, 4.5 et 6 à 7. Son texte local a également été consulté
pour l’infrastructure et la gestion des rôles (sections 2.2 et 3.3). Les contrôles
sur la VM sont rapportés depuis `preprod` ; ils n’ont pas été reproduits pendant
cette mise à jour. Aucun fichier de `.local/` n’est nécessaire à cette
note et ce répertoire ne doit pas être versionné.

## Configuration connue

La DSI gère le service Keycloak. La cible VM récupère les paramètres dans le
coffre Vault du client, à l’emplacement `pprod/finex/env/keycloak`.

| Paramètre                | Valeur ou état consigné dans `preprod`                                                                                          |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------- |
| `KEYCLOAK_URL`           | `https://pprod-authenticate.justice.bj`                                                                                         |
| `KEYCLOAK_REALM`         | `TESTAD`                                                                                                                        |
| `KEYCLOAK_CLIENT_ID`     | `finex`                                                                                                                         |
| `KEYCLOAK_CLIENT_SECRET` | Lecture possible rapportée ; valeur confidentielle, à conserver dans Vault. Authentification effective du client non démontrée. |
| `KEYCLOAK_REDIRECT_URI`  | `https://pprod-finex.justice.bj/auth/callback`                                                                                  |

Le plan source rapporte une découverte du service réussie, avec réponse HTTP 200,
vérification de l’émetteur, du parcours par code, de PKCE S256 et des adresses
HTTPS. Cela ne démontre ni une connexion utilisateur réussie, ni l’enregistrement
effectif de l’adresse de retour, ni les rôles reçus, ni la fiabilité de l’email.
L’adresse `application.app_base_url` doit correspondre à
`https://pprod-finex.justice.bj` ; sa valeur réelle dans Vault reste à vérifier
selon cette même source.

Ces noms de paramètres et adresses documentent la cible `preprod`. Les ajouter
à l’environnement de `main` ne suffit pas à activer le SSO.
Le guide générique cite aussi `https://authenticate.justice.bj` et le realm
`Justice` ; ce ne sont pas les paramètres `TESTAD` observés pour `preprod`.
Ne pas substituer un environnement à l’autre.

## Parcours développé sur preprod

Le SSO permet de se connecter avec l’identité du ministère. Le parcours local
de `preprod` comprend le départ vers Keycloak, le retour dans SIGRE, la création
du compte autorisé, le renouvellement de session et la déconnexion. Le backend
échange et vérifie les réponses du fournisseur ; React utilise le cookie de
session SIGRE et ne reçoit ni les jetons Keycloak ni le secret du client.

L’adresse de retour publique `/auth/callback` est transmise par Nginx au gestionnaire
API existant `/api/v1/auth/keycloak/callback`. Le backend conserve l’adresse
publique configurée pour les échanges avec Keycloak. Cette adaptation est du
code de `preprod`, pas une route nouvellement disponible sur `main`.

Les migrations `0062_account_login_types` et `0063_keycloak_sessions` de cette
branche séparent les comptes standard des comptes Keycloak et conservent les
informations de session nécessaires. Les comptes Keycloak sont identifiés par
l’émetteur et l’identifiant stable de la personne ; ils n’ont pas de mot de passe
local. L’email normalisé reste unique dans SIGRE, sans fusion, conversion ou
rattachement automatique entre comptes. Les comptes standard conservent leurs
invitations, mot de passe et OTP indépendamment de Keycloak.

Le parcours respecte les durées du fournisseur et de SIGRE. Le renouvellement
ne remplace pas une vérification réelle du retrait d’accès et de la déconnexion.
Aucun contrôle périodique distinct toutes les cinq minutes ni déconnexion globale
immédiate n’est promis. Les résultats de tests consignés sur `preprod` restent
des preuves historiques de cette branche, pas des tests exécutés sur `main`.

### Comprendre un échec de connexion

Les échecs connus sont présentés avec une explication courte en français : accès
SIGRE non accordé, droits non compatibles, identité non vérifiée, compte SIGRE
désactivé, compte configuré pour un autre mode de connexion, adresse déjà
associée, demande expirée, refus ou échec du fournisseur. Les journaux gardent
un code de cause prédéfini et un identifiant de suivi. Pour une demande de retour
invalide, le journal distingue notamment une session invalide, un parcours absent,
un état différent et une demande expirée. Pour les informations d’identité, il
conserve séparément les causes connues comme l’accès absent, les rôles multiples,
un rôle non pris en charge ou des informations mal formées, tout en gardant un
message simple côté écran. La page affiche l’identifiant afin de retrouver la
tentative ; les échecs du départ et du retour SSO sont différenciés. Aucun jeton,
code de connexion, adresse e-mail, nom de rôle reçu ni texte brut du fournisseur
n’est ajouté au journal. Ces codes aident à cibler l’investigation mais ne
prouvent pas à eux seuls la cause côté ministère ; un nouvel essai réel reste
nécessaire.

## Droits d’entrée, rôles et responsabilités

Le contrat du 17 décembre exige un droit d’entrée et exactement un rôle métier
reconnus dans les informations validées de Keycloak. Il attribue à Keycloak la
gestion du rôle des comptes SSO et interdit de le modifier localement. Le guide
client cité donne des exemples de noms (`[appname]`, `[appname]_[code_du_role]`),
pas les noms réels à utiliser pour SIGRE. Ces noms ont depuis été fournis et
confirmés par le client dans la table ci-dessous ; ils ne sont pas déduits du
client technique `finex`. Des rôles d’organisation éventuels ne donnent pas automatiquement accès
aux projets ou activités.

Les [décisions du 24 décembre](business-rules.md#client-meeting-decisions--2026-12-24)
prévoient un droit **Accès à SIGRE**, un rôle par personne, des rôles métier
configurables et des exceptions individuelles. Une
personne autorisée à entrer mais sans rôle doit pouvoir se connecter à une page
d’attente sans données métier. L’ancien adaptateur refuse ce cas ; il devra être
adapté lors de l’intégration future, sans attribuer un rôle par défaut.

La répartition des responsabilités est confirmée :

- **Comptes SSO :** la DSI ajoute les utilisateurs, autorise leur accès et gère
  leurs rôles dans Keycloak. Elle doit aussi pouvoir y gérer les permissions si
  la configuration le permet. Un Admin SIGRE ne peut pas modifier localement
  ces droits ou contourner un refus de Keycloak. Le rattachement local d’un
  compte PTF à son organisme est une portée métier administrée dans SIGRE,
  y compris pour un compte SSO ; il ne remplace pas ces droits.
- **Comptes standard :** les Admins SIGRE conservent la gestion des comptes,
  rôles et exceptions dans l’application. L’écran local de gestion reste donc
  prévu pour eux ; il ne devient pas un second centre de gestion des comptes SSO.
- **SIGRE :** le serveur applique les droits de la source correspondant au
  compte, puis les conditions du dossier, l’affectation et les garde-fous métier.
  Il n’additionne pas les droits locaux et SSO pour contourner une restriction.

Le rôle métier unique reste distinct des permissions d’action qui le composent.
Recevoir plusieurs permissions ne signifie pas détenir plusieurs rôles métier.

## Faisabilité de la gestion des permissions dans Keycloak

Keycloak propose des permissions par action, des politiques par rôle ou par
utilisateur et une logique de refus. Leur combinaison doit être configurée pour
que le refus explicite l’emporte. Ces fonctions nécessitent les Authorization
Services activés pour le client ; les sources consultées n’établissent pas leur
activation pour `finex`. Ce point relève de la vérification technique lors du
raccordement différé, pas d’une nouvelle question de cadrage SSO. Voir le
[guide officiel Authorization Services](https://www.keycloak.org/docs/latest/authorization_services/).

Des rôles composites seuls additionnent des droits hérités : ils ne suffisent pas
à retirer une permission héritée à une seule personne. Cette limite est décrite
dans le [suivi officiel de Keycloak](https://github.com/keycloak/keycloak/issues/38159).
Il faut vérifier une véritable exception de refus, pas seulement l’ajout de rôles.

Le guide MJL demande au prestataire de transmettre codes et libellés à la DSI,
qui crée et attribue les rôles. Préparer le catalogue des actions SIGRE et les
scénarios d’héritage/autorisation/refus pour cette équipe. La forme des politiques
et de leur transmission au backend sera traitée à partir de la documentation
disponible lors du raccordement. Ne pas prétendre qu’une politique est déjà
active, ni remplacer les droits SSO par des exceptions locales. Aucune
modification de Keycloak n’est exécutée par ce plan.

## Clés Keycloak confirmées et préparation des essais

Le 28 décembre, l’utilisateur a fourni les huit clés ci-dessous, confirmé leur
correspondance et indiqué qu’elles sont déjà activées par le client. Cette
confirmation remplace l’attente des valeurs réelles. Leur présence effective
dans les informations reçues par SIGRE reste à vérifier lors des essais ; aucun
appel au ministère n’a été effectué pour cette mise à jour.

| Clé Keycloak                 | Correspondance SIGRE                                      | Traitement prévu                                                                                                                                                       |
| ---------------------------- | --------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `sigre`                      | Accès à SIGRE                                             | Droit d’entrée obligatoire, distinct du rôle. Seul, il ouvre l’attente sans données métier.                                                                            |
| `sigre_admin`                | Administrateur (`ADMIN_PLATEFORME`)                       | Administration des comptes standard, rôles et permissions ; aucune édition ni approbation métier.                                                                      |
| `sigre_agent_saisie`         | Agent de saisie (`AGENT_SAISIE`)                          | Actions de saisie et réalisation, avec permissions et affectations requises.                                                                                           |
| `sigre_agent_verificateur`   | Agent superviseur et prévalidateur (`AGENT_VERIFICATEUR`) | Supervision et première étape de validation.                                                                                                                           |
| `sigre_validateur_definitif` | Validateur définitif (`VALIDATEUR_DEFINITIF`)             | Validation finale et administration métier autorisée.                                                                                                                  |
| `sigre_obs`                  | Observateur                                               | Lecture des dossiers soumis, documents et historique métier ; ni brouillons non soumis, ni comptes/historique administratif, ni notifications/emails métier.           |
| `sigre_gs`                   | Garde des Sceaux                                          | Consultation protégée selon les règles métier, sans brouillons non soumis, écriture ni notification métier.                                                            |
| `sigre_ptf`                  | Partenaire technique et financier (`PARTENAIRE`)          | Lecture limitée au Partenaire rattaché par un Admin ; aucun dossier sans rattachement. Documents courants des activités approuvées accessibles sans partage explicite. |

Un rôle métier sans `sigre` ne donne pas accès. `sigre` et un seul rôle métier
utilisable donnent les droits correspondants, soumis aux garde-fous applicatifs.
Plusieurs rôles métier ne sont ni fusionnés ni départagés automatiquement.
Observateur et PTF sont inclus dans la phase 4 comme catégories configurables
à capacités de lecture seule : aucune exception ne peut leur donner d’écriture
ni étendre PTF à un autre Partenaire. Les écrans de gestion des rôles/exceptions
restent demandés ; seul le rattachement Admin utilise un modal partagé, sans
nouvelle page ou action métier PTF ni réactivation des contrôles de partage.
Leur activation signalée côté Keycloak ne prouve pas encore une connexion dans
SIGRE. Le client `finex`, le realm et les adresses
SSO documentés restent inchangés : les clés ne les remplacent pas.

Ordre confirmé : terminer la phase 4 (rôles configurables, exceptions,
GS/Observateur/PTF et rattachement Partenaire, vérifications et revue indépendante),
puis reprendre le raccordement SSO
pour les essais. Avant ces essais, préparer le catalogue des actions, la table
de correspondance et les cas de refus ; concilier le code et les migrations de
`preprod` avec les changements de `main`, sans fusion aveugle. Le droit d’entrée
local est déjà livré dans `da6e27c9`, mais le raccordement n’est pas encore actif
sur `main`.

Les essais réels nécessiteront le parcours raccordé dans l’environnement de test,
les paramètres et secrets accessibles par le mécanisme documenté, le callback
correctement enregistré et des comptes de test mis à disposition par la DSI.
Ces comptes doivent permettre de vérifier les rôles supportés, l’absence de
`sigre`, `sigre` seul, les rôles multiples et le retrait d’accès. Inclure PTF
sans rattachement puis rattaché, l’isolation entre deux Partenaires et le refus
d’écriture pour GS/Observateur/PTF. Les tests de
permissions individuelles SSO nécessiteront aussi de vérifier le mécanisme
Keycloak réellement configuré pour transmettre les droits et les refus ; huit
clés de rôles ne prouvent pas que ce mécanisme est activé. Il ne s’agit pas de
nouvelles questions de configuration ni d’une autorisation de modifier le service
client.

Travail technique à réaliser dans la future phase de raccordement :

- Appliquer les clés confirmées ci-dessus au contrat documenté et vérifier leur
  réception dans les informations validées, sans rôle implicite ni valeur inventée.
- Vérifier la gestion des permissions, la priorité du refus individuel et la
  réception des droits effectifs à partir de la documentation disponible. Ne pas
  déduire l’activation des Authorization Services d’une découverte OIDC réussie.
- Vérifier les informations d’identité et la fiabilité de l’email dans le
  parcours documenté. L’adaptateur de production reste actuellement non configuré ;
  les vérifications historiques ne constituent pas un essai réel de connexion.
- Reprendre le code de `preprod` dans une phase distincte, en conciliant les
  permissions configurables, les comptes sans rôle, les protections
  Admin/GS/Observateur/PTF et le rattachement Partenaire. Remplacer le refus
  global Partenaire par une lecture limitée au Partenaire ; ne pas remettre
  les actions de partage ni créer de portail PTF.
- Vérifier le parcours d’un compte existant autorisé, le retour, le refus sans
  droit d’entrée, l’attente avec ce droit mais sans rôle, le retrait d’accès,
  le renouvellement et la déconnexion.
  Ne pas créer de comptes au ministère ou modifier sa configuration implicitement.
- Conserver les contrôles de dossier, d’affectation et de non-auto-validation
  côté serveur, ainsi que les cookies protégés et les jetons hors du navigateur.

La décision actuelle est de préparer les droits d’accès maintenant et de
connecter le SSO plus tard. Aucun accès VM, appel au fournisseur, essai réel,
changement de configuration ou déploiement n’a été réalisé pour cette note.
