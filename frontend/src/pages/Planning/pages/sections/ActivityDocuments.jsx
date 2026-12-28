import { BusinessForm } from '@/components/shared/BusinessForm'
import { Modal } from '@/components/shared/BusinessModal'
import { EmptyContent } from '@/components/shared/EmptyContent'
import { FileSelection } from '@/components/shared/FileSelection'
import { LoadingPlaceholder } from '@/components/shared/PageLoading'
import { Panel } from '@/components/shared/layout'
import { ProtectedDownload } from '@/components/shared/ProtectedDownload'
import { ProtectedFilePreview } from '@/components/shared/ProtectedFilePreview'
import { Pagination } from '@/components/shared/Pagination'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/select'
import { ApiUrls } from '@/data/ApiUrls'
import { cursorFrom } from '@/helpers/pagination'
import { formatDateTime } from '@/helpers/format'
import useAPI from '@/hooks/useAPI'
import { strings } from '@/locales/fr/PlanningView'
import { strings as common } from '@/locales/fr/common'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Folder } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { toast } from 'sonner'
import { Pager } from './Pager'
import {
  activityDocumentsPath,
  cursorPath,
  planningQuery,
} from './planning-utils'

const DocumentWithdrawalModal = ({
  document,
  activityId,
  user,
  blocked,
  pending,
  onDenied,
  onWithdraw,
  onClose,
  onCompleted,
  opener,
}) => {
  const { api } = useAPI()
  const [replacementCursor, setReplacementCursor] = useState('')
  const [error, setError] = useState('')
  const [fieldError, setFieldError] = useState('')
  const active = useRef(true)
  const replacementDocuments = useQuery({
    ...planningQuery(
      api,
      user.id,
      ['documents', activityId, 'replacement-candidates', replacementCursor],
      `${activityDocumentsPath(activityId)}?limit=60${
        replacementCursor
          ? `&cursor=${encodeURIComponent(replacementCursor)}`
          : ''
      }`,
      onDenied,
    ),
  })

  useEffect(
    () => () => {
      active.current = false
    },
    [],
  )

  return (
    <Modal
      open
      onClose={onClose}
      label={strings.withdrawAttachment}
      opener={opener}
    >
      <BusinessForm
        noValidate
        onSubmit={async (event) => {
          const values = new FormData(event.currentTarget)
          setError('')
          setFieldError('')
          if (!String(values.get('reason') || '').trim()) {
            setFieldError('Précisez le motif du retrait.')
            return false
          }
          try {
            await onWithdraw({
              documentId: document.id,
              reason: values.get('reason'),
              replacementDocumentId: values.get('replacement_document_id'),
            })
            if (active.current) onCompleted()
          } catch (problem) {
            if (active.current)
              setError(problem.message || strings.unavailablePlanning)
            throw problem
          }
        }}
      >
        {error && (
          <p role="alert" className="border-l-4 border-l-danger p-3">
            {error}
          </p>
        )}
        <h3>
          {strings.withdrawAttachment} - {document.name}
        </h3>
        <label>
          {strings.attachmentWithdrawalReason} *
          <textarea name="reason" maxLength="4000" autoFocus />
          {fieldError && (
            <span className="text-sm text-destructive">{fieldError}</span>
          )}
        </label>
        <label>
          {strings.replacementAttachment}
          <Select name="replacement_document_id" defaultValue="">
            <option value="">{strings.noReplacementAttachment}</option>
            {(replacementDocuments.data?.data || [])
              .filter(
                (candidate) =>
                  candidate.id !== document.id &&
                  !candidate.withdrawal &&
                  candidate.uploaded_at > document.uploaded_at,
              )
              .map((candidate) => (
                <option key={candidate.id} value={candidate.id}>
                  {candidate.name}
                </option>
              ))}
          </Select>
        </label>
        <Pagination
          label="Pages des pièces corrigées"
          className="justify-end gap-3"
          canPrevious={Boolean(replacementDocuments.data?.previous)}
          canNext={Boolean(replacementDocuments.data?.next)}
          onPrevious={() =>
            setReplacementCursor(
              cursorFrom(
                replacementDocuments.data?.previous,
                activityDocumentsPath(activityId),
              ),
            )
          }
          onNext={() =>
            setReplacementCursor(
              cursorFrom(
                replacementDocuments.data?.next,
                activityDocumentsPath(activityId),
              ),
            )
          }
        />
        <div data-ui="modal-actions">
          <Button type="button" variant="outline" onClick={() => onClose()}>
            {strings.cancel}
          </Button>
          <Button disabled={blocked || pending} type="submit">
            {strings.remove}
          </Button>
        </div>
      </BusinessForm>
    </Modal>
  )
}

