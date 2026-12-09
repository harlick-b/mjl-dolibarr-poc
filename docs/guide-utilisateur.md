# Guide utilisateur SIGRE

Version de travail du 8 décembre 2026. Les emplacements de captures sont prêts à
être illustrés ; les procédures peuvent être suivies sans les images.

## 1. À quoi sert SIGRE ?

SIGRE permet de préparer des activités, de faire approuver leur programmation,
de suivre leur réalisation et de traiter les demandes financières associées.
L’application conserve les demandes, les décisions et l’historique du dossier.
Elle ne réalise aucun virement bancaire : les règlements effectués hors de SIGRE
sont ensuite déclarés dans l’application.

Ce guide s’adresse aux utilisateurs internes. Commencez par les sections 1 à 3,
puis consultez la partie correspondant à votre rôle :

- **Administration, section 4** : comptes et historique des opérations.
- **Organisation et programmation, sections 5 à 7** : projets, PTA, activités et approbations.
- **Réalisation et finances, sections 8 à 10** : travaux, dépenses, demandes et clôture.
- **Consultation, section 11** : pièces, notifications, historique et exports.
- **En cas de difficulté, section 12** : vérifications avant de contacter l’assistance.

### Les dossiers et les rôles

Un organisme, désigné par « Partenaire » dans les écrans, porte un **projet**.
Un **PTA**, ou Planification des activités sur l’année, regroupe les activités
prévues pour une année de ce projet. Une **activité** comprend des **tâches**,
éventuellement divisées en **sous-tâches**. Une sous-tâche ne se subdivise pas.

Exemple : un projet de formation possède un PTA 2027. Son activité « Former les
équipes régionales » comprend les tâches « Préparer les supports » et
« Organiser les sessions ». La seconde peut comporter une sous-tâche par session.

| Profil                                                 | Travail dans SIGRE                                                                                                                                                    |
| ------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Admin technique                                        | Inviter les utilisateurs, gérer les comptes éligibles et consulter l’historique global. Il ne prépare ni ne valide les dossiers métier.                               |
| Agent de saisie, appelé Agent dans ce guide            | Préparer et soumettre les activités qui lui sont affectées, renseigner leur réalisation, demander les autorisations financières, déclarer les règlements et clôturer. |
| Agent superviseur et prévalidateur, appelé Superviseur | Créer des PTA et des premières descriptions d’activités, gérer les affectations, examiner et prévalider les demandes ou demander des corrections.                     |
| Validateur définitif, appelé Validateur                | Gérer les organismes et projets, créer des PTA et des premières descriptions d’activités, gérer les affectations et prendre les décisions finales.                    |

Chaque compte possède un seul rôle. Pouvoir consulter une activité ne signifie
pas pouvoir la modifier. Un Agent doit en être responsable. Les contrôleurs ne
peuvent pas approuver une programmation qu’ils ont soumise ou dont ils ont modifié
le contenu protégé. Créer seulement la description initiale d’une activité en
tant que Superviseur ou Validateur n’interdit pas son examen ultérieur. Les deux
étapes de contrôle requièrent des personnes distinctes. La réception d’un email
ne donne aucun droit supplémentaire.

## 2. Accéder à son compte

### 2.1 Activer un compte invité

**Pour :** une personne ayant reçu une invitation de l’Admin.
**Point de départ :** l’email d’invitation, valable sept jours.

1. Ouvrez le lien de l’invitation courante.
2. Dans « Définir mon mot de passe », renseignez le mot de passe et sa confirmation.
3. Utilisez de 12 à 128 caractères, avec au moins une majuscule, une minuscule,
   un chiffre et un symbole autre qu’un espace.
4. Cliquez sur « Enregistrer le mot de passe », puis connectez-vous.

L’activation ne vous connecte pas automatiquement. Un lien expiré, révoqué ou
remplacé par un renvoi ne fonctionne plus. Contactez l’Admin ; ne réutilisez pas
un ancien email après réception d’une nouvelle invitation.

> **Capture à insérer : GU-COM-01**
> Écran : « Définir mon mot de passe », compte invité.
> État : formulaire vide, lien et adresse personnelle masqués.
> Légende : définir puis confirmer son mot de passe avant la première connexion.

### 2.2 Se connecter et se déconnecter

**Pour :** tous les profils disposant d’un compte actif.
**Chemin :** page de connexion de SIGRE.

1. Saisissez votre adresse email et votre mot de passe, puis « Se connecter ».
2. Ouvrez l’email contenant le code de vérification.
3. Dans « Vérification », saisissez le code complet, y compris les zéros au début,
   puis cliquez sur « Vérifier le code ».

Le code est valable dix minutes. Après cinq essais incorrects, attendez dix
minutes. « Renvoyer le code » permet jusqu’à trois renvois, espacés d’au moins
60 secondes. Si le parcours a expiré, recommencez la connexion.

Pour quitter l’application, ouvrez le menu du compte puis « Se déconnecter ».
Si « Déconnexion non confirmée » apparaît, utilisez l’action proposée pour
réessayer. Une session expirée exige une nouvelle connexion avec un nouveau code.

