import { strings } from '@/locales/fr/PlanningView'
import { formatXof } from '@/helpers/format'

export function editableWholePercentage(value) {
  const source = String(value ?? '')
  const match = /^(\d+)\.0{1,2}$/.exec(source)
  return match ? match[1] : source
}

export const nonnegativeAmount = (value) =>
  /^(?:0|[1-9]\d*)$/.test(String(value ?? ''))
export const percentagePattern = /^(?:100|[1-9]?\d)$/
export const positivePercentage = (value) =>
  percentagePattern.test(String(value || '')) && Number(value) > 0
export const percentagePoints = (value) =>
  positivePercentage(value) ? Math.round(Number(value) * 100) : 0

export function sumAmounts(rows) {
  return rows.reduce(
    (sum, row) =>
      sum + (nonnegativeAmount(row.allocation) ? BigInt(row.allocation) : 0n),
    0n,
  )
}

export function activitySubmissionProblems({
  name,
  start,
  end,
  amount,
  tasks,
}) {
  const problems = []
  if (!String(name || '').trim()) problems.push(strings.submissionActivityName)
  if (!start || !end || end < start)
    problems.push(strings.submissionActivityPeriod)
  if (!nonnegativeAmount(amount))
    problems.push(strings.submissionActivityAmount)
  if (!tasks.length) problems.push(strings.submissionTaskRequired)
  if (nonnegativeAmount(amount) && sumAmounts(tasks) !== BigInt(amount))
    problems.push(
      strings.formatString(
        strings.submissionTaskAmountMismatch,
        formatXof(sumAmounts(tasks)),
        formatXof(amount),
      ),
    )
  if (
    tasks.reduce((sum, task) => sum + percentagePoints(task.weight), 0) !==
    10000
  )
    problems.push(strings.submissionTaskWeightTotal)
  tasks.forEach((task, taskIndex) => {
    const hasTaskName = Boolean(String(task.name || '').trim())
    const label = strings.formatString(
      strings.submissionTaskLabel,
      taskIndex + 1,
      hasTaskName ? task.name : strings.submissionUntitled,
    )
    if (!hasTaskName) problems.push(`${label} : ${strings.submissionTaskName}`)
    if (!nonnegativeAmount(task.allocation))
      problems.push(`${label} : ${strings.submissionNonnegativeAmount}`)
    if (!task.type_id) problems.push(`${label} : ${strings.submissionCategory}`)
    if (!positivePercentage(task.weight))
      problems.push(`${label} : ${strings.submissionWholePositiveWeight}`)
    if (!task.planned_start || !task.planned_end)
      problems.push(`${label} : ${strings.submissionPlannedDates}`)
    else if (
      (start && task.planned_start < start) ||
      (end && task.planned_end > end) ||
      task.planned_end < task.planned_start
    )
      problems.push(`${label} : ${strings.submissionTaskDates}`)
    const children = task.subtasks || []
    if (!children.length) return
    if (
      nonnegativeAmount(task.allocation) &&
      sumAmounts(children) !== BigInt(task.allocation)
    )
      problems.push(`${label} : ${strings.submissionSubtaskAmount}`)
    if (
      children.reduce(
        (sum, child) => sum + percentagePoints(child.weight),
        0,
      ) !== 10000
    )
      problems.push(`${label} : ${strings.submissionSubtaskWeightTotal}`)
    children.forEach((child, childIndex) => {
      const hasChildName = Boolean(String(child.name || '').trim())
      const childLabel = strings.formatString(
        strings.submissionSubtaskLabel,
        label,
        childIndex + 1,
        hasChildName ? child.name : strings.submissionUntitled,
      )
      if (!hasChildName)
        problems.push(`${childLabel} : ${strings.submissionSubtaskName}`)
      if (!nonnegativeAmount(child.allocation))
        problems.push(`${childLabel} : ${strings.submissionNonnegativeAmount}`)
      if (!positivePercentage(child.weight))
        problems.push(
          `${childLabel} : ${strings.submissionWholePositiveWeight}`,
        )
      if (!child.planned_start || !child.planned_end)
        problems.push(`${childLabel} : ${strings.submissionPlannedDates}`)
      else if (
        (task.planned_start && child.planned_start < task.planned_start) ||
        (task.planned_end && child.planned_end > task.planned_end) ||
        child.planned_end < child.planned_start
      )
        problems.push(`${childLabel} : ${strings.submissionSubtaskDates}`)
    })
  })
  return problems
}

