import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function useTaskCategories({
  userId,
  csrf,
  cursor = '',
  enabled = true,
  onDenied = () => {},
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const queryKey = [ApiUrls.taskCategories, userId, { cursor }]
  const query = useQuery({
    queryKey,
    queryFn: api.list(ApiUrls.taskCategories, {
      ...(cursor ? { cursor } : {}),
    }),
    enabled,
    retry: false,
  })
  const creation = useMutation({
    meta: { localError: true },
    mutationFn: (payload) =>
      api.create(ApiUrls.taskCategories, payload, { csrf }),
    onError: (problem) => {
      if (problem.status === 401) onDenied(problem.status)
    },
    onSuccess: async () => {
      await Promise.all([
        client.invalidateQueries({
          queryKey: [ApiUrls.taskCategories, userId],
        }),
        client.invalidateQueries({ queryKey: ['audit-history'] }),
      ])
    },
  })

  return {
    query,
    create: async (payload) => (await creation.mutateAsync(payload)).data,
    isCreating: creation.isPending,
  }
}
