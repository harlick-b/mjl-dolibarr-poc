import { Breadcrumbs } from '@/components/shared/Breadcrumbs'
import { ExpenseCorrectionSummary } from '../../components/ExpenseCorrectionSummary'
import { CorrectionNotice } from '@/components/shared/CorrectionNotice'
import { EmptyContent } from '@/components/shared/EmptyContent'
import { LoadingPlaceholder } from '@/components/shared/PageLoading'
import { Panel } from '@/components/shared/layout'
import { RetryableError } from '@/components/shared/RetryableError'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { Button } from '@/components/ui/button'
import { ApiUrls } from '@/data/ApiUrls'
import { Urls } from '@/data/Urls'
import { activityLocation } from '@/helpers/activity-navigation'
import { authorization } from '@/helpers/userRoles'
import { formatDate, formatXof } from '@/helpers/format'
import { cursorFrom } from '@/helpers/pagination'
import useAPI from '@/hooks/useAPI'
import { useTaskCategories } from '@/hooks/useTaskCategories'
import { strings as executionStrings } from '@/locales/fr/ExecutionView'
import { strings } from '@/locales/fr/PlanningView'
import { ActivityTimeline } from '@/pages/AuditHistory/ActivityTimeline'
import { activityRegisterEvents } from '@/pages/AuditHistory/auditPresentation'
import { ExecutionView } from '@/pages/Execution/ExecutionView'
import { executionAdministrativeStatus } from '@/pages/Execution/lib/administrative-status'
import { useQuery } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { useRef, useState } from 'react'
import { toast } from 'sonner'
import { ActivityForm } from '../../components/ActivityForm'
import { CompactAllocationTable } from '../../components/CompactAllocationTable'
import { activityStatusClass } from '../../lib/activity-status'
import { activityDetailPeriodSpansYears } from '../../lib/periods'
import { administrativeReminderSchedule } from '../../lib/administrative-reminder'
import {
  activitySubmissionProblems,
  editableWholePercentage,
} from '../../lib/activity-submission-validation'
import { physicalExecutionLabel } from '../../lib/physical-execution'
import { ActivityDocuments } from './ActivityDocuments'
import { ActivityFicheDownload } from './ActivityFicheDownload'
import { AssignmentModal } from './AssignmentModal'
import { useActivityWorkflowActions } from './ActivityWorkflowActions'
import { Pager } from './Pager'

function TaskHierarchy({ tasks }) {
  return (
    <CompactAllocationTable
      rows={tasks || []}
      nameHeader={strings.operation}
      amountHeader={strings.compactPlannedAmount}
      weightHeader={strings.weight}
      datesToComplete={strings.datesToComplete}
      categoryFor={(task) => task.type_label}
    />
  )
}