export function draftProblems({ name, start, end, amount, tasks }) {
  const problems = []
  if (!name.trim()) problems.push(strings.submissionActivityName)
  if (start && end && end < start) problems.push(strings.draftActivityPeriod)
  if (nonnegativeAmount(amount) && sumAmounts(tasks) > BigInt(amount))
    problems.push(strings.draftTaskAmountExceeded)
  if (
    tasks.reduce((sum, task) => sum + percentagePoints(task.weight), 0) > 10000
  )
    problems.push(strings.draftTaskWeightExceeded)
  tasks.forEach((task, taskIndex) => {
    const label = strings.formatString(
      strings.submissionTaskLabel,
      taskIndex + 1,
      task.name || strings.submissionUntitled,
    )
    const children = task.subtasks || []
    if (
      String(task.weight || '') &&
      !percentagePattern.test(String(task.weight))
    )
      problems.push(`${label} : ${strings.draftTaskWeightInvalid}`)
    if (
      (start && task.planned_start && task.planned_start < start) ||
      (end && task.planned_end && task.planned_end > end) ||
      (task.planned_start &&
        task.planned_end &&
        task.planned_end < task.planned_start)
    )
      problems.push(`${label} : ${strings.submissionTaskDates}`)
    if (
      nonnegativeAmount(task.allocation) &&
      sumAmounts(children) > BigInt(task.allocation)
    )
      problems.push(`${label} : ${strings.draftSubtaskAmountExceeded}`)
    if (
      children.reduce((sum, child) => sum + percentagePoints(child.weight), 0) >
      10000
    )
      problems.push(`${label} : ${strings.draftSubtaskWeightExceeded}`)
    children.forEach((child, childIndex) => {
      const childLabel = strings.formatString(
        strings.submissionSubtaskLabel,
        label,
        childIndex + 1,
        child.name || strings.submissionUntitled,
      )
      if (
        String(child.weight || '') &&
        !percentagePattern.test(String(child.weight))
      )
        problems.push(`${childLabel} : ${strings.draftSubtaskWeightInvalid}`)
      if (
        (task.planned_start &&
          child.planned_start &&
          child.planned_start < task.planned_start) ||
        (task.planned_end &&
          child.planned_end &&
          child.planned_end > task.planned_end) ||
        (child.planned_start &&
          child.planned_end &&
          child.planned_end < child.planned_start)
      )
        problems.push(`${childLabel} : ${strings.submissionSubtaskDates}`)
    })
  })
  return problems
}

export function rowFieldErrors(
  row,
  parent,
  required = false,
  amountRequired = false,
) {
  const errors = {}
  if (!row.name.trim()) errors.name = strings.fieldTitle
  if (amountRequired && !nonnegativeAmount(row.allocation))
    errors.amount = strings.fieldAmount
  if (
    required
      ? !positivePercentage(row.weight)
      : row.weight && !percentagePattern.test(String(row.weight))
  )
    errors.weight = required
      ? strings.fieldPositiveWeight
      : strings.fieldDraftWeight
  if (required && !row.planned_start) errors.start = strings.fieldStart
  if (required && !row.planned_end) errors.end = strings.fieldEnd
  if (row.planned_start && parent.start && row.planned_start < parent.start)
    errors.start = parent.isTask
      ? strings.subtaskStartBounds
      : strings.taskStartBounds
  if (row.planned_end && parent.end && row.planned_end > parent.end)
    errors.end = parent.isTask
      ? strings.subtaskEndBounds
      : strings.taskEndBounds
  if (
    row.planned_start &&
    row.planned_end &&
    row.planned_end < row.planned_start
  )
    errors.end = strings.fieldDateOrder
  return errors
}
