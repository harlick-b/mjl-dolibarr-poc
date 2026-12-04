import { useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { ApiUrls } from '@/data/ApiUrls'

export function useReversementEvidenceUpload({
  api,
  activityId,
  csrf,
  userId,
  generation,
}) {
  const client = useQueryClient()
  const controller = useRef(null)
  const [pending, setPending] = useState(false)

  useEffect(() => () => controller.current?.abort(), [])

  const upload = async (file) => {
    if (controller.current)
      throw new DOMException('Upload pending', 'AbortError')
    const requestController = new AbortController()
    const activeGeneration = generation.current
    controller.current = requestController
    setPending(true)
    const ensureCurrent = () => {
      if (
        requestController.signal.aborted ||
        activeGeneration !== generation.current
      )
        throw new DOMException('Cancelled upload', 'AbortError')
    }
    try {
      const path = ApiUrls.activityDocuments(activityId)
      const before = await api.request(`${path}?limit=100`, {
        signal: requestController.signal,
      })
      const baseline = new Set(
        (before.data || []).map((document) => document.id),
      )
      ensureCurrent()
      try {
        await api.request(path, {
          method: 'POST',
          signal: requestController.signal,
          csrf,
          rawBody: file,
          headers: {
            'Content-Type': file.type,
            'X-File-Name': file.name,
            'X-Document-Purpose': 'reversement',
          },
        })
      } catch (error) {
        ensureCurrent()
        if (
          !['network', 'malformed'].includes(error.kind) &&
          !(error.status >= 500)
        )
          throw error
        let after
        try {
          after = await api.request(`${path}?limit=100`, {
            signal: requestController.signal,
          })
        } catch {
          ensureCurrent()
          const uncertain = new Error('reversement_upload_uncertain')
          uncertain.kind = 'uncertain_upload'
          throw uncertain
        }
        ensureCurrent()
        const recorded = (after.data || []).some(
          (document) =>
            !baseline.has(document.id) &&
            document.name === file.name &&
            document.size === file.size &&
            document.uploaded_by_id === userId,
        )
        if (!recorded) throw error
      }
      ensureCurrent()
      await client.invalidateQueries({
        queryKey: ['planning', userId, 'activity'],
      })
      ensureCurrent()
    } finally {
      controller.current = null
      if (activeGeneration === generation.current) setPending(false)
    }
  }

  return { upload, pending }
}
