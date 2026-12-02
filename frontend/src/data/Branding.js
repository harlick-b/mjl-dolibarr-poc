export const APP_NAME = 'SIGRE'
export const APP_FULL_NAME =
  'Système Informatique de Gestion des Ressources Extérieures'

export function appTitle(title) {
  return title ? `${title} — ${APP_NAME}` : APP_NAME
}