> **Capture à insérer : GU-COM-02**
> Écran : « Vérification », utilisateur en cours de connexion.
> État : champ vide, aucune valeur de code ni adresse réelle.
> Légende : saisir le code reçu ou demander son renvoi après le délai indiqué.

### 2.3 Récupérer son accès et modifier son profil

**Mot de passe oublié, comptes métier actifs et Admins invités :** depuis la
connexion, choisissez « Mot de passe oublié ? », saisissez votre email et
cliquez sur « Envoyer le lien de réinitialisation ». Utilisez le lien reçu dans
les dix minutes, définissez et
confirmez le nouveau mot de passe, puis « Réinitialiser le mot de passe ».
Reconnectez-vous ensuite. Les anciennes sessions sont fermées. Le premier Admin,
créé par l’opérateur lors du bootstrap, ne peut pas utiliser la récupération de
mot de passe dans l’application et relève de l’assistance opérateur.

Les réponses de connexion et de récupération restent volontairement générales
pour protéger les comptes. Vérifiez la saisie, la boîte de réception et les
courriers indésirables ; l’écran ne confirme pas l’existence d’une adresse.

**Profil, tous les utilisateurs :** menu du compte > « Mon profil » >
« Informations personnelles ». Modifiez « Prénoms » et « Nom », puis
« Enregistrer les modifications ». Ces deux champs sont obligatoires. L’email
et le rôle ne sont pas modifiables ici. En cas de modification concurrente,
« Recharger le profil et abandonner mes modifications » récupère les valeurs
courantes en abandonnant votre saisie.

## 3. Se repérer et saisir les informations

La navigation dépend du rôle : « Tableau de bord », « Prévisions (PTA) »,
« Réalisation », « Partenaires », « Projets », « Utilisateurs » et « Historique »
donnent accès aux espaces autorisés. « Notifications » ouvre vos notifications.

Dans « Prévisions (PTA) », choisissez le projet et le PTA, puis ouvrez une
activité. Une activité approuvée dispose aussi d’un suivi dans « Réalisation ».
Le dossier donne accès à sa programmation, sa réalisation, ses finances, son
historique et ses pièces justificatives. Recherchez par nom ou référence et
utilisez les filtres disponibles pour retrouver le bon dossier.

- Les montants sont saisis en **F CFA**, sans décimales. Une case vide signifie
  « non renseigné », pas zéro. Saisissez 0 seulement si ce montant est exact.
- La **pondération** indique la part d’une tâche dans l’avancement physique de
  l’activité. Elle ne représente pas sa part du budget.
- Les dates des tâches restent dans la période de l’activité ; celles des
  sous-tâches restent dans la période de leur tâche.
- Lors de l’enregistrement ou de la soumission, les erreurs apparaissent dans
  le formulaire, sous les champs concernés, avec un message récapitulatif.
  Corrigez puis soumettez à nouveau : les anciens messages restent visibles
  jusqu’à cette nouvelle tentative. Aucun contrôle de champ n’est déclenché
  pendant que vous tapez.
- Une confirmation temporaire annonce un enregistrement réussi. Si un message
  indique un résultat incertain, vérifiez le dossier avant de recommencer pour
  éviter une seconde demande.

> **Capture à insérer : GU-COM-03**
> Écran : dossier d’activité, Agent affecté.
> État : activité approuvée, navigation et onglets visibles.
> Légende : retrouver la programmation, la réalisation, les finances et les pièces.

## 4. Administrer les comptes

### 4.1 Inviter un utilisateur

**Pour :** Admin. **Chemin :** « Utilisateurs » > « Inviter un utilisateur ».

1. Renseignez le prénom, le nom de famille et l’adresse email.
2. Sélectionnez le rôle attendu, y compris « Admin technique » si vous invitez
   un autre Admin. Vérifiez ce choix avec le responsable :
   le rôle d’un compte existant ne se modifie pas dans le parcours actuel.
3. Cliquez sur « Envoyer l’invitation ».
4. Consultez son état dans « Utilisateurs » ; l’utilisateur définit lui-même
   son mot de passe depuis l’email reçu.

Un compte déjà existant ou une invitation non éligible empêche une nouvelle
invitation. Les Admins invités activent leur compte et se connectent selon le
parcours habituel. Ils peuvent récupérer leur mot de passe depuis « Mot de passe
oublié ? ». Le premier Admin de bootstrap reste exclu de la récupération et du
renvoi d’invitation dans l’application.

**Suivre une invitation :** retrouvez le compte par la recherche ou le filtre
« Rôle ». Lorsque les actions sont proposées, « Renvoyer » remplace le lien
précédent ; « Révoquer » invalide l’invitation. Ces actions sont aussi disponibles
pour les invitations en attente des Admins invités. Lisez et confirmez la fenêtre
correspondante. Une révocation est définitive et ne se contourne pas par une
nouvelle invitation de la même identité en attente.

