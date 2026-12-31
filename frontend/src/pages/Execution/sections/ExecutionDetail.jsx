import { CorrectionNotice } from '@/components/shared/CorrectionNotice'
import { Modal } from '@/components/shared/BusinessModal'
import { Panel } from '@/components/shared/layout'
import { Pagination } from '@/components/shared/Pagination'
import { Button } from '@/components/ui/button'
import { activityLocation } from '@/helpers/activity-navigation'
import { formatPhysicalProgress, formatXof } from '@/helpers/format'
import { strings } from '@/locales/fr/ExecutionView'
import { Link } from '@tanstack/react-router'
import { useRef, useState } from 'react'
import { ExecutionTaskAction, ExecutionTasks } from '../ExecutionOperations'
import { ClosureSection } from './ClosureSection'
import { closureBlockerLabel } from './closure-utils'
import { activeCorrection } from './financial-request-utils'
import {
  DisbursementSection,
  FinancialRequestTableRow,
  FundingSection,
  VirementSection,
  ZeroSpendingSection,
} from './financial-requests'
import { ReversementStep } from './ReversementSection'
import { AdministrativeStep, ExternalTransferStep } from './settlement'

function resolveCurrentVirement(detail, result, selected, historicalPage) {
  if (selected) return selected
  const firstRequest = result?.data?.[0]
  return !historicalPage &&
    !detail.virement_context?.current_request_id &&
    firstRequest?.state === 'returned'
    ? firstRequest
    : null
}

