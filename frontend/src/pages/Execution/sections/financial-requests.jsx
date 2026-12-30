import { BusinessForm } from '@/components/shared/BusinessForm'
import { Modal } from '@/components/shared/BusinessModal'
import { CorrectionNotice } from '@/components/shared/CorrectionNotice'
import { FormErrorSummary } from '@/components/shared/FormErrorSummary'
import { Panel } from '@/components/shared/layout'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { Button } from '@/components/ui/button'
import { ApiUrls } from '@/data/ApiUrls'
import { formatDate, formatDateTime, formatXof } from '@/helpers/format'
import { strings } from '@/locales/fr/ExecutionView'
import { createPortal } from 'react-dom'
import { useRef, useState } from 'react'
import {
  FinancialCancellationForm,
  FinancialDecisionHistory,
  FinancialRequestApplicantDetails,
  FinancialRequestCreationContext,
  FinancialRequestCreateForm,
  FinancialRequestSummary,
} from '../FinancialRequestDetails'
import { activeCorrection } from './financial-request-utils'
import { ReversementRequestReview, ReversementStep } from './ReversementSection'

function submitFinancialRequest(
  mutate,
  path,
  body,
  file,
  attachmentPath = `${path}/with-attachment`,
) {
  if (!file) return mutate(path, body, { preserveError: true })
  const metadata = new TextEncoder().encode(
    JSON.stringify({
      name: file.name,
      observation: body.observation || null,
    }),
  )
  const headers = {
    'Content-Type': file.type,
    'X-Request-Metadata-Length': String(metadata.byteLength),
    'X-Expected-Version': String(body.expected_version),
    'X-Request-Amount': String(body.amount),
    ...(body.expected_approved_revision_id
      ? {
          'X-Expected-Approved-Revision-Id': body.expected_approved_revision_id,
        }
      : {}),
    ...(body.expected_disbursement_request_id
      ? {
          'X-Expected-Disbursement-Request-Id':
            body.expected_disbursement_request_id,
        }
      : {}),
  }
  return mutate(attachmentPath, undefined, {
    rawBody: new Blob([metadata, file], { type: file.type }),
    headers,
    preserveError: true,
  })
}

const administrativeStates = strings.administrativeStates

function administrativeStateClass(state) {
  if (state === 'approved') return 'bg-success-badge text-success'
  if (state === 'returned' || state === 'cancelled')
    return 'bg-warning-soft text-warning'
  return 'bg-selected text-primary'
}