> **Capture à insérer : GU-ADM-01**
> Écran : « Utilisateurs », Admin.
> État : une invitation en attente et le formulaire d’invitation, avec identités fictives.
> Légende : choisir le rôle à l’invitation et suivre les actions disponibles.

### 4.2 Désactiver un compte

**Pour :** Admin. **Chemin :** « Utilisateurs » > compte actif > « Désactiver ».

Vérifiez l’identité, lisez « Désactiver ce compte ? » et confirmez. Le compte
perd son accès ; son identité et les opérations passées restent dans l’historique.
Les sessions et codes de connexion en attente sont invalidés.

Si des affectations actives bloquent l’action, faites d’abord réaffecter les
activités par un Superviseur ou un Validateur. L’Admin ne peut désactiver ni son
propre compte ni aucun compte Admin. Il n’existe pas de réactivation ou de
réinvitation d’un compte désactivé dans ce parcours.

### 4.3 Consulter les traces d’administration

**Pour :** Admin. **Chemin :** « Historique ».

Consultez les événements, leur date, leur auteur et leur détail. Utilisez
« Exporter le CSV » pour télécharger les événements accessibles. Conservez cet
export uniquement dans les emplacements autorisés par votre organisation.
Consulter l’historique ne permet pas de modifier une opération passée.

> **Capture à insérer : GU-ADM-02**
> Écran : « Historique », Admin.
> État : événements fictifs d’invitation et de désactivation ; détail d’un événement ouvert.
> Légende : identifier qui a réalisé une opération et à quelle date.

## 5. Organiser les projets et les PTA

### 5.1 Créer l’organisme et le projet

**Pour :** Validateur. **Chemin :** « Partenaires », puis « Projets ».

1. Dans « Partenaires », utilisez « Créer un partenaire », saisissez son nom
   et, si utile, sa description, puis confirmez.
2. Dans « Projets », utilisez « Créer un projet », choisissez l’organisme et
   renseignez le nom du projet, puis confirmez.
3. Pour corriger un nom, utilisez l’action de modification de la ligne concernée.

Un organisme ne peut avoir qu’un projet actif. Le rattachement du projet à son
organisme ne se modifie pas après création.

Dans « Projets », le Validateur règle aussi les « Superviseurs du projet », le
« Superviseur destinataire des courriels » et le « Validateur destinataire des
emails - tous les projets ». Le dernier choix s’applique à tous les projets.
Ces réglages désignent les destinataires des récapitulatifs, sans dispenser des
conditions de contrôle d’un dossier.

> **Capture à insérer : GU-MET-01**
> Écran : « Projets », Validateur.
> État : projet actif et réglages de destinataires ouverts, personnes fictives.
> Légende : organiser le projet et choisir les destinataires des courriels.

### 5.2 Créer un PTA et affecter les Agents

**Créer le PTA, Superviseur ou Validateur :** « Prévisions (PTA) » >
« Créer un PTA ». Dans le formulaire, sélectionnez le projet, renseignez « Année »,
« Nom du PTA » et éventuellement « Description », puis « Créer le PTA ».

Le projet doit être actif et il ne doit pas déjà posséder un PTA pour cette
année. « Modifier le PTA » permet ensuite de changer le nom et la description,
mais pas l’année ni le projet.

**Affecter une activité, Superviseur ou Validateur :** ouvrez le dossier puis
« Affectations ». Dans « Agents affectés », sélectionnez les responsables actifs
et cliquez sur « Enregistrer les affectations ». Conservez au moins un Agent.
L’Agent qui crée lui-même une activité est automatiquement affecté.

> **Capture à insérer : GU-MET-02**
> Écran : « Créer un PTA », Superviseur.
> État : projet sélectionné, année et nom à renseigner.
> Légende : créer explicitement le PTA avant d’y préparer des activités.

## 6. Préparer et faire approuver une activité

### 6.1 Créer puis compléter la programmation

**Pour :** Agent affecté. **Chemin :** « Prévisions (PTA) » > projet > PTA >
« Ajouter une activité au PTA ».

1. Saisissez l’intitulé, puis la description si nécessaire.
2. Renseignez les dates et le « Montant prévu de l’activité (F CFA) ».
   À la création, l’année de début correspond à celle du PTA. Vérifiez la date
   de fin proposée avant de la conserver.
3. Ajoutez les tâches, puis les sous-tâches utiles. Renseignez leur nom, montant,
   catégorie, dates et pondération. La sous-tâche reprend la catégorie de sa tâche.
4. « Enregistrer la tâche » ou « Enregistrer la sous-tâche » conserve l’élément
   dans le formulaire. Enregistrez ensuite l’activité avec « Enregistrer le
   brouillon » pour conserver l’ensemble dans SIGRE.

Un brouillon peut rester incomplet. Une tâche commencée dans le formulaire
exige néanmoins un nom et un montant explicite. Les montants et pondérations
des enfants ne doivent pas dépasser ceux du parent. Un brouillon initial reste
visible à son créateur et aux Agents responsables.

