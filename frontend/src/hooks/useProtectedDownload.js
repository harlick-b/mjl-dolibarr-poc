import { useEffect, useRef } from 'react'
import { useMutation } from '@tanstack/react-query'
import useAPI from '@/hooks/useAPI'
import { deliverBlobDownload } from '@/helpers/download'

export function useProtectedDownload({ path, onDenied, scope }) {
  const { api } = useAPI()
  const controller = useRef(null)
  useEffect(() => () => controller.current?.abort(), [])
  return useMutation({
    retry: false,
    networkMode: 'always',
    mutationFn: async () => {
      const scopeSignal = scope?.current.signal
      controller.current = new AbortController()
      const current = controller.current
      const abort = () => current.abort()
      if (scopeSignal?.aborted) abort()
      scopeSignal?.addEventListener('abort', abort, { once: true })
      try {
        const result = await api.download(path, { signal: current.signal })
        if (current.signal.aborted)
          throw new DOMException('Cancelled download', 'AbortError')
        return { ...result, deliverySignal: current.signal, scopeSignal }
      } catch (error) {
        if (current.signal.aborted)
          throw new DOMException('Cancelled download', 'AbortError')
        throw error
      } finally {
        scopeSignal?.removeEventListener('abort', abort)
      }
    },
    onError: (error) => {
      if ([401, 403, 404].includes(error.status)) onDenied?.(error.status)
    },
    onSuccess: ({
      blob,
      filename,
      deliverySignal,
      scopeSignal: requestScope,
    }) => {
      if (deliverySignal.aborted || requestScope?.aborted) return
      deliverBlobDownload({ blob, filename })
    },
  })
}