function PlanningVersion({ title, value }) {
  return (
    <section
      className="p-4 border border-border rounded-panel bg-white"
      aria-label={title}
    >
      <h3>{title}</h3>
      <p>
        <strong>{value.name}</strong>
      </p>
      <p>{value.description}</p>
      <dl className="flex gap-8 flex-wrap [&_dt]:text-muted-foreground [&_dt]:text-[0.8125rem]">
        <div>
          <dt>{strings.period}</dt>
          <dd>
            {value.planned_start && value.planned_end
              ? `${formatDate(value.planned_start)} au ${formatDate(value.planned_end)}`
              : '-'}
          </dd>
        </div>
        <div>
          <dt>{strings.budget}</dt>
          <dd>{formatXof(value.allocation)}</dd>
        </div>
      </dl>
      <TaskHierarchy tasks={value.tasks} />
    </section>
  )
}
export function ActivityDetail({
  item,
  user,
  csrf,
  documentCursor,
  mutation,
  mutationBlocked,
  revisions,
  historyLoading,
  historyFailed,
  section: requestedSection,
  source,
  onDenied,
  onDocumentPage,
  onHistoryPage,
}) {
  const canRead = (action) =>
    !Array.isArray(user.permissions) || user.permissions.includes(action)
  const section =
    ['realization', 'finance'].includes(requestedSection) &&
    (!item.approved_revision_id ||
      !canRead(
        requestedSection === 'realization' ? 'execution.read' : 'finance.read',
      ))
      ? 'programming'
      : requestedSection
  const historyEvents = activityRegisterEvents(revisions || [])
  const [editing, setEditing] = useState(false)
  const assignmentOpener = useRef(null)
  const [assignmentDraft, setAssignmentDraft] = useState(null)
  const [assignmentOpen, setAssignmentOpen] = useState(false)
  const [typeCursor, setTypeCursor] = useState('')
  const closeAssignment = () => {
    setAssignmentDraft(null)
    setAssignmentOpen(false)
    setTimeout(() => assignmentOpener.current?.focus(), 0)
  }
  const canAssign = item.allowed_actions.includes('assign_agents')
  const { api } = useAPI()
  const executionSummary = useQuery({
    queryKey: ['execution', user.id, 'activity', item.id],
    queryFn: async ({ signal }) => {
      try {
        return await api.request(ApiUrls.activityExecution(item.id), { signal })
      } catch (error) {
        if (error.status === 401) onDenied()
        throw error
      }
    },
    enabled:
      Boolean(item.approved_revision_id) &&
      (canRead('execution.read') || canRead('finance.read')),
    retry: false,
  })
  const taskCategories = useTaskCategories({
    userId: user.id,
    csrf,
    cursor: typeCursor,
    enabled: editing,
    onDenied,
  })
  const typeChoices = taskCategories.query
  const types = typeChoices.data || []
  const typeResult = typeChoices.data
  const programmingProblems =
    item.state === 'draft'
      ? activitySubmissionProblems({
          name: item.name,
          start: item.planned_start,
          end: item.planned_end,
          amount: item.allocation,
          tasks: (item.tasks || []).map((task) => ({
            ...task,
            weight: editableWholePercentage(task.weight),
            subtasks: (task.subtasks || []).map((child) => ({
              ...child,
              weight: editableWholePercentage(child.weight),
            })),
          })),
        })
      : []
  const programmingIncomplete = programmingProblems.length > 0
  const executionContext = source === 'execution'
  const workflowActions = useActivityWorkflowActions({
    item,
    user,
    blocked: mutationBlocked,
    programmingIncomplete,
    executionContext,
    execution: executionSummary.data,
    executionReady: !executionSummary.isLoading && !executionSummary.isError,
    executionLoading: executionSummary.isLoading,
    executionError: executionSummary.isError,
    onRetryExecution: () => void executionSummary.refetch(),
    onSubmit: (request) => mutation.mutateAsync(request),
  })
  const approvedStart = item.approved?.planned_start ?? item.planned_start
  const approvedEnd = item.approved?.planned_end ?? item.planned_end
  const proposedPeriodChanged =
    item.approved &&
    (item.planned_start !== approvedStart || item.planned_end !== approvedEnd)
  if (editing)
    return (
      <Panel
        as="div"
        className="gap-6 border-0 bg-transparent p-0 [&:has(.activity-task-editor)>header]:hidden [&:has(.activity-task-editor)>nav]:hidden"
      >
        <Breadcrumbs
          label={strings.breadcrumb}
          items={[
            ...(item.approved_revision_id
              ? [{ label: executionStrings.listTitle, to: Urls.execution }]
              : [
                  { label: strings.planningIndex, to: Urls.planning },
                  {
                    label: item.pta_name,
                    to: Urls.pta,
                    params: {
                      projectId: item.project_id,
                      year: String(item.placement_year),
                    },
                  },
                ]),
            {
              label: item.reference,
              ...activityLocation(item),
            },
            { label: strings.modify },
          ]}
        />
        <header className="flex flex-wrap items-start justify-between gap-6">
          <div>
            <h1 className="text-2xl font-semibold text-navy">
              {!item.planned_end || item.allocation === null
                ? strings.completeProgramming
                : strings.reviseProgramming}
            </h1>
            <dl className="mt-2 grid gap-1 text-sm text-muted-foreground">
              <div>
                <dt className="sr-only">{strings.projectLabel}</dt>
                <dd>{item.project_name}</dd>
              </div>
              <div>
                <dt>{strings.partnerLabel}</dt>
                <dd>{item.partner_name}</dd>
              </div>
              <div>
                <dt>{strings.ptaYear}</dt>
                <dd>PTA {item.placement_year}</dd>
              </div>
            </dl>
          </div>
        </header>
        {typeChoices.isError && (
          <RetryableError onRetry={() => void typeChoices.refetch()}>
            {strings.unavailablePlanning}
          </RetryableError>
        )}
        <ActivityForm
          onCreateType={
            authorization({ state: 'verified', user }).can('categoryCreate')
              ? taskCategories.create
              : undefined
          }
          types={types}
          typeResult={typeResult}
          onTypePage={(link) =>
            setTypeCursor(cursorFrom(link, '/task-categories/'))
          }
          pending={mutationBlocked || taskCategories.isCreating}
          optionsUnavailable={
            typeChoices.isFetching || !typeResult || typeChoices.isError
          }
          initial={item}
          year={item.placement_year}
          onSubmit={async (body, intent, file) => {
            const saved = await mutation.mutateAsync({
              formError: true,
              path: `/activities/${item.id}/`,
              resource: ApiUrls.activities,
              resourceId: item.id,
              method: 'PATCH',
              body,
              silentSuccess: intent === 'submit',
            })
            if (file) {
              try {
                await api.request(ApiUrls.activityDocuments(item.id), {
                  method: 'POST',
                  csrf,
                  rawBody: file,
                  headers: {
                    'Content-Type': file.type,
                    'X-File-Name': file.name,
                  },
                })
              } catch {
                toast.error(strings.draftSavedUploadFailed)
                setEditing(false)
                return
              }
            }
            if (intent === 'submit') {
              try {
                await mutation.mutateAsync({
                  path: `/activities/${item.id}/submissions/`,
                  resource: ApiUrls.activitySubmissions(item.id),
                  formError: true,
                  body: { expected_version: saved.version },
                })
              } catch (error) {
                error.savedActivity = saved
                error.fileSaved = Boolean(file)
                throw error
              }
              setEditing(false)
              return
            }
            setEditing(false)
          }}
          onCancel={() => setEditing(false)}
        />
      </Panel>
    )
  const creatorName =
    item.creator?.full_name || item.creator?.email || strings.unknownActor
  const administrativeReminder = administrativeReminderSchedule(item)
  const execution = executionSummary.data
  const administrativeStatus = execution
    ? executionAdministrativeStatus(execution)
    : null
  const administrativeSituation = administrativeStatus
    ? executionStrings.executionAdministrativeStatuses[
        administrativeStatus.code
      ]
    : ''
  return (
    <div className="grid gap-6">
      <Breadcrumbs
        label={strings.breadcrumb}
        items={
          executionContext
            ? [
                { label: executionStrings.listTitle, to: Urls.execution },
                { label: item.reference },
              ]
            : [
                { label: strings.planningIndex, to: Urls.planning },
                {
                  label: item.pta_name,
                  to: Urls.pta,
                  params: {
                    projectId: item.project_id,
                    year: String(item.placement_year),
                  },
                },
                { label: item.reference },
              ]
        }
      />
      <div
        data-ui="activity-header"
        className="flex flex-wrap items-end justify-between gap-8 [&_form]:flex [&_form]:flex-wrap [&_form]:items-end [&_form]:gap-3"
      >
        <div className="min-w-0">
          <p className="text-xs text-muted-foreground">{item.reference}</p>
          <h1 className="mt-1 max-w-5xl break-words text-2xl font-semibold leading-8 text-navy">
            {item.name}
          </h1>
          <dl className="mb-4 mt-2 grid gap-1 break-words text-xs leading-5 text-muted-foreground">
            <div>
              <dt className="sr-only">{strings.projectLabel}</dt>
              <dd>{item.project_name}</dd>
            </div>
            <div>
              <dt>{strings.partnerLabel}</dt>
              <dd>{item.partner_name}</dd>
            </div>
            <div>
              <dt>{strings.ptaYear}</dt>
              <dd>PTA {item.placement_year}</dd>
            </div>
          </dl>
          {!item.approved_revision_id && (
            <div>
              <StatusBadge className={activityStatusClass(item.state)}>
                {item.state === 'submitted'
                  ? strings.detailSubmitted
                  : item.state === 'prevalidated'
                    ? strings.detailPrevalidated
                    : strings[item.state] || item.state}
              </StatusBadge>
            </div>
          )}
          {item.approved_revision_id && (
            <dl className="grid grid-cols-[repeat(4,minmax(140px,max-content))] gap-x-8 gap-y-3 text-xs max-[900px]:grid-cols-2 max-[480px]:grid-cols-1">
              <div>
                <dt className="text-xs text-muted-foreground">
                  {strings.programmingApproval}
                </dt>
                <dd className="mt-1 font-medium">
                  {strings.programmingApproved}
                </dd>
              </div>
              {canRead('execution.read') && (
                <div>
                  <dt className="text-xs text-muted-foreground">
                    {strings.physicalExecution}
                  </dt>
                  <dd className="mt-1 font-medium">
                    {physicalExecutionLabel(execution)}
                  </dd>
                </div>
              )}
              {['execution.read', 'expense.read', 'finance.read'].every(
                canRead,
              ) && (
                <div>
                  <dt className="text-xs text-muted-foreground">
                    {strings.realizationValidation}
                  </dt>
                  <dd className="mt-1 font-medium">
                    {execution
                      ? executionStrings.realizationValidationStates[
                          execution.realization_status
                        ] || strings.notSubmitted
                      : '-'}
                  </dd>
                </div>
              )}
              {['execution.read', 'expense.read', 'finance.read'].every(
                canRead,
              ) &&
                administrativeSituation && (
                  <div>
                    <dt className="text-xs text-muted-foreground">
                      {strings.administrativeSituation}
                    </dt>
                    <dd className="mt-1 font-medium">
                      {administrativeSituation}
                    </dd>
                  </div>
                )}
            </dl>
          )}
          {item.approved_revision_id && executionSummary.isError && (
            <RetryableError onRetry={() => void executionSummary.refetch()}>
              Le suivi de réalisation est temporairement indisponible.
            </RetryableError>
          )}
          <div className="mt-[1.125rem] grid gap-1 text-[0.8125rem]">
            <span className="text-xs text-muted-foreground">
              {strings.activityOwners}
            </span>
            <span className="flex flex-wrap items-center gap-3">
              <strong className="font-medium">
                {(item.agents || [])
                  .map((agent) => agent.full_name || agent.email)
                  .join(', ') || '-'}
              </strong>
              {canAssign && (
                <Button
                  type="button"
                  variant="activityHeader"
                  onClick={(event) => {
                    assignmentOpener.current = event.currentTarget
                    setAssignmentOpen(true)
                  }}
                >
                  {strings.assignments}
                </Button>
              )}
            </span>
          </div>
          <dl className="mt-4 grid grid-cols-[repeat(2,minmax(100px,max-content))] gap-7 text-xs max-[480px]:grid-cols-2">
            <div>
              <dt className="text-xs text-muted-foreground">
                {item.approved ? strings.approvedStart : strings.plannedStart}
              </dt>
              <dd className="mt-1 font-medium">
                {approvedStart ? formatDate(approvedStart) : '-'}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-muted-foreground">
                {item.approved ? strings.approvedEnd : strings.plannedEnd}
              </dt>
              <dd className="mt-1 font-medium">
                {approvedEnd ? formatDate(approvedEnd) : '-'}
              </dd>
            </div>
          </dl>
          {proposedPeriodChanged && (
            <p className="mt-2 text-xs text-muted-foreground">
              {strings.proposedPeriod} : {formatDate(item.planned_start)}{' '}
              {strings.until} {formatDate(item.planned_end)}
            </p>
          )}
          {activityDetailPeriodSpansYears(item) &&
            item.approved_revision_id && (
              <p className="mt-4 rounded border border-amber-300 bg-amber-50 p-3 text-sm">
                <strong>{strings.multiYearApprovedActivity}</strong>.{' '}
                {strings.multiYearAmountsWarning}
              </p>
            )}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {item.approved_revision_id &&
            canRead('activity.export') &&
            ['execution.read', 'expense.read', 'finance.read'].every(
              canRead,
            ) && (
              <ActivityFicheDownload activityId={item.id} onDenied={onDenied} />
            )}
        </div>
      </div>
      {item.execution_paused && (
        <div className="border-l-4 border-l-danger p-3 bg-white" role="status">
          <strong>
            {item.transfer
              ? strings.transferPending
              : item.withdrawal
                ? strings.withdrawalPending
                : strings.candidateVersion}
          </strong>
          <p>
            {item.transfer
              ? strings.transferPaused
              : item.withdrawal
                ? strings.withdrawalPaused
                : strings.executionPaused}
          </p>
          <p>
            {item.transfer?.reason ||
              item.withdrawal?.reason ||
              item.amendment?.reason}
          </p>
        </div>
      )}
      {item.amendment?.expense_items?.length > 0 && (
        <ExpenseCorrectionSummary amendment={item.amendment} />
      )}
      {item.amendment &&
        !item.amendment.expense_items?.length &&
        item.approved &&
        item.candidate && (
          <div className="grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_18rem),_1fr))] gap-4 my-5">
            <PlanningVersion
              title={strings.approvedVersion}
              value={item.approved}
            />
            <PlanningVersion
              title={strings.candidateVersion}
              value={item.candidate}
            />
          </div>
        )}
      <nav
        aria-label={strings.activitySections}
        className="flex flex-wrap gap-5 border-b border-border text-sm"
      >
        {[['programming', strings.programming]].map(([tab, label]) => {
          const destination = activityLocation(item, tab)
          return (
            <Link
              key={tab}
              {...destination}
              activeOptions={{ exact: true, includeHash: true }}
              className={`border-b-2 px-1 py-2.5 ${section === tab ? 'border-primary text-primary' : 'border-transparent text-muted-foreground'}`}
            >
              {label}
            </Link>
          )
        })}
        {item.approved_revision_id &&
          [
            ['realization', strings.realizationTab],
            ['finance', strings.financeTab],
          ]
            .filter(([tab]) =>
              canRead(
                tab === 'realization' ? 'execution.read' : 'finance.read',
              ),
            )
            .map(([tab, label]) => {
              const destination = activityLocation(item, tab)
              return (
                <Link
                  key={tab}
                  className={`border-b-2 px-1 py-2.5 ${section === tab ? 'border-primary text-primary' : 'border-transparent text-muted-foreground'}`}
                  {...destination}
                  activeOptions={{ exact: true, includeHash: true }}
                >
                  {label}
                </Link>
              )
            })}
        {[
          ...(canRead('history.activity_read')
            ? [['history', strings.historyTab]]
            : []),
          ...(canRead('document.read') ? [['files', strings.filesTab]] : []),
        ].map(([tab, label]) => {
          const destination = activityLocation(item, tab)
          return (
            <Link
              key={tab}
              {...destination}
              activeOptions={{ exact: true, includeHash: true }}
              className={`border-b-2 px-1 py-2.5 ${section === tab ? 'border-primary text-primary' : 'border-transparent text-muted-foreground'}`}
            >
              {label}
            </Link>
          )
        })}
      </nav>
      <div hidden={section !== 'programming'}>
        <CorrectionNotice
          title="Programmation retournée pour correction"
          correction={
            item.correction
              ? {
                  ...item.correction,
                  actor_name: item.latest_decision_actor?.full_name,
                }
              : null
          }
          className="mb-6"
        />
        <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1.7fr)_minmax(280px,1fr)]">
          <div className="grid gap-6">
            <Panel className="gap-0 overflow-hidden p-0">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-5 py-4">
                <h2>{strings.programming}</h2>
                {item.allowed_actions.includes('edit') && (
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={mutationBlocked}
                    onClick={() => setEditing(true)}
                  >
                    {strings.editProgramming}
                  </Button>
                )}
              </div>
              <div className="grid gap-6 p-5">
                <div className="max-w-4xl text-sm leading-6">
                  <p className="text-xs text-muted-foreground">
                    {strings.activityPurpose}
                  </p>
                  <p className="mt-1">{item.description || '-'}</p>
                </div>
                {programmingIncomplete && (
                  <section
                    role="alert"
                    className="rounded-card border border-warning bg-warning-soft p-4 text-sm text-warning"
                  >
                    <strong>{strings.programmingToComplete}</strong>
                    <ul className="mt-2 list-disc space-y-1 pl-5">
                      {programmingProblems.map((problem) => (
                        <li key={problem}>{problem}</li>
                      ))}
                    </ul>
                  </section>
                )}
              </div>
            </Panel>
            {item.tasks?.length > 0 && (
              <Panel className="gap-0 overflow-hidden p-0">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-5 py-4">
                  <h2>{strings.operations}</h2>
                  {item.allowed_actions.includes('edit') && (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={mutationBlocked}
                      onClick={() => setEditing(true)}
                    >
                      {strings.organizeTasks}
                    </Button>
                  )}
                </div>
                <div className="p-5">
                  <TaskHierarchy tasks={item.tasks} />
                </div>
              </Panel>
            )}
          </div>
          <div className="grid gap-6">
            <Panel as="aside" className="gap-0 overflow-hidden p-0">
              <h2 className="border-b border-border px-5 py-4">
                {strings.budgetValidation}
              </h2>
              <dl className="grid gap-6 p-5 text-sm">
                <div>
                  <dt className="text-muted-foreground">
                    {strings.plannedAmountSummary}
                  </dt>
                  <dd className="mt-2 text-base font-semibold">
                    {formatXof(item.allocation)}
                  </dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">
                    {strings.currentAuthorizedAmount}
                  </dt>
                  <dd className="mt-2 font-semibold">
                    {item.approved_allocation
                      ? formatXof(item.approved_allocation)
                      : strings.notProvided}
                  </dd>
                </div>
                <div className="border-t border-border pt-5">
                  <dt className="text-muted-foreground">
                    {strings.validation}
                  </dt>
                  <dd className="mt-2 font-semibold">
                    {strings[item.state] || item.state}
                  </dd>
                </div>
                <div>
                  <dt className="sr-only">{strings.requester}</dt>
                  <dd className="text-muted-foreground">
                    {strings.requester} : {creatorName}
                  </dd>
                </div>
              </dl>
              {workflowActions.reviewActions}
              {workflowActions.administrativeActions}
            </Panel>
            {administrativeReminder && (
              <Panel as="aside" className="gap-0 overflow-hidden p-0">
                <h2 className="border-b border-border px-5 py-4">
                  {strings.administrativeReminder}
                </h2>
                <div className="grid gap-5 p-5 text-sm">
                  <dl className="grid gap-5">
                    <div>
                      <dt className="text-muted-foreground">
                        {strings.deadline}
                      </dt>
                      <dd className="mt-2 font-semibold">
                        {formatDate(administrativeReminder.plannedEnd)}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-muted-foreground">
                        {strings.concernedAgents}
                      </dt>
                      <dd className="mt-2 font-medium">
                        {(item.agents || [])
                          .map((agent) => agent.full_name || agent.email)
                          .join(', ') || strings.noAssignedAgent}
                      </dd>
                    </div>
                  </dl>
                  <p className="text-muted-foreground">
                    {strings.formatString(strings.reminderPlanned, {
                      date: formatDate(administrativeReminder.dueOn),
                    })}
                  </p>
                </div>
              </Panel>
            )}
          </div>
        </div>
        {workflowActions.submissionAction}
      </div>
      {section === 'realization' && (
        <ExecutionView screen="detail" embedded section="realization" />
      )}
      {['realization', 'finance'].includes(section) &&
        (item.expense_correction_context ||
          item.amendment?.expense_items?.length > 0) && (
          <Panel className="mt-6 gap-0 p-0">
            {workflowActions.reviewActions}
            {workflowActions.administrativeActions}
            {workflowActions.submissionAction}
          </Panel>
        )}
      {section === 'finance' && (
        <ExecutionView screen="detail" embedded section="finance" />
      )}
      {section === 'files' && canRead('document.read') && (
        <div>
          <ActivityDocuments
            activityId={item.id}
            assigned={
              (item.agent_ids || []).includes(user.id) ||
              (item.agents || []).some((agent) => agent.id === user.id)
            }
            user={user}
            csrf={csrf}
            cursor={documentCursor}
            onPage={onDocumentPage}
            blocked={mutationBlocked}
            onDenied={onDenied}
          />
        </div>
      )}
      {section === 'history' && canRead('history.activity_read') && (
        <section
          aria-labelledby="activity-history-title"
          className="max-w-[86rem] rounded-panel border border-border bg-white [&>h3]:border-b [&>h3]:border-border [&>h3]:px-5 [&>h3]:py-4 [&>h3]:font-semibold"
        >
          <h3 id="activity-history-title">{strings.revisionHistory}</h3>
          {historyFailed ? null : historyLoading && !revisions ? (
            <LoadingPlaceholder label={strings.historyLoading} />
          ) : !historyEvents.length ? (
            <EmptyContent kind="activityHistory" />
          ) : (
            <ActivityTimeline events={historyEvents} />
          )}
          {revisions && <Pager result={revisions} onPage={onHistoryPage} />}
        </section>
      )}
      <AssignmentModal
        open={assignmentOpen}
        item={item}
        user={user}
        blocked={mutationBlocked}
        draft={assignmentDraft}
        setDraft={setAssignmentDraft}
        opener={assignmentOpener}
        onClose={closeAssignment}
        onDenied={onDenied}
        onSave={(ids, version) =>
          mutation.mutateAsync(
            {
              path: `/activities/${item.id}/assignments/`,
              resource: ApiUrls.activityAssignments(item.id),
              method: 'PUT',
              formError: true,
              body: { expected_version: version, agent_ids: ids },
            },
            {
              onSuccess: () => {
                closeAssignment()
              },
            },
          )
        }
      />
      {workflowActions.dialog}
    </div>
  )
}
