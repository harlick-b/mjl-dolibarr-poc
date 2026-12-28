import * as Popover from '@radix-ui/react-popover'
import { Button } from '@/components/ui/button'
import { financialKeys, periodKeys, metricText } from './dashboard-metrics'
import { strings } from '@/locales/fr/ConsolidatedDashboard'

export function DashboardMetricValue({ metricKey, metric, currency = true }) {
  const explanation =
    metric?.reason === 'historical_data_unavailable'
      ? strings.historical
      : metric?.reason === 'zero_budget'
        ? strings.noBudget
        : metric?.availability === 'unavailable'
          ? strings.incomplete
          : undefined
  return (
    <span className="inline-flex flex-col items-end" title={explanation}>
      <span>{metricText(metricKey, metric, currency)}</span>
      {metric?.availability === 'partial' && (
        <span className="text-xs font-normal text-muted-foreground">
          {strings.partial}
          {metric.coverage
            ? ` (${metric.coverage.known}/${metric.coverage.expected})`
            : ''}
        </span>
      )}
    </span>
  )
}

export function DashboardKPIs({ metrics, onDetail }) {
  return (
    <div className="grid grid-cols-1 overflow-hidden rounded-panel border border-border bg-white min-[441px]:grid-cols-2 min-[1221px]:grid-cols-4">
      {Object.entries(metrics).map(([key, metric]) => (
        <div
          key={key}
          className="flex min-w-0 items-center justify-between gap-3 border-border px-4 py-4 max-[440px]:border-t max-[440px]:first:border-t-0 min-[441px]:block min-[441px]:even:border-l min-[441px]:[&:nth-child(n+3)]:border-t min-[1221px]:border-l min-[1221px]:first:border-l-0 min-[1221px]:[&:nth-child(n+3)]:border-t-0"
        >
          <div className="text-sm leading-5 text-muted-foreground max-[440px]:max-w-[55%] min-[441px]:mb-2">
            {['financial_rate', 'mean_physical_progress'].includes(key) ? (
              <Popover.Root>
                <Popover.Trigger asChild>
                  <button
                    type="button"
                    className="text-left underline decoration-dotted decoration-strong-border underline-offset-4"
                  >
                    {strings.metrics[key]}
                  </button>
                </Popover.Trigger>
                <Popover.Portal>
                  <Popover.Content
                    side="top"
                    align="start"
                    sideOffset={8}
                    collisionPadding={16}
                    aria-label={strings.metrics[key]}
                    className="z-50 max-w-[min(260px,calc(100vw-32px))] rounded-card bg-navy px-3 py-2 text-xs leading-relaxed text-white shadow-md"
                  >
                    {key === 'financial_rate'
                      ? strings.rateHelp
                      : strings.physicalHelp}
                  </Popover.Content>
                </Popover.Portal>
              </Popover.Root>
            ) : (
              strings.metrics[key]
            )}
          </div>
          <button
            type="button"
            onClick={() => onDetail(key)}
            aria-label={`${strings.metrics[key]} : ${metricText(key, metric)}`}
            className="text-left text-[0.9375rem] font-semibold tabular-nums text-navy min-[441px]:text-xl min-[1221px]:text-2xl"
          >
            <DashboardMetricValue metricKey={key} metric={metric} />
          </button>
        </div>
      ))}
    </div>
  )
}

