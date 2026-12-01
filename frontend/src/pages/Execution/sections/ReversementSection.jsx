import { BusinessForm } from '@/components/shared/BusinessForm'
import { DatePicker } from '@/components/shared/DatePicker'
import { FileSelection } from '@/components/shared/FileSelection'
import { Pagination } from '@/components/shared/Pagination'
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
          <h3 id="reversement-title">{strings.partnerReversement}</h3>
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
          <p>
            {strings.formatString(strings.reversementBasis, {
              authorized: formatXof(detail.approved_allocation),
              spent: formatXof(detail.spending_total),
            })}
          </p>
          <dl className="grid-cols-[repeat(auto-fit,_minmax(180px,_1fr))] [&_dd]:mt-1 [&_dd]:mr-0 [&_dd]:mb-0 [&_dd]:ml-0 [&_dd]:text-lg [&_dd]:font-semibold [&_dd]:text-navy">
            <div>
              <dt>{strings.amountToReverse}</dt>
              <dd>{formatXof(current.reversement.required_amount)}</dd>
            </div>
            <div>
              <dt>{strings.declaredReversement}</dt>
              <dd>{formatXof(current.reversement.declared_amount)}</dd>
            </div>
          </dl>
          {current.reversement.status === 'not_required' && (
            <p className="border-l-4 border-l-primary bg-background py-3 px-4">
              <CheckCircle2 size={16} aria-hidden="true" />{' '}
              {strings.noReversementRequired}
            </p>
          )}
          {current.reversement.current_declaration && (
            <dl className="grid-cols-[repeat(auto-fit,_minmax(180px,_1fr))] [&_dd]:mt-1 [&_dd]:mr-0 [&_dd]:mb-0 [&_dd]:ml-0 [&_dd]:text-lg [&_dd]:font-semibold [&_dd]:text-navy">
              <div>
                <dt>{strings.reversementEffectiveDate}</dt>
                <dd>
                  {formatDate(
                    current.reversement.current_declaration.return_date,
                  )}
                </dd>
              </div>
              <div>
                <dt>{strings.referenceOrComment}</dt>
                <dd>{current.reversement.current_declaration.note || '—'}</dd>
              </div>
              <div>
                <dt>{strings.recordedOn}</dt>
                <dd>
                  <time
                    dateTime={
                      current.reversement.current_declaration.recorded_at
                    }
                  >
                    {formatDateTime(
                      current.reversement.current_declaration.recorded_at,
                    )}
                  </time>
                </dd>
              </div>
            </dl>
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
              <p className="border-l-4 border-l-primary bg-background py-3 px-4">
                {strings.exactReversement} :{' '}
                <strong>
                  {formatXof(current.reversement.required_amount)}
                </strong>
              </p>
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
            <details>
              <summary>
                {strings.formatString(strings.reversementHistory, {
                  count: reversementHistory.count,
                })}
              </summary>
              <ol className="border-l border-l-border grid gap-4 ml-2 pl-6 [&_li::marker]:text-primary [&_button]:text-primary [&_button]:font-semibold [&_button]:text-left [&_button]:underline">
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
