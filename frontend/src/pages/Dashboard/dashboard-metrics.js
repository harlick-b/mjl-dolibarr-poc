import { formatXof } from '@/helpers/format'
import { strings } from '@/locales/fr/ConsolidatedDashboard'

export const financialKeys = [
  'approved_budget',
  'authorized_disbursements',
  'authorized_transfers',
  'confirmed_transfers',
  'recorded_spending',
  'accepted_spending',
  'pending_returns',
  'completed_returns',
  'financial_rate',
]
export const periodKeys = financialKeys.filter(
  (key) =>
    !['approved_budget', 'pending_returns', 'financial_rate'].includes(key),
)

export function metricText(key, metric, currency = true) {
  if (!metric || ['unavailable'].includes(metric.availability))
    return strings.unavailable
  if (metric.availability === 'not_calculable')
    return metric.reason === 'zero_budget' ? '0 %' : strings.unavailable
  if (key === 'mean_physical_progress') {
    const count = BigInt(metric.activity_count)
    if (!count) return strings.unavailable
    const sum = BigInt(metric.sum_basis_points)
    let rounded = (sum + 50n * count) / (100n * count)
    if (rounded === 100n && sum < 10000n * count) rounded = 99n
    return `${rounded} %`
  }
  if (key === 'financial_rate')
    return `${metric.value.replace('.', ',').replace(/,0$/, '')} %`
  if (metric.value === null) return strings.unavailable
  if (
    ['not_started', 'in_progress', 'completed', 'closed', 'overdue'].includes(
      key,
    )
  )
    return metric.value
  const value = formatXof(metric.value)
  return currency ? value : value.replace(/ F CFA$/, '')
}
