import { Urls } from '@/data/Urls'
import { ApiUrls } from '@/data/ApiUrls'
import { PlanningIndex } from '@/pages/Planning/pages/PlanningIndex'
import { ExecutionList } from '@/pages/Execution/ExecutionView'
import { Select } from '@/components/ui/select'
import { EmptyContent } from '@/components/shared/EmptyContent'
import { Link, useNavigate, useSearch } from '@tanstack/react-router'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Helmet } from 'react-helmet-async'
import { appTitle } from '@/data/Branding'
import { ArrowRight } from 'lucide-react'
import { useAccess } from '@/context/AccessProvider'
import useAPI from '@/hooks/useAPI'
import { Panel } from '@/components/shared/layout'
import { Button } from '@/components/ui/button'
import { Pagination } from '@/components/shared/Pagination'
import { PageLoading, RefreshIndicator } from '@/components/shared/PageLoading'
import { RetryableError } from '@/components/shared/RetryableError'
import { formatPercentage, formatXof } from '@/helpers/format'
import { cursorFrom, findPaginatedItem } from '@/helpers/pagination'
import { activityLocationForModule } from '@/helpers/activity-navigation'
import { strings } from '@/locales/fr/WorkspaceOverview'
import { useEffect, useState } from 'react'
import { useScopedPagination } from '@/hooks/useScopedPagination'
import { usePTAList } from '@/hooks/usePTAs'
import { choosePTAYear } from '@/helpers/pta-years'
import { usePTADashboard } from '@/hooks/usePTADashboard'
import {
  clearPTASelection,
  readPTASelection,
  writePTASelection,
} from '@/helpers/pta-selection'

async function findPlanningSelection({
  api,
  client,
  userId,
  resolverQueryKey,
  onDenied,
  onMissing,
  onResolved,
  ...selection
}) {
  try {
    const item = await findPaginatedItem({ api, ...selection })
    onResolved()
    return item
  } catch (error) {
    if (error?.status === 404 && onMissing) {
      onMissing()
    } else if ([403, 404].includes(error?.status)) {
      onDenied()
      const planningData = {
        queryKey: ['planning', userId],
        predicate: (query) =>
          query.queryKey.length !== resolverQueryKey.length ||
          query.queryKey.some(
            (value, index) => value !== resolverQueryKey[index],
          ),
      }
      const executionData = { queryKey: ['execution', userId] }
      const projectData = { queryKey: [ApiUrls.projects, userId] }
      const ptaData = { queryKey: [ApiUrls.ptas, userId] }
      await Promise.all([
        client.cancelQueries(planningData),
        client.cancelQueries(executionData),
        client.cancelQueries(projectData),
        client.cancelQueries(ptaData),
      ])
      client.removeQueries(planningData)
      client.removeQueries(executionData)
      client.removeQueries(projectData)
      client.removeQueries(ptaData)
    }
    throw error
  }
}

