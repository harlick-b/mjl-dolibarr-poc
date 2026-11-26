import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function useProjects({
  userId,
  csrf,
  cursor = '',
  state = '',
  enabled = true,
  onDenied = () => {},
  onError = () => {},
  onSuccess = () => {},
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const queryKey = [ApiUrls.projects, userId, { cursor, state }]
  const list = api.list(ApiUrls.projects, {
    ...(cursor ? { cursor } : {}),
    ...(state ? { state } : {}),
  })
  const query = useQuery({
    queryKey,
    queryFn: async (context) => {
      try {
        return await list(context)
      } catch (problem) {
        if ([403, 404].includes(problem.status))
          client.setQueryData(queryKey, null)
        if (problem.status === 401) onDenied(problem.status)
        throw problem
      }
    },
    enabled,
    retry: false,
  })
  const refresh = () =>
    Promise.all([
      client.invalidateQueries({ queryKey: [ApiUrls.projects, userId] }),
      client.invalidateQueries({ queryKey: ['planning', userId] }),
      client.invalidateQueries({ queryKey: ['execution', userId] }),
      client.invalidateQueries({
        queryKey: [ApiUrls.notifications, userId],
      }),
      client.invalidateQueries({ queryKey: ['audit-history'] }),
    ])
  const failed = async (problem) => {
    if (problem.status === 401) onDenied(problem.status)
    if (problem.status === 409) await refresh()
    onError(problem)
  }
  const completed = async () => {
    await refresh()
    onSuccess()
  }
  const created = async () => {
    await Promise.all([
      refresh(),
      client.invalidateQueries({ queryKey: [ApiUrls.partners, userId] }),
    ])
    onSuccess()
  }
  const creation = useMutation({
    meta: { localError: true },
    mutationFn: (payload) => api.create(ApiUrls.projects, payload, { csrf }),
    onError: failed,
    onSuccess: created,
  })
  const update = useMutation({
    meta: { localError: true },
    mutationFn: ({ id, payload }) =>
      api.update(ApiUrls.projects, payload, id, { csrf }),
    onError: failed,
    onSuccess: completed,
  })

  return {
    query,
    create: async (payload) => (await creation.mutateAsync(payload)).data,
    update: async (id, payload) =>
      (await update.mutateAsync({ id, payload })).data,
    isMutating: creation.isPending || update.isPending,
  }
}