**Autre point de départ, Superviseur ou Validateur :** dans le PTA, cliquez sur
« Ajouter une activité au PTA ». Dans la fenêtre « Créer une activité », renseignez
l’intitulé, les éventuelles instructions et dates, puis choisissez au moins un
Agent dans « Assigner à ». « Créer l’activité » prépare le dossier ; les Agents
affectés complètent ensuite les tâches et le budget.

> **Capture à insérer : GU-MET-03**
> Écran : formulaire de programmation, Agent affecté.
> État : activité en brouillon, une tâche et deux sous-tâches fictives.
> Légende : répartir le budget et la pondération, puis enregistrer le brouillon complet.

### 6.2 Soumettre la programmation

**Pour :** Agent affecté. **Chemin :** dossier en brouillon ou en correction >
formulaire de programmation > « Soumettre pour prévalidation ».

Avant de soumettre, vérifiez :

- au moins une tâche, les catégories et toutes les dates ;
- le montant de l’activité exactement réparti entre les tâches ;
- les montants d’une tâche exactement répartis entre ses sous-tâches, s’il y en a ;
- des pondérations entières et positives, totalisant 100 % entre les tâches,
  et 100 % entre les sous-tâches d’une même tâche ;
- l’existence des PTA de toutes les années couvertes par l’activité.

Soumettez, corrigez les champs signalés si nécessaire, puis soumettez à nouveau.
Une soumission réussie fige la version à examiner et la transmet au Superviseur.
Elle n’autorise pas encore la réalisation.

### 6.3 Examiner, retourner et corriger

**Pour :** Superviseur à la première étape, puis Validateur distinct à la seconde.
**Chemin :** notification du dossier ou « Prévisions (PTA) » > PTA > activité.

1. Consultez la programmation soumise, les montants, les pièces et l’historique.
2. Si elle convient, utilisez « Prévalider », puis confirmez la prévalidation.
   Le dossier passe au Validateur.
3. À l’étape finale, le Validateur utilise « Valider définitivement » et confirme
   l’approbation.
4. Pour faire reprendre le dossier, choisissez « Demander une correction »,
   expliquez précisément ce qui doit être corrigé et confirmez.

L’Agent lit le motif, reprend les champs concernés et soumet de nouveau. Le
dossier repasse par les deux contrôles, même si le retour venait du Validateur.
Une action absente peut signifier que vous avez soumis ou modifié la programmation à contrôler, que la
première décision n’est pas encore prise ou qu’un autre contrôleur a déjà agi.

> **Capture à insérer : GU-MET-04**
> Écran : activité soumise, Superviseur.
> État : programmation consultable et fenêtre de retour ouverte sans validation envoyée.
> Légende : examiner les informations puis motiver une demande de correction.

## 7. Modifier, retirer ou transférer une activité approuvée

**Pour :** Agent affecté. **Chemin commun :** dossier d’activité approuvée >
« Programmation » > action correspondante. Une autre demande de modification
non résolue peut empêcher d’en ouvrir une nouvelle.

### 7.1 Demander une modification

Utilisez « Demander une modification », indiquez le motif et préparez les
changements. Enregistrez le brouillon si nécessaire, puis soumettez-le pour les
deux contrôles. Il faut un changement réel pour soumettre.

Le brouillon ne remplace pas la programmation approuvée. La soumission suspend
la réalisation pendant l’examen ; la version corrigée s’applique après approbation
finale. « Annuler la modification » demande un motif et conserve l’historique.
Les règles financières peuvent empêcher certains changements, notamment après
un règlement confirmé.

### 7.2 Demander un retrait définitif

Utilisez « Demander un retrait », indiquez pourquoi l’activité est abandonnée
et soumettez. Le Superviseur puis le Validateur examinent la demande.

Aucune réalisation ne doit avoir été enregistrée : un avancement, une tâche
marquée terminée ou un montant saisi à 0 suffit à empêcher le retrait. Un
traitement financier engagé le bloque également. Après approbation, l’activité
sort du PTA actif et des indicateurs courants. Elle ne peut pas être restaurée ;
son historique reste consultable. Une demande en attente peut être abandonnée
avec « Annuler la demande de retrait » et un motif.

### 7.3 Demander un transfert vers une année ultérieure

1. Choisissez « Demander un transfert » et, dans « PTA cible : », un PTA existant,
   d’une année ultérieure et du même projet.
2. Indiquez le motif et les nouvelles dates nécessaires, sans changer les montants.
3. Si aucune réalisation n’a commencé, adaptez aussi la date de début. Sinon,
   conservez le début de l’activité et celui des éléments déjà commencés.
4. Saisissez les nouvelles fins des éléments non terminés. Les éléments terminés
   gardent leurs dates. Vérifiez que chaque période reste dans celle de son parent
   et que tous les PTA des années couvertes existent.
5. Lisez l’avertissement financier, puis soumettez aux deux contrôles.