export function WorkspaceOverview({ screen = 'dashboard' }) {
  const policy = useAccess()
  const title = strings[screen]
  return (
    <section className="grid gap-6">
      <Helmet>
        <title>{appTitle(title)}</title>
      </Helmet>
      {!policy.can('accounts') && screen !== 'planning' && (
        <h1 className="text-2xl font-semibold text-navy">{title}</h1>
      )}
      {policy.can('business') ? (
        screen === 'planning' ? (
          <PlanningIndex />
        ) : (
          <BusinessOverview screen={screen} user={policy.user} />
        )
      ) : policy.can('accounts') ? (
        <AdminOverview user={policy.user} />
      ) : (
        <>
          <p className="text-sm text-muted-foreground">
            {policy.can('accounts')
              ? strings.adminDescription
              : strings.partnerDescription}
          </p>
          <div className="grid gap-6 sm:grid-cols-2">
            {policy.navigation
              .filter((page) => page.id !== 'dashboard')
              .map((page) => (
                <Link
                  key={page.id}
                  to={page.path}
                  className="flex min-h-28 items-center justify-between gap-4 rounded-panel border border-border bg-white p-6 font-semibold text-navy hover:border-primary"
                >
                  {page.label}
                  <ArrowRight size={20} aria-hidden="true" />
                </Link>
              ))}
          </div>
        </>
      )}
    </section>
  )
}
function AdminOverview({ user }) {
  const { api } = useAPI()
  const counts = useQuery({
    queryKey: ['access', user.id, 'dashboard'],
    queryFn: async ({ signal }) => {
      const [active, pending] = await Promise.all(
        ['active', 'pending'].map((state) =>
          api.request(
            `${ApiUrls.accountUsers}?${new URLSearchParams({ state, page: 1, size: 1 })}`,
            { signal },
          ),
        ),
      )
      return { active: active.total, pending: pending.total }
    },
  })
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold text-navy">
          {strings.administration}
        </h1>
        <Button asChild>
          <Link to={Urls.accessUsers}>{strings.invite}</Link>
        </Button>
      </div>
      {counts.isPending ? (
        <PageLoading title={strings.administration} />
      ) : counts.isError ? (
        <RetryableError onRetry={() => counts.refetch()}>
          {strings.unavailable}
        </RetryableError>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <Panel className="p-0 gap-0 flex flex-col [&>h2]:border-b [&>h2]:border-border [&>h2]:px-5 [&>h2]:py-4 [&>strong]:px-5 [&>strong]:pt-5 [&>p]:px-5 [&>p]:py-4 [&>a]:mx-5 [&>a]:mb-5 [&>a]:mt-auto [&>a]:self-start">
            <h2>{strings.accountsTitle}</h2>
            <strong className="text-3xl text-navy">{counts.data.active}</strong>
            <p className="text-sm text-muted-foreground">
              {strings.activeAccounts}
            </p>
            <Button variant="outline" asChild>
              <Link to={Urls.accessUsers}>{strings.manageUsers}</Link>
            </Button>
          </Panel>
          <Panel className="p-0 gap-0 flex flex-col [&>h2]:border-b [&>h2]:border-border [&>h2]:px-5 [&>h2]:py-4 [&>strong]:px-5 [&>strong]:pt-5 [&>p]:px-5 [&>p]:py-4 [&>a]:mx-5 [&>a]:mb-5 [&>a]:mt-auto [&>a]:self-start">
            <h2>{strings.invitations}</h2>
            <strong className="text-3xl text-navy">
              {counts.data.pending}
            </strong>
            <p className="text-sm text-muted-foreground">
              {strings.pendingAccounts}
            </p>
            <Button variant="outline" asChild>
              <Link to={Urls.accessUsers} search={{ state: 'pending' }}>
                {strings.viewAccounts}
              </Link>
            </Button>
          </Panel>
          <Panel className="p-0 gap-0 flex flex-col [&>h2]:border-b [&>h2]:border-border [&>h2]:px-5 [&>h2]:py-4 [&>strong]:px-5 [&>strong]:pt-5 [&>p]:px-5 [&>p]:py-4 [&>a]:mx-5 [&>a]:mb-5 [&>a]:mt-auto [&>a]:self-start">
            <h2>{strings.traceability}</h2>
            <p className="text-sm text-muted-foreground">
              {strings.auditDescription}
            </p>
            <Button className="self-end" variant="outline" asChild>
              <Link to={Urls.history}>{strings.viewHistory}</Link>
            </Button>
          </Panel>
        </div>
      )}
    </>
  )
}
function BusinessOverview({ screen, user }) {
  const { api } = useAPI()
  const client = useQueryClient()
  const search = useSearch({ strict: false })
  const navigate = useNavigate()
  const remembered =
    screen === 'execution' ? readPTASelection(user, 'execution') : null
  const rememberedProject = remembered?.project || ''
  const rememberedPta = remembered?.pta || ''
  const [projectCursor, setProjectCursor] = useState('')
  const [selectionDenied, setSelectionDenied] = useState(false)
  const [destination, setDestination] = useState(null)
  const explicitScope = Boolean(search.project || search.pta)
  const selectedProject = explicitScope
    ? search.project || ''
    : rememberedProject
  const selectedPta = explicitScope ? search.pta || '' : rememberedPta
  const projects = useQuery({
    queryKey: [ApiUrls.projects, user.id, { cursor: projectCursor }],
    queryFn: api.list(ApiUrls.projects, {
      ...(projectCursor ? { cursor: projectCursor } : {}),
    }),
    enabled: !selectionDenied,
  })
  const projectOnPage = projects.data?.find((row) => row.id === selectedProject)
  const selectedProjectKey = ['planning', user.id, 'project', selectedProject]
  const selectedProjectQuery = useQuery({
    queryKey: selectedProjectKey,
    queryFn: ({ signal }) =>
      findPlanningSelection({
        api,
        client,
        userId: user.id,
        resolverQueryKey: selectedProjectKey,
        onDenied: () => setSelectionDenied(true),
        onResolved: () => setSelectionDenied(false),
        path: '/projects/',
        id: selectedProject,
        signal,
        firstPage: projectCursor ? undefined : projects.data,
        readPage: ({ cursor, signal: pageSignal }) =>
          api.list(ApiUrls.projects, {
            ...(cursor ? { cursor } : {}),
          })({ signal: pageSignal }),
      }),
    enabled: Boolean(
      !selectionDenied && selectedProject && projects.data && !projectOnPage,
    ),
    retry: false,
  })
  const project = selectedProject
    ? projectOnPage || selectedProjectQuery.data
    : projects.data?.[0]
  const [ptaCursor, setPtaCursor] = useScopedPagination(project?.id || '', '')
  const ptas = usePTAList({
    userId: user.id,
    projectId: project?.id,
    cursor: ptaCursor,
    all: screen === 'execution',
    enabled: Boolean(!selectionDenied && project),
    onDenied: () => {},
  })
  const ptaOnPage = ptas.data?.find((row) => row.id === selectedPta)
  const selectedPtaKey = [
    'planning',
    user.id,
    'project-pta',
    project?.id,
    selectedPta,
  ]
  const selectedPtaQuery = useQuery({
    queryKey: selectedPtaKey,
    queryFn: ({ signal }) =>
      findPlanningSelection({
        api,
        client,
        userId: user.id,
        resolverQueryKey: selectedPtaKey,
        onDenied: () => setSelectionDenied(true),
        onMissing: () => setSelectionDenied(false),
        onResolved: () => setSelectionDenied(false),
        path: `/projects/${project.id}/ptas/`,
        id: selectedPta,
        signal,
        firstPage: ptaCursor ? undefined : ptas.data,
      }),
    enabled: Boolean(
      !selectionDenied && project && selectedPta && ptas.data && !ptaOnPage,
    ),
    retry: false,
  })
  const defaultYear = choosePTAYear(ptas.data?.map((row) => row.year) ?? [])
  const pta = selectedPta
    ? ptaOnPage || selectedPtaQuery.data
    : screen === 'execution'
      ? ptas.data?.find((row) => Number(row.year) === defaultYear)
      : ptas.data?.[0]
  useEffect(() => {
    if (screen !== 'execution' || !project || !pta) return
    writePTASelection(user, 'execution', { project: project.id, pta: pta.id })
    if (!search.project || !search.pta) {
      void navigate({
        to: Urls[screen],
        search: { ...search, project: project.id, pta: pta.id },
        replace: true,
      })
    }
  }, [navigate, pta, project, screen, search, user])
  const destinationPTAs = usePTAList({
    userId: user.id,
    projectId: destination?.id,
    all: true,
    enabled: Boolean(destination && !selectionDenied),
    onDenied: () => {},
  })
  useEffect(() => {
    if (!destination || !destinationPTAs.isSuccess) return
    const year = choosePTAYear(
      destinationPTAs.data.map((row) => row.year),
      destination.year,
    )
    const next = destinationPTAs.data.find((row) => Number(row.year) === year)
    void navigate({
      to: Urls[screen],
      search: {
        ...search,
        project: destination.id,
        pta: next?.id || '',
        agent: '',
      },
    }).then(() => setDestination(null))
  }, [
    destination,
    destinationPTAs.data,
    destinationPTAs.isSuccess,
    navigate,
    screen,
    search,
  ])
  const metrics = usePTADashboard({
    userId: user.id,
    ptaId: pta?.id,
    enabled: !selectionDenied && screen === 'dashboard',
  })
  const executionFilters = Object.fromEntries(
    ['q', 'state', 'agent', 'from', 'to']
      .filter((key) => search[key])
      .map((key) => [key, search[key]]),
  )
  const executionFilterKey = new URLSearchParams(executionFilters).toString()
  const [listCursor, setListCursor] = useScopedPagination(
    `${pta?.id || ''}?${executionFilterKey}`,
    '',
  )
  const change = ({
    projectCursor: nextProjectCursor,
    ptaCursor: nextPtaCursor,
    cursor,
    ...values
  }) => {
    if (nextProjectCursor !== undefined) setProjectCursor(nextProjectCursor)
    if (nextPtaCursor !== undefined) setPtaCursor(nextPtaCursor)
    if (cursor !== undefined) setListCursor(cursor)
    const nextSearch = { ...search, ...values }
    delete nextSearch.recovered
    if (screen === 'execution' && nextSearch.project && nextSearch.pta) {
      writePTASelection(user, 'execution', {
        project: nextSearch.project,
        pta: nextSearch.pta,
      })
    }
    void navigate({ to: Urls[screen], search: nextSearch })
  }
  const execution = useQuery({
    placeholderData: (previous, query) =>
      query?.queryKey[1] === user.id && query?.queryKey[3] === pta?.id
        ? previous
        : undefined,
    queryKey: [
      'execution',
      user.id,
      'list',
      pta?.id,
      listCursor,
      executionFilterKey,
    ],
    queryFn: ({ signal }) =>
      api.request(
        `${ApiUrls.ptaExecution(pta.id)}${executionFilterKey || listCursor ? '?' + new URLSearchParams({ ...executionFilters, ...(listCursor ? { cursor: listCursor } : {}) }) : ''}`,
        { signal },
      ),
    enabled: !selectionDenied && screen === 'execution' && Boolean(pta),
  })
  const selectionError = selectedProjectQuery.isError
    ? selectedProjectQuery
    : selectedPtaQuery.isError && selectedPtaQuery.error?.status !== 404
      ? selectedPtaQuery
      : null
  useEffect(() => {
    if (explicitScope || !rememberedProject) return
    const projectMissing =
      (selectedProjectQuery.isSuccess && !selectedProjectQuery.data) ||
      [403, 404].includes(selectedProjectQuery.error?.status)
    const ptaMissing =
      (selectedPtaQuery.isSuccess && !selectedPtaQuery.data) ||
      [403, 404].includes(selectedPtaQuery.error?.status)
    const ptaCollectionMissing = [403, 404].includes(ptas.error?.status)
    if (projectMissing || ptaMissing || ptaCollectionMissing) {
      clearPTASelection(user, 'execution')
      setTimeout(() => setSelectionDenied(false), 0)
      void navigate({
        to: Urls.execution,
        search: projectMissing
          ? { recovered: '1' }
          : { project: project?.id || '', recovered: '1' },
        replace: true,
      })
    }
  }, [
    explicitScope,
    navigate,
    project?.id,
    rememberedProject,
    selectedPtaQuery.error,
    selectedPtaQuery.isSuccess,
    selectedPtaQuery.data,
    ptas.error,
    selectedProjectQuery.error,
    selectedProjectQuery.isSuccess,
    selectedProjectQuery.data,
    user,
  ])
  const projectError = projects.isError ? projects : selectionError
  if (projectError)
    return (
      <RetryableError onRetry={() => void projectError.refetch()}>
        {strings.unavailable}
      </RetryableError>
    )
  if (
    projects.isPending ||
    (selectedProject && !projectOnPage && selectedProjectQuery.isFetching)
  )
    return <PageLoading title={strings[screen]} />
  if (!project)
    return screen === 'dashboard' ? (
      <EmptyDashboard />
    ) : (
      <>
        <Panel className="flex flex-wrap items-end gap-4 border-0 bg-transparent p-0">
          <label className="w-full max-w-120">
            {strings.project}
            <Select disabled value="">
              <option value="">{strings.selectProject}</option>
            </Select>
          </label>
          <label>
            {strings.pta}
            <Select disabled value="">
              <option value="">{strings.selectPta}</option>
            </Select>
          </label>
        </Panel>
        <p
          role="status"
          className="border-l-4 border-l-primary bg-white px-4 py-3 text-sm"
        >
          {strings.noProjects}
        </p>
      </>
    )
  return (
    <>
      {search.recovered === '1' && (
        <p role="status">{strings.selectionRecovered}</p>
      )}
      <Panel className="flex flex-wrap items-end gap-4 border-0 bg-transparent p-0">
        <label className="w-full max-w-120">
          {strings.project}
          <Select
            value={project.id}
            disabled={Boolean(destination)}
            onChange={(event) => {
              if (screen === 'execution') {
                setDestination({ id: event.target.value, year: pta?.year })
                return
              }
              change({
                project: event.target.value,
                ptaCursor: '',
                pta: '',
                cursor: '',
              })
            }}
          >
            {project && !projects.data.some((row) => row.id === project.id) && (
              <option value={project.id}>
                {project.reference} - {project.name}
              </option>
            )}
            {projects.data.map((row) => (
              <option key={row.id} value={row.id}>
                {row.reference} - {row.name}
              </option>
            ))}
          </Select>
        </label>
        {screen === 'execution' && (
          <>
            {' '}
            {destination && destinationPTAs.isPending && (
              <p role="status">Chargement des PTA…</p>
            )}
            {destination && destinationPTAs.isError && (
              <div className="flex items-center gap-3 pb-2">
                <RetryableError onRetry={() => destinationPTAs.refetch()}>
                  {strings.unavailable}
                </RetryableError>
                <Button variant="outline" onClick={() => setDestination(null)}>
                  {strings.cancelProjectChange}
                </Button>
              </div>
            )}
            <label className="max-w-40">
              {strings.pta}
              <Select
                value={pta?.id || ''}
                disabled={ptas.isPending || ptas.isError}
                onChange={(event) =>
                  change({ pta: event.target.value, cursor: '', agent: '' })
                }
              >
                {!pta && <option value="">{strings.selectPta}</option>}
                {pta && !ptas.data?.some((row) => row.id === pta.id) && (
                  <option value={pta.id}>{pta.year}</option>
                )}
                {ptas.data?.map((row) => (
                  <option key={row.id} value={row.id}>
                    {row.year}
                  </option>
                ))}
              </Select>
            </label>
            <p className="pb-3 text-sm text-primary">
              {project.partner_name || ''}
            </p>
          </>
        )}
        <CursorButtons
          result={projects.data}
          busy={projects.isFetching}
          path="/projects/"
          onMove={(cursor) => {
            change({
              projectCursor: cursor,
            })
          }}
        />
      </Panel>
      {ptas.isPending ||
      (selectedPta && !ptaOnPage && selectedPtaQuery.isFetching) ? (
        <PageLoading title={strings.planning} className="min-h-48" />
      ) : ptas.isError ? (
        <RetryableError onRetry={() => void ptas.refetch()}>
          {strings.unavailable}
        </RetryableError>
      ) : !pta ? (
        screen === 'dashboard' ? (
          <EmptyDashboard />
        ) : (
          <div className="grid gap-3">
            <p
              role="status"
              className="border-l-4 border-l-primary bg-white px-4 py-3 text-sm"
            >
              {selectedPta
                ? strings.selectedPtaUnavailable
                : strings.noPtaForProject}
            </p>
            {['AGENT_VERIFICATEUR', 'VALIDATEUR_DEFINITIF'].includes(
              user.role,
            ) && (
              <Link
                to={Urls.planning}
                search={{ all: '1' }}
                className="text-sm text-primary"
              >
                {strings.openPlanningToCreatePta}
              </Link>
            )}
          </div>
        )
      ) : (
        <>
          {screen === 'execution' ? (
            <>
              {execution.isPending ? (
                <PageLoading title={strings.execution} />
              ) : execution.isError ? (
                <RetryableError onRetry={() => execution.refetch()}>
                  {strings.unavailable}
                </RetryableError>
              ) : (
                <ExecutionList
                  embedded
                  result={execution.data}
                  ptaId={pta.id}
                  filters={executionFilters}
                  onFilterChange={(values) => change({ ...values, cursor: '' })}
                  onPage={(link) =>
                    change({
                      cursor: cursorFrom(
                        link,
                        ApiUrls.ptaExecution(pta.id).slice('/api/v1'.length),
                      ),
                    })
                  }
                />
              )}
            </>
          ) : (
            <>
              <Panel>
                <label className="max-w-xs">
                  {strings.pta}
                  <Select
                    value={pta.id}
                    onChange={(event) => change({ pta: event.target.value })}
                  >
                    {ptas.data.map((row) => (
                      <option key={row.id} value={row.id}>
                        {row.year}
                      </option>
                    ))}
                  </Select>
                </label>
              </Panel>
              {metrics.isPending ? (
                <PageLoading title={strings.dashboard} className="min-h-48" />
              ) : metrics.isError ? (
                <RetryableError onRetry={() => void metrics.refetch()}>
                  {strings.unavailable}
                </RetryableError>
              ) : (
                <div
                  className="grid gap-6 md:grid-cols-2"
                  aria-busy={metrics.isFetching}
                >
                  <Metric
                    title={strings.physical}
                    rate={dashboardPercentage(
                      metrics.data.physical.closed_activities,
                      metrics.data.physical.approved_activities,
                    )}
                    basis={strings.physicalBasis}
                    value={`${metrics.data.physical.closed_activities} / ${metrics.data.physical.approved_activities}`}
                  />
                  <Metric
                    title={strings.financial}
                    rate={dashboardPercentage(
                      metrics.data.financial.closed_spending,
                      metrics.data.financial.approved_allocation,
                    )}
                    basis={strings.financialBasis}
                    value={`${formatXof(metrics.data.financial.closed_spending)} / ${formatXof(metrics.data.financial.approved_allocation)}`}
                  />
                  <AttentionSummary attention={metrics.data.attention} />
                  <FinanceSummary finance={metrics.data.finance} />
                </div>
              )}
            </>
          )}
          <RefreshIndicator active={ptas.isFetching} />
          <CursorButtons
            result={ptas.data}
            busy={ptas.isFetching}
            path={`/projects/${project.id}/ptas/`}
            onMove={(cursor) => {
              change({ ptaCursor: cursor, pta: '', cursor: '' })
            }}
          />
        </>
      )}
    </>
  )
}

