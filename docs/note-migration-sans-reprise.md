# Note de migration et d’absence de reprise de données

Mise à jour de périmètre du 14 décembre 2026 : aucune reprise historique n’est
requise. La livraison actuelle permet de copier les images Docker avec les
services arrêtés ; les étapes de mise en service ci-dessous restent futures,
conditionnées au raccordement Vault, à l’authentification et aux vérifications.
Voir le [guide VM](../deploy/vm/README.md).

Document établi le 8 décembre 2026.

## 1. Objet et décision retenue

SIGRE permet de programmer des activités, d’enregistrer leur réalisation et de
traiter leurs demandes financières. Pour sa mise en service, **aucun ancien dossier
ni historique provenant d’un autre système n’est à importer**. Cette décision a
été confirmée par le responsable du projet.

Il n’est donc prévu ni import de fichiers Excel, ni extraction d’une ancienne
application, ni reprise de comptes, de dépenses ou de décisions antérieures.
Les premiers dossiers métier seront créés dans SIGRE par les utilisateurs habilités.
Aucun programme d’import n’est nécessaire dans ce périmètre.

Cette décision ne signifie pas que toutes les bases SIGRE sont vides. Les données
qui existent déjà en développement ou en préproduction doivent être préservées.
Elles ne deviennent pas automatiquement des données à reprendre en production.
Une base partagée entre environnements exige de coordonner toute intervention :
une modification de son schéma affecte tous les services qui l’utilisent.

La présente note répond au volet « migration des données » du dossier de livraison.
Elle décrit le périmètre décidé et les contrôles à réaliser ; elle ne certifie pas
qu’une installation, une sauvegarde ou une recette a déjà été exécutée. Son
acceptation contractuelle par le client reste distincte de la décision de ne pas
importer de données.

## 2. Trois opérations à distinguer

| Opération             | Ce qu’elle signifie                                                                  | Application à SIGRE                                                                     |
| --------------------- | ------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------- |
| Reprise de données    | Copier et adapter des dossiers d’un ancien système.                                  | Aucune source à importer déclarée ; aucune reprise à réaliser.                          |
| Installation initiale | Créer la structure de stockage, le contexte MJL et les premiers accès.               | Nécessaire sur une nouvelle base destinée à SIGRE.                                      |
| Migration de schéma   | Faire évoluer les tables et leurs protections pour une nouvelle version du logiciel. | Nécessaire quand une version comporte une évolution de base, même sans reprise externe. |

Une migration de schéma peut transformer des données SIGRE existantes pour les
adapter à la nouvelle version. Elle doit conserver les informations et les
preuves métier prévues par les règles de l’application. Elle ne doit pas être
confondue avec l’import d’un historique externe.

## 3. Traitement de l’exigence de migration

L’exigence demandée couvre l’audit, le nettoyage, la reprise des historiques,
la sauvegarde et les tests de non-régression. Dans le périmètre retenu :

| Volet                                       | Traitement prévu                                                                                                                                                                                    |
| ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Inventaire et audit des sources             | Consigner la déclaration d’absence de données à importer. Aucun fichier, ancien logiciel ou base source n’a été fourni pour une reprise. Ce constat n’est pas un audit de tous les systèmes du MJL. |
| Nettoyage                                   | Sans objet pour une reprise inexistante. Aucune suppression ni modification des dossiers SIGRE déjà présents n’en découle.                                                                          |
| Correspondance des champs et transformation | Sans objet en l’absence de source à convertir. Aucun mapping fictif n’est établi.                                                                                                                   |
| Reprise des historiques                     | Aucun historique externe à charger. Les historiques produits ensuite par SIGRE restent conservés selon les règles applicables.                                                                      |
| Sauvegarde                                  | Aucun ancien système à sauvegarder au titre d’un import. En revanche, protéger toute base SIGRE existante avant son évolution et organiser les sauvegardes d’exploitation.                          |
| Rapprochement après import                  | Sans objet pour un import inexistant. Contrôler l’absence de données métier de démonstration dans la nouvelle base de production et la conservation des données lors d’une mise à niveau.           |
| Non-régression                              | Vérifier les parcours et protections de la version retenue sur un environnement isolé, puis consigner les résultats.                                                                                |
| Retour en service après incident            | Préparer un retour applicatif compatible ou une restauration contrôlée, sans effacer la base source.                                                                                                |

## 4. Première installation sur une nouvelle base

Avant l’intervention, identifier la version de SIGRE à installer, la base cible,
l’opérateur et les responsables de l’ouverture du service. Confirmer que la base
est bien celle de l’environnement prévu et qu’elle ne contient pas de dossiers à
préserver. Si des données inattendues sont présentes, arrêter l’initialisation et
faire clarifier leur origine ; ne pas vider la base.