L’ensemble de l’activité est transféré, avec ses tâches, sa référence, ses
réalisations et son historique. Les dates ne sont pas calculées à votre place.
Le transfert s’applique à l’approbation finale. À cet instant, les demandes
financières encore en attente sont annulées : déposez-les de nouveau après le
transfert. Les demandes déjà approuvées restent valables. Leur traitement est
suspendu pendant l’examen du transfert.

En cas de retour, utilisez « Corriger la demande de transfert ». Pour abandonner
la demande, utilisez « Annuler la demande de transfert » avec un motif.

**Activité sur plusieurs années :** elle figure dans chaque PTA concerné. Chaque
PTA reprend ses montants complets ; ils ne sont pas répartis par année. Tenez
compte de l’indication d’activité pluriannuelle avant d’additionner des totaux
annuels. Le total du projet ne compte l’activité qu’une fois. Une activité
entièrement reportée, sans réalisation et dont toutes les dates sont déplacées,
quitte son ancien PTA actif.

> **Capture à insérer : GU-MET-05**
> Écran : « Demander un transfert », Agent affecté.
> État : activité commencée, un élément terminé et un autre à reprogrammer.
> Légende : choisir le PTA, saisir les nouvelles dates et lire les effets financiers.

## 8. Renseigner la réalisation

**Pour :** Agent affecté. **Chemin :** « Réalisation » > activité > « Voir le
suivi » > « Réalisation ».

1. Sur la tâche concernée, utilisez « Renseigner ». Si elle possède des
   sous-tâches, renseignez celles-ci : la tâche reprend leurs résultats.
2. Indiquez l’« Avancement physique (%) », entier de 0 à 100, et la dépense
   si elle est connue. L’avancement et le montant sont indépendants.
3. Lorsque le travail est terminé, saisissez **100 %**. L’enregistrement de cette
   valeur marque la tâche ou la sous-tâche comme physiquement terminée.
4. Enregistrez et contrôlez le résultat dans le suivi.

Pour une ancienne tâche sans pondération, le formulaire propose à la place du
pourcentage une case « Tâche physiquement terminée ». Cochez-la lorsque le travail
est terminé, puis enregistrez. Les sous-tâches utilisent le pourcentage.

L’activité doit être approuvée et sa date de début atteinte. Une demande de
modification soumise, un transfert en examen ou un autre blocage financier peut
suspendre la saisie. L’application explique les étapes encore nécessaires.

100 % d’avancement n’est ni une autorisation financière ni une clôture. Vous
pouvez enregistrer la fin physique du travail alors que la dépense reste inconnue.
Toutes les dépenses finales devront être renseignées avant les demandes
financières correspondantes. Ne remplacez pas une dépense inconnue par zéro.

Pour mettre à jour une réalisation déjà enregistrée, utilisez « Modifier » ou
« Modifier la réalisation » sur l’élément concerné, modifiez les valeurs puis
renseignez le « Motif de la correction » avant d’enregistrer. Cette possibilité
reste soumise aux blocages du dossier ; une dépense déjà autorisée relève du
parcours de correction décrit en section 9.3.

> **Capture à insérer : GU-MET-06**
> Écran : saisie de réalisation, Agent affecté.
> État : sous-tâche non terminée, champs d’avancement et de dépense visibles.
> Légende : saisir l’avancement et la dépense ; 100 % indique la fin physique du travail.

### En cas de dépassement

Si la dépense d’un élément dépasse son montant prévu, relisez l’avertissement
et confirmez « Je confirme que ce montant est correct. » uniquement si la saisie
est exacte. Un dépassement local ne signifie pas forcément que le budget total
est dépassé.

Si le total dépasse le budget de l’activité, suivez « Réviser le budget » pour
faire approuver une modification, puis le parcours de « Financement
complémentaire ». L’approbation du budget et celle du complément sont deux
étapes distinctes. Dans « Finance », ouvrez le complément, renseignez les éléments
demandés et utilisez « Demander le financement complémentaire ». Le Superviseur
prévalide puis le Validateur approuve, ou retourne avec un motif. La poursuite
des traitements financiers dépend de cette régularisation.

## 9. Demander les autorisations financières

### 9.1 Décaissement puis virement

**Pour :** Agent affecté. **Chemin :** dossier approuvé > « Finance » >
« Demandes financières » > « Nouvelle demande ».

1. Terminez les tâches et sous-tâches et renseignez toutes les dépenses finales.
2. Sur « Autorisation de décaissement », cliquez sur « Créer ». Dans
   « Demande de décaissement », saisissez le montant total demandé, puis,
   si utile, une observation et une pièce justificative.
3. Cliquez sur « Faire la demande ». Elle part immédiatement en examen ; ce
   formulaire ne conserve pas de brouillon de demande financière.
4. Après approbation du décaissement, revenez à « Nouvelle demande » et
   cliquez sur « Créer » pour « Autorisation de virement ». Renseignez la
   « Demande de virement » sur l’autorisation correspondante, dans la limite disponible.
5. Attendez son approbation avant de déclarer le règlement réellement effectué.