function FinancialDecisionForm({
  request,
  version,
  pending,
  path,
  decisionPath,
  mutate,
  onCancel,
}) {
  const [error, setError] = useState('')
  const draftVersion = useRef(null)
  const actions = request.allowed_actions || []
  const canDecide = actions.some((action) =>
    ['prevalidate', 'approve', 'return'].includes(action),
  )
  if (!canDecide) return null
  return (
    <BusinessForm
      className="order-last grid gap-5"
      noValidate
      onChangeCapture={() => {
        draftVersion.current ??= version
      }}
      onSubmit={async (event) => {
        const decision = event.nativeEvent.submitter?.value
        if (!['prevalidate', 'approve', 'return'].includes(decision))
          return false
        const data = new FormData(event.currentTarget)
        const reason = String(data.get('reason') || '').trim()
        if (decision === 'return' && !reason) {
          setError(strings.financialReturnReasonRequired)
          return false
        }
        try {
          const result = await mutate(
            decisionPath || `${path}/${request.id}/decisions`,
            {
              expected_version: draftVersion.current ?? version,
              decision,
              ...(reason ? { reason } : {}),
            },
            { preserveError: true },
          )
          if (result !== false) onCancel()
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
        {strings.financialDecisionObservation}
        <textarea
          name="reason"
          maxLength="4000"
          aria-invalid={Boolean(error)}
          aria-describedby={error ? 'financial-decision-error' : undefined}
        />
      </label>
      {error && (
        <p
          id="financial-decision-error"
          role="alert"
          className="text-sm text-danger"
        >
          {error}
        </p>
      )}
      <div data-ui="modal-actions" className="order-last">
        <Button type="button" variant="outline" onClick={onCancel}>
          {strings.cancelEntry}
        </Button>
        {actions.includes('return') && (
          <Button
            type="submit"
            value="return"
            variant="outline"
            disabled={pending || !navigator.onLine}
          >
            {strings.returnForCorrection}
          </Button>
        )}
        {actions.includes('prevalidate') && (
          <Button
            type="submit"
            value="prevalidate"
            disabled={pending || !navigator.onLine}
          >
            {strings.prevalidate}
          </Button>
        )}
        {actions.includes('approve') && (
          <Button
            type="submit"
            value="approve"
            disabled={pending || !navigator.onLine}
          >
            {strings.authorize}
          </Button>
        )}
      </div>
    </BusinessForm>
  )
}

export function FinancialRequestTableRow({
  request,
  detail,
  result,
  role,
  authorizedAmount,
  historicalPage,
  pending,
  mutate,
  error,
  clearError,
  reversementRequests,
}) {
  const [open, setOpen] = useState(false)
  const opener = useRef(null)
  const close = () => {
    clearError()
    setOpen(false)
  }
  const actions = request.allowed_actions || []
  const requestPermission = {
    funding: 'funding.request',
    disbursement: 'disbursement.request',
    virement: 'transfer.request',
    zero: 'zero_spending.declare',
    reversement: 'repayment.request',
  }[request.drawer]
  const mayRequest = detail.permissions
    ? detail.permissions.includes(requestPermission)
    : role === 'AGENT_SAISIE'
  const actionLabel = actions.some((action) =>
    ['prevalidate', 'approve', 'return'].includes(action),
  )
    ? 'Examiner'
    : request.state === 'returned' && mayRequest
      ? 'Reprendre'
      : 'Consulter'
  const modalLabel =
    request.drawer === 'virement'
      ? strings.virementRequest
      : request.drawer === 'funding'
        ? strings.fundingTitle
        : request.drawer === 'zero'
          ? strings.zeroSpendingDeclaration
          : request.drawer === 'reversement'
            ? 'Demande de reversement'
            : strings.disbursementRequest
  const correction =
    !result?.previous && result?.data?.[0]?.id === request.id
      ? activeCorrection(request)
      : null
  return (
    <>
      <tr className="border-b border-border last:border-0">
        <td className="p-3">
          <strong className="block text-navy">{request.kind}</strong>
          <span className="text-xs text-muted-foreground">
            {request.submitted_at
              ? `${strings.submittedOn}: ${formatDate(request.submitted_at)}`
              : 'Date non renseignée'}
          </span>
        </td>
        <td className="p-3 text-right font-medium">
          {formatXof(request.amount)}
        </td>
        <td className="p-3">
          <StatusBadge className={administrativeStateClass(request.state)}>
            {administrativeStates[request.state] || request.state}
          </StatusBadge>
        </td>
        <td className="p-3 text-right">
          <Button
            ref={opener}
            type="button"
            variant="outline"
            size="sm"
            onClick={() => {
              clearError()
              setOpen(true)
            }}
          >
            {actionLabel}
          </Button>
        </td>
      </tr>
      {open &&
        createPortal(
          <Modal
            open
            onClose={close}
            label={modalLabel}
            opener={opener}
            variant="dialog"
            size="standard"
          >
            <div className="p-6 [&>[data-ui='planning-card']]:rounded-none [&>[data-ui='planning-card']]:border-0 [&>[data-ui='planning-card']]:bg-transparent [&>[data-ui='planning-card']]:p-0 [&>[data-ui='planning-card']]:shadow-none">
              <CorrectionNotice
                title={strings.returnedRequestTitle}
                correction={correction}
                className="mb-5"
              />
              {error && (
                <p
                  role="alert"
                  className="mb-4 border-l-4 border-l-danger bg-white p-3"
                >
                  {error}
                </p>
              )}
              {request.drawer === 'reversement' &&
              (['approved', 'returned', 'cancelled'].includes(request.state) ||
                !request.allowed_actions?.some((action) =>
                  ['prevalidate', 'approve', 'return', 'cancel'].includes(
                    action,
                  ),
                )) ? (
                <ReversementRequestReview
                  request={request}
                  detail={detail}
                  showSummary
                  statusLabel={
                    administrativeStates[request.state] || request.state
                  }
                  heading="Observation"
                />
              ) : request.drawer === 'reversement' ? (
                <ReversementStep
                  detail={detail}
                  current={{
                    activity_version:
                      reversementRequests?.activity_version || detail.version,
                    reversement: {
                      required_amount: request.amount,
                      status: 'required',
                      current_declaration: null,
                      allowed_actions: [],
                    },
                  }}
                  requests={
                    reversementRequests
                      ? {
                          ...reversementRequests,
                          data: [request],
                          allowed_actions:
                            request.state === 'approved'
                              ? []
                              : reversementRequests.allowed_actions,
                        }
                      : null
                  }
                  pending={pending}
                  mutate={mutate}
                  error={error}
                  clearError={clearError}
                  onPage={() => {}}
                />
              ) : request.drawer === 'funding' ? (
                <FundingSection
                  fallback={null}
                  detail={detail}
                  result={result}
                  current={request}
                  pending={pending}
                  mutate={mutate}
                  onCancel={close}
                  activeCorrectionId={correction?.id}
                />
              ) : request.drawer === 'disbursement' ? (
                <DisbursementSection
                  fallback={null}
                  detail={detail}
                  result={result}
                  selected={request}
                  role={role}
                  authorizedAmount={authorizedAmount}
                  historicalPage={historicalPage}
                  pending={pending}
                  mutate={mutate}
                  onCancel={close}
                  activeCorrectionId={correction?.id}
                />
              ) : request.drawer === 'virement' ? (
                <VirementSection
                  fallback={null}
                  detail={detail}
                  result={result}
                  current={request}
                  role={role}
                  authorizedAmount={authorizedAmount}
                  historicalPage={historicalPage}
                  pending={pending}
                  mutate={mutate}
                  onCancel={close}
                  activeCorrectionId={correction?.id}
                />
              ) : (
                <ZeroSpendingSection
                  fallback={null}
                  detail={detail}
                  result={result}
                  current={request}
                  role={role}
                  pending={pending}
                  mutate={mutate}
                  onCancel={close}
                  activeCorrectionId={correction?.id}
                />
              )}
            </div>
          </Modal>,
          document.body,
        )}
    </>
  )
}

export function ZeroSpendingSection({
  fallback,
  detail,
  result,
  current,
  role,
  pending,
  mutate,
  onCancel,
  activeCorrectionId,
}) {
  const draftBasis = useRef(null)
  const [formError, setFormError] = useState({ fields: {}, form: '' })
  if (!result) return fallback
  const declarations = result.data
  const active =
    current ||
    declarations.find(
      (row) => row.state !== 'returned' && row.state !== 'cancelled',
    )
  const stateLabels = strings.zeroSpendingStates
  const version = active?.activity_version || detail.version
  const captureDraftBasis = () => {
    draftBasis.current ??= {
      version,
      approvedRevisionId: detail.approved_revision_id,
    }
  }
  const submit = async (path, body) => {
    setFormError({ fields: {}, form: '' })
    try {
      const response = await mutate(path, body, { preserveError: true })
      if (response !== false) onCancel()
      return response
    } catch (error) {
      const reasonIssue = error.fields?.find(
        (issue) => issue.path?.[0] === 'reason',
      )
      setFormError({
        fields: reasonIssue ? { reason: reasonIssue.message } : {},
        form: reasonIssue
          ? ''
          : error.status === 422
            ? strings.zeroSpendingRejected
            : error.message || strings.requestSaveRefused,
      })
      return false
    }
  }
  return (
    <Panel
      aria-labelledby="zero-spending-title"
      className="flex min-h-0 flex-1 flex-col"
    >
      <div className="flex justify-between items-center gap-5 flex-wrap [&_form]:flex [&_form]:gap-3 [&_form]:items-end [&_form]:flex-wrap">
        <div>
          <p className="text-primary text-xs font-bold tracking-[0.08em] uppercase">
            {strings.closureWithoutSpending}
          </p>
          <h2 id="zero-spending-title">{strings.zeroSpendingTitle}</h2>
        </div>
        {active && <strong>{stateLabels[active.state]}</strong>}
      </div>
      <p>{strings.zeroSpendingExplanation}</p>
      <FormErrorSummary
        show={Boolean(
          formError.form || Object.keys(formError.fields).length > 0,
        )}
      />
      {formError.form && (
        <p className="rounded-panel border border-warning bg-warning-soft p-4 text-warning">
          {formError.form}
        </p>
      )}
      {active ? (
        <>
          <p className="border-l-4 border-l-primary bg-background py-3 px-4">
            {strings.formatString(strings.reasonValue, {
              reason: active.reason,
            })}
          </p>
          <ol className="border-l border-l-border grid gap-4 ml-2 pl-6 [&_li::marker]:text-primary [&_button]:text-primary [&_button]:font-semibold [&_button]:text-left [&_button]:underline">
            {active.decisions.map((decision) => (
              <li key={decision.id}>
                <strong>
                  {decision.stage === 'supervisor'
                    ? 'Superviseur'
                    : 'Validateur'}
                </strong>
                <span className="block text-sm text-muted-foreground">
                  {stateLabels[decision.outcome] || decision.outcome}
                </span>
                {decision.reason && decision.id !== activeCorrectionId && (
                  <p>{decision.reason}</p>
                )}
              </li>
            ))}
          </ol>
          <div data-ui="modal-actions">
            <Button type="button" variant="outline" onClick={onCancel}>
              Annuler
            </Button>
            {active.allowed_actions.includes('prevalidate') && (
              <Button
                disabled={pending || !navigator.onLine}
                onClick={() =>
                  submit(
                    ApiUrls.activityZeroSpendingDecisions(detail.id, active.id),
                    {
                      expected_version: version,
                      decision: 'prevalidate',
                    },
                  )
                }
              >
                Prévalider
              </Button>
            )}
            {active.allowed_actions.includes('approve') && (
              <Button
                disabled={pending || !navigator.onLine}
                onClick={() =>
                  submit(
                    ApiUrls.activityZeroSpendingDecisions(detail.id, active.id),
                    {
                      expected_version: version,
                      decision: 'approve',
                    },
                  )
                }
              >
                Valider
              </Button>
            )}
          </div>
          {active.allowed_actions.includes('return') && (
            <BusinessForm
              className="grid gap-5 [&_>_label]:w-full"
              noValidate
              onChangeCapture={captureDraftBasis}
              onSubmit={(event) => {
                event.preventDefault()
                const data = new FormData(event.currentTarget)
                const reason = String(data.get('reason') || '').trim()
                if (!reason) {
                  setFormError({
                    fields: { reason: strings.financialReturnReasonRequired },
                    form: '',
                  })
                  return false
                }
                return submit(
                  ApiUrls.activityZeroSpendingDecisions(detail.id, active.id),
                  {
                    expected_version: draftBasis.current?.version ?? version,
                    decision: 'return',
                    reason,
                  },
                )
              }}
            >
              <label>
                Motif du retour *
                <textarea
                  name="reason"
                  required
                  maxLength="4000"
                  aria-invalid={Boolean(formError.fields.reason)}
                  aria-describedby={
                    formError.fields.reason ? 'zero-return-error' : undefined
                  }
                />
                {formError.fields.reason && (
                  <span
                    id="zero-return-error"
                    className="text-xs font-normal text-danger"
                  >
                    {formError.fields.reason}
                  </span>
                )}
              </label>
              <Button
                type="submit"
                variant="outline"
                disabled={pending || !navigator.onLine}
              >
                Retourner
              </Button>
            </BusinessForm>
          )}
          {active.allowed_actions.includes('cancel') && (
            <BusinessForm
              className="grid gap-5 [&_>_label]:w-full"
              noValidate
              onChangeCapture={captureDraftBasis}
              onSubmit={(event) => {
                event.preventDefault()
                const data = new FormData(event.currentTarget)
                const reason = String(
                  data.get('cancellation_reason') || '',
                ).trim()
                if (!reason) {
                  setFormError({
                    fields: { reason: strings.cancellationReasonRequired },
                    form: '',
                  })
                  return false
                }
                return submit(
                  ApiUrls.activityZeroSpendingCancellation(
                    detail.id,
                    active.id,
                  ),
                  {
                    expected_version: draftBasis.current?.version ?? version,
                    reason,
                  },
                )
              }}
            >
              <label>
                {strings.cancellationReasonLabel}
                <textarea
                  name="cancellation_reason"
                  required
                  maxLength="4000"
                  aria-invalid={Boolean(formError.fields.reason)}
                  aria-describedby={
                    formError.fields.reason ? 'zero-cancel-error' : undefined
                  }
                />
                {formError.fields.reason && (
                  <span
                    id="zero-cancel-error"
                    className="text-xs font-normal text-danger"
                  >
                    {formError.fields.reason}
                  </span>
                )}
              </label>
              <Button
                type="submit"
                variant="outline"
                disabled={pending || !navigator.onLine}
              >
                {strings.cancelDeclaration}
              </Button>
            </BusinessForm>
          )}
        </>
      ) : (detail.permissions
          ? detail.permissions.includes('zero_spending.declare')
          : role === 'AGENT_SAISIE') &&
        detail.mutation_unavailable_reason !==
          'activity_assignment_required' ? (
        <BusinessForm
          className="grid gap-5 [&_>_label]:w-full"
          noValidate
          onChangeCapture={captureDraftBasis}
          onSubmit={(event) => {
            event.preventDefault()
            const data = new FormData(event.currentTarget)
            const reason = String(data.get('reason') || '').trim()
            if (!reason) {
              setFormError({
                fields: { reason: strings.zeroSpendingReasonRequired },
                form: '',
              })
              return false
            }
            return submit(ApiUrls.activityZeroSpending(detail.id), {
              expected_version: draftBasis.current?.version ?? detail.version,
              expected_approved_revision_id:
                draftBasis.current?.approvedRevisionId ??
                detail.approved_revision_id,
              reason,
            })
          }}
        >
          <label>
            Motif de l’absence de dépense *
            <textarea
              name="reason"
              required
              maxLength="4000"
              aria-invalid={Boolean(formError.fields.reason)}
              aria-describedby={
                formError.fields.reason ? 'zero-submit-error' : undefined
              }
            />
            {formError.fields.reason && (
              <span
                id="zero-submit-error"
                className="text-xs font-normal text-danger"
              >
                {formError.fields.reason}
              </span>
            )}
          </label>
          <div data-ui="modal-actions">
            <Button type="button" variant="outline" onClick={onCancel}>
              Annuler
            </Button>
            <Button type="submit" disabled={pending || !navigator.onLine}>
              Soumettre la déclaration
            </Button>
          </div>
        </BusinessForm>
      ) : (
        <p>{strings.noPendingZeroSpending}</p>
      )}
      {declarations.some((row) =>
        ['returned', 'cancelled'].includes(row.state),
      ) && (
        <details>
          <summary>{strings.returnedDeclarations}</summary>
          <ol className="border-l border-l-border grid gap-4 ml-2 pl-6 [&_li::marker]:text-primary [&_button]:text-primary [&_button]:font-semibold [&_button]:text-left [&_button]:underline">
            {declarations
              .filter((row) => ['returned', 'cancelled'].includes(row.state))
              .map((row) => (
                <li key={row.id}>
                  <strong className="block">{stateLabels[row.state]}</strong>
                  <span className="block">{row.reason}</span>
                  {row.cancellation?.reason && (
                    <p>Motif d’annulation : {row.cancellation.reason}</p>
                  )}
                </li>
              ))}
          </ol>
        </details>
      )}
    </Panel>
  )
}

export function DisbursementSection({
  fallback,
  detail,
  result,
  selected,
  authorizedAmount,
  historicalPage,
  pending,
  mutate,
  onCancel,
  activeCorrectionId,
}) {
  if (!result) return fallback
  const requests = result.data
  const active = requests.find((request) =>
    ['submitted', 'prevalidated'].includes(request.state),
  )
  const current =
    selected ||
    active ||
    (!historicalPage && requests[0]?.state === 'returned' ? requests[0] : null)
  const stateLabels = {
    submitted: 'Soumise au Superviseur',
    prevalidated: 'Prévalidée, en attente du Validateur',
    returned: 'Retournée pour correction',
    approved: 'Autorisée',
    cancelled: 'Annulée',
  }
  const canSubmit =
    !historicalPage &&
    !active &&
    (!selected || ['returned', 'cancelled'].includes(selected.state)) &&
    detail.disbursement_can_submit
  const version = current?.activity_version || detail.version
  return (
    <Panel
      aria-label={strings.disbursementAuthorization}
      className="flex min-h-0 flex-1 flex-col"
    >
      <div className="grid gap-1 text-sm text-muted-foreground">
        <p>{detail.name}</p>
        {current && (
          <p>
            {strings.activityReference}: {detail.reference}
          </p>
        )}
      </div>
      {current ? (
        <>
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <StatusBadge className={administrativeStateClass(current.state)}>
              {administrativeStates[current.state] || current.state}
            </StatusBadge>
            <span>
              {strings.submittedOn}: {formatDate(current.submitted_at)}
            </span>
          </div>
          <FinancialRequestSummary
            requested={current.amount}
            authorized={authorizedAmount}
            budget={detail.approved_allocation}
            spending={detail.spending_total}
            requestedLabel={strings.requestedTotal}
            authorizedLabel={strings.currentAuthorizedTotal}
            unavailableLabel={strings.notProvided}
          />
          <FinancialRequestApplicantDetails request={current} />
          <FinancialDecisionHistory
            decisions={current.decisions}
            stateLabels={stateLabels}
            hiddenReasonDecisionId={activeCorrectionId}
          />
          <FinancialDecisionForm
            request={current}
            version={version}
            pending={pending}
            path={ApiUrls.activityDisbursements(detail.id)}
            decisionPath={ApiUrls.activityDisbursementDecisions(
              detail.id,
              current.id,
            )}
            mutate={mutate}
            onCancel={onCancel}
          />
          <FinancialCancellationForm
            request={current}
            version={version}
            path={ApiUrls.activityDisbursements(detail.id)}
            cancellationPath={ApiUrls.activityDisbursementCancellation(
              detail.id,
              current.id,
            )}
            pending={pending}
            mutate={mutate}
            onSuccess={onCancel}
            className="order-last [&_>_label]:w-full"
          />
        </>
      ) : null}
      {!current && (
        <FinancialRequestCreationContext
          authorized={authorizedAmount}
          budget={detail.approved_allocation}
        />
      )}
      {(!current || ['returned', 'cancelled'].includes(current.state)) &&
        (canSubmit && detail.disbursement_remaining_amount !== '0' ? (
          <FinancialRequestCreateForm
            canUpload={
              !Array.isArray(detail.permissions) ||
              detail.permissions.includes('document.upload')
            }
            maximumAmount={detail.disbursement_remaining_amount}
            pending={!canSubmit || pending}
            onCancel={onCancel}
            onSubmit={async (values, file) => {
              const result = await submitFinancialRequest(
                mutate,
                ApiUrls.activityDisbursements(detail.id),
                {
                  expected_version: detail.version,
                  expected_approved_revision_id: detail.approved_revision_id,
                  ...values,
                },
                file,
                ApiUrls.activityDisbursementWithAttachment(detail.id),
              )
              if (result !== false) onCancel()
              return result
            }}
          />
        ) : (
          <p>{strings.authorizationHelp}</p>
        ))}
    </Panel>
  )
}

export function VirementSection({
  fallback,
  detail,
  result,
  current,
  authorizedAmount,
  historicalPage,
  pending,
  mutate,
  onCancel,
  activeCorrectionId,
}) {
  if (!result) return fallback
  const context = detail.virement_context
  const stateLabels = {
    submitted: 'Soumise au Superviseur',
    prevalidated: 'Prévalidée, en attente du Validateur',
    returned: 'Retournée pour correction',
    approved: 'Autorisée',
    cancelled: 'Annulée',
  }
  const version = current?.activity_version || detail.version
  return (
    <Panel
      aria-label={strings.virementAuthorization}
      className="flex min-h-0 flex-1 flex-col"
    >
      <div className="grid gap-1 text-sm text-muted-foreground">
        <p>{detail.name}</p>
        {current && (
          <p>
            {strings.activityReference}: {detail.reference}
          </p>
        )}
      </div>
      {current && (
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <StatusBadge className={administrativeStateClass(current.state)}>
            {administrativeStates[current.state] || current.state}
          </StatusBadge>
          <span>
            {strings.submittedOn}: {formatDate(current.submitted_at)}
          </span>
        </div>
      )}
      {current ? (
        <FinancialRequestSummary
          requested={current.amount}
          authorized={authorizedAmount ?? '0'}
          budget={detail.approved_allocation}
          spending={detail.spending_total}
          requestedLabel={strings.requestedTotal}
          authorizedLabel={strings.authorizedVirementsTotal}
          unavailableLabel={strings.notProvided}
        />
      ) : (
        <FinancialRequestCreationContext
          authorized={authorizedAmount ?? '0'}
          authorizedLabel={strings.authorizedVirementsTotal}
          budget={detail.approved_allocation}
        />
      )}
      {current?.state === 'returned' && <p>{strings.virementReturned}</p>}
      {current ? (
        <>
          <FinancialRequestApplicantDetails request={current} />
          <FinancialDecisionHistory
            decisions={current.decisions}
            stateLabels={stateLabels}
            hiddenReasonDecisionId={activeCorrectionId}
          />
          <FinancialDecisionForm
            request={current}
            version={version}
            pending={pending}
            path={ApiUrls.activityVirements(detail.id)}
            decisionPath={ApiUrls.activityVirementDecisions(
              detail.id,
              current.id,
            )}
            mutate={mutate}
            onCancel={onCancel}
          />
          <FinancialCancellationForm
            request={current}
            version={version}
            path={ApiUrls.activityVirements(detail.id)}
            cancellationPath={ApiUrls.activityVirementCancellation(
              detail.id,
              current.id,
            )}
            pending={pending}
            mutate={mutate}
            onSuccess={onCancel}
            className="[&_>_label]:w-full"
          />
        </>
      ) : null}
      {(!current || ['returned', 'cancelled'].includes(current.state)) &&
        (context.can_submit && !historicalPage ? (
          <FinancialRequestCreateForm
            canUpload={
              !Array.isArray(detail.permissions) ||
              detail.permissions.includes('document.upload')
            }
            maximumAmount={context.amount}
            pending={!context.can_submit || pending}
            onCancel={onCancel}
            onSubmit={async (values, file) => {
              const result = await submitFinancialRequest(
                mutate,
                ApiUrls.activityVirements(detail.id),
                {
                  expected_version: detail.version,
                  expected_disbursement_request_id:
                    context.disbursement_request_id,
                  ...values,
                },
                file,
                ApiUrls.activityVirementWithAttachment(detail.id),
              )
              if (result !== false) onCancel()
              return result
            }}
          />
        ) : (
          <p>
            {context.unavailable_reason === 'disbursement_required'
              ? 'L’autorisation de décaissement doit être approuvée auparavant.'
              : 'Consultez l’état et l’historique de l’autorisation.'}
          </p>
        ))}
    </Panel>
  )
}

export function FundingSection({
  detail,
  result,
  current = null,
  pending,
  mutate,
  fallback,
  onCancel,
  activeCorrectionId,
}) {
  const [submitting, setSubmitting] = useState(false)
  if (!result) return fallback
  const basis = result.pending[0]
  const currentSnapshot = result.activity_version === detail.version
  const states = {
    submitted: strings.fundingSubmitted,
    prevalidated: strings.fundingPrevalidated,
    approved: strings.fundingApproved,
    returned: strings.fundingReturned,
    cancelled: strings.fundingCancelled,
  }
  return (
    <Panel className="flex min-h-0 flex-1 flex-col">
      <p>{strings.fundingExplanation}</p>
      {detail.pause_reason === 'funding_required' && (
        <p>{strings.fundingCorrection}</p>
      )}
      {!current && basis && (
        <dl className="grid gap-1">
          <div>
            <dt>{strings.fundingOldBudget}</dt>
            <dd>{formatXof(basis.old_allocation)}</dd>
          </div>
          <div>
            <dt>{strings.fundingNewBudget}</dt>
            <dd>{formatXof(basis.new_allocation)}</dd>
          </div>
          <div>
            <dt>{strings.fundingIncrement}</dt>
            <dd className="font-semibold">{formatXof(basis.amount)}</dd>
          </div>
        </dl>
      )}
      {!current && result.allowed_actions.includes('submit') && (
        <div data-ui="modal-actions">
          <Button type="button" variant="outline" onClick={onCancel}>
            Annuler
          </Button>
          <Button
            type="button"
            disabled={pending || !currentSnapshot}
            loading={submitting}
            onClick={async () => {
              setSubmitting(true)
              try {
                const submitted = await mutate(
                  ApiUrls.activityFundingRequests(detail.id),
                  {
                    expected_version: result.activity_version,
                    expected_approved_revision_id: result.approved_revision_id,
                  },
                )
                if (submitted !== false) onCancel()
              } finally {
                setSubmitting(false)
              }
            }}
          >
            {strings.fundingSubmit}
          </Button>
        </div>
      )}
      {!current && !basis && !result.count && <p>{strings.fundingEmpty}</p>}
      {current && (
        <FundingRequest
          row={current}
          version={result.activity_version}
          enabled={currentSnapshot && detail.state === 'approved'}
          pending={pending}
          mutate={mutate}
          states={states}
          onCancel={onCancel}
          onSuccess={onCancel}
          activeCorrectionId={activeCorrectionId}
        />
      )}
    </Panel>
  )
}

function FundingRequest({
  row,
  version,
  enabled,
  pending,
  mutate,
  states,
  onCancel,
  onSuccess,
  activeCorrectionId,
}) {
  const [reason, setReason] = useState('')
  const [feedback, setFeedback] = useState({ field: '', form: '' })
  const [editVersion, setEditVersion] = useState(version)
  const disabled = pending || !enabled || editVersion !== version
  const actions = row.allowed_actions
  const hasActions = ['prevalidate', 'approve', 'return', 'cancel'].some(
    (action) => actions.includes(action),
  )
  const send = async (action) => {
    const requiresReason = action === 'cancel' || action === 'return'
    if (requiresReason && !reason.trim()) {
      setFeedback({ field: strings.financialReturnReasonRequired, form: '' })
      return false
    }
    setFeedback({ field: '', form: '' })
    try {
      const result = await mutate(
        action === 'cancel'
          ? ApiUrls.activityFundingCancellation(row.activity_id, row.id)
          : ApiUrls.activityFundingDecisions(row.activity_id, row.id),
        {
          expected_version: editVersion,
          ...(action === 'cancel'
            ? { reason: reason.trim() }
            : {
                decision: action,
                ...(['return'].includes(action)
                  ? { reason: reason.trim() }
                  : {}),
              }),
        },
        { preserveError: true },
      )
      if (result !== false) onSuccess()
      return result
    } catch (error) {
      const reasonIssue = error.fields?.find(
        (issue) => issue.path?.[0] === 'reason',
      )
      setFeedback({
        field: reasonIssue?.message || '',
        form: reasonIssue ? '' : error.message || strings.requestSaveRefused,
      })
      return false
    }
  }
  return (
    <article className="border-l-4 border-l-primary bg-background py-3 px-4">
      <h3>
        {formatXof(row.amount)} - {states[row.state]}
      </h3>
      <p>
        {strings.fundingBudget} : {formatXof(row.snapshot.old_allocation)} →{' '}
        {formatXof(row.snapshot.new_allocation)}
      </p>
      <FormErrorSummary show={Boolean(feedback.field || feedback.form)} />
      {feedback.form && <p className="text-sm text-danger">{feedback.form}</p>}
      <time dateTime={row.submitted_at}>
        {formatDateTime(row.submitted_at)}
      </time>
      <ol className="border-l border-l-border grid gap-4 ml-2 pl-6 [&_li::marker]:text-primary [&_button]:text-primary [&_button]:font-semibold [&_button]:text-left [&_button]:underline">
        {row.decisions.map((decision) => (
          <li key={decision.id}>
            {decision.stage === 'supervisor'
              ? strings.fundingSupervisor
              : strings.fundingValidator}{' '}
            :{' '}
            {decision.outcome === 'returned'
              ? strings.fundingReturnedDecision
              : decision.outcome === 'approved'
                ? strings.fundingApprovedDecision
                : strings.fundingPrevalidatedDecision}
            <time
              className="block text-muted-foreground"
              dateTime={decision.decided_at}
            >
              {strings.decidedOn}: {formatDateTime(decision.decided_at)}
            </time>
            {decision.reason && decision.id !== activeCorrectionId && (
              <p>{decision.reason}</p>
            )}
          </li>
        ))}
      </ol>
      {row.cancellation && (
        <p>
          {strings.fundingCancellationReason} : {row.cancellation.reason}
        </p>
      )}
      {(actions.includes('cancel') || actions.includes('return')) && (
        <label>
          {strings.fundingReason}
          <textarea
            maxLength={4000}
            value={reason}
            aria-invalid={Boolean(feedback.field)}
            aria-describedby={
              feedback.field ? 'funding-reason-error' : undefined
            }
            onChange={(event) => setReason(event.target.value)}
            disabled={disabled}
          />
          {feedback.field && (
            <span
              id="funding-reason-error"
              className="text-xs font-normal text-danger"
            >
              {feedback.field}
            </span>
          )}
        </label>
      )}
      {editVersion !== version && (
        <p>
          {strings.fundingStale}{' '}
          <Button
            variant="outline"
            onClick={() => {
              setReason('')
              setFeedback({ field: '', form: '' })
              setEditVersion(version)
            }}
          >
            {strings.fundingReload}
          </Button>
        </p>
      )}
      {hasActions && (
        <div data-ui="modal-actions">
          <Button type="button" variant="outline" onClick={onCancel}>
            Annuler
          </Button>
          {actions.includes('return') && (
            <Button
              variant="outline"
              disabled={disabled}
              onClick={() => send('return')}
            >
              {strings.fundingReturn}
            </Button>
          )}
          {actions.includes('cancel') && (
            <Button
              variant="outline"
              disabled={disabled}
              onClick={() => send('cancel')}
            >
              {strings.fundingCancel}
            </Button>
          )}
          {actions.includes('prevalidate') && (
            <Button disabled={disabled} onClick={() => send('prevalidate')}>
              {strings.fundingPrevalidate}
            </Button>
          )}
          {actions.includes('approve') && (
            <Button disabled={disabled} onClick={() => send('approve')}>
              {strings.fundingApprove}
            </Button>
          )}
        </div>
      )}
    </article>
  )
}
