import {
  render,
  screen,
  userEvent,
  createMemoryHistory,
  expect,
  test,
  vi,
  App,
  cursorFrom,
  makeExecutionRouter,
  detail,
} from './execution.test-support'

test('execution explorer searches assigned Agents and shows readable active filters', async () => {
  const user = userEvent.setup()
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      const path = String(url)
      let body = {
        object: 'list',
        count: 0,
        data: [],
        next: null,
        previous: null,
      }
      if (path.includes('/auth/session'))
        body = {
          state: 'verified',
          csrf: 'csrf',
          user: {
            id: 'validator',
            email: 'validator@example.test',
            role: 'VALIDATEUR_DEFINITIF',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        }
      else if (path.includes('/execution/agents'))
        body = {
          ...body,
          count: 1,
          data: [{ id: 'agent-1', label: 'Agent de test' }],
        }
      else if (path.includes('/ptas/pta-1/execution'))
        body = {
          ...body,
          count: 1,
          data: [
            {
              ...detail({ started: true, completed: true }),
              project_name: 'Justice des mineurs',
              approved_revision_number: 1,
              agents: ['Agent de test'],
              closure_blockers: ['disbursement_not_settled'],
              execution_paused: true,
              pause_reason: 'disbursement_frozen',
            },
          ],
        }
      return new Response(JSON.stringify(body))
    }),
  )
  const router = makeExecutionRouter(
    createMemoryHistory({ initialEntries: ['/execution/pta-1'] }),
  )
  render(<App router={router} />)

  expect(
    await screen.findByRole('columnheader', { name: 'Réalisation physique' }),
  ).toBeVisible()
  expect(
    screen.getByRole('columnheader', { name: 'Exécution financière' }),
  ).toBeVisible()
  expect(
    screen.getByRole('columnheader', { name: 'Suivi administratif' }),
  ).toBeVisible()
  expect(screen.getByText('1 / 1 tâche terminée')).toBeVisible()
  expect(screen.getByText('sur 100 000 F CFA autorisés')).toBeVisible()
  expect(screen.getByText('Décaissement à finaliser')).toBeVisible()
  expect(screen.queryByText('Réalisation suspendue')).not.toBeInTheDocument()
  expect(screen.queryByText(/Révision 1/)).not.toBeInTheDocument()
  expect(
    screen.getByRole('searchbox', {
      name: 'Rechercher par intitulé ou référence…',
    }),
  ).toBeVisible()

  const agent = await screen.findByLabelText('Agent affecté · 0')
  await user.click(screen.getByRole('button', { name: 'Filtres' }))
  expect(screen.getByText('Période de l’activité')).toBeVisible()
  expect(
    screen.getByText('Activités dont les dates croisent cette période.'),
  ).toBeVisible()
  expect(
    screen.getByRole('button', { name: 'Du : Choisir une date' }),
  ).toBeVisible()
  expect(
    screen.queryByRole('button', { name: 'Voir les résultats' }),
  ).not.toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'Fermer' }))
  await user.click(agent)
  await user.click(screen.getByRole('option', { name: 'Agent de test' }))
  expect(
    fetch.mock.calls.some(([url]) =>
      String(url).includes('/ptas/pta-1/execution/agents/'),
    ),
  ).toBe(true)
  expect(
    await screen.findByRole('button', {
      name: 'Retirer le filtre Agent affecté',
    }),
  ).toHaveTextContent('Agent de test')
  await user.click(
    screen.getByRole('button', { name: 'Autorisation à examiner' }),
  )
  expect(
    screen.getByRole('button', { name: 'Retirer le filtre Réalisation' }),
  ).toHaveTextContent('Autorisation à examiner')
})

test('execution explorer keeps the selected activity period in its API request', async () => {
  const requests = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      requests.push(String(url))
      const body = String(url).includes('/auth/session')
        ? {
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: 'agent',
              email: 'agent@example.test',
              role: 'AGENT_SAISIE',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }
        : { object: 'list', count: 0, data: [], next: null, previous: null }
      return new Response(JSON.stringify(body))
    }),
  )
  const router = makeExecutionRouter(
    createMemoryHistory({
      initialEntries: ['/execution/pta-1?from=2026-07-01&to=2026-09-30'],
    }),
  )
  render(<App router={router} />)

  await screen.findByText('0 activité')
  expect(screen.getByText('Aucune activité trouvée')).toBeVisible()
  expect(
    screen.getByText(
      'Aucune activité ne correspond à votre recherche ou aux filtres appliqués.',
    ),
  ).toBeVisible()
  expect(screen.getAllByRole('button', { name: 'Réinitialiser' })).toHaveLength(
    1,
  )
  expect(
    requests.some(
      (url) =>
        url.includes('/ptas/pta-1/execution/?') &&
        url.includes('from=2026-07-01') &&
        url.includes('to=2026-09-30'),
    ),
  ).toBe(true)
})

test('realization cursors reject foreign and malformed links', () => {
  expect(
    cursorFrom(
      'http://localhost:3000/api/v1/activities/activity-1/virement-requests/?cursor=next',
      '/activities/activity-1/virement-requests/',
    ),
  ).toBe('next')
  expect(
    cursorFrom(
      'https://example.test/api/v1/activities/activity-1/virement-requests/?cursor=forged',
      '/activities/activity-1/virement-requests/',
    ),
  ).toBe('')
  expect(
    cursorFrom('not a valid URL', '/activities/activity-1/virement-requests/'),
  ).toBe('')
})
