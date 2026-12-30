import { PageLoading } from '@/components/shared/PageLoading'
import { RetryableError } from '@/components/shared/RetryableError'
import { Button } from '@/components/ui/button'
import { ProjectPTASelector } from '@/components/shared/ProjectPTASelector'
import { Urls } from '@/data/Urls'
import { authorization } from '@/helpers/userRoles'
import useGetUser from '@/hooks/useGetUser'
import { strings } from '@/locales/fr/PlanningView'
import { strings as ptaStrings } from '@/locales/fr/PTAModal'
import { Link, useSearch } from '@tanstack/react-router'
import { Plus } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { ActivityBriefModal } from '../../components/ActivityBriefModal'
import { PlanningActivities } from '../../components/PlanningActivities'
import { PlanningSummary } from '../../components/PlanningSummary'
import { PTAModal } from '../../components/PTAModal'
import { Pager } from './Pager'
import { usePTAYears } from '@/hooks/usePTAs'
import { choosePTAYear } from '@/helpers/pta-years'
import { writePTASelection } from '@/helpers/pta-selection'

export function PTA({
  canReadActivities = true,
  activityFilters,
  reviewLabel,
  context,
  result,
  navigate,
  // exportPending,
  // onExport,
  projects,
  onDenied,
  onProjectPage,
  onActivityPage,
  resetActivityPage,
}) {
  const search = useSearch({ strict: false })
  const [editing, setEditing] = useState(false)
  const [creatingBrief, setCreatingBrief] = useState(null)
  const [switchingProject, setSwitchingProject] = useState('')
  const editPtaOpener = useRef(null)
  const briefOpener = useRef(null)
  const reviewer = !authorization(useGetUser().data).can('planningEdit')
  const user = useGetUser().data
  const years = usePTAYears({
    userId: user?.user?.id,
    projectId: context?.project?.id,
  })
  const availableYears = years.data ?? []
  const destinationYears = usePTAYears({
    userId: user?.user?.id,
    projectId: switchingProject,
    enabled: Boolean(switchingProject),
  })
  useEffect(() => {
    if (!switchingProject || !context) return
    if (destinationYears.isError) return
    if (!destinationYears.isSuccess) return
    const destinationYear =
      choosePTAYear(destinationYears.data, context.year) ??
      new Date().getFullYear()
    const projectId = switchingProject
    void navigate({
      to: Urls.pta,
      params: {
        projectId,
        year: String(destinationYear),
      },
      search: { ...search, agent: '' },
    }).then(() => setSwitchingProject(''))
  }, [
    destinationYears.data,
    destinationYears.isError,
    destinationYears.isSuccess,
    context,
    navigate,
    switchingProject,
    search,
  ])
  useEffect(() => {
    if (!context?.pta?.id) return
    writePTASelection(user?.user, 'planning', {
      project: context.project.id,
      pta: context.year,
    })
  }, [context, user])
  if (!context) return <PageLoading title={strings.annualPlan} />
  return (
    <div className="grid gap-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Link
            to={Urls.planning}
            search={{ all: '1' }}
            className="text-xs text-muted-foreground"
          >
            {strings.allPtas}
          </Link>
          <h1 className="mt-3 text-2xl font-semibold text-navy">
            {context.project.name}
          </h1>
          <dl className="mt-2 grid gap-1 text-sm text-muted-foreground">
            <div>
              <dt className="sr-only">{strings.ptaYear}</dt>
              <dd>PTA {context.year}</dd>
            </div>
            {context.pta?.description && (
              <div>
                <dt className="sr-only">{strings.ptaDescription}</dt>
                <dd>{context.pta.description}</dd>
              </div>
            )}
          </dl>
        </div>
        <div className="flex flex-wrap items-center justify-end gap-2">
          {context.pta?.allowed_actions?.includes('edit') && (
            <Button
              ref={editPtaOpener}
              variant="outline"
              onClick={(event) => {
                editPtaOpener.current = event.currentTarget
                setEditing(true)
              }}
            >
              {ptaStrings.edit}
            </Button>
          )}
          {context.allowed_actions.includes('create_activity') &&
            (reviewer ? (
              <Button
                ref={briefOpener}
                onClick={(event) => {
                  briefOpener.current = event.currentTarget
                  setCreatingBrief({ open: true })
                }}
              >
                <Plus size={16} aria-hidden="true" />
                {strings.addActivityToPta}
              </Button>
            ) : (
              <Button asChild>
                <Link
                  to={Urls.newActivity}
                  params={{
                    projectId: context.project.id,
                    year: String(context.year),
                  }}
                >
                  <Plus size={16} aria-hidden="true" />
                  {strings.addActivityToPta}
                </Link>
              </Button>
            ))}
        </div>
        {editing && (
          <PTAModal
            opener={editPtaOpener}
            onDenied={onDenied}
            pta={context.pta}
            project={context.project}
            onClose={() => {
              setEditing(false)
              setTimeout(() => editPtaOpener.current?.focus(), 0)
            }}
            onSaved={() => {
              setEditing(false)
              setTimeout(() => editPtaOpener.current?.focus(), 0)
            }}
          />
        )}
        {creatingBrief && (
          <ActivityBriefModal
            context={context}
            open={creatingBrief.open}
            opener={briefOpener}
            onClose={(retain) => {
              setCreatingBrief(retain ? { open: false } : null)
              setTimeout(() => briefOpener.current?.focus(), 0)
            }}
            onSaved={() => setCreatingBrief(null)}
            onDenied={onDenied}
          />
        )}
      </header>
      <ProjectPTASelector
        project={context.project}
        projects={projects.data}
        projectDisabled={Boolean(switchingProject)}
        onProjectChange={setSwitchingProject}
        yearValue={String(context.year)}
        yearDisabled={
          years.isPending || years.isError || Boolean(switchingProject)
        }
        onYearChange={(year) =>
          navigate({
            to: Urls.pta,
            params: { projectId: context.project.id, year },
            search: { ...search, agent: '' },
          })
        }
        yearOptions={[
          !availableYears.includes(Number(context.year)) && context.year && (
            <option key={context.year} value={String(context.year)}>
              {context.year}
            </option>
          ),
          ...availableYears.map((year) => (
            <option key={year} value={String(year)}>
              {year}
            </option>
          )),
        ]}
        pagination={<Pager result={projects.data} onPage={onProjectPage} />}
      >
        {switchingProject && destinationYears.isPending && (
          <p role="status" className="pb-2 text-sm text-muted-foreground">
            Chargement des PTA du projet…
          </p>
        )}
        {switchingProject && destinationYears.isError && (
          <div className="flex items-center gap-3 pb-2">
            <RetryableError onRetry={() => destinationYears.refetch()}>
              {strings.unavailablePlanning}
            </RetryableError>
            <Button variant="outline" onClick={() => setSwitchingProject('')}>
              {strings.cancelProjectChange}
            </Button>
          </div>
        )}
        {years.isPending && (
          <p role="status" className="pb-2 text-sm text-muted-foreground">
            Chargement des PTA…
          </p>
        )}
        {years.isError && (
          <RetryableError onRetry={() => years.refetch()}>
            {strings.unavailablePlanning}
          </RetryableError>
        )}
        {projects.isError && (
          <RetryableError onRetry={() => projects.refetch()}>
            {strings.unavailablePlanning}
          </RetryableError>
        )}
      </ProjectPTASelector>
      {!context.pta && (
        <p
          role="status"
          className="w-fit max-w-3xl border-l-4 border-l-primary bg-white px-4 py-3 text-sm"
        >
          {ptaStrings.required}
        </p>
      )}
      <PlanningSummary summary={context.summary} />
      {canReadActivities &&
        (context.pta && !result ? (
          <PageLoading
            title={strings.annualPlan}
            className="min-h-45 rounded-panel border border-border bg-white"
          />
        ) : (
          <PlanningActivities
            result={result}
            year={context.year}
            ptaId={context.pta?.id}
            month={search.month}
            filters={activityFilters}
            reviewLabel={reviewLabel}
            onFilter={(values) => {
              resetActivityPage()
              return navigate({
                search: (current) => ({
                  ...current,
                  ...values,
                }),
              })
            }}
            view={search.view || 'table'}
            onView={(view) =>
              navigate({
                search: (current) => ({
                  ...current,
                  view: view === 'calendar' ? 'calendar' : undefined,
                  month: view === 'calendar' ? current.month : undefined,
                }),
              })
            }
            onMonth={(month) =>
              navigate({ search: (current) => ({ ...current, month }) })
            }
          />
        ))}
      {canReadActivities && search.view !== 'calendar' && (
        <Pager result={result} onPage={onActivityPage} />
      )}
      {/* PTA exports are temporarily hidden. Keep this rendering block ready
      to restore when the export actions are approved for display again.
      {context.pta && (
        <div className="flex flex-wrap gap-2">
          {['csv', 'xlsx', 'pdf'].map((format) => (
            <Button
              key={format}
              variant="outline"
              size="sm"
              disabled={exportPending}
              onClick={() => onExport(format)}
            >
              {
                strings[
                  {
                    csv: 'exportPtaCsv',
                    xlsx: 'exportPtaExcel',
                    pdf: 'exportPtaPdf',
                  }[format]
                ]
              }
            </Button>
          ))}
        </div>
      )} */}
    </div>
  )
}
