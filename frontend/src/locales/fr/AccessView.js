import LocalizedStrings from 'react-localization'

export const strings = new LocalizedStrings({
  fr: {
    waitingLogout: 'Se déconnecter',
    manageRole: 'Modifier le rôle',
    newRole: 'Nouveau rôle',
    chooseRole: 'Choisir un rôle',
    roleRequired: 'Choisissez un rôle.',
    roleUnchanged: 'Rôle inchangé.',
    roleChanged: 'Rôle modifié. Une nouvelle connexion est nécessaire.',
    roleExplanation:
      'Un changement de rôle ferme les sessions en cours. Une nouvelle connexion sera nécessaire.',
    applicationAccess: 'Accès à SIGRE',
    accessAllowed: 'Autorisé',
    accessDenied: 'Retiré',
    manageAccess: 'Modifier l’accès',
    accessChanged: 'Accès à SIGRE modifié.',
    waitingTitle: 'Votre accès est en préparation',
    waitingMessage:
      'Votre compte est activé. Un administrateur doit encore vous attribuer un rôle.',
    noRole: 'Aucun rôle attribué',
    allowAccess: 'Autoriser l’accès à SIGRE',
    accessExplanation:
      'Un retrait d’accès ferme les sessions en cours. Le compte et son historique sont conservés.',
    keycloakManaged: 'Géré par la DSI',

    noMatches: 'Aucun élément ne correspond à votre recherche.',
    selectPartner: 'Sélectionner un Partenaire',
    usersLoading: 'Chargement des utilisateurs',
    invitationsTitle: 'Invitations',
    usersFilters: 'Filtrer les utilisateurs',
    userName: 'Nom',
    userScope: 'Rattachement',
    partnerScope: 'Partenaire',
    adminListLoading: 'Chargement de la liste',
    listUnavailable: 'Liste indisponible',
    listRetryPrompt:
      'Les données n’ont pas pu être chargées. Réessayez pour consulter la liste. Une invitation déjà envoyée reste valable.',
    listRetry: 'Actualiser',
    nameValidation:
      'Renseignez le prénom et le nom de famille, avec 200 caractères au total maximum.',
    firstName: 'Prénom',
    lastName: 'Nom de famille',
    userSearchPlaceholder: 'Rechercher un utilisateur…',
    roleFilter: 'Rôle',
    allRoles: 'Tous les rôles',
    searchCriterion: 'Recherche : {query}',
    resetFilters: 'Réinitialiser',
    userCount: '{count} utilisateur',
    usersCount: '{count} utilisateurs',
  },
})
strings.setLanguage('fr')
