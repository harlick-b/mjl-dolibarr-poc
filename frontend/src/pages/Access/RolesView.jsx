import { useState } from 'react'
import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { Link, useNavigate, useSearch } from '@tanstack/react-router'
import { Helmet } from 'react-helmet-async'
import { Plus } from 'lucide-react'
import useAPI from '@/hooks/useAPI'
import { useAccess } from '@/context/AccessProvider'
import { authorization } from '@/helpers/userRoles'
import { cursorFrom } from '@/helpers/pagination'
import { ApiUrls } from '@/data/ApiUrls'
import { Urls } from '@/data/Urls'
import { appTitle } from '@/data/Branding'
import { AdminShell, AdminMain } from '@/components/shared/layout'
import { ApplicationSidebar } from '@/components/shared/ApplicationSidebar'
import { AccessDeniedState } from '@/components/shared/AccessDeniedState'
import { PageLoading } from '@/components/shared/PageLoading'
import { Button } from '@/components/ui/button'
import { Pagination } from '@/components/shared/Pagination'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { AdministrationTabs } from './AdministrationTabs'
import { RoleCreateModal } from './RoleCreateModal'
import { RolePermissions } from './RolePermissions'
import { strings as t } from '@/locales/fr/Roles'

export function RolesView() {
  const { session, status } = useAccess()
  if (status !== 'verified') return <PageLoading title={t.roles} />
  if (!authorization(session).can('accounts'))
    return <AccessDeniedState role={session.user.role} />
  return <RolesWorkspace key={session.user.id} session={session} />
}

