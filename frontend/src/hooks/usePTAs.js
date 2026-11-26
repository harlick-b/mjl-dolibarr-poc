import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export const ptaCollectionUrl = (projectId) =>
  projectId
    ? `${ApiUrls.projects}/${encodeURIComponent(projectId)}/ptas/`
    : `${ApiUrls.ptas}/`

export const ptaContextUrl = (projectId, year) =>
  `${ptaCollectionUrl(projectId)}${encodeURIComponent(year)}/`

export function usePTAList({
  userId,
  projectId = '',
  cursor = '',
  enabled = true,
  onDenied = () => {},
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const queryKey = [ApiUrls.ptas, userId, { projectId, cursor }]
  const query = useQuery({
    queryKey,
    queryFn: async (context) => {
      try {
        return await api.list(ptaCollectionUrl(projectId), {
          ...(cursor ? { cursor } : {}),
        })(context)
      } catch (problem) {
        if ([403, 404].includes(problem.status)) {
          const ptaData = { queryKey: [ApiUrls.ptas, userId] }
          await client.cancelQueries(ptaData)
          client.removeQueries(ptaData)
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
