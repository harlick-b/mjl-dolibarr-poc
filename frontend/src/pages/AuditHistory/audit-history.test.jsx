import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryHistory } from '@tanstack/react-router'
import { afterEach, expect, test, vi } from 'vitest'
import { App, makeRouter } from '@/App/router'

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

test('validator browses the sanitized global history', async () => {
  const calls = []
  let exported = false
  const createObjectURL = vi.fn(() => 'blob:history')
  const revokeObjectURL = vi.fn()
  const NativeURL = URL
  class DownloadURL extends NativeURL {}
  DownloadURL.createObjectURL = createObjectURL
  DownloadURL.revokeObjectURL = revokeObjectURL
  vi.stubGlobal('URL', DownloadURL)
  const click = vi
    .spyOn(HTMLAnchorElement.prototype, 'click')
    .mockImplementation(() => {})
  vi.stubGlobal(
    'fetch',
    vi.fn((url, options = {}) => {
      const path = String(url)
      calls.push([path, options])
      if (path.includes('/auth/session'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'csrf',
              user: {
                id: 'validator',
                email: 'user@example.test',
                role: 'VALIDATEUR_DEFINITIF',
              },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          ),
        )
      if (path.includes('/reports/audit/exports')) {
        exported = true
        return Promise.resolve(
          new Response('csv', {
            headers: {
              'Content-Type': 'text/csv',
              'Content-Disposition':
                'attachment; filename="sigre-historique-audit-test.csv"',
            },
          }),
        )
      }
      const exportEvent = exported
        ? [
            {
              id: 13,
              occurred_at: '2028-02-08T09:01:00Z',
              action: 'audit.export',
              label: 'Historique exporté',
              outcome: 'ok',
              actor: {
                id: 'validator',
                email: 'validator@example.test',
              },
              activity: null,
            },
          ]
        : []
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: 2 + exportEvent.length,
            data: [
              ...exportEvent,
              {
                id: 12,
                occurred_at: '2028-02-08T09:00:00Z',
                action: 'activity.closed',
                label: 'Activité clôturée',
                outcome: 'ok',
                actor: {
                  id: 'validator',
                  email: 'validator@example.test',
                },
                activity: {
                  id: 'activity-1',
                  reference: 'ACT-001',
                  name: 'Formation',
                  approved_revision_id: 'revision-1',
                },
              },
              {
                id: 11,
                occurred_at: '2028-02-07T09:00:00Z',
                action: 'future.event',
                label: 'Événement enregistré',
                outcome: 'future_outcome',
                actor: null,
                activity: null,
              },
            ],
            next: `${window.location.origin}/api/v1/audit-events/?limit=60&cursor=next-page`,
            previous: null,
          }),
        ),
      )
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/history'] }),
  )
  render(<App router={router} />)
  await screen.findByText('Activité clôturée')
  expect(screen.getByRole('heading', { name: 'Historique' })).toBeVisible()
  expect(screen.getByText('Activité clôturée')).toBeVisible()
  expect(screen.getByText('Événement enregistré')).toBeVisible()
  expect(screen.getByText('Résultat enregistré')).toBeVisible()
  expect(screen.getByRole('link', { name: /ACT-001/ })).toHaveAttribute(
    'href',
    '/execution/activities/activity-1',
  )
  expect(screen.queryByRole('button', { name: /Exporter/ })).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'Filtres' }))
  await userEvent.click(
    screen.getByRole('button', { name: /Date de début de période/ }),
  )
  fireEvent.change(screen.getByLabelText('Date de début de période'), {
    target: { value: '2028-02-01' },
  })
  await waitFor(() =>
    expect(calls.some(([path]) => path.includes('date_from=2028-02-01'))).toBe(
      true,
    ),
  )
  const online = vi.spyOn(window.navigator, 'onLine', 'get')
  online.mockReturnValue(false)
  await userEvent.click(screen.getByRole('button', { name: 'Exporter le CSV' }))
  expect(calls.some(([path]) => path.includes('/reports/audit/exports'))).toBe(
    false,
  )
  await waitFor(() =>
    expect(
      screen.getByRole('button', { name: 'Exporter le CSV' }),
    ).toBeEnabled(),
  )
  online.mockReturnValue(true)
  await userEvent.click(screen.getByRole('button', { name: 'Exporter le CSV' }))
  await waitFor(() => expect(createObjectURL).toHaveBeenCalled())
  expect(click).toHaveBeenCalled()
  expect(revokeObjectURL).toHaveBeenCalledWith('blob:history')
  const exportCalls = calls.filter(([path]) =>
    path.includes('/reports/audit/exports'),
  )
  expect(exportCalls).toHaveLength(1)
  expect(exportCalls[0][1]).toEqual(
    expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({ format: 'csv' }),
    }),
  )
  expect(await screen.findByText('Historique exporté')).toBeVisible()
  await userEvent.click(
    screen.getAllByRole('button', { name: 'Suivant' }).at(-1),
  )
  await waitFor(() =>
    expect(calls.some(([path]) => path.includes('cursor=next-page'))).toBe(
      true,
    ),
  )
  await act(async () => {
    await router.navigate({
      to: '/history',
      search: { action: 'activity.closed' },
    })
  })
  await waitFor(() =>
    expect(
      calls.some(
        ([path]) =>
          path.includes('action=activity.closed') &&
          !path.includes('cursor=next-page'),
      ),
    ).toBe(true),
  )
  expect(
    calls.some(
      ([path]) =>
        path.includes('action=activity.closed') &&
        path.includes('cursor=next-page'),
    ),
  ).toBe(false)
  expect(router.state.location.search).toEqual({ action: 'activity.closed' })
  expect(router.state.location.search.cursor).toBeUndefined()
  window.dispatchEvent(new Event('offline'))
  expect(
    await screen.findByRole('heading', { name: 'Connexion indisponible' }),
  ).toBeVisible()
  expect(screen.queryByText('Activité clôturée')).not.toBeInTheDocument()
  window.dispatchEvent(new Event('online'))
  expect(await screen.findByText('Activité clôturée')).toBeVisible()
})

