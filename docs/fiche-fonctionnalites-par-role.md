# Fiche des fonctionnalités par rôle

Mise à jour phase 3 (28 décembre 2026) : toutes les pièces jointes sont limitées
à 30 Mio par fichier. Les comptes, accès portail et actions de partage Partenaire
sont désactivés. Les organismes du catalogue « Partenaires » et leurs Projets
restent utilisables. Les éventuelles descriptions du portail ci-dessous sont
historiques, pas des fonctions actuellement disponibles.

**Public : équipe métier - Version du 8 décembre 2026.**

Cette fiche explique ce que chaque utilisateur interne peut faire dans SIGRE et à quel moment. Les noms entre guillemets reprennent les libellés de l’application. Elle présente les responsabilités, les conditions d’accès et les parcours nécessaires à leur compréhension, sans document complémentaire.

## Contexte et vocabulaire

SIGRE est une application de planification et de suivi d’activités : elle relie la programmation annuelle, la réalisation des travaux, les autorisations financières et les déclarations de règlement. Elle conserve les responsabilités, les décisions et les corrections. Elle n’effectue aucun paiement ni virement bancaire.

Le périmètre présenté comprend quatre profils internes : **Agent de saisie**, **Agent superviseur et prévalidateur**, **Validateur définitif** et **Admin technique**. Chaque compte possède un seul rôle. « Agent », « Superviseur » et « Validateur » désignent respectivement les trois premiers profils. Les noms entre guillemets sont des libellés de l’application ; les exemples chiffrés sont illustratifs.

L’organisation des dossiers est la suivante : **organisme de soutien → projet → PTA annuel → activité → tâche → sous-tâche éventuelle**.

| Terme                | Sens dans SIGRE                                                                                                                                                                            |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Organisme de soutien | Organisation externe qui soutient les projets, enregistrée dans « Partenaires ». Il s’agit d’une donnée de référence, distincte d’un compte utilisateur.                                   |
| Projet               | Ensemble d’activités rattaché définitivement à un seul organisme ; il peut couvrir plusieurs années. Un organisme a au plus un projet actif.                                               |
| PTA                  | « Planification des activités sur l’année » : ensemble annuel de planification d’un projet. Il existe un seul PTA par projet et année civile.                                              |
| Activité             | Dossier auquel sont rattachés la programmation, les Agents responsables, les demandes, les décisions et les pièces justificatives.                                                         |
| Tâche et sous-tâche  | Travaux prévus dans une activité. Une tâche peut être divisée en un seul niveau de sous-tâches ; celles-ci n’ont pas de circuit d’autorisation distinct.                                   |
| Affectation          | Désignation d’un Agent responsable. Plusieurs Agents peuvent partager cette responsabilité ; au moins un doit être conservé lors d’une réaffectation.                                      |
| Brief                | Première description créée par un Superviseur ou un Validateur : intitulé et Agents responsables, avec instructions et dates facultatives. Les Agents complètent ensuite la programmation. |
| Version soumise      | Copie des informations au moment de la soumission, conservée sans modification pour permettre leur examen et garder la trace des décisions.                                                |
| Version approuvée    | Programmation autorisée après prévalidation et validation définitive. Une proposition de modification ne la remplace qu’après son approbation.                                             |
| Prévalidation        | Premier contrôle effectué par un Superviseur éligible. Elle ne remplace pas la décision du Validateur définitif.                                                                           |
| Retour en correction | Décision motivée demandant aux Agents de reprendre le dossier ; la nouvelle soumission repasse les deux contrôles.                                                                         |
| Décaissement         | Autorisation administrative d’un montant fondé sur les dépenses finales enregistrées. Ce n’est pas une preuve de paiement.                                                                 |
| Virement             | Autorisation distincte portant sur un décaissement approuvé. La confirmation du virement effectué déclare ensuite une opération réalisée hors de SIGRE.                                    |
| Reversement          | Déclaration du retour externe des fonds non utilisés, pour le montant exact calculé par SIGRE.                                                                                             |
| F CFA                | Affichage des montants en francs CFA, devise XOF. Les montants sont des entiers exacts, sans décimales ; une valeur absente n’est pas zéro.                                                |

## Se repérer dans SIGRE

Le **PTA**, « Planification des activités sur l’année », rassemble les activités d’un projet pour une année. Une activité contient des **Tâches**, qui peuvent être divisées en **Sous-tâches**. La **Catégorie** indique le type de tâche. La **Pondération** indique la part de chaque tâche dans l’avancement de l’activité.