function AttentionSummary({ attention }) {
  return (
    <Panel
      className="col-span-full gap-0 p-0"
      aria-labelledby="dashboard-attention-title"
    >
      <div className="flex items-center justify-between gap-4 border-b border-border p-5">
        <h2 id="dashboard-attention-title">{strings.attention}</h2>
        {attention.count > attention.items.length && (
          <p className="text-xs text-muted-foreground">
            {strings.formatString(strings.attentionShown, {
              shown: attention.items.length,
              total: attention.count,
            })}
          </p>
        )}
      </div>
      {attention.items.length ? (
        <ul className="px-5">
          {attention.items.map((item) => {
            const destination = activityLocationForModule(
              item.activity_id,
              item.destination,
              item.destination === 'planning' ||
                item.action === 'review_planning'
                ? 'programming'
                : 'finance',
            )
            return (
              <li
                key={item.activity_id}
                className="flex min-h-19 flex-wrap items-center justify-between gap-4 border-b border-border py-4 last:border-0"
              >
                <div className="min-w-0">
                  <Link
                    {...destination}
                    className="font-medium text-primary hover:underline"
                  >
                    {item.name}
                  </Link>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {attentionReason(item.reason)}
                  </p>
                </div>
                <Button asChild variant="outline" size="sm">
                  <Link {...destination}>
                    {attentionAction(item.reason, item.action)}
                  </Link>
                </Button>
              </li>
            )
          })}
        </ul>
      ) : (
        <EmptyContent kind="actions" />
      )}
    </Panel>
  )
}

