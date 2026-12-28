import { attachmentError } from '@/helpers/attachments'
import { useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { Urls } from '@/data/Urls'
import { activityLocation } from '@/helpers/activity-navigation'
import { toast } from 'sonner'
import { DatePicker } from '@/components/shared/DatePicker'
import { ExactNumberInput } from '@/components/shared/ExactNumberInput'
import { Select } from '@/components/ui/select'
import { Button } from '@/components/ui/button'
import { Panel } from '@/components/shared/layout'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { Modal } from '@/components/shared/BusinessModal'
import { Pagination } from '@/components/shared/Pagination'
import { FileSelection } from '@/components/shared/FileSelection'
import {
  formatExactNumber,
  formatXof,
  localDateInput,
  addThreeMonths,
} from '@/helpers/format'
import { strings } from '@/locales/fr/PlanningView'
import { strings as executionStrings } from '@/locales/fr/ExecutionView'
import { CategoryCreator } from './CategoryCreator'
import { CompactAllocationTable } from './CompactAllocationTable'
import { Breadcrumbs } from '@/components/shared/Breadcrumbs'
import { missingRequiredFieldProps } from '@/components/ui/required-field-feedback'
import {
  activitySubmissionProblems,
  draftProblems,
  percentagePoints,
  nonnegativeAmount,
  rowFieldErrors,
  sumAmounts,
} from '../lib/activity-submission-validation'

function FieldError({ id, show }) {
  return show ? (
    <span id={id} role="alert" className="text-xs font-normal text-danger">
      {show}
    </span>
  ) : null
}

function subtaskCountLabel(count) {
  return strings.formatString(
    count > 1 ? strings.subtaskCountPlural : strings.subtaskCount,
    count,
  )
}

function editableWholePercentage(value) {
  const source = String(value ?? '')
  const match = /^(\d+)\.0{1,2}$/.exec(source)
  return match ? match[1] : source
}

function emptyTask() {
  return {
    _key: crypto.randomUUID(),
    type_id: '',
    name: '',
    description: '',
    allocation: '',
    weight: '',
    planned_start: '',
    planned_end: '',
    subtasks: [],
  }
}

function emptySubtask() {
  return {
    _key: crypto.randomUUID(),
    name: '',
    description: '',
    allocation: '',
    weight: '',
    planned_start: '',
    planned_end: '',
  }
}

function persistedTasks(tasks) {
  return tasks.map((task) => ({
    id: task.id || undefined,
    type_id: task.type_id || null,
    name: task.name.trim(),
    description: task.description || '',
    allocation: task.allocation,
    weight: task.weight || null,
    planned_start: task.planned_start || null,
    planned_end: task.planned_end || null,
    subtasks: (task.subtasks || []).map((child) => ({
      id: child.id || undefined,
      name: child.name.trim(),
      description: child.description || '',
      allocation: child.allocation,
      weight: child.weight || null,
      planned_start: child.planned_start || null,
      planned_end: child.planned_end || null,
    })),
  }))
}

function ConfirmRemoval({ removal, onClose, onConfirm }) {
  if (!removal) return null
  return createPortal(
    <Modal open onClose={onClose} label={removal.label} opener={removal.opener}>
      <div className="grid gap-5 px-6 pb-6 pt-5">
        <p>{removal.message}</p>
        <div data-ui="modal-actions">
          <Button type="button" variant="outline" onClick={onClose}>
            {strings.cancel}
          </Button>
          <Button type="button" variant="danger" onClick={onConfirm}>
            {strings.remove}
          </Button>
        </div>
      </div>
    </Modal>,
    document.body,
  )
}

function SubtaskDrawer({ task, index, initialErrors, onClose, onSave }) {
  const opener = useRef(document.activeElement)
  const [draft, setDraft] = useState(() =>
    index === null ? emptySubtask() : { ...task.subtasks[index] },
  )
  const [errors, setErrors] = useState(initialErrors || {})
  const update = (changes) =>
    setDraft((current) => ({ ...current, ...changes }))
  const {
    name: missingName,
    amount: missingAmount,
    weight: missingWeight,
    start: missingStart,
    end: missingEnd,
  } = errors
  return createPortal(
    <Modal
      open
      onClose={onClose}
      opener={opener}
      variant="drawer"
      label={
        index === null ? strings.addSubtaskTitle : strings.editSubtaskTitle
      }
      subtitle={task.name}
    >
      <Panel
        as={BusinessForm}
        noValidate
        className="min-h-0 grid-rows-[minmax(0,1fr)_auto] rounded-none border-0"
        onSubmit={(event) => {
          event.stopPropagation()
          const next = rowFieldErrors(
            draft,
            {
              start: task.planned_start,
              end: task.planned_end,
              isTask: true,
            },
            false,
            true,
          )
          setErrors(next)
          if (Object.keys(next).length) return false
          return onSave(draft)
        }}
      >
        <div className="grid content-start gap-5 overflow-y-auto">
          {Object.keys(errors).length > 0 && (
            <p role="alert">{strings.formCheck}</p>
          )}
          <label>
            {strings.title} *
            <input
              aria-label={strings.title}
              aria-required="true"
              {...missingRequiredFieldProps(missingName, 'subtask-name-error')}
              autoFocus
              maxLength={200}
              value={draft.name}
              onChange={(event) => update({ name: event.target.value })}
            />
            <FieldError id="subtask-name-error" show={missingName} />
          </label>
          <label>
            {strings.description}
            <textarea
              rows={3}
              aria-label={strings.description}
              {...missingRequiredFieldProps(
                errors.description,
                'subtask-description-error',
              )}
              maxLength={4000}
              value={draft.description || ''}
              onChange={(event) => update({ description: event.target.value })}
            />
            <FieldError
              id="subtask-description-error"
              show={errors.description}
            />
          </label>
          <div className="grid gap-4 sm:grid-cols-2">
            <label>
              {strings.operationAmount} *
              <ExactNumberInput
                aria-label={strings.subtaskPlannedAmount}
                aria-required="true"
                {...missingRequiredFieldProps(
                  missingAmount,
                  'subtask-amount-error',
                )}
                value={draft.allocation}
                onChange={(allocation) => update({ allocation })}
              />
              <FieldError id="subtask-amount-error" show={missingAmount} />
            </label>
            <label>
              {strings.subtaskWeightPercent} *
              <ExactNumberInput
                min="0"
                max="100"
                step="1"
                aria-label={strings.subtaskWeightPercent}
                aria-required="true"
                {...missingRequiredFieldProps(
                  missingWeight,
                  'subtask-weight-error',
                )}
                value={draft.weight || ''}
                onChange={(weight) => update({ weight })}
              />
              <FieldError id="subtask-weight-error" show={missingWeight} />
            </label>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <label>
              {strings.subtaskStartDate} *
              <DatePicker
                label={strings.subtaskStartDate}
                aria-required="true"
                {...missingRequiredFieldProps(
                  missingStart,
                  'subtask-start-error',
                )}
                value={draft.planned_start || ''}
                min={task.planned_start || undefined}
                max={draft.planned_end || task.planned_end || undefined}
                optional
                onChange={(planned_start) => update({ planned_start })}
              />
              <FieldError id="subtask-start-error" show={missingStart} />
            </label>
            <label>
              {strings.subtaskEndDate} *
              <DatePicker
                label={strings.subtaskEndDate}
                aria-required="true"
                {...missingRequiredFieldProps(missingEnd, 'subtask-end-error')}
                value={draft.planned_end || ''}
                min={draft.planned_start || task.planned_start || undefined}
                max={task.planned_end || undefined}
                optional
                onChange={(planned_end) => update({ planned_end })}
              />
              <FieldError id="subtask-end-error" show={missingEnd} />
            </label>
          </div>
        </div>
        <div data-ui="modal-actions">
          <Button type="button" variant="outline" onClick={onClose}>
            {strings.cancel}
          </Button>
          <Button type="submit">{strings.saveSubtask}</Button>
        </div>
      </Panel>
    </Modal>,
    document.body,
  )
}

function CategoryPager({ result, onPage }) {
  return (
    <Pagination
      label={strings.categoryPages}
      canPrevious={Boolean(result?.previous)}
      canNext={Boolean(result?.next)}
      onPrevious={() => onPage(result.previous)}
      onNext={() => onPage(result.next)}
      previousLabel={strings.previousPage}
      nextLabel={strings.nextPage}
      size="sm"
    />
  )
}

function TaskEditor({
  task,
  activity,
  types,
  pending,
  categoriesUnavailable,
  typeResult,
  onTypePage,
  onReturnToActivity,
  onCreateType,
  onCancel,
  onSave,
  initialErrors,
  childErrors,
  onChildValidated,
}) {
  const [draft, setDraft] = useState(() => ({
    ...task,
    subtasks: [...(task.subtasks || [])],
  }))
  const [drawerIndex, setDrawerIndex] = useState(undefined)
  const [removal, setRemoval] = useState(null)
  const [categoryCreatorOpen, setCategoryCreatorOpen] = useState(false)
  const [errors, setErrors] = useState(initialErrors || {})
  const categorySelect = useRef(null)
  const update = (changes) =>
    setDraft((current) => ({ ...current, ...changes }))
  const amountTotal = sumAmounts(draft.subtasks)
  const weightTotal = draft.subtasks.reduce(
    (sum, child) => sum + percentagePoints(child.weight),
    0,
  )
  const availableTypes = [...types]
  if (
    draft.type_id &&
    !availableTypes.some((type) => type.id === draft.type_id)
  )
    availableTypes.push({
      id: draft.type_id,
      label: draft.type_label || strings.existingCategory,
    })
  const {
    name: missingName,
    category: missingCategory,
    start: missingStart,
    end: missingEnd,
    amount: missingAmount,
    weight: missingWeight,
  } = errors
  return (
    <Panel
      as={BusinessForm}
      noValidate
      className="activity-task-editor mx-auto w-full max-w-[960px] gap-6 border-0 bg-transparent p-0"
      data-task-editor
      onSubmit={(event) => {
        event.stopPropagation()
        const next = rowFieldErrors(draft, activity, false, true)
        if (
          nonnegativeAmount(draft.allocation) &&
          amountTotal > BigInt(draft.allocation)
        )
          next.amount = strings.fieldChildTotal
        if (weightTotal > 10000) next.weight = strings.fieldChildWeightTotal
        setErrors(next)
        if (Object.keys(next).length || pending) return false
        return onSave(draft)
      }}
    >
      {Object.keys(errors).length > 0 && (
        <p role="alert">{strings.formCheck}</p>
      )}
      <Breadcrumbs
        label={strings.breadcrumb}
        items={[
          ...(activity.approved_revision_id
            ? [{ label: executionStrings.listTitle, to: Urls.execution }]
            : [
                { label: strings.planningIndex, to: Urls.planning },
                activity.projectId
                  ? {
                      label: `PTA ${activity.year}`,
                      to: Urls.pta,
                      params: {
                        projectId: activity.projectId,
                        year: String(activity.year),
                      },
                    }
                  : { label: `PTA ${activity.year}` },
              ]),
          {
            label: strings.activitySingular,
            ...(activity.id
              ? activityLocation(activity)
              : {
                  to: Urls.newActivity,
                  params: {
                    projectId: activity.projectId,
                    year: String(activity.year),
                  },
                }),
            onClick: (event) => {
              event.preventDefault()
              onReturnToActivity()
            },
          },
          { label: task.id || task.name ? strings.editTask : strings.newTask },
        ]}
      />
      <header>
        <h1 className="text-2xl font-semibold text-navy">
          {task.id || task.name
            ? draft.name || strings.untitledTask
            : strings.addOperation}
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">{activity.name}</p>
      </header>
      <Panel className="gap-0 overflow-hidden p-0">
        <h2 className="border-b border-border px-6 py-5">
          {strings.generalInformation}
        </h2>
        <div className="grid gap-5 p-6">
          <label>
            {strings.title} *
            <input
              aria-label={strings.title}
              aria-required="true"
              {...missingRequiredFieldProps(missingName, 'task-name-error')}
              autoFocus
              maxLength={200}
              value={draft.name}
              onChange={(event) => update({ name: event.target.value })}
            />
            <FieldError id="task-name-error" show={missingName} />
          </label>
          <label>
            {strings.description}
            <textarea
              aria-label={strings.description}
              {...missingRequiredFieldProps(
                errors.description,
                'task-description-error',
              )}
              rows={3}
              maxLength={4000}
              value={draft.description || ''}
              onChange={(event) => update({ description: event.target.value })}
            />
            <FieldError id="task-description-error" show={errors.description} />
          </label>
          <div className="grid max-w-[360px] gap-2">
            <label>
              {strings.activityOperationType} *
              <Select
                aria-label={strings.activityOperationType}
                aria-required="true"
                {...missingRequiredFieldProps(
                  missingCategory,
                  'task-category-error',
                )}
                ref={categorySelect}
                value={draft.type_id || ''}
                disabled={categoriesUnavailable}
                onChange={(event) => {
                  if (event.target.value === '__create__') {
                    setCategoryCreatorOpen(true)
                    return
                  }
                  update({ type_id: event.target.value })
                }}
              >
                <option value="">{strings.choose}</option>
                {availableTypes.map((type) => (
                  <option key={type.id} value={type.id}>
                    {type.label}
                  </option>
                ))}
                {onCreateType && (
                  <option value="__create__" data-cta>
                    {strings.createCategory}
                  </option>
                )}
              </Select>
              <FieldError id="task-category-error" show={missingCategory} />
            </label>
            {onCreateType && categoryCreatorOpen && (
              <CategoryCreator
                onCreate={onCreateType}
                disabled={pending || categoriesUnavailable}
                open={categoryCreatorOpen}
                onOpenChange={setCategoryCreatorOpen}
                hideTrigger
                openerRef={categorySelect}
                onCreated={(type) =>
                  update({ type_id: type.id, type_label: type.label })
                }
              />
            )}
            {onTypePage && (
              <CategoryPager result={typeResult} onPage={onTypePage} />
            )}
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <label>
              {strings.plannedStart} *
              <DatePicker
                label={strings.plannedStart}
                aria-required="true"
                {...missingRequiredFieldProps(missingStart, 'task-start-error')}
                value={draft.planned_start || ''}
                min={activity.start || undefined}
                max={draft.planned_end || activity.end || undefined}
                optional
                onChange={(planned_start) => update({ planned_start })}
              />
              <FieldError id="task-start-error" show={missingStart} />
            </label>
            <label>
              {strings.plannedEnd} *
              <DatePicker
                label={strings.plannedEnd}
                aria-required="true"
                {...missingRequiredFieldProps(missingEnd, 'task-end-error')}
                value={draft.planned_end || ''}
                min={draft.planned_start || activity.start || undefined}
                max={activity.end || undefined}
                optional
                onChange={(planned_end) => update({ planned_end })}
              />
              <FieldError id="task-end-error" show={missingEnd} />
            </label>
          </div>
        </div>
      </Panel>
      <Panel className="gap-0 overflow-hidden p-0">
        <h2 className="border-b border-border px-6 py-5">
          {strings.budgetAndWeight}
        </h2>
        <div className="grid gap-4 p-6 sm:grid-cols-2">
          <label>
            {strings.operationAmount} *
            <ExactNumberInput
              aria-label={strings.taskPlannedAmount}
              aria-required="true"
              {...missingRequiredFieldProps(missingAmount, 'task-amount-error')}
              value={draft.allocation}
              onChange={(allocation) => update({ allocation })}
            />
            <FieldError id="task-amount-error" show={missingAmount} />
          </label>
          <label>
            {strings.taskWeightPercent} *
            <ExactNumberInput
              min="0"
              max="100"
              step="1"
              aria-label={strings.taskWeightPercent}
              aria-required="true"
              {...missingRequiredFieldProps(missingWeight, 'task-weight-error')}
              value={draft.weight || ''}
              onChange={(weight) => update({ weight })}
            />
            <FieldError id="task-weight-error" show={missingWeight} />
          </label>
        </div>
      </Panel>
      <Panel className="gap-0 overflow-hidden p-0">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-6 py-5">
          <h2>
            {draft.subtasks.length
              ? strings.formatString(
                  strings.subtaskHeadingCount,
                  strings.subtasks,
                  draft.subtasks.length,
                )
              : strings.subtasks}
          </h2>
          <Button
            type="button"
            variant="outline"
            onClick={() => setDrawerIndex(null)}
          >
            {strings.addSubtask}
          </Button>
        </div>
        <div className="p-6">
          {draft.subtasks.length ? (
            <div>
              <CompactAllocationTable
                rows={draft.subtasks}
                nameHeader={strings.subtask}
                amountHeader={strings.compactPlannedAmount}
                weightHeader={strings.weight}
                actionsHeader={strings.actions}
                datesToComplete={strings.datesToComplete}
                renderActions={(child, index) => (
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() => setDrawerIndex(index)}
                    >
                      {strings.modify}
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      onClick={(event) =>
                        setRemoval({
                          index,
                          opener: { current: event.currentTarget },
                          label: strings.removeSubtask,
                          message: strings.formatString(
                            strings.removeNamed,
                            child.name,
                          ),
                        })
                      }
                    >
                      {strings.remove}
                    </Button>
                  </div>
                )}
                footer={
                  <tr className="font-semibold">
                    <td className="px-3 pt-4">{strings.subtaskTotal}</td>
                    <td className="px-3 pt-4">
                      {formatXof(amountTotal)} / {formatXof(draft.allocation)}
                    </td>
                    <td className="px-3 pt-4">
                      {formatExactNumber(weightTotal / 100)} / 100 %
                    </td>
                    <td />
                  </tr>
                }
              />
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">{strings.noSubtask}</p>
          )}
        </div>
      </Panel>
      <div className="flex flex-wrap justify-end gap-3">
        <Button type="button" variant="outline" onClick={onCancel}>
          {strings.cancel}
        </Button>
        <Button type="submit" disabled={pending}>
          {strings.saveTask}
        </Button>
      </div>
      {drawerIndex !== undefined && (
        <SubtaskDrawer
          task={draft}
          index={drawerIndex}
          initialErrors={childErrors?.[draft.subtasks[drawerIndex]?._key]}
          onClose={() => setDrawerIndex(undefined)}
          onSave={(child) => {
            onChildValidated(child._key)
            update({
              subtasks:
                drawerIndex === null
                  ? [...draft.subtasks, child]
                  : draft.subtasks.map((row, index) =>
                      index === drawerIndex ? child : row,
                    ),
            })
            setDrawerIndex(undefined)
          }}
        />
      )}
      <ConfirmRemoval
        removal={removal}
        onClose={() => setRemoval(null)}
        onConfirm={() => {
          update({
            subtasks: draft.subtasks.filter(
              (_, index) => index !== removal.index,
            ),
          })
          setRemoval(null)
        }}
      />
    </Panel>
  )
}

