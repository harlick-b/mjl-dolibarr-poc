import { ActivityExplorerFilters } from '@/components/shared/ActivityExplorerFilters'
import { EmptyContent } from '@/components/shared/EmptyContent'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { AgentNames } from '@/components/shared/AgentNames'
import { Pagination } from '@/components/shared/Pagination'
import { Button } from '@/components/ui/button'
import { ApiUrls } from '@/data/ApiUrls'
import { activityLocation } from '@/helpers/activity-navigation'
import { formatDate, formatXof } from '@/helpers/format'
import { executionAdministrativeStatus } from '../lib/administrative-status'
import { strings as filterText } from '@/locales/fr/ListFilters'
import { strings } from '@/locales/fr/ExecutionView'
import { Link } from '@tanstack/react-router'
import { Helmet } from 'react-helmet-async'
import { appTitle } from '@/data/Branding'

export function ExecutionList({
  result,
  permissions,
  onPage,
  embedded = false,
  filters = {},
  onFilterChange,
  ptaId,
}) {
  const canReadExecution =
    !permissions || permissions.includes('execution.read')
  const canReadExpense = !permissions || permissions.includes('expense.read')
  const canReadFinance =
    canReadExpense && (!permissions || permissions.includes('finance.read'))
  const filtered = Boolean(
    filters.q || filters.state || filters.agent || filters.from || filters.to,
  )
  const rows = result?.data || []
  const stateOptions = [
    ['', filterText.all],
    ['ongoing', filterText.ongoing],
    ['physical', filterText.physical],
    ['review', filterText.review],
    ['transfer', filterText.transfer],
    ['reversal', filterText.reversal],
    ['ready', filterText.ready],
    ['closed', filterText.closed],
  ]
    .filter(
      ([value]) =>
        (canReadExecution || !['ongoing', 'physical'].includes(value)) &&
        (canReadFinance ||
          !['review', 'transfer', 'reversal', 'ready'].includes(value)),
    )
    .map(([value, label]) => ({ value, label }))
  const quickStates = (
    canReadFinance ? ['ongoing', 'review', 'reversal'] : ['ongoing']
  )
    .filter((value) => canReadExecution || value !== 'ongoing')
    .map((value) => ({
      value,
      label: filterText[value],
    }))
  return (
    <section className="grid gap-5">
      <Helmet>
        <title>{appTitle(strings.listTitle)}</title>
      </Helmet>
      {!embedded && (
        <h1 className="text-2xl font-semibold text-navy">
          {strings.listTitle}
        </h1>
      )}
      <div className="min-w-0 overflow-hidden rounded-card border border-border bg-white">
        <ActivityExplorerFilters
          value={filters}
          onChange={(values) => onFilterChange?.(values)}
          agentPath={ptaId ? ApiUrls.ptaExecutionAgents(ptaId) : undefined}
          searchLabel={filterText.searchActivity}
          stateLabel={filterText.state}
          stateOptions={stateOptions}
          filterStates={stateOptions.filter((option) => option.value)}
          quickStates={quickStates}
          dates
          disabled={!ptaId}
        />
        <p className="border-b border-border px-5 py-4 text-sm">
          {strings.formatString(
            (result?.count ?? rows.length) > 1
              ? strings.activitiesCountPlural
              : strings.activitiesCount,
            {
              count: result?.count ?? rows.length,
            },
          )}
        </p>
        <div className="overflow-x-auto">
          <table className="w-full table-auto text-left text-[0.8125rem] leading-5 [&_th]:align-top [&_td]:wrap-anywhere">
            {rows.length > 0 && (
              <thead className="bg-background border-b border-border">
                <tr>
                  {strings.listColumns
                    .filter(
                      (_, index) =>
                        (index !== 2 || canReadExecution) &&
                        (index !== 3 || canReadExpense) &&
                        (index !== 5 || canReadFinance),
                    )
                    .map((label) => (
                      <th
                        key={label}
                        className="px-3 py-3 align-top font-medium"
                      >
                        {label}
                      </th>
                    ))}
                </tr>
              </thead>
            )}
            <tbody>
              {rows.length ? (
                rows.map((row) => {
                  const administrativeStatus =
                    executionAdministrativeStatus(row)
                  return (
                    <tr
                      key={row.id}
                      className="border-b border-border align-top last:border-0"
                    >
                      <td className="min-w-0 px-3 py-3">
                        <Link
                          className="block break-words font-medium text-primary"
                          {...activityLocation(
                            row,
                            canReadExecution ? 'realization' : 'finance',
                          )}
                          title={row.name}
                        >
                          {row.name}
                        </Link>
                        <small className="mt-1 block break-words text-muted-foreground">
                          {row.reference}
                        </small>
                      </td>
                      <td className="whitespace-nowrap px-3 py-3">
                        {formatDate(row.planned_start)}
                        <small className="block mt-1 text-muted-foreground">
                          au {formatDate(row.planned_end)}
                        </small>
                      </td>
                      {canReadExecution && (
                        <td className="px-3 py-3">
                          <strong>
                            {row.works_completed
                              ? strings.completedLabel
                              : strings.ongoingLabel}
                          </strong>
                          <small className="block mt-1 text-muted-foreground">
                            {row.completed_tasks ?? 0} / {row.task_count ?? 0}{' '}
                            {(row.task_count ?? 0) > 1
                              ? 'tâches terminées'
                              : 'tâche terminée'}
                          </small>
                        </td>
                      )}
                      {canReadExpense && (
                        <td className="px-3 py-3 text-right">
                          <strong className="whitespace-nowrap">
                            {row.spending_total === null
                              ? strings.notProvided
                              : formatXof(row.spending_total)}
                          </strong>
                          <small className="block mt-1 text-muted-foreground">
                            {strings.formatString(strings.authorizedAmount, {
                              amount: formatXof(row.approved_allocation),
                            })}
                          </small>
                          {!row.works_completed && (
                            <small className="block mt-1 text-muted-foreground">
                              {strings.partialSpending}
                            </small>
                          )}
                        </td>
                      )}
                      <td className="px-3 py-3">
                        <AgentNames activityId={row.id} names={row.agents} />
                      </td>
                      {canReadFinance && (
                        <td className="px-3 py-3">
                          <StatusBadge variant={administrativeStatus.variant}>
                            {
                              strings.executionAdministrativeStatuses[
                                administrativeStatus.code
                              ]
                            }
                          </StatusBadge>
                        </td>
                      )}
                      <td className="px-3 py-3 text-right">
                        <Button
                          asChild
                          variant="outline"
                          size="sm"
                          className="min-w-24 whitespace-nowrap"
                        >
                          <Link
                            {...activityLocation(
                              row,
                              canReadExecution ? 'realization' : 'finance',
                            )}
                          >
                            {strings.followUp}
                          </Link>
                        </Button>
                      </td>
                    </tr>
                  )
                })
              ) : (
                <tr>
                  <td colSpan={7}>
                    <EmptyContent
                      kind={
                        filtered
                          ? 'activitySearch'
                          : ptaId
                            ? 'execution'
                            : 'executionNoPta'
                      }
                      large
                    />
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
      <Pagination
        label={strings.listPagination}
        canPrevious={Boolean(result?.previous)}
        canNext={Boolean(result?.next)}
        previousLabel={strings.previousPage}
        nextLabel={strings.nextPage}
        onPrevious={() => onPage(result.previous)}
        onNext={() => onPage(result.next)}
      />
    </section>
  )
}