function attentionReason(reason) {
  return (
    {
      draft_to_complete: strings.draftToComplete,
      correction_requested: strings.correctionRequested,
      planning_prevalidation: strings.planningPrevalidation,
      planning_approval: strings.planningApproval,
      funding_prevalidation: strings.fundingPrevalidation,
      funding_approval: strings.fundingApproval,
      disbursement_prevalidation: strings.disbursementPrevalidation,
      disbursement_approval: strings.disbursementApproval,
      zero_spending_prevalidation: strings.zeroSpendingPrevalidation,
      zero_spending_approval: strings.zeroSpendingApproval,
      virement_prevalidation: strings.virementPrevalidation,
      virement_approval: strings.virementApproval,
      reversement_required: strings.reversementRequired,
    }[reason] || strings.actionRequired
  )
}

function attentionAction(reason, action) {
  return (
    {
      draft_to_complete: strings.completeActivity,
      correction_requested: strings.correctActivity,
      planning_prevalidation: strings.prevalidateActivity,
      planning_approval: strings.approveActivity,
      funding_prevalidation: strings.prevalidateFunding,
      funding_approval: strings.approveFunding,
      disbursement_prevalidation: strings.prevalidateDisbursement,
      disbursement_approval: strings.approveDisbursement,
      zero_spending_prevalidation: strings.prevalidateZeroSpending,
      zero_spending_approval: strings.approveZeroSpending,
      virement_prevalidation: strings.prevalidateVirement,
      virement_approval: strings.approveVirement,
      reversement_required: strings.declareReversement,
    }[reason] ||
    {
      review_planning: strings.reviewPlanning,
      review_finance: strings.reviewFinance,
      declare_reversement: strings.declareReversement,
    }[action] ||
    strings.consult
  )
}

