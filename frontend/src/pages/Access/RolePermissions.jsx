import { FormErrorSummary } from '@/components/shared/FormErrorSummary'
import { useRef, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { toast } from 'sonner'
import useAPI from '@/hooks/useAPI'
import { ApiUrls } from '@/data/ApiUrls'
import { Urls } from '@/data/Urls'
import { Button } from '@/components/ui/button'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { Breadcrumbs } from '@/components/shared/Breadcrumbs'
import { ConfirmationModal } from '@/components/shared/ConfirmationModal'
import { strings as t } from '@/locales/fr/Roles'

export function RolePermissions({
  role,
  catalogue,
  creating,
  session,
  onBack,
  onSaved,
  onEditInfo,
  onReload,
  refreshError,
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const formRef = useRef(null)
  const [creationUncertain, setCreationUncertain] = useState(
    Boolean(role.creationUncertain),
  )
  const [conflict, setConflict] = useState(false)
  const [selected, setSelected] = useState(role.permissions)
  const [search, setSearch] = useState('')
  const [error, setError] = useState(null)
  const [confirmation, setConfirmation] = useState(null)
  const [attempted, setAttempted] = useState(false)
  const editable = creating || role.allowed_actions.includes('configure')
  const permissions = catalogue.filter(
    (item) =>
      item.key !== 'accounts.manage' &&
      item.profiles.includes(role.profile) &&
      (role.profile !== 'ADMIN_PLATEFORME' ||
        item.defaults.includes(role.profile)),
  )
  const missing = Object.fromEntries(
    permissions
      .filter(
        (item) =>
          selected.includes(item.key) &&
          item.dependencies.some((key) => !selected.includes(key)),
      )
      .map((item) => [
        item.key,
        item.dependencies
          .filter((key) => !selected.includes(key))
          .map(
            (key) =>
              catalogue.find((candidate) => candidate.key === key)?.label,
          ),
      ]),
  )
  const changed =
    creating ||
    [...selected].sort().join('|') !== [...role.permissions].sort().join('|')
  const mutation = useMutation({
    retry: false,
    networkMode: 'always',
    meta: { localError: true },
    mutationFn: ({ path, method, body }) =>
      api.request(path, { method, body, csrf: session.csrf }),
  })
  const blocked = creationUncertain || conflict || Boolean(refreshError)
  const request = async (action, values = selected) => {
    if (blocked) return false
    setAttempted(true)
    setError(null)
    if (action === 'save' && Object.keys(missing).length) {
      setSearch('')
      requestAnimationFrame(() => {
        const control = formRef.current?.querySelector('[aria-invalid="true"]')
        control?.focus()
        control?.scrollIntoView?.({ block: 'center' })
      })
      return false
    }
    if (creating) return save('create')
    try {
      if (action === 'save' || action === 'restore') {
        const impact = await mutation.mutateAsync({
          path: ApiUrls.roleImpact(role.id),
          method: 'POST',
          body: { expected_version: role.version, permissions: values },
        })
        setConfirmation({ action, impact })
      } else setConfirmation({ action })
    } catch (failure) {
      setError(failure)
      if (failure.status === 409) setConflict(true)
    }
    return false
  }
  const save = async (action) => {
    if (blocked) return false
    setError(null)
    try {
      const result = await mutation.mutateAsync({
        path:
          action === 'create'
            ? ApiUrls.roles
            : action === 'restore'
              ? ApiUrls.roleRestore(role.id)
              : action === 'status'
                ? ApiUrls.roleStatus(role.id)
                : ApiUrls.role(role.id),
        method: action === 'create' || action === 'restore' ? 'POST' : 'PATCH',
        body:
          action === 'create'
            ? {
                name: role.name,
                permissions: selected,
                ...(role.source_id
                  ? {
                      source_id: role.source_id,
                      source_version: role.source_version,
                    }
                  : {}),
              }
            : {
                expected_version: role.version,
                ...(action === 'save'
                  ? { permissions: selected }
                  : action === 'status'
                    ? { active: !role.active }
                    : {}),
              },
      })
      setConfirmation(null)
      await client.invalidateQueries({
        queryKey: ['access-roles', session.user.id],
      })
      await client.invalidateQueries({ queryKey: ['audit-history'] })
      toast.success(
        action === 'create'
          ? t.created
          : action === 'restore'
            ? t.restored
            : action === 'status'
              ? t.statusSaved
              : t.saved,
      )
      onSaved(result)
    } catch (failure) {
      setError(failure)
      if (
        action === 'create' &&
        (!failure.status ||
          failure.status >= 500 ||
          failure.status === 408 ||
          failure.kind === 'malformed')
      ) {
        setCreationUncertain(true)
      }
      if (!creating && failure.status === 409) {
        setConflict(true)
        setConfirmation(null)
      }
    }
    return false
  }
  const groups = Object.groupBy(
    permissions.filter((item) =>
      `${item.label} ${item.group}`
        .toLocaleLowerCase('fr')
        .includes(search.trim().toLocaleLowerCase('fr')),
    ),
    (item) => item.group,
  )
  return (
    <div className="grid gap-6">
      <Breadcrumbs
        label={t.administration}
        items={[
          { label: t.administration, to: Urls.accessUsers },
          { label: t.roles, to: Urls.accessRoles, onClick: onBack },
          { label: creating ? t.create : t.configure },
        ]}
      />
      <header className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold text-navy">{role.name}</h1>
        {creating && (
          <Button
            variant="ghost"
            onClick={() =>
              onEditInfo({ ...role, permissions: selected, creationUncertain })
            }
          >
            {t.editInfo}
          </Button>
        )}
      </header>
      {!creating && (
        <dl className="flex flex-wrap gap-10 text-sm">
          <div>
            <dt className="mb-1 text-[0.8125rem] text-muted-foreground">
              {t.users}
            </dt>
            <dd>
              <Link
                to={Urls.accessUsers}
                search={{ role: role.id }}
                className="text-primary"
              >
                {role.user_count}
              </Link>
            </dd>
          </div>
          <div>
            <dt className="mb-1 text-[0.8125rem] text-muted-foreground">
              {t.identifier}
            </dt>
            <dd className="flex flex-wrap items-center gap-3">
              <span className="break-all">{role.key}</span>
              <Button
                variant="ghost"
                size="sm"
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(role.key)
                    toast.success(t.copied)
                  } catch {
                    toast.error(t.copyFailed)
                  }
                }}
              >
                {t.copyId}
              </Button>
            </dd>
          </div>
        </dl>
      )}
      <BusinessForm
        formRef={formRef}
        dirty={changed}
        noValidate
        onSubmit={() => request('save')}
        className="overflow-hidden rounded-panel border border-border bg-white"
      >
        <div className="p-6">
          <FormErrorSummary
            show={attempted && Object.keys(missing).length > 0}
          />
          <div className="mb-6 sm:max-w-105">
            <input
              aria-label={t.search}
              placeholder={t.search}
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              className="w-full"
            />
          </div>
          <div className="grid gap-x-12 gap-y-8 md:grid-cols-2">
            {Object.entries(groups).map(([group, items]) => (
              <fieldset key={group} className="min-w-0">
                <legend className="mb-3 font-semibold">{group}</legend>
                <div className="grid gap-3">
                  {items.map((item) => (
                    <div key={item.key}>
                      <label className="flex items-start gap-3 text-sm font-normal">
                        <input
                          type="checkbox"
                          className="mt-1 size-4 shrink-0 accent-primary"
                          checked={selected.includes(item.key)}
                          disabled={!editable || mutation.isPending}
                          onChange={(event) =>
                            setSelected((current) =>
                              event.target.checked
                                ? [...current, item.key]
                                : current.filter((key) => key !== item.key),
                            )
                          }
                          aria-describedby={
                            missing[item.key]
                              ? `requires-${item.key}`
                              : undefined
                          }
                          aria-invalid={attempted && Boolean(missing[item.key])}
                        />
                        {item.label}
                      </label>
                      {missing[item.key] && (
                        <p
                          id={`requires-${item.key}`}
                          className={`mt-1 ml-7 text-sm ${attempted ? 'text-destructive' : 'text-muted-foreground'}`}
                        >
                          {t.required(missing[item.key])}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </fieldset>
            ))}
          </div>
          {!Object.keys(groups).length && (
            <p className="py-6 text-center text-sm text-muted-foreground">
              {t.noMatches}
            </p>
          )}
          {(creationUncertain || refreshError || error) && !confirmation && (
            <p role="alert" className="mt-4 text-sm text-destructive">
              {creationUncertain
                ? t.creationUncertain
                : refreshError
                  ? t.refreshFailed
                  : error.message}
            </p>
          )}
          {creationUncertain && (
            <Button type="button" variant="outline" onClick={onBack}>
              {t.checkRoles}
            </Button>
          )}
          {(conflict || refreshError || error?.status === 409) &&
            !creationUncertain && (
              <div>
                {!creating && (
                  <p className="mt-4 text-sm">{t.reloadReplaces}</p>
                )}
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => onReload({ ...role, permissions: selected })}
                >
                  {t.reload}
                </Button>
              </div>
            )}
        </div>
        {editable && (
          <footer className="sticky bottom-0 z-10 flex flex-wrap items-center justify-between gap-4 border-t border-border bg-white px-6 py-4">
            <div className="flex flex-wrap gap-3">
              {creating ? (
                <span className="text-sm">{t.selection(selected.length)}</span>
              ) : (
                <>
                  {role.allowed_actions.includes('restore') && (
                    <Button
                      type="button"
                      variant="ghost"
                      disabled={mutation.isPending || blocked}
                      onClick={() =>
                        request(
                          'restore',
                          catalogue
                            .filter((item) =>
                              item.defaults.includes(role.profile),
                            )
                            .map((item) => item.key),
                        )
                      }
                    >
                      {t.restore}
                    </Button>
                  )}
                  {(role.allowed_actions.includes('deactivate') ||
                    role.allowed_actions.includes('reactivate')) && (
                    <Button
                      type="button"
                      variant="ghost"
                      disabled={mutation.isPending || blocked}
                      onClick={() => request('status')}
                    >
                      {role.active ? t.deactivate : t.reactivate}
                    </Button>
                  )}
                </>
              )}
            </div>
            <div className="flex flex-wrap gap-3">
              <Button
                type="button"
                variant="outline"
                disabled={mutation.isPending}
                onClick={onBack}
              >
                {t.cancel}
              </Button>
              <Button
                disabled={!changed || mutation.isPending || blocked}
                aria-busy={mutation.isPending}
              >
                {creating ? t.createFinal : t.save}
              </Button>
            </div>
          </footer>
        )}
      </BusinessForm>
      {confirmation && (
        <ConfirmationModal
          open
          title={
            confirmation.action === 'restore'
              ? t.restoreTitle
              : confirmation.action === 'status'
                ? role.active
                  ? t.deactivate
                  : t.reactivate
                : t.saveTitle
          }
          onClose={() => {
            setConfirmation(null)
            setError(null)
          }}
          onConfirm={() => save(confirmation.action)}
          pending={mutation.isPending}
          error={error?.message}
        >
          <p className="font-medium">{role.name}</p>
          {confirmation.impact ? (
            <>
              <p>{t.affected(confirmation.impact.user_count)}</p>
              <p>
                {t.changes(
                  confirmation.impact.added.length,
                  confirmation.impact.removed.length,
                )}
              </p>
              <p>{t.preserved}</p>
            </>
          ) : (
            <p>{t.statusConfirm}</p>
          )}
        </ConfirmationModal>
      )}
    </div>
  )
}