Par exemple, si deux tâches pèsent chacune 50 %, terminer l’une des deux fait avancer l’activité à 50 %. Cela ne signifie pas que la moitié du budget a été dépensée. L’avancement, les dépenses et les validations sont suivis séparément.

| Espace ou rubrique           | À quoi sert-il ?                                                                              |
| ---------------------------- | --------------------------------------------------------------------------------------------- |
| « Tableau de bord »          | Lire les indicateurs et repérer les activités qui demandent une attention.                    |
| « Prévisions (PTA) »         | Consulter les PTA, préparer la programmation et suivre son examen.                            |
| « Réalisation »              | Suivre les activités approuvées, leur avancement et leur situation financière.                |
| « Programmation »            | Lire ou compléter les dates, tâches, budgets et responsables d’une activité selon ses droits. |
| « Finance »                  | Suivre les demandes, autorisations et déclarations de règlement de l’activité.                |
| « Pièces justificatives »    | Consulter les documents joints à l’activité et, selon son rôle, en ajouter ou en retirer.     |
| « Historique » de l’activité | Comprendre les actions, décisions et corrections concernant cette activité.                   |
| « Mon profil »               | Consulter son identité et mettre à jour ses prénoms et son nom.                               |

Les trois profils métier accèdent aux écrans de programmation et de réalisation. L’Admin technique travaille dans « Utilisateurs » et « Historique » global. Les actions proposées dépendent aussi de l’état du dossier : voir une activité ne signifie pas pouvoir la modifier.

### Retrouver les activités et les actions à traiter

Dans « Prévisions (PTA) », les vues « Tableau » et « Calendrier » permettent de consulter les activités en liste ou selon leurs dates. La recherche par intitulé ou référence et les « Filtres » permettent de retrouver les dossiers selon les critères proposés dans chaque écran. Le filtre « Agent », lorsqu’il est proposé, permet de cibler les activités affectées à la personne sélectionnée. Ces choix d’affichage ne donnent aucun droit supplémentaire.

Sur le « Tableau de bord », « À votre attention » signale les actions à traiter selon son rôle : compléter un brouillon, répondre à une correction, examiner une demande ou renseigner un reversement. L’utilisateur ouvre ensuite le dossier concerné ; les conditions habituelles restent applicables.

### Comprendre les indicateurs du « Tableau de bord »

Les indicateurs portent sur l’ensemble du PTA sélectionné, à partir de la programmation approuvée. Les filtres et la pagination des listes ne changent pas ces totaux.

| Indicateur               | Comment le lire ?                                                                                                                                                              |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| « Exécution physique »   | Nombre d’activités clôturées divisé par le nombre d’activités approuvées. Par exemple, 2 activités clôturées sur 10 donnent 20 %, même si d’autres tâches sont déjà en cours.  |
| « Exécution financière » | Dépenses finales des activités clôturées divisées par le budget approuvé du PTA. Par exemple, 200 000 F CFA de dépenses clôturées pour 1 000 000 F CFA de budget donnent 20 %. |

L’« Exécution physique » du PTA et l’avancement pondéré des tâches d’une activité mesurent donc deux choses différentes. Les activités retirées sont exclues des indicateurs. Une activité couvrant plusieurs années figure dans chaque PTA concerné, avec son budget et ses dépenses complets. L’indication pluriannuelle avertit que l’addition des totaux annuels peut compter plusieurs fois ces montants ; les totaux du projet ne comptent l’activité qu’une fois.

Si le nombre d’activités ou le budget servant de base au calcul est nul, le tableau de bord affiche « 0 % » par convention : aucun taux ne peut alors être calculé. Un « - » dans le suivi financier signifie que l’information est absente ou non confirmée ; il ne signifie pas zéro dépense. Cette présentation ne transforme pas les données inconnues en zéros dans les exports.

### Lire les étapes d’un dossier

| Situation                                                                                         | Signification et suite du travail                                                                                                  |
| ------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| « Brouillon »                                                                                     | Programmation en préparation ; les Agents affectés complètent puis soumettent.                                                     |
| « Soumise pour prévalidation »                                                                    | Un Superviseur éligible examine la version soumise.                                                                                |
| « Validation définitive attendue »                                                                | La prévalidation est acquise ; un Validateur distinct et éligible doit décider.                                                    |
| « Correction demandée par le Superviseur » ou « Correction demandée par le Validateur définitif » | Les Agents reprennent le dossier et le soumettent de nouveau.                                                                      |
| « Validée définitivement »                                                                        | Programmation approuvée ; la réalisation reste soumise aux dates prévues et aux éventuelles suspensions.                           |
| « Modification en préparation »                                                                   | Une proposition distincte est préparée ; la réalisation reste possible sur la version approuvée, sous réserve des autres blocages. |
| « Clôturée »                                                                                      | Travaux et règlement terminés ; aucune réouverture.                                                                                |
| « Retirée »                                                                                       | Retrait définitivement approuvé ; l’activité sort des indicateurs courants et ne peut pas être restaurée.                          |

