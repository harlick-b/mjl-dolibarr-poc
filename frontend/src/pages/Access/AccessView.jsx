import { RoleOptions } from './RoleOptions'
import { UserPermissions } from './UserPermissions'
import { PartnerLink } from './PartnerLink'
import * as Popover from '@radix-ui/react-popover'
import { Ellipsis, Plus } from 'lucide-react'
import { AdministrationTabs } from './AdministrationTabs'
import { Urls } from '@/data/Urls'
import { ApiUrls } from '@/data/ApiUrls'
import { Select } from '@/components/ui/select'
import { EmptyTable } from '@/components/shared/EmptyContent'
import { AdminShell, AdminMain } from '@/components/shared/layout'
import useGetUser from '@/hooks/useGetUser'
import { authorization, roleLabels } from '@/helpers/userRoles'
import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useSearch } from '@tanstack/react-router'
import { LoaderCircle } from 'lucide-react'
import { sessionKey } from '@/hooks/sessionQuery'
import useAPI from '@/hooks/useAPI'
import { strings } from '@/locales/fr/AccessView'
import { strings as common } from '@/locales/fr/common'
import { Button } from '@/components/ui/button'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { Modal } from '@/components/shared/BusinessModal'
import { Helmet } from 'react-helmet-async'
import { ApplicationSidebar } from '@/components/shared/ApplicationSidebar'
import { EmptyState } from '@/components/shared/FallbackState'
import { PageLoading, RefreshIndicator } from '@/components/shared/PageLoading'
import { useAccess } from '@/context/AccessProvider'
import { AccessDeniedState } from '@/components/shared/AccessDeniedState'
import { toast } from 'sonner'
import { Pagination as SharedPagination } from '@/components/shared/Pagination'
import { requiredFieldFeedbackHandlers } from '@/components/ui/required-field-feedback'
import { useScopedPagination } from '@/hooks/useScopedPagination'
import { appTitle } from '@/data/Branding'
import { RetryableError } from '@/components/shared/RetryableError'
import { FormErrorSummary } from '@/components/shared/FormErrorSummary'

const states = {
  pending: 'En attente',
  active: 'Actif',
  inactive: 'Inactif',
  prepared: 'En préparation',
  delivered: 'Envoyée',
  consumed: 'Acceptée',
  revoked: 'Révoquée',
}
export function AccessView() {
  const sessionQuery = useGetUser()
  const access = useAccess()
  const session = access.session ?? sessionQuery.data
  const user = session?.user
  if (access.status !== 'verified' || session?.state !== 'verified' || !user)
    return <AccessLoading />
  if (!authorization(session).can('accounts'))
    return <AccessDeniedState role={user.role} />
  return <Accounts key={user.id} session={session} />
}

export function AccessGate({ children }) {
  const session = useGetUser()
  const user =
    !session.isError &&
    session.data?.state === 'verified' &&
    session.data.user.role === 'ADMIN_PLATEFORME'
      ? session.data.user
      : null
  return (
    <AdminShell>
      <Helmet>
        <title>{appTitle(common.usersTitle)}</title>
      </Helmet>
      <ApplicationSidebar user={user} />
      <div data-ui="access-workspace">
        <AdminMain>{children}</AdminMain>
      </div>
    </AdminShell>
  )
}

export function AccessLoading() {
  return (
    <AccessGate>
      <PageLoading title={common.usersTitle} />
    </AccessGate>
  )
}

function listQuery(api, principal, kind, filters, onDenied) {
  return {
    queryKey: ['access', principal, kind, filters],
    placeholderData: (previousData) => previousData,
    retry: false,
    networkMode: 'always',
    queryFn: async ({ signal }) => {
      try {
        const resource =
          kind === 'users' ? ApiUrls.accountUsers : ApiUrls.accountInvitations
        const result = await api.request(
          `${resource}?${new URLSearchParams(filters)}`,
          { signal },
        )
        if (
          !Array.isArray(result.items) ||
          !Number.isInteger(result.total) ||
          result.items.some(
            (item) =>
              !item.id ||
              !item.email ||
              (item.role !== null &&
                !item.role_name &&
                !roleLabels[item.role]) ||
              !states[item.state],
          )
        )
          throw new Error('Réponse indisponible. Réessayez.')
        return result
      } catch (error) {
        if (error.status === 401) onDenied(error.status)
        throw error
      }
    },
  }
}

