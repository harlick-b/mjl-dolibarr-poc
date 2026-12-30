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
| `auth_key` | Conserver la valeur mise à jour par le ministère ; notre équipe vérifiera son format sans l’afficher. |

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
Notre équipe vérifiera la disponibilité du port et l'interface d'écoute, puis
vous communiquera le port retenu pour votre configuration du proxy.

MinIO : répéter uniquement les inspections du bucket et du versioning après la
mise à jour des droits. Aucun dépôt, remplacement ou effacement n'est autorisé.
Si les inspections restent refusées, demander confirmation des droits sur les
objets et du versioning, sans conclure que le stockage de fichiers est interdit.

**État :** le ministère indique avoir mis à jour `auth_key` ; sa validation reste
à refaire. Les instructions de ce document décrivent le candidat, pas une
configuration déjà activée sur la VM.
Ne pas transmettre `auth_key` ni les mots de passe par courriel.