const DocumentWithdrawalAction = ({
  document,
  activityId,
  user,
  blocked,
  pending,
  onDenied,
  onWithdraw,
  focusFallback,
}) => {
  const [open, setOpen] = useState(false)
  const opener = useRef(null)
  const openRef = useRef(false)
  const close = (restoreFallback = false) => {
    setOpen(false)
    if (restoreFallback) {
      const target = focusFallback.current
      setTimeout(() => {
        if (!opener.current?.isConnected && target?.isConnected) target.focus()
      }, 0)
    }
  }

  useEffect(() => {
    openRef.current = open
  }, [open])

  useEffect(
    () => () => {
      if (openRef.current) {
        const target = focusFallback.current
        setTimeout(() => {
          if (target?.isConnected) target.focus()
        }, 0)
      }
    },
    [focusFallback],
  )

  return (
    <>
      <Button
        ref={opener}
        variant="outline"
        size="sm"
        disabled={blocked || pending}
        onClick={() => setOpen(true)}
      >
        {strings.withdrawAttachment}
      </Button>
      {open && (
        <DocumentWithdrawalModal
          document={document}
          activityId={activityId}
          user={user}
          blocked={blocked}
          pending={pending}
          onDenied={onDenied}
          onWithdraw={onWithdraw}
          onClose={() => close()}
          onCompleted={() => close(true)}
          opener={opener}
        />
      )}
    </>
  )
}
export function ActivityDocuments({
  activityId,
  assigned = false,
  user,
  csrf,
  cursor,
  onPage,
  blocked,
  onDenied,
}) {
  const { api } = useAPI()
  const client = useQueryClient()
  const [open, setOpen] = useState(false)
  const [uploadFile, setUploadFile] = useState(null)
  const [uploadError, setUploadError] = useState('')
  const [deniedDocuments, setDeniedDocuments] = useState([])
  const [uploadUncertain, setUploadUncertain] = useState(false)
  const uploadAttempt = useRef(null)
  const active = useRef(true)
  useEffect(() => {
    active.current = true
    return () => {
      active.current = false
    }
  }, [])
  const opener = useRef(null)
  const focusFallback = useRef(null)
  const deliveryScope = useRef(new AbortController())
  const documentsOptions = planningQuery(
    api,
    user.id,
    ['documents', activityId, cursor],
    cursorPath(activityDocumentsPath(activityId), cursor),
    onDenied,
  )
  const documents = useQuery({
    ...documentsOptions,
    queryFn: async (context) => {
      try {
        return await documentsOptions.queryFn(context)
      } catch (error) {
        if ([403, 404].includes(error.status)) {
          client.setQueriesData(
            {
              queryKey: ['planning', user.id, 'documents', activityId],
            },
            () => ({ data: [], count: 0, next: null, previous: null }),
          )
          deliveryScope.current.abort()
          deliveryScope.current = new AbortController()
          setOpen(false)
        }
        throw error
      }
    },
  })
  const reconcileUpload = async () => {
    const result = await documents.refetch()
    if (!active.current || result.isError) return
    const attempt = uploadAttempt.current
    const saved = result.data?.data.some(
      (document) =>
        attempt &&
        !attempt.documentIds.has(document.id) &&
        document.name === attempt.name &&
        document.size === attempt.size &&
        document.uploaded_by_id === attempt.uploadedById,
    )
    setUploadUncertain(false)
    uploadAttempt.current = null
    if (saved) {
      setOpen(false)
      setUploadFile(null)
    }
  }
  const reconcileAssignment = async () => {
    setOpen(false)
    await client.invalidateQueries({ queryKey: ['planning', user.id] })
    toast.error(strings.assignmentRequired)
  }
  const upload = useMutation({
    retry: false,
    networkMode: 'always',
    mutationFn: ({ file }) => {
      uploadAttempt.current = {
        documentIds: new Set(
          documents.data?.data.map((document) => document.id) || [],
        ),
        name: file.name,
        size: file.size,
        uploadedById: user.id,
      }
      return api.request(ApiUrls.activityDocuments(activityId), {
        method: 'POST',
        csrf,
        rawBody: file,
        headers: {
          'Content-Type': file.type,
          'X-File-Name': file.name,
        },
      })
    },
    onSuccess: async () => {
      if (!active.current) return
      await Promise.all([
        client.invalidateQueries({
          queryKey: ['planning', user.id, 'documents', activityId],
        }),
        client.invalidateQueries({
          queryKey: ['planning', user.id, 'activity-history', activityId],
        }),
        client.invalidateQueries({ queryKey: ['audit-history'] }),
      ])
      setOpen(false)
      setUploadFile(null)
      setUploadError('')
      uploadAttempt.current = null
      toast.success(strings.documentAdded)
    },
    onError: async (error) => {
      if (!active.current) return
      if (error.code === 'activity_assignment_required') {
        await reconcileAssignment()
        return
      }
      if (error.status === 401) {
        onDenied()
        return
      }
      if (
        ['network', 'malformed'].includes(error.kind) ||
        error.status >= 500
      ) {
        setUploadUncertain(true)
        await reconcileUpload()
        return
      }
      setUploadError(error.message || strings.attachmentUploadError)
    },
  })
  const withdraw = useMutation({
    retry: false,
    networkMode: 'always',
    mutationFn: ({ documentId, reason, replacementDocumentId }) =>
      api.request(ApiUrls.activityDocumentWithdrawal(activityId, documentId), {
        method: 'POST',
        csrf,
        body: {
          reason,
          replacement_document_id: replacementDocumentId || null,
        },
      }),
    onSuccess: async () => {
      await Promise.all([
        client.invalidateQueries({
          queryKey: ['planning', user.id, 'documents', activityId],
        }),
        client.invalidateQueries({
          queryKey: ['planning', user.id, 'activity-history', activityId],
        }),
        client.invalidateQueries({ queryKey: ['audit-history'] }),
      ])
      toast.success(strings.documentWithdrawn)
    },
    onError: async (error) => {
      if (error.code === 'activity_assignment_required') {
        await reconcileAssignment()
        return
      }
      if (error.status === 401) onDenied()
      if (error.status === 409) {
        await client.invalidateQueries({
          queryKey: ['planning', user.id, 'documents', activityId],
        })
      }
    },
  })
  const sharing = useMutation({
    retry: false,
    networkMode: 'always',
    mutationFn: (document) => {
      if (!navigator.onLine) throw new TypeError('Offline')
      return api.request(
        ApiUrls.activityDocumentSharing(activityId, document.id),
        {
          method: 'PATCH',
          csrf,
          body: {
            shared: !document.partner_shared,
            expected_version: document.sharing_version,
          },
        },
      )
    },
    onSuccess: async (_result, document) => {
      await Promise.all([
        client.invalidateQueries({
          queryKey: ['planning', user.id, 'documents', activityId],
        }),
        client.invalidateQueries({
          queryKey: ['planning', user.id, 'activity-history', activityId],
        }),
        client.invalidateQueries({ queryKey: ['audit-history'] }),
      ])
      toast.success(
        document.partner_shared
          ? strings.documentSharingStopped
          : strings.documentShared,
      )
    },
    onError: async (error) => {
      if (error.status === 401) onDenied()
      await Promise.all([
        client.invalidateQueries({
          queryKey: ['planning', user.id, 'documents', activityId],
        }),
        client.invalidateQueries({
          queryKey: ['planning', user.id, 'activity-history', activityId],
        }),
        client.invalidateQueries({ queryKey: ['audit-history'] }),
      ])
    },
  })
  const denyDocument = async (id) => {
    setDeniedDocuments((ids) => [...ids, id])
    const queryKey = ['planning', user.id, 'documents', activityId]
    await client.cancelQueries({ queryKey })
    // Discard revoked projections; this does not predict a business mutation.
    client.setQueriesData(
      { queryKey },
      (page) =>
        page && {
          ...page,
          data: page.data.filter((document) => document.id !== id),
          count:
            page.count -
            Number(page.data.some((document) => document.id === id)),
        },
    )
  }
  const canUpload =
    user.role === 'AGENT_VERIFICATEUR' ||
    user.role === 'VALIDATEUR_DEFINITIF' ||
    (user.role === 'AGENT_SAISIE' && assigned)
  const uploadNotice = uploadUncertain && (
    <div role="alert">
      <p>{strings.uploadUncertain}</p>
      {documents.isError && (
        <Button
          type="button"
          disabled={documents.isFetching}
          onClick={reconcileUpload}
        >
          {strings.verifyAttachments}
        </Button>
      )}
    </div>
  )

  return (
    <Panel
      aria-labelledby="activity-documents-title"
      className="p-0 gap-0 [&>div:first-child]:border-b [&>div:first-child]:border-border [&>div:first-child]:p-5"
    >
      <div className="flex justify-between items-center gap-5 flex-wrap [&_form]:flex [&_form]:gap-3 [&_form]:items-end [&_form]:flex-wrap">
        <h3
          id="activity-documents-title"
          ref={focusFallback}
          tabIndex={-1}
          className="rounded-control focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary"
        >
          {strings.attachments}
        </h3>
        {canUpload && (
          <Button
            variant="outline"
            size="sm"
            disabled={
              blocked ||
              upload.isPending ||
              documents.isFetching ||
              documents.isError
            }
            onClick={async (event) => {
              opener.current = event.currentTarget
              if (cursor) onPage(null)
              setUploadUncertain(false)
              setUploadError('')
              setUploadFile(null)
              uploadAttempt.current = null
              setOpen(true)
            }}
          >
            {strings.addAttachment}
          </Button>
        )}
      </div>
      {!open && uploadNotice}
      {deniedDocuments.length > 0 && (
        <p role="alert">{strings.documentUnavailable}</p>
      )}
      {sharing.isError && <p role="alert">{strings.sharingFailed}</p>}
      {documents.isError && <p role="alert">Les pièces sont indisponibles.</p>}
      {documents.isPending ? (
        <LoadingPlaceholder label={common.documentsLoading} />
      ) : !documents.data?.data.length ? (
        <EmptyContent kind="documents" />
      ) : (
        <ul
          className="grid list-none gap-0 p-0 [&_li]:flex [&_li]:min-h-18 [&_li]:items-center [&_li]:justify-between [&_li]:gap-4 [&_li]:border-t [&_li]:border-t-border [&_li]:px-5 [&_li]:py-4"
          data-ui="planning-list"
        >
          {documents.data.data
            .filter((document) => !deniedDocuments.includes(document.id))
            .map((document) => (
              <li key={document.id}>
                <span className="flex min-w-0 items-start gap-3">
                  <Folder
                    className="mt-0.5 size-4 shrink-0 text-muted-foreground"
                    aria-hidden="true"
                  />
                  <span className="min-w-0">
                    <strong className="block break-words text-[0.8125rem] font-semibold">
                      {document.name}
                    </strong>
                    {document.partner_shared && (
                      <small className="text-muted-foreground">
                        {strings.sharedWithPartner}
                      </small>
                    )}
                    <small className="text-muted-foreground">
                      {document.withdrawal
                        ? `${strings.withdrawnAttachment} : ${document.withdrawal.reason}`
                        : formatDateTime(document.uploaded_at)}
                      {document.withdrawal?.replacement_document_name && (
                        <span className="block">
                          {strings.replacedBy}{' '}
                          {document.withdrawal.replacement_document_name}
                        </span>
                      )}
                    </small>
                  </span>
                </span>
                <div className="flex shrink-0 flex-wrap items-center gap-2">
                  {!document.withdrawal &&
                    ['image/jpeg', 'image/png'].includes(
                      document.media_type,
                    ) && (
                      <ProtectedFilePreview
                        aria-label={`${common.preview} de ${document.name}`}
                        size="sm"
                        path={ApiUrls.activityDocumentPreview(
                          activityId,
                          document.id,
                        )}
                        title={document.name}
                        download={false}
                        downloadPath={ApiUrls.activityDocumentDownload(
                          activityId,
                          document.id,
                        )}
                        errorMessage={(error) =>
                          error?.kind === 'offline'
                            ? 'Connexion indisponible. Reconnectez-vous pour afficher l’aperçu.'
                            : 'L’aperçu est indisponible.'
                        }
                        scope={deliveryScope}
                        onDenied={(status) => {
                          if (status === 401) onDenied()
                          else void denyDocument(document.id)
                        }}
                      >
                        {common.preview}
                      </ProtectedFilePreview>
                    )}
                  {!document.withdrawal && (
                    <ProtectedDownload
                      path={ApiUrls.activityDocumentDownload(
                        activityId,
                        document.id,
                      )}
                      onDenied={(status) => {
                        if (status === 401) onDenied()
                        else void denyDocument(document.id)
                      }}
                      scope={deliveryScope}
                      size="sm"
                    >
                      {common.download}
                    </ProtectedDownload>
                  )}
                  {(document.allowed_actions?.includes('share') ||
                    document.allowed_actions?.includes('unshare')) && (
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={
                        blocked ||
                        sharing.isPending ||
                        documents.isFetching ||
                        documents.isError
                      }
                      onClick={() => sharing.mutate(document)}
                    >
                      {document.partner_shared
                        ? strings.stopPartnerSharing
                        : strings.shareWithPartner}
                    </Button>
                  )}
                  {document.allowed_actions?.includes('withdraw') && (
                    <DocumentWithdrawalAction
                      document={document}
                      activityId={activityId}
                      user={user}
                      blocked={blocked}
                      pending={withdraw.isPending}
                      onDenied={onDenied}
                      onWithdraw={withdraw.mutateAsync}
                      focusFallback={focusFallback}
                    />
                  )}
                </div>
              </li>
            ))}
        </ul>
      )}
      <Pager result={documents.data} onPage={onPage} />
      <Modal
        open={open}
        onClose={() => {
          setOpen(false)
          setUploadFile(null)
          setUploadError('')
          uploadAttempt.current = null
        }}
        label={strings.addAttachment}
        opener={opener}
      >
        <BusinessForm
          noValidate
          onSubmit={(event) => {
            event.preventDefault()
            setUploadError('')
            if (!uploadFile) {
              setUploadError(strings.attachmentRequiredError)
              return false
            }
            if (
              !['application/pdf', 'image/jpeg', 'image/png'].includes(
                uploadFile.type,
              )
            ) {
              setUploadError(strings.attachmentTypeError)
              return false
            }
            if (uploadFile.size <= 0 || uploadFile.size > 20 * 1024 * 1024) {
              setUploadError(
                uploadFile.size > 20 * 1024 * 1024
                  ? strings.attachmentSizeError
                  : strings.attachmentRequiredError,
              )
              return false
            }
            if (!uploadUncertain && !documents.isFetching && !documents.isError)
              return upload.mutateAsync({ file: uploadFile })
            return false
          }}
        >
          {uploadNotice}
          {uploadError && (
            <p role="alert" className="text-sm text-destructive">
              {uploadError}
            </p>
          )}
          <FileSelection
            label={`${strings.chooseAttachment} *`}
            chooseLabel={strings.chooseFile}
            emptyLabel={strings.noFileSelected}
            file={uploadFile}
            name="attachment"
            accept="application/pdf,image/jpeg,image/png"
            required
            onChange={(event) => setUploadFile(event.target.files?.[0] || null)}
          />
          <div data-ui="modal-actions">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setOpen(false)
                setUploadFile(null)
                setUploadError('')
                uploadAttempt.current = null
              }}
            >
              {strings.cancel}
            </Button>
            <Button
              disabled={
                blocked ||
                upload.isPending ||
                uploadUncertain ||
                documents.isFetching ||
                documents.isError
              }
              type="submit"
            >
              {strings.add}
            </Button>
          </div>
        </BusinessForm>
      </Modal>
    </Panel>
  )
}
