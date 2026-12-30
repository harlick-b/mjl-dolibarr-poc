import { RoleOptions } from './RoleOptions'
import { UserPermissions } from './UserPermissions'
import { PartnerLink } from './PartnerLink'
import * as Popover from '@radix-ui/react-popover'
import { Ellipsis } from 'lucide-react'
import { AdministrationTabs } from './AdministrationTabs'
import { Urls } from '@/data/Urls'
import { ApiUrls } from '@/data/ApiUrls'
import { Select } from '@/components/ui/select'
import { EmptyContent } from '@/components/shared/EmptyContent'
import { AdminShell, AdminMain } from '@/components/shared/layout'
import useGetUser from '@/hooks/useGetUser'
import { authorization, roleLabels } from '@/helpers/userRoles'
import { useEffect, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useLocation, useNavigate, useSearch } from '@tanstack/react-router'
import { sessionKey } from '@/hooks/sessionQuery'
import useAPI from '@/hooks/useAPI'
import { strings } from '@/locales/fr/AccessView'
import { strings as common } from '@/locales/fr/common'
import { Button } from '@/components/ui/button'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { Helmet } from 'react-helmet-async'
import { ApplicationSidebar } from '@/components/shared/ApplicationSidebar'
import { PageLoading, RefreshIndicator } from '@/components/shared/PageLoading'
import { useAccess } from '@/context/AccessProvider'
import { AccessDeniedState } from '@/components/shared/AccessDeniedState'
import { Pagination as SharedPagination } from '@/components/shared/Pagination'
import { useScopedPagination } from '@/hooks/useScopedPagination'
import { appTitle } from '@/data/Branding'
import { RetryableError } from '@/components/shared/RetryableError'

