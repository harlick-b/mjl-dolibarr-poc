import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Helmet } from 'react-helmet-async'
import { appTitle } from '@/data/Branding'
import { toast } from 'sonner'
import { ApiUrls } from '@/data/ApiUrls'
import useAPI from '@/hooks/useAPI'
import { useAccess } from '@/context/AccessProvider'
import { strings } from '@/locales/fr/PlanningView'
import { Button } from '@/components/ui/button'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { Modal } from '@/components/shared/BusinessModal'
import { EmptyTable } from '@/components/shared/EmptyContent'
import { PageLoading } from '@/components/shared/PageLoading'
import { Pagination } from '@/components/shared/Pagination'
import { RetryableError } from '@/components/shared/RetryableError'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { cursorFrom } from '@/helpers/pagination'

const PartnerEditAction = ({ partner, save, focusFallback }) => {
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const opener = useRef(null)
  const openRef = useRef(false)
  const expected = useRef(null)
  const close = () => {
    setOpen(false)
    setError('')
  }

  useEffect(() => {
    openRef.current = open
  }, [open])
  useEffect(
    () => () => {
      if (openRef.current) focusFallback.current?.focus()
    },
    [focusFallback],
  )

  return (
    <>
      <Button
        ref={opener}
        type="button"
        variant="outline"
        size="sm"
        onClick={() => {
          expected.current = {
            name: partner.name,
            description: partner.description,
          }
          setError('')
          setOpen(true)
        }}
      >
        {strings.modify}
      </Button>
      {open && (
        <Modal
          open
          onClose={close}
          label={strings.modifyPartner}
          opener={opener}
        >
          <BusinessForm
            onSubmit={async (event) => {
              const data = new FormData(event.currentTarget)
              try {
                await save(partner.id, {
                  name: data.get('name'),
                  description: data.get('description') || null,
                  expected: expected.current,
                })
                close()
              } catch (problem) {
                setError(problem.message)
              }
            }}
          >
            {error && <p role="alert">{error}</p>}
            <label>
              {strings.name} *
              <input
                name="name"
                required
                maxLength="200"
                defaultValue={partner.name}
              />
            </label>
            <label>
              {strings.description}
              <textarea
                name="description"
                maxLength={4000}
                defaultValue={partner.description || ''}
              />
            </label>
            <div data-ui="modal-actions">
              <Button type="button" variant="outline" onClick={close}>
                {strings.cancel}
              </Button>
              <Button type="submit">{strings.save}</Button>
            </div>
          </BusinessForm>
        </Modal>
      )}
    </>
  )
}