function FinanceSummary({ finance }) {
  const partial = finance.recorded_tasks < finance.approved_tasks
  const values = [
    [strings.approvedBudget, dashboardMoney(finance.approved_allocation)],
    [
      `${strings.recordedSpending}${partial ? ` · ${strings.partial}` : ''}`,
      dashboardMoney(finance.recorded_spending),
      strings.formatString(strings.operationCount, {
        known: finance.recorded_tasks,
        total: finance.approved_tasks,
      }),
    ],
    [strings.closedSpending, dashboardMoney(finance.closed_spending)],
    [strings.returnDue, dashboardMoney(finance.reversement_due)],
    [strings.returnConfirmed, dashboardMoney(finance.reversement_confirmed)],
  ]
  return (
    <Panel
      className="col-span-full gap-0 p-0"
      aria-labelledby="dashboard-finance-title"
    >
      <h2 id="dashboard-finance-title" className="border-b border-border p-5">
        {strings.financeTitle}
      </h2>
      <dl className="grid gap-6 p-5 sm:grid-cols-2 lg:grid-cols-5">
        {values.map(([label, value, detail]) => (
          <div key={label}>
            <dt className="text-[0.8125rem] text-muted-foreground">{label}</dt>
            <dd className="mt-2 text-base font-semibold">{value}</dd>
            {detail && (
              <dd className="mt-1 text-xs text-muted-foreground">{detail}</dd>
            )}
          </div>
        ))}
      </dl>
    </Panel>
  )
}

