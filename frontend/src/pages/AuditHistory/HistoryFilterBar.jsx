import { useCallback, useState } from 'react'
import * as Popover from '@radix-ui/react-popover'
import { Search } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/select'
import { DatePicker } from '@/components/shared/DatePicker'
import { QueryFilterSelect } from '@/components/shared/QueryFilterSelect'
import { strings as filtersText } from '@/locales/fr/ListFilters'

export function HistoryFilterBar({
  role,
  search,
  open,
  setOpen,
  onApply,
  onReset,
  onDenied,
}) {
  const [draft, setDraft] = useState(search)
  const [searchText, setSearchText] = useState(search.q || '')
  const [dateError, setDateError] = useState(false)
  const [resolvedLabels, setResolvedLabels] = useState({})
  const active = Object.entries(search).filter(
    ([key, value]) => key !== 'q' && value,
  )
  const update = (key, value) => {
    setDateError(false)
    setDraft((current) => ({ ...current, [key]: value }))
  }
  const apply = () => {
    if (draft.date_from && draft.date_to && draft.date_from > draft.date_to) {
      setDateError(true)
      return
    }
    onApply({ ...draft, q: searchText })
  }
  const toggle = (next) => {
    if (next) setDraft(search)
    setDateError(false)
    setOpen(next)
  }
  const labelFor = {
    project: 'Projet',
    actor: 'Auteur',
    activity: 'Élément concerné',
    action: 'Catégorie',
    record_type: 'Type de dossier',
    date_from: 'Du',
    date_to: 'Au',
  }
  const valueFor = {
    activity: 'Activité',
    funding_request: 'Demande de complément de financement',
    disbursement_request: 'Demande de décaissement',
    virement_request: 'Demande de virement',
    reversement_request: 'Demande de reversement',
    zero_spending_declaration: 'Déclaration sans dépense',
    pta: 'PTA',
  }
  const setResolvedLabel = useCallback(
    (key, label) =>
      setResolvedLabels((current) =>
        current[key] === label ? current : { ...current, [key]: label },
      ),
    [],
  )
  const projectLabel = useCallback(
    (label) => setResolvedLabel('project', label),
    [setResolvedLabel],
  )
  const actorLabel = useCallback(
    (label) => setResolvedLabel('actor', label),
    [setResolvedLabel],
  )
  const activityLabel = useCallback(
    (label) => setResolvedLabel('activity', label),
    [setResolvedLabel],
  )
  const actionLabel = useCallback(
    (label) => setResolvedLabel('action', label),
    [setResolvedLabel],
  )
  const project = (
    <QueryFilterSelect
      kind="project"
      onDenied={onDenied}
      value={draft.project || ''}
      onChange={(value) => update('project', value)}
    />
  )
  const adminFilters = role === 'admin' && (
    <>
      <QueryFilterSelect
        kind="actor"
        onDenied={onDenied}
        value={draft.actor || ''}
        onChange={(value) => update('actor', value)}
        searchable
      />
      <QueryFilterSelect
        kind="activity"
        onDenied={onDenied}
        value={draft.activity || ''}
        onChange={(value) => update('activity', value)}
        searchable
      />
      <QueryFilterSelect
        kind="action"
        onDenied={onDenied}
        value={draft.action || ''}
        onChange={(value) => update('action', value)}
      />
    </>
  )
  const appliedResolvers = (
    <div className="hidden" aria-hidden="true">
      {search.project && (
        <QueryFilterSelect
          kind="project"
          onDenied={onDenied}
          onResolvedLabel={projectLabel}
          value={search.project}
          searchable
        />
      )}
      {search.actor && (
        <QueryFilterSelect
          kind="actor"
          onDenied={onDenied}
          onResolvedLabel={actorLabel}
          value={search.actor}
          searchable
        />
      )}
      {search.activity && (
        <QueryFilterSelect
          kind="activity"
          onDenied={onDenied}
          onResolvedLabel={activityLabel}
          value={search.activity}
          searchable
        />
      )}
      {search.action && (
        <QueryFilterSelect
          kind="action"
          onDenied={onDenied}
          onResolvedLabel={actionLabel}
          value={search.action}
          searchable
        />
      )}
    </div>
  )
  return (
    <div className="relative border-b border-border">
      <div className="flex flex-wrap items-center gap-3 p-4">
        <label className="relative min-w-0 max-w-[620px] flex-1">
          <Search
            aria-hidden="true"
            className="pointer-events-none absolute left-3 top-3 size-4 text-muted-foreground"
          />
          <span className="sr-only">
            Rechercher une action, un utilisateur ou un élément
          </span>
          <input
            className="h-10 w-full rounded-control border border-strong-border bg-white py-2 pl-10 pr-3 text-[0.8125rem]"
            placeholder="Rechercher une action, un utilisateur ou un élément…"
            value={searchText}
            maxLength={200}
            onChange={(event) => setSearchText(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') onApply({ ...search, q: searchText })
            }}
          />
        </label>
        <Popover.Root open={open} onOpenChange={toggle}>
          <Popover.Trigger asChild>
            <Button type="button" variant="outline">
              Filtres
            </Button>
          </Popover.Trigger>
          <Popover.Portal>
            <Popover.Content
              align="end"
              sideOffset={8}
              collisionPadding={16}
              aria-label="Filtres de l’historique"
              className="z-40 w-[min(400px,calc(100vw-32px))] max-h-[var(--radix-popover-content-available-height)] overflow-y-auto overscroll-contain rounded-panel border border-border bg-white p-4 shadow-lg"
            >
              <div className="mb-3 flex items-center justify-between">
                <strong className="text-sm">Filtres</strong>
                <Popover.Close asChild>
                  <Button type="button" variant="link">
                    Fermer
                  </Button>
                </Popover.Close>
              </div>
              <div className="grid grid-cols-2 gap-3 text-xs text-muted-foreground [&>div]:col-span-2 [&>label]:grid [&>label]:gap-1">
                <label>
                  Date de début
                  <DatePicker
                    label="Date de début de période"
                    value={draft.date_from || ''}
                    max={draft.date_to || undefined}
                    onChange={(value) => update('date_from', value)}
                    optional
                  />
                </label>
                <label>
                  Date de fin
                  <DatePicker
                    label="Date de fin de période"
                    value={draft.date_to || ''}
                    min={draft.date_from || undefined}
                    onChange={(value) => update('date_to', value)}
                    optional
                  />
                </label>
                {project}
                {adminFilters}
                {role === 'validator' && (
                  <label className="col-span-2">
                    Type de dossier
                    <Select
                      value={draft.record_type || ''}
                      onChange={(event) =>
                        update('record_type', event.target.value)
                      }
                    >
                      <option value="">Tous</option>
                      {Object.entries(valueFor).map(([value, label]) => (
                        <option key={value} value={value}>
                          {label}
                        </option>
                      ))}
                      <option value="event">Événement non regroupé</option>
                    </Select>
                  </label>
                )}
              </div>
              {dateError && (
                <p role="alert" className="mt-3 text-sm text-danger">
                  {filtersText.invalidDateRange}
                </p>
              )}
              <div className="sticky -bottom-4 mt-4 flex justify-end gap-2 border-t border-border bg-white pt-3 pb-1">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setDateError(false)
                    setDraft(
                      Object.fromEntries(
                        Object.keys({ ...search, ...draft }).map((key) => [
                          key,
                          key === 'q' ? searchText : '',
                        ]),
                      ),
                    )
                  }}
                >
                  {filtersText.reset}
                </Button>
                <Button type="button" onClick={apply}>
                  Appliquer
                </Button>
              </div>
            </Popover.Content>
          </Popover.Portal>
        </Popover.Root>
      </div>
      {active.length > 0 && (
        <div className="flex flex-wrap gap-2 px-4 pb-3">
          {active.map(([key, value]) => (
            <Button
              key={key}
              type="button"
              variant="outline"
              className="h-8 max-w-full rounded-full text-xs"
              onClick={() => onApply({ ...search, [key]: '' })}
            >
              {labelFor[key] || key} :{' '}
              {resolvedLabels[key] ||
                valueFor[value] ||
                (key === 'date_from' || key === 'date_to'
                  ? value
                  : key === 'record_type'
                    ? value
                    : 'Sélection active')}{' '}
              ×
            </Button>
          ))}
        </div>
      )}
      {appliedResolvers}
      {active.length > 0 && (
        <Button
          type="button"
          variant="link"
          className="mx-4 mb-3"
          onClick={onReset}
        >
          {filtersText.reset}
        </Button>
      )}
    </div>
  )
}
