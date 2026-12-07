import { BusinessForm } from '@/components/shared/BusinessForm'
import { Modal } from '@/components/shared/BusinessModal'
import { DatePicker } from '@/components/shared/DatePicker'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { Button } from '@/components/ui/button'
import { FormErrorSummary } from '@/components/shared/FormErrorSummary'
import { ApiUrls } from '@/data/ApiUrls'
import { formatDate, formatDateTime, formatXof } from '@/helpers/format'
import { strings } from '@/locales/fr/ExecutionView'
import { Link } from '@tanstack/react-router'
import { useRef, useState } from 'react'

export function AdministrativeStep({
  id,
  title,
  modalLabel,
  description,
  completed = false,
  actionLabel = 'Consulter',
  actionTo,
  secondaryActionLabel,
  onSecondaryAction,
  error,
  clearError,
  children,
}) {
  const [isOpen, setIsOpen] = useState(false)
  const opener = useRef(null)
  const close = () => {
    clearError?.()
    setIsOpen(false)
  }
  const open = () => {
    clearError?.()
    setIsOpen(true)
  }
  return (
    <section
      id={id}
      data-administrative-state={completed ? 'complete' : 'pending'}
      className="border-t border-border first:border-t-0"
    >
      <div className="flex min-h-20 flex-wrap items-center gap-4 px-5 py-4 max-[480px]:items-stretch">
        <span className="min-w-0 flex-1">
          <strong className="block text-sm text-navy">{title}</strong>
          {description && (
            <span className="mt-1 block text-xs text-muted-foreground">
              {description}
            </span>
          )}
        </span>
        <span className="flex flex-wrap gap-3 max-[480px]:w-full">
          {actionLabel &&
            (actionTo ? (
              <Button asChild variant="link" size="sm">
                <Link
                  to={actionTo.to}
                  params={actionTo.params}
                  search={actionTo.search}
                >
                  {actionLabel}
                </Link>
              </Button>
            ) : (
              <Button
                ref={opener}
                type="button"
                variant="outline"
                size="sm"
                onClick={open}
              >
                {actionLabel}
              </Button>
            ))}
          {secondaryActionLabel && (
            <Button type="button" size="sm" onClick={onSecondaryAction}>
              {secondaryActionLabel}
            </Button>
          )}
        </span>
      </div>
      <Modal
        open={isOpen && !actionTo}
        onClose={close}
        label={modalLabel || title}
        opener={opener}
        variant="dialog"
        className="w-[min(560px,calc(100%-32px))]"
      >
        <div className="grid gap-5 p-6 [&>[data-ui='planning-card']]:rounded-none [&>[data-ui='planning-card']]:border-0 [&>[data-ui='planning-card']]:bg-transparent [&>[data-ui='planning-card']]:p-0 [&>[data-ui='planning-card']]:shadow-none">
          {error && (
            <p role="alert" className="border-l-4 border-l-danger bg-white p-3">
              {error}
            </p>
          )}
          {typeof children === 'function' ? children(close) : children}
        </div>
      </Modal>
    </section>
  )
}

