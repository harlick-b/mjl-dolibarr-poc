import { Urls } from '@/data/Urls'
import { ApiUrls } from '@/data/ApiUrls'
import { useProjects } from '@/hooks/useProjects'
import { useTaskCategories } from '@/hooks/useTaskCategories'
import { useActivity } from '@/hooks/useActivity'
import { usePTAActivities } from '@/hooks/usePTAActivities'
import {
  activityHistoryPath,
  useActivityHistory,
} from '@/hooks/useActivityHistory'
import { strings as ptaStrings } from '@/locales/fr/PTAModal'
import useGetUser from '@/hooks/useGetUser'
import { authorization } from '@/helpers/userRoles'
import {
  PageLoading,
  LoadingPlaceholder,
} from '@/components/shared/PageLoading'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Link,
  useLocation,
  useNavigate,
  useParams,
  useSearch,
} from '@tanstack/react-router'
import { Helmet } from 'react-helmet-async'
import { appTitle } from '@/data/Branding'
import { toast } from 'sonner'
import { strings } from '@/locales/fr/PlanningView'
import { strings as common } from '@/locales/fr/common'
import useAPI from '@/hooks/useAPI'
import { Button } from '@/components/ui/button'
import { RetryableError } from '@/components/shared/RetryableError'
import { AccessDeniedState } from '@/components/shared/AccessDeniedState'
import { ActivityForm } from '../components/ActivityForm'
import { Breadcrumbs } from '@/components/shared/Breadcrumbs'
import { cursorFrom } from '@/helpers/pagination'
import { deliverBlobDownload } from '@/helpers/download'
import { useScopedPagination } from '@/hooks/useScopedPagination'
import { clearPTASelection } from '@/helpers/pta-selection'
import {
  activityLocation,
  activityRoute,
  activitySection,
  activitySource,
} from '@/helpers/activity-navigation'

import { ActivityDetail } from './sections/ActivityDetail'
import { PTA } from './sections/PTA'
import { Projects } from './sections/Projects'
import { activityDocumentsPath, planningQuery } from './sections/planning-utils'
import {
  planningSuccessMessage,
  workflowActivityId,
} from './sections/planning-workflow'

export { ActivityForm } from '../components/ActivityForm'
export { ActivityDocuments } from './sections/ActivityDocuments'

const labels = {
  projects: strings.projects,
  pta: strings.annualPlan,
  activityNew: strings.newActivity,
  activity: strings.activityDetail,
}

export function PlanningView({ screen }) {
  const params = useParams({ strict: false })
  const search = useSearch({ strict: false })
  const session = useGetUser()
  const navigate = useNavigate()
  if (session.isPending) return <PlanningLoading screen={screen} />
  const capability =
    screen === 'projects'
      ? 'projectCatalogue'
      : screen === 'pta'
        ? 'ptaCatalogue'
        : 'business'
  if (!authorization(session.data).can(capability))
    return <AccessDeniedState role={session.data?.user?.role} />
  return (
    <Workspace
      key={`${screen}:${params.activityId || params.projectId || ''}:${params.year || ''}`}
      screen={screen}
      session={session.data}
      onContextDenied={() => {
        if (screen === 'pta' && search.restored === '1') {
          clearPTASelection(session.data.user, 'planning')
          void navigate({
            to: Urls.planning,
            search: { all: '1' },
            replace: true,
          })
        }
      }}
      onDenied={() => {}}
    />
  )
}

