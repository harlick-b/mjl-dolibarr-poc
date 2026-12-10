import { ApiUrls } from '@/data/ApiUrls'

export function planningQuery(api, user, key, path, onDenied, read) {
  return {
    queryKey: ['planning', user, ...key],
    queryFn: async ({ signal, client, queryKey }) => {
      try {
        return await (read
          ? read(signal)
          : api.request(`/api/v1${path}`, { signal }))
      } catch (error) {
        if ([403, 404].includes(error.status))
          client.setQueryData(queryKey, null)
        if ([401, 403, 404].includes(error.status)) onDenied?.()
        throw error
      }
    },
    retry: false,
  }
}
export function cursorPath(path, token) {
  return token ? `${path}?cursor=${encodeURIComponent(token)}` : path
}

export function activityDocumentsPath(activityId) {
  return ApiUrls.activityDocuments(activityId).replace('/api/v1', '')
}
