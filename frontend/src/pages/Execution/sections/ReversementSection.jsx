import { attachmentError } from '@/helpers/attachments'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { DatePicker } from '@/components/shared/DatePicker'
import { FileSelection } from '@/components/shared/FileSelection'
import { Pagination } from '@/components/shared/Pagination'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { Button } from '@/components/ui/button'
import { FormErrorSummary } from '@/components/shared/FormErrorSummary'
import { ApiUrls } from '@/data/ApiUrls'
import { formatDate, formatDateTime, formatXof } from '@/helpers/format'
import { strings } from '@/locales/fr/ExecutionView'
import { CheckCircle2 } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'
import { AdministrativeStep } from './settlement'

export function ReversementRequestReview({
  request,
  detail,
  showSummary = false,
  statusLabel,
  heading = strings.applicantObservation,
}) {
  return (
    <section className="grid gap-4 text-sm">
      {showSummary && (
        <dl className="grid gap-3 border-b border-border pb-4 sm:grid-cols-2">
          <div>
            <dt className="text-muted-foreground">Montant demandé</dt>
            <dd className="font-medium">{formatXof(request.amount)}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">Statut</dt>
            <dd className="font-medium">
              {statusLabel ||
                strings.administrativeStates[request.state] ||
                strings.statusUnavailable}
            </dd>
          </div>
        </dl>
      )}
      {request.observation && (
        <div className="grid gap-1">
          <h3 className="font-medium text-navy">{heading}</h3>
          <p className="whitespace-pre-wrap break-words">
            {request.observation}
          </p>
        </div>
      )}
      {request.attachment &&
        (!Array.isArray(detail.permissions) ||
          detail.permissions.includes('document.download')) && (
          <a
            className="text-primary underline"
            href={ApiUrls.activityReversementAttachment(detail.id, request.id)}
            target="_blank"
            rel="noreferrer"
          >
            Télécharger la pièce jointe
          </a>
        )}
      {(request.decisions?.length > 0 || request.cancellation?.reason) && (
        <section className="grid gap-3 border-t border-border pt-4">
          <h3 className="font-medium text-navy">{strings.decisions}</h3>
          <ol className="grid gap-3 border-l border-border pl-4">
            {(request.decisions || []).map((decision) => (
              <li key={decision.id} className="grid gap-1 text-sm">
                <p className="font-medium">
                  {strings.formatString(strings.requestDecision, {
                    role:
                      decision.stage === 'supervisor'
                        ? strings.supervisorTitle
                        : strings.validatorTitle,
                    name: decision.actor_name,
                    action:
                      strings.requestDecisionActions[decision.outcome] ||
                      strings.requestDecisionActions.unknown,
                  })}
                </p>
                <time
                  className="text-xs text-muted-foreground"
                  dateTime={decision.decided_at}
                >
                  {formatDateTime(decision.decided_at)}
                </time>
                {decision.reason && (
                  <p className="whitespace-pre-wrap break-words">
                    {decision.reason}
                  </p>
                )}
              </li>
            ))}
            {request.cancellation?.reason && (
              <li className="grid gap-1 text-sm">
                <p className="font-medium">
                  {strings.formatString(strings.requestCancellation, {
                    name:
                      request.cancellation.actor_name ||
                      strings.unavailableUser,
                  })}
                </p>
                {request.cancellation.occurred_at && (
                  <time
                    className="text-xs text-muted-foreground"
                    dateTime={request.cancellation.occurred_at}
                  >
                    {formatDateTime(request.cancellation.occurred_at)}
                  </time>
                )}
                <p className="whitespace-pre-wrap break-words">
                  {request.cancellation.reason}
                </p>
              </li>
            )}
          </ol>
        </section>
      )}
    </section>
  )
}

