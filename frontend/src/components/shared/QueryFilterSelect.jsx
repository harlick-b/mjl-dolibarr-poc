import { useEffect, useState } from 'react'
import { useAccess } from '@/context/AccessProvider'
import { ApiUrls } from '@/data/ApiUrls'
import { useFilterOptions } from '@/hooks/useFilterOptions'
import { Select } from '@/components/ui/select'
import { Button } from '@/components/ui/button'
import { Pagination } from '@/components/shared/Pagination'
import { cursorFrom } from '@/helpers/pagination'
import { strings } from '@/locales/fr/ListFilters'
import { strings as common } from '@/locales/fr/common'
import { AgentSearchPanel } from './AgentSearchPanel'
import * as Popover from '@radix-ui/react-popover'
import { UsersRound } from 'lucide-react'

export function QueryFilterSelect({
  kind,
  path = '/audit-events/filter-options',
  value = '',
  valueLabel = '',
  onChange,
  onDenied,
  onResolvedLabel,
  searchable = false,
  compact = false,
}) {
  const { user } = useAccess()
  const scope = `${path}:${kind}`
  const [previousScope, setPreviousScope] = useState(scope)
  const [cursor, setCursor] = useState('')
  const [draft, setDraft] = useState('')
  const [search, setSearch] = useState('')
  const [open, setOpen] = useState(false)
  useEffect(() => {
    if (!searchable || draft === search) return
    const timer = setTimeout(() => {
      setSearch(draft)
      setCursor('')
    }, 250)
    return () => clearTimeout(timer)
  }, [draft, search, searchable])
  if (previousScope !== scope) {
    setPreviousScope(scope)
    setCursor('')
  }
  const resource =
    path === '/audit-events/filter-options'
      ? ApiUrls.auditFilterOptions
      : path.startsWith('/api/v1/')
        ? path
        : `/api/v1${path}`
  const paginationPath =
    resource === ApiUrls.auditFilterOptions
      ? `${path}/`
      : resource.slice('/api/v1'.length)
  const { query, selectedQuery } = useFilterOptions({
    userId: user.id,
    resource,
    path,
    kind,
    search,
    cursor,
    selected: value,
    searchable,
    onDenied,
  })
  const selected =
    query.data?.find((row) => row.id === value) ||
    selectedQuery.data?.find((row) => row.id === value)
  useEffect(() => {
    onResolvedLabel?.(value ? selected?.label || '' : '')
  }, [onResolvedLabel, selected?.label, value])
  const pagination = (
    <Pagination
      label="Pages des options"
      canPrevious={Boolean(query.data?.previous)}
      canNext={Boolean(query.data?.next)}
      busy={query.isFetching}
      onPrevious={() =>
        setCursor(cursorFrom(query.data.previous, paginationPath))
      }
      onNext={() => setCursor(cursorFrom(query.data.next, paginationPath))}
    />
  )
  return (
    <div className="grid gap-2">
      <label>
        <span className={compact ? 'sr-only' : undefined}>{strings[kind]}</span>
        {searchable ? (
          <Popover.Root open={open} onOpenChange={setOpen}>
            <Popover.Trigger asChild>
              <Button
                type="button"
                variant="outline"
                disabled={query.isPending || query.isError}
                className={
                  compact
                    ? 'w-auto justify-center px-3 text-[0.8125rem] font-normal data-[state=open]:border-primary data-[state=open]:bg-selected'
                    : 'w-full justify-between font-normal'
                }
                aria-label={
                  compact
                    ? value
                      ? strings.formatString(strings.oneSelected, {
                          label: strings[kind],
                        })
                      : strings[kind]
                    : undefined
                }
              >
                {compact ? (
                  <>
                    <UsersRound size={16} aria-hidden="true" />
                    {strings.agentTrigger}
                    {value ? ' (1)' : ''}
                  </>
                ) : (
                  selected?.label ||
                  valueLabel ||
                  (value ? strings[kind] : strings.all)
                )}
              </Button>
            </Popover.Trigger>
            <Popover.Portal>
              <Popover.Content
                align={compact ? 'end' : 'start'}
                sideOffset={6}
                className="z-50"
              >
                <AgentSearchPanel
                  title={strings[kind]}
                  searchLabel={`Rechercher un ${strings[kind]}…`}
                  value={draft}
                  onChange={setDraft}
                  onClose={() => setOpen(false)}
                  className="w-[min(300px,calc(100vw-24px))]"
                  footer={
                    !query.isPending && !query.data?.length ? (
                      <p className="px-3 py-2 text-sm text-muted-foreground">
                        {kind === 'agent'
                          ? strings.noAgentMatch
                          : strings.noOptionMatch}
                      </p>
                    ) : null
                  }
                >
                  {query.data?.map((row) => (
                    <Popover.Close asChild key={row.id}>
                      <Button
                        type="button"
                        role="option"
                        aria-selected={value === row.id}
                        variant="unstyled"
                        className="rounded-control px-3 py-2 text-left hover:bg-selected aria-selected:bg-selected"
                        onClick={() => onChange(row.id, row.label)}
                      >
                        {row.label}
                      </Button>
                    </Popover.Close>
                  ))}
                </AgentSearchPanel>
                {pagination && <div className="mt-2">{pagination}</div>}
              </Popover.Content>
            </Popover.Portal>
          </Popover.Root>
        ) : (
          <Select
            value={value}
            onChange={(event) => onChange(event.target.value)}
            disabled={query.isPending || query.isError}
          >
            <option value="">{strings.all}</option>
            {value && !query.data?.some((row) => row.id === value) && (
              <option value={value}>{strings[kind]}</option>
            )}
            {query.data?.map((row) => (
              <option key={row.id} value={row.id}>
                {row.label}
              </option>
            ))}
          </Select>
        )}
      </label>
      {query.isError && (
        <Button type="button" variant="outline" onClick={() => query.refetch()}>
          {strings.unavailable}. {common.retry}
        </Button>
      )}
      {!searchable && pagination}
    </div>
  )
}