Le décaissement autorise des dépenses ; le virement possède sa propre décision.
Des demandes partielles successives sont possibles. Une seule demande de chaque
type peut être en examen à la fois. Un montant demandé ne dépasse ni le reste
à autoriser ni le solde disponible de l’autorisation concernée.

Une pièce de demande est facultative : PDF, JPEG ou PNG, limite affichée de
20 Mo. Après soumission, la demande et sa pièce ne se réécrivent pas.

> **Capture à insérer : GU-MET-07**
> Écran : « Finance », Agent affecté.
> État : décaissement approuvé, formulaire de demande de virement ouvert.
> Légende : demander un montant dans la limite de l’autorisation disponible.

### 9.2 Examiner et reprendre une demande

**Pour :** Superviseur puis Validateur. **Chemin :** dossier > « Finance » >
« Demandes financières » > demande à traiter.

Consultez les montants, l’observation et la pièce. Le Superviseur utilise
« Prévalider » ; le Validateur distinct utilise « Autoriser ». Pour retourner,
choisissez « Retourner en correction » et fournissez un motif compréhensible.
Un contrôleur ne peut pas examiner une demande financière qu’il a soumise, ni
celle d’une activité dont il a modifié la programmation ou enregistré une
réalisation. La seule création de sa description initiale ne l’exclut pas.

**Après retour, Agent :** lisez le motif et déposez une nouvelle demande corrigée.
L’ancienne reste dans l’historique ; il n’est pas nécessaire de l’annuler d’abord.
Pour abandonner une demande encore en attente, utilisez « Annuler la demande »
et renseignez le motif. Un retour de virement n’annule pas le décaissement déjà
approuvé. Une demande approuvée ne se supprime pas librement.

> **Capture à insérer : GU-MET-08**
> Écran : détail d’une demande financière, Validateur.
> État : demande prévalidée, pièce et décisions consultables.
> Légende : vérifier la demande avant de l’autoriser ou de la retourner.

### 9.3 Corriger des dépenses déjà autorisées

**Pour :** Agent affecté. **Conditions :** décaissement approuvé, aucun virement
confirmé, activité non clôturée, aucune autre modification en cours.
**Chemin :** « Programmation » > « Demander une modification ».

1. Dans le champ « Motif de la modification », indiquez pourquoi les dépenses
   doivent être corrigées.
2. Renseignez les nouveaux montants dans les champs « Dépense proposée » des
   tâches ou sous-tâches concernées. Le total corrigé ne peut pas augmenter.
3. Cliquez sur « Enregistrer le brouillon ». Cette action prépare la correction ;
   elle ne l’envoie pas aux contrôleurs.
4. Vérifiez le récapitulatif « Correction des dépenses » affiché dans le dossier.
   Les demandes de décaissement encore en examen doivent être traitées ou annulées
   avant de poursuivre.
5. Cliquez sur « Soumettre pour prévalidation », lisez l’avertissement sur les
   virements, puis confirmez la soumission.

La soumission annule les virements non effectués, même s’ils étaient approuvés.
Le Superviseur puis le Validateur examinent la correction. Après approbation,
déposez les nouvelles demandes de virement nécessaires. Un retour ou une annulation de la correction ne réactive pas les
virements annulés. Si le total approuvé devient zéro, une déclaration sans dépense
supplémentaire n’est pas requise pour clôturer, sous réserve des autres conditions.

### 9.4 Déclarer une activité sans dépense

**Pour :** Agent affecté. **Chemin :** dossier > « Finance » >
« Nouvelle demande » > « Déclaration sans dépense » > « Créer ».

Quand tous les travaux sont terminés et chaque montant final explicitement à
zéro, renseignez le motif et soumettez la déclaration. Elle suit les deux
contrôles. Pendant son examen et après approbation, la programmation et la
réalisation ne se modifient plus librement. Un retour rend la correction possible.
Une déclaration en attente peut être annulée avec un motif.

La déclaration approuvée permet de poursuivre vers la clôture sans demande de
virement. Si le budget approuvé est positif, le reversement de ce budget reste
à traiter. Le cas d’une correction financière approuvée à zéro est décrit en 9.3.

## 10. Déclarer les règlements et clôturer

### 10.1 Confirmer le virement effectué

**Pour :** Agent affecté. **Chemin :** dossier > « Finance » > virement approuvé >
« Confirmer le virement effectué ».

Saisissez la date effective, éventuellement une référence ou un commentaire,
confirmez que le virement a réellement eu lieu, puis « Enregistrer le virement ».
Le montant est celui de l’autorisation ; il ne se remplace pas par un autre
montant. La date ne peut pas être future. Confirmez chaque virement approuvé.

« Modifier le virement effectué » permet de corriger la date ou la note avec
un motif, tant que les conditions le permettent. Le montant et les versions
précédentes sont conservés. Un reversement ou la clôture bloque ces corrections.

> **Capture à insérer : GU-MET-09**
> Écran : « Confirmer le virement effectué », Agent affecté.
> État : autorisation approuvée, déclaration non encore enregistrée.
> Légende : déclarer un règlement externe, sans déclencher de mouvement bancaire.