L’installation comporte les étapes suivantes :

1. **Préparer l’environnement.** Configurer les accès PostgreSQL, les secrets,
   l’adresse de l’application, HTTPS et le service d’email. Les secrets restent
   dans la configuration privée d’exploitation.
2. **Créer le schéma.** Appliquer explicitement les migrations Alembic de la version
   retenue avec les droits nécessaires. Alembic est l’outil qui exécute dans l’ordre
   les évolutions de la base. Le démarrage normal du serveur n’effectue pas cette
   opération à la place de l’opérateur.
3. **Initialiser le contexte MJL.** Créer, s’il manque, l’enregistrement technique
   qui rattache les dossiers à l’application MJL. Cette opération motivée ne crée
   ni projet, ni activité, ni donnée de démonstration.
4. **Inviter le premier administrateur.** L’opérateur utilise la procédure
   d’initialisation réservée à un registre de comptes vide. Elle envoie une
   invitation nominative ; aucun mot de passe par défaut n’est installé.
5. **Activer et vérifier les accès.** L’administrateur accepte l’invitation, choisit
   son mot de passe puis se connecte avec le code OTP reçu par email. Il invite
   ensuite les comptes autorisés, avec leur rôle initial.
6. **Effectuer les contrôles de mise en service.** Vérifier la version de schéma,
   les accès et les parcours décrits ci-dessous avant d’ouvrir l’utilisation métier.

Sur une base déjà initialisée, conserver le contexte et les comptes existants.
L’invitation du premier administrateur n’est pas une procédure de réinitialisation
des accès ni de remplacement d’un administrateur actif.

La VM est accessible, mais le SSO attend encore son raccordement au service
d’identité du MJL et sa vérification. La connexion actuellement prévue repose sur les
invitations SIGRE, le mot de passe et l’OTP ; aucune importation d’annuaire n’est
incluse dans cette installation.

## 5. Mise à niveau d’une base contenant des données

Pour une évolution ultérieure, l’opérateur et l’équipe technique préparent une
intervention liée à une version précise du logiciel. Le dispositif de production
prévu repose sur une VM avec Nginx pour HTTPS, l’application et PostgreSQL.
La présence de procédures dans le projet ne prouve pas que cette VM est configurée.

| Étape                     | Contrôle attendu                                                                                                                                                                                                                    |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Identifier la cible       | Relever l’environnement, la version applicative actuelle, la migration actuellement appliquée et celle attendue par la nouvelle version. Identifier tous les services utilisant cette base.                                         |
| Vérifier la compatibilité | Examiner les migrations et leurs essais sur PostgreSQL isolé : installation neuve et mise à niveau depuis le prédécesseur. Vérifier les données et protections concernées, pas seulement l’absence d’erreur de commande.            |
| Suspendre les écritures   | Placer le service en maintenance, terminer les travaux en cours et arrêter les traitements planifiés qui écrivent dans la même base ou envoient des emails.                                                                         |
| Sauvegarder               | Produire et vérifier une sauvegarde cohérente après suspension des écritures et avant modification du schéma. Relever son emplacement protégé et son empreinte de contrôle.                                                         |
| Appliquer l’évolution     | Exécuter les migrations approuvées avec le compte habilité, puis les droits du compte applicatif prévus pour cette version. Ne pas modifier manuellement les révisions, décisions ou journaux d’audit pour débloquer une migration. |
| Vérifier le candidat      | Contrôler le schéma, les droits du compte applicatif, l’accès à la base et les parcours concernés. Vérifier les documents et les montants lorsque l’évolution les touche.                                                           |
| Rouvrir le service        | Réouvrir après les contrôles internes, vérifier l’accès réel en HTTPS et la réponse API attendue, puis réactiver les traitements planifiés compatibles. En cas d’échec, refermer l’accès et appliquer la procédure d’incident.      |
| Consigner                 | Enregistrer la version, l’opérateur, les horaires, la sauvegarde, les contrôles, les résultats et la décision de réouverture.                                                                                                       |

Le compte utilisé par l’application ne doit pas disposer des droits nécessaires
pour modifier librement le schéma. Une migration s’exécute avec les droits
spécifiques prévus pour cette opération.

## 6. Sauvegarde et retour après incident

