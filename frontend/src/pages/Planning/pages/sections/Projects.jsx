import { BusinessForm } from '@/components/shared/BusinessForm'
import { Modal } from '@/components/shared/BusinessModal'
import { EmptyTable } from '@/components/shared/EmptyContent'
import { LoadingPlaceholder } from '@/components/shared/PageLoading'
import { Panel } from '@/components/shared/layout'
import { RetryableError } from '@/components/shared/RetryableError'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/select'
import { ApiUrls } from '@/data/ApiUrls'
import { Urls } from '@/data/Urls'
import { cursorFrom } from '@/helpers/pagination'
import useGetUser from '@/hooks/useGetUser'
import useAPI from '@/hooks/useAPI'
import { strings } from '@/locales/fr/PlanningView'
import { strings as common } from '@/locales/fr/common'
import { useQuery } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { useEffect, useRef, useState } from 'react'
import { Pager } from './Pager'

const ProjectClosureAction = ({ project, onCloseProject, focusFallback }) => {
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const opener = useRef(null)
  const openRef = useRef(false)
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
        variant="outline"
        onClick={() => {
          setError('')
          setOpen(true)
        }}
      >
        {strings.close}
      </Button>
      {open && (
        <Modal
          open
          onClose={close}
          label={strings.closeProjectTitle}
          opener={opener}
        >
          <BusinessForm
            onSubmit={async () => {
              setError('')
              try {
                await onCloseProject(project)
                close()
              } catch (problem) {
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
            <p>
              {strings.formatString(strings.closeProjectPrompt, project.name)}
            </p>
            <div data-ui="modal-actions">
              <Button type="button" variant="outline" onClick={close}>
                {strings.cancel}
              </Button>
              <Button type="submit">{strings.close}</Button>
            </div>
          </BusinessForm>
        </Modal>
      )}
    </>
  )
}
const ProjectEditAction = ({
  project,
  partners,
  partnerResult,
  onPartnerPage,
  onEdit,
  focusFallback,
}) => {
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const opener = useRef(null)
  const openRef = useRef(false)
  const expectedVersion = useRef(null)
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
        variant="outline"
        size="sm"
        onClick={() => {
          expectedVersion.current = project.version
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
          label={strings.modifyProject}
          opener={opener}
        >
          <BusinessForm
            onSubmit={async (event) => {
              try {
                await onEdit(
                  project,
                  new FormData(event.currentTarget).get('name'),
                  expectedVersion.current,
                )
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
                defaultValue={project.name}
              />
            </label>
            <label>
              {strings.partner} *
              <Select
                name="partner_id"
                required
                defaultValue={project.partner_id}
                disabled
              >
                {partners.map((partner) => (
                  <option value={partner.id} key={partner.id}>
                    {partner.name}
                  </option>
                ))}
              </Select>
            </label>
            <Pager result={partnerResult} onPage={onPartnerPage} />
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

export function Projects({
  result,
  canCreate,
  onSubmit,
  onEdit,
  onClose,
  onProjectPage,
}) {
  const [creating, setCreating] = useState(false)
  const focusFallback = useRef(null)
  const { api } = useAPI()
  const session = useGetUser()
  const [partnerCursor, setPartnerCursor] = useState('')
  const partnerChoices = useQuery({
    queryKey: [
      ApiUrls.partners,
      session.data.user.id,
      { cursor: partnerCursor },
    ],
    queryFn: api.list(ApiUrls.partners, {
      ...(partnerCursor ? { cursor: partnerCursor } : {}),
    }),
    retry: false,
    enabled: canCreate,
  })
  const partnerResult = partnerChoices.data
  const partners = partnerResult || []
  const opener = useRef(null)
  const rows = result || []
  return (
    <Panel as="div" className="border-0 bg-transparent p-0 gap-6">
      <div className="flex justify-between items-center gap-5 flex-wrap [&_form]:flex [&_form]:gap-3 [&_form]:items-end [&_form]:flex-wrap">
        <h1
          ref={focusFallback}
          tabIndex={-1}
          className="rounded-control text-2xl font-semibold text-navy focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary"
        >
          {strings.projects}
        </h1>
        {canCreate && (
          <Button
            ref={opener}
            type="button"
            disabled={!partners.length}
            onClick={() => setCreating(true)}
          >
            {strings.createProject}
          </Button>
        )}
      </div>
      {canCreate && partnerChoices.isError && !creating && (
        <RetryableError onRetry={() => void partnerChoices.refetch()}>
          {strings.unavailablePlanning}
        </RetryableError>
      )}
      {canCreate && (
        <Modal
          open={creating}
          onClose={() => setCreating(false)}
          label={strings.createProject}
          opener={opener}
        >
          <BusinessForm
            key={String(creating)}
            onSubmit={async (event) => {
              await onSubmit(event)
              setCreating(false)
            }}
          >
            {partnerChoices.isError && (
              <RetryableError onRetry={() => void partnerChoices.refetch()}>
                {strings.unavailablePlanning}
              </RetryableError>
            )}
            <label>
              {strings.name} *
              <input name="name" required maxLength="200" />
            </label>
            <label>
              {strings.partner} *
              <Select name="partner_id" required disabled={!partnerResult}>
                {!partnerResult && (
                  <option value="" disabled>
                    {common.loading}
                  </option>
                )}
                {partners.map((p) => (
                  <option value={p.id} key={p.id} disabled={p.active === false}>
                    {p.name}
                  </option>
                ))}
              </Select>
            </label>
            <Pager
              result={partnerResult}
              onPage={(link) =>
                setPartnerCursor(cursorFrom(link, '/partners/'))
              }
            />
            <div data-ui="modal-actions">
              <Button
                type="button"
                variant="outline"
                onClick={() => setCreating(false)}
              >
                {strings.cancel}
              </Button>
              <Button
                type="submit"
                disabled={!partners.some((partner) => partner.active !== false)}
              >
                {strings.save}
              </Button>
            </div>
          </BusinessForm>
        </Modal>
      )}
      {!result ? (
        <LoadingPlaceholder
          label={strings.formatString(common.pageLoading, {
            page: strings.projects,
          })}
        />
      ) : rows.length ? (
        <div className="overflow-x-auto rounded-panel border border-border bg-white">
          <table className="w-full text-left text-sm" data-ui="planning-list">
            <thead className="border-b border-border bg-background text-muted-foreground">
              <tr>
                <th className="p-4 font-medium">{strings.projects}</th>
                <th className="p-4 font-medium">{strings.partner}</th>
                <th className="p-4 font-medium">{strings.state}</th>
                <th className="p-4 font-medium">{strings.actions}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr
                  key={row.id}
                  className="border-b border-border last:border-0"
                >
                  <td className="p-4">
                    <strong className="block font-medium text-navy">
                      {row.name}
                    </strong>
                    <span className="text-xs text-muted-foreground">
                      {row.reference}
                    </span>
                  </td>
                  <td className="p-4">{row.partner_name || '—'}</td>
                  <td className="p-4">
                    <StatusBadge
                      className={
                        row.state === 'active'
                          ? 'bg-selected text-primary'
                          : 'bg-disabled text-muted-foreground'
                      }
                    >
                      {row.state === 'active'
                        ? strings.activeProject
                        : strings.closedProject}
                    </StatusBadge>
                  </td>
                  <td className="p-4">
                    <div className="flex flex-wrap gap-2">
                      {row.allowed_actions.includes('edit') && (
                        <ProjectEditAction
                          project={row}
                          partners={partners}
                          partnerResult={partnerResult}
                          onPartnerPage={(link) =>
                            setPartnerCursor(cursorFrom(link, '/partners/'))
                          }
                          onEdit={onEdit}
                          focusFallback={focusFallback}
                        />
                      )}
                      <Button asChild variant="outline" size="sm">
                        <Link to={Urls.planning} search={{ project: row.id }}>
                          {strings.viewPtas}
                        </Link>
                      </Button>
                      {row.allowed_actions.includes('close') && (
                        <ProjectClosureAction
                          project={row}
                          onCloseProject={onClose}
                          focusFallback={focusFallback}
                        />
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <EmptyTable
          kind="projects"
          columns={['project', 'partner', 'state', 'actionsColumn']}
        />
      )}
      <Pager result={result} onPage={onProjectPage} />
    </Panel>
  )
}
