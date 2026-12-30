import { attachmentError } from '@/helpers/attachments'
import { useRef, useState } from 'react'
import { formatDateTime, formatXof } from '@/helpers/format'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { Button } from '@/components/ui/button'
import { FileSelection } from '@/components/shared/FileSelection'
import { ExactNumberInput } from '@/components/shared/ExactNumberInput'
import { strings } from '@/locales/fr/ExecutionView'

export function FinancialRequestSummary({
  requested,
  authorized,
  budget,
  spending,
  requestedLabel,
  authorizedLabel,
  unavailableLabel,
}) {
  const values = [
    [
      requestedLabel,
      requested === null ? unavailableLabel : formatXof(requested),
    ],
    [
      authorizedLabel,
      authorized === null ? unavailableLabel : formatXof(authorized),
    ],
    [strings.plannedBudget, formatXof(budget)],
    [strings.registeredSpending, formatXof(spending)],
  ]
  return (
    <dl className="grid grid-cols-2 gap-x-8 gap-y-5 text-sm max-[520px]:grid-cols-1">
      {values.map(([label, value]) => (
        <div key={label}>
          <dt className="text-xs text-muted-foreground">{label}</dt>
          <dd className="mt-1 text-base font-medium">{value}</dd>
        </div>
      ))}
    </dl>
  )
}

export function FinancialRequestCreationContext({
  budget,
  authorized,
  authorizedLabel = strings.currentAuthorizedTotal,
  unavailableLabel = strings.notProvided,
}) {
  return (
    <dl className="grid grid-cols-2 gap-8 text-sm max-[520px]:grid-cols-1">
      <div>
        <dt className="text-xs text-muted-foreground">
          {strings.plannedBudget}
        </dt>
        <dd className="mt-1 text-base font-medium">{formatXof(budget)}</dd>
      </div>
      <div>
        <dt className="text-xs text-muted-foreground">{authorizedLabel}</dt>
        <dd className="mt-1 text-base font-medium">
          {authorized === null ? unavailableLabel : formatXof(authorized)}
        </dd>
      </div>
    </dl>
  )
}

export function FinancialDecisionHistory({
  decisions,
  stateLabels,
  hiddenReasonDecisionId,
}) {
  if (!decisions.length) return null
  return (
    <section className="grid gap-3">
      <h3 className="font-semibold">{strings.decisions}</h3>
      <ol className="grid gap-3">
        {decisions.map((decision) => (
          <li key={decision.id} className="text-sm">
            <strong>
              {decision.stage === 'supervisor'
                ? strings.supervisor
                : strings.validator}
            </strong>
            <span className="mt-1 block text-muted-foreground">
              {stateLabels[decision.outcome] || decision.outcome}
            </span>
            <span className="mt-1 block text-muted-foreground">
              {strings.decidedBy}: {decision.actor_name}
            </span>
            <span className="mt-1 block text-muted-foreground">
              {strings.decidedOn}: {formatDateTime(decision.decided_at)}
            </span>
            {decision.reason && decision.id !== hiddenReasonDecisionId && (
              <p className="mt-1">{decision.reason}</p>
            )}
          </li>
        ))}
      </ol>
    </section>
  )
}

export function FinancialRequestApplicantDetails({ request }) {
  if (!request.observation && !request.submitter_name) return null
  return (
    <section className="grid gap-3 text-sm">
      {request.observation && (
        <div>
          <h3 className="font-semibold">{strings.applicantObservation}</h3>
          <p className="mt-2 whitespace-pre-wrap">{request.observation}</p>
        </div>
      )}
      {request.submitter_name && (
        <p className="text-muted-foreground">
          {strings.formatString(strings.submittedBy, {
            name: request.submitter_name,
          })}
        </p>
      )}
    </section>
  )
}

