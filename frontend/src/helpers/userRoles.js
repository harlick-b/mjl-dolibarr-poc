import { Urls } from '@/data/Urls'
import { strings } from '@/locales/fr/Navigation'

// Page visibility only. Server role/resource/state guards remain authoritative.
const roles = {
  GARDE_DES_SCEAUX: {
    label: 'Garde des Sceaux',
    home: Urls.dashboard,
    capabilities: ['business', 'dashboard', 'accounts', 'audit', 'catalog'],
  },
  OBSERVATEUR: {
    label: 'Observateur',
    home: Urls.dashboard,
    capabilities: ['business', 'dashboard', 'audit', 'catalog'],
  },
  PARTENAIRE: {
    label: 'Partenaire technique et financier',
    home: Urls.partner,
    capabilities: ['partner', 'partnerExport'],
  },
  ADMIN_PLATEFORME: {
    label: 'Admin technique',
    home: Urls.accessUsers,
    capabilities: ['accounts', 'audit'],
  },
  AGENT_SAISIE: {
    label: 'Agent de saisie',
    home: Urls.dashboard,
    capabilities: ['business', 'notifications'],
  },
  AGENT_VERIFICATEUR: {
    label: 'Agent superviseur et prévalidateur',
    home: Urls.dashboard,
    capabilities: ['business', 'notifications', 'ptaManagement'],
  },
  VALIDATEUR_DEFINITIF: {
    label: 'Validateur définitif',
    home: Urls.dashboard,
    capabilities: [
      'business',
      'notifications',
      'audit',
      'catalog',
      'ptaManagement',
    ],
  },
}
// Navigation, direct-route checks and remembered destinations consume this catalog.
// Detail pages inherit their owning page; they are never separate sidebar entries.
const pages = [
  {
    id: 'dashboard',
    path: Urls.dashboard,
    capability: 'dashboard',
    icon: 'dashboard',
    matches: /^\/dashboard$/,
  },
  {
    id: 'planning',
    path: Urls.planning,
    capability: 'ptaCatalogue',
    icon: 'planning',
    matches:
      /^(?:\/planning(?:\/activities\/[\w-]+)?|\/projects\/[\w-]+\/ptas\/\d{4}(?:\/activities\/new)?)$/,
  },
  {
    id: 'execution',
    path: Urls.execution,
    capability: 'execution',
    icon: 'execution',
    matches: /^\/execution(?:\/(?:activities\/)?[\w-]+)?$/,
  },
  {
    id: 'partners',
    path: Urls.partners,
    capability: 'partnerCatalogue',
    icon: 'partners',
    matches: /^\/partners$/,
  },
  {
    id: 'projects',
    path: Urls.projects,
    capability: 'projectCatalogue',
    icon: 'projects',
    matches: /^\/projects$/,
  },
  {
    id: 'accounts',
    path: Urls.accessUsers,
    capability: 'accounts',
    icon: 'accounts',
    matches: /^\/access\/(?:users|roles)$/,
  },
  {
    id: 'partner',
    path: Urls.partner,
    capability: 'partner',
    icon: 'planning',
    matches: /^\/partner$/,
  },
  {
    id: 'exports',
    path: Urls.partnerExports,
    capability: 'partnerExport',
    icon: 'exports',
    matches: /^\/partner\/exports$/,
  },
  {
    id: 'audit',
    path: Urls.history,
    capability: 'audit',
    icon: 'audit',
    matches: /^\/history$/,
  },
  {
    id: 'identity',
    path: Urls.profile,
    capability: 'identity',
    icon: 'identity',
    hidden: true,
    matches: /^\/(?:profile|identity)$/,
  },
]
export const roleLabels = {
  ...Object.fromEntries(
    Object.entries(roles).map(([role, value]) => [role, value.label]),
  ),
  PARTENAIRE: 'Partenaire', // Existing account/history label; no navigation authority.
}
export const isKnownRole = (role) => Object.hasOwn(roles, role)
export const workspacePath = (role) =>
  role === null ? Urls.profile : (roles[role]?.home ?? Urls.login)