test('ordinary business roles cannot open the global history', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(() =>
      Promise.resolve(
        new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: 'agent',
              email: 'user@example.test',
              role: 'AGENT_SAISIE',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        ),
      ),
    ),
  )
  render(
    <App
      router={makeRouter(createMemoryHistory({ initialEntries: ['/history'] }))}
    />,
  )
  expect(await screen.findByRole('alert')).toHaveTextContent('Accès refusé')
  expect(
    screen.getByRole('link', { name: 'Retour à mon espace' }),
  ).toBeVisible()
})

test.each(['read', 'export', 'options'])(
  'History %s denial clears cached pages and blocks late export delivery',
  async (denial) => {
    let denied = false
    let finishExport
    const createObjectURL = vi.fn()
    vi.stubGlobal(
      'URL',
      class extends URL {
        static createObjectURL = createObjectURL
      },
    )
    vi.stubGlobal(
      'fetch',
      vi.fn((url) => {
        const path = String(url)
        if (path.includes('/auth/session'))
          return Promise.resolve(
            new Response(
              JSON.stringify({
                state: 'verified',
                csrf: 'csrf',
                user: {
                  id: 'validator',
                  email: 'validator@example.test',
                  role: 'VALIDATEUR_DEFINITIF',
                },
                expires_at: new Date(Date.now() + 60000).toISOString(),
              }),
            ),
          )
        if (path.includes('/reports/audit/exports')) {
          if (denial === 'export')
            return Promise.resolve(
              new Response(JSON.stringify({ code: 'forbidden' }), {
                status: 403,
              }),
            )
          return new Promise((resolve) => {
            finishExport = resolve
          })
        }
        const options = path.includes('/filter-options')
        if (
          denied &&
          ((denial === 'read' && !options) || (denial === 'options' && options))
        )
          return Promise.resolve(
            new Response(JSON.stringify({ code: 'forbidden' }), {
              status: 403,
            }),
          )
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: options
                ? [{ id: 'option', label: 'Private filter' }]
                : [
                    {
                      id: 1,
                      occurred_at: '2028-02-08T09:00:00Z',
                      label: 'Private history event',
                      outcome: 'ok',
                      actor: null,
                      activity: null,
                    },
                  ],
              next: null,
              previous: null,
            }),
          ),
        )
      }),
    )
    const router = makeRouter(
      createMemoryHistory({ initialEntries: ['/history'] }),
    )
    const client = router.options.context.queryClient
    render(<App router={router} />)
    await screen.findByText('Private history event')
    await userEvent.click(screen.getByRole('button', { name: 'Filtres' }))
    await waitFor(() =>
      expect(
        client
          .getQueriesData({ queryKey: ['filter-options'] })
          .filter(([, data]) => data?.[0]?.label === 'Private filter'),
      ).toHaveLength(4),
    )
    client.setQueryData(['audit-history', 'validator', 'older'], {
      data: ['private older page'],
    })
    client.setQueryData(
      ['filter-options', 'validator', '/audit-events/filter-options', 'older'],
      { data: ['private option'] },
    )
    await userEvent.click(
      screen.getByRole('button', { name: 'Exporter le CSV' }),
    )
    if (denial !== 'export') {
      await waitFor(() => expect(finishExport).toBeTypeOf('function'))
      denied = true
      void client.invalidateQueries({
        queryKey: denial === 'read' ? ['audit-history'] : ['filter-options'],
      })
    }
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent('Accès refusé'),
    )
    expect(screen.queryByText('Private history event')).not.toBeInTheDocument()
    expect(
      client
        .getQueriesData({ queryKey: ['audit-history'] })
        .every(([, data]) => data === undefined),
    ).toBe(true)
    expect(
      client
        .getQueriesData({ queryKey: ['filter-options'] })
        .every(([, data]) => data === undefined),
    ).toBe(true)
    if (finishExport)
      finishExport(
        new Response('private csv', {
          headers: { 'Content-Type': 'text/csv' },
        }),
      )
    await new Promise((resolve) => setTimeout(resolve, 30))
    expect(createObjectURL).not.toHaveBeenCalled()
  },
)

