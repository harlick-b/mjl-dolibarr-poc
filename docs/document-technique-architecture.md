# Document Technique d’Architecture

## 1. Vue d’ensemble

SIGRE est une application web de programmation et de suivi des activités, de leurs validations et de leurs dépenses. Son architecture de production sépare l’interface utilisateur, l’API qui applique les règles métier et la base de données. Les services sont exécutés dans des conteneurs Docker, orchestrés avec Docker Compose.

## 2. Technologies et composants

| Composant             | Technologie                            | Fonction                                                                                                                      |
| --------------------- | -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| Interface utilisateur | React en JavaScript, compilé avec Vite | Afficher les écrans et permettre la saisie depuis le navigateur.                                                              |
| Serveur web           | Nginx                                  | Servir les fichiers de l’interface, gérer HTTPS avec le certificat et sa clé privée, transmettre les requêtes API au backend. |
| API                   | Python, FastAPI et Uvicorn             | Traiter les requêtes, contrôler les autorisations et exécuter les règles métier.                                              |
| Base de données       | PostgreSQL                             | Conserver les comptes, les sessions, les données métier, les documents et l’historique des opérations.                        |

Le navigateur accède à l’interface et à l’API par une même adresse HTTPS. Nginx transmet les appels `/api` à FastAPI sur le réseau interne. Seule l’API accède à PostgreSQL ; ni l’API ni la base de données ne sont directement exposées au navigateur.

## 3. Authentification et contrôle d’accès

### 3.1. Authentification

L’accès repose sur un compte invité par l’Admin technique. La connexion nécessite l’adresse email, le mot de passe, puis un code à usage unique (OTP) envoyé par email. Le code est valable dix minutes et limité à cinq essais. Les mots de passe sont conservés sous forme d’empreintes protégées par Argon2id.

Après vérification du code, le serveur crée une session conservée dans PostgreSQL. Le navigateur reçoit son identifiant dans un cookie sécurisé, inaccessible au JavaScript de la page. La session est limitée à 24 heures ; son expiration impose une nouvelle connexion. Les requêtes de modification sont protégées contre les appels provenant d’un autre site par des contrôles d’origine et de jeton anti-CSRF.

### 3.2. Gestion des rôles et des autorisations

Chaque compte interne possède un seul rôle : Agent de saisie, Agent superviseur et prévalidateur, Validateur définitif ou Admin technique. L’utilisateur ne peut pas changer librement de rôle pendant sa session.

Avant chaque opération, le backend contrôle le rôle, l’accès au dossier, l’affectation courante et l’état du traitement. Les validations tiennent également compte des contributions antérieures pour empêcher l’auto-validation. L’Admin technique gère les accès sans disposer de droits de validation métier.

Le frontend adapte les écrans et les actions affichés au profil. Cette adaptation ne remplace jamais les contrôles du serveur, qui s’appliquent aussi aux accès directs. La modification du rôle d’un compte existant est désactivée. Une désactivation ou un changement de mot de passe invalide les sessions existantes.

Les [décisions de la réunion client](business-rules.md#client-meeting-decisions--2026-12-24)
prévoient un droit d’entrée distinct, des rôles métier configurables et des
exceptions individuelles. Ces changements ne sont pas encore implémentés sur
`main` ; la description ci-dessus reste celle de son fonctionnement actuel.

### 3.3. Raccordement SSO différé

Le service d’identité du MJL est Keycloak. La branche `preprod` contient déjà
un parcours local de connexion, de renouvellement de session et de déconnexion,
mais la connexion réelle au ministère reste désactivée. La
[note de configuration SSO](sso-keycloak.md) reprend les paramètres connus,
les limites des vérifications et les informations encore attendues. Cette
mise à jour documentaire n’importe pas le code de `preprod` dans `main`.

Le parcours prévu confie les échanges avec Keycloak au backend ; le navigateur
conserve le cookie de session SIGRE, sans jetons du fournisseur. La connexion
standard par mot de passe et OTP reste indépendante. La DSI gère les comptes SSO,
leurs accès et leurs rôles dans Keycloak ; la gestion des permissions fines
dépend des possibilités de sa configuration. Les Admins SIGRE gèrent les comptes
standard dans l’application et ne peuvent pas remplacer les droits des comptes SSO.

## 4. Diagramme d’Architecture

```mermaid
flowchart TB
    B["Navigateur - Interface React / JavaScript"]
    N["Nginx - HTTPS et fichiers UI compilés par Vite"]
    A["API - Python / FastAPI / Uvicorn"]
    D[("PostgreSQL")]

    B <-->|HTTPS| N
    N <-->|HTTP interne - /api| A
    A <-->|SQL - réseau privé| D
```