function dashboardMoney(value) {
  return value === null || value === undefined
    ? strings.notEntered
    : formatXof(value)
}
function Metric({ title, rate, basis, value }) {
  return (
    <Panel>
      <h2>{title}</h2>
      <strong className="text-3xl font-semibold text-navy">{rate}</strong>
      <div className="text-sm">
        <p className="text-muted-foreground">{basis}</p>
        <p className="mt-2 font-medium">{value}</p>
      </div>
    </Panel>
  )
}

function dashboardPercentage(value, total) {
  return String(total) === '0' ? '0 %' : formatPercentage(value, total)
}
function CursorButtons({ result, path, onMove, busy }) {
  return (
    <Pagination
      label={strings.projects}
      className="justify-end"
      canPrevious={Boolean(result?.previous)}
      canNext={Boolean(result?.next)}
      busy={busy}
      onPrevious={() => onMove(cursorFrom(result.previous, path))}
      onNext={() => onMove(cursorFrom(result.next, path))}
      previousLabel={strings.previous}
      nextLabel={strings.next}
    />
  )
}

function EmptyDashboard() {
  return (
    <>
      <div className="grid gap-6 md:grid-cols-2">
        <Metric
          title={strings.physical}
          rate="0 %"
          basis={strings.emptyPhysical}
        />
        <Metric
          title={strings.financial}
          rate="0 %"
          basis={strings.emptyFinancial}
        />
      </div>
      <Panel className="p-0 gap-0">
        <h2 className="border-b border-border p-5">{strings.attention}</h2>
        <EmptyContent kind="actions" />
      </Panel>
      <Panel className="p-0 gap-0">
        <h2 className="border-b border-border p-5">{strings.financeTitle}</h2>
        <dl className="grid gap-6 p-5 sm:grid-cols-2 lg:grid-cols-5">
          {[
            [strings.approvedBudget, '0 F CFA'],
            [strings.recordedSpending, strings.notEntered],
            [strings.closedSpending, '0 F CFA'],
            [strings.returnDue, strings.notEntered],
            [strings.returnConfirmed, strings.notEntered],
          ].map(([label, value]) => (
            <div key={label}>
              <dt className="text-[0.8125rem] text-muted-foreground">
                {label}
              </dt>
              <dd className="mt-2 text-base font-semibold">{value}</dd>
            </div>
          ))}
        </dl>
      </Panel>
    </>
  )
}
