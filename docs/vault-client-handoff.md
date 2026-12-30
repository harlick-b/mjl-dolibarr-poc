# SIGRE — Actions DevOps pour le démarrage

**VM :** `srvfinex` — `172.17.57.20`

**Vault :** `https://vault.justice.bj` — moteur KV v2 `secret`

## 1. Secret applicatif existant

Chemin dans le moteur `secret` : **`pprod/finex/env/application`**.
Le secret existant comprend trois champs de type texte :

| Champ | Valeur |
| --- | --- |
| `environment` | `vm-preprod` |
| `app_base_url` | `https://pprod-finex.justice.bj` |
| `auth_key` | Clé aléatoire d'au moins 32 octets. SIGRE accepte une valeur hexadécimale minuscule de 64 caractères ou plus, ou une représentation Base64 standard/URL-safe canonique. Ne pas transmettre la valeur. |

L’accès en lecture suivant est requis pour l’AppRole SIGRE. La lecture du secret
a déjà été vérifiée depuis la VM :

```hcl
path "secret/data/pprod/finex/env/application" {
  capabilities = ["read"]
}
```

Notre équipe vérifiera la compatibilité du sous-réseau Docker avant activation.

## 2. Connexion PostgreSQL

Le ministère confirme `DB_SSLMODE=disable` pour sa base hébergée sur la même VM.
Le candidat SIGRE s'adapte à cette valeur : la connexion PostgreSQL ne sera pas
chiffrée par TLS et aucun certificat CA PostgreSQL n'est requis par l'application.
Les données restent soumises aux protections de la VM et du réseau gérées par le
ministère. SIGRE documente séparément sa recommandation technique habituelle de
TLS avec vérification du serveur ; elle ne remplace pas le mode confirmé pour ce
déploiement. Voir le [plan](production-cicd-plan.md).

## 3. Compatibilité SMTP

Le candidat accepte les modes explicites suivants pour `MAIL_USE_TLS` dans
**`secret/pprod/finex/env/mail`**. Aucun changement de la valeur actuelle
`"true"` sur le port 587 n’est demandé :

| Mode du serveur | Valeur |
| --- | --- |
| Connexion SMTP puis passage au chiffrement par STARTTLS | `starttls` |
| Connexion chiffrée dès son ouverture | `ssl` |

La valeur texte `"true"` sur le port 587 est désormais interprétée comme STARTTLS
dans le code candidat. La connexion réelle reste à vérifier avec la correspondance
`mail.justice.bj:172.17.57.96` fournie par le ministère. Aucun email de test
n’est autorisé dans la phase de contrôles en lecture seule.

## 4. Proxy et stockage

Le ministère gère HTTPS et les certificats publics. SIGRE prépare une entrée HTTP
interne sur le port 8080, sous réserve de disponibilité. Le ministère assurera
le routage après communication du port retenu. Le paramètre Vault `gateway_address` n'est plus requis : la confiance
entre les conteneurs SIGRE appartient à notre configuration de déploiement.
Le contrôle en lecture seule sur la VM confirme qu'aucun service n'écoute sur le
port 8080. SIGRE utilisera ce port interne ; nous vous le communiquons pour votre
configuration du proxy.

MinIO : le ministère confirme les droits de lecture et d'écriture de SIGRE. Les
inspections en lecture seule du bucket et du versioning répondent néanmoins
`AccessDenied`. Aucun objet n'a été lu ou écrit ; aucun fichier de test ne sera
créé durant cette phase. Le versioning reste à vérifier si nécessaire.

**État :** la valeur actuellement lue dans Vault est un Base64 canonique de
32 octets. L'image précédente la refusait car elle n'acceptait que l'hexadécimal.
La validation locale accepte maintenant les deux formats et convertit Base64 en
hexadécimal uniquement pour l'usage interne de SIGRE. La nouvelle image doit être
revue, construite, transférée et vérifiée sur la VM. L'application n'est pas
encore activée. La connexion PostgreSQL et le test `SELECT 1` ont réussi ; SMTP
STARTTLS et la découverte Keycloak ont aussi été vérifiés. Aucun vrai login SSO
ni opération sur un objet MinIO n'a été testé.
Ne pas transmettre `auth_key` ni les mots de passe par courriel.