function FinancialTable({ columns, period, onDetail }) {
  return (
    <table className="w-full text-[0.8125rem] sm:text-sm min-[1051px]:text-[0.9375rem]">
      <thead className="bg-background">
        <tr>
          <th scope="col" className="px-3.5 py-2.5 text-left align-bottom">
            {strings.indicator}
          </th>
          {columns.map((column) => (
            <th
              key={column.id || 'total'}
              scope="col"
              className={`px-3.5 py-2.5 text-right align-bottom ${column.id ? 'font-medium text-primary' : 'font-semibold'}`}
            >
              {column.name}
              {column.partner_name && (
                <span className="mt-1 block text-xs font-normal text-muted-foreground min-[1051px]:text-[0.8125rem]">
                  {column.partner_name}
                </span>
              )}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {(period ? periodKeys : financialKeys).map((key) => (
          <tr
            key={key}
            className={`border-t ${['authorized_disbursements', 'confirmed_transfers', 'pending_returns', 'financial_rate', ...(period ? ['completed_returns'] : [])].includes(key) ? 'border-border' : 'border-disabled'} ${key === 'financial_rate' ? '[&_button]:font-semibold [&_th]:font-semibold' : ''}`}
          >
            <th scope="row" className="px-3.5 py-2.5 text-left font-medium">
              {strings.metrics[key]}
            </th>
            {columns.map((column) => (
              <td
                key={column.id || 'total'}
                className={`px-3.5 py-2.5 text-right tabular-nums ${column.id ? '' : 'bg-background font-semibold'}`}
              >
                <button
                  type="button"
                  aria-label={`${strings.metrics[key]} : ${column.name}`}
                  onClick={() => onDetail(key, column.id)}
                >
                  <DashboardMetricValue
                    metricKey={key}
                    metric={column.metrics[key]}
                    currency={false}
                  />
                </button>
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export function FinancialComparison({
  report,
  period,
  groupBy,
  onGroup,
  onDetail,
}) {
  const columns = report.comparison.data
  const total = { name: strings.total, metrics: report.total }
  const comparison = report.comparison.count > 1 ? [...columns, total] : columns
  const stacked = report.comparison.count > 1 ? [total, ...columns] : columns
  const wide = comparison.length > 3
  return (
    <section className="overflow-hidden rounded-panel border border-border bg-white">
      <header className="flex flex-wrap items-center justify-between gap-3 p-5">
        <h2 className="text-base font-semibold text-navy">
          {period ? strings.periodFinance : strings.finance}
        </h2>
        <div className="flex items-center gap-3 text-sm text-muted-foreground">
          <span>{strings.currency}</span>
          {report.can_group_by_partner && (
            <Button
              variant="outline"
              size="sm"
              onClick={() =>
                onGroup(groupBy === 'partner' ? 'project' : 'partner')
              }
            >
              {strings.grouping}{' '}
              {groupBy === 'partner'
                ? strings.groupProject
                : strings.groupPartner}
            </Button>
          )}
        </div>
      </header>
      {!report.comparison.count ? (
        <p className="px-5 pb-5 text-sm text-muted-foreground">
          {strings.noProjects}
        </p>
      ) : (
        <>
          <div
            className={`overflow-x-auto ${wide ? 'max-[1180px]:hidden' : 'max-[1000px]:hidden'}`}
          >
            <FinancialTable
              columns={comparison}
              period={period}
              onDetail={onDetail}
            />
          </div>
          <div
            className={`divide-y divide-border ${wide ? 'min-[1181px]:hidden' : 'min-[1001px]:hidden'}`}
          >
            {stacked.map((column) => (
              <FinancialTable
                key={column.id || 'total'}
                columns={[column]}
                period={period}
                onDetail={onDetail}
              />
            ))}
          </div>
        </>
      )}
    </section>
  )
}

export function PhysicalSummary({ physical, onDetail }) {
  const states = ['not_started', 'in_progress', 'completed']
  const colors = ['bg-border', 'bg-support', 'bg-primary']
  return (
    <section className="rounded-panel border border-border bg-white">
      <header className="flex flex-wrap items-center justify-between gap-3 p-5">
        <h2 className="text-base font-semibold text-navy">
          {strings.physical}
        </h2>
        <span className="text-[0.8125rem] text-primary">
          {physical.total}{' '}
          {physical.total === 1
            ? strings.approvedActivity
            : strings.approvedActivities}
        </span>
      </header>
      <div className="grid gap-6 px-5 pb-[18px] min-[1051px]:grid-cols-[minmax(0,2fr)_minmax(230px,1fr)]">
        <div>
          <h3 className="mb-3 text-sm font-semibold text-navy">
            {strings.physicalGroup}
          </h3>
          <div
            className="flex h-2.5 overflow-hidden rounded-sm bg-background"
            aria-hidden="true"
          >
            {states.map((state, index) => (
              <span
                key={state}
                className={colors[index]}
                style={{
                  width: `${physical.total ? (physical[state] / physical.total) * 100 : 0}%`,
                }}
              />
            ))}
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-[1fr_1fr_1.35fr]">
            {states.map((state, index) => (
              <button
                type="button"
                key={state}
                className="flex items-center justify-between gap-3 text-left disabled:cursor-default sm:block"
                disabled={!physical[state]}
                onClick={() => onDetail(state)}
              >
                <span className="flex items-center gap-2 text-sm text-muted-foreground">
                  <span
                    aria-hidden="true"
                    className={`size-2 shrink-0 ${colors[index]}`}
                  />
                  {strings.metrics[state]}
                </span>
                <span className="mt-1 block whitespace-nowrap text-xl font-semibold tabular-nums text-navy">
                  {physical[state]}
                  {physical.total > 0 && (
                    <span className="text-sm font-normal text-muted-foreground">
                      {' '}
                      (
                      {new Intl.NumberFormat('fr-FR', {
                        maximumFractionDigits: 1,
                      }).format((physical[state] * 100) / physical.total)}{' '}
                      %)
                    </span>
                  )}
                </span>
              </button>
            ))}
          </div>
        </div>
        <div className="border-border max-[1050px]:border-t max-[1050px]:pt-4 min-[1051px]:border-l min-[1051px]:pl-6">
          <h3 className="mb-3 text-sm font-semibold text-navy">
            {strings.administrative}
          </h3>
          {['closed', 'overdue'].map((state) => (
            <button
              type="button"
              key={state}
              className="flex min-h-9 w-full items-center justify-between gap-4 text-sm text-muted-foreground disabled:cursor-default"
              disabled={!physical[state]}
              onClick={() => onDetail(state)}
            >
              {strings.metrics[state]}
              <strong className="text-lg font-semibold tabular-nums text-navy">
                {physical[state]}
              </strong>
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}