Après les premières saisies, la base contient des informations à protéger, même
si aucun historique n’a été importé. Les sauvegardes doivent couvrir les dossiers,
les comptes, les révisions approuvées, les décisions, l’audit et les pièces jointes.
Staging conserve les contenus des pièces et logos dans PostgreSQL. Pour la VM,
MinIO conserve les fichiers et PostgreSQL leurs références de versions exactes ;
la sauvegarde doit donc couvrir les deux ensembles de manière cohérente. Leur restauration doit être contrôlée, pas déduite de la seule
présence des lignes de métadonnées. La configuration privée et les clés nécessaires
au fonctionnement doivent aussi être protégées, avec un accès séparément contrôlé.

Une empreinte de contrôle permet de détecter une archive altérée ; elle ne prouve
pas à elle seule qu’une restauration aboutit. Prévoir une démonstration de
restauration sur une cible isolée. Les objectifs retenus sont une perte maximale de 24 heures, 30 jours de
conservation et une restauration sous quatre heures. Les sauvegardes restent
sur la VM pour le moment : sa perte peut donc détruire aussi les sauvegardes.
Le dispositif combinant PostgreSQL et MinIO reste à intégrer et à vérifier. Aucun résultat de restauration n’est déclaré
par cette note.

En cas d’échec d’une mise à niveau :

- Maintenir ou rétablir la suspension des écritures et conserver les diagnostics
  ainsi que la sauvegarde réalisée avant intervention.
- Ne revenir à l’ancienne version applicative que si sa compatibilité avec le
  schéma obtenu a été vérifiée pour les versions concernées.
- Ne pas lancer automatiquement une migration descendante ni restaurer la base
  par-dessus les données en place.
- Si une restauration est nécessaire, sélectionner une base distincte, existante
  et vide. Vérifier l’archive, restaurer sur cette cible puis contrôler les données,
  le schéma et les pièces jointes avant de décider du basculement.
- Conserver la base d’origine jusqu’à la décision de l’opérateur habilité. Si des
  saisies ont eu lieu depuis la sauvegarde, identifier leur devenir avant le
  basculement ; elles ne réapparaissent pas automatiquement dans l’archive.

## 7. Vérifications et preuves à conserver

Les essais métier utilisent des données minimales et jetables dans un environnement
isolé. Ils ne doivent pas déposer des dossiers de démonstration persistants dans
la base de production. Le contrôle en production porte sur les éléments autorisés
pour la mise en service, notamment l’accès, les comptes et la configuration.

| Vérification               | Résultat à consigner                                                                                                                                                               |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Schéma et droits           | Migration attendue, présence des protections d’intégrité et accès du compte applicatif conformes au candidat.                                                                      |
| Accès                      | Invitation, choix du mot de passe, réception de l’OTP, connexion et déconnexion vérifiés.                                                                                          |
| Séparation des profils     | Un utilisateur peut accomplir ses opérations autorisées ; une action interdite reste refusée par le serveur.                                                                       |
| Parcours métier            | Création d’activité, soumission, prévalidation distincte, approbation, réalisation et traitement financier concernés par la version.                                               |
| Conservation des données   | Pour une mise à niveau, rapprochement avant/après des dossiers et montants concernés, des décisions, des liens et de l’historique ; preuves approuvées conservées sans réécriture. |
| Pièces et exports          | Lecture des pièces et génération des sorties concernées, avec comparaison du contenu ou de l’empreinte des pièces restaurées.                                                      |
| Sauvegarde et restauration | Archive identifiée, contrôle d’intégrité et résultat d’une restauration isolée, lorsqu’elle est réalisée.                                                                          |
| Mise en service            | Contrôle HTTPS et API, décision de réouverture et identité de son responsable.                                                                                                     |

La sonde de disponibilité de la base ne vérifie pas à elle seule le schéma,
les règles métier ou la réception des emails. Un test réussi doit être rattaché
à la version et à l’environnement effectivement testés.

Le compte rendu d’intervention doit contenir : date, environnement, version avant
et après, opérateur, sauvegarde éventuelle, contrôles réalisés, résultats, anomalies
et décision. Aucun mot de passe, cookie ou secret ne doit y figurer. Le cahier de
tests existant sera utilisé lorsqu’il sera transmis ; cette note n’en invente
ni les scénarios détaillés ni les résultats.

## 8. Si une source à importer est identifiée ultérieurement

Une nouvelle demande de reprise nécessitera un périmètre approuvé avant toute
exécution : propriétaire et inventaire des sources, volume, qualité, règles de
nettoyage, correspondance des champs, traitement des historiques et justificatifs,
protection des données, sauvegarde, essais isolés, rapprochements et retour après
incident. Le devenir des fichiers intermédiaires et la recette de la reprise
devront aussi être définis.

La présente décision d’absence de reprise ne vaut pas autorisation d’importer
ultérieurement un fichier, une base de démonstration ou des comptes d’annuaire.
