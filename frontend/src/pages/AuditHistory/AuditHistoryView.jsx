import { Urls } from '@/data/Urls'
import { activityLocation } from '@/helpers/activity-navigation'
import { EventDetails } from './EventDetails'
import { formatDateTime } from '@/helpers/format'
import { ListFilters } from '@/components/shared/ListFilters'
import { QueryFilterSelect } from '@/components/shared/QueryFilterSelect'
import { strings as filtersText } from '@/locales/fr/ListFilters'
import { EmptyContent } from '@/components/shared/EmptyContent'
import { Button } from '@/components/ui/button'
import { DatePicker } from '@/components/shared/DatePicker'
import { Panel } from '@/components/shared/layout'
import useGetUser from '@/hooks/useGetUser'
import { authorization } from '@/helpers/userRoles'
import { PageLoading, RefreshIndicator } from '@/components/shared/PageLoading'
import { strings } from '@/locales/fr/AuditHistoryView'
import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useSearch } from '@tanstack/react-router'
import { Helmet } from 'react-helmet-async'
import { appTitle } from '@/data/Branding'
import { toast } from 'sonner'
import { cursorFrom } from '@/helpers/pagination'
import { deliverBlobDownload } from '@/helpers/download'
import { RetryableError } from '@/components/shared/RetryableError'
import { AccessDeniedState } from '@/components/shared/AccessDeniedState'
import { useScopedPagination } from '@/hooks/useScopedPagination'
import { Pagination } from '@/components/shared/Pagination'
import { useAuditHistory } from '@/hooks/useAuditHistory'
import { useAuditGroups } from '@/hooks/useAuditGroups'
import { useAuditGroupEvents } from '@/hooks/useAuditGroupEvents'
import { useAuditExport } from '@/hooks/useAuditExport'
import { Modal } from '@/components/shared/BusinessModal'
import { HistoryFilterBar } from './HistoryFilterBar'
import { auditAttribution } from './auditAttribution'

function pendingActivityChange(context) {
  if (!context?.approved_revision_id) return null
  const stage = {
    amendment_draft: strings.preparing,
    submitted: strings.awaitingSupervisor,
    prevalidated: strings.awaitingValidator,
    returned_supervisor: strings.correctionRequested,
    returned_validator: strings.correctionRequested,
  }[context.state]
  const kind = context.amendment_id
    ? strings.modification
    : context.withdrawal_id
      ? strings.withdrawal
      : context.transfer_id
        ? strings.transfer
        : null
  return kind && stage ? `${kind} ${stage}` : null
}

const historyRoot = ['audit-history']

const outcomeLabels = {
  ok: 'Succès',
  sent: 'Envoyé',
  failed: 'Échec enregistré',
  pending: 'En attente',
  limited: 'Limité',
}

export function AuditHistoryView() {
  const session = useGetUser()
  if (session.isPending) return <HistoryLoading />
  if (!authorization(session.data).can('audit'))
    return <AccessDeniedState role={session.data?.user?.role} />
  return <History session={session.data} onDenied={() => {}} />
}

