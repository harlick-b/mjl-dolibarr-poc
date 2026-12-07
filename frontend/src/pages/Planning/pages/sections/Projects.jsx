import { BusinessForm } from '@/components/shared/BusinessForm'
import { Modal } from '@/components/shared/BusinessModal'
import { EmptyTable } from '@/components/shared/EmptyContent'
import { LoadingPlaceholder } from '@/components/shared/PageLoading'
import { Panel } from '@/components/shared/layout'
import { RetryableError } from '@/components/shared/RetryableError'
import { AgentSearchPanel } from '@/components/shared/AgentSearchPanel'
import { Pagination } from '@/components/shared/Pagination'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/select'
import { ApiUrls } from '@/data/ApiUrls'
import { Urls } from '@/data/Urls'
import { cursorFrom } from '@/helpers/pagination'
import { useAssignmentAgents } from '@/hooks/useAssignmentAgents'
import useGetUser from '@/hooks/useGetUser'
import useAPI from '@/hooks/useAPI'
import { strings } from '@/locales/fr/PlanningView'
import { strings as common } from '@/locales/fr/common'
import { useQuery } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { useEffect, useRef, useState } from 'react'
import { LoaderCircle, X } from 'lucide-react'
import { Pager } from './Pager'

const ProjectClosureAction = ({ project, onCloseProject, focusFallback }) => {
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const opener = useRef(null)
  const openRef = useRef(false)
  const close = () => {
    setOpen(false)
    setError('')
  }

  useEffect(() => {
    openRef.current = open
  }, [open])

  useEffect(
    () => () => {
      if (openRef.current) focusFallback.current?.focus()
    },
    [focusFallback],
  )

  return (
    <>
      <Button
        ref={opener}
        variant="outline"
        onClick={() => {
          setError('')
          setOpen(true)
        }}
      >
        {strings.close}
      </Button>
      {open && (
        <Modal
          open
          onClose={close}
          label={strings.closeProjectTitle}
          opener={opener}
        >
          <BusinessForm
            onSubmit={async () => {
              setError('')
              try {
                await onCloseProject(project)
                close()
              } catch (problem) {
                setError(
                  problem.status >= 500
                    ? 'Service indisponible. Réessayez plus tard.'
                    : problem.message || strings.unavailablePlanning,
                )
                throw problem
              }
            }}
          >
            {error && (
              <p role="alert" className="border-l-4 border-l-danger p-3">
                {error}
              </p>
            )}
            <p>
              {strings.formatString(strings.closeProjectPrompt, project.name)}
            </p>
            <div data-ui="modal-actions">
              <Button type="button" variant="outline" onClick={close}>
                {strings.cancel}
              </Button>
              <Button type="submit">{strings.close}</Button>
            </div>
          </BusinessForm>
        </Modal>
      )}
    </>
  )
}