function Workspace({ screen, session, onDenied, onContextDenied }) {
  const { api } = useAPI()
  const client = useQueryClient()
  const params = useParams({ strict: false })
  const search = useSearch({ strict: false })
  const location = useLocation()
  const requestedSection = activitySection(location.hash)
  const source = activitySource(location.pathname)
  const navigate = useNavigate()
  const user = session.user
  const canReadActivities = authorization(session).can('business')
  const [error, setError] = useState('')
  const [workflowReconciliation, setWorkflowReconciliation] = useState(null)
  const [cursors, setCursors] = useState({
    project: '',
    type: '',
    revision: '',
    document: '',
  })
  const setCursor = (key, link, path) =>
    setCursors((current) => ({
      ...current,
      [key]: link ? cursorFrom(link, path) : '',
    }))
  const authGeneration = useRef(0)
  const mutationController = useRef(null)
  const exportController = useRef(null)
  const denyWorkspace = useCallback(() => {
    authGeneration.current += 1
    mutationController.current?.abort()
    exportController.current?.abort()
    onDenied()
  }, [onDenied])
  useEffect(
    () => () => {
      authGeneration.current += 1
      mutationController.current?.abort()
      exportController.current?.abort()
    },
    [],
  )
  const mutation = useMutation({
    retry: false,
    networkMode: 'always',
    meta: { localError: true },
    mutationFn: async ({ path, resource, resourceId, body, method }) => {
      const generation = authGeneration.current
      const controller = new AbortController()
      mutationController.current = controller
      const result = resource
        ? (
            await (method === 'PATCH'
              ? api.patch(resource, body, resourceId, {
                  csrf: session.csrf,
                  signal: controller.signal,
                })
              : method === 'PUT'
                ? api.replace(resource, body, {
                    csrf: session.csrf,
                    signal: controller.signal,
                  })
                : api.create(resource, body, {
                    csrf: session.csrf,
                    signal: controller.signal,
                  }))
          ).data
        : await api.request(`/api/v1${path}`, {
            body,
            method,
            csrf: session.csrf,
            signal: controller.signal,
          })
      if (generation !== authGeneration.current)
        throw new DOMException('Stale authorization', 'AbortError')
      return result
    },
    onError: async (problem, variables) => {
      if (problem.name === 'AbortError') return
      if (problem.status === 401) denyWorkspace()
      const uncertain =
        problem.code === 'activity_assignment_required' ||
        problem.status === 409 ||
        ['network', 'malformed'].includes(problem.kind)
      const activityId = workflowActivityId(variables.path)
      if (uncertain && activityId) {
        setWorkflowReconciliation({
          activityId,
          activityUpdatedAt: activity.dataUpdatedAt,
          revisionsUpdatedAt: revisions.dataUpdatedAt,
        })
      }
      if (uncertain) {
        await Promise.all([
          client.invalidateQueries({ queryKey: ['planning', user.id] }),
          ...(activityId
            ? [client.invalidateQueries({ queryKey: ['access'] })]
            : []),
        ])
      }
      if (!variables.formError)
        setError(
          problem.code === 'activity_assignment_required'
            ? strings.assignmentRequired
            : problem.code === 'pta_required'
              ? problem.message?.includes('PTA ')
                ? problem.message
                : ptaStrings.required
              : problem.message,
        )
    },
    onSuccess: async (_result, variables) => {
      await client.invalidateQueries({ queryKey: ['audit-history'] })
      setError('')
      await Promise.all([
        client.invalidateQueries({ queryKey: ['planning', user.id] }),
        client.invalidateQueries({ queryKey: ['execution', user.id] }),
        client.invalidateQueries({
          queryKey: [ApiUrls.notifications, user.id],
        }),
        ...(workflowActivityId(variables.path)
          ? [client.invalidateQueries({ queryKey: ['access'] })]
          : []),
      ])
      if (!variables.silentSuccess)
        toast.success(planningSuccessMessage(variables))
    },
  })
  const annualExport = useMutation({
    retry: false,
    networkMode: 'always',
    meta: { localError: true },
    mutationFn: async ({ ptaId, format }) => {
      const generation = authGeneration.current
      const controller = new AbortController()
      exportController.current = controller
      const { blob, filename } = await api.download(
        ApiUrls.annualPTAExports(ptaId),
        {
          method: 'POST',
          csrf: session.csrf,
          body: { format },
          signal: controller.signal,
        },
      )
      if (generation !== authGeneration.current)
        throw new DOMException('Stale authorization', 'AbortError')
      deliverBlobDownload({ blob, filename })
    },
    onError: (problem) => {
      if (problem.name === 'AbortError') return
      if (problem.status === 401) denyWorkspace()
      setError(
        problem.code === 'activity_assignment_required'
          ? strings.assignmentRequired
          : problem.message,
      )
    },
    onSuccess: async () => {
      setError('')
      await client.invalidateQueries({ queryKey: ['audit-history'] })
      toast.success(strings.ptaExported)
    },
  })
  const projectResource = useProjects({
    userId: user.id,
    csrf: session.csrf,
    cursor: cursors.project,
    enabled: ['projects', 'pta'].includes(screen),
    onDenied: denyWorkspace,
    onError: (problem) => setError(problem.message),
    onSuccess: () => setError(''),
  })
  const projects = projectResource.query
  const reviewerOptions = useQuery({
    queryKey: [ApiUrls.projectReviewerOptions, user.id],
    queryFn: () => api.request(ApiUrls.projectReviewerOptions),
    retry: false,
    enabled:
      screen === 'projects' &&
      (authorization(session).can('projectManagement') ||
        session?.user?.permissions?.includes('project.edit')),
  })
  const projectId = params.projectId
  const year = Number(params.year)
  const redirectToPta =
    screen === 'activityNew' &&
    (!authorization(session).can('planningEdit') ||
      !authorization(session).can('activityCreate'))
  useEffect(() => {
    if (!redirectToPta) return
    void navigate({
      to: Urls.pta,
      params: { projectId, year: String(year) },
      replace: true,
    })
  }, [navigate, redirectToPta, projectId, year])
  const denyPtaContext = useCallback(() => {
    denyWorkspace()
    // Keep the failing observer alive to publish the denied state.
    const otherPlanning = {
      queryKey: ['planning', user.id],
      predicate: (query) =>
        JSON.stringify(query.queryKey) !==
        JSON.stringify(['planning', user.id, 'pta', projectId, year]),
    }
    void client.cancelQueries(otherPlanning)
    client.removeQueries(otherPlanning)
    void client.cancelQueries({ queryKey: [ApiUrls.ptas, user.id] })
    client.removeQueries({ queryKey: [ApiUrls.ptas, user.id] })
    onContextDenied()
  }, [denyWorkspace, client, user.id, projectId, year, onContextDenied])
  const context = useQuery({
    queryKey: ['planning', user.id, 'pta', projectId, year],
    queryFn: (queryContext) =>
      planningQuery(
        api,
        user.id,
        ['pta', projectId, year],
        `/projects/${projectId}/ptas/${year}/`,
        screen === 'pta' ? denyPtaContext : onDenied,
      ).queryFn(queryContext),
    retry: false,
    enabled:
      ['pta', 'activityNew'].includes(screen) && Boolean(projectId && year),
  })
  useEffect(() => {
    if (
      screen !== 'pta' ||
      search.restored !== '1' ||
      !context.isSuccess ||
      !context.data ||
      context.data.pta
    )
      return
    clearPTASelection(user, 'planning')
    void navigate({ to: Urls.planning, search: { all: '1' }, replace: true })
  }, [context.data, context.isSuccess, navigate, screen, search.restored, user])
  useEffect(() => {
    if (screen !== 'pta' || search.restored !== '1' || !context.data?.pta)
      return
    void navigate({
      to: Urls.pta,
      params: { projectId, year: String(year) },
      search: { ...search, restored: undefined },
      replace: true,
    })
  }, [context.data?.pta, navigate, projectId, screen, search, year])
  const activity = useActivity({
    userId: user.id,
    activityId: params.activityId,
    enabled: Boolean(params.activityId),
    onDenied,
  })
  const historyActive =
    screen === 'activity' &&
    Boolean(params.activityId) &&
    requestedSection === 'history' &&
    (!Array.isArray(user.permissions) ||
      user.permissions.includes('history.activity_read'))
  const revisions = useActivityHistory({
    userId: user.id,
    activityId: params.activityId,
    cursor: cursors.revision,
    enabled: historyActive,
    onDenied,
  })
  const reconciliationBlocked = Boolean(
    workflowReconciliation &&
    (activity.data?.id !== workflowReconciliation.activityId ||
      activity.isFetching ||
      activity.isError ||
      activity.dataUpdatedAt <= workflowReconciliation.activityUpdatedAt ||
      (historyActive &&
        (revisions.isFetching ||
          revisions.isError ||
          revisions.dataUpdatedAt <=
            workflowReconciliation.revisionsUpdatedAt))),
  )
  const canonicalActivityRoute = activity.data
    ? activityRoute(activity.data)
    : null
  const currentActivityRoute =
    source === 'execution'
      ? Urls.executionActivity
      : source === 'planning'
        ? Urls.planningActivity
        : null
  const canonicalSection =
    activity.data?.approved_revision_id ||
    !['realization', 'finance'].includes(requestedSection)
      ? requestedSection
      : 'programming'
  const activityRouteMismatch = Boolean(
    screen === 'activity' &&
    canonicalActivityRoute &&
    currentActivityRoute &&
    canonicalActivityRoute !== currentActivityRoute,
  )
  useEffect(() => {
    if (!activityRouteMismatch || !activity.data) return
    void navigate({
      ...activityLocation(activity.data, canonicalSection),
      replace: true,
    })
  }, [activity.data, activityRouteMismatch, canonicalSection, navigate])
  const calendarView = search.view === 'calendar'
  const reviewFirst = authorization(session).can('reviewFirst')
  const reviewFinal = authorization(session).can('reviewFinal')
  const reviewerState =
    reviewFirst && !reviewFinal
      ? 'submitted'
      : reviewFinal && !reviewFirst
        ? 'prevalidated'
        : ''
  const reviewMine = Boolean(
    (reviewFirst || reviewFinal) && search.review === 'mine' && !search.state,
  )
  const effectiveState = reviewMine ? reviewerState : search.state
  const effectiveAgent = search.agent
  const displayedActivityFilters = {
    ...search,
    state: search.state || '',
    review: reviewMine ? 'mine' : '',
    agent: search.agent || '',
  }
  const activityPageScope = new URLSearchParams({
    pta: context.data?.pta?.id || '',
    q: search.q || '',
    state: effectiveState || '',
    review: reviewMine ? 'mine' : '',
    agent: effectiveAgent || '',
    from: search.from || '',
    to: search.to || '',
  }).toString()
  const [activityCursor, setActivityCursor] = useScopedPagination(
    activityPageScope,
    '',
  )
  const list = usePTAActivities({
    userId: user.id,
    ptaId: context.data?.pta?.id,
    cursor: activityCursor,
    q: search.q,
    state: effectiveState,
    reviewMine,
    agent: effectiveAgent,
    from: search.from,
    to: search.to,
    calendar: calendarView,
    enabled: screen === 'pta' && canReadActivities,
    onDenied,
  })
  const taskCategories = useTaskCategories({
    userId: user.id,
    csrf: session.csrf,
    cursor: cursors.type,
    enabled: screen === 'activityNew' && !redirectToPta,
    onDenied,
  })
  const types = taskCategories.query
  const planningQueries =
    screen === 'projects'
      ? [projects]
      : screen === 'pta'
        ? [
            projects,
            context,
            ...(context.data?.pta?.id && canReadActivities ? [list] : []),
          ]
        : screen === 'activityNew'
          ? [types, context]
          : [activity, ...(historyActive ? [revisions] : [])]
  const loading = planningQueries.some(
    (query) => query.isFetching && query.fetchStatus !== 'idle',
  )
  const primaryPending =
    (screen === 'projects' && projects.isPending) ||
    (screen === 'pta' &&
      (projects.isPending ||
        context.isPending ||
        (canReadActivities &&
          Boolean(context.data?.pta?.id) &&
          list.isPending))) ||
    (screen === 'activityNew' && context.isPending) ||
    (screen === 'activity' && activity.isPending)
  const submitProject = (
    event,
    supervisorIds = [],
    supervisorRecipientId = null,
  ) => {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    return projectResource
      .create({
        name: data.get('name'),
        partner_id: data.get('partner_id'),
        supervisor_ids: supervisorIds,
        supervisor_recipient_id: supervisorRecipientId,
      })
      .then((result) => {
        toast.success(strings.projectCreated)
        return result
      })
  }
  const failedQueries = planningQueries.filter((query) => query.isError)
  const retryFailed = () =>
    void Promise.all(failedQueries.map((query) => query.refetch()))
  const primaryQueries =
    screen === 'projects'
      ? [projects]
      : screen === 'pta'
        ? [
            projects,
            context,
            ...(context.data?.pta?.id && canReadActivities ? [list] : []),
          ]
        : screen === 'activityNew'
          ? [context]
          : [activity, ...(historyActive ? [revisions] : [])]
  if (
    screen === 'pta' &&
    context.isError &&
    [403, 404].includes(context.error?.status)
  )
    return <AccessDeniedState role={user.role} />
  if (
    primaryQueries.some(
      (query) =>
        query.isError &&
        (!query.data || [403, 404].includes(query.error?.status)),
    )
  )
    return (
      <RetryableError page onRetry={retryFailed}>
        {strings.unavailablePlanning}
      </RetryableError>
    )
  if (primaryPending) return <PageLoading title={labels[screen]} />
  if (redirectToPta) return <PageLoading title={strings.annualPlan} />

  if (
    screen === 'activityNew' &&
    !context.data?.allowed_actions.includes('create_activity')
  )
    return (
      <p
        role="status"
        className="w-fit max-w-3xl border-l-4 border-l-primary bg-white px-4 py-3 text-sm"
      >
        {ptaStrings.required}
      </p>
    )
  return (
    <section
      data-ui="planning-stack"
      className="grid gap-6"
      aria-busy={loading}
    >
      <Helmet>
        <title>{appTitle(labels[screen])}</title>
      </Helmet>
      {failedQueries.length > 0 && (
        <RetryableError onRetry={retryFailed}>
          {strings.unavailablePlanning}
        </RetryableError>
      )}
      {error && (
        <p role="alert" className="border-l-4 border-l-danger p-3 bg-white">
          {error}
        </p>
      )}
      {screen === 'projects' && (
        <Projects
          result={projects.data}
          canCreate={authorization(session).can('projectManagement')}
          onSubmit={submitProject}
          onProjectPage={(link) => setCursor('project', link, '/projects/')}
          onEdit={(
            row,
            name,
            expectedVersion,
            supervisorId,
            validatorRecipientId,
            reviewerVersion,
            supervisorIds,
            supervisorRecipientId,
          ) =>
            projectResource
              .update(row.id, {
                action: 'edit',
                name,
                expected_version: expectedVersion,
                ...(reviewerVersion !== null
                  ? {
                      supervisor_ids: supervisorIds,
                      supervisor_recipient_id: supervisorRecipientId,
                      expected_reviewer_version: reviewerVersion,
                      ...(validatorRecipientId !== undefined
                        ? { validator_recipient_id: validatorRecipientId }
                        : {}),
                    }
                  : {}),
              })
              .then((result) => {
                toast.success(strings.projectUpdated)
                if (reviewerOptions.data) {
                  void client.invalidateQueries({
                    queryKey: [ApiUrls.projectReviewerOptions, user.id],
                  })
                }
                return result
              })
          }
          reviewerChoices={reviewerOptions.data}
          reviewerLoading={reviewerOptions.isPending}
          reviewerError={reviewerOptions.isError}
          onRetryReviewers={() => void reviewerOptions.refetch()}
          onDenied={denyWorkspace}
          onClose={(row) =>
            projectResource
              .update(row.id, {
                expected_version: row.version,
                action: 'close',
              })
              .then((result) => {
                toast.success(strings.projectClosed)
                return result
              })
          }
        />
      )}
      {screen === 'pta' && (
        <PTA
          canReadActivities={canReadActivities}
          activityFilters={displayedActivityFilters}
          reviewLabel={
            reviewMine
              ? !reviewerState
                ? strings.reviewCount
                : reviewerState === 'submitted'
                  ? strings.awaitingPrevalidation
                  : strings.awaitingFinalValidation
              : ''
          }
          onDenied={denyWorkspace}
          onProjectPage={(link) => setCursor('project', link, '/projects/')}
          onActivityPage={(link) =>
            setActivityCursor(
              cursorFrom(link, `/ptas/${context.data?.pta?.id}/activities/`),
            )
          }
          resetActivityPage={() => setActivityCursor('')}
          projects={projects}
          context={context.data}
          result={list.data}
          navigate={navigate}
          exportPending={annualExport.isPending}
          onExport={(format) =>
            annualExport.mutate({ ptaId: context.data?.pta?.id, format })
          }
        />
      )}
      {screen === 'activityNew' && (
        <div className="grid gap-6 [&:has(.activity-task-editor)>header]:hidden [&:has(.activity-task-editor)>nav]:hidden">
          <Breadcrumbs
            label={strings.breadcrumb}
            items={[
              { label: strings.planningIndex, to: Urls.planning },
              {
                label: `PTA ${year}`,
                to: Urls.pta,
                params: { projectId, year: String(year) },
              },
              { label: strings.newActivity },
            ]}
          />
          <header className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h1 className="text-2xl font-semibold text-navy">
                {strings.addActivityToPta}
              </h1>
              <dl className="mt-2 grid gap-1 text-sm text-muted-foreground">
                <div>
                  <dt className="sr-only">{strings.projectLabel}</dt>
                  <dd>{context.data?.project.name}</dd>
                </div>
                <div>
                  <dt className="sr-only">{strings.ptaYear}</dt>
                  <dd>PTA {year}</dd>
                </div>
              </dl>
            </div>
            <Button asChild variant="outline">
              <Link to={Urls.pta} params={{ projectId, year: String(year) }}>
                {strings.cancel}
              </Link>
            </Button>
          </header>
          <ActivityForm
            year={context.data?.year}
            projectId={projectId}
            onCreateType={
              authorization(session).can('categoryCreate')
                ? taskCategories.create
                : undefined
            }
            types={types.data || []}
            typeResult={types.data}
            onTypePage={(link) => setCursor('type', link, '/task-categories/')}
            pending={mutation.isPending || taskCategories.isCreating}
            optionsUnavailable={
              types.isFetching || !types.data || types.isError
            }
            onSubmit={async (body, intent, file, savedActivityId) => {
              const row = await mutation.mutateAsync({
                path: savedActivityId
                  ? `/activities/${savedActivityId}/`
                  : `/projects/${projectId}/ptas/${year}/activities/`,
                resource: savedActivityId
                  ? ApiUrls.activities
                  : ApiUrls.activityCreation(projectId, year),
                resourceId: savedActivityId,
                method: savedActivityId ? 'PATCH' : undefined,
                formError: true,
                body,
                silentSuccess: intent === 'submit',
              })
              if (file) {
                try {
                  await api.request(ApiUrls.activityDocuments(row.id), {
                    method: 'POST',
                    csrf: session.csrf,
                    rawBody: file,
                    headers: {
                      'Content-Type': file.type,
                      'X-File-Name': file.name,
                    },
                  })
                } catch {
                  toast.error(strings.draftSavedUploadFailed)
                  await navigate({
                    ...activityLocation(row),
                  })
                  return
                }
              }
              if (intent === 'submit') {
                try {
                  await mutation.mutateAsync({
                    path: `/activities/${row.id}/submissions/`,
                    resource: ApiUrls.activitySubmissions(row.id),
                    formError: true,
                    body: { expected_version: row.version },
                  })
                } catch (error) {
                  error.savedActivity = row
                  error.fileSaved = Boolean(file)
                  throw error
                }
                await navigate({ ...activityLocation(row) })
                return
              }
              await navigate({
                ...activityLocation(row),
              })
            }}
          />
        </div>
      )}
      {screen === 'activity' && (!activity.data || activityRouteMismatch) && (
        <LoadingPlaceholder
          label={strings.formatString(common.pageLoading, {
            page: strings.activityDetail,
          })}
          variant="detail"
        />
      )}
      {screen === 'activity' && activity.data && !activityRouteMismatch && (
        <ActivityDetail
          item={activity.data}
          user={user}
          csrf={session.csrf}
          documentCursor={cursors.document}
          mutation={mutation}
          mutationBlocked={mutation.isPending || reconciliationBlocked}
          revisions={revisions.data}
          historyLoading={historyActive && revisions.isFetching}
          historyFailed={historyActive && revisions.isError && !revisions.data}
          section={requestedSection}
          source={source}
          onDenied={denyWorkspace}
          onDocumentPage={(link) =>
            setCursor('document', link, activityDocumentsPath(activity.data.id))
          }
          onHistoryPage={(link) =>
            setCursor('revision', link, activityHistoryPath(activity.data.id))
          }
        />
      )}
    </section>
  )
}

export function PlanningLoading({ screen }) {
  return (
    <PageLoading
      title={labels[screen]}
      variant={
        screen === 'activityNew'
          ? 'form'
          : ['pta', 'activity'].includes(screen)
            ? 'detail'
            : 'table'
      }
    />
  )
}
