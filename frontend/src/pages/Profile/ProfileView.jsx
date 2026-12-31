import { useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { Helmet } from 'react-helmet-async'
import { appTitle } from '@/data/Branding'
import { LoaderCircle } from 'lucide-react'
import { toast } from 'sonner'
import { useAccess } from '@/context/AccessProvider'
import { roleLabels } from '@/helpers/userRoles'
import { ApiUrls } from '@/data/ApiUrls'
import { useProfile } from '@/hooks/useProfile'
import { Panel } from '@/components/shared/layout'
import { Button } from '@/components/ui/button'
import { LoadingPlaceholder } from '@/components/shared/PageLoading'
import { RetryableError } from '@/components/shared/RetryableError'
import { strings } from '@/locales/fr/ProfileView'
import { FormErrorSummary } from '@/components/shared/FormErrorSummary'

export function ProfileView() {
  const access = useAccess()
  const profile = useProfile({
    userId: access.user.id,
    csrf: access.session.csrf,
    invalidMessage: strings.unavailable,
  })
  const query = profile.query
  return (
    <section className="mx-auto w-full max-w-180 grid gap-6">
      <Helmet>
        <title>{appTitle(strings.title)}</title>
      </Helmet>
      <h1 className="text-2xl font-semibold text-navy">{strings.title}</h1>
      {query.isPending ? (
        <LoadingPlaceholder label={strings.title} variant="form" />
      ) : query.isError && !query.data ? (
        <RetryableError onRetry={() => query.refetch()}>
          {strings.unavailable}
        </RetryableError>
      ) : (
        <>
          {query.isError && (
            <RetryableError onRetry={() => query.refetch()}>
              {strings.unavailable}
            </RetryableError>
          )}
          <ProfileForm
            key={access.user.id}
            profile={query.data}
            onReload={() => query.refetch({ throwOnError: true })}
            onUpdate={profile.update}
            isUpdating={profile.isUpdating}
          />
        </>
      )}
    </section>
  )
}

function ProfileForm({ profile, onReload, onUpdate, isUpdating }) {
  const access = useAccess()
  const client = useQueryClient()
  const [draft, setDraft] = useState(null)
  const [error, setError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [conflict, setConflict] = useState(false)
  const alive = useRef(true)
  const controller = useRef(null)
  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
      controller.current?.abort()
    }
  }, [])
  const legacyWords = (profile.full_name || '').trim().split(/\s+/)
  const initialNames = {
    first_name: profile.first_name ?? legacyWords[0] ?? '',
    last_name: profile.last_name ?? legacyWords.slice(1).join(' '),
  }
  const names = draft ?? initialNames
  const managed = access.user.identity_source === 'keycloak'
  const changed =
    names.first_name.trim() !== initialNames.first_name ||
    names.last_name.trim() !== initialNames.last_name
  useEffect(() => {
    document.documentElement.dataset.authBusy = String(changed || isUpdating)
    return () => {
      delete document.documentElement.dataset.authBusy
    }
  }, [changed, isUpdating])
  const words = (profile.full_name || profile.email).trim().split(/\s+/)
  const initials = [words[0], ...(words.length > 1 ? [words.at(-1)] : [])]
    .map((word) => Array.from(word)[0])
    .join('')
    .toLocaleUpperCase('fr')
  async function save(event) {
    event.preventDefault()
    if (isUpdating || managed) return
    setError('')
    const nextErrors = {}
    if (!names.first_name.trim())
      nextErrors.first_name = 'Renseignez les prénoms.'
    if (!names.last_name.trim()) nextErrors.last_name = 'Renseignez le nom.'
    setFieldErrors(nextErrors)
    if (Object.keys(nextErrors).length) return
    setConflict(false)
    controller.current = new AbortController()
    try {
      const result = await onUpdate({
        body: {
          first_name: names.first_name,
          last_name: names.last_name,
          expected: draft?.expected ?? {
            full_name: profile.full_name,
            first_name: profile.first_name,
            last_name: profile.last_name,
          },
        },
        signal: controller.current.signal,
      })
      if (!alive.current) return
      access.updateDisplayName(access.user.id, result.full_name)
      client.setQueryData([ApiUrls.profile, access.user.id], result)
      await client.invalidateQueries({ queryKey: ['access'] })
      await client.invalidateQueries({ queryKey: ['audit-history'] })
      if (!alive.current) return
      setDraft(null)
      toast.success(strings.saved)
    } catch (failure) {
      if (!alive.current || failure.name === 'AbortError') return
      setError(failure.status === 409 ? strings.conflict : strings.failed)
      setConflict(failure.status === 409)
    }
  }
  return (
    <>
      <div className="flex items-center gap-3 min-w-0">
        <span
          className="flex size-8 shrink-0 items-center justify-center rounded-full bg-selected text-xs font-semibold text-primary"
          aria-hidden="true"
        >
          {initials}
        </span>
        <div className="min-w-0">
          <p className="font-semibold break-words">
            {profile.full_name || profile.email}
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            {access.user.role_name ||
              roleLabels[profile.role] ||
              'Rôle personnalisé'}
          </p>
        </div>
      </div>
      <Panel className="p-0 gap-0">
        <h2 className="border-b border-border p-5">{strings.personal}</h2>
        <form noValidate className="grid gap-6 p-5" onSubmit={save}>
          <FormErrorSummary show={Object.keys(fieldErrors).length > 0} />
          <div className="grid gap-6 sm:grid-cols-2">
            {[
              ['first_name', strings.firstName, 'given-name'],
              ['last_name', strings.lastName, 'family-name'],
            ].map(([field, label, complete]) => (
              <label key={field}>
                {label} *
                <input
                  name={field}
                  autoComplete={complete}
                  maxLength={100}
                  aria-invalid={Boolean(fieldErrors[field])}
                  aria-describedby={
                    fieldErrors[field] ? `profile-${field}-error` : undefined
                  }
                  required
                  disabled={isUpdating}
                  readOnly={managed}
                  value={names[field]}
                  onChange={(event) =>
                    setDraft({
                      ...names,
                      [field]: event.target.value,
                      expected: draft?.expected ?? {
                        full_name: profile.full_name,
                        first_name: profile.first_name,
                        last_name: profile.last_name,
                      },
                    })
                  }
                />
                {fieldErrors[field] && (
                  <span
                    id={`profile-${field}-error`}
                    className="text-sm text-destructive"
                  >
                    {fieldErrors[field]}
                  </span>
                )}
              </label>
            ))}
          </div>
          <label>
            {strings.email}
            <input
              value={profile.email}
              readOnly
              className="bg-background! text-muted-foreground"
            />
          </label>
          <label>
            {strings.role}
            <input
              value={
                access.user.role_name ||
                roleLabels[profile.role] ||
                'Rôle personnalisé'
              }
              readOnly
              className="bg-background! text-muted-foreground"
            />
          </label>
          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}
          {conflict && (
            <Button
              type="button"
              variant="outline"
              onClick={async () => {
                try {
                  await onReload()
                  if (!alive.current) return
                  setDraft(null)
                  setConflict(false)
                  setError('')
                } catch {
                  if (alive.current) setError(strings.unavailable)
                }
              }}
            >
              {strings.reload}
            </Button>
          )}
          {!managed && (
            <Button
              variant="outline"
              className="justify-self-end"
              disabled={!changed || isUpdating}
              aria-busy={isUpdating}
            >
              {isUpdating && (
                <LoaderCircle
                  className="size-4 animate-spin"
                  aria-hidden="true"
                />
              )}
              {strings.save}
            </Button>
          )}
        </form>
      </Panel>
    </>
  )
}