export function ActivityForm({
  year,
  projectId,
  onCreateType,
  types = [],
  typeResult,
  onTypePage,
  pending,
  optionsUnavailable = false,
  initial,
  onSubmit,
  onCancel,
}) {
  const suggestedStart =
    !initial && Number(year) === new Date().getFullYear()
      ? localDateInput()
      : ''
  const [name, setName] = useState(initial?.name || '')
  const [draftBase, setDraftBase] = useState(initial)
  const [description, setDescription] = useState(initial?.description || '')
  const [amount, setAmount] = useState(initial?.allocation ?? '')
  const [start, setStart] = useState(initial?.planned_start || suggestedStart)
  const [end, setEnd] = useState(
    initial ? initial.planned_end || '' : addThreeMonths(suggestedStart),
  )
  const [tasks, setTasks] = useState(() =>
    (initial?.tasks || []).map((task) => ({
      ...task,
      weight: editableWholePercentage(task.weight),
      _key: task.id || crypto.randomUUID(),
      subtasks: (task.subtasks || []).map((child) => ({
        ...child,
        weight: editableWholePercentage(child.weight),
        _key: child.id || crypto.randomUUID(),
      })),
    })),
  )
  const [taskEditor, setTaskEditor] = useState(null)
  const taskSectionHeading = useRef(null)
  const [removal, setRemoval] = useState(null)
  const [file, setFile] = useState(null)
  const [feedback, setFeedback] = useState({
    problems: [],
    fields: {},
    tasks: {},
    children: {},
  })
  const requestKey = useRef(initial ? null : crypto.randomUUID())
  const total = sumAmounts(tasks)
  const taskWeightTotal = tasks.reduce(
    (sum, task) => sum + percentagePoints(task.weight),
    0,
  )
  const problems = activitySubmissionProblems({
    name,
    start,
    end,
    amount,
    tasks,
  })
  const incompleteDraftProblems = draftProblems({
    name,
    start,
    end,
    amount,
    tasks,
  })
  const visibleProblems = feedback.problems
  const {
    name: missingName,
    start: missingStart,
    end: missingEnd,
    amount: missingAmount,
  } = feedback.fields
  const restoreActivityEditorFocus = () =>
    setTimeout(() => taskSectionHeading.current?.focus(), 0)

  if (taskEditor)
    return (
      <TaskEditor
        task={taskEditor.task}
        activity={{
          id: initial?.id,
          projectId: projectId || initial?.project_id,
          name,
          start,
          end,
          year,
          approved_revision_id: initial?.approved_revision_id,
        }}
        types={types}
        pending={pending}
        categoriesUnavailable={optionsUnavailable}
        typeResult={typeResult}
        onTypePage={onTypePage}
        onReturnToActivity={() => {
          setTaskEditor(null)
          restoreActivityEditorFocus()
        }}
        onCreateType={onCreateType}
        onCancel={() => {
          setTaskEditor(null)
          restoreActivityEditorFocus()
        }}
        onSave={(task) => {
          setFeedback((current) => ({
            ...current,
            tasks: { ...current.tasks, [task._key]: {} },
          }))
          setTasks((current) =>
            taskEditor.index === null
              ? [...current, task]
              : current.map((row, index) =>
                  index === taskEditor.index ? task : row,
                ),
          )
          setTaskEditor(null)
          restoreActivityEditorFocus()
          toast.success(strings.taskKept)
        }}
        initialErrors={feedback.tasks[taskEditor.task._key]}
        childErrors={feedback.children}
        onChildValidated={(key) =>
          setFeedback((current) => ({
            ...current,
            children: { ...current.children, [key]: {} },
          }))
        }
      />
    )

  return (
    <Panel
      as={BusinessForm}
      noValidate
      className="items-start gap-6 border-0 bg-transparent p-0 lg:grid-cols-[minmax(0,1fr)_280px]"
      onSubmit={async (event) => {
        event.preventDefault()
        if (pending) return false
        const intent = event.nativeEvent.submitter?.value || 'draft'
        if (intent === 'submit' && optionsUnavailable) return false
        const required = intent === 'submit'
        const next = {
          problems: required ? problems : incompleteDraftProblems,
          fields: {},
          tasks: {},
          children: {},
        }
        const fileError = attachmentError(file)
        if (fileError) next.fields.attachment = fileError
        if (!name.trim()) next.fields.name = strings.fieldActivityTitle
        if (required && !start) next.fields.start = strings.fieldStart
        if (required && !end) next.fields.end = strings.fieldEnd
        if (start && end && end < start)
          next.fields.end = strings.fieldDateOrder
        if ((required || amount) && !nonnegativeAmount(amount))
          next.fields.amount = strings.fieldAmount
        tasks.forEach((task) => {
          next.tasks[task._key] = rowFieldErrors(
            task,
            { start, end },
            required,
            required,
          )
          if (required && !task.type_id)
            next.tasks[task._key].category = strings.fieldCategory
          task.subtasks?.forEach((child) => {
            next.children[child._key] = rowFieldErrors(
              child,
              {
                start: task.planned_start,
                end: task.planned_end,
                isTask: true,
              },
              required,
              required,
            )
          })
        })
        setFeedback(next)
        if (next.problems.length || Object.keys(next.fields).length)
          return false
        const body = {
          name: name.trim(),
          description: description.trim(),
          planned_start: start || null,
          planned_end: end || null,
          allocation: amount || null,
          tasks: persistedTasks(tasks),
          ...(draftBase
            ? { expected_version: draftBase.version }
            : { request_key: requestKey.current }),
        }
        try {
          if (!initial && draftBase?.id)
            return await onSubmit(body, intent, file, draftBase.id)
          return await (file
            ? onSubmit(body, intent, file)
            : onSubmit(body, intent))
        } catch (error) {
          if (error.savedActivity) {
            setDraftBase(error.savedActivity)
            setTasks((current) =>
              current.map((task, index) => {
                const savedTask = error.savedActivity.tasks?.[index]
                if (!savedTask) return task
                return {
                  ...task,
                  id: savedTask.id || task.id,
                  subtasks: (task.subtasks || []).map((child, childIndex) => ({
                    ...child,
                    id: savedTask.subtasks?.[childIndex]?.id || child.id,
                  })),
                }
              }),
            )
          }
          if (error.fileSaved) setFile(null)
          if (error.name === 'AbortError' || error.status === 401) return false
          const rejected = {
            problems: [],
            fields: {},
            tasks: {},
            children: {},
            business: !error.fields?.length,
          }
          const names = {
            name: 'name',
            allocation: 'amount',
            planned_start: 'start',
            planned_end: 'end',
            type_id: 'category',
            weight: 'weight',
            description: 'description',
          }
          for (const issue of error.fields || []) {
            const path = issue.path || []
            if (path.length === 1 && names[path[0]])
              rejected.fields[names[path[0]]] = issue.message
            else if (path[0] === 'tasks' && tasks[path[1]]) {
              const task = tasks[path[1]]
              const child = path[2] === 'subtasks' && task.subtasks?.[path[3]]
              const target = child ? rejected.children : rejected.tasks
              const key = child ? child._key : task._key
              target[key] = {
                ...target[key],
                [names[path.at(-1)] || path.at(-1)]: issue.message,
              }
              rejected.problems.push(
                `${task.name}${child ? `, ${child.name}` : ''} : ${issue.message}`,
              )
            } else rejected.problems.push(issue.message)
          }
          if (!error.fields?.length)
            rejected.problems.push(
              ['network', 'malformed'].includes(error.kind) ||
                error.status >= 500
                ? strings.saveUnconfirmed
                : error.message || strings.saveRefused,
            )
          setFeedback(rejected)
          return false
        }
      }}
    >
      {(visibleProblems.length > 0 ||
        Object.keys(feedback.fields).length > 0) && (
        <section
          role="alert"
          className="rounded-panel border border-warning bg-warning-soft p-5 text-warning lg:col-span-2"
        >
          {!feedback.business && (
            <h2 className="font-semibold">{strings.formCheck}</h2>
          )}
          <ul className="mt-3 list-disc space-y-2 pl-5">
            {visibleProblems.map((problem) => (
              <li key={problem}>{problem}</li>
            ))}
          </ul>
        </section>
      )}
      <div className="grid min-w-0 gap-6">
        <Panel className="gap-0 overflow-hidden p-0">
          <h2 className="border-b border-border px-5 py-4">
            {strings.generalInformation}
          </h2>
          <div className="grid gap-5 p-5">
            <label>
              {strings.activityName} *
              <input
                aria-label={strings.activityName}
                aria-required="true"
                {...missingRequiredFieldProps(
                  missingName,
                  'activity-name-error',
                )}
                maxLength={200}
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
              <FieldError id="activity-name-error" show={missingName} />
            </label>
            <label>
              {strings.description}
              <textarea
                aria-label={strings.description}
                {...missingRequiredFieldProps(
                  feedback.fields.description,
                  'activity-description-error',
                )}
                maxLength={4000}
                value={description}
                onChange={(event) => setDescription(event.target.value)}
              />
              <FieldError
                id="activity-description-error"
                show={feedback.fields.description}
              />
            </label>
          </div>
        </Panel>
        <Panel className="gap-0 overflow-hidden p-0">
          <h2 className="border-b border-border px-5 py-4">
            {strings.planningTitle}
          </h2>
          <div className="grid gap-4 p-5 sm:grid-cols-2">
            <label>
              {strings.startDate} *
              <DatePicker
                label={strings.startDate}
                aria-required="true"
                {...missingRequiredFieldProps(
                  missingStart,
                  'activity-start-error',
                )}
                value={start}
                min={year ? `${year}-01-01` : undefined}
                max={year ? `${year}-12-31` : undefined}
                optional
                onChange={setStart}
              />
              <FieldError id="activity-start-error" show={missingStart} />
            </label>
            <label>
              {strings.endDate} *
              <DatePicker
                label={strings.endDate}
                aria-required="true"
                {...missingRequiredFieldProps(missingEnd, 'activity-end-error')}
                value={end}
                min={start || undefined}
                optional
                onChange={setEnd}
              />
              <FieldError id="activity-end-error" show={missingEnd} />
            </label>
          </div>
        </Panel>
        <Panel className="gap-0 overflow-hidden p-0">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-5 py-4">
            <h2 ref={taskSectionHeading} tabIndex={-1}>
              {strings.operationsBudget}
            </h2>
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setTaskEditor({ index: null, task: emptyTask() })
              }}
            >
              {strings.addOperation}
            </Button>
          </div>
          <div className="grid gap-5 p-5">
            <label className="max-w-80">
              {strings.plannedAmount} *
              <ExactNumberInput
                aria-label={strings.plannedAmount}
                aria-required="true"
                {...missingRequiredFieldProps(
                  missingAmount,
                  'activity-amount-error',
                )}
                value={amount}
                onChange={setAmount}
              />
              <FieldError id="activity-amount-error" show={missingAmount} />
            </label>
            {tasks.length ? (
              <CompactAllocationTable
                rows={tasks}
                nameHeader={strings.operation}
                amountHeader={strings.compactPlannedAmount}
                weightHeader={strings.weight}
                actionsHeader={strings.actions}
                datesToComplete={strings.datesToComplete}
                categoryFor={(task) =>
                  task.type_label ||
                  types.find((type) => type.id === task.type_id)?.label ||
                  strings.categoryToComplete
                }
                detailFor={(task) =>
                  task.subtasks?.length
                    ? subtaskCountLabel(task.subtasks.length)
                    : ''
                }
                renderActions={(task, index) => (
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() => {
                        setTaskEditor({
                          index,
                          task: {
                            ...task,
                            subtasks: [...(task.subtasks || [])],
                          },
                        })
                      }}
                    >
                      {strings.modify}
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      onClick={(event) =>
                        setRemoval({
                          index,
                          opener: { current: event.currentTarget },
                          label: strings.removeTask,
                          message: strings.formatString(
                            strings.removeNamed,
                            task.name,
                          ),
                        })
                      }
                    >
                      {strings.remove}
                    </Button>
                  </div>
                )}
              />
            ) : (
              <p className="text-sm text-muted-foreground">{strings.noTask}</p>
            )}
          </div>
        </Panel>
        <Panel className="gap-0 overflow-hidden p-0">
          <h2 className="border-b border-border px-5 py-4">
            {strings.attachments}
          </h2>
          <div className="p-5">
            <FileSelection
              label={strings.optionalFile}
              chooseLabel={strings.chooseFile}
              emptyLabel={strings.noFileSelected}
              file={file}
              error={feedback.fields.attachment}
              accept="application/pdf,image/jpeg,image/png"
              onChange={(event) => setFile(event.target.files?.[0] || null)}
            />
          </div>
        </Panel>
      </div>
      <Panel
        as="aside"
        className="gap-0 overflow-hidden p-0 lg:sticky lg:top-6"
      >
        <h2 className="border-b border-border px-5 py-4">
          {strings.distribution}
        </h2>
        <dl className="grid gap-5 p-5 text-sm">
          <div>
            <dt className="text-muted-foreground">
              {strings.activityBudgetSummary}
            </dt>
            <dd className="mt-1 font-semibold">{formatXof(amount)}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">{strings.operationTotal}</dt>
            <dd className="mt-1 font-semibold">{formatXof(total)}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">{strings.budgetRemaining}</dt>
            <dd className="mt-1 font-semibold">
              {nonnegativeAmount(amount)
                ? formatXof(BigInt(amount) - total)
                : '-'}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">{strings.taskWeightTotal}</dt>
            <dd className="mt-1 font-semibold">
              {formatExactNumber(taskWeightTotal / 100)} / 100 %
            </dd>
          </div>
        </dl>
      </Panel>
      <div className="flex flex-wrap justify-end gap-3 lg:col-span-2">
        {onCancel && (
          <Button
            type="button"
            variant="outline"
            disabled={pending}
            onClick={onCancel}
          >
            {strings.cancel}
          </Button>
        )}
        <Button
          type="submit"
          name="intent"
          value="draft"
          variant="outline"
          disabled={pending}
        >
          {strings.saveDraft}
        </Button>
        <Button
          type="submit"
          name="intent"
          value="submit"
          disabled={pending || optionsUnavailable}
        >
          {strings.submitReview}
        </Button>
      </div>
      <ConfirmRemoval
        removal={removal}
        onClose={() => setRemoval(null)}
        onConfirm={() => {
          setTasks((current) =>
            current.filter((_, index) => index !== removal.index),
          )
          setRemoval(null)
        }}
      />
    </Panel>
  )
}
