# Plan des livrables documentaires de SIGRE

Décisions arrêtées le 8 décembre 2026 ; suivi simplifié le 14 décembre 2026. Ce document organise la production des
livrables ; il ne constitue pas une attestation de conformité ou de recette.

## 1. Décisions et règles de rédaction

Tous les livrables sont rédigés en français pour des lecteurs qui ne connaissent
pas encore SIGRE. Chaque document explique son objectif, son public, le contexte
nécessaire et les termes employés. Les phrases restent directes ; les sigles sont
définis à leur première utilisation. Les libellés des écrans sont repris exactement.
Utiliser le tiret simple plutôt que le tiret cadratin.

Les documents remis doivent rester compréhensibles sans accès au dépôt. Une
référence à un fichier interne ne remplace jamais une explication. La documentation
de maintenance peut indiquer les chemins utiles pour retrouver le code, en
expliquant aussi la responsabilité des composants concernés.

La documentation décrit le fonctionnement existant. Les écarts découverts sont
signalés au responsable du projet et suivis dans le plan ou le suivi interne ; ils
ne sont pas présentés comme des fonctionnalités disponibles dans les guides.
Les documents de contrôle et les rapports de tests conservent, eux, leurs constats
et limites : un résultat non vérifié ne devient pas un résultat réussi.

Les documents suivent les changements lors de leur promotion entre branches.
Le présent nettoyage accompagne la configuration VM sur `preprod`. Aucune fusion ni mise en production n’est réalisée par ce plan.

Les décisions de périmètre sont les suivantes :

- L’intégrité porte sur les demandes, décisions et dépenses enregistrées dans
  SIGRE. Aucun grand livre comptable ni nouveau système d’écritures n’est demandé.
- Aucune donnée historique n’est à importer. Une note d’absence de reprise est
  requise ; aucun outil d’import ou de nettoyage n’est à développer.
- L’intégration SSO, c’est-à-dire la connexion par le service d’identité du MJL,
  reste à intégrer après réception des modalités de raccordement et inscription
  de l’application auprès de la DSI. La VM est accessible ; cela ne rend pas
  le SSO opérationnel. La connexion actuelle reste décrite telle qu’elle fonctionne.
- SPD est interprété provisoirement comme « Schéma physique des données ».
  Cette interprétation est cohérente avec les modèles conceptuel et logique
  demandés, mais sa portée contractuelle reste à confirmer avec le client.
- Le cahier de tests existe selon le responsable du projet. Son examen est
  différé jusqu’à sa transmission ; il ne sera ni recréé ni déclaré incomplet
  sans lecture.
- Un guide utilisateur unique réunit les parcours communs, l’administration et
  les parcours métier : Admin technique, Agent de saisie, Superviseur et Validateur.
  Il ne couvre pas le portail externe. Les captures sont réservées près des procédures.

## 2. État des livrables

« Existant » signifie que le document est disponible, pas qu’il est accepté par
le client. « À produire » signifie qu’aucun livrable correspondant n’a été trouvé
dans le périmètre du dépôt examiné.

| Livrable                                           | État                                 | Travail restant                                                                                                         |
| -------------------------------------------------- | ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| Document Technique d’Architecture                  | Existant                             | Conserver sa forme courte ; corriger uniquement les écarts avérés avec la version livrée.                               |
| Documentation fonctionnelle, rôles et privilèges   | Existante                            | Réutiliser comme référence détaillée ; maintenir les règles et les libellés.                                            |
| Fiche des fonctionnalités par rôle                 | Existante                            | Réutiliser pour les parcours, sans recopier les mêmes descriptions dans plusieurs références.                           |
| Cahier de tests                                    | Existant, non examiné                | Attendre sa transmission ; vérifier ensuite la couverture et la présence éventuelle de résultats.                       |
| Référentiel des données                            | Rédigé et revu                       | 39 tables et 443 champs décrits ; vérification des sources, sans contrôle d’une base déployée.                          |
| Documentation API et maintenance                   | Rédigée et revue                     | Guide français et contrat OpenAPI généré ; parcours internes et reprise technique.                                      |
| Note de migration sans reprise                     | Rédigée et revue                     | Absence de reprise, initialisation, mises à niveau, sauvegarde, restauration et contrôles de mise en service.           |
| Guide utilisateur commun, administration et métier | Rédigé et revu                       | Un document unique avec procédures et 17 emplacements de captures ; images à fournir.                                   |
| Dossier de sécurité                                | Base interne existante               | Préparer le livrable français, les responsabilités et les preuves associées, sans déclarer une conformité non vérifiée. |
| Déploiement et exploitation                        | Scripts et procédure existants       | Préparer le dossier français de la version livrée et vérifier les opérations sur l’environnement cible.                 |
| Rapports de sécurité et de charge                  | Rapports de livraison non identifiés | Définir les scénarios, exécuter les contrôles autorisés et consigner les résultats réels.                               |
| Formation et transfert de compétences              | À préparer                           | Préparer les exercices et le support, puis consigner les séances et la remise des livrables.                            |

## 3. Travail restant

Les lots 1 à 4 ont produit les guides listés ci-dessus. Le détail de leur
vérification reste dans l’historique Git au commit `a79a9cce`. Avant remise,
actualiser les références API et données depuis leur base du 8 décembre
(migration `0059_reviewer_summary_delivery`) vers la version réellement livrée,
y compris les références MinIO ajoutées depuis. Ajouter les 17 captures du guide
utilisateur et vérifier les libellés sur cette version. Les chiffres de 39 tables
et 443 champs décrivent uniquement l’ancienne base documentaire.

### Lot 5. Sécurité, exploitation et preuves de vérification

Compléter les livrables français à partir du référentiel de sécurité et des
procédures existantes. Préparer les scénarios de contrôle et de charge sans lancer
une campagne ni modifier la production dans ce lot documentaire.

Les essais nécessitent une version identifiée, un environnement autorisé, des
volumes et seuils convenus, puis des résultats et des constats de correction.
La disponibilité de tests automatisés ne remplace pas un rapport d’exécution.
Le cahier de tests sera réutilisé dès sa transmission.

Les contrôles sur la VM incluent le déploiement, HTTPS, les accès techniques,
la protection du stockage et des sauvegardes, ainsi que la restauration. Le
chiffrement n’est pas déduit de la présence d’une somme de contrôle.

Critère de fin : documents et preuves disponibles sont identifiés séparément des
opérations encore à exécuter. Les essais réels et l’intégration SSO feront l’objet
de leurs propres lots lorsque leurs prérequis seront disponibles.

### Lot 6. Formation et remise

Préparer les exercices à partir des guides utilisateurs, puis le transfert
technique à partir du guide API et des procédures d’exploitation. Prévoir la
liste des documents remis, leurs versions, les participants, les questions
restantes et la confirmation de réception.

Critère de fin : distinguer les supports préparés des séances réellement tenues
et de l’acceptation du client. Aucune formation n’est déclarée réalisée sur la
seule base d’un support écrit.
