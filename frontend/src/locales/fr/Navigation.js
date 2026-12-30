import LocalizedStrings from 'react-localization'
import { APP_NAME } from '@/data/Branding'
export const strings = new LocalizedStrings({
  fr: {
    close: 'Fermer',
    openMenu: 'Ouvrir le menu',
    unread: '{count} non lues',
    dashboard: 'Tableau de bord',
    planning: 'Prévisions (PTA)',
    execution: 'Réalisation',
    partners: 'Partenaires',
    projects: 'Projets',
    accounts: 'Administration',
    audit: 'Historique',
    notifications: 'Notifications',
    partner: 'Mes projets',
    exports: 'Exports',
    identity: 'Mon profil',
    workspace: 'Espace de travail',
    administration: 'Administration',
    partnerSpace: 'Espace Partenaire',
    readOnly: 'Lecture seule',
    brand: `${APP_NAME} - tableau de bord`,
  },
})
strings.setLanguage('fr')
