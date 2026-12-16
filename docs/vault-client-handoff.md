# SIGRE — Actions DevOps pour le démarrage

**VM :** `srvfinex` — `172.17.57.20`

**Vault :** `https://vault.justice.bj` — moteur KV v2 `secret`

## 1. Créer le secret applicatif

Chemin dans le moteur `secret` : **`pprod/finex/env/application`**.
Les quatre champs sont de type texte :

| Champ | Valeur |
| --- | --- |
| `environment` | `vm-preprod` |
| `app_base_url` | `https://finex.justice.bj` |
| `gateway_address` | `192.168.240.254` — adresse privée Nginx prévue dans notre configuration Docker |
| `auth_key` | Générer avec `openssl rand -hex 32`, puis enregistrer le résultat dans Vault. Conserver cette clé après les redémarrages. |

Ajouter à la politique de l’AppRole SIGRE existant :

```hcl
path "secret/data/pprod/finex/env/application" {
  capabilities = ["read"]
}
```

Ne pas remplacer les autorisations existantes. Notre équipe vérifiera le
sous-réseau Docker avant activation et vous signalera tout changement d’adresse
Nginx nécessaire.

## 2. Préparer la connexion PostgreSQL

Dans **`secret/pprod/finex/env/database`** :

- Définir `DB_SSLMODE` à `verify-full`.
- Vérifier que `DB_HOST` correspond à un nom couvert par le certificat serveur.
- Confirmer que la base fournie utilise le schéma `public` (`DB_SCHEMA`). Si un
  autre schéma est prévu, nous le signaler avant toute modification.

Nous transmettre un **fichier PEM contenant les certificats d’autorité nécessaires
à la vérification du serveur PostgreSQL**, sans clé privée. Notre équipe
l’installera sur la VM à `/etc/mjl/tls/postgres-ca.crt`.

## 3. Préciser le mode SMTP

Dans **`secret/pprod/finex/env/mail`**, renseigner le champ texte `MAIL_USE_TLS`
avec la valeur correspondant au serveur :

| Mode du serveur | Valeur |
| --- | --- |
| Connexion SMTP puis passage au chiffrement par STARTTLS | `starttls` |
| Connexion chiffrée dès son ouverture | `ssl` |

La valeur `true` n’est pas acceptée : elle ne distingue pas ces deux modes.

**Retour attendu :** confirmation des trois actions et fichier PEM PostgreSQL.
Ne pas transmettre `auth_key` ni les mots de passe par courriel.