Les étapes de programmation, l’avancement physique et la situation financière sont distincts. La fin des travaux ne valide pas les dépenses. La validation de la réalisation résulte de l’approbation définitive du décaissement ou de la déclaration sans dépense ; la clôture exige encore toutes les conditions de règlement. Aucun utilisateur ne choisit librement un statut.

## 1. Agent de saisie

### Sa mission

L’Agent prépare les activités dont il est responsable, renseigne leur réalisation et suit leur règlement jusqu’à la clôture. Il agit sur les activités auxquelles il est affecté. Il peut consulter les autres activités soumises, mais ne peut pas les modifier.

### Préparer une activité dans « Prévisions (PTA) »

L’Agent ouvre un PTA existant et utilise « Ajouter une activité au PTA ». Il peut commencer par l’intitulé, puis « Enregistrer le brouillon » et revenir le compléter. Lorsqu’il crée lui-même une activité, il en devient automatiquement responsable.

Dans la programmation, il peut :

- renseigner l’intitulé, l’objet, les dates prévues et le montant prévu de l’activité ;
- « Ajouter une tâche », choisir sa « Catégorie » ou créer une catégorie, puis renseigner son montant, ses dates et sa « Pondération » ;
- « Ajouter une sous-tâche » et répartir le montant et la pondération de la tâche entre ses sous-tâches ;
- modifier les éléments encore en préparation et retirer les éléments de brouillon autorisés ;
- « Ajouter une pièce » depuis les « Pièces justificatives » ;
- soumettre l’activité pour prévalidation lorsque les informations requises sont complètes.

Avant soumission, les montants des tâches doivent correspondre exactement au montant de l’activité et leurs pondérations totaliser 100 %. La même règle s’applique aux sous-tâches de chaque tâche. Les dates d’une tâche restent dans celles de l’activité ; celles d’une sous-tâche restent dans celles de sa tâche. Une pièce justificative n’est jamais obligatoire pour soumettre.

À la création, le début prévu de l’activité doit appartenir à l’année du PTA. Après un transfert approuvé, le début historique conservé peut précéder cette année. Sa fin peut se situer l’année suivante ou plus tard, mais jamais avant le début. Les sous-tâches héritent de la catégorie de leur tâche et ne peuvent pas être divisées à leur tour en sous-tâches. Une tâche dont la réalisation a déjà été saisie directement ne peut plus recevoir de sous-tâches.

Une tâche ou sous-tâche ne peut être enregistrée que si elle possède un nom et un montant entier positif ou nul. En brouillon, catégorie, dates et pondération peuvent rester à compléter ; les répartitions ne doivent jamais dépasser le montant ni les 100 % du parent. À la soumission, les catégories et dates sont obligatoires et les pondérations sont des pourcentages entiers positifs. Une tâche déjà incluse dans une version soumise ne peut plus être retirée comme un simple élément de brouillon.

Chaque activité suit sa propre prévalidation puis sa validation définitive : il n’existe pas de validation globale du PTA.

Un brouillon initial est visible uniquement par son créateur et les Agents affectés. Un Superviseur ou un Validateur qui a créé le brief conserve aussi l’accès à ce brouillon.

### Répondre à une demande de correction

L’Agent lit le motif indiqué dans « Correction demandée par le Superviseur » ou « Correction demandée par le Validateur définitif ». Il reprend la programmation puis la soumet à nouveau. Les deux contrôles recommencent, même lorsque le retour vient du Validateur définitif. Si les valeurs étaient déjà correctes, la nouvelle soumission peut conserver ces valeurs ; le retour et les décisions précédentes restent dans l’historique.

### Modifier, retirer ou transférer une activité approuvée

Avec « Demander une modification », l’Agent prépare une nouvelle programmation sans effacer celle qui a été approuvée. Le brouillon laisse la réalisation possible sur la version approuvée, sous réserve des autres blocages. La soumission de la modification suspend la réalisation pendant son examen. La modification doit être réelle et suivre les deux contrôles. « Annuler la modification », avec un motif, permet de revenir aux informations approuvées tout en conservant l’historique.