export function ExecutionDetail({
  section,
  sectionFallbacks,
  detail,
  finance,
  funding,
  reversementRequests,
  onFundingPage,
  onFinancePage,
  onVirementPage,
  zeroSpending,
  fundingBusy,
  financeBusy,
  virementBusy,
  zeroSpendingBusy,
  virements,
  selectedVirement,
  reversementHistory,
  role,
  permissions,
  financeHistoryPage,
  virementHistoryPage,
  error,
  clearError,
  pending,
  mutate,
  mutateFinance,
  uploadReversementEvidence,
  reversementFile,
  setReversementFile,
  reversementUploadError,
  setReversementUploadError,
  onZeroSpendingPage,
  onReversementPage,
}) {
  const canReadExecution =
    !detail.readable_sections || detail.readable_sections.includes('execution')
  const canReadFinance =
    !detail.readable_sections || detail.readable_sections.includes('finance')
  const canReadExpense =
    !detail.readable_sections || detail.readable_sections.includes('expense')
  const tasks = detail.tasks ?? []
  const taskDetail = {
    ...detail,
    permissions,
    tasks,
    task_count: detail.task_count ?? tasks.length,
    completed_tasks: detail.completed_tasks ?? 0,
    progress: detail.progress ?? null,
  }
  const [financialModal, setFinancialModal] = useState(null)
  const financialModalOpener = useRef(null)
  const closeFinancialModal = () => {
    clearError()
    setFinancialModal(null)
  }
  const recordedTasks = tasks.filter(
    (task) => task.actual_spent !== null,
  ).length
  const plannedAmount = BigInt(detail.approved_allocation)
  const recordedAmount =
    detail.spending_total === null ? null : BigInt(detail.spending_total)
  const acceptedAmount =
    detail.realization_status === 'validated' ? recordedAmount : null
  const virementContext = detail.virement_context
  const authorizedAmount = virementContext?.authorized_amount ?? null
  const authorizationPending = ['submitted', 'prevalidated'].includes(
    virementContext?.disbursement_state,
  )
  const approvedVirementAmount = virementContext?.transferred_amount ?? null
  const financialVariance =
    recordedAmount !== null && recordedAmount > plannedAmount
      ? recordedAmount - plannedAmount
      : null
  const needsBudgetRevision =
    (permissions
      ? permissions.includes('planning.amend')
      : role === 'AGENT_SAISIE') &&
    detail.pause_reason === 'funding_required' &&
    !funding?.pending?.length
  const unusedBalance =
    acceptedAmount !== null && acceptedAmount <= plannedAmount
      ? plannedAmount - acceptedAmount
      : null
  const currentVirement = resolveCurrentVirement(
    detail,
    virements,
    selectedVirement,
    virementHistoryPage,
  )
  const realizationRequest = [finance?.data?.[0], zeroSpending?.data?.[0]]
    .filter(Boolean)
    .sort((left, right) =>
      `${right.submitted_at}:${right.id}`.localeCompare(
        `${left.submitted_at}:${left.id}`,
      ),
    )[0]
  const realizationCorrection = activeCorrection(realizationRequest)
  const validationLabel = realizationCorrection
    ? strings.correctionState
    : strings.realizationValidationStates[detail.realization_status] ||
      strings.realizationValidationStates.not_started
  const incompleteTasks = tasks.filter((task) => !task.execution_completed)
  const readinessGroups = [
    {
      kind: 'task',
      tasks: incompleteTasks.filter((task) => !task.subtasks.length),
    },
    {
      kind: 'subtask',
      tasks: incompleteTasks.filter((task) => task.subtasks.length),
    },
  ].filter((group) => group.tasks.length)
  const financialRequests = [
    ...(finance?.data || []).map((request) => ({
      ...request,
      kind: strings.disbursementKind,
      drawer: 'disbursement',
    })),
    ...(virements?.data || []).map((request) => ({
      ...request,
      kind: strings.virementKind,
      drawer: 'virement',
    })),
    ...(funding?.data || []).map((request) => ({
      ...request,
      kind: strings.fundingTitle,
      drawer: 'funding',
    })),
    ...(zeroSpending?.data || []).map((request) => ({
      ...request,
      amount: '0',
      kind: strings.zeroSpendingDeclaration,
      drawer: 'zero',
    })),
    ...(reversementRequests?.data || []).map((request) => ({
      ...request,
      kind: 'Demande de reversement',
      drawer: 'reversement',
    })),
  ]
  const financialPages = [
    {
      key: 'funding',
      label: 'Financements complémentaires',
      result: funding,
      onPage: onFundingPage,
      busy: fundingBusy,
    },
    {
      key: 'disbursement',
      label: 'Décaissements',
      result: finance,
      onPage: onFinancePage,
      busy: financeBusy,
    },
    {
      key: 'virement',
      label: 'Virements',
      result: virements,
      onPage: onVirementPage,
      busy: virementBusy,
    },
    {
      key: 'zero',
      label: 'Déclarations sans dépense',
      result: zeroSpending,
      onPage: onZeroSpendingPage,
      busy: zeroSpendingBusy,
    },
  ].filter(({ result }) => result?.previous || result?.next)
  const newFinancialRequest =
    (permissions
      ? permissions.includes('zero_spending.declare')
      : role === 'AGENT_SAISIE') &&
    detail.mutation_unavailable_reason !== 'activity_assignment_required' &&
    detail.works_completed &&
    detail.spending_total === '0' &&
    !zeroSpending?.data?.some(
      (request) => !['returned', 'cancelled'].includes(request.state),
    )
      ? 'zero'
      : detail.virement_context?.can_submit
        ? 'virement'
        : reversementRequests?.allowed_actions?.includes('submit')
          ? 'reversement'
          : funding?.allowed_actions?.includes('submit')
            ? 'funding'
            : detail.disbursement_can_submit
              ? 'disbursement'
              : null
  const financialModalLabels = {
    disbursement: strings.disbursementAuthorization,
    virement: strings.virementAuthorization,
    funding: strings.fundingTitle,
    zero: strings.zeroSpendingDeclaration,
  }
  const financialModalLabel =
    financialModal === 'chooser'
      ? strings.newFinancialRequest
      : financialModal === 'virement'
        ? strings.virementRequest
        : financialModal === 'disbursement'
          ? strings.disbursementRequest
          : financialModalLabels[financialModal] || strings.financialRequest
  const unavailableLabels = {
    project_inactive: 'le Projet est inactif',
    activity_withdrawn: 'l’Activité a été retirée',
    activity_closed: 'l’Activité est clôturée',
    funding_required: strings.fundingRequired,
    amendment_pending: 'une modification est en cours',
    withdrawal_pending: 'une demande de retrait est en cours',
    transfer_pending: 'un transfert est en cours',
    activity_not_approved: 'l’Activité n’est pas approuvée',
    reviewer_read_only: 'votre rôle permet uniquement la consultation',
    activity_assignment_required: strings.assignmentRequired,
    before_planned_start: 'la date de début planifiée n’est pas atteinte',
    zero_spending_frozen: 'une déclaration sans dépense est en cours',
  }
  return (
    <section className="grid gap-6">
      {section === 'realization' && (
        <CorrectionNotice
          title={strings.returnedRealizationTitle}
          correction={realizationCorrection}
        />
      )}
      {error && (
        <p role="alert" className="border-l-4 border-l-danger p-3 bg-white">
          {error}
        </p>
      )}
      {needsBudgetRevision && (
        <div
          role="status"
          className="flex flex-wrap items-center justify-between gap-4 border-l-4 border-l-warning bg-warning-soft p-4 text-sm text-warning"
        >
          <p>{strings.budgetRevisionRequired}</p>
          <Button asChild variant="outline">
            <Link {...activityLocation(detail, 'programming')}>
              {strings.reviseBudget}
            </Link>
          </Button>
        </div>
      )}
      {!detail.execution_paused &&
        detail.mutation_unavailable_reason &&
        !['reviewer_read_only', 'disbursement_frozen'].includes(
          detail.mutation_unavailable_reason,
        ) && (
          <p
            role="status"
            className="border-l-4 border-l-primary bg-background py-3 px-4"
          >
            Modification indisponible :{' '}
            {unavailableLabels[detail.mutation_unavailable_reason] ||
              'une action préalable reste nécessaire'}
            .
          </p>
        )}
      {canReadExecution && section !== 'finance' && (
        <>
          <Panel className="gap-0 overflow-hidden p-0">
            <dl className="grid grid-cols-[repeat(4,minmax(0,1fr))] gap-6 px-6 py-5 max-[900px]:grid-cols-2 max-[520px]:grid-cols-1">
              <div>
                <dt className="text-xs text-muted-foreground">
                  Avancement physique
                </dt>
                <dd className="mt-1 text-lg font-semibold text-navy">
                  {detail.progress === null
                    ? '-'
                    : formatPhysicalProgress(detail.progress)}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">
                  Tâches terminées
                </dt>
                <dd className="mt-1 text-lg font-semibold text-navy">
                  {taskDetail.completed_tasks} / {taskDetail.task_count}
                </dd>
              </div>
              {canReadExpense && (
                <div>
                  <dt className="text-xs text-muted-foreground">
                    Dépenses enregistrées
                  </dt>
                  <dd className="mt-1 text-lg font-semibold text-navy">
                    {formatXof(detail.spending_total)}
                  </dd>
                </div>
              )}
              {canReadExpense && canReadFinance && (
                <div>
                  <dt className="text-xs text-muted-foreground">
                    Validation de la réalisation
                  </dt>
                  <dd className="mt-1 text-lg font-semibold text-navy">
                    {validationLabel}
                  </dd>
                </div>
              )}
            </dl>
            <ExecutionTasks
              key={detail.works_completed ? 'completed' : 'in-progress'}
              embedded
              detail={taskDetail}
              pending={pending}
              mutate={mutate}
              error={error}
              clearError={clearError}
            />
            <section className="border-t border-border px-6 py-5">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <h2>{strings.realizationValidation}</h2>
                <span className="text-sm text-muted-foreground">
                  {validationLabel}
                </span>
              </div>
              <div className="mt-4 divide-y divide-border text-sm">
                {!detail.works_completed &&
                  readinessGroups.map((group) => {
                    const task = group.tasks[0]
                    const subtask = task.subtasks.find(
                      (child) => !child.execution_completed,
                    )
                    const target = group.kind === 'subtask' ? subtask : task
                    const canRecord =
                      target?.allowed_actions?.includes('record')
                    const count = group.tasks.length
                    return (
                      <div
                        key={group.kind}
                        className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0"
                      >
                        <span>
                          {count === 1
                            ? `Terminez la tâche « ${task.name} ».`
                            : `${count} tâches à terminer.`}
                        </span>
                        <ExecutionTaskAction
                          activity={detail}
                          task={task}
                          target={target}
                          isSubtask={group.kind === 'subtask'}
                          variant="link"
                          size="sm"
                          pending={pending}
                          mutate={mutate}
                          error={error}
                          clearError={clearError}
                          label={
                            canRecord
                              ? group.kind === 'subtask'
                                ? 'Renseigner les sous-tâches'
                                : 'Renseigner la tâche'
                              : 'Consulter'
                          }
                        />
                      </div>
                    )
                  })}
                {detail.works_completed &&
                  detail.realization_status !== 'validated' && (
                    <div className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0">
                      <span>
                        Une autorisation de décaissement ou une déclaration sans
                        dépense est requise.
                      </span>
                      <Link
                        {...activityLocation(detail, 'finance')}
                        className="font-medium text-primary hover:underline"
                      >
                        Consulter la demande
                      </Link>
                    </div>
                  )}
                {detail.realization_status === 'validated' && (
                  <p className="py-3 first:pt-0 text-muted-foreground">
                    Les dépenses finales ont été acceptées par le parcours
                    financier en vigueur.
                  </p>
                )}
              </div>
            </section>
          </Panel>
        </>
      )}
      {canReadFinance && section !== 'realization' && (
        <Panel
          aria-labelledby="financial-situation-title"
          className="gap-0 overflow-hidden p-0"
        >
          <header className="border-b border-border px-6 py-5">
            <h2 id="financial-situation-title">{strings.financialSituation}</h2>
          </header>
          <dl
            className={`grid gap-6 px-6 py-5 max-[760px]:grid-cols-2 max-[480px]:grid-cols-1 ${
              unusedBalance === null
                ? 'grid-cols-4 max-[1000px]:grid-cols-2'
                : 'grid-cols-[repeat(5,minmax(0,1fr))] max-[1100px]:grid-cols-3'
            }`}
          >
            <div>
              <dt className="text-xs text-muted-foreground">
                {strings.plannedAmount}
              </dt>
              <dd className="mt-1 font-semibold text-navy">
                {formatXof(detail.approved_allocation)}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-muted-foreground">
                Montant autorisé
              </dt>
              <dd className="mt-1 font-semibold text-navy">
                {authorizedAmount !== null
                  ? formatXof(authorizedAmount)
                  : authorizationPending
                    ? 'Autorisation en cours'
                    : 'Autorisation à obtenir'}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-muted-foreground">
                Dépenses enregistrées
              </dt>
              <dd className="mt-1 font-semibold text-navy">
                {recordedAmount === null
                  ? strings.notProvided
                  : `${formatXof(String(recordedAmount))}${
                      recordedTasks < taskDetail.task_count
                        ? ' (dépenses partielles)'
                        : ''
                    }`}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-muted-foreground">
                Dépenses acceptées
              </dt>
              <dd className="mt-1 font-semibold text-navy">
                {acceptedAmount === null
                  ? detail.realization_status === 'returned'
                    ? 'Réalisation à corriger'
                    : ['submitted', 'prevalidated'].includes(
                          detail.realization_status,
                        )
                      ? 'En attente de validation'
                      : 'Réalisation à soumettre'
                  : formatXof(String(acceptedAmount))}
              </dd>
            </div>
            {unusedBalance !== null && (
              <div>
                <dt className="text-xs text-muted-foreground">
                  {strings.unusedFinancialBalance}
                </dt>
                <dd className="mt-1 font-semibold text-navy">
                  {formatXof(String(unusedBalance))}
                </dd>
              </div>
            )}
          </dl>
          {financialVariance !== null && (
            <div className="mx-6 flex flex-wrap items-center gap-5 border-y border-border py-4 text-xs">
              <span className="text-muted-foreground">
                {strings.financialDifference}
              </span>
              <strong className="font-semibold text-navy">
                {strings.formatString(strings.overspending, {
                  amount: formatXof(String(financialVariance)),
                })}
              </strong>
            </div>
          )}
        </Panel>
      )}
      {canReadFinance && section !== 'realization' && (
        <>
          <Panel
            aria-labelledby="administrative-title"
            className="gap-0 overflow-hidden p-0"
          >
            <header className="flex flex-wrap items-center justify-between gap-3 px-6 py-5">
              <h2 id="administrative-title" className="font-semibold text-navy">
                {strings.financialRequests}
              </h2>
              {newFinancialRequest && (
                <Button
                  type="button"
                  size="sm"
                  onClick={(event) => {
                    clearError()
                    financialModalOpener.current = event.currentTarget
                    setFinancialModal('chooser')
                  }}
                >
                  {strings.newFinancialRequest}
                </Button>
              )}
            </header>
            {financialRequests.length > 0 ? (
              <div className="overflow-x-auto border-t border-border px-3 py-2">
                <table className="w-full min-w-180 text-left text-[0.8125rem]">
                  <thead className="border-b border-border bg-background">
                    <tr>
                      <th className="p-3 font-medium">
                        {strings.requestAndDate}
                      </th>
                      <th className="p-3 text-right font-medium">
                        {strings.totalAmount}
                      </th>
                      <th className="p-3 font-medium">{strings.status}</th>
                      <th className="p-3 font-medium">
                        <span className="sr-only">{strings.action}</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {financialRequests.map((request) => (
                      <FinancialRequestTableRow
                        key={`${request.kind}:${request.id}`}
                        request={request}
                        detail={{ ...detail, permissions }}
                        result={
                          request.drawer === 'funding'
                            ? funding
                            : request.drawer === 'disbursement'
                              ? finance
                              : request.drawer === 'virement'
                                ? virements
                                : request.drawer === 'zero'
                                  ? zeroSpending
                                  : null
                        }
                        role={role}
                        authorizedAmount={
                          request.drawer === 'virement'
                            ? approvedVirementAmount
                            : authorizedAmount
                        }
                        historicalPage={
                          request.drawer === 'virement'
                            ? virementHistoryPage
                            : financeHistoryPage
                        }
                        pending={pending}
                        mutate={mutateFinance}
                        error={error}
                        clearError={clearError}
                        reversementRequests={reversementRequests}
                      />
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="border-t border-border px-6 py-5 text-sm text-muted-foreground">
                Aucune demande financière.
              </p>
            )}
            {financialPages.length > 0 && (
              <div className="grid gap-3 border-t border-border px-6 py-4">
                {financialPages.map(({ key, label, result, onPage, busy }) => (
                  <div
                    key={key}
                    className="flex flex-wrap items-center justify-between gap-3"
                  >
                    <span className="text-xs text-muted-foreground">
                      {label}
                    </span>
                    <Pagination
                      label={`Pagination - ${label}`}
                      canPrevious={Boolean(result.previous)}
                      canNext={Boolean(result.next)}
                      busy={busy}
                      size="sm"
                      onPrevious={() => onPage(result.previous)}
                      onNext={() => onPage(result.next)}
                    />
                  </div>
                ))}
              </div>
            )}
          </Panel>
          <Modal
            open={Boolean(financialModal)}
            onClose={closeFinancialModal}
            label={financialModalLabel}
            opener={financialModalOpener}
            variant="dialog"
            size="standard"
          >
            <div className="p-6 [&>[data-ui='planning-card']]:rounded-none [&>[data-ui='planning-card']]:border-0 [&>[data-ui='planning-card']]:bg-transparent [&>[data-ui='planning-card']]:p-0 [&>[data-ui='planning-card']]:shadow-none">
              {error && (
                <p
                  role="alert"
                  className="mb-4 border-l-4 border-l-danger bg-white p-3"
                >
                  {error}
                </p>
              )}
              {financialModal === 'chooser' && (
                <div className="grid gap-0">
                  {[
                    {
                      key: 'disbursement',
                      label: strings.disbursementAuthorization,
                      hidden: !['disbursement', 'virement'].includes(
                        newFinancialRequest,
                      ),
                      disabled: !detail.disbursement_can_submit,
                      detail:
                        authorizedAmount === null
                          ? null
                          : `${strings.currentAuthorizedTotal} : ${formatXof(authorizedAmount)}`,
                    },
                    {
                      key: 'virement',
                      label: strings.virementAuthorization,
                      hidden: !detail.virement_context?.can_submit,
                    },
                    {
                      key: 'funding',
                      label: strings.fundingTitle,
                      hidden: newFinancialRequest !== 'funding',
                    },
                    {
                      key: 'reversement',
                      label: 'Demande de reversement',
                      hidden: newFinancialRequest !== 'reversement',
                    },
                    {
                      key: 'zero',
                      label: strings.zeroSpendingDeclaration,
                      hidden: newFinancialRequest !== 'zero',
                    },
                  ].map((option) =>
                    option.hidden ? null : (
                      <div
                        key={option.key}
                        className="flex min-h-16 items-center justify-between gap-5 border-b border-border py-4 last:border-b-0"
                      >
                        <div>
                          <strong className="text-sm font-semibold">
                            {option.label}
                          </strong>
                          {option.detail && (
                            <p className="mt-1 text-xs text-muted-foreground">
                              {option.detail}
                            </p>
                          )}
                        </div>
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          aria-label={`Créer - ${option.label}`}
                          disabled={option.disabled}
                          onClick={() => {
                            clearError()
                            setFinancialModal(option.key)
                          }}
                        >
                          Créer
                        </Button>
                      </div>
                    ),
                  )}
                </div>
              )}
              {financialModal === 'zero' && (
                <ZeroSpendingSection
                  fallback={sectionFallbacks.zeroSpending}
                  detail={{ ...detail, permissions }}
                  result={zeroSpending}
                  current={null}
                  role={role}
                  pending={pending}
                  mutate={mutateFinance}
                  onCancel={closeFinancialModal}
                />
              )}
              {financialModal === 'disbursement' &&
                (detail.works_completed ? (
                  <DisbursementSection
                    fallback={sectionFallbacks.finance}
                    detail={{ ...detail, permissions }}
                    result={finance}
                    selected={null}
                    role={role}
                    authorizedAmount={authorizedAmount}
                    historicalPage={financeHistoryPage}
                    pending={pending}
                    mutate={mutateFinance}
                    onCancel={closeFinancialModal}
                  />
                ) : (
                  <p>{strings.previousStepsIncomplete}</p>
                ))}
              {financialModal === 'virement' &&
                (detail.works_completed ? (
                  <VirementSection
                    fallback={sectionFallbacks.virements}
                    detail={{ ...detail, permissions }}
                    result={virements}
                    current={null}
                    role={role}
                    authorizedAmount={approvedVirementAmount}
                    historicalPage={virementHistoryPage}
                    pending={pending}
                    mutate={mutateFinance}
                    onCancel={closeFinancialModal}
                  />
                ) : (
                  <p>{strings.previousStepsIncomplete}</p>
                ))}
              {financialModal === 'funding' && (
                <FundingSection
                  fallback={sectionFallbacks.funding}
                  detail={{ ...detail, permissions }}
                  result={funding}
                  pending={pending}
                  mutate={mutateFinance}
                  onCancel={closeFinancialModal}
                />
              )}
              {financialModal === 'reversement' && (
                <ReversementStep
                  detail={{ ...detail, permissions }}
                  current={selectedVirement}
                  requests={reversementRequests}
                  history={reversementHistory}
                  pending={pending}
                  mutate={mutateFinance}
                  error={error}
                  clearError={clearError}
                  uploadEvidence={uploadReversementEvidence}
                  file={reversementFile}
                  setFile={setReversementFile}
                  uploadError={reversementUploadError}
                  setUploadError={setReversementUploadError}
                  onPage={onReversementPage}
                />
              )}
            </div>
          </Modal>
        </>
      )}
      {canReadFinance && section !== 'realization' && (
        <Panel
          aria-labelledby="administrative-closure-title"
          className="gap-0 overflow-hidden p-0"
        >
          <header className="px-6 py-5">
            <h2
              id="administrative-closure-title"
              className="font-semibold text-navy"
            >
              Suivi administratif et clôture
            </h2>
          </header>
          <div>
            {(!detail.works_completed || detail.spending_total !== '0') &&
              (currentVirement?.state === 'approved' ? (
                <>
                  <ExternalTransferStep
                    activityName={detail.name}
                    current={currentVirement}
                    pending={pending}
                    mutate={mutateFinance}
                    error={error}
                    clearError={clearError}
                  />
                  {currentVirement.reversement && (
                    <ReversementStep
                      detail={{ ...detail, permissions }}
                      current={currentVirement}
                      history={reversementHistory}
                      requests={reversementRequests}
                      pending={pending}
                      mutate={mutateFinance}
                      error={error}
                      clearError={clearError}
                      uploadEvidence={uploadReversementEvidence}
                      file={reversementFile}
                      setFile={setReversementFile}
                      uploadError={reversementUploadError}
                      setUploadError={setReversementUploadError}
                      onPage={onReversementPage}
                    />
                  )}
                </>
              ) : (
                <AdministrativeStep
                  title={strings.externalTransfer}
                  description={strings.notConfirmed}
                  actionLabel={null}
                >
                  <p>{strings.previousStepsIncomplete}</p>
                </AdministrativeStep>
              ))}
            <AdministrativeStep
              key={`closure:${Boolean(detail.closure)}:${detail.allowed_actions?.includes('close')}`}
              title={strings.activityClosure}
              modalLabel={strings.closeActivity}
              description={
                detail.reversement_status === 'required'
                  ? strings.closureWithReversementPending
                  : detail.closure
                    ? strings.closureConfirmation
                    : detail.works_completed && detail.closure_blockers?.length
                      ? closureBlockerLabel(detail.closure_blockers[0])
                      : detail.works_completed
                        ? strings.closureConfirmation
                        : strings.finishRealization
              }
              completed={Boolean(detail.closure)}
              actionLabel={
                !detail.closure && detail.allowed_actions?.includes('close')
                  ? strings.closeActivity
                  : null
              }
            >
              {(close) =>
                detail.works_completed ? (
                  <ClosureSection
                    detail={{ ...detail, permissions }}
                    pending={pending}
                    mutate={mutateFinance}
                    onCancel={close}
                  />
                ) : (
                  <p>{strings.finishRealization}</p>
                )
              }
            </AdministrativeStep>
          </div>
        </Panel>
      )}
    </section>
  )
}