function History({ session, onDenied }) {
  const client = useQueryClient()
  const navigate = useNavigate()
  const search = useSearch({ strict: false })
  const [denied, setDenied] = useState(false)
  const [selected, setSelected] = useState(null)
  const [filterOpen, setFilterOpen] = useState(false)
  const canExport =
    !Array.isArray(session.user.permissions) ||
    ['history.business_export', 'history.administration_export'].some((key) =>
      session.user.permissions.includes(key),
    )
  const isValidator =
    (session.user.role_profile ?? session.user.role) === 'VALIDATEUR_DEFINITIF'
  const handleDenied = (error) => {
    if (![401, 403, 404].includes(error.status)) return
    download.cancel()
    setDenied(true)
    const scope = {
      predicate: ({ queryKey }) =>
        queryKey[0] === 'audit-history' ||
        queryKey[0] === 'audit-groups' ||
        queryKey[0] === 'audit-group-events' ||
        (queryKey[0] === 'filter-options' &&
          queryKey[2] === '/audit-events/filter-options'),
    }
    void client.cancelQueries(scope)
    client.removeQueries(scope)
    onDenied()
  }
  const filters = Object.fromEntries(
    ['q', 'action', 'actor', 'activity', 'project', 'date_from', 'date_to']
      .filter((key) => search[key])
      .map((key) => [key, search[key]]),
  )
  const groupFilters = Object.fromEntries(
    ['q', 'project', 'record_type', 'date_from', 'date_to']
      .filter((key) => search[key])
      .map((key) => [key, search[key]]),
  )
  const filterQuery = new URLSearchParams(filters).toString()
  const groupFilterQuery = new URLSearchParams(groupFilters).toString()
  const activeFilterQuery = isValidator ? groupFilterQuery : filterQuery
  const [cursor, setCursor] = useScopedPagination(activeFilterQuery, '')
  const applySearch = (values) => {
    const next = { ...search, ...values }
    Object.entries(values).forEach(([key, value]) => {
      if (!value) delete next[key]
    })
    return next
  }
  const changeFilters = (values) => {
    setCursor('')
    return navigate({ to: Urls.history, search: applySearch(values) })
  }
  const resetFilters = () => {
    setCursor('')
    return navigate({ to: Urls.history, search: {} })
  }
  const canOpenActivity = authorization(session).can('business')
  const result = useAuditHistory({
    userId: session.user.id,
    cursor: isValidator ? '' : cursor,
    filters,
    enabled: !denied,
    onDenied: handleDenied,
  })
  const groups = useAuditGroups({
    userId: session.user.id,
    cursor,
    filters: groupFilters,
    enabled: !denied && isValidator,
    onDenied: handleDenied,
  })
  const groupEvents = useAuditGroupEvents({
    userId: session.user.id,
    recordType: selected?.record_type,
    recordId: selected?.record_id,
    cursor: selected?.cursor || '',
    enabled: Boolean(isValidator && selected),
    onDenied: handleDenied,
  })
  const download = useAuditExport({
    csrf: session.csrf,
    filters: isValidator ? groupFilters : filters,
    onDenied: handleDenied,
    onSuccess: async ({ blob, filename }) => {
      deliverBlobDownload({ blob, filename })
      await client.invalidateQueries({ queryKey: historyRoot })
      toast.success(strings.exported)
    },
  })
  if (denied) return <AccessDeniedState role={session.user.role} />
  if (isValidator && groups.isPending) return <HistoryLoading />
  if (isValidator && groups.isError)
    return (
      <RetryableError page onRetry={() => void groups.refetch()}>
        {strings.unavailable}
        {groupFilterQuery && (
          <Button variant="outline" onClick={resetFilters}>
            {filtersText.reset}
          </Button>
        )}
      </RetryableError>
    )
  const groupedResponse =
    isValidator &&
    (!groups.data?.length || groups.data.some((item) => item.record_type))
  if (groupedResponse)
    return (
      <ValidatorHistory
        search={search}
        data={groups.data}
        fetching={groups.isFetching}
        selected={selected}
        setSelected={setSelected}
        groupEvents={groupEvents}
        onReset={resetFilters}
        onApply={(values) => {
          setCursor('')
          setFilterOpen(false)
          void navigate({ to: Urls.history, search: applySearch(values) })
        }}
        setCursor={setCursor}
        filterOpen={filterOpen}
        setFilterOpen={setFilterOpen}
        canExport={canExport}
        download={download}
        onDenied={handleDenied}
        canOpenActivity={canOpenActivity}
      />
    )
  if (result.isPending) return <HistoryLoading />
  if (result.isError)
    return (
      <RetryableError page onRetry={() => void result.refetch()}>
        {strings.unavailable}
        {filterQuery && (
          <Button variant="outline" onClick={resetFilters}>
            {filtersText.reset}
          </Button>
        )}
      </RetryableError>
    )
  const move = (link) => setCursor(cursorFrom(link, '/audit-events/'))
  return (
    <section className="grid gap-6" aria-busy={result.isFetching}>
      <Helmet>
        <title>{appTitle('Historique')}</title>
      </Helmet>
      <div
        className="flex justify-between items-center gap-5 flex-wrap [&_h1]:text-navy [&_h1]:font-semibold [&_h1]:text-2xl [&_nav]:flex [&_nav]:gap-5 max-[641px]:items-start"
        data-ui="planning-heading"
      >
        <RefreshIndicator active={result.isFetching} />
        <div>
          <h1>Historique</h1>
        </div>
        {canExport && (
          <Button
            variant="outline"
            loading={download.isPending}
            disabled={download.isPending || result.data.count === 0}
            onClick={() => download.run()}
            type="button"
          >
            Exporter le CSV
          </Button>
        )}
      </div>
      <Panel as="div" className="overflow-visible p-0 gap-0">
        {isValidator ? (
          <ListFilters
            value={search.q || ''}
            onSearch={(q) => changeFilters({ q })}
            label={filtersText.searchHistory}
            active={Object.keys(filters).some((key) => key !== 'q')}
            onReset={resetFilters}
          >
            {['activity', 'actor', 'action', 'project'].map((kind) => (
              <QueryFilterSelect
                key={kind}
                kind={kind}
                onDenied={handleDenied}
                value={search[kind]}
                onChange={(value) => changeFilters({ [kind]: value })}
              />
            ))}
            <label>
              {filtersText.from}
              <DatePicker
                label="Date de début de période"
                value={search.date_from || ''}
                max={search.date_to || undefined}
                onChange={(date_from) => changeFilters({ date_from })}
                optional
              />
            </label>
            <label>
              {filtersText.to}
              <DatePicker
                label="Date de fin de période"
                value={search.date_to || ''}
                min={search.date_from || undefined}
                onChange={(date_to) => changeFilters({ date_to })}
                optional
              />
            </label>
          </ListFilters>
        ) : (
          <HistoryFilterBar
            key={JSON.stringify(search)}
            role="admin"
            search={search}
            open={filterOpen}
            setOpen={setFilterOpen}
            onDenied={handleDenied}
            onApply={(values) => {
              setCursor('')
              setFilterOpen(false)
              void navigate({ to: Urls.history, search: applySearch(values) })
            }}
            onReset={resetFilters}
          />
        )}
        <div className="flex justify-between border-b border-border px-5 py-3.5 text-[0.8125rem]">
          <span>
            {result.data.count}{' '}
            {result.data.count > 1
              ? strings.eventsPlural
              : strings.eventsSingular}
          </span>
          <span className="text-muted-foreground">{strings.newestFirst}</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm min-w-190 mt-4 mr-0 mb-6 ml-0 p-0 border-t border-t-border list-none [&_th]:bg-background [&_th]:font-medium [&_th]:p-3 [&_td]:p-3 [&_td]:border-b [&_td]:border-border [&_div]:grid [&_div]:gap-1 [&_time]:text-muted-foreground [&_time]:text-[0.82rem] [&_small]:text-muted-foreground [&_small]:text-[0.82rem]">
            <thead>
              <tr>
                <th>{strings.date}</th>
                <th>{strings.action}</th>
                <th>{strings.activity}</th>
                <th>{strings.author}</th>
                <th>
                  <span className="sr-only">Consultation</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {result.data.length === 0 && (
                <tr>
                  <td colSpan={5}>
                    <EmptyContent
                      kind={filterQuery ? 'filtered' : 'history'}
                      large
                    />
                  </td>
                </tr>
              )}
              {result.data.map((item) => (
                <tr key={item.id}>
                  <td>
                    <time dateTime={item.occurred_at}>
                      {formatDateTime(item.occurred_at)}
                    </time>
                  </td>
                  <td>
                    <div>
                      <strong>{item.label}</strong>
                      {item.outcome !== 'ok' && (
                        <small>
                          {outcomeLabels[item.outcome] || 'Résultat enregistré'}
                        </small>
                      )}
                    </div>
                  </td>
                  <td>
                    <div>
                      {item.activity && canOpenActivity ? (
                        <Link {...activityLocation(item.activity)}>
                          {item.activity.reference} - {item.activity.name}
                        </Link>
                      ) : item.activity ? (
                        <span>
                          {item.activity.reference} - {item.activity.name}
                        </span>
                      ) : (
                        <span>{item.subject || '-'}</span>
                      )}
                    </div>
                  </td>
                  <td>
                    <div>
                      {item.actor ? (
                        <>
                          <span>
                            {item.actor.full_name || item.actor.email}
                          </span>
                          {item.actor.full_name && (
                            <small>{item.actor.email}</small>
                          )}
                        </>
                      ) : (
                        <span>Système</span>
                      )}
                    </div>
                  </td>
                  <td>
                    <Button
                      type="button"
                      variant="link"
                      onClick={() => setSelected({ event: item })}
                    >
                      Consulter
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pagination
          label="Pages de l’historique"
          canPrevious={Boolean(result.data.previous)}
          canNext={Boolean(result.data.next)}
          busy={result.isFetching}
          onPrevious={() => move(result.data.previous)}
          onNext={() => move(result.data.next)}
        />
      </Panel>
      <Modal
        open={Boolean(selected?.event)}
        onClose={() => setSelected(null)}
        variant="drawer"
        className="w-[min(700px,100%)] max-w-full [&_h2]:wrap-anywhere"
        label={selected?.event?.label || 'Historique'}
      >
        {selected?.event && <HistoryEvent event={selected.event} />}
      </Modal>
    </section>
  )
}

function HistoryEvent({ event }) {
  return (
    <div className="grid content-start gap-5 overflow-y-auto p-6 text-sm">
      <dl className="grid gap-3 sm:grid-cols-2">
        <div>
          <dt className="text-xs text-muted-foreground">Date</dt>
          <dd>{formatDateTime(event.occurred_at)}</dd>
        </div>
        <div>
          <dt className="text-xs text-muted-foreground">
            {auditAttribution(event.action)}
          </dt>
          <dd>
            {event.actor?.full_name ||
              event.actor?.email ||
              'Utilisateur système'}
          </dd>
        </div>
        <div className="sm:col-span-2">
          <dt className="text-xs text-muted-foreground">Élément concerné</dt>
          <dd>{event.subject || event.activity?.name || '-'}</dd>
        </div>
      </dl>
      <EventDetails event={event} inline />
    </div>
  )
}

function ValidatorHistory({
  canExport,
  search,
  data,
  fetching,
  selected,
  setSelected,
  groupEvents,
  onReset,
  onApply,
  filterOpen,
  setFilterOpen,
  setCursor,
  download,
  onDenied,
  canOpenActivity,
}) {
  const eventsPath = selected
    ? `/audit-groups/${selected.record_type}/${selected.record_id}/events/`
    : '/audit-groups/'
  const move = (link) => {
    if (!link) return
    setSelected((current) => ({
      ...current,
      cursor: cursorFrom(link, eventsPath),
    }))
  }
  const groups = data || []
  const selectedEvents = groupEvents.data || []
  return (
    <section className="grid gap-6" aria-busy={fetching}>
      <Helmet>
        <title>{appTitle('Historique')}</title>
      </Helmet>
      <div className="flex items-center justify-between gap-5 flex-wrap [&_h1]:text-navy [&_h1]:font-semibold [&_h1]:text-2xl">
        <RefreshIndicator active={fetching} />
        <h1>Historique</h1>
        {canExport && (
          <Button
            variant="outline"
            loading={download.isPending}
            disabled={download.isPending || data.count === 0}
            onClick={() => download.run()}
            type="button"
          >
            Exporter le CSV
          </Button>
        )}
      </div>
      <Panel as="div" className="relative overflow-visible p-0 gap-0">
        <HistoryFilterBar
          key={JSON.stringify(search)}
          role="validator"
          search={search}
          open={filterOpen}
          setOpen={setFilterOpen}
          onApply={onApply}
          onReset={onReset}
          onDenied={onDenied}
        />
        <div className="flex justify-between border-b border-border px-5 py-3.5 text-[0.8125rem]">
          <span>
            {data.count} {data.count > 1 ? 'dossiers' : 'dossier'}
          </span>
          <span className="text-muted-foreground">
            Du plus récent au plus ancien
          </span>
        </div>
        {
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm min-w-190 [&_th]:bg-background [&_th]:font-medium [&_th]:p-3 [&_td]:p-3 [&_td]:border-b [&_td]:border-border [&_td]:break-words">
              <thead>
                <tr>
                  <th>Dossier</th>
                  <th>Situation actuelle</th>
                  <th>Dernier événement</th>
                  <th>Date</th>
                  <th>
                    <span className="sr-only">Consultation</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {!groups.length && (
                  <tr>
                    <td colSpan={5}>
                      <EmptyContent
                        kind={
                          Object.values(search).some(Boolean)
                            ? 'filtered'
                            : 'history'
                        }
                        large
                        action={
                          Object.values(search).some(Boolean) ? (
                            <Button variant="outline" onClick={onReset}>
                              {filtersText.reset}
                            </Button>
                          ) : undefined
                        }
                      />
                    </td>
                  </tr>
                )}
                {groups.map((group) => (
                  <tr key={`${group.record_type}-${group.record_id}`}>
                    <td>
                      <strong className="block">{group.name}</strong>
                      <small className="text-muted-foreground">
                        {group.record_type !== 'activity' && group.activity
                          ? [group.activity.reference, group.activity.name]
                              .filter(Boolean)
                              .join(' — ')
                          : [group.reference, group.project?.name]
                              .filter(Boolean)
                              .join(', ')}
                      </small>
                    </td>
                    <td>
                      {group.current_status_label || '—'}
                      {pendingActivityChange(group.activity_context) && (
                        <small className="block text-muted-foreground">
                          {pendingActivityChange(group.activity_context)}
                        </small>
                      )}
                    </td>
                    <td>
                      {group.latest_event?.label || 'Événement enregistré'}
                    </td>
                    <td>
                      <time dateTime={group.latest_event?.occurred_at}>
                        {formatDateTime(group.latest_event?.occurred_at)}
                      </time>
                    </td>
                    <td>
                      <Button
                        type="button"
                        variant="link"
                        className="h-auto p-0"
                        onClick={() => setSelected({ ...group, cursor: '' })}
                      >
                        Consulter
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        }
        <Pagination
          label="Pages de l’historique"
          canPrevious={Boolean(data.previous)}
          canNext={Boolean(data.next)}
          busy={fetching}
          onPrevious={() =>
            setCursor(cursorFrom(data.previous, '/audit-groups/'))
          }
          onNext={() => setCursor(cursorFrom(data.next, '/audit-groups/'))}
        />
      </Panel>
      <Modal
        open={Boolean(selected)}
        onClose={() => setSelected(null)}
        variant="drawer"
        className="w-[min(700px,100%)] max-w-full [&_h2]:wrap-anywhere"
        label={selected?.name || 'Historique'}
      >
        {selected && (
          <div className="grid min-h-0 content-start gap-5 overflow-y-auto p-6">
            <dl className="grid gap-3 text-sm sm:grid-cols-2">
              {pendingActivityChange(selected.activity_context) && (
                <div className="sm:col-span-2">
                  <dt className="text-xs text-muted-foreground">
                    {strings.pendingChange}
                  </dt>
                  <dd className="wrap-anywhere">
                    {pendingActivityChange(selected.activity_context)}
                  </dd>
                  <dd className="text-xs text-muted-foreground">
                    {strings.approvedBaseline}
                  </dd>
                </div>
              )}
              {selected.reference && (
                <div>
                  <dt className="text-xs text-muted-foreground">Référence</dt>
                  <dd className="break-words">{selected.reference}</dd>
                </div>
              )}
              <div>
                <dt className="text-xs text-muted-foreground">
                  Situation actuelle
                </dt>
                <dd className="font-medium break-words">
                  {selected.current_status_label || '—'}
                </dd>
              </div>
              <div className="sm:col-span-2">
                <dt className="text-xs text-muted-foreground">Projet</dt>
                <dd className="break-words">{selected.project?.name || '—'}</dd>
              </div>
              {selected.activity && (
                <div className="sm:col-span-2">
                  <dt className="text-xs text-muted-foreground">
                    Activité liée
                  </dt>
                  <dd className="break-words">
                    {selected.activity ? (
                      canOpenActivity ? (
                        <Link {...activityLocation(selected.activity)}>
                          {selected.activity.reference} -{' '}
                          {selected.activity.name}
                        </Link>
                      ) : (
                        `${selected.activity.reference} - ${selected.activity.name}`
                      )
                    ) : (
                      '—'
                    )}
                  </dd>
                </div>
              )}
            </dl>
            {canOpenActivity &&
              selected.record_type === 'pta' &&
              selected.project &&
              selected.reference && (
                <Link
                  to={Urls.pta}
                  params={{
                    projectId: selected.project.id,
                    year: selected.reference,
                  }}
                  search={{}}
                  className="text-[0.8125rem] text-primary"
                >
                  Voir le PTA
                </Link>
              )}
            {canOpenActivity &&
              selected.activity &&
              selected.record_type !== 'activity' && (
                <Link
                  {...activityLocation(selected.activity, 'finance')}
                  className="text-[0.8125rem] text-primary"
                >
                  Voir les demandes financières
                </Link>
              )}
            {groupEvents.isPending ? (
              <PageLoading title="Chargement de l’historique" />
            ) : groupEvents.isError ? (
              <RetryableError onRetry={() => void groupEvents.refetch()}>
                {strings.unavailable}
              </RetryableError>
            ) : (
              selectedEvents.map((event) => (
                <article
                  key={event.id}
                  className="grid gap-2 border-t border-border pt-4 wrap-anywhere"
                >
                  <h2 className="text-sm font-semibold">{event.label}</h2>
                  <time
                    className="text-xs text-muted-foreground"
                    dateTime={event.occurred_at}
                  >
                    {formatDateTime(event.occurred_at)}
                  </time>
                  <p className="text-xs text-muted-foreground">
                    {auditAttribution(event.action)}{' '}
                    {event.actor?.full_name ||
                      event.actor?.email ||
                      'Utilisateur indisponible'}
                  </p>
                  <EventDetails event={event} inline />
                </article>
              ))
            )}
            {groupEvents.data && (
              <Pagination
                label="Pages du dossier"
                canPrevious={Boolean(groupEvents.data.previous)}
                canNext={Boolean(groupEvents.data.next)}
                busy={groupEvents.isFetching}
                onPrevious={() => move(groupEvents.data.previous)}
                onNext={() => move(groupEvents.data.next)}
              />
            )}
          </div>
        )}
      </Modal>
    </section>
  )
}

export function HistoryLoading() {
  return <PageLoading title={strings.historyTitle} />
}
