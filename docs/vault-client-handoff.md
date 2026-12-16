# SIGRE — Configuration Vault à préparer

> Remplacé le 16/12/2026 après la réponse du client : fichier protégé pour les accès
> initiaux à Vault et base PostgreSQL du client acceptés. Ancien brouillon, à ne pas
> envoyer en l’état. Voir le [plan actuel](production-cicd-plan.md).

Document de coordination avec l’équipe DevOps — 14 décembre 2026.

Les images Docker sont chargées sur la VM `srvfinex` (`172.17.57.20`) ; l’application n’est pas encore
démarrée. Le composant de connexion Vault est vérifié localement. Son raccordement
au démarrage nécessite les informations ci-dessous. Votre équipe administre
Vault, MinIO et Keycloak ; notre équipe réalise l’intégration applicative.

## 1. Accès à Vault

L’intégration préparée utilise **AppRole** pour l’authentification et **KV v2**
pour lire les paramètres. Merci de fournir :

- L’adresse HTTPS de Vault, le certificat d’autorité si nécessaire et le namespace
  s’il est utilisé. La VM et ses conteneurs doivent pouvoir joindre ce service.
- Le point de montage AppRole, le point de montage KV v2 et les chemins réservés
  à SIGRE.
- Un exemple des champs et de leurs types, avec les valeurs sensibles masquées.
  Nous adapterons la lecture à votre organisation ; les groupes ci-dessous ne
  constituent pas des chemins imposés.
- Une identité applicative autorisée à lire uniquement les paramètres nécessaires.
  Les accès privilégiés d’administration de la base doivent rester séparés.

Les RoleID/SecretID et autres secrets seront transmis exclusivement par le canal
sécurisé convenu, jamais dans ce document ou dans un courriel ordinaire.

## 2. Paramètres à stocker

| Groupe | Informations nécessaires |
| --- | --- |
| Application | Environnement (`vm-preprod` ou `vm-production`), URL HTTPS de l’application (`https://finex.justice.bj` prévue), clé de signature aléatoire d’au moins 32 octets encodée en hexadécimal minuscule, adresse IPv4 privée du conteneur Nginx de confiance. Notre équipe précisera l’environnement et cette adresse lors du raccordement Docker. |
| PostgreSQL | Nom de base, utilisateur applicatif restreint et mot de passe. Cible prévue : PostgreSQL 17 auto-hébergé dans Docker, accessible en interne à `postgres:5432`. Identifiants d’initialisation/migration séparés, non lisibles par l’identité applicative. |
| SMTP | Serveur, port, mode TLS (`starttls` ou `ssl`), utilisateur et mot de passe, adresse d’expédition autorisée (`noreply-finex@justice.bj` prévue) et nom d’expéditeur. Si un relais sans identifiants est prévu, le préciser. Adresse de réponse distincte uniquement si nécessaire. |
| MinIO | URL HTTPS, bucket privé avec versionnement activé, clé d’accès et clé secrète limitées à ce bucket. L’application doit pouvoir écrire les objets et lire leurs versions précises, y compris leurs métadonnées. Les anciennes versions référencées ne doivent pas être supprimées automatiquement. |

Les réglages de transport MinIO proposés sont : TLS activé, délai de connexion
5 secondes, délai de lecture 30 secondes et 2 reprises maximum. Ils feront partie
de la configuration Vault. Merci de signaler toute autorité de certification
privée nécessaire pour MinIO ou SMTP.

Keycloak fera l’objet d’un raccordement distinct : ses paramètres et secrets
passeront également par Vault. Aucun nom de champ SSO n’est imposé à ce stade.

## 3. Décisions restantes

1. **Démarrage et redémarrage :** comment fournir à l’application les accès
   initiaux à Vault, sans variables d’environnement ni stockage permanent des
   identifiants sur la VM ? Le mécanisme doit couvrir un redémarrage de la VM,
   des conteneurs et les commandes planifiées. Sera-t-il automatique ou nécessitera-t-il
   une intervention ? Merci de préciser aussi les durées de validité et limites
   d’utilisation des SecretID et jetons, ainsi que leur remplacement.
2. **Rotation :** les mots de passe de service, notamment PostgreSQL, restent-ils
   valides jusqu’à leur changement, ou expirent-ils automatiquement ? Nous prévoyons
   un redémarrage coordonné pour relire les changements, sans reconstruire ni
   redéployer les images. Une expiration automatique nécessite une adaptation.
   Les mises à jour du code applicatif pourront, elles, nécessiter la construction
   et le transfert de nouvelles images Docker sur la VM via SSH.
3. **Première initialisation PostgreSQL :** quel mécanisme approuvé permettra de
   fournir son accès privilégié depuis Vault, sans secret dans l’environnement,
   avant le premier démarrage de la base ? À convenir entre nos deux équipes.

Toutes les configurations applicatives seront récupérées depuis Vault, sans
fichier de secours ni variables d’environnement. Si un paramètre obligatoire
est absent ou invalide, l’application ne démarrera pas. Après accord sur les
points ci-dessus, notre équipe terminera le raccordement et vérifiera les accès
avant la mise en service.
