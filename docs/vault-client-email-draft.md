**Objet : SIGRE — Configuration nécessaire au démarrage**

Bonjour,

Pour démarrer SIGRE sur la VM, merci de réaliser les trois actions suivantes :

1. Créer le secret `pprod/finex/env/application` dans le moteur Vault `secret`,
   avec les quatre champs du document joint, et autoriser sa lecture par notre
   AppRole.
2. Pour PostgreSQL, fournir les certificats d’autorité au format PEM, configurer
   `DB_SSLMODE=verify-full` et confirmer que `DB_HOST` correspond au certificat
   serveur et que le schéma fourni est `public`.
3. Dans le secret `pprod/finex/env/mail`, renseigner `MAIL_USE_TLS` avec `starttls`
   ou `ssl`, selon le mode utilisé par votre serveur SMTP.

Merci de nous confirmer la réalisation de ces actions et de nous transmettre
le fichier PEM. Aucun mot de passe ni clé applicative n’est attendu par courriel.

Cordialement,
