import { useEffect } from 'react'
import { Select } from '@/components/ui/select'
import { Button } from '@/components/ui/button'
import { DatePicker } from '@/components/shared/DatePicker'
import { Pagination } from '@/components/shared/Pagination'
import { useScopedPagination } from '@/hooks/useScopedPagination'
import { useDashboardRead } from '@/hooks/useDashboardReport'
import { cursorFrom } from '@/helpers/pagination'
import { strings } from '@/locales/fr/ConsolidatedDashboard'

function ScopeChoice({
  userId,
  kind,
  value,
  params,
  onChange,
  onSingle,
  onUnavailable,
}) {
  const [cursor, setCursor] = useScopedPagination(JSON.stringify(params))
  const query = useDashboardRead({
    userId,
    resource: 'options',
    params: { ...params, kind, cursor },
  })
  const selected = useDashboardRead({
    userId,
    resource: 'options',
    params: { ...params, kind, selected: value },
    enabled: Boolean(value),
  })
  const rows = query.data?.data || []
  const selectedRow = selected.data?.data?.[0]
  const count = query.data?.count
  const onlyId = count === 1 ? rows[0]?.id : undefined
  useEffect(() => {
    if (onlyId) onSingle?.(onlyId)
  }, [onlyId, onSingle])
  useEffect(() => {
    if (value && count > 0 && selected.isSuccess && !selectedRow)
      onUnavailable?.()
  }, [value, count, selected.isSuccess, selectedRow, onUnavailable])
  if (query.isError)
    return (
      <div className="text-sm">
        <p>{strings.error}</p>
        <Button variant="outline" onClick={() => query.refetch()}>
          {strings.choices}
        </Button>
      </div>
    )
  if (count === 0 && kind !== 'year') return null
  if (count === 1 && (!value || rows[0]?.id === value))
    return (
      <div className="grid w-full gap-1 text-[0.8125rem] sm:w-[180px]">
        <span className="text-muted-foreground">{strings[kind]}</span>
        <span>{rows[0]?.label}</span>
      </div>
    )
  return (
    <div
      className={`grid w-full min-w-0 gap-1 text-[0.8125rem] sm:w-48 ${kind === 'project' ? 'sm:w-[355px]' : kind === 'year' ? 'sm:w-[180px]' : 'sm:w-[204px]'}`}
    >
      <label htmlFor={`dashboard-${kind}`}>{strings[kind]}</label>
      <Select
        id={`dashboard-${kind}`}
        aria-label={strings[kind]}
        value={value}
        onChange={(event) => {
          setCursor('')
          onChange(event.target.value)
        }}
        className="text-[0.8125rem] font-normal"
        disabled={query.isPending}
      >
        {kind !== 'year' && (
          <option value="">
            {kind === 'partner' ? strings.allPartners : strings.allProjects}
          </option>
        )}
        {selectedRow && !rows.some((row) => row.id === selectedRow.id) && (
          <option value={selectedRow.id}>{selectedRow.label}</option>
        )}
        {rows.map((row) => (
          <option key={row.id} value={row.id}>
            {row.label}
          </option>
        ))}
      </Select>
      <Pagination
        label={strings.choices}
        canNext={Boolean(query.data?.next)}
        canPrevious={Boolean(query.data?.previous)}
        onNext={() =>
          setCursor(cursorFrom(query.data.next, '/dashboard/options/'))
        }
        onPrevious={() =>
          setCursor(cursorFrom(query.data.previous, '/dashboard/options/'))
        }
        busy={query.isFetching}
        size="sm"
      />
    </div>
  )
}

export function DashboardFilters({ userId, scope, update, defaults }) {
  const organization = {
    view: scope.view,
    ...(scope.partner ? { partner: scope.partner } : {}),
  }
  const changed = Boolean(
    scope.partner ||
    scope.project ||
    scope.group_by === 'partner' ||
    (scope.view === 'pta'
      ? scope.year && scope.year !== defaults.year
      : (scope.from && scope.from !== defaults.from) ||
        (scope.to && scope.to !== defaults.to)),
  )
  return (
    <div className="flex flex-wrap items-end gap-3">
      {scope.view === 'pta' ? (
        <ScopeChoice
          userId={userId}
          kind="year"
          value={scope.year || defaults.year}
          params={{ ...organization, project: scope.project }}
          onChange={(year) => update({ year, pta: '' })}
          onUnavailable={() => {
            if (!scope.pta && scope.year !== defaults.year)
              update({ year: defaults.year })
          }}
        />
      ) : (
        <>
          <label className="grid w-full gap-1 text-[0.8125rem] sm:w-[204px]">
            {strings.from}
            <DatePicker
              value={scope.from || defaults.from}
              onChange={(from) => update({ from })}
              className="px-3 text-[0.8125rem] whitespace-nowrap"
              label={strings.from}
            />
          </label>
          <label className="grid w-full gap-1 text-[0.8125rem] sm:w-[204px]">
            {strings.to}
            <DatePicker
              value={scope.to || defaults.to}
              onChange={(to) => update({ to })}
              className="px-3 text-[0.8125rem] whitespace-nowrap"
              label={strings.to}
            />
          </label>
        </>
      )}
      <ScopeChoice
        userId={userId}
        kind="partner"
        value={scope.partner || ''}
        params={{ view: scope.view }}
        onChange={(partner) => update({ partner, project: '', pta: '' })}
      />
      <ScopeChoice
        userId={userId}
        kind="project"
        value={scope.project || ''}
        params={organization}
        onChange={(project) => update({ project, pta: '' })}
        onSingle={(project) => {
          if (scope.partner && !scope.project) update({ project, pta: '' })
        }}
      />
      {changed && (
        <Button
          type="button"
          variant="link"
          className="min-h-10 text-[0.8125rem] font-normal"
          onClick={() =>
            update({
              partner: '',
              project: '',
              pta: '',
              group_by: 'project',
              ...(scope.view === 'pta'
                ? { year: defaults.year }
                : { from: defaults.from, to: defaults.to }),
            })
          }
        >
          {strings.reset}
        </Button>
      )}
    </div>
  )
}
