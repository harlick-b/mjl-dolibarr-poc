import { AgentSearchPanel } from '@/components/shared/AgentSearchPanel'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { Modal } from '@/components/shared/BusinessModal'
import { Pagination } from '@/components/shared/Pagination'
import { RetryableError } from '@/components/shared/RetryableError'
import { Button } from '@/components/ui/button'
import { cursorFrom } from '@/helpers/pagination'
import { useAssignmentAgents } from '@/hooks/useAssignmentAgents'
import { strings } from '@/locales/fr/PlanningView'
import { LoaderCircle, X } from 'lucide-react'
import { useEffect, useState } from 'react'

function agentInitials(agent) {
  const source = agent?.full_name || agent?.email || ''
  const words = source.trim().split(/\s+/).filter(Boolean)
  return (
    words.length > 1
      ? words.map((word) => word[0]).join('')
      : source.slice(0, 2)
  )
    .slice(0, 2)
    .toUpperCase()
}

export function AssignmentModal({
  open,
  item,
  user,
  blocked,
  draft,
  setDraft,
  opener,
  onClose,
  onDenied,
  onSave,
}) {
  const [query, setQuery] = useState('')
  const [searchQuery, setSearchQuery] = useState('')
  const [cursor, setCursor] = useState('')
  const [expanded, setExpanded] = useState(false)
  const [feedback, setFeedback] = useState({ fields: {}, form: '' })
  useEffect(() => {
    const timeout = window.setTimeout(() => {
      setSearchQuery(query)
      setCursor('')
    }, 250)
    return () => window.clearTimeout(timeout)
  }, [query])
  const choices = useAssignmentAgents({
    userId: user.id,
    q: searchQuery,
    cursor,
    onUnauthorized: onDenied,
    enabled: open,
  })
  const initialIds = (item.agents || []).map((agent) => agent.id)
  const selectedAgents = draft?.agents ?? item.agents ?? []
  const selectedIds = selectedAgents.map((agent) => agent.id)
  const availableChoices = (choices.data || []).filter(
    (agent) => !selectedIds.includes(agent.id),
  )
  const knownAgents = new Map(
    [...selectedAgents, ...(item.agents || []), ...(choices.data || [])].map(
      (agent) => [agent.id, agent],
    ),
  )
  const changed =
    selectedIds.length !== initialIds.length ||
    selectedIds.some((id) => !initialIds.includes(id))
  const added = selectedIds.filter((id) => !initialIds.includes(id))
  const removed = initialIds.filter((id) => !selectedIds.includes(id))
  const label = (id) => {
    const agent = knownAgents.get(id)
    return agent?.full_name || agent?.email || id
  }
  const update = (agent, checked) =>
    setDraft({
      version: draft?.version ?? item.version,
      agents: checked
        ? [...selectedAgents, agent].filter(
            (candidate, index, all) =>
              all.findIndex((row) => row.id === candidate.id) === index,
          )
        : selectedAgents.filter((value) => value.id !== agent.id),
    })
  return (
    <Modal
      open={open}
      onClose={onClose}
      label={strings.activityOwners}
      opener={opener}
    >
      <BusinessForm
        noValidate
        dirty={changed}
        className="grid gap-5 p-6"
        onSubmit={async (event) => {
          event.preventDefault()
          const next = { fields: {}, form: '' }
          if (!selectedIds.length)
            next.fields.agents = strings.assignmentNonempty
          setFeedback(next)
          if (Object.keys(next.fields).length) return false
          try {
            return await onSave(selectedIds, draft?.version ?? item.version)
          } catch (error) {
            const fields = {}
            for (const issue of error.fields || []) {
              if (issue.path?.[0] === 'agent_ids') fields.agents = issue.message
            }
            setFeedback({
              fields,
              form: Object.keys(fields).length
                ? ''
                : error.message || strings.assignmentSaveFailed,
            })
            return false
          }
        }}
      >
        {(Object.keys(feedback.fields).length || feedback.form) > 0 && (
          <section
            role="alert"
            className="rounded-panel border border-warning bg-warning-soft p-4 text-warning"
          >
            <h2 className="font-semibold">{strings.formCheck}</h2>
            {feedback.form && <p className="mt-2">{feedback.form}</p>}
            {Object.values(feedback.fields).map((message) => (
              <p key={message} className="mt-2">
                {message}
              </p>
            ))}
          </section>
        )}
        <p className="font-medium">{item.name}</p>
        <section className="grid gap-3">
          <h3 className="text-sm font-semibold">{strings.currentOwners}</h3>
          <ul className="grid gap-2 p-0 list-none">
            {selectedIds.map((id) => (
              <li
                key={id}
                className="flex items-center justify-between gap-3 py-1"
              >
                <span className="flex min-w-0 items-center gap-3">
                  <span className="grid size-8 shrink-0 place-items-center rounded-full bg-selected text-xs font-semibold text-primary">
                    {agentInitials(knownAgents.get(id))}
                  </span>
                  <span className="min-w-0 truncate">{label(id)}</span>
                </span>
                <Button
                  type="button"
                  variant="outline"
                  className="size-8 min-h-8 shrink-0 p-0"
                  disabled={blocked}
                  onClick={() => update(knownAgents.get(id), false)}
                  aria-label={`${strings.remove} ${label(id)}`}
                >
                  <X size={16} aria-hidden="true" />
                </Button>
              </li>
            ))}
          </ul>
        </section>
        <section className="grid gap-2">
          <h3 className="text-sm font-semibold">{strings.addOwner}</h3>
          <Button
            type="button"
            variant="outline"
            className="w-full justify-between font-normal"
            aria-expanded={expanded}
            aria-invalid={Boolean(feedback.fields.agents)}
            aria-describedby={
              feedback.fields.agents ? 'assignment-agents-error' : undefined
            }
            onClick={() => setExpanded((value) => !value)}
          >
            {strings.searchOwner}
          </Button>
          {feedback.fields.agents && (
            <span
              id="assignment-agents-error"
              role="alert"
              className="text-xs text-danger"
            >
              {feedback.fields.agents}
            </span>
          )}
          {expanded && (
            <AgentSearchPanel
              title={strings.assignedAgent}
              searchLabel={strings.searchOwner}
              value={query}
              onChange={setQuery}
              onClose={() => setExpanded(false)}
              className="w-full"
              footer={
                <>
                  {choices.isPending && (
                    <div
                      className="grid min-h-24 place-items-center rounded-panel border border-border bg-white"
                      role="status"
                      aria-label={strings.coordinatedAgents}
                      aria-busy="true"
                    >
                      <LoaderCircle
                        className="size-5 animate-spin text-primary"
                        aria-hidden="true"
                      />
                    </div>
                  )}
                  {choices.isError && (
                    <RetryableError onRetry={() => void choices.refetch()}>
                      {strings.unavailablePlanning}
                    </RetryableError>
                  )}
                  {!choices.isPending &&
                    !choices.isError &&
                    !availableChoices.length && (
                      <p className="px-3 py-2 text-sm text-muted-foreground">
                        {strings.noOwnerMatch}
                      </p>
                    )}
                  <Pagination
                    label="Pagination"
                    canPrevious={Boolean(choices.data?.previous)}
                    canNext={Boolean(choices.data?.next)}
                    onPrevious={() =>
                      setCursor(
                        cursorFrom(
                          choices.data.previous,
                          '/assignment-agents/',
                        ),
                      )
                    }
                    onNext={() =>
                      setCursor(
                        cursorFrom(choices.data.next, '/assignment-agents/'),
                      )
                    }
                  />
                </>
              }
              listProps={{ 'aria-label': strings.coordinatedAgents }}
            >
              {availableChoices.map((agent) => (
                <Button
                  key={agent.id}
                  type="button"
                  variant="ghost"
                  role="option"
                  aria-selected="false"
                  className="h-auto justify-start px-2 py-2 text-left font-normal"
                  disabled={blocked}
                  onClick={() => update(agent, true)}
                >
                  <span>
                    <strong className="block">
                      {agent.full_name || agent.email}
                    </strong>
                    {agent.full_name && (
                      <span className="text-sm text-muted-foreground">
                        {agent.email}
                      </span>
                    )}
                  </span>
                </Button>
              ))}
            </AgentSearchPanel>
          )}
        </section>
        <section
          className="grid gap-2 text-sm text-muted-foreground"
          aria-live="polite"
        >
          {!added.length && !removed.length ? (
            <p>{strings.assignmentUnchanged}</p>
          ) : (
            <>
              <h3 className="font-semibold text-foreground">
                {strings.assignmentPreview}
              </h3>
              {!!added.length && (
                <p>
                  {strings.assignmentAdded} : {added.map(label).join(', ')}
                </p>
              )}
              {!!removed.length && (
                <>
                  <p>
                    {strings.assignmentRemoved} :{' '}
                    {removed.map(label).join(', ')}
                  </p>
                  <p>{strings.assignmentRemovalEffect}</p>
                </>
              )}
            </>
          )}
        </section>
        <p className="text-sm text-muted-foreground">
          {strings.ownerRequirement}
        </p>
        <div data-ui="modal-actions">
          <Button type="button" variant="outline" onClick={onClose}>
            {strings.cancel}
          </Button>
          <Button
            type="submit"
            disabled={blocked || !changed || choices.isError}
          >
            {strings.saveAgents}
          </Button>
        </div>
      </BusinessForm>
    </Modal>
  )
}