test('validator uses dossier rows and opens the paginated dossier drawer', async () => {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
  }
  vi.stubGlobal(
    'fetch',
    vi.fn((url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'csrf',
              user: {
                id: 'validator',
                email: 'validator@example.test',
                role: 'VALIDATEUR_DEFINITIF',
              },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          ),
        )
      if (path.includes('/audit-groups/activity/activity-1/events/'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: [
                {
                  id: 21,
                  action: 'activity.submitted',
                  label: 'Activité soumise',
                  occurred_at: '2028-02-08T09:00:00Z',
                  outcome: 'ok',
                  actor: { full_name: 'Aïcha Agent' },
                  facts: [
                    { field: 'Montant (F CFA)', before: null, after: '900000' },
                  ],
                  changes: [],
                },
              ],
              next: null,
              previous: null,
            }),
          ),
        )
      if (path.includes('/audit-groups/'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: [
                {
                  record_type: 'activity',
                  record_id: 'activity-1',
                  label: 'Activité',
                  name: 'Sessions communales',
                  reference: 'MJL-A013',
                  current_status: 'execution_pending_validation',
                  current_status_label: 'Réalisation à prévalider',
                  project: { id: 'project-1', name: 'Protection de l’enfant' },
                  pta: null,
                  activity: null,
                  latest_event: {
                    id: 21,
                    label: 'Activité soumise',
                    occurred_at: '2028-02-08T09:00:00Z',
                  },
                  event_count: 1,
                },
              ],
              next: null,
              previous: null,
            }),
          ),
        )
      return Promise.resolve(
        new Response(JSON.stringify({ object: 'list', count: 0, data: [] })),
      )
    }),
  )
  render(
    <App
      router={makeRouter(createMemoryHistory({ initialEntries: ['/history'] }))}
    />,
  )
  expect(await screen.findByText('Sessions communales')).toBeVisible()
  expect(screen.getByText('Réalisation à prévalider')).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'Consulter' }))
  expect(
    (await screen.findAllByText('Activité soumise')).length,
  ).toBeGreaterThan(1)
  expect(screen.getByText(/900.*000 F CFA/)).toBeVisible()
})