### 10.2 Demander puis déclarer le reversement

**Pour :** Agent responsable. **Chemin :** dossier > « Finance » >
« Nouvelle demande » > « Demande de reversement » > « Créer », ou la rubrique
de reversement du virement concerné.
**Condition :** dépenses et règlements rapprochés ; montant à reverser positif.

Le reversement correspond au budget approuvé non dépensé. Par exemple, pour
1 000 000 F CFA approuvés et 800 000 F CFA de dépenses finales, il est de
200 000 F CFA. SIGRE calcule ce montant ; vous ne le répartissez pas en plusieurs
déclarations et ne choisissez pas une autre activité bénéficiaire.

1. Ouvrez « Demander un reversement » si la rubrique propose cette action,
   ajoutez éventuellement une observation et une pièce, puis « Envoyer la demande ».
2. Le Superviseur prévalide et le Validateur approuve, ou retourne avec un motif.
3. Après approbation et après le reversement réel hors de SIGRE, utilisez
   « Enregistrer le reversement ».
4. Indiquez la date effective et, si utile, une référence ou un commentaire.
   Confirmez le montant exact puis enregistrez.

La date n’est ni future, ni antérieure à l’approbation ou au virement auquel le
reversement se rattache. Une correction de date ou de note exige un motif ;
elle ne change pas le montant. Si l’ajout d’une pièce échoue après enregistrement,
vérifiez le reversement : il peut déjà être enregistré sans cette pièce.

Ce parcours reste disponible après clôture de l’activité ou du projet aux
responsables éligibles. Si le montant calculé est nul, aucun reversement n’est requis.

> **Capture à insérer : GU-MET-10**
> Écran : reversement, Agent responsable.
> État : demande approuvée et déclaration à renseigner.
> Légende : déclarer intégralement le montant calculé après l’opération externe.

### 10.3 Clôturer l’activité puis le projet

**Activité, Agent affecté :** dossier > « Finance » > « Clôturer l’activité ».
Vérifiez les conditions indiquées, confirmez la clôture dans la fenêtre, puis
validez. Les travaux doivent être terminés, les dépenses renseignées et les
autorisations ainsi que les règlements requis finalisés, sans demande bloquante.
Le cas sans dépense exige sa déclaration approuvée, sauf correction approuvée
à zéro. Un reversement restant peut être enregistré après clôture.

La clôture conserve le dossier consultable et arrête les modifications ordinaires.
Elle ne remplace pas la déclaration d’un reversement restant à effectuer.

**Projet, Validateur :** « Projets » > projet > « Clôturer ». Le projet
est éligible s’il est vide ou si toutes ses activités sont clôturées ou retirées.
Lisez la confirmation puis clôturez. Une activité encore ouverte bloque l’action.
Le projet reste consultable ; sa clôture est définitive.

## 11. Consulter les pièces, le suivi et les documents

### 11.1 Ajouter et consulter des pièces justificatives

**Chemin :** dossier > « Pièces justificatives ».

L’Agent affecté utilise « Ajouter une pièce », choisit un fichier PDF, JPEG ou
PNG dans la limite affichée de 20 Mo, renseigne les informations demandées et
confirme. Consultez ensuite la liste pour vérifier le dépôt ; cliquez sur la
pièce pour la consulter ou la télécharger avec l’action proposée.

Le Superviseur et le Validateur peuvent également ajouter des pièces aux activités
accessibles. L’Agent peut retirer uniquement ses propres pièces, avant clôture
et tant qu’il reste affecté. Le Superviseur ne retire aucune pièce. Le Validateur
peut retirer toute pièce, y compris après clôture.

Pour remplacer une pièce :

1. Ajoutez d’abord le document corrigé et vérifiez sa présence dans la liste.
2. Sur l’ancienne pièce, utilisez « Retirer la pièce » si vous en avez le droit.
3. Renseignez le « Motif du retrait » et sélectionnez le nouveau document dans
   « Pièce corrigée », puis confirmez le retrait.

Un retrait conserve l’historique mais empêche de nouveaux téléchargements de
l’ancienne pièce. Il ne rappelle pas les copies déjà téléchargées et n’offre pas
de restauration. Les pièces jointes aux demandes financières suivent leur propre
parcours et ne se remplacent pas depuis cette liste.

> **Capture à insérer : GU-MET-11**
> Écran : « Pièces justificatives », Agent affecté.
> État : un document fictif déposé et le formulaire d’ajout ouvert.
> Légende : ajouter une pièce au dossier et identifier une éventuelle correction.

### 11.2 Notifications, historique et tableau de bord

**Notifications, chaque utilisateur :** ouvrez « Notifications » dans la
navigation. Sélectionnez un avis pour retrouver le dossier. « Tout marquer comme
lu » ne valide aucune demande. Une notification non lue peut déjà correspondre
à une demande traitée par quelqu’un d’autre ; vérifiez l’état du dossier.