Il faut résoudre toute modification en cours avant de demander un retrait ou un transfert. La demande suspend l’activité ; son PTA d’origine reste effectif jusqu’à l’approbation du transfert.

« Demander un retrait » concerne une activité approuvée sans réalisation physique ou financière, même à zéro, et sans traitement financier. Le retrait approuvé est définitif ; l’historique reste consultable.

« Demander un transfert » reste possible après démarrage. L’Agent choisit un PTA existant d’une année ultérieure du même projet, indique un motif et saisit les nouvelles dates avant examen. Tant qu’aucune réalisation n’existe, il peut changer le début de l’activité ; sinon ce début est conservé. Les éléments terminés gardent leurs dates. Les éléments commencés mais non terminés gardent leur début et reçoivent une nouvelle fin. Les périodes restent emboîtées et chaque année couverte doit disposer de son PTA. Aucune date n’est proposée automatiquement.

Les deux demandes passent par le Superviseur puis le Validateur et peuvent être annulées avec un motif en attente. Pendant l’examen du transfert, les traitements financiers sont suspendus. Un avertissement informe l’Agent que les demandes financières encore en attente seront annulées à l’approbation finale ; il pourra les refaire après le transfert. Les autorisations déjà approuvées, les réalisations, les montants et l’historique sont conservés. Après approbation, l’Agent peut reprendre les modifications ordinaires par le parcours de modification contrôlée.

### Renseigner la réalisation

Depuis « Réalisation », l’Agent ouvre une activité approuvée et utilise « Renseigner » pour saisir l’avancement et les dépenses. La date de début prévue doit être atteinte. Le premier enregistrement marque le démarrage : il n’y a pas d’étape séparée de démarrage.

Pour une tâche sans sous-tâches, il renseigne directement son avancement. Pour une tâche avec sous-tâches, il renseigne leur avancement ; SIGRE calcule celui de la tâche avec leurs pondérations. Les pourcentages saisis sont des entiers de 0 à 100 ; une sous-tâche peut être partiellement réalisée. Les dépenses sont saisies sur la tâche, ou sur ses sous-tâches lorsqu’elles existent. Une correction de dépense doit être motivée et reste dans l’historique.

**Une activité à 100 % n’est pas encore clôturée.** Il faut aussi renseigner toutes les dépenses finales et terminer le parcours financier. En l’absence de dépense, l’Agent saisit explicitement zéro ; un champ non renseigné n’est pas un zéro.

### Suivre les demandes et le règlement dans « Finance »

| Étape                                         | Ce que fait l’Agent                                                                   | Condition principale                                                                                             |
| --------------------------------------------- | ------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| « Financement complémentaire », si nécessaire | Demander une modification du budget, puis « Demander le financement complémentaire ». | Les deux autorisations sont distinctes et nécessaires avant la reprise. SIGRE calcule le complément.             |
| « Demande de décaissement »                   | Saisir le montant demandé, avec une observation et un fichier facultatifs.            | Toutes les tâches sont terminées et les dépenses finales renseignées. Le montant reste dans le solde disponible. |
| « Demande de virement »                       | Demander un virement sur un décaissement approuvé.                                    | Nouvelle prévalidation, puis nouvelle autorisation définitive.                                                   |
| « Confirmer le virement effectué »            | Déclarer le montant exact approuvé, la date effective et, si utile, une note.         | Le virement a été effectué en dehors de SIGRE.                                                                   |
| « Demander un reversement »                   | Soumettre le montant calculé, avec une observation et une pièce facultatives.         | Décaissements et virements entièrement rapprochés ; montant positif restant à reverser.                          |
| « Enregistrer le reversement »                | Déclarer en une fois le montant exact des fonds non utilisés, avec sa date.           | Demande prévalidée par le Superviseur puis approuvée par un Validateur distinct.                                 |
| « Clôturer l’activité »                       | Confirmer que les travaux et le règlement sont terminés.                              | Toutes les conditions sont remplies ; aucune validation supplémentaire n’est demandée.                           |

Exemple : un budget passe de 100 000 à 120 000 F CFA. Le financement complémentaire à autoriser est de 20 000 F CFA. L’approbation du nouveau budget ne suffit pas à elle seule pour reprendre les travaux.

Chaque augmentation de budget conserve son besoin de financement : passer de 100 000 à 120 000, puis à 150 000 F CFA nécessite des compléments de 20 000 et 30 000 F CFA. Une diminution ultérieure, un retour ou une annulation ne supprime pas une obligation existante. Les travaux n’ont pas besoin d’être terminés pour demander un complément lié à une augmentation approuvée.

