export function cursorPath(path, cursor) {
  return cursor ? `${path}?cursor=${encodeURIComponent(cursor)}` : path
}

export function cursorResourcePath(apiUrl) {
  return apiUrl.startsWith('/api/v1') ? apiUrl.slice('/api/v1'.length) : apiUrl
}

export function executionQuery(api, userId, key, path, onDenied) {
  return {
    queryKey: ['execution', userId, ...key],
    queryFn: async ({ signal, client, queryKey }) => {
      try {
        return await api.request(
          path.startsWith('/api/v1/') ? path : `/api/v1${path}`,
          { signal },
        )
      } catch (error) {
        if ([403, 404].includes(error.status))
          client.setQueryData(queryKey, null)
        if (error.status === 401) onDenied()
        throw error
      }
    },
    retry: false,
  }
}
