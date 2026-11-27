export const ApiUrls = Object.freeze({
  activities: '/api/v1/activities',
  activitySubmissions: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/submissions/`,
  activityRevisionDecisions: (activityId, revisionId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/revisions/${encodeURIComponent(revisionId)}/decisions/`,
  activityCreation: (projectId, year) =>
    `/api/v1/projects/${encodeURIComponent(projectId)}/ptas/${encodeURIComponent(year)}/activities/`,
  assignmentAgents: '/api/v1/assignment-agents/',
  auditExports: '/api/v1/reports/audit/exports',
  auditFilterOptions: '/api/v1/audit-events/filter-options',
  auditEvents: '/api/v1/audit-events',
  notifications: '/api/v1/notifications',
  partners: '/api/v1/partners',
  partnerPortalProfile: '/api/v1/partner-portal/profile',
  partnerPortalProjects: '/api/v1/partner-portal/projects',
  partnerPortalActivities: (ptaId) =>
    `/api/v1/partner-portal/ptas/${encodeURIComponent(ptaId)}/activities`,
  partnerPortalActivitiesResource: '/api/v1/partner-portal/activities',
  partnerPortalActivityDocuments: (activityId) =>
    `/api/v1/partner-portal/activities/${encodeURIComponent(activityId)}/documents`,
  partnerPortalActivityDocumentPreview: (activityId, documentId) =>
    `/api/v1/partner-portal/activities/${encodeURIComponent(activityId)}/documents/${encodeURIComponent(documentId)}/preview/`,
  partnerPortalActivityDocumentDownload: (activityId, documentId) =>
    `/api/v1/partner-portal/activities/${encodeURIComponent(activityId)}/documents/${encodeURIComponent(documentId)}/download/`,
  partnerPortalActivityFiche: (activityId) =>
    `/api/v1/partner-portal/activities/${encodeURIComponent(activityId)}/fiche.pdf`,
  partnerPortalPTAs: (projectId) =>
    `/api/v1/partner-portal/projects/${encodeURIComponent(projectId)}/ptas`,
  partnerPortalPTAExports: (ptaId) =>
    `/api/v1/partner-portal/ptas/${encodeURIComponent(ptaId)}/exports/`,
  profile: '/api/v1/auth/profile',
  projects: '/api/v1/projects',
  ptas: '/api/v1/ptas',
  ptaDashboard: (ptaId) =>
    `/api/v1/ptas/${encodeURIComponent(ptaId)}/dashboard/`,
  ptaActivityAgents: (ptaId) =>
    `/api/v1/ptas/${encodeURIComponent(ptaId)}/activity-agents/`,
  ptaActivities: (ptaId) =>
    `/api/v1/ptas/${encodeURIComponent(ptaId)}/activities/`,
  taskCategories: '/api/v1/task-categories',
})
