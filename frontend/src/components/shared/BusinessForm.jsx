import { useState } from 'react'
import { FormSubmitContext } from '@/components/ui/form-submit-context'
import {
  clearMissingRequiredField,
  markMissingRequiredField,
} from '@/components/ui/required-field-feedback'

// A form owns its unsaved input until its own command succeeds or it is closed.
export function BusinessForm({
  onSubmit,
  onChangeCapture,
  onReset,
  formRef,
  dirty,
  children,
  ...props
}) {
  const [edited, setEdited] = useState(false)
  const [saving, setSaving] = useState(false)
  const [submitter, setSubmitter] = useState(null)
  const [validationAttempted, setValidationAttempted] = useState(false)
  return (
    <form
      ref={formRef}
      {...props}
      data-update-blocked={Boolean(saving || (dirty ?? edited))}
      data-validation-attempted={validationAttempted}
      onInvalidCapture={(event) => {
        setValidationAttempted(true)
        markMissingRequiredField(event)
      }}
      onChangeCapture={(event) => {
        setEdited(true)
        if (!props.noValidate) clearMissingRequiredField(event)
        onChangeCapture?.(event)
      }}
      onClickCapture={(event) => {
        if (event.target.closest('[data-edits-form]')) setEdited(true)
      }}
      onReset={(event) => {
        setEdited(false)
        setValidationAttempted(false)
        onReset?.(event)
      }}
      onSubmit={async (event) => {
        event.preventDefault()
        setSaving(true)
        setSubmitter(
          event.nativeEvent.submitter?.dataset.businessSubmitId || null,
        )
        try {
          const result = await onSubmit(event)
          if (result !== false) {
            setEdited(false)
            setValidationAttempted(false)
          }
        } catch {
          // The command's existing error handler owns feedback; retain the draft.
        } finally {
          setSaving(false)
          setSubmitter(null)
        }
      }}
    >
      <FormSubmitContext.Provider value={saving ? submitter : null}>
        {validationAttempted && (
          <p className="sr-only" role="alert">
            Vérifiez les champs obligatoires signalés.
          </p>
        )}
        <fieldset className="contents" disabled={saving}>
          {children}
        </fieldset>
      </FormSubmitContext.Provider>
    </form>
  )
}