function Accounts({ session, onDenied = () => {}, checking }) {
  const { api } = useAPI()
  const client = useQueryClient()
  const navigate = useNavigate()
  const search = useSearch({ from: Urls.accessUsers })
  const selectedRole = useQuery({
    queryKey: ['access-roles', session.user.id, 'detail', search.role],
    queryFn: api.retrieve(ApiUrls.roles, search.role),
    enabled: Boolean(search.role && !roleLabels[search.role]),
    retry: false,
  })
  const [inviteOpen, setInviteOpen] = useState(false)
  const [notice, setNotice] = useState('')
  const [dialogError, setDialogError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const pageScope = new URLSearchParams({
    q: search.q || '',
    role: search.role || '',
    identity_source: search.identity_source || '',
    application_access: search.application_access || '',
  }).toString()
  const [page, setPage] = useScopedPagination(pageScope, 1)
  const alive = useRef(true)
  const controller = useRef(null)
  const mutation = useMutation({
    retry: false,
    networkMode: 'always',
    meta: { localError: true },
    mutationFn: ({ path, body, signal, method }) =>
      api.request(path, {
        body,
        method,
        signal,
        csrf: session.csrf,
      }),
  })
  const reset = mutation.reset
  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
      controller.current?.abort()
      reset()
    }
  }, [client, reset])
  const denied = (status) => {
    void client.cancelQueries({ queryKey: ['access'] })
    client.removeQueries({ queryKey: ['access'] })
    if (status === 401) client.removeQueries({ queryKey: sessionKey })
    void client.invalidateQueries({ queryKey: sessionKey })
    onDenied()
  }
  const userFilters = {
    page,
    size: 20,
    ...(search.q ? { q: search.q } : {}),
    ...(search.role ? { role: search.role } : {}),
    ...(search.identity_source
      ? { identity_source: search.identity_source }
      : {}),
    ...(search.application_access
      ? { application_access: search.application_access }
      : {}),
  }
  const users = useQuery(
    listQuery(api, session.user.id, 'users', userFilters, denied),
  )
  const changeSearch = ({ page: nextPage, ...values }) => {
    if (nextPage) setPage(nextPage)
    return navigate({ to: Urls.accessUsers, search: { ...search, ...values } })
  }
  const clearDialogMessages = () => {
    setNotice('')
    setDialogError('')
  }
  const finishDialog = () => {
    setDialogError('')
    reset()
  }
  const closeInvite = () => {
    setInviteOpen(false)
    finishDialog()
  }
  const refreshAccess = async () => {
    await client.invalidateQueries({ queryKey: ['access', session.user.id] })
    await client.invalidateQueries({ queryKey: ['audit-history'] })
    await client.invalidateQueries({ queryKey: ['access-roles'] })
    await client.invalidateQueries({ queryKey: ['user-permissions'] })
  }
  async function submit(event, dialog, close) {
    event.preventDefault()
    if (submitting) return
    const data = new FormData(event.currentTarget)
    if (dialog.kind === 'invite') {
      const name = `${data.get('first_name').trim()} ${data.get('last_name').trim()}`
      if (
        !data.get('first_name').trim() ||
        !data.get('last_name').trim() ||
        name.length > 200
      ) {
        const input = event.currentTarget.elements.namedItem('last_name')
        input.setCustomValidity(strings.nameValidation)
        input.reportValidity()
        return
      }
    }
    const lifecycle = ['role', 'deactivate', 'access'].includes(dialog.kind)
    const path = lifecycle
      ? `${ApiUrls.accountUser(dialog.item.id)}${dialog.kind === 'access' ? '/application-access' : ''}`
      : dialog.kind === 'invite'
        ? ApiUrls.accountInvitations
        : dialog.kind === 'resend'
          ? ApiUrls.accountInvitationResend(dialog.item.id)
          : ApiUrls.accountInvitationRevoke(dialog.item.id)
    const role = data.get('role')
    const body =
      dialog.kind === 'invite'
        ? {
            email: data.get('email'),
            full_name: `${data.get('first_name').trim()} ${data.get('last_name').trim()}`,
            first_name: data.get('first_name').trim(),
            last_name: data.get('last_name').trim(),
            role: role || null,
            ...(role === 'PARTENAIRE'
              ? { partner_id: data.get('partner_id') }
              : {}),
          }
        : {
            expected_version: dialog.item.version,
            ...(dialog.kind === 'role' ? { role: data.get('role') } : {}),
            ...(dialog.kind === 'deactivate' ? { deactivate: true } : {}),
            ...(dialog.kind === 'access'
              ? { application_access: data.get('application_access') === 'on' }
              : {}),
          }
    setDialogError('')
    setSubmitting(true)
    controller.current = new AbortController()
    try {
      const result = await mutation.mutateAsync({
        path,
        method: lifecycle ? 'PATCH' : 'POST',
        body,
        signal: controller.current.signal,
      })
      if (!alive.current) return
      const message =
        dialog.kind === 'access'
          ? strings.accessChanged
          : dialog.kind === 'role'
            ? result.version === dialog.item.version
              ? strings.roleUnchanged
              : strings.roleChanged
            : dialog.kind === 'deactivate'
              ? 'Compte désactivé.'
              : dialog.kind === 'revoke'
                ? 'Invitation révoquée.'
                : 'Invitation envoyée.'
      await refreshAccess()
      if (['invite', 'access', 'role'].includes(dialog.kind))
        toast.success(message)
      else setNotice(message)
      close()
    } catch (error) {
      if (!alive.current) return
      if (error.status === 401) {
        denied(error.status)
        return
      }
      if (
        error.status === 409 ||
        error.code === 'invitation_delivery_failed' ||
        ['network', 'malformed'].includes(error.kind)
      )
        await refreshAccess()
      setDialogError(
        error.code === 'eligibility_unverified'
          ? 'Modification indisponible : l’éligibilité de ce compte ne peut pas être vérifiée.'
          : error.code === 'invitation_delivery_failed'
            ? 'Invitation créée, mais envoi échoué. Actualisez puis renvoyez l’invitation.'
            : error.status === 409
              ? 'L’état a changé ou ce compte existe déjà. Consultez la liste actualisée avant une nouvelle action.'
              : error.status === 422
                ? 'Demande refusée. Vérifiez l’adresse e-mail et le rôle.'
                : 'Résultat non confirmé. Actualisez les listes avant de réessayer.',
      )
    } finally {
      if (alive.current) setSubmitting(false)
    }
  }
  return (
    <AdminShell
      className="data-[checking]:hidden!"
      inert={checking || undefined}
      data-checking={checking || undefined}
    >
      <Helmet>
        <title>{appTitle(common.usersTitle)}</title>
      </Helmet>
      <ApplicationSidebar user={session.user} />
      <div data-ui="access-workspace">
        <AdminMain>
          <div
            className="flex flex-wrap items-center justify-between gap-4 mb-6 [&_h1]:text-2xl [&_h1]:font-semibold [&_h2]:text-xl [&_h2]:font-semibold"
            data-ui="access-heading"
          >
            <h1>Administration</h1>
            <div className="flex items-center gap-3">
              {session.user.role === 'ADMIN_PLATEFORME' && (
                <Button
                  onClick={() => {
                    clearDialogMessages()
                    setInviteOpen(true)
                  }}
                >
                  <Plus size={16} aria-hidden="true" /> Inviter un utilisateur
                </Button>
              )}
            </div>
          </div>
          <AdministrationTabs active={Urls.accessUsers} />
          {notice && (
            <p
              role="status"
              className="p-4 border border-border rounded-card bg-white mb-4"
            >
              {notice}
            </p>
          )}
          <section
            className="overflow-hidden rounded-panel border border-border bg-white"
            aria-busy={users.isFetching}
          >
            <div className="grid items-end gap-4 p-5 sm:grid-cols-2 xl:grid-cols-[1.6fr_0.9fr_1.3fr_1fr] [&_label]:grid [&_label]:gap-2 [&_label]:text-xs [&_input]:w-full [&_input]:max-w-full">
              <label>
                Utilisateur
                <input
                  type="search"
                  aria-label={strings.userSearchPlaceholder}
                  placeholder="Rechercher par nom ou adresse e-mail"
                  value={search.q}
                  onChange={(event) =>
                    void changeSearch({ q: event.target.value, page: 1 })
                  }
                />
              </label>
              <label>
                Authentification
                <Select
                  value={search.identity_source || ''}
                  onChange={(event) =>
                    void changeSearch({
                      identity_source: event.target.value,
                      page: 1,
                    })
                  }
                >
                  <option value="">Toutes</option>
                  <option value="standard">Standard</option>
                  <option value="keycloak">SSO</option>
                </Select>
              </label>
              <label>
                {strings.roleFilter}
                <RoleOptions
                  value={search.role}
                  onChange={(event) =>
                    void changeSearch({ role: event.target.value, page: 1 })
                  }
                  emptyLabel={strings.allRoles}
                />
              </label>
              <label>
                Accès à SIGRE
                <Select
                  value={search.application_access || ''}
                  onChange={(event) =>
                    void changeSearch({
                      application_access: event.target.value,
                      page: 1,
                    })
                  }
                >
                  <option value="">Tous</option>
                  <option value="true">Autorisé</option>
                  <option value="false">Retiré</option>
                </Select>
              </label>
            </div>
            {(search.q ||
              search.role ||
              search.identity_source ||
              search.application_access) && (
              <div className="flex flex-wrap items-center gap-2 border-b border-border px-4 py-3 text-[0.8125rem]">
                {search.q && (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void changeSearch({ q: '', page: 1 })}
                  >
                    {strings.formatString(strings.searchCriterion, {
                      query: search.q,
                    })}
                  </Button>
                )}
                {search.role && (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void changeSearch({ role: '', page: 1 })}
                  >
                    {roleLabels[search.role] ??
                      selectedRole.data?.name ??
                      strings.roleFilter}
                  </Button>
                )}
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() =>
                    void changeSearch({
                      q: '',
                      role: '',
                      identity_source: '',
                      application_access: '',
                      page: 1,
                    })
                  }
                >
                  {strings.resetFilters}
                </Button>
              </div>
            )}
            {!users.isError && users.data && (
              <p className="flex items-center border-b border-border px-4 py-4 text-sm font-medium">
                <span>
                  {strings.formatString(
                    users.data.total === 1
                      ? strings.userCount
                      : strings.usersCount,
                    { count: users.data.total },
                  )}
                </span>
                <RefreshIndicator
                  active={users.isFetching && !users.isPending}
                />
              </p>
            )}
            <ListState
              query={users}
              empty={
                search.q ||
                search.role ||
                search.identity_source ||
                search.application_access ? (
                  <EmptyState
                    action={
                      <Button
                        variant="outline"
                        onClick={() =>
                          void changeSearch({
                            q: '',
                            role: '',
                            identity_source: '',
                            application_access: '',
                            page: 1,
                          })
                        }
                        type="button"
                      >
                        Effacer les filtres
                      </Button>
                    }
                  >
                    <p>{strings.noMatches}</p>
                  </EmptyState>
                ) : (
                  <EmptyTable
                    kind="users"
                    columns={['name', 'role', 'scope', 'state']}
                  />
                )
              }
            >
              <div className="relative overflow-auto bg-white">
                <table className="[&_td]:![overflow-wrap:normal] [&_th]:whitespace-nowrap [&_td:nth-child(2)]:whitespace-nowrap [&_td:nth-child(4)]:whitespace-nowrap [&_td:nth-child(5)]:whitespace-nowrap [&_td:last-child]:whitespace-nowrap [&_button]:whitespace-nowrap">
                  <caption className="sr-only">Comptes utilisateurs</caption>
                  <thead>
                    <tr>
                      <th>{strings.userName}</th>
                      <th>Authentification</th>
                      <th>Rôle</th>
                      <th>{strings.applicationAccess}</th>
                      <th>État</th>
                      <th>
                        <span className="sr-only">Actions</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {users.data?.items.map((u) => (
                      <tr key={u.id}>
                        <td className="[&_strong]:font-medium [&_small]:text-xs">
                          <strong>{u.full_name || u.email}</strong>
                          {u.full_name && (
                            <small className="block mt-1 text-muted-foreground">
                              {u.email}
                            </small>
                          )}
                        </td>
                        <td>
                          {u.identity_source === 'keycloak'
                            ? 'SSO'
                            : 'Standard'}
                        </td>
                        <td>
                          {u.role_name || roleLabels[u.role] || strings.noRole}
                          {u.partner_name && (
                            <small className="block mt-1 text-muted-foreground">
                              {u.partner_name}
                            </small>
                          )}
                        </td>
                        <td>
                          {u.application_access === false
                            ? strings.accessDenied
                            : strings.accessAllowed}
                          {u.identity_source === 'keycloak' && (
                            <small className="block text-muted-foreground">
                              {strings.keycloakManaged}
                            </small>
                          )}
                        </td>
                        <td>
                          <StatusBadge
                            className="bg-warning-soft text-warning [&[data-state='active']]:bg-success-badge [&[data-state='active']]:text-success [&[data-state='inactive']]:bg-disabled [&[data-state='inactive']]:text-muted-foreground"
                            data-state={u.state}
                          >
                            {states[u.state]}
                          </StatusBadge>
                          {invitationStatus(u, users.dataUpdatedAt) && (
                            <small className="block mt-1 text-muted-foreground">
                              {invitationStatus(u, users.dataUpdatedAt)}
                            </small>
                          )}
                        </td>
                        <td>
                          <AccountActions
                            session={session}
                            readOnly={session.user.role !== 'ADMIN_PLATEFORME'}
                            user={u}
                            actorId={session.user.id}
                            pending={submitting || users.isFetching}
                            error={dialogError}
                            submit={submit}
                            onOpen={clearDialogMessages}
                            onClose={finishDialog}
                          />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </ListState>
          </section>
          <Pagination
            query={users}
            page={page}
            change={(page) => changeSearch({ page })}
            label="Comptes"
          />
          {inviteOpen && (
            <AccessDialog
              dialog={{ kind: 'invite' }}
              pending={submitting}
              notice={dialogError}
              close={closeInvite}
              submit={submit}
            />
          )}
        </AdminMain>
      </div>
    </AdminShell>
  )
}

function AccountActions({
  session,
  readOnly = false,
  user,
  actorId,
  pending,
  error,
  submit,
  onOpen,
  onClose,
}) {
  const [kind, setKind] = useState(null)
  const open = (nextKind) => {
    onOpen()
    setKind(nextKind)
  }
  const close = () => {
    setKind(null)
    onClose()
  }
  const item = ['resend', 'revoke'].includes(kind)
    ? { ...user.invitation, email: user.email }
    : user
  const canManageInvitation =
    user.role !== 'ADMIN_PLATEFORME' ||
    Boolean(user.invitation?.allowed_actions?.length)
  const opener = useRef(null)
  const [menuOpen, setMenuOpen] = useState(false)
  const actions =
    user.allowed_actions ??
    (user.state === 'active' &&
    user.role !== 'ADMIN_PLATEFORME' &&
    user.identity_source !== 'keycloak'
      ? ['access', 'role', 'deactivate']
      : [])
  const commands = [
    ['link_partner', 'Associer un partenaire'],
    ['role', strings.manageRole],
    ['access', strings.manageAccess],
    ['deactivate', 'Désactiver'],
  ].filter(([key]) => actions.includes(key))
  if (
    user.invitation &&
    canManageInvitation &&
    ['prepared', 'delivered'].includes(user.invitation.state) &&
    user.identity_source !== 'keycloak'
  ) {
    commands.push(['resend', 'Renvoyer'], ['revoke', 'Révoquer'])
  }
  return (
    <div className="flex items-center justify-end gap-3 text-primary">
      <Button
        variant="ghost"
        className="font-normal"
        type="button"
        onClick={() => open('permissions')}
      >
        {readOnly || user.role === 'ADMIN_PLATEFORME'
          ? 'Consulter'
          : 'Permissions'}
      </Button>
      {!readOnly && user.id !== actorId && commands.length > 0 && (
        <Popover.Root open={menuOpen} onOpenChange={setMenuOpen}>
          <Popover.Trigger asChild>
            <Button
              ref={opener}
              variant="ghost"
              size="sm"
              aria-label={`Actions pour ${user.full_name || user.email}`}
              disabled={pending}
            >
              <Ellipsis size={20} />
            </Button>
          </Popover.Trigger>
          <Popover.Portal>
            <Popover.Content
              align="end"
              className="z-50 min-w-48 rounded-panel border border-border bg-white p-1 shadow-lg"
            >
              {commands.map(([key, label]) => (
                <Button
                  key={key}
                  variant="ghost"
                  className="w-full justify-start font-normal"
                  onClick={() => {
                    setMenuOpen(false)
                    open(key)
                  }}
                >
                  {label}
                </Button>
              ))}
            </Popover.Content>
          </Popover.Portal>
        </Popover.Root>
      )}
      {kind === 'permissions' && (
        <UserPermissions account={user} session={session} onClose={close} />
      )}
      {kind === 'link_partner' && (
        <PartnerLink
          account={user}
          session={session}
          onClose={close}
          opener={opener}
        />
      )}
      {kind && !['permissions', 'link_partner'].includes(kind) && (
        <AccessDialog
          opener={opener}
          dialog={{ kind, item }}
          pending={pending}
          notice={error}
          close={close}
          submit={submit}
        />
      )}
    </div>
  )
}

function invitationStatus(user, updatedAt) {
  if (!user.invitation) return ''
  if (user.invitation.state === 'revoked') return 'Révoquée'
  if (
    Date.parse(user.invitation.expires_at) <= updatedAt &&
    user.invitation.state !== 'revoked'
  )
    return 'Expirée'
  if (user.invitation.delivery_status === 'failed') return 'Envoi échoué'
  if (user.invitation.delivery_status === 'unconfirmed')
    return 'Envoi non confirmé'
  return ''
}

function ListState({ query, empty, children }) {
  if (query.isPending)
    return (
      <div
        className="grid gap-3 p-4 mb-6 border border-border bg-white rounded-panel [&_span]:block [&_span]:h-10 [&_span]:bg-disabled [&_span]:rounded"
        role="status"
        aria-label={strings.adminListLoading}
      >
        <span />
        <span />
        <span />
      </div>
    )
  if (
    query.isError &&
    (!query.data || [401, 403].includes(query.error?.status))
  )
    return (
      <section
        className="p-6 border border-border rounded-panel bg-background grid justify-items-start gap-4 [&_h3]:font-semibold [&_>_p]:text-muted-foreground"
        role="alert"
      >
        <h3>{strings.listUnavailable}</h3>
        <p>{strings.listRetryPrompt}</p>
        <Button onClick={() => query.refetch()}>{strings.listRetry}</Button>
      </section>
    )
  return query.data?.items.length ? (
    <>
      {query.isError && (
        <RetryableError onRetry={() => query.refetch()}>
          {strings.listRetryPrompt}
        </RetryableError>
      )}
      {children}
    </>
  ) : typeof empty === 'string' ? (
    <p className="p-4 border border-border rounded-card bg-white mb-4">
      {empty}
    </p>
  ) : (
    empty
  )
}
function Pagination({ query, page, change, label }) {
  if (!query.data || query.isError || (page === 1 && query.data.total <= 20))
    return null
  return (
    <div className="flex justify-end flex-wrap items-center gap-4 mt-3 mr-0 mb-10 ml-0 text-[0.8125rem]">
      <span>
        Page {page}. {query.data.total} résultat(s)
      </span>
      <SharedPagination
        label={`Pagination ${label}`}
        canPrevious={page > 1}
        canNext={page * 20 < query.data.total}
        busy={query.isFetching}
        onPrevious={() => change(page - 1)}
        onNext={() => change(page + 1)}
      />
    </div>
  )
}
function AccessDialog({ dialog, pending, notice, close, submit, opener }) {
  const draftVersion = useRef(null)
  const [inviteRole, setInviteRole] = useState('AGENT_SAISIE')
  const [roleDraft, setRoleDraft] = useState(dialog.item?.role || '')
  const [fieldErrors, setFieldErrors] = useState({})
  useEffect(() => {
    if (dialog.kind === 'role' && draftVersion.current === null)
      setRoleDraft(dialog.item.role || '')
  }, [dialog.kind, dialog.item?.role, dialog.item?.version])
  const invite = dialog.kind === 'invite'
  const title = invite
    ? 'Inviter un utilisateur'
    : dialog.kind === 'role'
      ? strings.manageRole
      : dialog.kind === 'access'
        ? strings.manageAccess
        : dialog.kind === 'deactivate'
          ? 'Désactiver ce compte ?'
          : dialog.kind === 'revoke'
            ? 'Révoquer cette invitation ?'
            : 'Renvoyer cette invitation ?'
  return (
    <Modal
      open
      onClose={close}
      label={title}
      opener={opener}
      closeDisabled={pending}
      className="[&_input]:max-w-full [&_select]:max-w-full"
    >
      <form
        {...requiredFieldFeedbackHandlers}
        noValidate
        onChangeCapture={() => {
          if (dialog.kind === 'role')
            draftVersion.current ??= dialog.item.version
        }}
        onSubmit={(event) => {
          event.preventDefault()
          const data = new FormData(event.currentTarget)
          const nextErrors = {}
          if (invite) {
            const firstName = String(data.get('first_name') || '').trim()
            const lastName = String(data.get('last_name') || '').trim()
            if (!firstName) nextErrors.first_name = 'Renseignez les prénoms.'
            else if (firstName.length > 100)
              nextErrors.first_name =
                'Les prénoms ne doivent pas dépasser 100 caractères.'
            if (!lastName) nextErrors.last_name = 'Renseignez le nom.'
            else if (lastName.length > 100)
              nextErrors.last_name =
                'Le nom ne doit pas dépasser 100 caractères.'
            if (firstName.length + lastName.length + 1 > 200)
              nextErrors.last_name =
                'Le nom complet ne doit pas dépasser 200 caractères.'
            if (!/^\S+@\S+\.\S+$/.test(String(data.get('email') || '').trim()))
              nextErrors.email = 'Saisissez une adresse e-mail valide.'
          }
          if (dialog.kind === 'role' && !data.get('role'))
            nextErrors.role = strings.roleRequired
          setFieldErrors(nextErrors)
          if (Object.keys(nextErrors).length) return false
          return submit(
            event,
            draftVersion.current === null
              ? dialog
              : {
                  ...dialog,
                  item: { ...dialog.item, version: draftVersion.current },
                },
            close,
          )
        }}
        aria-busy={pending}
      >
        <FormErrorSummary show={Object.keys(fieldErrors).length > 0} />
        {notice && (
          <p
            role="alert"
            className="mb-4 border-l-4 border-l-danger bg-background p-3"
          >
            {notice}
          </p>
        )}
        <fieldset disabled={pending}>
          {invite ? (
            <div className="grid gap-6">
              <div className="grid gap-4 sm:grid-cols-2">
                <label>
                  {strings.firstName} *
                  <input
                    name="first_name"
                    onInput={(event) =>
                      event.currentTarget.form.elements
                        .namedItem('last_name')
                        .setCustomValidity('')
                    }
                    type="text"
                    aria-invalid={Boolean(fieldErrors.first_name)}
                    aria-describedby={
                      fieldErrors.first_name
                        ? 'invite-first-name-error'
                        : undefined
                    }
                    maxLength={100}
                    required
                    autoComplete="given-name"
                  />
                  {fieldErrors.first_name && (
                    <span
                      id="invite-first-name-error"
                      className="text-sm text-destructive"
                    >
                      {fieldErrors.first_name}
                    </span>
                  )}
                </label>
                <label>
                  {strings.lastName} *
                  <input
                    name="last_name"
                    onInput={(event) =>
                      event.currentTarget.setCustomValidity('')
                    }
                    type="text"
                    aria-invalid={Boolean(fieldErrors.last_name)}
                    aria-describedby={
                      fieldErrors.last_name
                        ? 'invite-last-name-error'
                        : undefined
                    }
                    maxLength={100}
                    required
                    autoComplete="family-name"
                  />
                  {fieldErrors.last_name && (
                    <span
                      id="invite-last-name-error"
                      className="text-sm text-destructive"
                    >
                      {fieldErrors.last_name}
                    </span>
                  )}
                </label>
              </div>
              <label>
                Adresse e-mail *
                <input
                  name="email"
                  type="email"
                  aria-invalid={Boolean(fieldErrors.email)}
                  aria-describedby={
                    fieldErrors.email ? 'invite-email-error' : undefined
                  }
                  maxLength={254}
                  required
                  autoComplete="off"
                />
              </label>
              {fieldErrors.email && (
                <span
                  id="invite-email-error"
                  className="text-sm text-destructive"
                >
                  {fieldErrors.email}
                </span>
              )}
              <label>
                Rôle
                <RoleOptions
                  name="role"
                  value={inviteRole}
                  onChange={(event) => setInviteRole(event.target.value)}
                  activeOnly
                  emptyLabel={strings.noRole}
                />
              </label>
            </div>
          ) : dialog.kind === 'access' ? (
            <div className="grid gap-4">
              <p>{dialog.item.email}</p>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  name="application_access"
                  defaultChecked={dialog.item.application_access !== false}
                />
                {strings.allowAccess}
              </label>
              <p>{strings.accessExplanation}</p>
            </div>
          ) : dialog.kind === 'role' ? (
            <div className="grid gap-6">
              <div>
                <p className="font-medium text-navy">{dialog.item.full_name}</p>
                <p className="text-sm text-muted-foreground">
                  {dialog.item.email}
                </p>
              </div>
              <label>
                {strings.newRole} *
                <RoleOptions
                  name="role"
                  value={roleDraft}
                  activeOnly
                  allowAdmin={false}
                  required
                  aria-invalid={Boolean(fieldErrors.role)}
                  aria-describedby={
                    fieldErrors.role ? 'account-role-error' : undefined
                  }
                  emptyLabel={strings.chooseRole}
                  onChange={(event) => {
                    draftVersion.current ??= dialog.item.version
                    setRoleDraft(event.target.value)
                  }}
                />
              </label>
              {fieldErrors.role && (
                <span id="account-role-error" className="text-sm text-danger">
                  {fieldErrors.role}
                </span>
              )}
              <p>
                {strings.roleExplanation} Les permissions personnalisées seront
                supprimées.
              </p>
            </div>
          ) : (
            <p>
              {dialog.item.email}
              <br />
              {dialog.kind === 'deactivate'
                ? 'Ce compte ne pourra plus se connecter. Ses sessions actuelles seront invalidées.'
                : dialog.kind === 'revoke'
                  ? 'Ce lien ne permettra plus d’activer le compte.'
                  : 'Le lien précédent ne sera plus utilisable.'}
            </p>
          )}
        </fieldset>
        <footer data-ui="modal-actions">
          <Button
            variant="outline"
            type="button"
            disabled={pending}
            onClick={close}
          >
            Annuler
          </Button>
          <Button disabled={pending} aria-busy={pending}>
            {pending && (
              <LoaderCircle
                className="size-4 animate-spin"
                aria-hidden="true"
              />
            )}
            {invite
              ? 'Envoyer l’invitation'
              : dialog.kind === 'access'
                ? 'Enregistrer'
                : dialog.kind === 'role'
                  ? 'Confirmer le rôle'
                  : dialog.kind === 'deactivate'
                    ? 'Confirmer la désactivation'
                    : dialog.kind === 'revoke'
                      ? 'Confirmer la révocation'
                      : 'Confirmer le renvoi'}
          </Button>
        </footer>
      </form>
    </Modal>
  )
}
