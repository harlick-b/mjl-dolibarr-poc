import { Select } from '@/components/ui/select'
import { strings } from '@/locales/fr/PlanningView'

// Selection and pagination stay owned by each route; this shares their presentation.
export function ProjectPTASelector({
  project,
  projects = [],
  onProjectChange,
  projectDisabled,
  yearValue,
  yearOptions,
  onYearChange,
  yearDisabled,
  pagination,
  children,
}) {
  return (
    <section
      className="grid min-w-0 gap-3"
      aria-label={strings.projectPtaSelection}
    >
      <div className="grid min-w-0 grid-cols-[minmax(0,1fr)_10rem] items-end gap-4 max-[520px]:grid-cols-1">
        <label className="grid min-w-0 gap-2 text-sm font-medium">
          {strings.project}
          <Select
            className="w-full min-w-0"
            value={project?.id || ''}
            disabled={projectDisabled}
            onChange={(event) => onProjectChange(event.target.value)}
          >
            {!project && <option value="">{strings.selectProject}</option>}
            {project && !projects.some((row) => row.id === project.id) && (
              <option value={project.id}>{project.name}</option>
            )}
            {projects.map((row) => (
              <option key={row.id} value={row.id}>
                {row.name}
              </option>
            ))}
          </Select>
        </label>
        {yearOptions && (
          <label className="grid min-w-0 gap-2 text-sm font-medium">
            {strings.ptaYear}
            <Select
              className="w-full min-w-0"
              value={yearValue}
              disabled={yearDisabled}
              onChange={(event) => onYearChange(event.target.value)}
            >
              {yearOptions}
            </Select>
          </label>
        )}
      </div>
      {(project?.partner_name || pagination) && (
        <div className="flex min-w-0 flex-wrap items-center justify-between gap-3">
          {project?.partner_name && (
            <p className="min-w-0 break-words text-sm text-muted-foreground">
              {strings.partnerLabel} : {project.partner_name}
            </p>
          )}
          {pagination}
        </div>
      )}
      {children}
    </section>
  )
}
