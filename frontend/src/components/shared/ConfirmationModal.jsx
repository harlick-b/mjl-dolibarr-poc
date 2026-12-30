import { Modal } from './BusinessModal'
import { Button } from '@/components/ui/button'
import { LoaderCircle } from 'lucide-react'

export function ConfirmationModal({
  open,
  onClose,
  onConfirm,
  title,
  children,
  pending = false,
  error,
  confirmLabel = 'Confirmer',
  cancelLabel = 'Annuler',
  opener,
}) {
  return (
    <Modal
      open={open}
      onClose={onClose}
      label={title}
      closeDisabled={pending}
      opener={opener}
    >
      <form
        onSubmit={(event) => {
          event.preventDefault()
          if (!pending) onConfirm()
        }}
      >
        <div className="grid gap-4 text-sm">
          {children}
          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}
        </div>
        <footer data-ui="modal-actions">
          <Button
            type="button"
            variant="outline"
            className="font-normal"
            disabled={pending}
            onClick={onClose}
          >
            {cancelLabel}
          </Button>
          <Button
            className="font-normal"
            disabled={pending}
            aria-busy={pending}
          >
            {pending && (
              <LoaderCircle
                className="size-4 animate-spin"
                aria-hidden="true"
              />
            )}
            {confirmLabel}
          </Button>
        </footer>
      </form>
    </Modal>
  )
}
