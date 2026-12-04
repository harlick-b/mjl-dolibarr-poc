import { strings } from '@/locales/fr/AuditHistoryView'

export function auditAttribution(action = '') {
  if (action === 'activity.closed') return strings.closedBy
  if (action === 'activity.create') return strings.createdBy
  if (
    action.includes('.returned') ||
    action.includes('.return_') ||
    action.includes('_return_')
  )
    return strings.returnedBy
  if (action.endsWith('.submit') || action.endsWith('_submit'))
    return strings.submittedBy
  if (
    action.endsWith('.prevalidated') ||
    action.endsWith('.prevalidate') ||
    action.endsWith('_prevalidate')
  )
    return strings.prevalidatedBy
  if (
    action === 'activity.approve' ||
    action.endsWith('_approve') ||
    action === 'zero_spending.approved'
  )
    return strings.validatedBy
  if (action.endsWith('.approved')) return strings.authorizedBy
  if (action.endsWith('.declared')) return strings.declaredBy
  if (action.endsWith('.cancel') || action.endsWith('_cancel'))
    return strings.cancelledBy
  if (action.endsWith('.corrected')) return strings.correctedBy
  if (action.includes('.execution_')) return strings.recordedBy
  return strings.responsible
}