export function ReversementStep({
  detail,
  current,
  history: reversementHistory,
  requests,
  pending,
  mutate,
  error,
  clearError,
  uploadEvidence: uploadReversementEvidence,
  file: reversementFile,
  setFile: setReversementFile,
  uploadError: reversementUploadError,
  setUploadError: setReversementUploadError,
  onPage: onReversementPage,
  suppressDeclaration = false,
}) {
  const canUpload =
    !Array.isArray(detail.permissions) ||
    detail.permissions.includes('document.upload')
  const selectedFile = canUpload ? reversementFile : null
  const reversementRequestId =
    current.reversement.current_declaration?.request_id || current.id
  const [reversementDate, setReversementDate] = useState(
    current.reversement.current_declaration?.return_date || '',
  )
  const [fileError, setFileError] = useState('')
  const [formError, setFormError] = useState('')
  const [cancelError, setCancelError] = useState('')
  const [reviewError, setReviewError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const version = current.activity_version
  const currentRequest = requests?.data?.find(
    (request) => !['returned', 'cancelled'].includes(request.state),
  )
  const canRequest = requests?.allowed_actions?.includes('submit')
  const canDeclare =
    !suppressDeclaration &&
    (current.reversement.current_declaration
      ? current.reversement.allowed_actions.includes('correct')
      : requests
        ? currentRequest?.state === 'approved' &&
          current.reversement.allowed_actions.includes('declare')
        : current.reversement.allowed_actions.includes('declare'))
  const currentDeclaration = current.reversement.current_declaration
  const priorHistoryCount = Math.max(
    0,
    (reversementHistory?.count || 0) - (currentDeclaration ? 1 : 0),
  )
  const priorDeclarations = (reversementHistory?.data || []).filter(
    (entry) => entry.id !== currentDeclaration?.id,
  )
  return (
    <AdministrativeStep
      title={strings.unusedFundsReturn}
      modalLabel={
        !currentRequest && canRequest
          ? 'Demander un reversement'
          : currentRequest &&
              currentRequest.allowed_actions?.some((action) =>
                ['prevalidate', 'approve', 'return', 'cancel'].includes(action),
              )
            ? 'Traiter la demande de reversement'
            : current.reversement.current_declaration
              ? current.reversement.allowed_actions.includes('correct')
                ? strings.editReversement
                : strings.consultReversement
              : strings.confirmReversement
      }
      description={
        current.reversement.status === 'not_required'
          ? strings.noReturnRequired
          : `${strings.returnRequired} : ${formatXof(current.reversement.required_amount)}`
      }
      completed={
        Boolean(current.reversement.current_declaration) ||
        current.reversement.status === 'not_required'
      }
      error={error}
      clearError={clearError}
      actionLabel={
        !currentRequest && canRequest
          ? 'Demander un reversement'
          : currentRequest &&
              currentRequest.allowed_actions?.some((action) =>
                ['prevalidate', 'approve', 'return', 'cancel'].includes(action),
              )
            ? 'Traiter la demande de reversement'
            : current.reversement.current_declaration
              ? current.reversement.allowed_actions.includes('correct')
                ? 'Modifier le reversement'
                : 'Consulter le reversement'
              : (currentRequest?.state === 'approved' && canDeclare) ||
                  current.reversement.allowed_actions.includes('declare')
                ? 'Enregistrer le reversement'
                : null
      }
    >
      {(close) => (
        <>
          {currentRequest && (
            <ReversementRequestReview
              request={currentRequest}
              detail={detail}
            />
          )}
          {currentRequest &&
            currentRequest.allowed_actions?.some((action) =>
              ['prevalidate', 'approve', 'return'].includes(action),
            ) && (
              <BusinessForm
                className="grid gap-5"
                noValidate
                onSubmit={async (event) => {
                  event.preventDefault()
                  const data = new FormData(event.currentTarget)
                  const decision = event.nativeEvent.submitter?.value
                  const reason = String(data.get('reason') || '').trim()
                  const nextError =
                    decision === 'return' && !reason
                      ? 'Indiquez le motif du retour.'
                      : ''
                  setReviewError(nextError)
                  if (nextError) return false
                  const saved = await mutate(
                    ApiUrls.activityReversementDecisions(
                      detail.id,
                      currentRequest.id,
                    ),
                    {
                      expected_version: version,
                      decision,
                      reason: reason || null,
                    },
                  )
                  if (saved) close()
                }}
              >
                <FormErrorSummary show={Boolean(reviewError)} />
                <p className="text-sm font-medium">Revue de la demande</p>
                <label>
                  Motif (obligatoire en cas de retour)
                  <textarea
                    name="reason"
                    maxLength="4000"
                    aria-invalid={Boolean(reviewError)}
                    aria-describedby={
                      reviewError ? 'reversement-review-error' : undefined
                    }
                  />
                  {reviewError && (
                    <span
                      id="reversement-review-error"
                      className="text-sm text-danger"
                    >
                      {reviewError}
                    </span>
                  )}
                </label>
                <div data-ui="modal-actions">
                  {currentRequest.allowed_actions.includes('return') && (
                    <Button type="submit" name="decision" value="return">
                      Retourner
                    </Button>
                  )}
                  {currentRequest.allowed_actions.includes('prevalidate') && (
                    <Button type="submit" name="decision" value="prevalidate">
                      Prévalider
                    </Button>
                  )}
                  {currentRequest.allowed_actions.includes('approve') && (
                    <Button type="submit" name="decision" value="approve">
                      Approuver
                    </Button>
                  )}
                </div>
              </BusinessForm>
            )}
          {currentRequest?.allowed_actions?.includes('cancel') && (
            <BusinessForm
              className="grid gap-5"
              noValidate
              onSubmit={async (event) => {
                event.preventDefault()
                const data = new FormData(event.currentTarget)
                const reason = String(data.get('reason') || '').trim()
                if (!reason) {
                  setCancelError('Indiquez le motif de l’annulation.')
                  return false
                }
                setCancelError('')
                const saved = await mutate(
                  ApiUrls.activityReversementCancellation(
                    detail.id,
                    currentRequest.id,
                  ),
                  {
                    expected_version: version,
                    reason,
                  },
                )
                if (saved) {
                  setReversementFile(null)
                  close()
                }
              }}
            >
              <FormErrorSummary show={Boolean(cancelError)} />
              <p className="text-sm font-medium">Annuler la demande</p>
              <label>
                Motif
                <textarea
                  name="reason"
                  required
                  maxLength={4000}
                  aria-invalid={Boolean(cancelError)}
                  aria-describedby={
                    cancelError ? 'reversement-cancel-error' : undefined
                  }
                />
                {cancelError && (
                  <span
                    id="reversement-cancel-error"
                    className="text-sm text-danger"
                  >
                    {cancelError}
                  </span>
                )}
              </label>
              <Button type="submit" disabled={pending || !navigator.onLine}>
                Annuler la demande
              </Button>
            </BusinessForm>
          )}
          {!currentRequest && canRequest && (
            <BusinessForm
              className="grid gap-5"
              noValidate
              onSubmit={async (event) => {
                event.preventDefault()
                const data = new FormData(event.currentTarget)
                const nextFileError = attachmentError(selectedFile)
                setFileError(nextFileError)
                if (nextFileError) return false
                const observation = String(data.get('observation') || '')
                const saved = selectedFile
                  ? await (() => {
                      const metadata = new TextEncoder().encode(
                        JSON.stringify({
                          name: selectedFile.name,
                          observation: observation || null,
                        }),
                      )
                      return mutate(
                        ApiUrls.activityReversementWithAttachment(detail.id),
                        undefined,
                        {
                          rawBody: new Blob([metadata, selectedFile], {
                            type: selectedFile.type,
                          }),
                          headers: {
                            'Content-Type': selectedFile.type,
                            'X-Request-Metadata-Length': String(
                              metadata.byteLength,
                            ),
                            'X-Expected-Version': String(version),
                            'X-Expected-Approved-Revision-Id':
                              detail.approved_revision_id,
                          },
                        },
                      )
                    })()
                  : await mutate(
                      ApiUrls.activityReversementRequests(detail.id),
                      {
                        expected_version: version,
                        expected_approved_revision_id:
                          detail.approved_revision_id,
                        observation,
                      },
                    )
                if (saved) {
                  setReversementFile(null)
                  close()
                }
              }}
            >
              <FormErrorSummary show={Boolean(fileError)} />
              <p className="text-sm text-muted-foreground">
                Le montant calculé à reverser est fixé par SIGRE et sera soumis
                à l’approbation du Superviseur puis du Validateur.
              </p>
              <label>
                Observation
                <textarea name="observation" maxLength="4000" />
              </label>
              {canUpload && (
                <FileSelection
                  label="Pièce justificative de la demande (facultative)"
                  chooseLabel={strings.chooseFile}
                  emptyLabel="Aucun fichier sélectionné"
                  accept="application/pdf,image/jpeg,image/png"
                  file={selectedFile}
                  error={fileError}
                  onChange={(event) =>
                    setReversementFile(event.target.files?.[0] || null)
                  }
                />
              )}
              <div data-ui="modal-actions">
                <Button type="button" variant="outline" onClick={close}>
                  Annuler
                </Button>
                <Button type="submit" disabled={pending || !navigator.onLine}>
                  Envoyer la demande
                </Button>
              </div>
            </BusinessForm>
          )}
          {currentRequest && currentRequest.state !== 'approved' && (
            <p className="border-l-4 border-l-warning bg-warning-soft p-3 text-sm">
              Demande de reversement : {currentRequest.state}. Le reversement
              sera enregistrable après l’approbation des deux reviewers.
            </p>
          )}
          <div className="grid gap-1">
            <h3 className="text-sm font-medium text-navy">{detail.name}</h3>
            <p className="text-sm text-muted-foreground">
              {strings.reversementDeclaration}
            </p>
          </div>
          {reversementUploadError && selectedFile && (
            <div
              role="alert"
              className="grid gap-3 border-l-4 border-l-danger p-3"
            >
              <p>
                {reversementUploadError === 'uncertain'
                  ? strings.reversementUploadUncertain
                  : reversementUploadError === 'forbidden'
                    ? strings.reversementUploadForbidden
                    : strings.reversementUploadFailed}
              </p>
              {reversementUploadError === 'retry' && (
                <Button
                  type="button"
                  variant="outline"
                  disabled={pending || !navigator.onLine}
                  onClick={async () => {
                    try {
                      await uploadReversementEvidence(selectedFile)
                      setReversementUploadError(null)
                      setReversementFile(null)
                      toast.success(strings.evidenceAdded)
                      close()
                    } catch (error) {
                      if (error.name === 'AbortError') return
                      setReversementUploadError(
                        error.kind === 'uncertain_upload'
                          ? 'uncertain'
                          : [403, 409].includes(error.status)
                            ? 'forbidden'
                            : 'retry',
                      )
                    }
                  }}
                >
                  {strings.retryEvidence}
                </Button>
              )}
            </div>
          )}
          <p className="text-sm text-muted-foreground">
            {strings.formatString(strings.reversementBasis, {
              authorized: formatXof(detail.approved_allocation),
              spent: formatXof(detail.spending_total),
            })}
          </p>
          <dl className="flex flex-wrap items-center justify-between gap-3 border-y border-border py-3 text-sm">
            <dt>{strings.amountToReverse}</dt>
            <dd className="m-0 font-semibold">
              {formatXof(current.reversement.required_amount)}
            </dd>
          </dl>
          {current.reversement.status === 'not_required' && (
            <p className="border-l-4 border-l-primary bg-background py-3 px-4">
              <CheckCircle2 size={16} aria-hidden="true" />{' '}
              {strings.noReversementRequired}
            </p>
          )}
          {current.reversement.current_declaration && (
            <section
              aria-label={strings.declaredReversement}
              className="grid gap-4"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <p className="font-semibold text-navy">
                  {strings.declaredReversement}
                </p>
                <StatusBadge variant="success">{strings.recorded}</StatusBadge>
              </div>
              <dl className="grid gap-x-6 gap-y-3 border-y border-border py-3 text-sm sm:grid-cols-2 [&_dd]:mt-1 [&_dd]:font-medium [&_dd]:text-navy [&_dt]:text-xs [&_dt]:text-muted-foreground">
                <div>
                  <dt>{strings.reversementEffectiveDate}</dt>
                  <dd>
                    {formatDate(
                      current.reversement.current_declaration.return_date,
                    )}
                  </dd>
                </div>
                <div className="min-w-0">
                  <dt>{strings.referenceOrComment}</dt>
                  <dd className="break-words">
                    {current.reversement.current_declaration.note ||
                      strings.noReference}
                  </dd>
                </div>
              </dl>
              <p className="border-t border-border pt-3 text-xs text-muted-foreground">
                {strings.recordedOn}{' '}
                <time
                  className="font-medium text-foreground"
                  dateTime={current.reversement.current_declaration.recorded_at}
                >
                  {formatDateTime(
                    current.reversement.current_declaration.recorded_at,
                  )}
                </time>
              </p>
            </section>
          )}
          {canDeclare && (
            <BusinessForm
              key={
                current.reversement.current_declaration?.revision || 'initial'
              }
              className="grid gap-5 [&_>_label]:w-full"
              noValidate
              onSubmit={async (event) => {
                event.preventDefault()
                const data = new FormData(event.currentTarget)
                const correcting = Boolean(
                  current.reversement.current_declaration,
                )
                const returnDate = String(data.get('return_date') || '')
                const reason = String(
                  data.get('reversement_reason') || '',
                ).trim()
                const nextErrors = {}
                const nextFileError = attachmentError(selectedFile)
                setFileError(nextFileError)
                if (nextFileError) nextErrors.attachment = nextFileError
                if (!returnDate)
                  nextErrors.return_date = strings.reversementDateRequiredError
                if (correcting && !reason)
                  nextErrors.reversement_reason =
                    strings.reversementCorrectionRequired
                if (!data.get('confirmation'))
                  nextErrors.confirmation =
                    'Confirmez le montant exact reversé au Partenaire.'
                setFieldErrors(nextErrors)
                setFormError('')
                if (Object.keys(nextErrors).length) return false
                let saved
                try {
                  saved = await mutate(
                    correcting
                      ? ApiUrls.activityReversementCorrections(
                          detail.id,
                          reversementRequestId,
                        )
                      : ApiUrls.activityReversement(
                          detail.id,
                          reversementRequestId,
                        ),
                    {
                      expected_version: version,
                      return_date: returnDate,
                      note: String(data.get('reversement_note') || ''),
                      ...(correcting ? { reason } : {}),
                    },
                    { preserveError: true },
                  )
                } catch (error) {
                  setFormError(error.message || strings.requestSaveRefused)
                  return false
                }
                if (!saved) {
                  return false
                }
                if (selectedFile) {
                  try {
                    await uploadReversementEvidence(selectedFile)
                    toast.success(strings.reversementWithEvidenceSaved)
                    setReversementFile(null)
                  } catch (error) {
                    if (error.name === 'AbortError') return
                    setReversementUploadError(
                      error.kind === 'uncertain_upload'
                        ? 'uncertain'
                        : [403, 409].includes(error.status)
                          ? 'forbidden'
                          : 'retry',
                    )
                    setFormError('La pièce jointe n’a pas pu être enregistrée.')
                    return false
                  }
                }
                close()
              }}
            >
              <FormErrorSummary show={Object.keys(fieldErrors).length > 0} />
              {formError && (
                <p role="alert" className="text-sm text-danger">
                  {formError}
                </p>
              )}
              <div className="grid gap-[6px] text-[0.8125rem] font-medium">
                <span>{strings.reversementDateRequired}</span>
                <DatePicker
                  label={strings.reversementEffectiveDate}
                  value={reversementDate}
                  aria-invalid={Boolean(fieldErrors.return_date)}
                  aria-describedby={
                    fieldErrors.return_date
                      ? 'reversement-date-error'
                      : undefined
                  }
                  onChange={setReversementDate}
                />
                {fieldErrors.return_date && (
                  <span
                    id="reversement-date-error"
                    className="text-sm text-danger"
                  >
                    {fieldErrors.return_date}
                  </span>
                )}
                <input
                  type="hidden"
                  name="return_date"
                  value={reversementDate}
                />
              </div>
              <label>
                {strings.reversementNote}
                <textarea
                  name="reversement_note"
                  maxLength="4000"
                  defaultValue={
                    current.reversement.current_declaration?.note || ''
                  }
                />
              </label>
              {current.reversement.current_declaration && (
                <label>
                  {strings.reversementCorrectionReason}
                  <textarea
                    name="reversement_reason"
                    required
                    maxLength="4000"
                    aria-invalid={Boolean(fieldErrors.reversement_reason)}
                    aria-describedby={
                      fieldErrors.reversement_reason
                        ? 'reversement-reason-error'
                        : undefined
                    }
                  />
                  {fieldErrors.reversement_reason && (
                    <span
                      id="reversement-reason-error"
                      className="text-sm text-danger"
                    >
                      {fieldErrors.reversement_reason}
                    </span>
                  )}
                </label>
              )}
              {canUpload && (
                <FileSelection
                  label={strings.reversementAttachment}
                  chooseLabel={strings.chooseFile}
                  emptyLabel={strings.noFileSelected}
                  file={selectedFile}
                  error={fileError}
                  accept="application/pdf,image/jpeg,image/png"
                  onChange={(event) => {
                    setReversementFile(event.target.files?.[0] || null)
                    setReversementUploadError(null)
                  }}
                />
              )}
              <label className="grid grid-cols-[auto_1fr] items-center gap-2 [&_input]:size-5">
                <input
                  type="checkbox"
                  name="confirmation"
                  required
                  aria-invalid={Boolean(fieldErrors.confirmation)}
                  aria-describedby={
                    fieldErrors.confirmation
                      ? 'reversement-confirmation-error'
                      : undefined
                  }
                />{' '}
                {strings.exactReversementConfirmation}
              </label>
              {fieldErrors.confirmation && (
                <span
                  id="reversement-confirmation-error"
                  className="text-sm text-danger"
                >
                  {fieldErrors.confirmation}
                </span>
              )}
              <div data-ui="modal-actions">
                <Button type="button" variant="outline" onClick={close}>
                  {strings.cancel}
                </Button>
                <Button type="submit" disabled={pending || !navigator.onLine}>
                  {current.reversement.current_declaration
                    ? strings.correctReversement
                    : strings.saveReversement}
                </Button>
              </div>
            </BusinessForm>
          )}
          {priorHistoryCount > 0 && (
            <details className="border-t border-border pt-4">
              <summary className="cursor-pointer font-medium text-navy">
                {strings.formatString(strings.reversementHistory, {
                  count: priorHistoryCount,
                })}
              </summary>
              <ol className="mt-4 ml-2 grid gap-4 border-l border-border pl-6 text-sm [&_li::marker]:text-primary">
                {priorDeclarations.map((entry) => (
                  <li key={entry.id} className="grid gap-1">
                    <strong>
                      {entry.correction_reason
                        ? strings.correctedReversement
                        : strings.initialReversement}
                    </strong>
                    <p className="font-medium">
                      {strings.formatString(strings.returnedOn, {
                        amount: formatXof(entry.returned_amount),
                        date: formatDate(entry.return_date),
                      })}
                    </p>
                    {entry.note && <p>{entry.note}</p>}
                    <p>Déclaré par {entry.actor_name}</p>
                    <p className="text-xs text-muted-foreground">
                      <time dateTime={entry.recorded_at}>
                        Enregistré le {formatDateTime(entry.recorded_at)}
                      </time>
                    </p>
                    {entry.correction_reason && (
                      <p>Motif : {entry.correction_reason}</p>
                    )}
                  </li>
                ))}
              </ol>
              <Pagination
                label={strings.reversementPagination}
                canPrevious={Boolean(reversementHistory.previous)}
                canNext={Boolean(reversementHistory.next)}
                onPrevious={() =>
                  onReversementPage(reversementHistory.previous)
                }
                onNext={() => onReversementPage(reversementHistory.next)}
              />
            </details>
          )}
        </>
      )}
    </AdministrativeStep>
  )
}