export function ExternalTransferStep({
  activityName,
  current,
  pending,
  mutate,
  error,
  clearError,
}) {
  const version = current.activity_version
  const [transferDate, setTransferDate] = useState(
    current.current_confirmation?.transfer_date || '',
  )
  const [formError, setFormError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  return (
    <AdministrativeStep
      key={`confirmation:${Boolean(current.current_confirmation)}`}
      title={strings.externalTransfer}
      modalLabel={
        current.current_confirmation
          ? strings.editVirement
          : strings.confirmVirement
      }
      description={
        current.current_confirmation
          ? `${formatXof(current.current_confirmation.amount)} · ${formatDate(current.current_confirmation.transfer_date)}`
          : strings.notRecorded
      }
      completed={Boolean(current.current_confirmation)}
      error={error}
      clearError={clearError}
      actionLabel={
        current.current_confirmation
          ? current.allowed_actions.includes('correct_confirmation')
            ? strings.editVirementAction
            : strings.consultVirement
          : current.allowed_actions.includes('declare_confirmation')
            ? strings.recordVirement
            : null
      }
    >
      {(close) => (
        <>
          {!current.current_confirmation && (
            <div className="grid gap-1">
              <h3 className="text-sm font-medium text-navy">{activityName}</h3>
              <p className="text-sm text-muted-foreground">
                {strings.externalVirementDeclaration}
              </p>
            </div>
          )}
          {current.current_confirmation && (
            <section
              aria-label={strings.recordedVirement}
              className="grid gap-4"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <h3 className="font-semibold text-navy">{activityName}</h3>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {strings.declaredExternalVirement}
                  </p>
                </div>
                <StatusBadge className="bg-success-badge text-success">
                  {strings.recorded}
                </StatusBadge>
              </div>
              <div className="rounded-card border border-border bg-background p-4">
                <p className="text-xs text-muted-foreground">
                  {strings.transferredAmount}
                </p>
                <p className="mt-1 text-xl font-semibold text-navy">
                  {formatXof(current.current_confirmation.amount)}
                </p>
              </div>
              <dl className="grid gap-3 sm:grid-cols-2 [&_dd]:mt-1 [&_dd]:font-medium [&_dd]:text-navy [&_dt]:text-xs [&_dt]:text-muted-foreground">
                <div className="rounded-card border border-border p-4">
                  <dt>{strings.effectiveDate}</dt>
                  <dd>
                    {formatDate(current.current_confirmation.transfer_date)}
                  </dd>
                </div>
                <div className="min-w-0 rounded-card border border-border p-4">
                  <dt>{strings.referenceOrComment}</dt>
                  <dd className="break-words">
                    {current.current_confirmation.note || strings.noReference}
                  </dd>
                </div>
              </dl>
              <p className="border-t border-border pt-3 text-xs text-muted-foreground">
                {strings.recordedOn}{' '}
                <time
                  className="font-medium text-foreground"
                  dateTime={current.current_confirmation.recorded_at}
                >
                  {formatDateTime(current.current_confirmation.recorded_at)}
                </time>
              </p>
            </section>
          )}
          {(current.allowed_actions.includes('declare_confirmation') ||
            current.allowed_actions.includes('correct_confirmation')) && (
            <BusinessForm
              key={current.current_confirmation?.revision || 'initial'}
              className="grid gap-5 [&_>_label]:w-full"
              noValidate
              onSubmit={async (event) => {
                event.preventDefault()
                const data = new FormData(event.currentTarget)
                const correcting = Boolean(current.current_confirmation)
                const transfer_date = String(data.get('transfer_date') || '')
                const reason = String(data.get('reason') || '').trim()
                const nextErrors = {}
                if (!transfer_date)
                  nextErrors.transfer_date = strings.virementDateRequiredError
                if (correcting && !reason)
                  nextErrors.reason = strings.virementCorrectionRequired
                if (!data.get('confirmation'))
                  nextErrors.confirmation = strings.virementConfirmationRequired
                setFieldErrors(nextErrors)
                setFormError('')
                if (Object.keys(nextErrors).length) return false
                try {
                  const saved = await mutate(
                    correcting
                      ? ApiUrls.activityVirementConfirmationCorrections(
                          current.activity_id,
                          current.id,
                        )
                      : ApiUrls.activityVirementConfirmation(
                          current.activity_id,
                          current.id,
                        ),
                    {
                      expected_version: version,
                      transfer_date,
                      note: String(data.get('note') || ''),
                      ...(correcting ? { reason } : {}),
                    },
                    { preserveError: true },
                  )
                  if (saved !== false) close()
                  return saved
                } catch (error) {
                  setFormError(error.message || strings.requestSaveRefused)
                  return false
                }
              }}
            >
              <FormErrorSummary show={Object.keys(fieldErrors).length > 0} />
              {formError && (
                <p role="alert" className="text-sm text-danger">
                  {formError}
                </p>
              )}
              <label>
                {strings.actuallyTransferredAmount}
                <input
                  value={formatXof(current.amount).replace(' F CFA', '')}
                  readOnly
                  aria-readonly="true"
                />
              </label>
              <label>
                {strings.virementEffectiveDateRequired}
                <DatePicker
                  label={strings.virementEffectiveDate}
                  value={transferDate}
                  aria-invalid={Boolean(fieldErrors.transfer_date)}
                  aria-describedby={
                    fieldErrors.transfer_date
                      ? 'virement-date-error'
                      : undefined
                  }
                  onChange={setTransferDate}
                />
                {fieldErrors.transfer_date && (
                  <span
                    id="virement-date-error"
                    className="text-sm text-danger"
                  >
                    {fieldErrors.transfer_date}
                  </span>
                )}
                <input
                  type="hidden"
                  name="transfer_date"
                  value={transferDate}
                />
              </label>
              <label>
                Référence ou commentaire
                <textarea
                  name="note"
                  maxLength="4000"
                  defaultValue={current.current_confirmation?.note || ''}
                />
              </label>
              {current.current_confirmation && (
                <label>
                  Motif de la correction *
                  <textarea
                    name="reason"
                    required
                    maxLength="4000"
                    aria-invalid={Boolean(fieldErrors.reason)}
                    aria-describedby={
                      fieldErrors.reason ? 'virement-reason-error' : undefined
                    }
                  />
                  {fieldErrors.reason && (
                    <span
                      id="virement-reason-error"
                      className="text-sm text-danger"
                    >
                      {fieldErrors.reason}
                    </span>
                  )}
                </label>
              )}
              <label className="grid grid-cols-[auto_1fr] items-center gap-2 [&_input]:size-5">
                <input
                  type="checkbox"
                  name="confirmation"
                  required
                  aria-invalid={Boolean(fieldErrors.confirmation)}
                  aria-describedby={
                    fieldErrors.confirmation
                      ? 'virement-confirmation-error'
                      : undefined
                  }
                />{' '}
                Je confirme que ce montant a été viré. *
              </label>
              {fieldErrors.confirmation && (
                <span
                  id="virement-confirmation-error"
                  className="text-sm text-danger"
                >
                  {fieldErrors.confirmation}
                </span>
              )}
              <div data-ui="modal-actions">
                <Button type="button" variant="outline" onClick={close}>
                  Annuler
                </Button>
                <Button type="submit" disabled={pending || !navigator.onLine}>
                  {current.current_confirmation
                    ? 'Corriger la déclaration'
                    : 'Confirmer la déclaration'}
                </Button>
              </div>
            </BusinessForm>
          )}
        </>
      )}
    </AdministrativeStep>
  )
}