export const pageForPath = (path) => {
  const page = pages.find((item) => item.matches.test(path))
  return page ? { ...page, label: strings[page.id] } : null
}
export function authorization(session) {
  const user = session?.state === 'verified' ? session.user : null
  const waiting = user?.role === null && user.application_access === true
  const profile = user?.role_profile ?? user?.role
  const policy =
    user && user.application_access !== false && isKnownRole(profile)
      ? roles[profile]
      : null
  const actionCapabilities = {
    business: ['activity.read'],
    execution: ['execution.read', 'finance.read'],
    partnerCatalogue: ['partner.read'],
    projectCatalogue: ['project.read'],
    ptaCatalogue: ['pta.read'],
    dashboard: ['dashboard.execution_read', 'dashboard.finance_read'],
    accounts: ['accounts.read'],
    audit: ['history.business_global', 'history.administration_read'],
    partner: ['activity.read'],
    partnerExport: ['pta.export', 'activity.export'],
    catalog: ['partner.read', 'project.read'],
    ptaManagement: ['pta.create'],
    projectManagement: ['project.create'],
    partnerManagement: ['partner.create'],
    planningEdit: ['planning.edit'],
    activityCreate: ['activity.create'],
    categoryCreate: ['category.create'],
    reviewFirst: [
      'planning.prevalidate',
      'planning.return_first',
      'expense_correction.prevalidate',
      'expense_correction.return_first',
    ],
    reviewFinal: [
      'planning.approve',
      'planning.return_final',
      'expense_correction.approve',
      'expense_correction.return_final',
    ],
  }
  const legacyCapabilities = {
    projectManagement: ['VALIDATEUR_DEFINITIF'],
    partnerManagement: ['VALIDATEUR_DEFINITIF'],
    planningEdit: ['AGENT_SAISIE'],
    activityCreate: [
      'AGENT_SAISIE',
      'AGENT_VERIFICATEUR',
      'VALIDATEUR_DEFINITIF',
    ],
    categoryCreate: ['AGENT_SAISIE', 'VALIDATEUR_DEFINITIF'],
    reviewFirst: ['AGENT_VERIFICATEUR'],
    reviewFinal: ['VALIDATEUR_DEFINITIF'],
  }
  const can = (capability) => {
    if (!policy) return false
    if (
      ['partner', 'partnerExport'].includes(capability) &&
      profile !== 'PARTENAIRE'
    )
      return false
    if (
      [
        'business',
        'execution',
        'dashboard',
        'catalog',
        'partnerCatalogue',
        'projectCatalogue',
        'ptaCatalogue',
      ].includes(capability) &&
      profile === 'PARTENAIRE'
    )
      return false
    if (capability === 'dashboard' && !Array.isArray(user.permissions))
      return policy.capabilities.includes('business')
    if (
      capability === 'catalog' &&
      ['GARDE_DES_SCEAUX', 'OBSERVATEUR'].includes(profile)
    )
      return (
        !Array.isArray(user.permissions) ||
        user.permissions.includes('partner.read')
      )
    if (actionCapabilities[capability] && Array.isArray(user.permissions))
      return actionCapabilities[capability].some((key) =>
        user.permissions.includes(key),
      )
    return (
      capability === 'identity' ||
      (['execution', 'ptaCatalogue'].includes(capability) &&
        policy.capabilities.includes('business')) ||
      (['partnerCatalogue', 'projectCatalogue'].includes(capability) &&
        policy.capabilities.includes('catalog')) ||
      policy.capabilities.includes(capability) ||
      Boolean(legacyCapabilities[capability]?.includes(profile))
    )
  }

  return {
    user: policy || waiting ? user : null,
    role: policy ? user.role : null,
    can,
    workspace: waiting ? Urls.profile : (policy?.home ?? Urls.login),
    canVisit: (path) => {
      const page = pageForPath(path)
      return Boolean(page && can(page.capability))
    },
    navigation: pages
      .filter(
        (page) =>
          !page.hidden &&
          can(page.capability) &&
          !(policy === roles.ADMIN_PLATEFORME && page.id === 'dashboard'),
      )
      .map((page) => ({ ...page, label: strings[page.id] })),
  }
}
