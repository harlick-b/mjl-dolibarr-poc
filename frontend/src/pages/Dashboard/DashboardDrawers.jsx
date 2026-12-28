import { useState } from 'react'
import { Link } from '@tanstack/react-router'
import { useDashboardRead } from '@/hooks/useDashboardReport'
import { Modal } from '@/components/shared/BusinessModal'
import { Button } from '@/components/ui/button'
import { Pagination } from '@/components/shared/Pagination'
import { PageLoading } from '@/components/shared/PageLoading'
import { RetryableError } from '@/components/shared/RetryableError'
import { cursorFrom } from '@/helpers/pagination'
import { activityLocationForModule } from '@/helpers/activity-navigation'
import { formatDate } from '@/helpers/format'
import { strings } from '@/locales/fr/ConsolidatedDashboard'
import { attentionReason, attentionAction } from './attention-labels'
import { metricText } from './dashboard-metrics'
import { DashboardMetricValue } from './DashboardReportSections'

function ListState({ query, children }) {
  if (query.isError)
    return (
      <RetryableError onRetry={() => query.refetch()}>
        {strings.error}
      </RetryableError>
    )
  if (query.isPending)
    return <PageLoading title={strings.details} className="min-h-24" />
  return children
}
function ListPages({ query, path, setCursor }) {
  return (
    <Pagination
      label={strings.pagination}
      canNext={Boolean(query.data?.next)}
      canPrevious={Boolean(query.data?.previous)}
      onNext={() => setCursor(cursorFrom(query.data.next, path))}
      onPrevious={() => setCursor(cursorFrom(query.data.previous, path))}
      busy={query.isFetching}
    />
  )
}
function ActionRows({ rows }) {
  return (
    <ul className="divide-y divide-disabled">
      {rows.map((row) => {
        const target = activityLocationForModule(
          row.activity_id,
          row.destination,
          row.reason === 'reversement_required' ||
            row.action === 'declare_reversement' ||
            row.action === 'review_finance'
            ? 'finance'
            : 'programming',
        )
        return (
          <li
            key={row.activity_id}
            className="flex items-center justify-between gap-4 px-5 py-2.5"
          >
            <div className="min-w-0">
              <Link
                {...target}
                className="text-sm font-semibold text-navy hover:underline min-[1051px]:text-[0.9375rem]"
              >
                {row.name}
              </Link>
              <p className="mt-0.5 text-[0.8125rem] text-muted-foreground min-[1051px]:text-sm">
                {attentionReason(row.reason)}
              </p>
            </div>
            <Button
              asChild
              variant="link"
              className="shrink-0 text-[0.8125rem] font-normal"
            >
              <Link {...target}>{attentionAction(row.reason, row.action)}</Link>
            </Button>
          </li>
        )
      })}
    </ul>
  )
}
function AttentionDrawer({ userId, onClose }) {
  const [cursor, setCursor] = useState('')
  const query = useDashboardRead({
    userId,
    resource: 'attention',
    params: { cursor },
  })
  return (
    <Modal
      open
      onClose={onClose}
      variant="drawer"
      label={strings.attention}
      subtitle={strings.allScope}
    >
      <div className="gap-4 p-6">
        <ListState query={query}>
          <ActionRows rows={query.data?.data || []} />
          <ListPages
            query={query}
            path="/dashboard/attention/"
            setCursor={setCursor}
          />
        </ListState>
      </div>
    </Modal>
  )
}
export function DashboardAttention({ userId }) {
  const [open, setOpen] = useState(false)
  const query = useDashboardRead({
    userId,
    resource: 'attention',
    params: { limit: 3 },
  })
  return (
    <section className="overflow-hidden rounded-panel border border-border bg-white">
      <header className="flex flex-wrap items-center gap-x-3 gap-y-2 border-b border-disabled px-5 py-3">
        <h2 className="text-base font-semibold text-navy">
          {strings.attention}
        </h2>
        <span className="text-sm text-muted-foreground">
          {strings.allScope}
        </span>
        {query.data?.count > 3 && (
          <Button
            variant="link"
            className="ml-auto text-[0.8125rem] font-normal"
            onClick={() => setOpen(true)}
          >
            {strings.allActions} ({query.data.count})
          </Button>
        )}
      </header>
      <ListState query={query}>
        {query.data?.count ? (
          <ActionRows rows={query.data.data} />
        ) : (
          <p className="px-5 py-3 text-sm text-muted-foreground">
            {strings.noActions}
          </p>
        )}
      </ListState>
      {open && (
        <AttentionDrawer userId={userId} onClose={() => setOpen(false)} />
      )}
    </section>
  )
}
export function DashboardDetail({ userId, params, detail, onClose }) {
  const [cursor, setCursor] = useState('')
  const query = useDashboardRead({
    userId,
    resource: 'contributions',
    params: { ...params, ...detail, cursor },
  })
  const summary = query.data?.summary
  const historical = summary?.reason === 'historical_data_unavailable'
  return (
    <Modal
      open
      onClose={onClose}
      variant="drawer"
      label={strings.metrics[detail.metric]}
      subtitle={strings.details}
    >
      <div className="gap-4 p-6">
        <ListState query={query}>
          {summary && (
            <p className="text-lg font-semibold">
              <DashboardMetricValue
                metricKey={detail.metric}
                metric={summary}
              />
            </p>
          )}
          {historical ? (
            <p className="text-sm text-muted-foreground">
              {strings.historical}
            </p>
          ) : (
            <>
              {summary?.reason === 'zero_budget' && (
                <p className="text-sm text-muted-foreground">
                  {strings.noBudget}
                </p>
              )}
              {summary?.availability === 'unavailable' && (
                <p className="text-sm text-muted-foreground">
                  {strings.incomplete}
                </p>
              )}
              <ul className="divide-y divide-border">
                {query.data?.data.map((row) => (
                  <li key={row.id} className="grid gap-2 py-3">
                    <Link
                      {...activityLocationForModule(
                        row.activity_id,
                        'execution',
                        [
                          'not_started',
                          'in_progress',
                          'completed',
                          'closed',
                          'overdue',
                          'mean_physical_progress',
                        ].includes(detail.metric)
                          ? 'realization'
                          : 'finance',
                      )}
                      className="text-sm font-medium text-primary hover:underline"
                    >
                      {row.name}
                    </Link>
                    <span className="text-sm">
                      {metricText(detail.metric, row.metric)}
                      {row.metric.availability === 'partial' &&
                        ` — ${strings.partial}`}
                    </span>
                    {row.business_date && (
                      <span className="text-xs text-muted-foreground">
                        {formatDate(row.business_date)}
                      </span>
                    )}
                    {row.state === 'cancelled' && (
                      <span className="text-xs text-muted-foreground">
                        {strings.cancelled}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
              {!query.data?.count && (
                <p className="text-sm text-muted-foreground">
                  {strings.noContributions}
                </p>
              )}
              <ListPages
                query={query}
                path="/dashboard/contributions/"
                setCursor={setCursor}
              />
            </>
          )}
        </ListState>
      </div>
    </Modal>
  )
}
