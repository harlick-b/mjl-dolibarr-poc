import { useEffect, useState } from 'react'
import { useNavigate, useSearch } from '@tanstack/react-router'
import { useDashboardRead } from '@/hooks/useDashboardReport'
import { useScopedPagination } from '@/hooks/useScopedPagination'
import { Button } from '@/components/ui/button'
import { Pagination } from '@/components/shared/Pagination'
import { PageLoading, RefreshIndicator } from '@/components/shared/PageLoading'
import { RetryableError } from '@/components/shared/RetryableError'
import { cursorFrom } from '@/helpers/pagination'
import { strings } from '@/locales/fr/ConsolidatedDashboard'
import { DashboardFilters } from './DashboardFilters'
import {
  DashboardKPIs,
  FinancialComparison,
  PhysicalSummary,
} from './DashboardReportSections'
import { DashboardAttention, DashboardDetail } from './DashboardDrawers'

export function ConsolidatedDashboard({ user }) {
  const search = useSearch({ strict: false })
  const navigate = useNavigate()
  const today = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Africa/Porto-Novo',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(new Date())
  const defaults = {
    year: today.slice(0, 4),
    from: `${today.slice(0, 4)}-01-01`,
    to: today,
  }
  const scope = { ...search, view: search.view || 'pta' }
  const period = scope.view === 'period'
  const params = {
    view: scope.view,
    partner: scope.partner,
    project: scope.project,
    group_by: scope.group_by || 'project',
    ...(period
      ? {
          from: scope.from || defaults.from,
          to: scope.to || defaults.to,
          pta: scope.pta,
        }
      : {
          year: scope.year || (scope.pta ? undefined : defaults.year),
          pta: scope.pta,
        }),
  }
  const [cursor, setCursor] = useScopedPagination(JSON.stringify(params), '')
  const [detail, setDetail] = useState(null)
  const report = useDashboardRead({
    userId: user.id,
    params: { ...params, cursor },
  })
  const update = (changes) => {
    setDetail(null)
    navigate({
      to: '/dashboard',
      search: (previous) => ({ ...previous, ...changes }),
    })
  }
  const resolvedYear = report.data?.scope.year
  const resolvedProject = report.data?.scope.project
  useEffect(() => {
    if (scope.pta && resolvedYear && resolvedProject && !report.isError) {
      navigate({
        to: '/dashboard',
        replace: true,
        search: (previous) => ({
          ...previous,
          pta: '',
          year: String(resolvedYear),
          project: resolvedProject,
        }),
      })
    }
  }, [scope.pta, resolvedYear, resolvedProject, report.isError, navigate])
  const data = report.data
  const onDetail = (metric, group) => setDetail({ metric, group })
  const attention = <DashboardAttention userId={user.id} />
  const validator = user.role === 'VALIDATEUR_DEFINITIF'
  const ready = !report.isError && !report.isPending && data
  const showAttention = !period && ![403, 404].includes(report.error?.status)
  return (
    <div className="grid min-w-0 gap-[18px]">
      <div
        className="flex gap-5 border-b border-border"
        role="group"
        aria-label={strings.views}
      >
        {['pta', 'period'].map((view) => (
          <Button
            key={view}
            variant="unstyled"
            className={`rounded-none border-b-2 px-0 pb-3 pt-2 text-left text-sm ${scope.view === view ? 'border-primary text-primary' : 'border-transparent text-muted-foreground'}`}
            aria-pressed={scope.view === view}
            onClick={() => update({ view, pta: '' })}
          >
            {strings[view]}
          </Button>
        ))}
      </div>
      <DashboardFilters
        userId={user.id}
        scope={scope}
        defaults={defaults}
        update={update}
      />
      {report.isError ? (
        <RetryableError onRetry={() => report.refetch()}>
          {strings.error}
        </RetryableError>
      ) : report.isPending ? (
        <PageLoading title={strings[scope.view]} className="min-h-40" />
      ) : null}
      {ready && (
        <>
          <RefreshIndicator active={report.isFetching} />
          <DashboardKPIs metrics={data.metrics} onDetail={onDetail} />
          {period && (
            <p className="text-[0.8125rem] leading-5 text-muted-foreground">
              {strings.periodHelp}
            </p>
          )}
        </>
      )}
      {showAttention && !validator && attention}
      {ready && (
        <>
          {!period && !validator && data.physical && (
            <PhysicalSummary physical={data.physical} onDetail={onDetail} />
          )}
          <FinancialComparison
            report={data}
            period={period}
            groupBy={params.group_by}
            onGroup={(group_by) => update({ group_by })}
            onDetail={onDetail}
          />
          <Pagination
            label={strings.pagination}
            canNext={Boolean(data.comparison.next)}
            canPrevious={Boolean(data.comparison.previous)}
            onNext={() =>
              setCursor(cursorFrom(data.comparison.next, '/dashboard/'))
            }
            onPrevious={() =>
              setCursor(cursorFrom(data.comparison.previous, '/dashboard/'))
            }
            busy={report.isFetching}
          />
          {!period && validator && data.physical && (
            <PhysicalSummary physical={data.physical} onDetail={onDetail} />
          )}
        </>
      )}
      {showAttention && validator && attention}
      {ready && detail && (
        <DashboardDetail
          key={JSON.stringify({ ...params, ...detail })}
          userId={user.id}
          params={params}
          detail={detail}
          onClose={() => setDetail(null)}
        />
      )}
    </div>
  )
}
