**Objet : SIGRE — Préparation de la configuration Vault**

> Remplacé le 16/12/2026 après la réponse du client : fichier protégé pour les accès
> initiaux à Vault et base PostgreSQL du client acceptés. Ancien brouillon, à ne pas
> envoyer en l’état. Voir le [plan actuel](production-cicd-plan.md).

Bonjour,

Les images Docker sont chargées sur la VM ; l’application n’est pas encore
démarrée. Vous trouverez en pièce jointe la liste des paramètres nécessaires
dans Vault pour finaliser son raccordement.

Pourriez-vous nous communiquer l’adresse de Vault, les chemins de nos paramètres
et un exemple de leur structure avec les valeurs sensibles masquées ?

Nous souhaitons également convenir des trois points suivants :

- Comment l’application recevra-t-elle ses accès à Vault après un redémarrage,
  sans les conserver sur la VM ni utiliser de variables d’environnement ?
- Les mots de passe restent-ils valides jusqu’à leur changement ou expirent-ils
  automatiquement ? Nous prévoyons un redémarrage coordonné pour prendre en
  compte les changements, sans redéployer les images.
- Comment fournir l’accès privilégié nécessaire à la première initialisation
  de PostgreSQL, en respectant les mêmes contraintes ?

Les précisions techniques figurent dans le document joint. Les identifiants et
secrets seront échangés uniquement par le canal sécurisé convenu.

Cordialement,
