import { useState } from 'react'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { Modal } from '@/components/shared/BusinessModal'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/select'
import { DatePicker } from '@/components/shared/DatePicker'
import { ExactNumberInput } from '@/components/shared/ExactNumberInput'
import { formatDate, formatXof } from '@/helpers/format'
import { strings } from '@/locales/fr/PlanningView'
import { strings as ptaStrings } from '@/locales/fr/PTAModal'
import { buildActivityWorkflowRequest } from '../lib/activity-workflow-request'
import { ExpenseCorrectionSummary } from './ExpenseCorrectionSummary'
import { usePTAList } from '@/hooks/usePTAs'

const reviewedActions = ['prevalidate', 'approve']
const reasonActions = [
  'return',
  'open_amendment',
  'cancel_amendment',
  'request_withdrawal',
  'cancel_withdrawal',
  'request_transfer',
  'cancel_transfer',
]
const cancellationActions = [
  'cancel_amendment',
  'cancel_withdrawal',
  'cancel_transfer',
]

export function ActivityWorkflowDialog({
  action,
  item,
  user,
  blocked,
  execution,
  executionReady = true,
  executionError = false,
  onRetryExecution = () => {},
  opener,
  onClose,
  onSubmit,
}) {
  const [targetPtaId, setTargetPtaId] = useState('')
  const activityHasExecution = hasExecution(execution)
  const [transferStart, setTransferStart] = useState(item.planned_start || '')
  const [transferEnd, setTransferEnd] = useState('')
  const [editedTransferTasks, setTransferTasks] = useState(null)
  const transferTasks =
    editedTransferTasks ??
    transferDateDraft(item.tasks || [], execution?.tasks || [])
  const ptaQuery = usePTAList({
    userId: user.id,
    projectId: item.project_id,
    all: true,
    enabled: action === 'request_transfer',
  })
  const [requestedAmount, setRequestedAmount] = useState('')
  const [expenseRows, setExpenseRows] = useState(
    item.expense_correction_context?.items || [],
  )
  const correctingExpense =
    action === 'open_amendment' && Boolean(item.expense_correction_context)
  const expenseValid = expenseRows.every((row) => /^\d+$/.test(row.new_amount))
  const expenseTotal = expenseValid
    ? expenseRows
        .reduce((sum, row) => sum + BigInt(row.new_amount), 0n)
        .toString()
    : null
  const expenseChanged = expenseRows.some(
    (row) => row.new_amount !== row.old_amount,
  )
  const transferDatesValid = validTransferDates(
    transferTasks,
    transferStart,
    transferEnd,
  )
  const availablePtas = ptaQuery.data || []
  const targetPta = availablePtas.find((pta) => pta.id === targetPtaId)
  const startYear = Number(transferStart.slice(0, 4))
  const endYear = Number(transferEnd.slice(0, 4))
  const targetYearValid =
    targetPta &&
    startYear <= Number(targetPta.year) &&
    Number(targetPta.year) <= endYear &&
    (activityHasExecution || startYear === Number(targetPta.year))
  const missingPtaYear =
    transferStart &&
    transferEnd &&
    endYear >= startYear &&
    !ptaQuery.isLoading &&
    !ptaQuery.isError
      ? Array.from(
          { length: endYear - startYear + 1 },
          (_, i) => startYear + i,
        ).find(
          (year) => !availablePtas.some((pta) => Number(pta.year) === year),
        )
      : undefined

  const submit = async (event) => {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    await onSubmit(
      buildActivityWorkflowRequest({
        action,
        item,
        reason: data.get('reason'),
        requestedAmount: data.get('requested_amount'),
        plannedStart: transferStart,
        plannedEnd: data.get('planned_end'),
        targetPtaId,
        transferTasks,
        expenseChanges: correctingExpense
          ? expenseRows
              .filter((row) => row.new_amount !== row.old_amount)
              .map((row) => ({
                task_id: row.task_id,
                subtask_id: row.subtask_id,
                amount: row.new_amount,
              }))
          : undefined,
      }),
    )
    onClose()
  }

  return (
    <Modal
      open={Boolean(action)}
      className="[&>header]:sticky [&>header]:top-0 [&>header]:z-10 [&>header]:bg-white"
      onClose={onClose}
      label={dialogLabel(action)}
      opener={opener}
    >
      <BusinessForm
        className="grid gap-4 min-w-[min(520px,_calc(100vw_-_40px))] p-6 [@media(min-height:601px)]:[&_footer]:sticky [@media(min-height:601px)]:[&_footer]:bottom-0 [&_footer]:z-10 [&_footer]:bg-white [&_footer]:flex [&_footer]:justify-end [&_footer]:gap-2"
        onSubmit={submit}
      >
        {!reviewedActions.includes(action) && (
          <p>{strings.workflowExactRevision}</p>
        )}
        {action === 'request_transfer' && executionError && (
          <p role="alert">
            Impossible de charger les données d’exécution. La demande reste
            bloquée jusqu’au chargement de ces données.
            <Button type="button" variant="outline" onClick={onRetryExecution}>
              {strings.retry}
            </Button>
          </p>
        )}
        {item.amendment?.expense_items?.length > 0 && (
          <ExpenseCorrectionSummary amendment={item.amendment} />
        )}
        {(correctingExpense ||
          (action === 'submit' &&
            item.amendment?.expense_items?.length > 0)) && (
          <>
            <p>{strings.expenseDraftHelp}</p>
            {item.expense_correction_context?.disbursement_pending && (
              <p role="status">{strings.expensePendingDisbursement}</p>
            )}
            {item.expense_correction_context?.payments?.length > 0 && (
              <div>
                <h3>{strings.expensePayments}</h3>
                <ul>
                  {item.expense_correction_context.payments.map((payment) => (
                    <li key={payment.id}>
                      {strings.formatString(
                        strings.expensePayment,
                        formatXof(payment.amount),
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <p>{strings.expensePaymentImpact}</p>
          </>
        )}
        {reviewedActions.includes(action) && (
          <>
            <p className="font-medium">{item.name}</p>
            <div className="flex items-center justify-between gap-6 border-b border-border pb-4 text-sm">
              <span className="text-muted-foreground">
                {strings.plannedAmountSummary}
              </span>
              <strong>{formatXof(item.allocation)}</strong>
            </div>
            <label>
              {strings.observation}
              <textarea name="reason" maxLength="4000" autoFocus />
            </label>
          </>
        )}
        {reasonActions.includes(action) && (
          <>
            {cancellationActions.includes(action) && (
              <p>{strings.cancellationWarning}</p>
            )}
            <label>
              {reasonLabel(action)} *
              <textarea name="reason" required maxLength="4000" autoFocus />
            </label>
            {correctingExpense && (
              <>
                {expenseRows.map((row, index) => (
                  <label key={row.subtask_id || row.task_id}>
                    {strings.formatString(strings.correctionAmount, row.name)} *
                    <span className="block text-sm text-muted-foreground">
                      {strings.expenseCurrent} : {formatXof(row.old_amount)}
                    </span>
                    <ExactNumberInput
                      required
                      aria-label={`${strings.formatString(strings.correctionAmount, row.name)} *`}
                      value={row.new_amount}
                      onChange={(value) =>
                        setExpenseRows(
                          expenseRows.map((current, position) =>
                            position === index
                              ? { ...current, new_amount: value }
                              : current,
                          ),
                        )
                      }
                      suffix="F CFA"
                    />
                  </label>
                ))}
                <p>
                  {strings.formatString(
                    strings.expenseTotals,
                    formatXof(expenseTotal),
                  )}
                </p>
              </>
            )}
            {action === 'request_transfer' && (
              <p role="status">{strings.transferFinancialWarning}</p>
            )}
            {action === 'request_transfer' && executionReady && (
              <TransferFields
                item={item}
                ptas={availablePtas.filter(
                  (pta) => Number(pta.year) > Number(item.placement_year),
                )}
                targetYearValid={targetYearValid}
                missingPtaYear={missingPtaYear}
                targetPtaId={targetPtaId}
                onTargetPta={setTargetPtaId}
                start={transferStart}
                startEditable={!activityHasExecution}
                end={transferEnd}
                tasks={transferTasks}
                onStart={setTransferStart}
                onEnd={setTransferEnd}
                onTasks={setTransferTasks}
                ptaLoading={ptaQuery.isLoading}
                ptaError={ptaQuery.isError}
                onRetryPtas={() => void ptaQuery.refetch()}
              />
            )}
            {action === 'return' &&
              user.role === 'VALIDATEUR_DEFINITIF' &&
              !item.withdrawal &&
              !item.transfer &&
              !item.amendment?.expense_items?.length && (
                <label>
                  {strings.requestedAmount}
                  <ExactNumberInput
                    name="requested_amount"
                    value={requestedAmount}
                    onChange={setRequestedAmount}
                    suffix="F CFA"
                  />
                </label>
              )}
          </>
        )}
        <footer data-ui="modal-actions">
          <Button type="button" variant="outline" onClick={onClose}>
            {strings.cancel}
          </Button>
          <Button
            type="submit"
            disabled={
              blocked ||
              (action === 'submit' &&
                item.expense_correction_context?.disbursement_pending) ||
              (correctingExpense && (!expenseValid || !expenseChanged)) ||
              (action === 'request_transfer' &&
                (!executionReady ||
                  !targetPtaId ||
                  !transferEnd ||
                  transferEnd < transferStart ||
                  !targetYearValid ||
                  missingPtaYear !== undefined ||
                  !transferDatesValid))
            }
          >
            {correctingExpense
              ? strings.expenseDraft
              : action === 'prevalidate'
                ? strings.prevalidateAndSend
                : action === 'approve'
                  ? strings.approveActivity
                  : strings.confirm}
          </Button>
        </footer>
      </BusinessForm>
    </Modal>
  )
}

function TransferFields({
  item,
  ptas,
  ptaLoading,
  ptaError,
  onRetryPtas,
  targetPtaId,
  targetYearValid,
  missingPtaYear,
  onTargetPta,
  start,
  startEditable,
  end,
  tasks,
  onStart,
  onEnd,
  onTasks,
}) {
  return (
    <>
      <div className="flex gap-8 flex-wrap [&_dt]:text-muted-foreground [&_dt]:text-[0.8125rem]">
        <div>
          <strong>{strings.sourceAnnualPlan}</strong> {item.placement_year}
        </div>
        <div>
          <strong>{strings.unchangedBudget}</strong>{' '}
          {formatXof(item.allocation)}
        </div>
      </div>
      <p>{strings.unchangedOperations}</p>
      <p className="text-sm text-muted-foreground">{ptaStrings.required}</p>
      <ul
        className="grid gap-0 p-0 list-none [&_li]:min-h-13 [&_li]:border-t [&_li]:border-t-border [&_li]:flex [&_li]:items-center [&_li]:justify-between [&_li]:gap-4"
        data-ui="planning-list"
      >
        {(item.tasks || []).map((task) => (
          <li key={task.id}>
            {task.name}
            <span>{formatXof(task.allocation)}</span>
          </li>
        ))}
      </ul>
      <label>
        {strings.targetAnnualPlan} *
        <Select
          name="target_pta_id"
          required
          value={targetPtaId}
          onChange={(event) => onTargetPta(event.target.value)}
        >
          <option value="" key="target-pta-empty">
            {strings.chooseTargetAnnualPlan}
          </option>
          {ptaLoading && (
            <option value="" key="target-pta-loading" disabled>
              {strings.transferPtaLoading}
            </option>
          )}
          {ptaError && (
            <option value="" key="target-pta-error" disabled>
              {strings.transferPtaError}
            </option>
          )}
          {ptas.map((pta) => (
            <option key={pta.id} value={pta.id}>
              PTA {pta.year}
            </option>
          ))}
        </Select>
        {ptaLoading && <p role="status">{strings.transferPtaLoading}</p>}
        {ptaError && <p role="alert">{strings.transferPtaError}</p>}
        {!ptaLoading && !ptaError && ptas.length === 0 && (
          <p role="status">{strings.noLaterPta}</p>
        )}
        {targetPtaId && !targetYearValid && start && end && (
          <p role="alert">{strings.transferTargetOutsidePeriod}</p>
        )}
        {missingPtaYear !== undefined && (
          <p role="alert">
            {strings.formatString(
              strings.transferMissingPtaYear,
              missingPtaYear,
            )}
          </p>
        )}
        {ptaError && (
          <Button type="button" variant="outline" onClick={onRetryPtas}>
            {strings.retry}
          </Button>
        )}
      </label>
      <div className="grid grid-cols-[repeat(auto-fit,_minmax(min(100%,_18rem),_1fr))] gap-4 my-5">
        <label>
          {strings.targetStart}
          {startEditable ? (
            <DatePicker
              label={strings.targetStart}
              value={start}
              max={end || undefined}
              onChange={onStart}
            />
          ) : (
            <p className="min-h-10 rounded border bg-muted px-3 py-2">
              {formatDate(start)}
            </p>
          )}
          <input type="hidden" name="planned_start" value={start} />
        </label>
        <label>
          {strings.targetEnd} *
          <DatePicker
            label={strings.targetEnd}
            value={end}
            min={start || undefined}
            onChange={onEnd}
          />
          <input type="hidden" name="planned_end" value={end} />
        </label>
      </div>
      <ul className="grid gap-3 p-0 list-none">
        {(item.tasks || []).map((task, taskIndex) => {
          const dates = tasks[taskIndex] || {}
          return (
            <li key={task.id} className="rounded-card border p-3 grid gap-2">
              <strong>{task.name}</strong>
              <DatePicker
                disabled={dates.lockStart}
                label={`${task.name} : début`}
                value={dates.planned_start}
                onChange={(value) =>
                  onTasks(
                    updateTaskDates(tasks, taskIndex, { planned_start: value }),
                  )
                }
              />
              <DatePicker
                disabled={dates.lockEnd}
                label={`${task.name} : fin`}
                value={dates.planned_end}
                onChange={(value) =>
                  onTasks(
                    updateTaskDates(tasks, taskIndex, { planned_end: value }),
                  )
                }
              />
              {(task.subtasks || []).map((child, childIndex) => {
                const childDates = dates.subtasks?.[childIndex] || {}
                return (
                  <div key={child.id} className="grid gap-2 pl-4">
                    <span>{child.name}</span>
                    <DatePicker
                      disabled={childDates.lockStart}
                      label={`${child.name} : début`}
                      value={childDates.planned_start}
                      onChange={(value) =>
                        onTasks(
                          updateChildDates(tasks, taskIndex, childIndex, {
                            planned_start: value,
                          }),
                        )
                      }
                    />
                    <DatePicker
                      disabled={childDates.lockEnd}
                      label={`${child.name} : fin`}
                      value={childDates.planned_end}
                      onChange={(value) =>
                        onTasks(
                          updateChildDates(tasks, taskIndex, childIndex, {
                            planned_end: value,
                          }),
                        )
                      }
                    />
                  </div>
                )
              })}
            </li>
          )
        })}
      </ul>
    </>
  )
}

function dialogLabel(action) {
  if (action === 'prevalidate') return strings.prevalidationConfirmation
  if (action === 'approve') return strings.approvalConfirmation
  return strings.workflowConfirmation
}

function reasonLabel(action) {
  if (action === 'open_amendment') return strings.amendmentReason
  if (cancellationActions.includes(action)) return strings.cancellationReason
  if (action === 'request_withdrawal') return strings.withdrawalReason
  if (action === 'request_transfer') return strings.transferReason
  return strings.reason
}

function validTransferDates(tasks, start, end) {
  return tasks.every((task) => {
    if (
      !task.planned_start ||
      !task.planned_end ||
      task.planned_start > task.planned_end ||
      task.planned_start < start ||
      task.planned_end > end
    )
      return false
    return task.subtasks.every(
      (child) =>
        child.planned_start &&
        child.planned_end &&
        child.planned_start <= child.planned_end &&
        child.planned_start >= task.planned_start &&
        child.planned_end <= task.planned_end,
    )
  })
}

function hasExecution(execution) {
  return Boolean(
    execution?.tasks?.some(
      (task) =>
        task.execution_started_at ||
        task.execution_completed ||
        task.actual_spent != null ||
        task.execution_observation ||
        task.subtasks?.some(
          (subtask) =>
            subtask.execution_started_at ||
            subtask.execution_completed ||
            subtask.actual_spent != null ||
            subtask.execution_observation,
        ),
    ),
  )
}

function updateTaskDates(tasks, index, values) {
  return tasks.map((task, position) =>
    position === index ? { ...task, ...values } : task,
  )
}

function transferDateDraft(tasks, executionTasks) {
  const executionById = new Map(executionTasks.map((task) => [task.id, task]))
  return tasks.map((task) => {
    const executed = executionById.get(task.id)
    const started = Boolean(executed?.execution_started_at)
    const completed = Boolean(executed?.execution_completed)
    return {
      id: task.id,
      planned_start: started ? task.planned_start : '',
      planned_end: completed ? task.planned_end : '',
      lockStart: started,
      lockEnd: completed,
      subtasks: (task.subtasks || []).map((child) => {
        const executionChild = executed?.subtasks?.find(
          (row) => row.id === child.id,
        )
        const childStarted = Boolean(executionChild?.execution_started_at)
        const childCompleted = Boolean(executionChild?.execution_completed)
        return {
          id: child.id,
          planned_start: childStarted ? child.planned_start : '',
          planned_end: childCompleted ? child.planned_end : '',
          lockStart: childStarted,
          lockEnd: childCompleted,
        }
      }),
    }
  })
}

function updateChildDates(tasks, taskIndex, childIndex, values) {
  return tasks.map((task, position) =>
    position === taskIndex
      ? {
          ...task,
          subtasks: task.subtasks.map((child, index) =>
            index === childIndex ? { ...child, ...values } : child,
          ),
        }
      : task,
  )
}