Le reversement dû est la différence positive entre le montant approuvé de l’activité et ses dépenses finales ; si la différence est nulle ou négative, aucun reversement n’est requis. Par exemple, 100 000 F CFA approuvés et 80 000 F CFA dépensés donnent 20 000 F CFA à reverser. Le reversement se demande puis se déclare en une fois, après règlement complet des décaissements et virements. Il ne peut être fractionné ni réaffecté à une autre activité. La demande en attente peut être annulée avec un motif ; après retour, une nouvelle demande est nécessaire. La date déclarée ne peut précéder l’approbation ni le virement confirmé, ni être future. La demande, les deux contrôles et la déclaration restent possibles après clôture de l’activité ou du projet : le reversement ne bloque pas la clôture.

Les demandes de décaissement et de virement peuvent être partielles. Une seule demande de chaque type peut être en cours d’examen à la fois. Avant la clôture, tous les montants doivent se rejoindre : les décaissements approuvés couvrent les dépenses finales, et les virements approuvés puis confirmés couvrent la somme payable. Après une correction des dépenses approuvée, cette somme est plafonnée aux dépenses corrigées ; les anciens montants autorisés restent dans l’historique.

Les demandes de décaissement et de virement ne s’enregistrent pas en brouillon : leur soumission lance immédiatement l’examen. Une demande envoyée ne se modifie plus. Après un retour, l’Agent prépare une nouvelle demande qui repasse les deux contrôles. Il peut annuler une demande encore en attente avec un motif. Une autorisation déjà accordée n’est pas effacée par le retour d’une demande suivante.

Pendant l’examen d’une demande financière, la programmation et les dépenses qui lui servent de base ne peuvent plus être modifiées. Un retour ou une annulation permet les corrections encore autorisées ; il n’efface jamais une approbation précédente. En particulier, après approbation du décaissement, le budget et les dépenses restent figés, même si une demande de virement est ensuite retournée.

La date ou la note d’un virement effectué peut être corrigée avec un motif avant le reversement ou la clôture. La date ou la note du reversement peut être corrigée avec un motif, y compris après la clôture. Ces corrections ne changent pas les montants approuvés.

### Corriger des dépenses déjà autorisées

Avant tout virement confirmé et avant clôture, « Demander une modification » permet une « Correction des dépenses » lorsqu’un décaissement est déjà approuvé et que les dépenses effectives ne sont pas déjà ramenées à zéro. Aucune autre modification ne doit être en cours. L’Agent renseigne un motif et les nouveaux montants des tâches ou sous-tâches ; leur total ne peut pas augmenter. Le brouillon conserve les dépenses en vigueur. Les décaissements encore en examen doivent être traités ou annulés avant soumission.

La soumission annule les virements non effectués, même approuvés, et suspend le traitement pendant les deux contrôles. L’Agent voit cet avertissement avant de soumettre. Après approbation, les nouveaux montants deviennent effectifs et limitent les sommes payables ; il faut refaire les demandes de virement si le total corrigé reste positif. Si la correction approuvée ramène ce total à zéro, aucun nouveau virement ni déclaration sans dépense supplémentaire n’est requis pour clôturer, sous réserve des autres conditions. Les décisions précédentes restent conservées. Un retour ou une annulation de la correction ne réactive pas les virements annulés.

### Cas d’une activité sans dépense

En dehors du cas d’une correction des dépenses à zéro déjà approuvée, lorsque toutes les tâches sont terminées avec zéro dépense, l’Agent soumet une « Déclaration sans dépense » en expliquant le motif. Après prévalidation et validation définitive, il peut clôturer l’activité sans créer de décaissement, de virement ou de reversement artificiel. Dès sa soumission, puis pendant sa prévalidation et après son approbation, cette déclaration bloque les modifications de programmation et de réalisation. L’Agent peut annuler une déclaration encore en attente avec un motif ; un retour permet les corrections autorisées, puis une nouvelle déclaration.

### Ses limites

L’Agent ne crée pas de PTA ou de projet, ne choisit pas les responsables et ne valide pas les demandes. Il ne peut pas reprendre une activité clôturée, restaurer une activité retirée ou changer librement son statut. Son affectation ne lui permet pas de contourner un blocage financier ou une modification en cours.

## 2. Agent superviseur et prévalidateur

### Sa mission

Le Superviseur organise la préparation et effectue le premier contrôle. Il peut préparer le cadre de travail, confier une activité à des Agents et retourner un dossier pour correction. Il ne saisit pas la réalisation à leur place.

### Organiser la programmation

