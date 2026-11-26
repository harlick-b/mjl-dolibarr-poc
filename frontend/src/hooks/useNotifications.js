import { useEffect, useRef } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function useNotifications({
  userId,
  csrf,
  cursor = '',
  state = 'all',
  limit = 60,
  enabled = true,
  onDenied = () => {},
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const generation = useRef(0)
  const mutationController = useRef(null)
  const rootKey = [ApiUrls.notifications, userId]
  const denialKey = ['notification-access', userId]
  const queryKey = [...rootKey, { cursor, state, limit }]
  const list = api.list(ApiUrls.notifications, {
    ...(cursor ? { cursor } : {}),
    state,
    limit,
  })

  useEffect(
    () => () => {
      generation.current += 1
      mutationController.current?.abort()
    },
    [],
  )

  const denial = useQuery({
    queryKey: denialKey,
    queryFn: () => false,
    initialData: false,
    enabled: false,
  })
  const query = useQuery({
    queryKey,
    queryFn: async (context) => {
      try {
        return await list(context)
      } catch (problem) {
        if ([403, 404].includes(problem.status)) {
          const currentQuery = client
            .getQueryCache()
            .find({ queryKey, exact: true })
          await client.cancelQueries({
            queryKey: rootKey,
            predicate: (cachedQuery) => cachedQuery !== currentQuery,
          })
          client.setQueriesData({ queryKey: rootKey }, null)
          client.removeQueries({
            queryKey: rootKey,
            predicate: (cachedQuery) =>
              cachedQuery !== currentQuery &&
              cachedQuery.getObserversCount() === 0,
          })
          client.setQueryData(denialKey, true)
          onDenied(problem.status)
        } else if (problem.status === 401) onDenied(problem.status)
        throw problem
      }
    },
    enabled,
    retry: false,
    refetchOnMount: 'always',
  })
  const read = useMutation({
    meta: { localError: true },
    retry: false,
    networkMode: 'always',
    mutationFn: async (item) => {
      const current = generation.current
      const controller = new AbortController()
      mutationController.current = controller
      const result = await api.request(
        `${ApiUrls.notifications}/${encodeURIComponent(item.id)}/`,
        {
          method: 'PATCH',
          csrf,
          body: { expected_version: item.version },
          ...(typeof window === 'undefined'
            ? {}
            : { signal: controller.signal }),
        },
      )
      if (current !== generation.current)
        throw new DOMException('Stale authorization', 'AbortError')
      return result
    },
    onError: (problem) => {
      if (problem.status === 401) onDenied(problem.status)
    },
    onSuccess: () => client.invalidateQueries({ queryKey: rootKey }),
  })

  const markRead = async (item) => {
    const current = generation.current
    try {
      const result = await read.mutateAsync(item)
      if (current !== generation.current)
        throw new DOMException('Stale authorization', 'AbortError')
      return result
    } catch (problem) {
      if (current !== generation.current)
        throw new DOMException('Stale authorization', 'AbortError')
      throw problem
    }
  }

  const retry = async () => {
    client.setQueryData(denialKey, false)
    return query.refetch()
  }

  return {
    query,
    isDenied: denial.data || query.data === null,
    retry,
    markRead,
    isMarking: read.isPending,
  }
}
