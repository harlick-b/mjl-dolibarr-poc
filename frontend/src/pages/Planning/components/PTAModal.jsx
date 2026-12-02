import { useEffect, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import useAPI from '@/hooks/useAPI'
import { ApiUrls } from '@/data/ApiUrls'
import useGetUser from '@/hooks/useGetUser'
import { ptaContextUrl, usePTAMutation, usePTAYears } from '@/hooks/usePTAs'
import { sessionKey } from '@/hooks/sessionQuery'
import { Modal } from '@/components/shared/BusinessModal'
import { BusinessForm } from '@/components/shared/BusinessForm'
import { Panel } from '@/components/shared/layout'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/select'
import { RetryableError } from '@/components/shared/RetryableError'
import { cursorFrom } from '@/helpers/pagination'
import { strings } from '@/locales/fr/PTAModal'
import { toast } from 'sonner'
import { Plus } from 'lucide-react'

// Mounted only while open: an edit owns a snapshot and its optimistic version.
export function PTAModal({
  pta: initialPTA,
  project: initialProject,
  opener,
  onClose,
  onSaved,
  onDenied,
}) {
  const [pta] = useState(initialPTA)
  const [project] = useState(initialProject)
  const { api } = useAPI()
  const session = useGetUser().data
  const client = useQueryClient()
  const active = useRef(true)
  useEffect(() => {
    active.current = true
    return () => {
      active.current = false
    }
  }, [])
  const [name, setName] = useState(pta?.name ?? '')
  const [description, setDescription] = useState(pta?.description ?? '')
  const [year, setYear] = useState(
    String(pta?.year ?? new Date().getFullYear()),
  )
  const [selected, setSelected] = useState(project ?? null)
  const [cursor, setCursor] = useState('')
  const [mustReopen, setMustReopen] = useState(false)
  const projects = useQuery({
    queryKey: ['planning', session.user.id, 'pta-project-options', cursor],
    queryFn: async ({ signal }) => {
      try {
        return await api.list(ApiUrls.projects, {
          state: 'active',
          ...(cursor ? { cursor } : {}),
        })({ signal })
      } catch (error) {
        if ([403, 404].includes(error.status) && active.current) {
          onClose()
          onDenied?.()
          client.removeQueries({ queryKey: ['planning', session.user.id] })
        }
        throw error
      }
    },
    enabled: !pta,
  })
  const options = projects.data?.filter((item) => item.state === 'active') ?? []
  // Keep the first visible choice stable if other records arrive during editing.
  if (!selected && options.length) setSelected(options[0])
  const current = selected
  const ptaYears = usePTAYears({
    userId: session.user.id,
    projectId: current?.id,
    enabled: !pta && Boolean(current?.id),
  })
  if (
    !pta &&
    year &&
    ptaYears.isSuccess &&
    ptaYears.data.includes(Number(year))
  ) {
    setYear('')
  }
  const sameSession = () => {
    const currentSession = client.getQueryData(sessionKey)
    return (
      currentSession?.state === 'verified' &&
      currentSession.user.id === session.user.id &&
      currentSession.csrf === session.csrf
    )
  }
  const refreshSaved = () =>
    Promise.all([
      client.invalidateQueries({ queryKey: ['planning', session.user.id] }),
      client.invalidateQueries({ queryKey: ['audit-history'] }),
    ])
  const save = usePTAMutation({
    userId: session.user.id,
    csrf: session.csrf,
    onSuccess: async (result) => {
      if (!sameSession()) return
      await refreshSaved()
      if (active.current && sameSession()) {
        toast.success(pta ? strings.updated : strings.created)
        await onSaved(result)
      }
    },
    onError: async (error) => {
      if (error.name === 'AbortError' || !sameSession()) return
      if (!active.current) {
        await refreshSaved()
        return
      }
      if (
        ['network', 'malformed'].includes(error.kind) ||
        error.status >= 500
      ) {
        // A lost response is not proof of rollback. Read the actual resource
        // before enabling another command; optimistic version/uniqueness still guard it.
        setMustReopen(true)
        try {
          const projectId = pta?.project_id ?? current.id
          const actual = await client.fetchQuery({
            queryKey: [
              'planning',
              session.user.id,
              'pta',
              projectId,
              Number(year),
            ],
            staleTime: 0,
            queryFn: ({ signal }) =>
              api.request(ptaContextUrl(projectId, year), {
                signal,
              }),
          })
          if (!sameSession()) return
          if (!active.current) {
            await refreshSaved()
            return
          }
          if (!actual || !Object.hasOwn(actual, 'pta')) return
          if (
            actual.pta?.name === name.trim() &&
            (actual.pta.description ?? '') === description.trim() &&
            (!pta || actual.pta.version > pta.version)
          ) {
            await Promise.all([
              client.invalidateQueries({
                queryKey: ['planning', session.user.id],
              }),
              client.invalidateQueries({ queryKey: ['audit-history'] }),
            ])
            if (active.current) {
              toast.success(pta ? strings.updated : strings.created)
              await onSaved(actual.pta)
            }
            return
          }
          setMustReopen(
            Boolean(actual.pta && (!pta || actual.pta.version !== pta.version)),
          )
        } catch (readError) {
          if ([403, 404].includes(readError.status) && active.current) {
            onClose()
            onDenied?.()
            client.removeQueries({ queryKey: ['planning', session.user.id] })
          }
        }
      }
      if (active.current)
        await client.invalidateQueries({
          queryKey: ['planning', session.user.id],
        })
    },
  })
  return (
    <Modal
      open
      onClose={onClose}
      label={pta ? strings.edit : strings.create}
      opener={opener}
    >
      <Panel
        as={BusinessForm}
        className="rounded-none border-0 [&_textarea]:min-h-22"
        onSubmit={() =>
          save.save({
            ptaId: pta?.id,
            projectId: current?.id,
            payload: {
              name: name.trim(),
              description: description.trim() || null,
              ...(pta
                ? { expected_version: pta.version }
                : { year: Number(year) }),
            },
          })
        }
      >
        {pta ? (
          <div className="grid grid-cols-2 gap-6 text-sm">
            <div>
              <p className="mb-2 text-xs text-muted-foreground">
                {strings.project}
              </p>
              <p>{project.name}</p>
            </div>
            <div>
              <p className="mb-2 text-xs text-muted-foreground">
                {strings.year}
              </p>
              <p>{pta.year}</p>
            </div>
          </div>
        ) : (
          <>
            <label className="gap-0 text-sm font-normal">
              {strings.project} *
              <Select
                required
                value={current?.id ?? ''}
                disabled={projects.isPending || projects.isError}
                onChange={(event) =>
                  setSelected(
                    options.find((item) => item.id === event.target.value),
                  )
                }
              >
                <option value="">{strings.chooseProject}</option>
                {current && !options.some((item) => item.id === current.id) && (
                  <option value={current.id}>{current.name}</option>
                )}
                {options.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </Select>
            </label>
            {projects.isSuccess && projects.data.count === 0 && (
              <p className="text-sm text-muted-foreground">
                {strings.noProjects}
              </p>
            )}
            {projects.isError && (
              <RetryableError onRetry={() => projects.refetch()}>
                {strings.unavailable}
              </RetryableError>
            )}
            {(projects.data?.next || projects.data?.previous) && (
              <div className="flex justify-end gap-2">
                {['previous', 'next'].map((direction) => (
                  <Button
                    type="button"
                    variant="outline"
                    key={direction}
                    disabled={!projects.data[direction]}
                    onClick={() => {
                      setSelected(current)
                      setCursor(
                        cursorFrom(projects.data[direction], '/projects/'),
                      )
                    }}
                  >
                    {strings[direction]}
                  </Button>
                ))}
              </div>
            )}
            <label className="gap-0 text-sm font-normal">
              {strings.year} *
              <Select
                value={year}
                onChange={(event) => setYear(event.target.value)}
                disabled={ptaYears.isPending || ptaYears.isError}
              >
                <option value="">Sélectionnez une année</option>
                {Array.from({ length: 13 }, (_, index) =>
                  String(new Date().getFullYear() - 2 + index),
                ).map((value) => (
                  <option
                    key={value}
                    value={value}
                    disabled={ptaYears.data?.includes(Number(value))}
                  >
                    {value}
                    {ptaYears.data?.includes(Number(value))
                      ? ' (déjà créé)'
                      : ''}
                  </option>
                ))}
              </Select>
            </label>
            {ptaYears.isFetching && <p role="status">Chargement des années…</p>}
            {ptaYears.isError && (
              <RetryableError onRetry={() => ptaYears.refetch()}>
                Les années des PTA sont indisponibles. Réessayez.
              </RetryableError>
            )}
          </>
        )}
        <label className="gap-4">
          {strings.name} *
          <input
            required
            autoFocus
            maxLength={200}
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </label>
        <label className="gap-4">
          {strings.description}
          <textarea
            maxLength={4000}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
          />
        </label>
        {save.isError && save.error.name !== 'AbortError' && (
          <p role="alert" className="text-sm text-destructive">
            {['network', 'malformed'].includes(save.error.kind) ||
            save.error.status >= 500
              ? strings.uncertain
              : save.error.status === 403
                ? strings.forbidden
                : save.error.code === 'pta_exists'
                  ? strings.duplicate
                  : save.error.code === 'pta_stale'
                    ? strings.stale
                    : save.error.code === 'project_closed'
                      ? strings.projectClosed
                      : strings.failed}
          </p>
        )}
        <div data-ui="modal-actions">
          <Button type="button" variant="outline" onClick={onClose}>
            {strings.cancel}
          </Button>
          <Button
            type="submit"
            disabled={
              mustReopen ||
              !name.trim() ||
              (!pta && (!current || projects.isError || projects.isPending)) ||
              (!pta &&
                (ptaYears.isPending ||
                  !year ||
                  ptaYears.isError ||
                  ptaYears.data?.includes(Number(year)))) ||
              save.error?.code === 'pta_stale'
            }
          >
            {!pta && <Plus size={16} aria-hidden="true" />}
            {pta ? strings.save : strings.createSubmit}
          </Button>
        </div>
      </Panel>
    </Modal>
  )
}