Dans « Prévisions (PTA) », il peut créer un PTA pour un projet actif et une année, puis modifier son nom ou sa description. L’année et le projet restent fixes.

Il peut créer une activité avec un intitulé et au moins un Agent responsable. Les instructions et les dates peuvent être complétées dès cette création. Les Agents affectés prennent ensuite en charge les tâches, le budget et la soumission.

Avec « Modifier les responsables », il ajoute ou retire des Agents, en gardant au moins un responsable. Les activités clôturées ou retirées ne peuvent plus être réaffectées. Les nouveaux Agents affectés sont informés. Pour un brouillon initial, il ne peut consulter que les briefs qu’il a lui-même créés ; le seul titre de Superviseur ne donne pas accès aux brouillons des autres créateurs.

### Prévalider ou demander une correction

| Dossier présenté                                                                   | Intervention du Superviseur                                                                   |
| ---------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| Programmation initiale                                                             | Examiner les informations soumises, prévalider ou retourner avec un motif.                    |
| Modification de programmation                                                      | Examiner les changements proposés et leur justification.                                      |
| « Correction des dépenses »                                                        | Examiner les anciens et nouveaux montants et le motif, puis prévalider ou retourner.          |
| Retrait ou transfert annuel                                                        | Examiner la demande avant la décision définitive.                                             |
| « Financement complémentaire »                                                     | « Prévalider le complément » ou « Retourner le complément ».                                  |
| « Demande de décaissement », « Demande de virement » et « Demande de reversement » | « Prévalider » ou « Retourner en correction ». Le reversement reste examinable après clôture. |
| « Déclaration sans dépense »                                                       | Vérifier le dossier et le motif, puis prévalider ou retourner.                                |

Une prévalidation transmet le dossier à un Validateur définitif éligible. Un retour demande aux Agents de reprendre le dossier. Le motif du retour reste consultable.

### Consulter et documenter

Le Superviseur suit les indicateurs, les réalisations, les finances et l’« Historique » de chaque activité accessible. Il peut ajouter des « Pièces justificatives », les télécharger, consulter les images et produire les exports métier.

### Ses limites

Il ne valide pas définitivement, ne crée pas les catégories de tâches, ne modifie pas le contenu d’une activité à la place de l’Agent et ne déclare pas les mouvements financiers. Il ne retire pas de pièce justificative, même une pièce qu’il a ajoutée. Il n’administre pas les comptes et n’accède pas à l’« Historique » global.

## 3. Validateur définitif

### Sa mission

Le Validateur définitif prend la décision finale après prévalidation. Il gère également les organismes et les projets, et dispose de responsabilités particulières sur les pièces justificatives et l’historique métier.

### Préparer les projets et les PTA

Dans « Partenaires », il peut créer un organisme et modifier son nom ou sa description. Dans « Projets », il peut créer un projet et modifier son nom. Un organisme ne peut avoir qu’un seul projet actif ; le rattachement d’un projet ne se change pas.

Il peut clôturer un projet vide ou dont toutes les activités sont clôturées ou retirées. Un projet clôturé reste consultable et ne peut pas être rouvert.

Dans « Prévisions (PTA) », il peut créer un PTA, modifier son nom ou sa description, créer un brief d’activité avec au moins un Agent et « Modifier les responsables ». Les activités clôturées ou retirées ne peuvent plus être réaffectées. Il peut aussi créer des catégories de tâches. Comme le Superviseur, il confie la préparation détaillée et la soumission aux Agents affectés.

### Prendre la décision finale

Après prévalidation par une autre personne, il peut approuver ou retourner avec un motif :

- la programmation initiale et ses modifications ;
- les demandes de retrait et de transfert annuel ;
- le « Financement complémentaire » ;
- les demandes de « Décaissement », de « Virement » et de « Reversement », ce dernier restant examinable après clôture ;
- la « Correction des dépenses » avant tout virement confirmé ;
- la « Déclaration sans dépense ».

Le retour va directement aux Agents responsables. Une nouvelle soumission doit repasser par le Superviseur puis par le Validateur définitif. Une approbation conserve la version examinée et sa décision ; elle ne peut pas être réécrite.

### Désigner les destinataires des courriels

Dans « Projets », le Validateur configure les « Superviseurs du projet », choisit le « Superviseur destinataire des courriels » et le « Validateur destinataire des emails - tous les projets ». Le choix du Validateur destinataire s’applique à tous les projets. Ces réglages désignent les destinataires des récapitulatifs ; recevoir un courriel ne donne aucun droit supplémentaire sur les dossiers.

### Gérer les pièces et suivre les décisions