const SupervisorAssignmentField = ({
  userId,
  selectedIds,
  setSelectedIds,
  onDenied,
  people = [],
}) => {
  const [query, setQuery] = useState('')
  const [cursor, setCursor] = useState('')
  const [expanded, setExpanded] = useState(false)
  const [selectedPeople, setSelectedPeople] = useState([])
  const choices = useAssignmentAgents({
    userId,
    q: query,
    cursor,
    role: 'AGENT_VERIFICATEUR',
    enabled: expanded,
    onUnauthorized: onDenied,
  })
  const rows = choices.data || []
  const known = new Map(
    [...people, ...selectedPeople].map((row) => [row.id, row]),
  )
  const label = (id) => known.get(id)?.full_name || known.get(id)?.email || id
  return (
    <section className="grid gap-2">
      <h3 className="text-sm font-semibold">{strings.projectSupervisors}</h3>
      <ul
        className="grid gap-1 p-0 list-none"
        aria-label={strings.projectSupervisors}
      >
        {selectedIds.map((id) => (
          <li key={id} className="flex items-center justify-between gap-2">
            <span className="truncate">{label(id)}</span>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() =>
                setSelectedIds(selectedIds.filter((value) => value !== id))
              }
              aria-label={`${strings.remove} ${label(id)}`}
            >
              <X size={14} aria-hidden="true" />
            </Button>
          </li>
        ))}
      </ul>
      <Button
        type="button"
        variant="outline"
        className="w-full justify-between font-normal"
        aria-expanded={expanded}
        onClick={() => setExpanded((value) => !value)}
      >
        {strings.searchSupervisor}
      </Button>
      {expanded && (
        <AgentSearchPanel
          title={strings.projectSupervisors}
          searchLabel={strings.searchSupervisor}
          value={query}
          onChange={(value) => {
            setQuery(value)
            setCursor('')
          }}
          onClose={() => setExpanded(false)}
          listProps={{ 'aria-label': strings.projectSupervisors }}
          footer={
            <>
              {choices.isPending && (
                <div role="status" aria-busy="true" className="p-3">
                  <LoaderCircle
                    className="size-5 animate-spin"
                    aria-hidden="true"
                  />
                </div>
              )}
              {choices.isError && (
                <RetryableError onRetry={() => void choices.refetch()}>
                  {strings.unavailablePlanning}
                </RetryableError>
              )}
              <Pagination
                label="Pagination"
                canPrevious={Boolean(choices.data?.previous)}
                canNext={Boolean(choices.data?.next)}
                onPrevious={() =>
                  setCursor(
                    cursorFrom(choices.data.previous, '/assignment-agents/'),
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
        >
          {rows
            .filter((row) => !selectedIds.includes(row.id))
            .map((row) => (
              <Button
                type="button"
                key={row.id}
                variant="ghost"
                role="option"
                className="h-auto w-full justify-start px-2 py-2 text-left font-normal"
                onClick={() => {
                  setSelectedPeople((current) => [
                    ...current.filter((person) => person.id !== row.id),
                    row,
                  ])
                  setSelectedIds([...selectedIds, row.id])
                }}
              >
                {row.full_name || row.email}
              </Button>
            ))}
        </AgentSearchPanel>
      )}
    </section>
  )
}

const ProjectEditAction = ({
  project,
  onEdit,
  focusFallback,
  reviewerChoices,
  userId,
  onDenied,
}) => {
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const [fieldError, setFieldError] = useState('')
  const opener = useRef(null)
  const openRef = useRef(false)
  const expectedVersion = useRef(null)
  const [reviewerVersion, setReviewerVersion] = useState(null)
  const [supervisorIds, setSupervisorIds] = useState([])
  const [recipientId, setRecipientId] = useState('')
  const [validatorId, setValidatorId] = useState('')
  const [initialValidatorId, setInitialValidatorId] = useState('')
  const close = () => {
    setOpen(false)
    setError('')
  }

  useEffect(() => {
    openRef.current = open
  }, [open])

  useEffect(
    () => () => {
      if (openRef.current) focusFallback.current?.focus()
    },
    [focusFallback],
  )

  return (
    <>
      <Button
        ref={opener}
        variant="outline"
        size="sm"
        onClick={() => {
          expectedVersion.current = project.version
          setReviewerVersion(reviewerChoices?.reviewer_version ?? null)
          setInitialValidatorId(reviewerChoices?.validator_recipient_id || '')
          setValidatorId(reviewerChoices?.validator_recipient_id || '')
          setSupervisorIds(
            project.supervisor_ids ||
              (project.supervisor_id ? [project.supervisor_id] : []),
          )
          setRecipientId(
            project.supervisor_recipient_id || project.supervisor_id || '',
          )
          setError('')
          setFieldError('')
          setOpen(true)
        }}
      >
        {strings.modify}
      </Button>
      {open && (
        <Modal
          open
          onClose={close}
          label={strings.modifyProject}
          opener={opener}
        >
          <BusinessForm
            noValidate
            onSubmit={async (event) => {
              const name = new FormData(event.currentTarget).get('name')
              setError('')
              setFieldError('')
              if (!String(name || '').trim()) {
                setFieldError('Renseignez le nom du projet.')
                return false
              }
              try {
                await onEdit(
                  project,
                  name,
                  expectedVersion.current,
                  null,
                  validatorId === initialValidatorId
                    ? undefined
                    : validatorId || null,
                  reviewerVersion,
                  supervisorIds,
                  recipientId || null,
                )
                close()
              } catch (problem) {
                setError(
                  problem.status >= 500
                    ? 'Service indisponible. Réessayez plus tard.'
                    : problem.message,
                )
              }
            }}
          >
            {error && <p role="alert">{error}</p>}
            <label>
              {strings.name} *
              <input name="name" maxLength="200" defaultValue={project.name} />
              {fieldError && (
                <span className="text-sm text-destructive">{fieldError}</span>
              )}
            </label>
            {reviewerChoices && reviewerVersion !== null && (
              <>
                <SupervisorAssignmentField
                  userId={userId}
                  selectedIds={supervisorIds}
                  setSelectedIds={setSupervisorIds}
                  onDenied={onDenied}
                  people={reviewerChoices.supervisors}
                />
                {supervisorIds.some(
                  (id) =>
                    !reviewerChoices.supervisors.some(
                      (option) => option.id === id && option.eligible !== false,
                    ),
                ) && (
                  <span role="status" className="text-sm text-warning">
                    {strings.reviewerUnavailable}
                  </span>
                )}
                <label>
                  {strings.supervisorEmailRecipient}
                  <Select
                    value={recipientId}
                    onChange={(event) => setRecipientId(event.target.value)}
                  >
                    <option value="">Aucun</option>
                    {recipientId && !supervisorIds.includes(recipientId) && (
                      <option value={recipientId}>
                        {strings.removedRecipient}
                      </option>
                    )}
                    {supervisorIds.map((id) => (
                      <option value={id} key={id}>
                        {reviewerChoices.supervisors.find(
                          (option) => option.id === id,
                        )?.full_name || id}
                      </option>
                    ))}
                  </Select>
                </label>
                <label>
                  {strings.sharedValidatorRecipient}
                  <Select
                    value={validatorId}
                    onChange={(event) => setValidatorId(event.target.value)}
                  >
                    <option value="">{strings.noReviewer}</option>
                    {reviewerChoices.validators.map((person) => (
                      <option
                        key={person.id}
                        value={person.id}
                        disabled={
                          person.eligible === false &&
                          person.id !== initialValidatorId
                        }
                      >
                        {person.full_name || person.id}
                      </option>
                    ))}
                    {validatorId &&
                      !reviewerChoices.validators.some(
                        (person) => person.id === validatorId,
                      ) && (
                        <option value={validatorId}>
                          {strings.reviewerUnavailable}
                        </option>
                      )}
                  </Select>
                </label>
              </>
            )}
            <label>
              {strings.partner}
              <p className="mt-1 min-h-11 rounded-control border border-border bg-muted px-3 py-2">
                {project.partner_name || '-'}
              </p>
            </label>
            <div data-ui="modal-actions">
              <Button type="button" variant="outline" onClick={close}>
                {strings.cancel}
              </Button>
              <Button type="submit">{strings.save}</Button>
            </div>
          </BusinessForm>
        </Modal>
      )}
    </>
  )
}

export function Projects({
  result,
  canCreate,
  onSubmit,
  onEdit,
  onClose,
  onProjectPage,
  reviewerChoices,
  reviewerLoading,
  reviewerError,
  onRetryReviewers,
  onDenied,
}) {
  const [creating, setCreating] = useState(false)
  const [createError, setCreateError] = useState('')
  const [createFieldError, setCreateFieldError] = useState('')
  const [createSupervisorIds, setCreateSupervisorIds] = useState([])
  const [createRecipientId, setCreateRecipientId] = useState('')
  const focusFallback = useRef(null)
  const { api } = useAPI()
  const session = useGetUser()
  const [partnerCursor, setPartnerCursor] = useState('')
  const partnerChoices = useQuery({
    queryKey: [
      ApiUrls.partners,
      session.data.user.id,
      { cursor: partnerCursor },
    ],
    queryFn: api.list(ApiUrls.partners, {
      ...(partnerCursor ? { cursor: partnerCursor } : {}),
    }),
    retry: false,
    enabled: canCreate,
  })
  const partnerResult = partnerChoices.data
  const partners = partnerResult || []
  const opener = useRef(null)
  const rows = result || []
  return (
    <Panel as="div" className="border-0 bg-transparent p-0 gap-6">
      <div className="flex justify-between items-center gap-5 flex-wrap [&_form]:flex [&_form]:gap-3 [&_form]:items-end [&_form]:flex-wrap">
        <h1
          ref={focusFallback}
          tabIndex={-1}
          className="rounded-control text-2xl font-semibold text-navy focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary"
        >
          {strings.projects}
        </h1>
        {canCreate && (
          <Button
            ref={opener}
            type="button"
            disabled={!partners.length}
            onClick={() => {
              setCreateSupervisorIds([])
              setCreateRecipientId('')
              setCreateError('')
              setCreateFieldError('')
              setCreating(true)
            }}
          >
            {strings.createProject}
          </Button>
        )}
      </div>
      {canCreate && partnerChoices.isError && !creating && (
        <RetryableError onRetry={() => void partnerChoices.refetch()}>
          {strings.unavailablePlanning}
        </RetryableError>
      )}
      {canCreate && reviewerError && (
        <RetryableError onRetry={onRetryReviewers}>
          {strings.unavailablePlanning}
        </RetryableError>
      )}
      {canCreate && reviewerLoading && (
        <p role="status" aria-busy="true">
          {common.loading}
        </p>
      )}
      {canCreate &&
        reviewerChoices &&
        !(reviewerChoices.validators || []).some(
          (person) =>
            person.id === reviewerChoices.validator_recipient_id &&
            person.eligible !== false,
        ) && (
          <p
            role="status"
            className="border-l-4 border-l-warning bg-white p-3 text-sm"
          >
            {strings.validatorRecipientMissing}
          </p>
        )}
      {canCreate && (
        <Modal
          open={creating}
          onClose={() => {
            setCreateSupervisorIds([])
            setCreateRecipientId('')
            setCreateError('')
            setCreateFieldError('')
            setCreating(false)
          }}
          label={strings.createProject}
          opener={opener}
        >
          <BusinessForm
            noValidate
            key={String(creating)}
            onSubmit={async (event) => {
              const name = new FormData(event.currentTarget).get('name')
              setCreateError('')
              setCreateFieldError('')
              if (!String(name || '').trim()) {
                setCreateFieldError('Renseignez le nom du projet.')
                return false
              }
              try {
                await onSubmit(
                  event,
                  createSupervisorIds,
                  createRecipientId || null,
                )
                setCreating(false)
              } catch (problem) {
                setCreateError(problem.message || strings.unavailablePlanning)
                return false
              }
            }}
          >
            {createError && <p role="alert">{createError}</p>}
            {partnerChoices.isError && (
              <RetryableError onRetry={() => void partnerChoices.refetch()}>
                {strings.unavailablePlanning}
              </RetryableError>
            )}
            <label>
              {strings.name} *
              <input name="name" maxLength="200" />
              {createFieldError && (
                <span className="text-sm text-destructive">
                  {createFieldError}
                </span>
              )}
            </label>
            {reviewerChoices && (
              <>
                <SupervisorAssignmentField
                  userId={session.data.user.id}
                  selectedIds={createSupervisorIds}
                  setSelectedIds={setCreateSupervisorIds}
                  onDenied={onDenied}
                  people={reviewerChoices.supervisors}
                />
                <label>
                  {strings.supervisorEmailRecipient}
                  <Select
                    value={createRecipientId}
                    onChange={(event) =>
                      setCreateRecipientId(event.target.value)
                    }
                  >
                    <option value="">Aucun</option>
                    {createSupervisorIds.map((id) => (
                      <option value={id} key={id}>
                        {reviewerChoices.supervisors.find(
                          (option) => option.id === id,
                        )?.full_name || id}
                      </option>
                    ))}
                  </Select>
                </label>
              </>
            )}
            <label>
              {strings.partner} *
              <Select name="partner_id" required disabled={!partnerResult}>
                {!partnerResult && (
                  <option value="" disabled>
                    {common.loading}
                  </option>
                )}
                {partners.map((p) => (
                  <option value={p.id} key={p.id} disabled={p.active === false}>
                    {p.name}
                  </option>
                ))}
              </Select>
            </label>
            <Pager
              result={partnerResult}
              onPage={(link) =>
                setPartnerCursor(cursorFrom(link, '/partners/'))
              }
            />
            <div data-ui="modal-actions">
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setCreateSupervisorIds([])
                  setCreateRecipientId('')
                  setCreating(false)
                }}
              >
                {strings.cancel}
              </Button>
              <Button
                type="submit"
                disabled={!partners.some((partner) => partner.active !== false)}
              >
                {strings.save}
              </Button>
            </div>
          </BusinessForm>
        </Modal>
      )}
      {!result ? (
        <LoadingPlaceholder
          label={strings.formatString(common.pageLoading, {
            page: strings.projects,
          })}
        />
      ) : rows.length ? (
        <div className="overflow-x-auto rounded-panel border border-border bg-white">
          <table className="w-full text-left text-sm" data-ui="planning-list">
            <thead className="border-b border-border bg-background text-muted-foreground">
              <tr>
                <th className="p-4 font-medium">{strings.projects}</th>
                <th className="p-4 font-medium">{strings.partner}</th>
                <th className="p-4 font-medium">{strings.state}</th>
                <th className="p-4 font-medium">{strings.actions}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr
                  key={row.id}
                  className="border-b border-border last:border-0"
                >
                  <td className="p-4">
                    <strong className="block font-medium text-navy">
                      {row.name}
                    </strong>
                    <span className="text-xs text-muted-foreground">
                      {row.reference}
                    </span>
                    {reviewerChoices &&
                      (!row.supervisor_recipient_id ||
                        !reviewerChoices.supervisors.some(
                          (option) =>
                            option.id === row.supervisor_recipient_id &&
                            option.eligible !== false,
                        )) && (
                        <span
                          role="status"
                          className="block text-xs text-warning"
                        >
                          {strings.reviewerUnavailable}
                        </span>
                      )}
                  </td>
                  <td className="p-4">{row.partner_name || '-'}</td>
                  <td className="p-4">
                    <StatusBadge
                      className={
                        row.state === 'active'
                          ? 'bg-selected text-primary'
                          : 'bg-disabled text-muted-foreground'
                      }
                    >
                      {row.state === 'active'
                        ? strings.activeProject
                        : strings.closedProject}
                    </StatusBadge>
                  </td>
                  <td className="p-4">
                    <div className="flex flex-wrap gap-2">
                      {row.allowed_actions.includes('edit') && (
                        <ProjectEditAction
                          project={row}
                          onEdit={onEdit}
                          reviewerChoices={reviewerChoices}
                          userId={session.data.user.id}
                          onDenied={onDenied}
                          focusFallback={focusFallback}
                        />
                      )}
                      <Button asChild variant="outline" size="sm">
                        <Link to={Urls.planning} search={{ project: row.id }}>
                          {strings.viewPtas}
                        </Link>
                      </Button>
                      {row.allowed_actions.includes('close') && (
                        <ProjectClosureAction
                          project={row}
                          onCloseProject={onClose}
                          focusFallback={focusFallback}
                        />
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <EmptyTable
          kind="projects"
          columns={['project', 'partner', 'state', 'actionsColumn']}
        />
      )}
      <Pager result={result} onPage={onProjectPage} />
    </Panel>
  )
}
