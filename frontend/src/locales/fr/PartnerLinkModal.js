import LocalizedStrings from 'react-localization'

export const strings = new LocalizedStrings({
  fr: {
    title: 'Associer un partenaire',
    cancel: 'Annuler',
    partner: 'Partenaire',
    choose: 'Sélectionner un partenaire',
    search: 'Rechercher un partenaire',
    loading: 'Chargement des partenaires…',
    loadFailed: 'Les partenaires n’ont pas pu être chargés.',
    empty: 'Aucun partenaire disponible.',
    noMatches: 'Aucun partenaire ne correspond à votre recherche.',
    scope:
      'Cet utilisateur pourra consulter uniquement les activités approuvées et les documents de ce partenaire.',
    associate: 'Associer le partenaire',
    confirmTitle: 'Confirmer l’association',
    confirmTarget: 'Associer {user} au partenaire {partner} ?',
    irreversible:
      'Une fois confirmée, cette association ne pourra plus être modifiée.',
    saveFailed: 'L’association n’a pas pu être confirmée. Réessayez.',
  },
})
strings.setLanguage('fr')