Dans « Pièces justificatives », il peut ajouter un document et retirer une pièce avec un motif, y compris après clôture. Le retrait conserve l’historique et bloque les nouveaux téléchargements et aperçus.

Il accède à l’« Historique » global regroupé par dossier : PTA, activité ou demande financière. Il peut ouvrir les événements d’un dossier, distinguer son état actuel de ses décisions passées, filtrer et exporter les informations accessibles. Il dispose aussi des consultations et exports métier communs aux trois profils métier.

### Ses limites

Le Validateur ne peut pas sauter la prévalidation, saisir l’exécution à la place d’un Agent, déclarer un virement ou clôturer lui-même une activité. Il n’administre pas les comptes. La clôture d’un **projet** relève de lui ; la clôture d’une **activité** relève de l’Agent affecté après règlement complet.

## 4. Admin technique

### Sa mission

L’Admin technique gère l’accès à SIGRE et consulte la traçabilité globale. Il ne prépare ni ne valide les activités et n’intervient pas dans leur réalisation ou leur règlement.

### Gérer « Utilisateurs »

| Fonction                   | Utilisation                                                                                                                    |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| « Inviter un utilisateur » | Renseigner l’identité, l’adresse email et le profil autorisé. L’utilisateur définit ensuite son mot de passe par l’invitation. |
| Rechercher et filtrer      | Retrouver les utilisateurs et suivre les invitations.                                                                          |
| « Renvoyer »               | Renouveler une invitation encore éligible ; l’ancien lien devient inutilisable.                                                |
| « Révoquer »               | Annuler définitivement une invitation encore en attente.                                                                       |
| Modification du rôle       | La modification du profil d’un compte existant est désactivée. Le rôle initial est choisi lors de l’invitation.                |
| « Désactiver »             | Retirer l’accès à un compte ordinaire actif tout en conservant son historique.                                                 |

Les affectations actives doivent être résolues avant une désactivation. Cette action met fin aux sessions concernées. L’Admin ne peut pas utiliser ces actions sur son propre compte ni administrer ainsi les comptes techniques. Les invitations présentées ici concernent les trois profils métier ; ce parcours ne crée pas de compte technique supplémentaire. La réactivation et la réinvitation d’un compte désactivé ne sont pas proposées.

### Consulter « Historique »

L’Admin consulte, filtre et exporte les événements métier exposés, y compris ceux de gestion des accès. Cet écran donne une traçabilité ; il ne lui donne pas le droit d’ouvrir les espaces de préparation, de réalisation ou les pièces d’une activité pour agir à la place d’un utilisateur.

## Règles communes à connaître

### Un contrôle indépendant

Le Superviseur et le Validateur définitif sont deux personnes distinctes. Une personne ayant soumis ou modifié le contenu d’une activité ne peut pas ensuite contrôler cette activité, même si son rôle change. Pour les demandes financières, avoir participé à la réalisation empêche également de contrôler la demande.

Le demandeur d’une autorisation financière ne peut pas la contrôler lui-même. Les contrôles ne sont pas réservés à une personne nommément affectée : un Superviseur éligible, puis un Validateur éligible distinct interviennent. Une décision valablement prise reste conservée même si son auteur change de rôle ou quitte ses fonctions.

Créer uniquement le brief en tant que Superviseur ou Validateur n’empêche pas d’effectuer ensuite son contrôle habituel. En revanche, si aucun contrôleur n’est éligible, SIGRE ne permet pas de sauter l’étape.

### Documents et exports métier

Les trois profils métier peuvent consulter les documents des activités auxquelles ils ont accès, télécharger leur « Fiche récapitulative » dès qu’une programmation approuvée existe, exporter le PTA en CSV et produire les rapports annuels Excel/PDF. La fiche reste disponible après clôture ou retrait.

Les pièces sont facultatives, au format PDF, JPEG ou PNG, dans la limite de 30 Mio. Les images peuvent être prévisualisées ; les PDF se téléchargent. Un Agent affecté peut retirer uniquement ses propres pièces avant clôture, avec un motif. Le Validateur peut retirer toute pièce. Un retrait conserve l’historique mais empêche tout nouveau téléchargement et tout aperçu. Une correction consiste à ajouter un nouveau fichier lié à la pièce retirée ; elle ne réécrit pas l’ancien fichier. Les copies déjà téléchargées ne peuvent pas être rappelées.