const states = {
  pending: strings.pending,
  active: strings.active,
  inactive: strings.inactive,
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

function listQuery(api, principal, filters, onDenied) {
  return {
    queryKey: ['access', principal, 'users', filters],
    placeholderData: (previousData) => previousData,
    retry: false,
    networkMode: 'always',
    queryFn: async ({ signal }) => {
      try {
        const result = await api.request(
          `${ApiUrls.accountUsers}?${new URLSearchParams(filters)}`,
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
          throw new Error(strings.listRetryPrompt)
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
  const location = useLocation()
  const pageScope = new URLSearchParams({
    q: search.q || '',
    role: search.role || '',
    application_access: search.application_access || '',
  }).toString()
  const [page, setPage] = useScopedPagination(pageScope, 1)
  useEffect(() => {
    if (new URLSearchParams(location.searchStr).has('identity_source'))
      void navigate({ to: Urls.accessUsers, search, replace: true })
  }, [navigate, search, location.searchStr])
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
    ...(search.application_access
      ? { application_access: search.application_access }
      : {}),
  }
  const users = useQuery(listQuery(api, session.user.id, userFilters, denied))
  const changeSearch = ({ page: nextPage, ...values }) => {
    if (nextPage) setPage(nextPage)
    return navigate({ to: Urls.accessUsers, search: { ...search, ...values } })
  }
  const filtered = Boolean(search.q || search.role || search.application_access)
  const clearFilters = () =>
    changeSearch({ q: '', role: '', application_access: '', page: 1 })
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
            className="flex flex-wrap items-center justify-between gap-4 mb-6 [&_h1]:text-2xl [&_h1]:font-semibold [&_h1]:text-navy [&_h2]:text-xl [&_h2]:font-semibold"
            data-ui="access-heading"
          >
            <h1>{strings.administration}</h1>
          </div>
          <AdministrationTabs active={Urls.accessUsers} />
          <section
            className="overflow-hidden rounded-panel border border-border bg-white"
            aria-busy={users.isFetching}
          >
            <div className="grid items-end gap-4 p-5 sm:grid-cols-2 lg:grid-cols-[1.6fr_1.3fr_1fr_auto] [&_label]:grid [&_label]:gap-2 [&_label]:text-[0.8125rem] [&_label]:text-navy [&_input]:w-full [&_input]:max-w-full">
              <label>
                {strings.user}
                <input
                  type="search"
                  aria-label={strings.userSearchPlaceholder}
                  placeholder={strings.userSearchHint}
                  value={search.q}
                  onChange={(event) =>
                    void changeSearch({ q: event.target.value, page: 1 })
                  }
                />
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
                {strings.applicationAccess}
                <Select
                  value={search.application_access || ''}
                  onChange={(event) =>
                    void changeSearch({
                      application_access: event.target.value,
                      page: 1,
                    })
                  }
                >
                  <option value="">{strings.allAccess}</option>
                  <option value="true">{strings.accessAllowed}</option>
                  <option value="false">{strings.accessDenied}</option>
                </Select>
              </label>
              {filtered && (
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => void clearFilters()}
                >
                  {strings.resetFilters}
                </Button>
              )}
            </div>
            <ListState query={users}>
              <div className="relative overflow-auto bg-white">
                <table className="[&_td]:![overflow-wrap:normal] [&_th]:whitespace-nowrap [&_th]:text-navy [&_th]:text-[0.8125rem] [&_td:nth-child(3)]:whitespace-nowrap [&_td:nth-child(4)]:whitespace-nowrap [&_td:nth-child(5)]:whitespace-nowrap [&_td:last-child]:whitespace-nowrap [&_button]:whitespace-nowrap">
                  <caption className="sr-only">{strings.accounts}</caption>
                  <thead>
                    <tr>
                      <th>{strings.userName}</th>
                      <th>{strings.roleFilter}</th>
                      <th>{strings.applicationAccess}</th>
                      <th>{strings.state}</th>
                      <th>{strings.actions}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {users.data?.items.length === 0 && (
                      <tr>
                        <td colSpan={5} className="p-0!">
                          <EmptyContent kind={filtered ? 'search' : 'users'} />
                        </td>
                      </tr>
                    )}

                    {users.data?.items.map((u) => (
                      <tr key={u.id}>
                        <td className="[&_strong]:font-semibold [&_strong]:text-navy [&_small]:text-xs">
                          <strong>{u.full_name || u.email}</strong>
                          {u.full_name && (
                            <small className="block mt-1 text-muted-foreground">
                              {u.email}
                            </small>
                          )}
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
                        </td>
                        <td>
                          <StatusBadge
                            className="bg-warning-soft text-warning [&[data-state='active']]:bg-success-badge [&[data-state='active']]:text-success [&[data-state='inactive']]:bg-disabled [&[data-state='inactive']]:text-muted-foreground"
                            data-state={u.state}
                          >
                            {states[u.state]}
                          </StatusBadge>
                        </td>
                        <td>
                          <AccountActions
                            session={session}
                            readOnly={session.user.role !== 'ADMIN_PLATEFORME'}
                            user={u}
                            actorId={session.user.id}
                            pending={users.isFetching}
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
            label={strings.accounts}
          />
        </AdminMain>
      </div>
    </AdminShell>
  )
}

function AccountActions({ session, readOnly = false, user, actorId, pending }) {
  const [kind, setKind] = useState(null)
  const open = setKind
  const close = () => setKind(null)
  const opener = useRef(null)
  const [menuOpen, setMenuOpen] = useState(false)
  const commands = user.allowed_actions?.includes('link_partner')
    ? [['link_partner', strings.linkPartner]]
    : []
  return (
    <div className="flex items-center justify-between gap-3 text-primary">
      <Button
        variant="ghost"
        className="px-0 font-normal"
        type="button"
        onClick={() => open('permissions')}
      >
        {readOnly || user.role === 'ADMIN_PLATEFORME'
          ? strings.consult
          : strings.permissions}
      </Button>
      {!readOnly && user.id !== actorId && commands.length > 0 && (
        <Popover.Root open={menuOpen} onOpenChange={setMenuOpen}>
          <Popover.Trigger asChild>
            <Button
              ref={opener}
              variant="ghost"
              size="sm"
              aria-label={strings.formatString(strings.accountActions, {
                name: user.full_name || user.email,
              })}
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
    </div>
  )
}

function ListState({ query, children }) {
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
  return (
    <>
      {query.isError && (
        <RetryableError onRetry={() => query.refetch()}>
          {strings.listRetryPrompt}
        </RetryableError>
      )}
      {children}
    </>
  )
}
function Pagination({ query, page, change, label }) {
  if (!query.data || query.isError) return null
  return (
    <div className="flex justify-end flex-wrap items-center gap-4 mt-3 mr-0 mb-10 ml-0 text-[0.8125rem]">
      <span>
        {strings.formatString(
          query.data.total === 1 ? strings.userCount : strings.usersCount,
          { count: query.data.total },
        )}
      </span>
      <RefreshIndicator active={query.isFetching && !query.isPending} />
      {(page > 1 || query.data.total > 20) && (
        <SharedPagination
          label={`Pagination ${label}`}
          canPrevious={page > 1}
          canNext={page * 20 < query.data.total}
          busy={query.isFetching}
          onPrevious={() => change(page - 1)}
          onNext={() => change(page + 1)}
        />
      )}
    </div>
  )
}