Les contrôleurs désignés reçoivent des récapitulatifs des demandes en attente,
y compris anciennes, lorsque l’envoi planifié du service est actif. Consultez
l’application pour connaître les dossiers à traiter sans attendre un email.

**Historique métier :** l’onglet « Historique » d’une activité présente ses
événements. La page « Historique » offre la consultation autorisée par le profil.
Lisez la date, l’auteur, l’action et les motifs pour comprendre une décision.
Un historique n’est pas un formulaire permettant de réécrire une décision.

**Tableau de bord :** consultez les indicateurs du périmètre sélectionné et
leurs filtres. Ne confondez pas progression physique, budget approuvé, dépenses
renseignées et règlements déclarés. Une donnée financière non renseignée n’est
pas une dépense nulle. Pour une activité pluriannuelle, évitez d’additionner ses
montants répétés dans plusieurs PTA.

### 11.3 Télécharger les fiches et rapports

**Pour :** profils métier disposant de l’accès au dossier ou au PTA.

| Document         | Chemin et action                                                      | Résultat                                                                                                                                 |
| ---------------- | --------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Fiche d’activité | Dossier avec programmation approuvée > « Fiche récapitulative »       | Téléchargement PDF par défaut. La flèche adjacente propose « PDF » et « Excel ». Disponible aussi pour une activité clôturée ou retirée. |
| Liste annuelle   | « Prévisions (PTA) » > PTA > « Exporter le PTA en CSV »               | Données du périmètre annuel approuvé, lisibles dans un tableur.                                                                          |
| Rapport annuel   | Même PTA > « Rapport de travail Excel » ou « Rapport de travail PDF » | Synthèse et activités du périmètre annuel.                                                                                               |
| Historique       | « Historique » > « Exporter le CSV », lorsque proposé                 | Événements accessibles selon le profil et le périmètre demandé.                                                                          |

Les exports reflètent les données au moment de leur génération. Les filtres de
la liste d’activités ne limitent pas à eux seuls l’export annuel du PTA. Vérifiez
le projet et l’année avant de diffuser le document. Les espaces de signature de
la fiche servent à la signature manuscrite ; ils ne constituent pas une signature
électronique. Les horodatages de la fiche utilisent l’heure de Porto-Novo.

> **Capture à insérer : GU-MET-12**
> Écran : dossier approuvé, utilisateur métier.
> État : flèche de « Fiche récapitulative » ouverte, choix PDF et Excel visibles.
> Légende : télécharger la fiche au format souhaité.

## 12. Résoudre les difficultés courantes

| Situation                                         | Que faire ?                                                                                                                                 |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Un champ est signalé en rouge                     | Lisez son message, corrigez la valeur et soumettez à nouveau. Les messages ne s’effacent pas pendant la saisie.                             |
| Le total du budget ou des pondérations est refusé | Comparez les tâches avec l’activité, puis les sous-tâches avec leur tâche. À la soumission, les sommes doivent être exactes.                |
| Un PTA manque                                     | Demandez au Superviseur ou au Validateur de créer le PTA du même projet pour l’année indiquée, puis recommencez.                            |
| Une action n’apparaît pas ou est bloquée          | Vérifiez votre rôle, votre affectation, l’état du dossier et les demandes en cours. Un autre utilisateur peut avoir déjà pris une décision. |
| Une demande a été retournée                       | Lisez le motif dans le dossier. Corrigez la programmation ou déposez une nouvelle demande financière selon le parcours concerné.            |
| Une réponse d’enregistrement est incertaine       | Vérifiez d’abord l’état et l’historique du dossier. Utilisez l’action de vérification proposée avant toute nouvelle demande.                |
| L’accès est expiré ou refusé                      | Reconnectez-vous. Si le refus persiste, demandez à l’Admin de vérifier le compte et aux responsables métier de vérifier les affectations.   |
| Un email n’arrive pas                             | Vérifiez l’adresse et les courriers indésirables. Pour une demande métier, consultez aussi les notifications et le dossier dans SIGRE.      |

Pour solliciter l’assistance, indiquez la page, la référence de l’activité ou de
la demande, l’action tentée, l’heure et le message affiché. Une capture peut aider,
à condition de masquer les informations personnelles. Ne communiquez jamais
votre mot de passe, votre code de vérification ou un lien d’activation.

## 13. Préparer les captures du guide

Les 17 emplacements ci-dessus sont à compléter : GU-COM-01 à GU-COM-03,
GU-ADM-01 à GU-ADM-02 et GU-MET-01 à GU-MET-12. Ils couvrent les écrans communs,
l’administration et les parcours métier.

Utilisez des comptes et dossiers de démonstration sur un environnement autorisé.
Montrez seulement la zone utile, conservez les libellés lisibles et masquez les
coordonnées personnelles, liens d’accès et codes. Insérez chaque image à son
emplacement, avec la légende prévue, puis vérifiez que le rôle, l’état et les
actions visibles correspondent à la procédure. Aucune capture n’est encore
incluse dans cette version.