Un clic sur « Fiche récapitulative » télécharge le PDF ; la flèche adjacente permet de choisir PDF ou Excel. La fiche est produite à la demande avec la programmation approuvée, les tâches, la réalisation, le règlement, la chronologie, les références des pièces et la date de génération. Les rapports annuels montrent la situation courante, sans reconstitution à une date passée. L’« Historique » de l’activité explique les changements, leur auteur, leur date et les motifs disponibles ; l’« Historique » global reste réservé aux profils indiqués dans cette fiche.

Lorsqu’un Agent perd son affectation, il perd immédiatement ses droits de modification, de réalisation et de dépôt de pièces. Sur un brouillon initial, il perd aussi la lecture sauf s’il en est le créateur ; après soumission, la lecture reste possible. Les brouillons de modification gardent la visibilité de l’activité approuvée.

Les montants sont affichés en F CFA. Les rapports restent des documents de travail : une dépense inconnue n’est pas présentée comme une dépense nulle.

### Notifications et accès personnel

Les Agents sont informés de leurs nouvelles affectations, des retours pour correction et des validations finales. Une relance d’échéance peut être envoyée à partir de 21 jours avant la fin prévue, hors activités clôturées, retirées ou déjà échues. Les contrôleurs éligibles sont informés lorsqu’un dossier arrive à leur étape. Une notification ancienne peut rester visible après traitement ; elle n’autorise pas à prendre une seconde décision.

Chaque personne consulte uniquement ses notifications. L’Admin technique n’a pas de boîte générale de notifications. Chaque retour en correction produit un seul courriel : au soumissionnaire s’il est encore Agent actif et responsable, sinon à l’Agent actif dont l’affectation continue est la plus ancienne. Tous les Agents responsables actifs gardent leur notification dans l’application ; pour un reversement après clôture, les affectations au moment de la clôture sont retenues. Les approbations finales sont signalées dans l’application. Pour les contrôleurs, un récapitulatif remplace les courriels individuels d’examen. Les anciens courriels individuels ne sont pas renvoyés. Ce récapitulatif inclut les anciens dossiers encore en attente ; son traitement est prévu du lundi au vendredi à partir de 8 h, heure de Porto-Novo, pour les destinataires désignés et éligibles. L’envoi d’un email ne garantit pas sa réception.

Tous les utilisateurs disposent de « Mon profil », de la connexion par mot de passe et code reçu par email, et de la déconnexion. La récupération de mot de passe est disponible pour les comptes métier actifs ; elle n’est pas ouverte au compte technique. Aucun utilisateur ne peut changer lui-même son rôle.

### Conditions d’accès et de récupération

L’accès se fait sur invitation nominative, sans inscription publique. L’invitation est valable sept jours et ne sert qu’une fois. Seule une invitation courante, délivrée et non expirée permet l’activation. Après définition ou récupération du mot de passe, l’utilisateur doit se connecter : aucune session n’est ouverte automatiquement.

Le mot de passe comporte de 12 à 128 caractères, avec une majuscule, une minuscule, un chiffre et un symbole autre qu’un espace. Sa confirmation doit être identique. À la connexion, le code reçu par email est valable dix minutes : cinq essais sont permis, avec un verrouillage de dix minutes en cas d’épuisement. Il peut être renvoyé au plus trois fois, à au moins 60 secondes d’intervalle.

Le lien de récupération du mot de passe est valable dix minutes. Tant qu’une preuve valide existe, une nouvelle demande ne la remplace pas et ne prolonge pas sa durée. La réponse ne révèle pas si un compte existe ou si l’envoi a échoué. La récupération concerne les comptes métier actifs ; elle n’est pas ouverte au compte technique.

Plusieurs appareils peuvent avoir des sessions indépendantes. Chaque session expire au plus tard après 24 heures, et le délai d’inactivité maximal est également de 24 heures. Un rafraîchissement automatique ne prolonge pas l’activité de l’utilisateur. Un changement de mot de passe, de rôle ou de cycle de vie du compte invalide toutes ses sessions et ses codes de connexion en attente.

## Portée de ce document

Ce document contient le contexte, les responsabilités et les conditions nécessaires pour rédiger une documentation sur les quatre profils internes présentés. Il peut être lu et transmis séparément. Les exemples illustrent les règles ; ils ne décrivent pas des données réelles.

Les droits conditionnels doivent rester accompagnés de leurs conditions dans toute documentation dérivée : profil, affectation, visibilité du dossier, étape du traitement et indépendance du contrôleur. Une consultation ne vaut jamais autorisation de modifier. Les fonctions indiquées comme non ouvertes ne doivent pas être présentées comme disponibles. Ce document décrit le fonctionnement de l’application ; il ne constitue ni une preuve de recette ni une attestation de conformité ou de mise en production.
