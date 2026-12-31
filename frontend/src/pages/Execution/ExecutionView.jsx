import useGetUser from '@/hooks/useGetUser'
import { authorization } from '@/helpers/userRoles'
import {
  PageLoading,
  RefreshIndicator,
  LoadingPlaceholder,
} from '@/components/shared/PageLoading'
import { strings } from '@/locales/fr/ExecutionView'
import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useParams, useSearch } from '@tanstack/react-router'
import { toast } from 'sonner'
import { cursorFrom } from '@/helpers/pagination'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'
import { RetryableError } from '@/components/shared/RetryableError'
import { AccessDeniedState } from '@/components/shared/AccessDeniedState'
import { useScopedPagination } from '@/hooks/useScopedPagination'
import { ExecutionList } from './sections/ExecutionList'
import { ExecutionDetail } from './sections/ExecutionDetail'
import { useReversementEvidenceUpload } from './useReversementEvidenceUpload'
import {
  cursorPath,
  cursorResourcePath,
  executionQuery,
} from './sections/execution-utils'

export { ExecutionList } from './sections/ExecutionList'

export function ExecutionView({
  screen,
  embedded = false,
  section = 'combined',
}) {
  const session = useGetUser()
  const params = useParams({ strict: false })
  if (session.isPending) return <ExecutionLoading screen={screen} />
  if (!authorization(session.data).can('execution'))
    return <AccessDeniedState role={session.data?.user?.role} />
  return (
    <ExecutionWorkspace
      key={`${session.data.user.id}:${screen}:${params.activityId || params.ptaId || ''}`}
      screen={screen}
      embedded={embedded}
      section={section}
      session={session.data}
      onDenied={() => {}}
    />
  )
}

