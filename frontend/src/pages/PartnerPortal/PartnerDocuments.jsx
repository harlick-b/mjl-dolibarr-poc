import { EmptyContent } from '@/components/shared/EmptyContent'
import { LoadingPlaceholder } from '@/components/shared/PageLoading'
import { useCallback, useEffect, useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { strings } from '@/locales/fr/PartnerDocuments'
import { strings as common } from '@/locales/fr/common'
import { cursorFrom } from '@/helpers/pagination'
import { Pagination } from '@/components/shared/Pagination'
import { ProtectedDownload } from '@/components/shared/ProtectedDownload'
import { ProtectedFilePreview } from '@/components/shared/ProtectedFilePreview'
import { ApiUrls } from '@/data/ApiUrls'
import { usePartnerDocuments } from '@/hooks/usePartnerDocuments'

export function PartnerDocuments({
  activityId,
  userId,
  canDownload = true,
  cursor,
  changeCursor,
  onDenied,
}) {
  const client = useQueryClient()
  const deliveryScope = useRef(new AbortController())
  const resetDeliveryScope = useCallback(() => {
    deliveryScope.current.abort()
    deliveryScope.current = new AbortController()
  }, [])
  useEffect(
    () => () => {
      deliveryScope.current.abort()
    },
    [],
  )
  const documents = usePartnerDocuments({
    activityId,
    userId,
    cursor,
    onDenied,
    onSettled: resetDeliveryScope,
  })
  const denyFile = async (status) => {
    if ([401, 403].includes(status)) onDenied(status)
    if (status === 404)
      await client.invalidateQueries({
        queryKey: ['partner-portal', userId, 'documents', activityId],
      })
  }
  const page = documents.data
  const collectionPath = `${ApiUrls.partnerPortalActivityDocuments(activityId).replace('/api/v1', '')}/`
  const previousCursor = cursorFrom(page?.previous, collectionPath)
  const nextCursor = cursorFrom(page?.next, collectionPath)

  return (
    <section aria-label={strings.sharedAttachments}>
      <h3>{strings.sharedAttachments}</h3>
      {documents.isPending ? (
        <LoadingPlaceholder label={common.documentsLoading} />
      ) : documents.isError ? (
        <p role="alert">{strings.sharedFileUnavailable}</p>
      ) : !page?.length ? (
        <EmptyContent kind="sharedDocuments" />
      ) : (
        <ul
          className="grid gap-0 p-0 list-none [&_li]:min-h-13 [&_li]:border-t [&_li]:border-t-border [&_li]:flex [&_li]:items-center [&_li]:justify-between [&_li]:gap-4"
          data-ui="planning-list"
        >
          {page.map((file) => (
            <li key={file.id}>
              <span>
                {file.name}
                <small>
                  {file.media_type} ·{' '}
                  {new Intl.NumberFormat('fr-FR').format(file.size)} octets
                </small>
              </span>
              {canDownload && (
                <div className="flex gap-2 items-end flex-wrap">
                  {['image/png', 'image/jpeg'].includes(file.media_type) && (
                    <ProtectedFilePreview
                      path={ApiUrls.partnerPortalActivityDocumentPreview(
                        activityId,
                        file.id,
                      )}
                      title={file.name}
                      onDenied={denyFile}
                      download={false}
                      scope={deliveryScope}
                      errorMessage={strings.sharedFileUnavailable}
                    >
                      {common.preview}
                    </ProtectedFilePreview>
                  )}
                  <ProtectedDownload
                    path={ApiUrls.partnerPortalActivityDocumentDownload(
                      activityId,
                      file.id,
                    )}
                    onDenied={denyFile}
                    scope={deliveryScope}
                  >
                    {common.download}
                  </ProtectedDownload>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      <Pagination
        className="justify-end mt-3 mb-10"
        label="Pagination des documents partagés"
        visible={Boolean(page?.previous || page?.next)}
        canPrevious={Boolean(previousCursor)}
        canNext={Boolean(nextCursor)}
        busy={documents.isFetching}
        onPrevious={() => {
          changeCursor(previousCursor)
        }}
        onNext={() => {
          changeCursor(nextCursor)
        }}
      />
    </section>
  )
}