export function PartnersPage() {
  const { api } = useAPI()
  const { user, session } = useAccess()
  const client = useQueryClient()
  const [cursor, setCursor] = useState('')
  const [creating, setCreating] = useState(false)
  const [createError, setCreateError] = useState('')
  const opener = useRef(null)
  const heading = useRef(null)
  const queryKey = [ApiUrls.partners, user.id, { cursor }]
  const partners = useQuery({
    queryKey,
    queryFn: api.list(ApiUrls.partners, {
      ...(cursor ? { cursor } : {}),
    }),
    retry: false,
  })
  const refresh = () =>
    client.invalidateQueries({ queryKey: [ApiUrls.partners, user.id] })
  const create = useMutation({
    meta: { localError: true },
    mutationFn: (payload) =>
      api.create(ApiUrls.partners, payload, { csrf: session.csrf }),
    onSuccess: async ({ data }) => {
      await refresh()
      toast.success(strings.partnerCreated)
      return data
    },
  })
  const update = useMutation({
    meta: { localError: true },
    mutationFn: ({ id, payload }) =>
      api.update(ApiUrls.partners, payload, id, { csrf: session.csrf }),
    onError: async (problem) => {
      if (problem.status === 409) await refresh()
    },
    onSuccess: async () => {
      await refresh()
      toast.success(strings.partnerUpdated)
    },
  })

  if (partners.isPending) return <PageLoading title={strings.partners} />
  if (partners.isError)
    return (
      <RetryableError page onRetry={() => partners.refetch()}>
        {strings.unavailablePlanning}
      </RetryableError>
    )

  return (
    <section className="grid gap-6" aria-busy={partners.isFetching}>
      <Helmet>
        <title>{appTitle(strings.partners)}</title>
      </Helmet>
      <div className="flex flex-wrap items-center justify-between gap-5">
        <h1
          ref={heading}
          tabIndex={-1}
          className="rounded-control text-2xl font-semibold text-navy focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary"
        >
          {strings.partners}
        </h1>
        {user.role === 'VALIDATEUR_DEFINITIF' && (
          <Button
            ref={opener}
            type="button"
            onClick={() => {
              setCreateError('')
              setCreating(true)
            }}
          >
            {strings.createPartner}
          </Button>
        )}
      </div>
      {creating && (
        <Modal
          open
          onClose={() => {
            setCreating(false)
            setCreateError('')
          }}
          label={strings.createPartner}
          opener={opener}
        >
          <BusinessForm
            onSubmit={async (event) => {
              const data = new FormData(event.currentTarget)
              try {
                await create.mutateAsync({
                  name: data.get('name'),
                  description: data.get('description') || null,
                })
                setCreating(false)
              } catch (problem) {
                setCreateError(problem.message)
              }
            }}
          >
            {createError && <p role="alert">{createError}</p>}
            <label>
              {strings.name} *
              <input name="name" required maxLength="200" />
            </label>
            <label>
              {strings.description}
              <textarea name="description" maxLength={4000} />
            </label>
            <div data-ui="modal-actions">
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setCreating(false)
                  setCreateError('')
                }}
              >
                {strings.cancel}
              </Button>
              <Button type="submit">{strings.save}</Button>
            </div>
          </BusinessForm>
        </Modal>
      )}
      {partners.data.length ? (
        <div className="overflow-x-auto rounded-card border border-border bg-white">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-border bg-background">
              <tr>
                <th className="px-3 py-3 font-medium">{strings.partners}</th>
                <th className="px-3 py-3 font-medium">{strings.projects}</th>
                <th className="px-3 py-3 font-medium">{strings.state}</th>
                <th className="px-3 py-3 font-medium">{strings.actions}</th>
              </tr>
            </thead>
            <tbody>
              {partners.data.map((partner) => (
                <tr
                  key={partner.id}
                  className="border-b border-border last:border-0"
                >
                  <td className="px-3 py-4">
                    <span className="font-medium">{partner.name}</span>
                    {partner.description && (
                      <p className="mt-1 text-xs text-muted-foreground">
                        {partner.description}
                      </p>
                    )}
                  </td>
                  <td className="px-3 py-4">{partner.project_count ?? '—'}</td>
                  <td className="px-3 py-4">
                    <StatusBadge className="bg-selected text-primary">
                      {partner.active
                        ? strings.activeProject
                        : strings.closedProject}
                    </StatusBadge>
                  </td>
                  <td className="px-3 py-4">
                    {partner.allowed_actions?.includes('edit') && (
                      <PartnerEditAction
                        partner={partner}
                        save={(id, payload) =>
                          update.mutateAsync({ id, payload })
                        }
                        focusFallback={heading}
                      />
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <EmptyTable
          kind="partners"
          columns={['partner', 'projectsColumn', 'state', 'actionsColumn']}
        />
      )}
      <Pagination
        label="Pagination"
        canPrevious={Boolean(partners.data.previous)}
        canNext={Boolean(partners.data.next)}
        onPrevious={() =>
          setCursor(cursorFrom(partners.data.previous, '/partners/'))
        }
        onNext={() => setCursor(cursorFrom(partners.data.next, '/partners/'))}
      />
    </section>
  )
}
