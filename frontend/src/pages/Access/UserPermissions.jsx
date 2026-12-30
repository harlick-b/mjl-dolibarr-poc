import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ChevronDown, ChevronUp } from 'lucide-react'
import { toast } from 'sonner'
import useAPI from '@/hooks/useAPI'
import { ApiUrls } from '@/data/ApiUrls'
import { Modal } from '@/components/shared/BusinessModal'
import { Button } from '@/components/ui/button'
import { strings as t } from '@/locales/fr/UserPermissions'

export function UserPermissions({ account, session, onClose }) {
  const { api } = useAPI()
  const [busy, setBusy] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)
  const query = useQuery({
    queryKey: ['user-permissions', session.user.id, account.id],
    queryFn: ({ signal }) =>
      api.request(ApiUrls.userPermissions(account.id), { signal }),
    retry: false,
  })
  return (
    <Modal
      open
      variant="drawer"
      className="w-full max-w-full whitespace-normal sm:my-6 sm:mr-6 sm:h-[calc(100dvh-48px)] sm:max-h-[calc(100dvh-48px)] sm:w-[min(608px,calc(100%-48px))] sm:rounded-panel sm:border-y sm:border-r [&_h2]:wrap-anywhere [&>header_h2]:text-navy"
      label={t.title(account.full_name || account.email)}
      subtitle={account.email}
      onClose={onClose}
      closeDisabled={busy}
    >
      {query.isPending ? (
        <p className="p-6" role="status">
          {t.loading}
        </p>
      ) : query.isError &&
        (!query.data || [401, 403].includes(query.error?.status)) ? (
        <div className="p-6">
          <p role="alert">{t.error}</p>
          <Button onClick={() => query.refetch()}>{t.reload}</Button>
        </div>
      ) : (
        <PermissionEditor
          key={reloadKey}
          data={query.data}
          protectedAdmin={
            account.role === 'ADMIN_PLATEFORME' && !query.data.editable
          }
          session={session}
          onClose={onClose}
          onBusy={setBusy}
          onReload={async () => {
            const result = await query.refetch()
            if (!result.isError) setReloadKey((key) => key + 1)
          }}
        />
      )}
    </Modal>
  )
}
function PermissionEditor({
  data: initial,
  protectedAdmin,
  session,
  onClose,
  onReload,
  onBusy,
}) {
  const [data] = useState(initial)
  const { api } = useAPI()
  const client = useQueryClient()
  const [exceptions, setExceptions] = useState(data.exceptions)
  const [search, setSearch] = useState('')
  const [custom, setCustom] = useState(false)
  const [expanded, setExpanded] = useState(null)
  const [failure, setFailure] = useState(null)
  const changed = Object.keys({ ...data.exceptions, ...exceptions }).filter(
    (key) => data.exceptions[key] !== exceptions[key],
  ).length
  const body = {
    expected_version: data.version,
    role_version: data.role_version,
    exceptions,
  }
  const preview = useQuery({
    queryKey: ['user-permission-preview', session.user.id, data.user_id, body],
    queryFn: ({ signal }) =>
      api.request(ApiUrls.userPermissions(data.user_id) + '/preview', {
        method: 'POST',
        body,
        csrf: session.csrf,
        signal,
      }),
    enabled: data.editable && changed > 0,
    retry: false,
    meta: { localError: true },
  })
  const current = changed ? preview.data : data
  const save = useMutation({
    mutationFn: () =>
      api.request(ApiUrls.userPermissions(data.user_id), {
        method: 'PATCH',
        body,
        csrf: session.csrf,
      }),
    meta: { localError: true },
    onMutate: () => onBusy(true),
    onSettled: () => onBusy(false),
    onSuccess: async () => {
      await Promise.all([
        client.invalidateQueries({ queryKey: ['user-permissions'] }),
        client.invalidateQueries({ queryKey: ['access'] }),
        client.invalidateQueries({ queryKey: ['audit-history'] }),
      ])
      toast.success(t.saved)
      onClose()
    },
    onError: (error) =>
      setFailure(error.status === 409 ? t.conflict : t.unconfirmed),
  })
  const customKeys = Object.keys({ ...data.exceptions, ...exceptions })
  const rows = (current?.permissions ?? data.permissions).filter(
    (p) =>
      p.key !== 'accounts.manage' &&
      (protectedAdmin ||
        (p.label
          .toLocaleLowerCase('fr')
          .includes(search.toLocaleLowerCase('fr')) &&
          (!custom || customKeys.includes(p.key)))),
  )
  const groups = Object.groupBy(rows, (p) => p.group)
  return (
    <div className="!overflow-hidden [@media(max-height:650px)]:overflow-y-auto!">
      <div className="px-6 pt-4 pb-3 shrink-0">
        <dl className="flex justify-between gap-4 text-sm mb-4">
          <div>
            <dt className="text-muted-foreground text-xs mb-1">{t.role}</dt>
            <dd className="text-navy">{data.role_name ?? t.noRole}</dd>
          </div>
        </dl>
        {protectedAdmin &&
          rows.some((item) => item.reason === 'access_denied') && (
            <p className="text-sm text-muted-foreground" role="status">
              {t.reasons.access_denied}
            </p>
          )}
        {!protectedAdmin && (
          <>
            <input
              type="search"
              aria-label={t.search}
              placeholder={t.search}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="!max-w-full w-full"
            />
            <label className="flex items-center gap-2 mt-3 text-[0.8125rem] font-normal text-navy">
              <input
                type="checkbox"
                className="accent-primary"
                checked={custom}
                onChange={(e) => setCustom(e.target.checked)}
              />
              {t.custom} ({customKeys.length})
            </label>
          </>
        )}
        {(failure || preview.isError) && (
          <div role="alert" className="text-sm text-danger mt-3">
            <p>
              {failure ||
                (preview.error?.status === 409 ? t.conflict : t.previewFailure)}
            </p>
            <Button
              variant="outline"
              onClick={
                failure || preview.error?.status === 409
                  ? onReload
                  : () => preview.refetch()
              }
            >
              {failure || preview.error?.status === 409 ? t.reload : t.retry}
            </Button>
          </div>
        )}
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-6 pb-6 [@media(max-height:650px)]:flex-none [@media(max-height:650px)]:overflow-visible">
        {!rows.length && <p className="text-sm">{t.empty}</p>}
        {Object.entries(groups).map(([group, items]) => (
          <section key={group} className="mb-6">
            <h3 className="text-base font-semibold text-navy mb-2">{group}</h3>
            {items.map((item) => {
              if (protectedAdmin)
                return (
                  <p
                    key={item.key}
                    className="py-2 text-sm leading-[1.375rem] text-navy"
                  >
                    {item.label}
                  </p>
                )
              const open = expanded === item.key
              const effect = exceptions[item.key] ?? 'inherit'
              return (
                <div key={item.key} className={open ? 'bg-selected' : ''}>
                  <button
                    type="button"
                    className="flex w-full items-center justify-between gap-4 py-3 text-left text-sm hover:bg-selected focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-[-2px]"
                    aria-expanded={open}
                    onClick={() => setExpanded(open ? null : item.key)}
                  >
                    <span
                      className={effect !== 'inherit' ? 'font-semibold' : ''}
                    >
                      {item.label}
                    </span>
                    <span
                      className={`flex items-center gap-2 shrink-0 ${effect !== 'inherit' ? 'font-semibold' : ''} ${item.allowed ? 'text-success' : 'text-danger'}`}
                    >
                      {changed && !current
                        ? '…'
                        : item.allowed
                          ? t.allowed
                          : t.denied}
                      {open ? (
                        <ChevronUp size={14} />
                      ) : (
                        <ChevronDown size={14} />
                      )}
                    </span>
                  </button>
                  {open && (
                    <div className="px-2 pb-3 text-[0.8125rem]">
                      {data.editable && (
                        <fieldset
                          disabled={save.isPending}
                          className="flex flex-wrap gap-x-4 gap-y-2"
                        >
                          <legend className="sr-only">{item.label}</legend>
                          {[
                            [
                              'inherit',
                              `${t.inherit} (${item.role_allowed ? t.allowed : t.denied})`,
                            ],
                            ['allow', t.allow],
                            ['deny', t.deny],
                          ].map(([value, label]) => (
                            <label
                              key={value}
                              className="flex items-center gap-1.5 font-normal text-[0.8125rem] text-navy"
                            >
                              <input
                                className="accent-primary"
                                type="radio"
                                name={item.key}
                                checked={effect === value}
                                onChange={() => {
                                  setExceptions((previous) => {
                                    const next = { ...previous }
                                    if (value === 'inherit')
                                      delete next[item.key]
                                    else next[item.key] = value
                                    return next
                                  })
                                }}
                              />
                              {label}
                            </label>
                          ))}
                        </fieldset>
                      )}
                      {effect !== 'inherit' && (
                        <p className="text-muted-foreground mt-2">
                          {effect === 'allow'
                            ? t.explicitAllow
                            : t.explicitDeny}
                        </p>
                      )}
                      {current &&
                        t.reasons[item.reason] &&
                        item.reason !== 'dependency_denied' && (
                          <p className="text-muted-foreground mt-2">
                            {t.reasons[item.reason]}
                          </p>
                        )}
                      {current && item.reason === 'dependency_denied' && (
                        <p className="text-muted-foreground mt-2">
                          {t.dependency(
                            item.dependencies
                              .map((key) =>
                                current.permissions.find((p) => p.key === key),
                              )
                              .filter((p) => p && !p.allowed)
                              .map((p) => p.label)
                              .join(', '),
                          )}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              )
            })}
          </section>
        ))}
      </div>
      {data.editable && changed > 0 && (
        <footer className="sticky bottom-0 flex shrink-0 flex-wrap items-center justify-end gap-3 px-6 py-3 border-t border-border bg-white text-[0.8125rem] text-navy">
          <span className="mr-auto max-sm:w-full">{t.changes(changed)}</span>
          <Button
            type="button"
            variant="outline"
            disabled={save.isPending}
            onClick={onClose}
          >
            {t.cancel}
          </Button>
          <Button
            type="button"
            disabled={
              Boolean(failure) ||
              !changed ||
              save.isPending ||
              preview.isFetching ||
              preview.isError
            }
            loading={save.isPending || preview.isFetching}
            onClick={() => save.mutate()}
          >
            {t.save}
          </Button>
        </footer>
      )}
    </div>
  )
}
