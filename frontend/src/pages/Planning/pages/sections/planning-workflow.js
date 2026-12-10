import { strings } from '@/locales/fr/PlanningView'

export function workflowActivityId(path) {
  return path.match(
    /^\/activities\/([^/]+)\/(?:submissions|amendments(?:\/[^/]+\/cancellation)?|withdrawals(?:\/[^/]+\/cancellation)?|transfers(?:\/[^/]+\/cancellation)?|revisions\/[^/]+\/decisions)\/?$/,
  )?.[1]
}

export function planningSuccessMessage({ path, method = 'POST', body }) {
  if (/\/ptas\/\d+\/activities\/$/.test(path))
    return strings.activityDraftCreated
  if (/^\/activities\/[^/]+\/$/.test(path) && method === 'PATCH')
    return strings.activityDraftUpdated
  if (/\/submissions\/$/.test(path)) return strings.activitySubmitted
  if (/\/assignments\/?$/.test(path)) return strings.activityAssignmentsUpdated
  if (/\/amendments\/[^/]+\/cancellation\/?$/.test(path))
    return strings.amendmentCancelled
  if (/\/amendments\/?$/.test(path)) return strings.amendmentOpened
  if (/\/withdrawals\/[^/]+\/cancellation\/?$/.test(path))
    return strings.withdrawalCancelled
  if (/\/withdrawals\/?$/.test(path)) return strings.withdrawalRequested
  if (/\/transfers\/[^/]+\/cancellation\/?$/.test(path))
    return strings.transferCancelled
  if (/\/transfers\/?$/.test(path)) return strings.transferRequested
  if (/\/decisions\/?$/.test(path)) {
    if (body?.decision === 'prevalidate') return strings.activityPrevalidated
    if (body?.decision === 'approve') return strings.activityApproved
    if (body?.decision === 'return') return strings.activityReturned
  }
  return strings.saved
}
