export const ApiUrls = Object.freeze({
  userPermissions: (id) => `/api/v1/access/users/${id}/permissions`,
  partnerOptions: '/api/v1/access/partner-options/',
  userPartner: (id) => `/api/v1/access/users/${id}/partner`,
  authentication: Object.freeze({
    session: '/api/v1/auth/session',
    'invitations/inspect': '/api/v1/auth/invitations/inspect',
    'invitations/accept': '/api/v1/auth/invitations/accept',
    'password-reset/requests': '/api/v1/auth/password-reset/requests',
    'password-reset/inspect': '/api/v1/auth/password-reset/inspect',
    'password-reset/complete': '/api/v1/auth/password-reset/complete',
    login: '/api/v1/auth/login',
    'keycloak/start': '/api/v1/auth/keycloak/start',
    'otp/verify': '/api/v1/auth/otp/verify',
    'otp/resend': '/api/v1/auth/otp/resend',
    logout: '/api/v1/auth/logout',
  }),
  roles: '/api/v1/access/roles/',
  permissions: '/api/v1/access/permissions/',
  role: (id) => `/api/v1/access/roles/${encodeURIComponent(id)}/`,
  roleImpact: (id) => `/api/v1/access/roles/${encodeURIComponent(id)}/impact/`,
  roleRestore: (id) =>
    `/api/v1/access/roles/${encodeURIComponent(id)}/restore/`,
  roleStatus: (id) => `/api/v1/access/roles/${encodeURIComponent(id)}/status/`,
  accountUsers: '/api/v1/access/users',
  accountUser: (userId) => `/api/v1/access/users/${encodeURIComponent(userId)}`,
  accountInvitations: '/api/v1/access/invitations',
  accountInvitationResend: (invitationId) =>
    `/api/v1/access/invitations/${encodeURIComponent(invitationId)}/resend`,
  accountInvitationRevoke: (invitationId) =>
    `/api/v1/access/invitations/${encodeURIComponent(invitationId)}/revoke`,
  projectReviewerOptions: '/api/v1/projects/reviewer-options/',
  projectReviewerSettings: (projectId) =>
    `/api/v1/projects/${encodeURIComponent(projectId)}/reviewer-settings/`,
  activities: '/api/v1/activities',
  activitySubmissions: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/submissions/`,
  activityRevisionDecisions: (activityId, revisionId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/revisions/${encodeURIComponent(revisionId)}/decisions/`,
  activityRevisions: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/revisions/`,
  activityRevision: (activityId, revisionId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/revisions/${encodeURIComponent(revisionId)}/`,
  activityAssignments: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/assignments/`,
  activityAmendments: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/amendments/`,
  activityAmendment: (activityId, amendmentId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/amendments/${encodeURIComponent(amendmentId)}/`,
  activityAmendmentCancellation: (activityId, amendmentId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/amendments/${encodeURIComponent(amendmentId)}/cancellation/`,
  activityWithdrawals: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/withdrawals/`,
  activityWithdrawalCancellation: (activityId, withdrawalId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/withdrawals/${encodeURIComponent(withdrawalId)}/cancellation/`,
  activityTransfers: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/transfers/`,
  activityTransferCancellation: (activityId, transferId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/transfers/${encodeURIComponent(transferId)}/cancellation/`,
  activityExecution: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/execution/`,
  activityClosure: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/closure/`,
  activityDisbursements: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/disbursement-requests/`,
  activityDisbursementWithAttachment: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/disbursement-requests/with-attachment/`,
  activityDisbursement: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/disbursement-requests/${encodeURIComponent(requestId)}/`,
  activityDisbursementAttachment: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/disbursement-requests/${encodeURIComponent(requestId)}/attachment/`,
  activityDisbursementDecisions: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/disbursement-requests/${encodeURIComponent(requestId)}/decisions/`,
  activityDisbursementCancellation: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/disbursement-requests/${encodeURIComponent(requestId)}/cancellation/`,
  activityFundingRequests: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/funding-requests/`,
  activityFundingRequest: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/funding-requests/${encodeURIComponent(requestId)}/`,
  activityFundingDecisions: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/funding-requests/${encodeURIComponent(requestId)}/decisions/`,
  activityFundingCancellation: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/funding-requests/${encodeURIComponent(requestId)}/cancellation/`,
  activityVirements: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/`,
  activityVirementWithAttachment: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/with-attachment/`,
  activityVirement: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/${encodeURIComponent(requestId)}/`,
  activityVirementAttachment: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/${encodeURIComponent(requestId)}/attachment/`,
  activityVirementDecisions: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/${encodeURIComponent(requestId)}/decisions/`,
  activityVirementCancellation: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/${encodeURIComponent(requestId)}/cancellation/`,
  activityReversementRequests: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/reversement-requests/`,
  activityReversementWithAttachment: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/reversement-requests/with-attachment/`,
  activityReversementRequest: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/reversement-requests/${encodeURIComponent(requestId)}/`,
  activityReversementAttachment: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/reversement-requests/${encodeURIComponent(requestId)}/attachment/`,
  activityReversementDecisions: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/reversement-requests/${encodeURIComponent(requestId)}/decisions/`,
  activityReversementCancellation: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/reversement-requests/${encodeURIComponent(requestId)}/cancellation/`,
  activityVirementConfirmation: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/${encodeURIComponent(requestId)}/confirmation/`,
  activityVirementConfirmationCorrections: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/${encodeURIComponent(requestId)}/confirmation/corrections/`,
  activityVirementConfirmationHistory: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/${encodeURIComponent(requestId)}/confirmation/history/`,
  activityReversement: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/${encodeURIComponent(requestId)}/reversement/`,
  activityReversementCorrections: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/${encodeURIComponent(requestId)}/reversement/corrections/`,
  activityReversementHistory: (activityId, requestId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/virement-requests/${encodeURIComponent(requestId)}/reversement/history/`,
  activityZeroSpending: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/zero-spending-declarations/`,
  activityZeroSpendingDecisions: (activityId, declarationId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/zero-spending-declarations/${encodeURIComponent(declarationId)}/decisions/`,
  activityZeroSpendingCancellation: (activityId, declarationId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/zero-spending-declarations/${encodeURIComponent(declarationId)}/cancellation/`,
  activityDocuments: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/documents/`,
  activityDocument: (activityId, documentId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/documents/${encodeURIComponent(documentId)}/`,
  activityDocumentWithdrawal: (activityId, documentId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/documents/${encodeURIComponent(documentId)}/withdrawal/`,
  activityDocumentDownload: (activityId, documentId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/documents/${encodeURIComponent(documentId)}/download/`,
  activityDocumentPreview: (activityId, documentId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/documents/${encodeURIComponent(documentId)}/preview/`,
  activityDocumentSharing: (activityId, documentId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/documents/${encodeURIComponent(documentId)}/sharing/`,
  activityFiche: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/fiche.pdf`,
  activityFicheXlsx: (activityId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/fiche.xlsx`,
  activityTaskExecution: (activityId, taskId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/tasks/${encodeURIComponent(taskId)}/execution/`,
  activitySubtaskExecution: (activityId, taskId, subtaskId) =>
    `/api/v1/activities/${encodeURIComponent(activityId)}/tasks/${encodeURIComponent(taskId)}/subtasks/${encodeURIComponent(subtaskId)}/execution/`,
  activityCreation: (projectId, year) =>
    `/api/v1/projects/${encodeURIComponent(projectId)}/ptas/${encodeURIComponent(year)}/activities/`,
  assignmentAgents: '/api/v1/assignment-agents/',
  auditExports: '/api/v1/reports/audit/exports',
  auditFilterOptions: '/api/v1/audit-events/filter-options',
  auditEvents: '/api/v1/audit-events',
  auditGroups: '/api/v1/audit-groups',
  auditGroupEvents: (recordType, recordId) =>
    `/api/v1/audit-groups/${encodeURIComponent(recordType)}/${encodeURIComponent(recordId)}/events/`,
  auditGroupFilterOptions: '/api/v1/audit-groups/filter-options',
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
  ptaExecution: (ptaId) =>
    `/api/v1/ptas/${encodeURIComponent(ptaId)}/execution/`,
  ptaExecutionAgents: (ptaId) =>
    `/api/v1/ptas/${encodeURIComponent(ptaId)}/execution/agents/`,
  annualPTAExports: (ptaId) =>
    `/api/v1/ptas/${encodeURIComponent(ptaId)}/exports/`,
  taskCategories: '/api/v1/task-categories',
})
