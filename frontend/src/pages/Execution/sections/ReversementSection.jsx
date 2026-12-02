import { BusinessForm } from '@/components/shared/BusinessForm'
import { DatePicker } from '@/components/shared/DatePicker'
import { FileSelection } from '@/components/shared/FileSelection'
import { Pagination } from '@/components/shared/Pagination'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { Button } from '@/components/ui/button'
import { ApiUrls } from '@/data/ApiUrls'
import { formatDate, formatDateTime, formatXof } from '@/helpers/format'
import { strings } from '@/locales/fr/ExecutionView'
import { CheckCircle2 } from 'lucide-react'
import { useState } from 'react'
import { toast } from 'sonner'
import { AdministrativeStep } from './settlement'

export function ReversementStep({
  detail,
  current,
  history: reversementHistory,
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
}) {
  const reversementRequestId =
    current.reversement.current_declaration?.request_id || current.id
  const [reversementDate, setReversementDate] = useState(
    current.reversement.current_declaration?.return_date || '',
  )
  const version = current.activity_version
  return (
    <AdministrativeStep
      title={strings.unusedFundsReturn}
      modalLabel={
        current.reversement.current_declaration
          ? current.reversement.allowed_actions.includes('correct')
            ? strings.editReversement
            : strings.consultReversement
          : strings.confirmReversement
      }
      description={`${formatXof(current.reversement.required_amount)} · ${current.reversement.status === 'not_required' ? strings.noReturnRequired : strings.returnRequired}`}
      completed={
        Boolean(current.reversement.current_declaration) ||
        current.reversement.status === 'not_required'
      }
      error={error}
      clearError={clearError}
      actionLabel={
        current.reversement.current_declaration
          ? current.reversement.allowed_actions.includes('correct')
            ? 'Modifier le reversement'
            : 'Consulter le reversement'
          : current.reversement.allowed_actions.includes('declare')
            ? 'Enregistrer le reversement'
            : null
      }
    >
      {(close) => (
        <>
          <div className="grid gap-1">
            <h3 className="text-sm font-medium text-navy">{detail.name}</h3>
            <p className="text-sm text-muted-foreground">
              {strings.reversementDeclaration}
            </p>
          </div>
          {reversementUploadError && reversementFile && (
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
                      await uploadReversementEvidence(reversementFile)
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
          <dl className="flex flex-wrap items-center justify-between gap-3 rounded-card border border-warning/30 bg-warning-soft px-4 py-3 text-sm">
            <dt className="text-warning">{strings.amountToReverse}</dt>
            <dd className="m-0 font-semibold text-warning">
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
              <dl className="grid gap-3 text-sm sm:grid-cols-2 [&_dd]:mt-1 [&_dd]:font-medium [&_dd]:text-navy [&_dt]:text-xs [&_dt]:text-muted-foreground">
                <div className="rounded-card border border-border p-4">
                  <dt>{strings.reversementEffectiveDate}</dt>
                  <dd>
                    {formatDate(
                      current.reversement.current_declaration.return_date,
                    )}
                  </dd>
                </div>
                <div className="min-w-0 rounded-card border border-border p-4">
                  <dt>{strings.referenceOrComment}</dt>
                  <dd className="break-words">
                    {current.reversement.current_declaration.note || '—'}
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
          {(current.reversement.allowed_actions.includes('declare') ||
            current.reversement.allowed_actions.includes('correct')) && (
            <BusinessForm
              key={
                current.reversement.current_declaration?.revision || 'initial'
              }
              className="grid gap-5 [&_>_label]:w-full"
              onSubmit={async (event) => {
                event.preventDefault()
                const data = new FormData(event.currentTarget)
                const correcting = Boolean(
                  current.reversement.current_declaration,
                )
                const saved = await mutate(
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
                    return_date: String(data.get('return_date') || ''),
                    note: String(data.get('reversement_note') || ''),
                    ...(correcting
                      ? {
                          reason: String(data.get('reversement_reason') || ''),
                        }
                      : {}),
                  },
                )
                if (!saved) {
                  return
                }
                if (reversementFile) {
                  try {
                    await uploadReversementEvidence(reversementFile)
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
                    return
                  }
                }
                close()
              }}
            >
              <div className="grid gap-[6px] text-[0.8125rem] font-medium">
                <span>{strings.reversementDateRequired}</span>
                <DatePicker
                  label={strings.reversementEffectiveDate}
                  value={reversementDate}
                  onChange={setReversementDate}
                />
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
                  />
                </label>
              )}
              <FileSelection
                label={strings.reversementAttachment}
                chooseLabel={strings.chooseFile}
                emptyLabel={strings.noFileSelected}
                file={reversementFile}
                accept="application/pdf,image/jpeg,image/png"
                onChange={(event) => {
                  setReversementFile(event.target.files?.[0] || null)
                  setReversementUploadError(null)
                }}
              />
              <label className="grid grid-cols-[auto_1fr] items-center gap-2 [&_input]:size-5">
                <input type="checkbox" required />{' '}
                {strings.exactReversementConfirmation}
              </label>
              <div data-ui="modal-actions">
                <Button type="button" variant="outline" onClick={close}>
                  {strings.cancel}
                </Button>
                <Button
                  type="submit"
                  disabled={!reversementDate || pending || !navigator.onLine}
                >
                  {current.reversement.current_declaration
                    ? strings.correctReversement
                    : strings.saveReversement}
                </Button>
              </div>
            </BusinessForm>
          )}
          {reversementHistory?.data?.length > 0 && (
            <details className="rounded-card border border-border px-4 py-3">
              <summary className="cursor-pointer font-medium text-navy">
                {strings.formatString(strings.reversementHistory, {
                  count: reversementHistory.count,
                })}
              </summary>
              <ol className="mt-4 ml-2 grid gap-4 border-l border-l-border pl-6 text-sm [&_li::marker]:text-primary">
                {reversementHistory.data.map((entry) => (
                  <li key={entry.id}>
                    <strong>
                      {entry.correction_reason
                        ? strings.correctedReversement
                        : strings.initialReversement}
                    </strong>
                    <p>
                      {formatXof(entry.returned_amount)} · Date effective :{' '}
                      {formatDate(entry.return_date)}
                    </p>
                    {entry.note && <p>{entry.note}</p>}
                    <p>Déclaré par {entry.actor_name}</p>
                    <p>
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
