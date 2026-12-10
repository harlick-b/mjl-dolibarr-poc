import { useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { Modal } from '@/components/shared/BusinessModal'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { Button } from '@/components/ui/button'
import { strings } from '@/locales/fr/PlanningView'
import { toast } from 'sonner'

export function CategoryCreator({
  onCreate,
  onCreated,
  disabled,
  open: controlledOpen,
  onOpenChange,
  hideTrigger = false,
  openerRef,
}) {
  const [internalOpen, setInternalOpen] = useState(false)
  const [error, setError] = useState('')
  const [fieldError, setFieldError] = useState('')
  const internalOpener = useRef(null)
  const opener = openerRef || internalOpener
  const generation = useRef(0)
  const open = controlledOpen ?? internalOpen
  const setOpen = (nextOpen) => {
    if (controlledOpen === undefined) setInternalOpen(nextOpen)
    onOpenChange?.(nextOpen)
  }
  const close = () => {
    generation.current += 1
    setOpen(false)
  }
  return (
    <>
      {!hideTrigger && (
        <Button
          ref={opener}
          type="button"
          variant="outline"
          size="sm"
          className="justify-self-start self-end"
          disabled={disabled}
          onClick={() => {
            setError('')
            setFieldError('')
            setOpen(true)
          }}
        >
          {strings.createCategory}
        </Button>
      )}
      {open &&
        createPortal(
          <Modal
            open
            onClose={close}
            label={strings.createCategory}
            opener={opener}
          >
            <BusinessForm
              noValidate
              onSubmit={async (event) => {
                event.stopPropagation()
                const current = generation.current
                const data = new FormData(event.currentTarget)
                setError('')
                setFieldError('')
                if (!String(data.get('label') || '').trim()) {
                  setFieldError('Renseignez le nom de la catégorie.')
                  return false
                }
                try {
                  const type = await onCreate({
                    label: data.get('label'),
                    description: data.get('description') || null,
                  })
                  if (current !== generation.current) return
                  onCreated(type)
                  toast.success(strings.categoryCreated)
                  close()
                  opener.current?.focus()
                } catch (problem) {
                  if (
                    current === generation.current &&
                    problem.name !== 'AbortError'
                  )
                    setError(problem.message || strings.unavailablePlanning)
                  throw problem
                }
              }}
            >
              <label>
                {strings.name} *
                <input name="label" maxLength={200} autoFocus />
                {fieldError && (
                  <span className="text-sm text-destructive">{fieldError}</span>
                )}
              </label>
              <label>
                {strings.description}
                <textarea name="description" maxLength={4000} rows={3} />
              </label>
              {error && (
                <p role="alert" className="text-danger">
                  {error}
                </p>
              )}
              <div data-ui="modal-actions">
                <Button type="button" variant="outline" onClick={close}>
                  {strings.cancel}
                </Button>
                <Button type="submit">{strings.save}</Button>
              </div>
            </BusinessForm>
          </Modal>,
          document.body,
        )}
    </>
  )
}
