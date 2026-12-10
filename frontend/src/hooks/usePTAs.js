import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'
import { cursorFrom } from '@/helpers/pagination'

export const ptaCollectionUrl = (projectId) =>
  projectId
    ? `${ApiUrls.projects}/${encodeURIComponent(projectId)}/ptas/`
    : `${ApiUrls.ptas}/`

export const ptaContextUrl = (projectId, year) =>
  `${ptaCollectionUrl(projectId)}${encodeURIComponent(year)}/`

export async function loadPTAChoices(api, projectId, signal) {
  const rows = []
  const visited = new Set()
  let cursor = ''
  do {
    const page = await api.list(ptaCollectionUrl(projectId), {
      ...(cursor ? { cursor } : {}),
    })({ signal })
    rows.push(...page)
    if (!page.next) break
    cursor = cursorFrom(
      page.next,
      ptaCollectionUrl(projectId).slice('/api/v1'.length),
    )
    if (!cursor || visited.has(cursor))
      throw new Error('Liste des PTA incomplète.')
    visited.add(cursor)
  } while (cursor)
  return rows.sort((a, b) => Number(b.year) - Number(a.year))
}

export function usePTAList({
  userId,
  projectId = '',
  cursor = '',
  enabled = true,
  onDenied = () => {},
  all = false,
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const queryKey = [ApiUrls.ptas, userId, { projectId, cursor, all }]
  const query = useQuery({
    queryKey,
    queryFn: async (context) => {
      try {
        if (all) return await loadPTAChoices(api, projectId, context.signal)
        return await api.list(ptaCollectionUrl(projectId), {
          ...(cursor ? { cursor } : {}),
        })(context)
      } catch (problem) {
        if ([403, 404].includes(problem.status)) {
          // Keep this observer alive so it can publish the denial after redaction.
          const ptaData = {
            queryKey: [ApiUrls.ptas, userId],
            predicate: (query) =>
              JSON.stringify(query.queryKey) !==
              JSON.stringify(context.queryKey),
          }
          await client.cancelQueries(ptaData)
          client.removeQueries(ptaData)
          client.setQueryData(context.queryKey, null)
          onDenied(problem.status)
        }
        throw problem
      }
    },
    enabled,
    retry: false,
  })
  return query
}

export function usePTAYears({ userId, projectId = '', enabled = true }) {
  const { api } = useAPI()
  return useQuery({
    queryKey: [ApiUrls.ptas, userId, 'years', projectId],
    enabled: Boolean(enabled && projectId),
    retry: false,
    queryFn: async ({ signal }) => {
      const choices = await loadPTAChoices(api, projectId, signal)
      return choices.map((item) => Number(item.year))
    },
  })
}

export function usePTAMutation({
  userId,
  csrf,
  onError = () => {},
  onSuccess = () => {},
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const mutation = useMutation({
    retry: false,
    meta: { localError: true },
    mutationFn: ({ ptaId, projectId, payload }) =>
      ptaId
        ? api.update(ApiUrls.ptas, payload, ptaId, { csrf })
        : api.create(ptaCollectionUrl(projectId), payload, { csrf }),
    onError,
    onSuccess: async (response) => {
      await client.invalidateQueries({ queryKey: [ApiUrls.ptas, userId] })
      await onSuccess(response.data)
    },
  })
  return {
    save: (variables) => mutation.mutateAsync(variables),
    isPending: mutation.isPending,
    isError: mutation.isError,
    error: mutation.error,
  }
}
