import { useState } from 'react'
import { Modal } from '@/components/shared/BusinessModal'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { FormErrorSummary } from '@/components/shared/FormErrorSummary'
import { Select } from '@/components/ui/select'
import { Button } from '@/components/ui/button'
import { strings as t } from '@/locales/fr/Roles'

export function RoleCreateModal({
  onClose,
  onContinue,
  roles,
  initial,
  loading,
  error,
  onMore,
  hasMore,
}) {
  const [name, setName] = useState(initial?.name ?? '')
  const [mode, setMode] = useState(initial?.source_id ? 'copy' : 'scratch')
  const [source, setSource] = useState(initial?.source_id ?? '')
  const [errors, setErrors] = useState({})
  return (
    <Modal open onClose={onClose} label={t.create}>
      <BusinessForm
        noValidate
        onSubmit={() => {
          const next = {}
          if (!name.trim()) next.name = t.missingName
          const original = roles.find((item) => item.id === source)
          if (mode === 'copy' && !original) next.source = t.missingSource
          setErrors(next)
          if (Object.keys(next).length) return false
          onContinue({
            name: name.trim(),
            creationUncertain: Boolean(initial?.creationUncertain),
            ...(mode === 'copy'
              ? { source_id: original.id, source_version: original.version }
              : {}),
            profile:
              original && mode === 'copy' ? original.profile : 'AGENT_SAISIE',
            permissions:
              initial &&
              initial.source_id === (mode === 'copy' ? source : undefined)
                ? initial.permissions
                : mode === 'copy'
                  ? original.permissions
                  : [],
          })
        }}
      >
        <FormErrorSummary show={Object.keys(errors).length > 0} />
        <label>
          {t.name} *
          <input
            value={name}
            maxLength={200}
            onChange={(event) => setName(event.target.value)}
            aria-invalid={Boolean(errors.name)}
            aria-describedby={errors.name ? 'role-name-error' : undefined}
          />
          {errors.name && (
            <span
              id="role-name-error"
              className="block text-sm text-destructive"
            >
              {errors.name}
            </span>
          )}
        </label>
        <fieldset className="grid gap-4">
          <legend className="mb-4 font-medium">{t.initial}</legend>
          <label className="flex items-center gap-3 text-sm font-normal">
            <input
              className="accent-primary"
              type="radio"
              name="role-mode"
              checked={mode === 'copy'}
              onChange={() => setMode('copy')}
            />
            {t.copy}
          </label>
          <label className="flex items-center gap-3 text-sm font-normal">
            <input
              className="accent-primary"
              type="radio"
              name="role-mode"
              checked={mode === 'scratch'}
              onChange={() => setMode('scratch')}
            />
            {t.scratch}
          </label>
        </fieldset>
        {mode === 'copy' && (
          <div>
            <label>
              {t.source}
              <Select
                value={source}
                onChange={(event) => setSource(event.target.value)}
                aria-invalid={Boolean(errors.source)}
                aria-describedby={
                  errors.source ? 'role-source-error' : undefined
                }
              >
                <option value="">{t.choose}</option>
                {roles
                  .filter((role) => role.allowed_actions.includes('copy'))
                  .map((role) => (
                    <option key={role.id} value={role.id}>
                      {role.name}
                    </option>
                  ))}
              </Select>
            </label>
            {errors.source && (
              <p id="role-source-error" className="text-sm text-destructive">
                {errors.source}
              </p>
            )}
            {error && (
              <p role="alert" className="text-sm text-destructive">
                {t.unavailable}
              </p>
            )}
            {hasMore && (
              <Button
                type="button"
                variant="outline"
                disabled={loading}
                onClick={onMore}
              >
                Afficher plus de rôles
              </Button>
            )}
          </div>
        )}
        <footer data-ui="modal-actions">
          <Button type="button" variant="outline" onClick={onClose}>
            {t.cancel}
          </Button>
          <Button disabled={mode === 'copy' && (loading || Boolean(error))}>
            {t.continue}
          </Button>
        </footer>
      </BusinessForm>
    </Modal>
  )
}
