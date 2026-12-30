import { Urls } from '@/data/Urls'
import { useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useSearch } from '@tanstack/react-router'
import { useAccess } from '@/context/AccessProvider'
import { AccessDeniedState } from '@/components/shared/AccessDeniedState'
import { Button } from '@/components/ui/button'
import { Pagination } from '@/components/shared/Pagination'
import { PTAModal } from '../components/PTAModal'
import { strings as metadata } from '@/locales/fr/PTAModal'
import { EmptyTable } from '@/components/shared/EmptyContent'
import { PageLoading } from '@/components/shared/PageLoading'
import { RetryableError } from '@/components/shared/RetryableError'
import { formatXof } from '@/helpers/format'
import { cursorFrom } from '@/helpers/pagination'
import { strings } from '@/locales/fr/PlanningView'
import { usePTAList } from '@/hooks/usePTAs'
import { readPTASelection } from '@/helpers/pta-selection'

export function PlanningIndex() {
  const client = useQueryClient()
  const { user, can } = useAccess()
  const search = useSearch({ strict: false })
  const navigate = useNavigate()
  const remembered = readPTASelection(user, 'planning')
  const rememberedProject = remembered?.project || ''
  const rememberedPta = remembered?.pta || ''
  useEffect(() => {
    if (search.all === '1' || search.project || !rememberedProject) return
    void navigate({
      to: Urls.pta,
      params: { projectId: rememberedProject, year: rememberedPta },
      search: { restored: '1' },
      replace: true,
    })
  }, [navigate, rememberedProject, rememberedPta, search.all, search.project])
  const [open, setOpen] = useState(false)
  const [cursorState, setCursorState] = useState({ scope: '', value: '' })
  const cursor =
    cursorState.scope === (search.project || '') ? cursorState.value : ''
  const ptaOpener = useRef(null)
  const ptas = usePTAList({
    userId: user.id,
    projectId: search.project || '',
    cursor,
    onDenied: () => {
      setOpen(false)
      void client.cancelQueries({ queryKey: ['planning', user.id] })
      client.removeQueries({ queryKey: ['planning', user.id] })
    },
  })
  const denied = ptas.isError && [403, 404].includes(ptas.error?.status)
  const path = search.project ? `/projects/${search.project}/ptas/` : '/ptas/'
  const move = (link) =>
    setCursorState({
      scope: search.project || '',
      value: cursorFrom(link, path),
    })
  if (denied) return <AccessDeniedState role={user.role} />
  return (
    <div className="grid gap-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold text-navy">
          {strings.planningIndex}
        </h1>
        {can('ptaManagement') && (
          <Button
            ref={ptaOpener}
            className="justify-self-end"
            onClick={(event) => {
              ptaOpener.current = event.currentTarget
              setOpen(true)
            }}
          >
            {metadata.create}
          </Button>
        )}
      </header>
      {(search.project || search.all === '1') && (
        <Link
          to={Urls.planning}
          search={{ all: '1' }}
          className="text-sm text-primary"
        >
          {strings.allPtas}
        </Link>
      )}
      {ptas.isPending ? (
        <PageLoading title={strings.annualPlan} />
      ) : ptas.isError ? (
        <RetryableError onRetry={() => ptas.refetch()}>
          {strings.unavailablePlanning}
        </RetryableError>
      ) : !ptas.data.length ? (
        <EmptyTable
          kind="ptas"
          columns={[
            'projectPartner',
            'pta',
            'activitiesColumn',
            'validation',
            'budget',
          ]}
        />
      ) : (
        <div className="overflow-x-auto rounded-panel border border-border bg-white">
          <table className="w-full min-w-190 text-left text-sm">
            <thead className="border-b border-border bg-background">
              <tr>
                {[
                  strings.projectPartner,
                  'PTA',
                  metadata.activities,
                  strings.validation,
                  strings.approvedBudget,
                  '',
                ].map((label, i) => (
                  <th className="px-3 py-3 font-medium" key={i}>
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {ptas.data.map((row) => (
                <tr
                  key={row.id}
                  className="border-b border-border align-top last:border-0"
                >
                  <td className="px-3 py-3">
                    <Link
                      className="font-medium text-primary"
                      to={Urls.pta}
                      params={{
                        projectId: row.project_id,
                        year: String(row.year),
                      }}
                    >
                      {row.project_name}
                    </Link>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {strings.partnerLabel}: {row.partner_name}
                    </p>
                    {row.project_state === 'closed' && (
                      <p className="mt-1 text-xs text-muted-foreground">
                        {metadata.closed}
                      </p>
                    )}
                  </td>
                  <td className="px-3 py-3">
                    <p className="font-semibold">{row.year}</p>
                    <p className="mt-1 font-medium">{row.name}</p>
                    {row.description && (
                      <p className="mt-1 max-w-80 text-xs text-muted-foreground">
                        {row.description}
                      </p>
                    )}
                  </td>
                  <td className="px-3 py-3">
                    {row.summary?.activities ?? '-'}
                  </td>
                  <td className="px-3 py-3">
                    {row.summary ? (
                      <>
                        {row.summary.approved}{' '}
                        {strings.approvedCount.toLowerCase()}
                        <p className="mt-1 text-xs text-muted-foreground">
                          {row.summary.review}{' '}
                          {strings.reviewCount.toLowerCase()}
                        </p>
                        <p className="mt-1 text-xs text-muted-foreground">
                          {row.summary.correction}{' '}
                          {strings.correctionCount.toLowerCase()}
                        </p>
                      </>
                    ) : (
                      '-'
                    )}
                  </td>
                  <td className="px-3 py-3 text-right">
                    {row.summary
                      ? formatXof(row.summary.approved_allocation)
                      : '-'}
                  </td>
                  <td className="px-3 py-3">
                    <Button asChild variant="outline" size="sm">
                      <Link
                        to={Urls.pta}
                        params={{
                          projectId: row.project_id,
                          year: String(row.year),
                        }}
                      >
                        {strings.consultPta}
                      </Link>
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Pagination
        label={strings.ptaPages}
        className="justify-end"
        canPrevious={Boolean(ptas.data?.previous)}
        canNext={Boolean(ptas.data?.next)}
        onPrevious={() => move(ptas.data.previous)}
        onNext={() => move(ptas.data.next)}
        previousLabel={strings.previousPage}
        nextLabel={strings.nextPage}
      />
      {open && (
        <PTAModal
          opener={ptaOpener}
          onDenied={() => {
            setOpen(false)
            void ptas.refetch()
          }}
          onClose={() => {
            setOpen(false)
            setTimeout(() => ptaOpener.current?.focus(), 0)
          }}
          onSaved={(pta) =>
            navigate({
              to: Urls.pta,
              params: { projectId: pta.project_id, year: String(pta.year) },
            })
          }
        />
      )}
    </div>
  )
}