function ExecutionWorkspace({
  screen,
  session,
  onDenied,
  embedded = false,
  section: requestedSection = 'combined',
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const params = useParams({ strict: false })
  const search = useSearch({ strict: false })
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [reversementFile, setReversementFile] = useState(null)
  const [reversementUploadError, setReversementUploadError] = useState(null)
  const [cursors, setCursors] = useState({
    funding: '',
    finance: '',
    zeroSpending: '',
    virement: '',
    reversement: '',
  })
  const moveCursor = (key, link, path) =>
    setCursors((current) => ({
      ...current,
      [key]: cursorFrom(link, path),
    }))
  const canReadFinance =
    !Array.isArray(session.user.permissions) ||
    session.user.permissions.includes('finance.read')
  const section =
    Array.isArray(session.user.permissions) &&
    !session.user.permissions.includes('execution.read')
      ? 'finance'
      : requestedSection
  const financeSection = canReadFinance && section !== 'realization'
  const generation = useRef(0)
  const controller = useRef(null)
  const reversementUpload = useReversementEvidenceUpload({
    api,
    activityId: params.activityId,
    csrf: session.csrf,
    userId: session.user.id,
    generation,
  })
  const detail = useQuery({
    ...executionQuery(
      api,
      session.user.id,
      ['activity', params.activityId],
      ApiUrls.activityExecution(params.activityId),
      onDenied,
    ),
    enabled: screen === 'detail' && Boolean(params.activityId),
  })
  const virementRequestId = detail.data?.virement_context?.current_request_id
  const funding = useQuery({
    ...executionQuery(
      api,
      session.user.id,
      ['funding', params.activityId, cursors.funding],
      cursorPath(
        ApiUrls.activityFundingRequests(params.activityId),
        cursors.funding,
      ),
      onDenied,
    ),
    enabled:
      financeSection && screen === 'detail' && Boolean(params.activityId),
  })
  const reversementRequests = useQuery({
    ...executionQuery(
      api,
      session.user.id,
      ['reversement-requests', params.activityId],
      ApiUrls.activityReversementRequests(params.activityId),
      onDenied,
    ),
    enabled:
      financeSection && screen === 'detail' && Boolean(params.activityId),
  })
  const finance = useQuery({
    ...executionQuery(
      api,
      session.user.id,
      [
        'finance',
        params.activityId,
        financeSection ? cursors.finance : undefined,
      ],
      cursorPath(
        ApiUrls.activityDisbursements(params.activityId),
        financeSection ? cursors.finance : undefined,
      ),
      onDenied,
    ),
    enabled:
      canReadFinance && screen === 'detail' && Boolean(params.activityId),
  })
  const zeroSpending = useQuery({
    ...executionQuery(
      api,
      session.user.id,
      [
        'zero-spending',
        params.activityId,
        financeSection ? cursors.zeroSpending : undefined,
      ],
      cursorPath(
        ApiUrls.activityZeroSpending(params.activityId),
        financeSection ? cursors.zeroSpending : undefined,
      ),
      onDenied,
    ),
    enabled:
      canReadFinance &&
      screen === 'detail' &&
      Boolean(params.activityId) &&
      (financeSection || section === 'realization'),
  })
  const virements = useQuery({
    ...executionQuery(
      api,
      session.user.id,
      ['virements', params.activityId, cursors.virement],
      cursorPath(
        ApiUrls.activityVirements(params.activityId),
        cursors.virement,
      ),
      onDenied,
    ),
    enabled:
      financeSection && screen === 'detail' && Boolean(params.activityId),
  })
  const selectedVirement = useQuery({
    ...executionQuery(
      api,
      session.user.id,
      ['virement-detail', params.activityId, virementRequestId],
      ApiUrls.activityVirement(params.activityId, virementRequestId),
      onDenied,
    ),
    enabled:
      financeSection &&
      screen === 'detail' &&
      Boolean(params.activityId) &&
      Boolean(virementRequestId),
  })
  const reversementRequestId =
    selectedVirement.data?.reversement?.current_declaration?.request_id ||
    virementRequestId
  const reversementHistory = useQuery({
    ...executionQuery(
      api,
      session.user.id,
      [
        'reversement-history',
        params.activityId,
        reversementRequestId,
        cursors.reversement,
      ],
      cursorPath(
        ApiUrls.activityReversementHistory(
          params.activityId,
          reversementRequestId,
        ),
        cursors.reversement,
      ),
      onDenied,
    ),
    enabled:
      financeSection &&
      screen === 'detail' &&
      Boolean(params.activityId) &&
      Boolean(reversementRequestId) &&
      Boolean(selectedVirement.data?.reversement),
  })
  const filters = Object.fromEntries(
    ['q', 'state', 'agent', 'from', 'to']
      .filter((key) => search[key])
      .map((key) => [key, search[key]]),
  )
  const listScope = `${params.ptaId || ''}?${new URLSearchParams(filters)}`
  const [listCursor, setListCursor] = useScopedPagination(listScope, '')
  const listParams = new URLSearchParams({
    ...filters,
    ...(listCursor ? { cursor: listCursor } : {}),
  }).toString()
  const listPath = params.ptaId ? ApiUrls.ptaExecution(params.ptaId) : ''
  const listCursorPath = listPath.slice('/api/v1'.length)
  const list = useQuery({
    ...executionQuery(
      api,
      session.user.id,
      ['list', params.ptaId, listParams],
      `${listPath}${listParams ? '?' + listParams : ''}`,
      onDenied,
    ),
    enabled: screen === 'list' && Boolean(params.ptaId),
  })
  useEffect(
    () => () => {
      generation.current += 1
      controller.current?.abort()
    },
    [],
  )
  const mutation = useMutation({
    retry: false,
    networkMode: 'always',
    meta: { localError: true },
    mutationFn: async ({ taskId, subtaskId, body }) => {
      const activeGeneration = generation.current
      const requestController = new AbortController()
      controller.current = requestController
      const result = await api.request(
        subtaskId
          ? ApiUrls.activitySubtaskExecution(
              params.activityId,
              taskId,
              subtaskId,
            )
          : ApiUrls.activityTaskExecution(params.activityId, taskId),
        {
          method: 'PATCH',
          body,
          csrf: session.csrf,
          signal: requestController.signal,
        },
      )
      if (activeGeneration !== generation.current)
        throw new DOMException('Stale authorization', 'AbortError')
      return result
    },
    onSuccess: async (result) => {
      client.setQueryData(
        ['execution', session.user.id, 'activity', params.activityId],
        result,
      )
      await Promise.all([
        client.invalidateQueries({
          queryKey: [
            'execution',
            session.user.id,
            'history',
            params.activityId,
          ],
        }),
        client.invalidateQueries({
          queryKey: ['execution', session.user.id, 'list'],
        }),
        client.invalidateQueries({
          queryKey: [
            'execution',
            session.user.id,
            'funding',
            params.activityId,
          ],
        }),
        client.invalidateQueries({ queryKey: ['planning', session.user.id] }),
        client.invalidateQueries({ queryKey: ['audit-history'] }),
      ])
      setError('')
      toast.success(strings.executionSaved)
    },
    onError: async (problem) => {
      if (problem.name === 'AbortError') return
      if (problem.status === 401) onDenied()
      if (
        problem.code === 'activity_assignment_required' ||
        problem.status === 409 ||
        ['network', 'malformed'].includes(problem.kind)
      )
        await Promise.all([
          client.invalidateQueries({
            queryKey: ['execution', session.user.id],
          }),
          client.invalidateQueries({
            queryKey: ['planning', session.user.id],
          }),
        ])
      setError(
        problem.code === 'activity_assignment_required'
          ? strings.assignmentRequired
          : problem.message,
      )
    },
  })
  const financeMutation = useMutation({
    retry: false,
    networkMode: 'always',
    meta: { localError: true },
    mutationFn: async ({ path, body, rawBody, headers }) => {
      const activeGeneration = generation.current
      const requestController = new AbortController()
      controller.current = requestController
      const result = await api.request(
        path.startsWith('/api/v1/')
          ? path
          : `/api/v1/activities/${params.activityId}${path}`,
        {
          method: 'POST',
          body,
          rawBody,
          headers,
          csrf: session.csrf,
          signal: requestController.signal,
        },
      )
      if (activeGeneration !== generation.current)
        throw new DOMException('Stale authorization', 'AbortError')
      return result
    },
    onSuccess: async (_result, variables) => {
      await Promise.all([
        client.invalidateQueries({
          queryKey: ['execution', session.user.id],
        }),
        client.invalidateQueries({ queryKey: ['planning', session.user.id] }),
        client.invalidateQueries({ queryKey: ['audit-history'] }),
        client.invalidateQueries({
          queryKey: [ApiUrls.notifications, session.user.id],
        }),
      ])
      setError('')
      const submittedDisbursement = [
        ApiUrls.activityDisbursements(params.activityId),
        ApiUrls.activityDisbursementWithAttachment(params.activityId),
      ].includes(variables.path)
      const submittedVirement = [
        ApiUrls.activityVirements(params.activityId),
        ApiUrls.activityVirementWithAttachment(params.activityId),
      ].includes(variables.path)
      toast.success(
        variables.path === ApiUrls.activityClosure(params.activityId)
          ? strings.activityClosed
          : submittedDisbursement
            ? strings.disbursementSent
            : submittedVirement
              ? strings.virementSent
              : strings.financeUpdated,
      )
    },
    onError: async (problem, variables) => {
      if (problem.name === 'AbortError') return
      if (problem.status === 401) onDenied()
      if (
        problem.code === 'activity_assignment_required' ||
        problem.status === 409 ||
        ['network', 'malformed'].includes(problem.kind)
      )
        await Promise.all([
          client.invalidateQueries({
            queryKey: ['execution', session.user.id],
          }),
          client.invalidateQueries({ queryKey: ['planning', session.user.id] }),
          client.invalidateQueries({ queryKey: ['audit-history'] }),
        ])
      if (variables.preserveError) return
      setError(
        problem.code === 'activity_assignment_required'
          ? strings.assignmentRequired
          : variables.path ===
                ApiUrls.activityZeroSpending(params.activityId) &&
              problem.status === 422
            ? strings.zeroSpendingRejected
            : problem.message,
      )
    },
  })
  const relevant =
    screen === 'list'
      ? [list]
      : financeSection
        ? [
            detail,
            finance,
            funding,
            zeroSpending,
            virements,
            ...(virementRequestId ? [selectedVirement] : []),
            ...(selectedVirement.data?.reversement ? [reversementHistory] : []),
          ]
        : [detail]
  const failedQueries = relevant.filter((query) => query.isError)
  const retryFailed = () =>
    void Promise.all(failedQueries.map((query) => query.refetch()))
  const primary = screen === 'list' ? list : detail
  if (
    primary.isError &&
    (!primary.data || [403, 404].includes(primary.error?.status))
  )
    return (
      <RetryableError page onRetry={retryFailed}>
        {strings.unavailableExecution}
      </RetryableError>
    )
  if (primary.isPending)
    return embedded ? (
      <LoadingPlaceholder label={strings.executionDataLoading} />
    ) : (
      <ExecutionLoading screen={screen} />
    )
  if (relevant.some((query) => query.isPending && query.fetchStatus !== 'idle'))
    return embedded ? (
      <LoadingPlaceholder label={strings.executionDataLoading} />
    ) : (
      <ExecutionLoading screen={screen} />
    )
  const readError = failedQueries.length > 0 && (
    <RetryableError onRetry={retryFailed}>
      {strings.unavailableExecution}
    </RetryableError>
  )
  const missingRead = (query) =>
    query.isError ? (
      <RetryableError onRetry={() => void query.refetch()}>
        {strings.unavailableExecution}
      </RetryableError>
    ) : (
      <LoadingPlaceholder label={strings.executionDataLoading} />
    )
  if (screen === 'list')
    return (
      <>
        <RefreshIndicator active={list.isFetching} />
        {readError}
        <ExecutionList
          permissions={session.user.permissions}
          ptaId={params.ptaId}
          filters={filters}
          onFilterChange={(values) => {
            setListCursor('')
            return navigate({ search: { ...search, ...values } })
          }}
          result={list.data}
          onPage={(link) => setListCursor(cursorFrom(link, listCursorPath))}
        />
      </>
    )
  return (
    <>
      {readError}
      <ExecutionDetail
        section={section}
        detail={detail.data}
        sectionFallbacks={{
          funding: missingRead(funding),
          finance: missingRead(finance),
          virements: missingRead(virements),
          zeroSpending: missingRead(zeroSpending),
        }}
        finance={finance.data}
        funding={funding.data}
        reversementRequests={reversementRequests.data}
        onFundingPage={(link) =>
          moveCursor(
            'funding',
            link,
            cursorResourcePath(
              ApiUrls.activityFundingRequests(params.activityId),
            ),
          )
        }
        onFinancePage={(link) =>
          moveCursor(
            'finance',
            link,
            cursorResourcePath(
              ApiUrls.activityDisbursements(params.activityId),
            ),
          )
        }
        onVirementPage={(link) =>
          moveCursor(
            'virement',
            link,
            cursorResourcePath(ApiUrls.activityVirements(params.activityId)),
          )
        }
        zeroSpending={zeroSpending.data}
        fundingBusy={funding.isFetching}
        financeBusy={finance.isFetching}
        virementBusy={virements.isFetching}
        zeroSpendingBusy={zeroSpending.isFetching}
        virements={virements.data}
        selectedVirement={selectedVirement.data}
        reversementHistory={reversementHistory.data}
        reversementRequests={reversementRequests.data}
        role={session.user.role}
        permissions={session.user.permissions}
        financeHistoryPage={Boolean(cursors.finance)}
        virementHistoryPage={Boolean(cursors.virement)}
        error={error}
        clearError={() => setError('')}
        pending={
          relevant.some((query) => query.isError || query.isPending) ||
          mutation.isPending ||
          financeMutation.isPending ||
          reversementUpload.pending ||
          detail.isFetching ||
          finance.isFetching ||
          zeroSpending.isFetching ||
          virements.isFetching ||
          selectedVirement.isFetching ||
          reversementHistory.isFetching ||
          reversementRequests.isFetching
        }
        mutate={async (taskId, subtaskId, body) => {
          const result = await mutation
            .mutateAsync({ taskId, subtaskId, body })
            .catch(() => false)
          return result
        }}
        mutateFinance={async (path, body, options = {}) => {
          const activeGeneration = generation.current
          const result = await financeMutation
            .mutateAsync({ path, body, ...options })
            .catch((problem) => {
              if (options.preserveError) throw problem
              return false
            })
          return activeGeneration === generation.current ? result : false
        }}
        uploadReversementEvidence={reversementUpload.upload}
        reversementFile={reversementFile}
        setReversementFile={setReversementFile}
        reversementUploadError={reversementUploadError}
        setReversementUploadError={setReversementUploadError}
        onZeroSpendingPage={(link) =>
          moveCursor(
            'zeroSpending',
            link,
            cursorResourcePath(ApiUrls.activityZeroSpending(params.activityId)),
          )
        }
        onReversementPage={(link) =>
          moveCursor(
            'reversement',
            link,
            cursorResourcePath(
              ApiUrls.activityReversementHistory(
                params.activityId,
                reversementRequestId,
              ),
            ),
          )
        }
      />
    </>
  )
}

export function ExecutionLoading({ screen }) {
  return (
    <PageLoading
      title={
        screen === 'list'
          ? strings.executionTitle
          : strings.executionDetailTitle
      }
      variant={screen === 'list' ? 'table' : 'detail'}
    />
  )
}
