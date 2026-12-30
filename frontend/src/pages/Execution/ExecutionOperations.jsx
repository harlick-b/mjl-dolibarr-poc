import { useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { Modal } from '@/components/shared/BusinessModal'
import { Button } from '@/components/ui/button'
import { ExactNumberInput } from '@/components/shared/ExactNumberInput'
import { formatDate, formatPhysicalProgress, formatXof } from '@/helpers/format'
import { strings } from '@/locales/fr/ExecutionView'

function canRecord(item) {
  return item.allowed_actions.includes('record')
}

function normalizeNumericValue(value, scale = 0) {
  const source = String(value ?? '').trim()
  const match = /^(\d+)(?:\.(\d*))?$/.exec(source)
  if (!match || match[2]?.length > scale) return source
  const fraction = (match[2] || '').padEnd(scale, '0')
  return `${BigInt(match[1]) * 10n ** BigInt(scale) + BigInt(fraction || '0')}`
}

function editableWholePercentage(value) {
  const source = String(value ?? '')
  const match = /^(\d+)\.0{1,2}$/.exec(source)
  return match ? match[1] : source
}

function stateLabel(item) {
  if (item.execution_completed) return strings.completedLabel
  if (item.execution_started_at) return strings.ongoingLabel
  return strings.notStartedLabel
}

export function ExecutionTaskAction({
  activity,
  task,
  target,
  isSubtask = false,
  pending,
  mutate,
  error,
  clearError,
  label,
  ariaLabel,
  variant = 'outline',
  size = 'sm',
}) {
  const [open, setOpen] = useState(false)
  const opener = useRef(null)
  const close = () => {
    clearError?.()
    setOpen(false)
  }
  return (
    <>
      <Button
        ref={opener}
        type="button"
        variant={variant}
        size={size}
        className="whitespace-nowrap"
        aria-label={ariaLabel}
        onClick={() => {
          clearError?.()
          setOpen(true)
        }}
      >
        {label}
      </Button>
      {open &&
        createPortal(
          <Modal
            open
            onClose={close}
            label={target.name || 'Tâche'}
            opener={opener}
            className="w-[min(560px,calc(100%-32px))]"
          >
            <TaskEditor
              activity={activity}
              task={task}
              target={target}
              isSubtask={isSubtask}
              pending={pending}
              error={error}
              clearError={clearError}
              onCancel={close}
              mutate={async (...args) => {
                const result = await mutate(...args)
                if (result !== false) close()
                return result
              }}
            />
          </Modal>,
          document.body,
        )}
    </>
  )
}

export function ExecutionTasks({
  detail,
  pending,
  mutate,
  error,
  clearError,
  embedded = false,
}) {
  const canReadExpense =
    !detail.readable_sections || detail.readable_sections.includes('expense')
  const [expanded, setExpanded] = useState(() => new Set())
  const actionLabel = (item, compact = false) => {
    if (!canRecord(item)) return strings.consult
    if (item.execution_started_at || item.actual_spent !== null)
      return compact ? 'Modifier' : 'Modifier la réalisation'
    return strings.record
  }
  return (
    <section
      className={
        embedded
          ? 'overflow-hidden border-t border-border bg-white'
          : 'overflow-hidden rounded-panel border border-border bg-white'
      }
    >
      <div className="overflow-x-auto">
        <table className="w-full table-auto text-[0.8125rem] [&_th]:align-top [&_td]:wrap-anywhere">
          <thead className="border-b border-border bg-background">
            <tr>
              <th className="p-3 text-left font-medium">Tâche / période</th>
              <th className="p-3 text-left font-medium">Réalisation</th>
              <th className="p-3 text-right font-medium">Prévu</th>
              {canReadExpense && (
                <th className="p-3 text-right font-medium">Enregistré</th>
              )}
              <th className="relative p-3 text-right font-medium">
                <span className="sr-only">Action</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {detail.tasks.flatMap((task) => {
              const isExpanded = expanded.has(task.id)
              const rows = [
                <tr key={task.id} className="border-b border-border">
                  <td className="min-w-[16ch] p-3 font-medium">
                    {task.name}
                    <small className="mt-1 block text-muted-foreground">
                      {task.type_label}
                      {task.planned_start && task.planned_end && (
                        <span className="block">
                          {strings.formatString(strings.plannedPeriod, {
                            start: formatDate(task.planned_start),
                            end: formatDate(task.planned_end),
                          })}
                        </span>
                      )}
                      {task.subtasks.length > 0 && (
                        <span className="block">
                          {task.subtasks.length}{' '}
                          {task.subtasks.length === 1
                            ? 'sous-tâche'
                            : 'sous-tâches'}
                        </span>
                      )}
                    </small>
                  </td>
                  <td className="p-3">
                    <strong>
                      {task.progress === null
                        ? '-'
                        : formatPhysicalProgress(task.progress)}
                    </strong>
                    <small className="mt-1 block text-muted-foreground">
                      {stateLabel(task)}
                    </small>
                  </td>
                  <td className="whitespace-nowrap p-3 text-right">
                    {formatXof(task.approved_allocation)}
                  </td>
                  {canReadExpense && (
                    <td className="whitespace-nowrap p-3 text-right">
                      {task.actual_spent === null
                        ? 'Non renseigné'
                        : formatXof(task.actual_spent)}
                    </td>
                  )}
                  <td className="p-3 text-right">
                    {task.subtasks.length ? (
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        className="whitespace-nowrap"
                        aria-expanded={isExpanded}
                        onClick={() =>
                          setExpanded((current) => {
                            const next = new Set(current)
                            if (next.has(task.id)) next.delete(task.id)
                            else next.add(task.id)
                            return next
                          })
                        }
                      >
                        {isExpanded ? 'Masquer' : 'Développer'}
                      </Button>
                    ) : (
                      <ExecutionTaskAction
                        activity={detail}
                        task={task}
                        target={task}
                        pending={pending}
                        mutate={mutate}
                        error={error}
                        clearError={clearError}
                        label={actionLabel(task)}
                        ariaLabel={`${actionLabel(task)} ${task.name}`}
                      />
                    )}
                  </td>
                </tr>,
              ]
              if (!isExpanded) return rows
              for (const child of task.subtasks)
                rows.push(
                  <tr
                    key={child.id}
                    className="border-b border-border bg-background/50 last:border-0"
                  >
                    <td className="min-w-[16ch] p-3 pl-8">
                      <span aria-hidden="true">↳ </span>
                      {child.name}
                      <small className="mt-1 block text-muted-foreground">
                        {formatDate(child.planned_start)} →{' '}
                        {formatDate(child.planned_end)}
                      </small>
                    </td>
                    <td className="p-3">
                      <strong>{formatPhysicalProgress(child.progress)}</strong>
                      <small className="mt-1 block text-muted-foreground">
                        {stateLabel(child)}
                      </small>
                    </td>
                    <td className="whitespace-nowrap p-3 text-right">
                      {formatXof(child.approved_allocation)}
                    </td>
                    {canReadExpense && (
                      <td className="whitespace-nowrap p-3 text-right">
                        {child.actual_spent === null
                          ? 'Non renseigné'
                          : formatXof(child.actual_spent)}
                      </td>
                    )}
                    <td className="p-3 text-right">
                      <ExecutionTaskAction
                        activity={detail}
                        task={task}
                        target={child}
                        isSubtask
                        pending={pending}
                        mutate={mutate}
                        error={error}
                        clearError={clearError}
                        label={actionLabel(child, true)}
                        ariaLabel={`${actionLabel(child, true)} ${child.name}`}
                      />
                    </td>
                  </tr>,
                )
              return rows
            })}
          </tbody>
        </table>
      </div>
    </section>
  )
}

export function TaskEditor({
  activity,
  task,
  target,
  isSubtask,
  pending,
  mutate,
  onCancel,
  error,
  clearError,
}) {
  const canReadExpense =
    !activity.readable_sections ||
    activity.readable_sections.includes('expense')
  const canProgress =
    activity.permissions?.includes('execution.progress') ?? true
  const canExpense =
    activity.permissions?.includes(
      target.actual_spent === null ? 'expense.record' : 'expense.correct',
    ) ?? true
  const draftBasis = useRef(null)
  const [feedback, setFeedback] = useState({ form: '', fields: {} })
  const [amount, setAmount] = useState(target.actual_spent ?? '')
  const [overrunConfirmed, setOverrunConfirmed] = useState(false)
  const [progress, setProgress] = useState(() =>
    editableWholePercentage(target.progress),
  )
  const [completed, setCompleted] = useState(target.execution_completed)
  const [observation, setObservation] = useState(
    target.execution_observation ?? '',
  )
  const correction = Boolean(target.execution_started_at)
  const enteredAmount = BigInt(normalizeNumericValue(amount) || '0')
  const plannedTargetAmount = BigInt(target.approved_allocation)
  const projectedTaskAmount = isSubtask
    ? (task.subtasks ?? []).reduce(
        (total, child) =>
          total +
          (child.id === target.id
            ? enteredAmount
            : BigInt(child.actual_spent ?? '0')),
        0n,
      )
    : enteredAmount
  const projectedActivityAmount = (activity.tasks ?? []).reduce(
    (total, activityTask) => {
      if (activityTask.id === task.id) return total + projectedTaskAmount
      if (activityTask.subtasks?.length)
        return (
          total +
          activityTask.subtasks.reduce(
            (subtotal, child) => subtotal + BigInt(child.actual_spent ?? '0'),
            0n,
          )
        )
      return total + BigInt(activityTask.actual_spent ?? '0')
    },
    0n,
  )
  const targetOverrun = enteredAmount > plannedTargetAmount
  const taskOverrun =
    isSubtask && projectedTaskAmount > BigInt(task.approved_allocation)
  const activityOverrun =
    projectedActivityAmount > BigInt(activity.approved_allocation)
  const overrun = targetOverrun || taskOverrun || activityOverrun
  const numericProgress = isSubtask || (!isSubtask && target.weight != null)
  const changedExisting =
    correction &&
    (normalizeNumericValue(amount) !==
      normalizeNumericValue(target.actual_spent) ||
      normalizeNumericValue(progress, 2) !==
        normalizeNumericValue(target.progress, 2) ||
      completed !== target.execution_completed ||
      observation.trim() !== (target.execution_observation ?? '').trim())
  const completesExecution = numericProgress
    ? Number(progress) === 100
    : completed
  const period =
    target.planned_start && target.planned_end
      ? target.planned_start === target.planned_end
        ? formatDate(target.planned_start)
        : `${formatDate(target.planned_start)} → ${formatDate(target.planned_end)}`
      : '-'
  return (
    <div className="grid min-w-0 gap-6 p-6">
      <p className="text-sm text-muted-foreground">
        {activity.name}
        {isSubtask && (
          <span className="block">
            {strings.formatString(strings.taskContext, { name: task.name })}
          </span>
        )}
      </p>
      <dl className="grid grid-cols-[minmax(0,2fr)_minmax(0,3fr)] gap-x-8 gap-y-4 text-sm max-[520px]:grid-cols-1">
        <div className="min-w-0">
          <dt className="text-xs text-muted-foreground">Montant prévu</dt>
          <dd className="mt-1 text-base font-medium text-foreground">
            {formatXof(target.approved_allocation)}
          </dd>
        </div>
        <div className="min-w-0">
          <dt className="text-xs text-muted-foreground">Période prévue</dt>
          <dd className="mt-1 min-w-0 whitespace-normal break-words text-sm font-medium text-foreground">
            {period}
          </dd>
        </div>
      </dl>
      {canRecord(target) && (
        <BusinessForm
          className="grid grid-cols-2 gap-x-4 gap-y-5 max-[520px]:grid-cols-1 [&_>_label]:w-full"
          noValidate
          onChangeCapture={() => {
            draftBasis.current ??= {
              version: activity.version,
              revision: activity.approved_revision_id,
            }
          }}
          onSubmit={async (event) => {
            event.preventDefault()
            clearError?.()
            const data = new FormData(event.currentTarget)
            const executionCompleted = completesExecution
            const fields = {}
            if (!amount && !executionCompleted && !progress) {
              fields.progress = strings.progressRequired
              fields.actual_spent = strings.progressRequired
            }
            if (
              numericProgress &&
              !/^(?:100|[1-9]?\d)$/.test(String(progress))
            ) {
              fields.progress = strings.wholeProgressRequired
            }
            const numericAmount = String(amount).trim()
            if (numericAmount && !/^\d+$/.test(numericAmount))
              fields.actual_spent = strings.amountInvalid
            const reason = String(data.get('correction_reason') || '')
            if (correction && !reason.trim())
              fields.correction_reason = strings.correctionReasonRequired
            if (completed && !executionCompleted)
              fields.execution_completed = strings.completedConfirmation
            if (Object.keys(fields).length) {
              setFeedback({ form: strings.executionValidationSummary, fields })
              return false
            }
            setFeedback({ form: '', fields: {} })
            const body = {
              action: 'record',
              expected_version: draftBasis.current?.version ?? activity.version,
              expected_approved_revision_id:
                draftBasis.current?.revision ?? activity.approved_revision_id,
              ...(canExpense ? { actual_spent: amount || null } : {}),
              execution_completed: executionCompleted,
              execution_observation: observation.trim(),
              ...(numericProgress ? { progress } : {}),
            }
            if (reason) body.correction_reason = reason
            const result = await mutate(
              task.id,
              isSubtask ? target.id : null,
              body,
            )
            if (result !== false) draftBasis.current = null
            return result
          }}
        >
          {numericProgress && (
            <label>
              {strings.physicalProgress}
              <ExactNumberInput
                disabled={!canProgress}
                value={progress}
                onChange={setProgress}
                min="0"
                max="100"
                step="1"
                suffix="%"
                aria-label={strings.physicalProgress}
              />
              {feedback.fields.progress && (
                <span className="text-sm text-destructive">
                  {feedback.fields.progress}
                </span>
              )}
            </label>
          )}
          {!numericProgress && (
            <label className="grid grid-cols-[auto_1fr] items-center self-end min-h-10 [&_input]:size-5">
              <input
                disabled={!canProgress}
                name="execution_completed"
                type="checkbox"
                checked={completed}
                onChange={(event) => setCompleted(event.target.checked)}
              />
              {isSubtask
                ? strings.subtaskCompleted
                : strings.physicallyCompleted}
              {feedback.fields.execution_completed && (
                <span className="col-span-full text-sm text-destructive">
                  {feedback.fields.execution_completed}
                </span>
              )}
            </label>
          )}
          {canReadExpense && (
            <label>
              {strings.recordedExpense}
              <ExactNumberInput
                disabled={!canExpense}
                name="actual_spent"
                value={amount}
                onChange={(value) => {
                  setAmount(value)
                  setOverrunConfirmed(false)
                }}
                suffix="F CFA"
                aria-label={strings.recordedExpense}
              />
              {feedback.fields.actual_spent && (
                <span className="text-sm text-destructive">
                  {feedback.fields.actual_spent}
                </span>
              )}
            </label>
          )}
          {overrun && (
            <div
              role="alert"
              className="col-span-full grid gap-3 border-l-4 border-l-warning bg-warning-soft p-4 text-sm text-warning"
            >
              <strong>{strings.expenseAmountWarningTitle}</strong>
              <p>
                {activityOverrun
                  ? strings.activityExpenseOverrunWarning
                  : strings.formatString(
                      strings.operationExpenseOverrunWarning,
                      {
                        operation: isSubtask
                          ? strings.subtaskReference
                          : strings.taskReference,
                      },
                    )}
              </p>
              <label className="grid grid-cols-[auto_1fr] items-center gap-2 [&_input]:size-5">
                <input
                  type="checkbox"
                  checked={overrunConfirmed}
                  onChange={(event) =>
                    setOverrunConfirmed(event.target.checked)
                  }
                />
                {strings.confirmExpenseAmount}
              </label>
            </div>
          )}
          <label className="col-span-full">
            Observation
            <textarea
              disabled={!canProgress}
              name="execution_observation"
              maxLength="4000"
              value={observation}
              onChange={(event) => setObservation(event.target.value)}
            />
          </label>
          {changedExisting && (
            <label className="col-span-full">
              Motif de la correction *
              <textarea name="correction_reason" required maxLength="4000" />
              {feedback.fields.correction_reason && (
                <span className="text-sm text-destructive">
                  {feedback.fields.correction_reason}
                </span>
              )}
            </label>
          )}
          {(feedback.form || error) && (
            <p role="alert" className="col-span-full text-sm text-destructive">
              {feedback.form || error}
            </p>
          )}
          <div data-ui="modal-actions" className="col-span-full">
            <Button
              type="button"
              variant="outline"
              disabled={pending}
              onClick={onCancel}
            >
              {strings.cancelEntry}
            </Button>
            <Button
              type="submit"
              disabled={
                pending || !navigator.onLine || (overrun && !overrunConfirmed)
              }
            >
              Enregistrer
            </Button>
          </div>
        </BusinessForm>
      )}
    </div>
  )
}
