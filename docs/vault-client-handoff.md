# SIGRE — Complément de configuration Vault

Document de coordination DevOps — 16 décembre 2026.

SIGRE sera déployé avec Docker sur `srvfinex` (`172.17.57.20`). Le client fournit
PostgreSQL, Vault, MinIO, SMTP et Keycloak. Des images antérieures sont chargées
sur la VM, mais l’application n’est pas en service. Les corrections nécessitent
une nouvelle image backend et une vérification avant activation.

## Accès déjà vérifiés

Les contrôles exécutés par notre opérateur depuis la VM ont confirmé AppRole sur
`https://vault.justice.bj`, le moteur KV v2 `secret` et la lecture des secrets :

- `pprod/finex/env/database`
- `pprod/finex/env/keycloak`
- `pprod/finex/env/mail`
- `pprod/finex/env/minio`

Seuls les noms et types des champs ont été affichés, jamais leurs valeurs. Cela
ne prouve pas encore la connexion aux services. `pprod/finex/env` est le chemin
parent, pas un secret unique.

Les cinq paramètres initiaux `VAULT_ADDR`, `VAULT_MOUNT`, `VAULT_SECRET_PATH`,
`VAULT_ROLE_ID` et `VAULT_SECRET_ID` sont conservés dans
`/etc/mjl/sigre-vault-bootstrap`, propriétaire UID 10001, permissions `0600`.
Docker monte ce fichier en lecture seule ; l’application le lit comme des
données, sans le charger dans l’environnement. Il est exclu de Git et des images.
Tous les paramètres applicatifs et mots de passe de service viennent de Vault.

## Secret supplémentaire à créer

Dans le moteur `secret`, créer **`pprod/finex/env/application`** et autoriser
l’AppRole existant à le lire. Le chemin de politique KV v2 est
`secret/data/pprod/finex/env/application`, avec la capacité `read`.

| Champ (texte) | Valeur |
| --- | --- |
| `environment` | `vm-preprod` |
| `app_base_url` | `https://finex.justice.bj` |
| `gateway_address` | `192.168.240.254`, adresse privée fixe du conteneur Nginx proposée par notre package. Notre équipe vérifiera la compatibilité du sous-réseau avant activation. Ce n’est pas l’adresse de la VM. |
| `auth_key` | Générer une fois avec `openssl rand -hex 32` : 64 caractères hexadécimaux minuscules. Stocker directement dans Vault, conserver après redémarrage, ne pas envoyer par courriel. |

## Contrat des services

Les champs existants restent utilisés ; aucun déplacement des secrets de service
n’est demandé.

| Secret | Champs utilisés et contraintes |
| --- | --- |
| `database` | `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` : textes non vides ; `DB_PORT` : entier ; `DB_SCHEMA=public` ; `DB_SSLMODE=verify-full`. Utilisateur applicatif restreint, distinct de l’accès de migration. |
| `mail` | `MAIL_HOST`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_FROM_ADDRESS` : textes ; `MAIL_PORT` : entier ; `MAIL_USE_TLS=starttls` pour STARTTLS ou `ssl` pour TLS dès la connexion. Le texte `true` ne distingue pas ces deux modes. |
| `minio` | `MINIO_ENDPOINT`, `MINIO_BUCKET`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY` : textes ; `MINIO_SECURE` : booléen `true`. Endpoint HTTPS, bucket privé avec versionnement et droits limités à ses objets/versions. |
| `keycloak` | Les champs présents sont conservés. Leur consommation et le contrôle des connexions restent une étape distincte. |

Pour PostgreSQL, fournir la chaîne d’autorités de certification approuvée. Notre
équipe la montera en lecture seule depuis `/etc/mjl/tls/postgres-ca.crt` vers
`/run/secrets/mjl-postgres-ca.crt`. Le certificat serveur doit correspondre à
`DB_HOST`. Un certificat non reconnu ou un nom différent sera refusé. Ce fichier
contient des certificats publics, jamais une clé privée. Aucun mode TLS dégradé
ne sera utilisé pour contourner une erreur.

Merci de confirmer le sens de la valeur SMTP existante si elle n’est pas déjà
`starttls` ou `ssl`. Ne pas transmettre de mot de passe dans la réponse.

## Mise en service et changements

Les paramètres sont relus au démarrage : leur modification nécessite un
redémarrage coordonné, pas une nouvelle image. Terminer les changements des
différents secrets avant de redémarrer. Aucun cache persistant de jeton ni
fichier de secours applicatif n’est utilisé.

Notre équipe vérifiera les connexions, les certificats et les droits avant
activation. Les migrations, le premier Admin, les essais d’envoi SMTP, Keycloak
et la validation de restauration ne sont pas exécutés au démarrage. La présence
des paramètres dans Vault n’autorise pas à elle seule la mise en production.
