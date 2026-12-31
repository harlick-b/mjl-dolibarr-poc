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
import { cursorFrom, findPaginatedItem } from '@/helpers/pagination'

const PartnerEditAction = ({
  partner,
  save,
  saveLogo,
  removeLogo,
  focusFallback,
}) => {
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const [fieldError, setFieldError] = useState('')
  const [logoRetry, setLogoRetry] = useState(false)
  const [logoVersion, setLogoVersion] = useState(partner.logo_version)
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
          setFieldError('')
          setLogoRetry(false)
          setLogoVersion(partner.logo_version)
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
            noValidate
            onSubmit={async (event) => {
              const data = new FormData(event.currentTarget)
              const logo =
                event.currentTarget.elements.namedItem('logo')?.files?.[0]
              try {
                setError('')
                setFieldError('')
                if (!logoRetry && !String(data.get('name') || '').trim()) {
                  setFieldError('Renseignez le nom du partenaire.')
                  return false
                }
                if (logoRetry) {
                  if (!logo?.size) {
                    setFieldError('Sélectionnez un logo à envoyer.')
                    return false
                  }
                  const result = await saveLogo(partner.id, logo, logoVersion)
                  if (result?.version) setLogoVersion(result.version)
                  close()
                  return
                }
                await save(partner.id, {
                  name: data.get('name'),
                  description: data.get('description') || null,
                  expected: expected.current,
                })
                if (logo?.size) {
                  try {
                    const result = await saveLogo(partner.id, logo, logoVersion)
                    if (result?.version) setLogoVersion(result.version)
                  } catch (problem) {
                    setLogoRetry(true)
                    throw problem
                  }
                }
                close()
              } catch (problem) {
                if (problem.currentVersion)
                  setLogoVersion(problem.currentVersion)
                setError(
                  problem.status >= 500
                    ? 'Service indisponible. Réessayez plus tard.'
                    : problem.message,
                )
              }
            }}
          >
            {error && <p role="alert">{error}</p>}
            <label>
              {strings.name} *
              <input
                name="name"
                required={false}
                disabled={logoRetry}
                maxLength="200"
                defaultValue={partner.name}
              />
              {fieldError && !logoRetry && (
                <span className="text-sm text-destructive">{fieldError}</span>
              )}
            </label>
            <label>
              Logo (PNG ou JPEG)
              <input name="logo" type="file" accept="image/png,image/jpeg" />
              {fieldError && logoRetry && (
                <span className="text-sm text-destructive">{fieldError}</span>
              )}
            </label>
            {partner.has_logo && (
              <Button
                type="button"
                variant="outline"
                onClick={async () => {
                  try {
                    await removeLogo(partner.id, logoVersion)
                    close()
                  } catch (problem) {
                    if (problem.currentVersion)
                      setLogoVersion(problem.currentVersion)
                    setError(problem.message)
                  }
                }}
              >
                Supprimer le logo
              </Button>
            )}
            <label>
              {strings.description}
              <textarea
                name="description"
                maxLength={4000}
                defaultValue={partner.description || ''}
                disabled={logoRetry}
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
  const { user, session, can } = useAccess()
  const canEdit =
    !Array.isArray(user.permissions) ||
    user.permissions.includes('partner.edit')
  const client = useQueryClient()
  const [cursor, setCursor] = useState('')
  const [creating, setCreating] = useState(false)
  const [createdPartner, setCreatedPartner] = useState(null)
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
  const readPartner = (id) =>
    findPaginatedItem({
      api,
      id,
      path: '/partners/',
      readPage: ({ cursor, signal }) =>
        api.list(ApiUrls.partners, cursor ? { cursor } : {})({ signal }),
    })
  const create = useMutation({
    meta: { localError: true },
    mutationFn: (payload) =>
      api.create(ApiUrls.partners, payload, { csrf: session.csrf }),
    onError: async (problem) => {
      if (problem.status === 409) await refresh()
    },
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
  const uploadLogo = async (id, file, expectedVersion) => {
    const body = new FormData()
    body.append('file', file)
    const suffix = expectedVersion ? `?expected_version=${expectedVersion}` : ''
    try {
      const response = await api.request(
        `${ApiUrls.partners}/${encodeURIComponent(id)}/logo/${suffix}`,
        { method: 'PUT', body, csrf: session.csrf },
      )
      await refresh()
      return response
    } catch (problem) {
      // A lost response may follow a committed upload. Refresh metadata before
      // the user retries so the next optimistic version check is current.
      if (!problem.status || problem.status >= 500 || problem.status === 409) {
        const current = await readPartner(id)
        if (current?.logo_version) problem.currentVersion = current.logo_version
        await refresh()
      }
      throw problem
    }
  }
  const removeLogo = async (id, expectedVersion) => {
    try {
      await api.request(
        `${ApiUrls.partners}/${encodeURIComponent(id)}/logo/?expected_version=${expectedVersion}`,
        { method: 'DELETE', csrf: session.csrf },
      )
      await refresh()
    } catch (problem) {
      if (!problem.status || problem.status >= 500 || problem.status === 409) {
        const current = await readPartner(id)
        await refresh()
        if (current && !current.has_logo) return
        if (current?.logo_version) problem.currentVersion = current.logo_version
      }
      throw problem
    }
  }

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
        {can('partnerManagement') && (
          <Button
            ref={opener}
            type="button"
            onClick={() => {
              setCreateError('')
              setCreatedPartner(null)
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
            setCreatedPartner(null)
          }}
          label={strings.createPartner}
          opener={opener}
        >
          <BusinessForm
            noValidate
            onSubmit={async (event) => {
              const data = new FormData(event.currentTarget)
              const logo =
                event.currentTarget.elements.namedItem('logo')?.files?.[0]
              let createdId = createdPartner?.id
              try {
                setCreateError('')
                if (!createdPartner && !String(data.get('name') || '').trim()) {
                  setCreateError('Renseignez le nom du partenaire.')
                  return false
                }
                if (createdPartner) {
                  if (!logo?.size) {
                    setCreateError('Sélectionnez un logo à envoyer.')
                    return false
                  }
                  await uploadLogo(
                    createdPartner.id,
                    logo,
                    createdPartner.logo_version,
                  )
                  setCreating(false)
                  setCreatedPartner(null)
                  return
                }
                const created = await create.mutateAsync({
                  name: data.get('name'),
                  description: data.get('description') || null,
                })
                createdId = created.data.id
                setCreatedPartner({ id: createdId, logo_version: 1 })
                if (canEdit && logo?.size) await uploadLogo(createdId, logo, 1)
                setCreating(false)
                setCreatedPartner(null)
              } catch (problem) {
                const partnerId = createdId || createdPartner?.id
                if (partnerId) {
                  setCreatedPartner({
                    id: partnerId,
                    logo_version:
                      problem.currentVersion ||
                      createdPartner?.logo_version ||
                      1,
                  })
                }
                setCreateError(
                  problem.status >= 500
                    ? 'Service indisponible. Réessayez plus tard.'
                    : problem.message,
                )
              }
            }}
          >
            {createError && <p role="alert">{createError}</p>}
            {createdPartner && (
              <p role="status">
                Le partenaire est créé. Vous pouvez réessayer l’envoi du logo.
              </p>
            )}
            <label>
              {strings.name} *
              <input
                name="name"
                required={false}
                disabled={Boolean(createdPartner)}
                maxLength="200"
              />
            </label>
            {canEdit && (
              <label>
                Logo (PNG ou JPEG)
                <input name="logo" type="file" accept="image/png,image/jpeg" />
              </label>
            )}
            <label>
              {strings.description}
              <textarea
                name="description"
                maxLength={4000}
                disabled={Boolean(createdPartner)}
              />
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
                    {partner.has_logo ? (
                      <img
                        src={`${ApiUrls.partners}/${encodeURIComponent(partner.id)}/logo/?version=${partner.logo_version}`}
                        alt=""
                        className="mr-3 inline-block h-10 w-10 rounded object-contain"
                      />
                    ) : null}
                    <span className="font-medium">{partner.name}</span>
                    {partner.description && (
                      <p className="mt-1 text-xs text-muted-foreground">
                        {partner.description}
                      </p>
                    )}
                  </td>
                  <td className="px-3 py-4">{partner.project_count ?? '-'}</td>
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
                        saveLogo={uploadLogo}
                        removeLogo={removeLogo}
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
