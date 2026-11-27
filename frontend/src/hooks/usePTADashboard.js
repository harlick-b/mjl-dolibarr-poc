import { useQuery } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export function usePTADashboard({ userId, ptaId, enabled = true }) {
  const { api } = useAPI()
  return useQuery({
    queryKey: ['planning', userId, 'pta-dashboard', ptaId],
    queryFn: ({ signal }) =>
      api.request(ApiUrls.ptaDashboard(ptaId), { signal }),
    enabled: enabled && Boolean(ptaId),
  })
}
