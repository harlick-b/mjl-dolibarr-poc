import { Button } from '@/components/ui/button'
import { financialKeys, periodKeys, metricText } from './dashboard-metrics'
import { strings } from '@/locales/fr/ConsolidatedDashboard'

function MetricValue({ metricKey, metric, currency = true }) {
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
    <div className="grid grid-cols-1 divide-y divide-border overflow-hidden rounded-panel border border-border bg-white sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4">
      {Object.entries(metrics).map(([key, metric]) => (
        <div
          key={key}
          className="min-w-0 px-4 py-4 sm:border-r sm:border-border last:border-r-0"
        >
          <div className="mb-2 flex items-center gap-2 text-sm text-muted-foreground">
            <span>{strings.metrics[key]}</span>
            {['financial_rate', 'mean_physical_progress'].includes(key) && (
              <details className="min-w-0">
                <summary
                  aria-label={
                    key === 'financial_rate'
                      ? strings.rateHelp
                      : strings.physicalHelp
                  }
                  className="cursor-pointer"
                >
                  ?
                </summary>
                <p className="mt-2 max-w-full text-xs leading-relaxed">
                  {key === 'financial_rate'
                    ? strings.rateHelp
                    : strings.physicalHelp}
                </p>
              </details>
            )}
          </div>
          <button
            type="button"
            onClick={() => onDetail(key)}
            aria-label={`${strings.metrics[key]} : ${metricText(key, metric)}`}
            className="text-left text-2xl font-semibold text-navy"
          >
            <MetricValue metricKey={key} metric={metric} />
          </button>
        </div>
      ))}
    </div>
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
  return (
    <section className="overflow-hidden rounded-panel border border-border bg-white">
      <div className="flex flex-wrap items-center justify-between gap-3 p-5">
        <h2 className="text-base font-semibold text-navy">
          {period ? strings.periodFinance : strings.finance}
        </h2>
        <div className="flex items-center gap-3 text-sm text-muted-foreground">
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
          <span>{strings.currency}</span>
        </div>
      </div>
      {!report.comparison.count ? (
        <p className="px-5 pb-5 text-sm text-muted-foreground">
          {strings.noProjects}
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-background">
              <tr>
                <th className="px-4 py-3 text-left">{strings.indicator}</th>
                {columns.map((column) => (
                  <th
                    key={column.id}
                    className="min-w-44 px-4 py-3 text-right font-semibold text-primary"
                  >
                    {column.name}
                    {column.partner_name && (
                      <span className="mt-1 block text-xs font-normal text-muted-foreground">
                        {column.partner_name}
                      </span>
                    )}
                  </th>
                ))}
                {report.comparison.count > 1 && (
                  <th className="px-4 py-3 text-right">{strings.total}</th>
                )}
              </tr>
            </thead>
            <tbody>
              {(period ? periodKeys : financialKeys).map((key) => (
                <tr key={key} className="border-t border-border">
                  <th
                    scope="row"
                    className="whitespace-nowrap px-4 py-3 text-left font-medium"
                  >
                    {strings.metrics[key]}
                  </th>
                  {columns.map((column) => (
                    <td
                      key={column.id}
                      className="px-4 py-3 text-right tabular-nums"
                    >
                      <button
                        type="button"
                        aria-label={`${strings.metrics[key]} : ${column.name}`}
                        onClick={() => onDetail(key, column.id)}
                      >
                        <MetricValue
                          metricKey={key}
                          metric={column.metrics[key]}
                          currency={false}
                        />
                      </button>
                    </td>
                  ))}
                  {report.comparison.count > 1 && (
                    <td className="bg-background px-4 py-3 text-right font-semibold tabular-nums">
                      <button
                        type="button"
                        aria-label={`${strings.metrics[key]} : ${strings.total}`}
                        onClick={() => onDetail(key)}
                      >
                        <MetricValue
                          metricKey={key}
                          metric={report.total[key]}
                          currency={false}
                        />
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

export function PhysicalSummary({ physical, onDetail }) {
  const states = ['not_started', 'in_progress', 'completed']
  const colors = ['bg-disabled', 'bg-support', 'bg-primary']
  return (
    <section className="rounded-panel border border-border bg-white p-5">
      <h2 className="mb-4 text-base font-semibold text-navy">
        {strings.physical}
      </h2>
      <div className="grid gap-6 md:grid-cols-[2fr_1fr]">
        <div>
          <h3 className="mb-3 text-sm font-semibold">
            {strings.physicalGroup}
          </h3>
          <div
            className="flex h-3 overflow-hidden rounded-sm bg-background"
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
          <div className="mt-3 flex flex-wrap gap-5">
            {states.map((state) => (
              <button
                type="button"
                key={state}
                className="text-left text-sm"
                onClick={() => onDetail(state)}
              >
                {strings.metrics[state]} <strong>{physical[state]}</strong>
              </button>
            ))}
          </div>
        </div>
        <div className="border-border md:border-l md:pl-6">
          <h3 className="mb-3 text-sm font-semibold">
            {strings.administrative}
          </h3>
          {['closed', 'overdue'].map((state) => (
            <button
              type="button"
              key={state}
              className="flex w-full justify-between gap-4 py-1 text-sm"
              onClick={() => onDetail(state)}
            >
              {strings.metrics[state]}
              <strong>{physical[state]}</strong>
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}
