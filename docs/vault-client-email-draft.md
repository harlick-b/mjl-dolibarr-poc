**Objet : SIGRE — Complément de configuration Vault**

Bonjour,

Les vérifications depuis la VM ont confirmé l’accès aux quatre secrets
`database`, `keycloak`, `mail` et `minio`. L’intégration est adaptée à cette
organisation et à votre base PostgreSQL. L’application n’est pas encore en
service ; une nouvelle image backend sera transférée après validation locale.

Le document joint précise le secret `pprod/finex/env/application` à créer dans
le moteur `secret`, avec l’accès en lecture pour l’AppRole existant. Les valeurs
non sensibles y figurent. Merci de générer et conserver `auth_key` directement
dans Vault, sans la transmettre par courriel.

Pour finaliser les connexions :

- PostgreSQL : nous utilisons `DB_SSLMODE=verify-full`. Merci de fournir la chaîne
  de certificats d’autorité approuvée et de confirmer que le certificat serveur
  correspond à `DB_HOST`. Le schéma attendu est `public`.
- SMTP : `MAIL_USE_TLS` désigne-t-il STARTTLS ou TLS dès l’ouverture de la
  connexion ? Notre contrat accepte respectivement `starttls` et `ssl` ; nous
  ne déduisons pas ce choix du port ou du texte `true`.

Les identifiants restent échangés par le canal sécurisé convenu. Un redémarrage
coordonné permettra de relire les paramètres sans nouvelle image. Keycloak
fera l’objet d’un raccordement distinct.

Cordialement,