export function FinancialRequestCreateForm({
  canUpload = true,
  maximumAmount,
  pending,
  onCancel,
  onSubmit,
}) {
  const [file, setFile] = useState(null)
  const [amount, setAmount] = useState(String(maximumAmount || ''))
  const [fileError, setFileError] = useState('')
  const [amountError, setAmountError] = useState('')
  const [submitError, setSubmitError] = useState('')
  return (
    <BusinessForm
      className="grid gap-5"
      noValidate
      onSubmit={async (event) => {
        event.preventDefault()
        const data = new FormData(event.currentTarget)
        const nextFileError = attachmentError(canUpload ? file : null)
        setFileError(nextFileError)
        const submittedAmount = String(data.get('amount') || '')
        if (!/^[1-9][0-9]*$/.test(submittedAmount)) {
          setAmountError(strings.positiveAmountRequired)
          return false
        }
        if (BigInt(submittedAmount) > BigInt(maximumAmount)) {
          setAmountError(
            strings.formatString(strings.amountMaximum, {
              amount: formatXof(maximumAmount),
            }),
          )
          return false
        }
        setAmountError('')
        if (nextFileError) return false
        setSubmitError('')
        try {
          return await onSubmit(
            {
              amount: submittedAmount,
              observation: String(data.get('observation') || ''),
            },
            canUpload ? file : null,
          )
        } catch (error) {
          const amountIssue = error.fields?.find(
            (issue) => issue.path?.[0] === 'amount',
          )
          if (amountIssue) setAmountError(amountIssue.message)
          setSubmitError(
            amountIssue ? '' : error.message || strings.requestSaveRefused,
          )
          return false
        }
      }}
    >
      {(amountError || fileError || submitError) && (
        <section
          role="alert"
          className="rounded-panel border border-warning bg-warning-soft p-4 text-warning"
        >
          <h2 className="font-semibold">{strings.formCheck}</h2>
          <p className="mt-2">{amountError || fileError || submitError}</p>
        </section>
      )}
      <label>
        {strings.totalRequestedAmount} *
        <ExactNumberInput
          name="amount"
          aria-label={strings.totalRequestedAmount}
          value={amount}
          onChange={(value) => {
            setAmount(value)
          }}
          required
          aria-invalid={Boolean(amountError)}
          aria-describedby={
            amountError ? 'financial-request-amount-error' : undefined
          }
          onInvalid={() => setAmountError(strings.positiveAmountRequired)}
        />
        {amountError && (
          <span
            id="financial-request-amount-error"
            className="text-xs font-normal text-danger"
            role="alert"
          >
            {amountError}
          </span>
        )}
      </label>
      <label>
        {strings.observation}
        <textarea name="observation" maxLength="4000" />
      </label>
      {canUpload && (
        <FileSelection
          label={strings.supportingDocument}
          chooseLabel={strings.chooseFile}
          emptyLabel={strings.noFileSelected}
          file={file}
          error={fileError}
          accept="application/pdf,image/jpeg,image/png"
          disabled={pending}
          onChange={(event) => setFile(event.target.files?.[0] || null)}
        />
      )}
      <div data-ui="modal-actions">
        <Button type="button" variant="outline" onClick={onCancel}>
          {strings.cancel}
        </Button>
        <Button type="submit" disabled={pending || !navigator.onLine}>
          {strings.submitRequest}
        </Button>
      </div>
    </BusinessForm>
  )
}

export function FinancialCancellationForm({
  request,
  version,
  path,
  cancellationPath,
  pending,
  mutate,
  onSuccess,
  className,
}) {
  const draftVersion = useRef(null)
  const [error, setError] = useState('')
  if (!request.allowed_actions.includes('cancel')) return null
  return (
    <BusinessForm
      className={className}
      noValidate
      onChangeCapture={() => {
        draftVersion.current ??= version
      }}
      onSubmit={async (event) => {
        event.preventDefault()
        const data = new FormData(event.currentTarget)
        const reason = String(data.get('reason') || '')
        if (!reason.trim()) {
          setError(strings.cancellationReasonRequired)
          return false
        }
        setError('')
        try {
          const result = await mutate(
            cancellationPath || `${path}/${request.id}/cancellation`,
            {
              expected_version: draftVersion.current ?? version,
              reason,
            },
            { preserveError: true },
          )
          if (result !== false) onSuccess?.()
          return result
        } catch (caught) {
          const reasonIssue = caught.fields?.find(
            (issue) => issue.path?.[0] === 'reason',
          )
          setError(
            reasonIssue?.message ||
              caught.message ||
              strings.requestSaveRefused,
          )
          return false
        }
      }}
    >
      <label>
        {strings.reasonRequired}
        <textarea
          name="reason"
          maxLength="4000"
          aria-invalid={Boolean(error)}
          aria-describedby={error ? 'financial-cancellation-error' : undefined}
        />
      </label>
      {error && (
        <p
          id="financial-cancellation-error"
          role="alert"
          className="-mt-4 text-xs text-danger"
        >
          {error}
        </p>
      )}
      <Button
        type="submit"
        variant="outline"
        disabled={pending || !navigator.onLine}
      >
        {strings.cancelRequest}
      </Button>
    </BusinessForm>
  )
}
