import { useQuery } from '@tanstack/react-query'
import useAPI from '@/hooks/useAPI'

export function useFilterOptions({
  userId,
  resource,
  path,
  kind,
  search = '',
  cursor = '',
  selected = '',
  searchable = false,
  onDenied,
}) {
  const { api } = useAPI()
  const load = (params) => {
    const list = api.list(resource, params)
    return async (context) => {
      try {
        return await list(context)
      } catch (error) {
        if ([401, 403, 404].includes(error.status)) onDenied?.(error)
        throw error
      }
    }
  }
  const params = {
    ...(path === '/audit-events/filter-options' ? { kind } : {}),
    ...(searchable && search ? { q: search } : {}),
    ...(cursor ? { cursor } : {}),
  }
  const query = useQuery({
    queryKey: ['filter-options', userId, path, kind, search, cursor],
    queryFn: load(params),
  })
  const selectedQuery = useQuery({
    queryKey: ['filter-option', userId, path, kind, selected],
    queryFn: load({
      limit: 1,
      ...(path === '/audit-events/filter-options' ? { kind } : {}),
      selected,
    }),
    enabled: searchable && Boolean(selected),
  })
  return { query, selectedQuery }
}
