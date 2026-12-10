import { useEffect, useRef, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import { Check } from 'lucide-react'
import useAPI from '@/hooks/useAPI'
import useGetUser from '@/hooks/useGetUser'
import { sessionKey } from '@/hooks/sessionQuery'
import { Modal } from '@/components/shared/BusinessModal'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { Panel } from '@/components/shared/layout'
import { Button } from '@/components/ui/button'
import { DatePicker } from '@/components/shared/DatePicker'
import { RetryableError } from '@/components/shared/RetryableError'
import { AgentSearchPanel } from '@/components/shared/AgentSearchPanel'
import { cursorFrom } from '@/helpers/pagination'
import { localDateInput } from '@/helpers/format'
import { strings } from '@/locales/fr/ActivityBriefModal'
import { toast } from 'sonner'
import { useAssignmentAgents } from '@/hooks/useAssignmentAgents'

export function ActivityBriefModal({
  context,
  open = true,
  opener,
  onClose,
  onSaved,
  onDenied,
}) {
  const { api } = useAPI()
  const session = useGetUser().data
  const client = useQueryClient()
  const [base] = useState(context)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [start, setStart] = useState(() =>
    Number(context.year) === new Date().getFullYear() ? localDateInput() : '',
  )
  const [end, setEnd] = useState('')
  const [selected, setSelected] = useState([])
  const [expanded, setExpanded] = useState(false)
  const [q, setQ] = useState('')
  const [search, setSearch] = useState('')
  const [cursor, setCursor] = useState('')
  const [uncertain, setUncertain] = useState(false)
  const [feedback, setFeedback] = useState({ fields: {}, form: '' })
  const unknownOutcome = useRef(false)
  const submitted = useRef(null)
  const [requestKey] = useState(() => crypto.randomUUID())
  const active = useRef(true)
  useEffect(() => {
    active.current = true
    return () => {
      active.current = false
    }
  }, [])
  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(q.trim())
      setCursor('')
    }, 250)
    return () => clearTimeout(timer)
  }, [q])
  const sameSession = () =>
    client.getQueryData(sessionKey)?.csrf === session.csrf &&
    client.getQueryData(sessionKey)?.user?.id === session.user.id
  const refresh = () =>
    Promise.all([
      client.invalidateQueries({ queryKey: ['planning', session.user.id] }),
      client.invalidateQueries({ queryKey: ['audit-history'] }),
    ])
  const applySaveError = (error) => {
    if (error.name === 'AbortError') return
    const outcomeUnknown =
      ['network', 'malformed'].includes(error.kind) || error.status >= 500
    const fields = {}
    for (const issue of error.fields || []) {
      const field = issue.path?.[0]
      if (field === 'name') fields.name = issue.message
      else if (field === 'planned_end') fields.end = issue.message
      else if (field === 'agent_ids') fields.agents = issue.message
    }
    setFeedback({
      fields,
      form: Object.keys(fields).length
        ? ''
        : outcomeUnknown
          ? strings.uncertain
          : error.code === 'assignment_ineligible'
            ? strings.assignmentError
            : error.message || strings.error,
    })
  }
  const handleSaveError = (error) => {
    applySaveError(error)
    if (error.name === 'AbortError' || !sameSession()) return
    const outcomeUnknown =
      ['network', 'malformed'].includes(error.kind) || error.status >= 500
    const conclusiveRetry =
      unknownOutcome.current && error.code === 'assignment_ineligible'
    if (
      active.current &&
      (outcomeUnknown || (unknownOutcome.current && !conclusiveRetry))
    ) {
      unknownOutcome.current = true
      setUncertain(true)
    } else if (active.current) {
      unknownOutcome.current = false
      setUncertain(false)
      submitted.current = null
    }
    void refresh()
  }
  const agents = useAssignmentAgents({
    userId: session.user.id,
    q: search,
    cursor,
    limit: 10,
    enabled: open,
    onUnavailable: () => {
      if (!active.current) return
      onClose()
      onDenied?.()
      client.removeQueries({ queryKey: ['planning', session.user.id] })
    },
  })
  const save = useMutation({
    retry: false,
    meta: { localError: true },
    mutationFn: async () => {
      // An unknown response must be retried with the exact original command.
      submitted.current ??= {
        request_key: requestKey,
        name: name.trim(),
        description: description.trim(),
        planned_start: start || null,
        planned_end: end || null,
        agent_ids: selected.map((agent) => agent.id),
      }
      const response = await api.create(
        ApiUrls.activityCreation(base.project.id, base.year),
        submitted.current,
        { csrf: session.csrf },
      )
      return response.data
    },
    onSuccess: async (result) => {
      if (!sameSession()) return
      await refresh()
      if (active.current && sameSession()) {
        toast.success(strings.created)
        onSaved(result)
      }
    },
    onError: handleSaveError,
  })
  const dismiss = () => {
    onClose(save.isPending || uncertain)
    setTimeout(() => opener?.current?.focus(), 0)
  }
  return (
    <Modal open={open} onClose={dismiss} label={strings.title} opener={opener}>
      <Panel
        as={BusinessForm}
        noValidate
        className="gap-6 rounded-none border-0 [&_textarea]:min-h-18"
        onSubmit={async () => {
          const next = { fields: {}, form: '' }
          if (!name.trim()) next.fields.name = strings.nameRequired
          if (start && end && end < start) next.fields.end = strings.dateOrder
          if (!selected.length) next.fields.agents = strings.agentsRequired
          if (selected.length > 100) next.fields.agents = strings.agentsLimit
          setFeedback(next)
          if (Object.keys(next.fields).length) return false
          save.mutate()
          return false
        }}
      >
        {(save.isError ||
          Object.keys(feedback.fields).length ||
          feedback.form) > 0 && (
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
        <fieldset disabled={uncertain || save.isPending} className="contents">
          <p className="text-xs text-muted-foreground">
            PTA {base.year} · {base.pta.name}
          </p>
          <label>
            {strings.name} *
            <input
              autoFocus
              required
              maxLength={200}
              placeholder={strings.namePlaceholder}
              value={name}
              aria-invalid={Boolean(feedback.fields.name)}
              aria-describedby={
                feedback.fields.name ? 'activity-brief-name-error' : undefined
              }
              onChange={(event) => setName(event.target.value)}
            />
            {feedback.fields.name && (
              <span
                id="activity-brief-name-error"
                role="alert"
                className="text-xs text-danger"
              >
                {feedback.fields.name}
              </span>
            )}
          </label>
          <label>
            {strings.description}
            <textarea
              rows={2}
              maxLength={4000}
              placeholder={strings.descriptionPlaceholder}
              value={description}
              onChange={(event) => setDescription(event.target.value)}
            />
          </label>
          <div className="grid gap-5 sm:grid-cols-2">
            <div className="grid gap-3 text-sm">
              <span>{strings.start}</span>
              <DatePicker
                label={strings.start}
                value={start}
                onChange={setStart}
                min={`${base.year}-01-01`}
                max={`${base.year}-12-31`}
                optional
              />
            </div>
            <div className="grid gap-3 text-sm">
              <span>{strings.end}</span>
              <DatePicker
                label={strings.end}
                value={end}
                onChange={setEnd}
                min={start || `${base.year}-01-01`}
                optional
                aria-invalid={Boolean(feedback.fields.end)}
                aria-describedby={
                  feedback.fields.end ? 'activity-brief-end-error' : undefined
                }
              />
              {feedback.fields.end && (
                <span
                  id="activity-brief-end-error"
                  role="alert"
                  className="text-xs text-danger"
                >
                  {feedback.fields.end}
                </span>
              )}
            </div>
          </div>
          <div className="grid gap-3 text-sm">
            <span>{strings.agents} *</span>
            <Button
              type="button"
              variant="outline"
              className="w-full justify-between font-normal"
              aria-expanded={expanded}
              aria-invalid={Boolean(feedback.fields.agents)}
              aria-describedby={
                feedback.fields.agents
                  ? 'activity-brief-agents-error'
                  : undefined
              }
              onClick={() => setExpanded(!expanded)}
            >
              <span className="truncate">
                {selected.length
                  ? selected
                      .map((agent) => agent.full_name || agent.email)
                      .join(', ')
                  : strings.chooseAgents}
              </span>
            </Button>
            {feedback.fields.agents && (
              <span
                id="activity-brief-agents-error"
                role="alert"
                className="text-xs text-danger"
              >
                {feedback.fields.agents}
              </span>
            )}
            {expanded && (
              <AgentSearchPanel
                title={strings.agents}
                searchLabel={strings.search}
                value={q}
                onChange={setQ}
                onClose={() => setExpanded(false)}
                className="w-full"
                footer={
                  <>
                    {agents.isError && (
                      <RetryableError onRetry={() => agents.refetch()}>
                        {strings.unavailable}
                      </RetryableError>
                    )}
                    {agents.isSuccess && !agents.data.count && (
                      <p className="p-3 text-center text-muted-foreground">
                        {strings.none}
                      </p>
                    )}
                    {(agents.data?.next || agents.data?.previous) && (
                      <div className="flex justify-end gap-2">
                        {['previous', 'next'].map((direction) => (
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            key={direction}
                            disabled={
                              !agents.data[direction] || agents.isFetching
                            }
                            onClick={() =>
                              setCursor(
                                cursorFrom(
                                  agents.data[direction],
                                  '/assignment-agents/',
                                ),
                              )
                            }
                          >
                            {strings[direction]}
                          </Button>
                        ))}
                      </div>
                    )}
                  </>
                }
                listProps={{
                  'aria-label': strings.agents,
                  'aria-multiselectable': 'true',
                  'aria-busy': agents.isFetching,
                }}
              >
                {!agents.isError &&
                  agents.data?.map((agent) => {
                    const checked = selected.some((row) => row.id === agent.id)
                    return (
                      <Button
                        type="button"
                        role="option"
                        aria-selected={checked}
                        key={agent.id}
                        variant="unstyled"
                        className={`flex min-h-10 w-full items-center justify-between rounded-control px-3 text-left text-sm hover:bg-selected ${checked ? 'bg-selected' : ''}`}
                        onClick={() =>
                          setSelected(
                            checked
                              ? selected.filter((row) => row.id !== agent.id)
                              : [...selected, agent],
                          )
                        }
                      >
                        {agent.full_name || agent.email}
                        {checked && <Check size={15} />}
                      </Button>
                    )
                  })}
              </AgentSearchPanel>
            )}
            <p className="-mt-2 text-xs text-muted-foreground">
              {strings.assignmentHelp}
            </p>
          </div>
          <p className="text-xs text-muted-foreground">{strings.help}</p>
        </fieldset>
        <div data-ui="modal-actions">
          <Button type="button" variant="outline" onClick={dismiss}>
            {strings.cancel}
          </Button>
          <Button disabled={save.isPending}>
            {uncertain ? strings.retry : strings.save}
          </Button>
        </div>
      </Panel>
    </Modal>
  )
}
