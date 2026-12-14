# Document Technique d’Architecture

État au 14 décembre 2026. Ce document distingue l’application existante de la
cible VM. Le paquet Docker peut être transféré avec les services arrêtés ;
il ne constitue pas une application mise en service. Le raccordement Vault et
l’authentification Keycloak restent à réaliser et à vérifier.

## 1. Vue d’ensemble

SIGRE est une application web de programmation et de suivi des activités, de leurs validations et de leurs dépenses. Son architecture cible de production sépare l’interface utilisateur, l’API qui applique les règles métier et la base de données. Les services sont exécutés dans des conteneurs Docker, orchestrés avec Docker Compose.

## 2. Technologies et composants

| Composant | Technologie | Fonction |
| --- | --- | --- |
| Interface utilisateur | React en JavaScript, compilé avec Vite | Afficher les écrans et permettre la saisie depuis le navigateur. |
| Serveur web | Nginx | Servir les fichiers de l’interface, gérer HTTPS avec le certificat et sa clé privée, transmettre les requêtes API au backend. |
| API | Python, FastAPI et Uvicorn | Traiter les requêtes, contrôler les autorisations et exécuter les règles métier. |
| Base de données | PostgreSQL 17 auto-hébergé | Conserver les comptes, les sessions, les données métier, les références des fichiers et l’historique. |
| Fichiers privés | MinIO | Conserver les documents, pièces financières et logos avec leur version exacte. Adaptateurs développés, service client à vérifier. |
| Configuration | Vault | Fournir tous les paramètres et secrets applicatifs. Récupération à intégrer. |
| Email | SMTP | Envoyer les codes et notifications ; paramètres issus de Vault, service client à vérifier. |
| Identité | Keycloak | Vérifier les identités et attribuer les rôles métier. Intégration à réaliser. |

Le navigateur accède à l’interface et à l’API par une même adresse HTTPS. Nginx transmet les appels `/api` à FastAPI sur le réseau interne. Seule l’API accède à PostgreSQL ; ni l’API ni la base de données ne sont directement exposées au navigateur.

La DSI prend en charge les services Vault, MinIO et Keycloak. Staging conserve
son fonctionnement actuel avec Render, Supabase, Resend et les fichiers en base.
Sur la VM, aucune variable d’environnement ne fournit la configuration applicative.
Les accès de migration sont séparés des accès utilisés au quotidien par l’API.

## 3. Authentification et contrôle d’accès

### 3.1. Authentification

L’accès repose sur un compte invité par l’Admin technique. La connexion nécessite l’adresse email, le mot de passe, puis un code à usage unique (OTP) envoyé par email. Le code est valable dix minutes et limité à cinq essais. Les mots de passe sont conservés sous forme d’empreintes protégées par Argon2id.

Après vérification du code, le serveur crée une session conservée dans PostgreSQL. Le navigateur reçoit son identifiant dans un cookie sécurisé, inaccessible au JavaScript de la page. La session est limitée à 24 heures ; son expiration impose une nouvelle connexion. Les requêtes de modification sont protégées contre les appels provenant d’un autre site par des contrôles d’origine et de jeton anti-CSRF.

Pour la cible VM, Keycloak doit contrôler les accès des utilisateurs métier,
y compris par la connexion classique maintenue. Une désactivation ou un retrait
de rôle doit prendre effet sous cinq minutes pour les deux connexions et les
sessions ouvertes. Le SSO des Admins est facultatif ; les Partenaires en sont exclus.
Ce contrôle n’est pas encore opérationnel.

### 3.2. Gestion des rôles et des autorisations

Chaque compte interne possède un seul rôle : Agent de saisie, Agent superviseur et prévalidateur, Validateur définitif ou Admin technique. L’utilisateur ne peut pas changer librement de rôle pendant sa session.

Avant chaque opération, le backend contrôle le rôle, l’accès au dossier, l’affectation courante et l’état du traitement. Les validations tiennent également compte des contributions antérieures pour empêcher l’auto-validation. L’Admin technique gère les accès sans disposer de droits de validation métier.

Le frontend adapte les écrans et les actions affichés au profil. Cette adaptation ne remplace jamais les contrôles du serveur, qui s’appliquent aussi aux accès directs. La modification du rôle d’un compte existant est désactivée. Une désactivation ou un changement de mot de passe invalide les sessions existantes.

Dans la cible Keycloak, la DSI attribue un seul rôle métier par personne et
l’autorisation d’accéder à l’application. SIGRE affiche ce rôle sans le modifier,
mais conserve les contrôles sur les projets, activités et validations. Aucun
raccordement automatique par simple correspondance d’adresse email n’est prévu.

## 4. Diagramme d’Architecture

```mermaid
flowchart TB
    B["Navigateur - Interface React / JavaScript"]
    N["Nginx - HTTPS et fichiers UI compilés par Vite"]
    A["API - Python / FastAPI / Uvicorn"]
    D[("PostgreSQL 17")]
    M["MinIO - fichiers privés"]
    V["Vault - raccordement à réaliser"]
    S["SMTP - service à vérifier"]
    K["Keycloak - intégration à réaliser"]

    B <-->|HTTPS| N
    N <-->|HTTP interne - /api| A
    A <-->|SQL - réseau privé| D
    A <-->|Versions de fichiers| M
    A -.-> V
    A --> S
    A -.-> K
```
