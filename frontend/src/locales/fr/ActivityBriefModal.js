import LocalizedStrings from 'react-localization'
export const strings = new LocalizedStrings({
  fr: {
    title: 'Créer une activité',
    name: 'Intitulé de l’activité',
    namePlaceholder: 'Ex. Organiser la concertation communale',
    description: 'Description / Instructions',
    descriptionPlaceholder: 'Précisez le résultat attendu…',
    start: 'Date de début',
    end: 'Date de fin',
    agents: 'Assigner à',
    chooseAgents: 'Sélectionner des Agents',
    search: 'Rechercher un Agent…',
    assignmentHelp: 'Au moins un Agent. Plusieurs sélections possibles.',
    help: 'Les Agents compléteront les tâches et le budget.',
    save: 'Créer l’activité',
    formCheck: 'Vérifiez les informations saisies.',
    nameRequired: 'Renseignez l’intitulé de l’activité.',
    dateOrder:
      'La date de fin doit être égale ou postérieure à la date de début.',
    agentsRequired: 'Sélectionnez au moins un Agent.',
    agentsLimit: 'Sélectionnez au maximum 100 Agents.',
    created: 'Activité créée.',
    retry: 'Vérifier l’enregistrement',
    cancel: 'Annuler',
    previous: 'Précédent',
    next: 'Suivant',
    none: 'Aucun Agent disponible.',
    unavailable: 'Les Agents ne peuvent pas être chargés.',
    error:
      'L’activité n’a pas pu être enregistrée. Votre saisie a été conservée.',
    assignmentError:
      'Un Agent sélectionné n’est plus disponible. Vérifiez les affectations.',
    uncertain:
      'La réponse du service n’a pas été reçue. Vérifiez l’enregistrement pour reprendre la même demande sans créer de doublon.',
  },
})
strings.setLanguage('fr')
