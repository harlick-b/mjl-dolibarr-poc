import { useCallback, useEffect, useRef } from 'react'
import { useMutation } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'

export const auditExportUrl = (filters) => {
  const query = new URLSearchParams(filters).toString()
  return `${ApiUrls.auditExports}/${query ? `?${query}` : ''}`
}

export function useAuditExport({
  csrf,
  filters = {},
  onDenied = () => {},
  onSuccess = () => {},
}) {
  const { api } = useAPI()
  const generation = useRef(0)
  const controller = useRef(null)
  const cancel = useCallback(() => {
    generation.current += 1
    controller.current?.abort()
  }, [])
  useEffect(() => cancel, [cancel])
  const mutation = useMutation({
    retry: false,
    networkMode: 'always',
    mutationFn: async () => {
      const current = generation.current
      const requestController = new AbortController()
      controller.current = requestController
      const file = await api.download(auditExportUrl(filters), {
        method: 'POST',
        csrf,
        body: { format: 'csv' },
        signal: requestController.signal,
      })
      if (current !== generation.current)
        throw new DOMException('Stale authorization', 'AbortError')
      return file
    },
    onError: onDenied,
    onSuccess,
  })
  return {
    cancel,
    error: mutation.error,
    isError: mutation.isError,
    isPending: mutation.isPending,
    isSuccess: mutation.isSuccess,
    run: mutation.mutate,
  }
}