function RolesWorkspace({ session }) {
  const { api } = useAPI()
  const navigate = useNavigate()
  const search = useSearch({ from: Urls.accessRoles })
  const [cursor, setCursor] = useState('')
  const [draft, setDraft] = useState(null)
  const [createOpen, setCreateOpen] = useState(false)
  const [editorVersion, setEditorVersion] = useState(0)
  const creating = search.role === 'new' && Boolean(draft)
  const selected = search.role && search.role !== 'new'
  const admin = session.user.role === 'ADMIN_PLATEFORME'
  const roles = useQuery({
    queryKey: ['access-roles', session.user.id, 'list', cursor],
    queryFn: api.list(ApiUrls.roles, cursor ? { cursor } : {}),
    enabled: !selected && !creating,
    retry: false,
  })
  const details = useQuery({
    queryKey: ['access-roles', session.user.id, 'detail', search.role],
    queryFn: api.retrieve(ApiUrls.roles, search.role),
    enabled: Boolean(selected),
    retry: false,
  })
  const catalogue = useQuery({
    queryKey: ['access-roles', session.user.id, 'catalogue'],
    queryFn: ({ signal }) => api.request(ApiUrls.permissions, { signal }),
    enabled: Boolean(selected || creating),
    retry: false,
  })
  const sources = useInfiniteQuery({
    queryKey: ['access-roles', session.user.id, 'sources'],
    initialPageParam: '',
    queryFn: ({ pageParam, signal }) =>
      api.list(
        ApiUrls.roles,
        pageParam ? { cursor: pageParam } : {},
      )({ signal }),
    getNextPageParam: (last) =>
      last.next ? cursorFrom(last.next, '/access/roles/') : undefined,
    enabled: createOpen,
    retry: false,
  })
  const back = () => {
    setDraft(null)
    setCreateOpen(false)
    void navigate({ to: Urls.accessRoles, search: {} })
  }
  const activeQuery = selected ? details : roles
  const failed =
    (activeQuery.isError && !activeQuery.data) ||
    ((selected || creating) && catalogue.isError && !catalogue.data)
  const denied =
    [401, 403, 404].includes(activeQuery.error?.status) ||
    [401, 403, 404].includes(catalogue.error?.status)
  const pending = creating
    ? catalogue.isPending
    : activeQuery.isPending || (selected && catalogue.isPending)
  return (
    <AdminShell>
      <Helmet>
        <title>{appTitle(t.roles)}</title>
      </Helmet>
      <ApplicationSidebar user={session.user} />
      <div data-ui="access-workspace">
        <AdminMain className="[&_table]:min-w-0">
          {denied ? (
            <AccessDeniedState role={session.user.role} />
          ) : failed ? (
            <div role="alert">
              <p>{t.unavailable}</p>
              <Button
                variant="outline"
                onClick={() => {
                  void activeQuery.refetch()
                  if (selected || creating) void catalogue.refetch()
                }}
              >
                {t.retry}
              </Button>
            </div>
          ) : pending ? (
            <PageLoading title={t.roles} />
          ) : selected || creating ? (
            <RolePermissions
              key={`${creating ? 'new' : details.data.id}:${editorVersion}`}
              role={creating ? draft : details.data}
              catalogue={catalogue.data.permissions}
              creating={creating}
              session={session}
              refreshError={
                selected || creating ? details.error || catalogue.error : null
              }
              onBack={back}
              onEditInfo={(value) => {
                setDraft(value)
                setCreateOpen(true)
              }}
              onSaved={back}
              onReload={async (value) => {
                if (creating) {
                  setDraft(value)
                  setCreateOpen(true)
                  await Promise.all([sources.refetch(), catalogue.refetch()])
                  return
                }
                const [currentRole, currentCatalogue] = await Promise.all([
                  details.refetch(),
                  catalogue.refetch(),
                ])
                if (!currentRole.isError && !currentCatalogue.isError)
                  setEditorVersion((value) => value + 1)
              }}
            />
          ) : (
            <>
              <header className="mb-6 flex flex-wrap items-center justify-between gap-4">
                <h1 className="text-2xl font-semibold">{t.administration}</h1>
                {admin && (
                  <Button
                    onClick={() => {
                      setDraft(null)
                      setCreateOpen(true)
                    }}
                  >
                    <Plus className="size-4" aria-hidden="true" />
                    {t.create}
                  </Button>
                )}
              </header>
              <AdministrationTabs active={Urls.accessRoles} />
              <section className="overflow-x-auto rounded-panel border border-border bg-white">
                <table>
                  <thead>
                    <tr>
                      <th>{t.role}</th>
                      <th>{t.users}</th>
                      <th>{t.actions}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {roles.data.map((role) => (
                      <tr key={role.id}>
                        <td className="py-5! font-semibold">
                          {role.name}
                          {!role.active && (
                            <StatusBadge className="ml-3 bg-background text-muted-foreground">
                              {t.inactive}
                            </StatusBadge>
                          )}
                        </td>
                        <td>
                          <Link
                            to={Urls.accessUsers}
                            search={{ role: role.id }}
                            className="text-primary"
                          >
                            {role.user_count}
                          </Link>
                        </td>
                        <td>
                          <Link
                            to={Urls.accessRoles}
                            search={{ role: role.id }}
                            className="text-primary"
                          >
                            {role.allowed_actions.includes('configure')
                              ? t.configure
                              : t.consult}
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </section>
              <Pagination
                className="mt-4"
                label={t.roles}
                canPrevious={Boolean(roles.data.previous)}
                canNext={Boolean(roles.data.next)}
                busy={roles.isFetching}
                onPrevious={() =>
                  setCursor(cursorFrom(roles.data.previous, '/access/roles/'))
                }
                onNext={() =>
                  setCursor(cursorFrom(roles.data.next, '/access/roles/'))
                }
              />
            </>
          )}
          {createOpen && (
            <RoleCreateModal
              key={draft?.name ?? 'new'}
              initial={draft}
              roles={sources.data?.pages.flat() ?? []}
              loading={sources.isFetching}
              error={sources.error}
              hasMore={sources.hasNextPage}
              onMore={() => void sources.fetchNextPage()}
              onClose={() => setCreateOpen(false)}
              onContinue={(value) => {
                setDraft(value)
                setCreateOpen(false)
                setEditorVersion((current) => current + 1)
                void navigate({ to: Urls.accessRoles, search: { role: 'new' } })
              }}
            />
          )}
        </AdminMain>
      </div>
    </AdminShell>
  )
}
