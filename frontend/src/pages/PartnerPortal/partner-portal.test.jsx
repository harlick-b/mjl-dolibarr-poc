import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import { createMemoryHistory } from '@tanstack/react-router'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { App, makeRouter } from '@/App/router'
import { ApiUrls } from '@/data/ApiUrls'

beforeEach(() => {
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
})

afterEach(() => {
  delete HTMLDialogElement.prototype.showModal
  delete HTMLDialogElement.prototype.close
  window.dispatchEvent(new Event('online'))
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

test('a Partner sees only the read-only portfolio projection', async () => {
  let ficheDownloads = 0
  let resolveLateDownload
  let denyProjects = false
  const createObjectURL = vi.fn(() => 'blob:partner-fiche')
  const revokeObjectURL = vi.fn()
  const NativeURL = URL
  class DownloadURL extends NativeURL {}
  DownloadURL.createObjectURL = createObjectURL
  DownloadURL.revokeObjectURL = revokeObjectURL
  vi.stubGlobal('URL', DownloadURL)
  const downloadClick = vi
    .spyOn(HTMLAnchorElement.prototype, 'click')
    .mockImplementation(() => {})
  vi.stubGlobal(
    'fetch',
    vi.fn((url) => {
      const path = String(url)
      let body
      if (path.includes('/auth/session'))
        body = {
          state: 'verified',
          csrf: 'fixture',
          user: {
            id: 'partner-user',
            email: 'user@example.test',
            role: 'PARTENAIRE',
            partner_id: 'partner-1',
          },
          expires_at: new Date(Date.now() + 60_000).toISOString(),
        }
      else if (path.endsWith('/partner-portal/profile/'))
        body = { id: 'partner-1', name: 'Partenaire Démonstration' }
      else if (path.includes('/partner-portal/projects/?'))
        if (denyProjects)
          return Promise.resolve(new Response('{}', { status: 403 }))
        else
          body = {
            object: 'list',
            count: 1,
            data: [
              {
                id: 'project-1',
                reference: 'PRJ-2027-001',
                name: 'Projet Santé',
                state: 'active',
              },
            ],
            next: null,
            previous: null,
          }
      else if (path.includes('/projects/project-1/ptas'))
        body = {
          object: 'list',
          count: 1,
          data: [
            {
              id: 'pta-1',
              year: 2027,
              metrics: {
                pta_id: 'pta-1',
                as_of: '2027-10-30T10:00:00Z',
                physical: { closed_activities: 1, approved_activities: 2 },
                financial: {
                  closed_spending: '90000',
                  approved_allocation: '120000',
                },
              },
            },
          ],
          next: null,
          previous: null,
        }
      else if (path.includes('/ptas/pta-1/activities'))
        body = {
          object: 'list',
          count: 1,
          data: [
            {
              id: 'activity-1',
              reference: 'ACT-001',
              name: 'Campagne de santé',
              planned_start: '2027-01-10',
              planned_end: '2027-03-10',
              allocation: '120000',
              state: 'closed',
              approved_revision: 1,
            },
          ],
          next: null,
          previous: null,
        }
      else if (path.endsWith('/activities/activity-1/'))
        body = {
          id: 'activity-1',
          reference: 'ACT-001',
          name: 'Campagne de santé',
          description: 'Consultations communautaires approuvées.',
          planned_start: '2027-01-10',
          planned_end: '2027-03-10',
          allocation: '120000',
          state: 'closed',
          approved_revision: 2,
          context: {
            partner: 'Partenaire Démonstration',
            project_reference: 'PRJ-2027-001',
            project: 'Projet Santé',
            year: 2027,
          },
          tasks: [
            {
              name: 'Consultations',
              description: 'Trois journées de consultations.',
              allocation: '120000',
              final_spending: '90000',
            },
          ],
          decisions: [
            {
              kind: 'initial',
              revision: 1,
              decided_at: '2027-01-05T10:00:00Z',
            },
            {
              kind: 'amendment',
              revision: 2,
              decided_at: '2027-02-05T10:00:00Z',
            },
          ],
          finance: {
            approved_allocation: '120000',
            final_spending: '90000',
            zero_spending: false,
            confirmed_transfer_amount: '90000',
            confirmed_transfer_date: '2027-03-11',
            reversement_required: '30000',
            reversement_amount: '30000',
            reversement_date: '2027-03-12',
            closed_at: '2027-03-13T10:00:00Z',
          },
        }
      else if (path.endsWith('/activities/activity-1/fiche.pdf'))
        if (++ficheDownloads === 3)
          return new Promise((resolve) => {
            resolveLateDownload = () =>
              resolve(
                new Response('late partner pdf', {
                  headers: {
                    'Content-Type': 'application/pdf',
                    'Content-Disposition':
                      'attachment; filename="late-partner-fiche.pdf"',
                  },
                }),
              )
          })
        else if (ficheDownloads === 2)
          return Promise.resolve(new Response('{}', { status: 403 }))
        else
          return Promise.resolve(
            new Response('partner pdf', {
              headers: {
                'Content-Type': 'application/pdf',
                'Content-Disposition':
                  'attachment; filename="sigre-fiche-partenaire-ACT-001.pdf"',
              },
            }),
          )
      else return Promise.resolve(new Response('{}', { status: 404 }))
      return Promise.resolve(new Response(JSON.stringify(body)))
    }),
  )

  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/partner'] }),
  )
  render(<App router={router} />)

  expect(
    await screen.findByRole('heading', {
      name: 'Bonjour, Partenaire Démonstration',
    }),
  ).toBeVisible()
  expect(screen.getByText('Espace Partenaire · Lecture seule')).toBeVisible()
  const navigation = screen.getByRole('navigation', {
    name: 'Espace Partenaire',
  })
  expect(within(navigation).getAllByRole('link')).toHaveLength(3)
  expect(screen.getByRole('button', { name: 'Mon compte' })).toBeVisible()
  expect(await screen.findByText('Projet Santé')).toBeVisible()
  expect(await screen.findByText('Campagne de santé')).toBeVisible()
  expect(screen.getByText('1 activité clôturée sur 2')).toBeVisible()
  expect(
    within(navigation).getByRole('link', { name: 'Exports' }),
  ).toHaveAttribute('href', '/partner/exports')
  expect(screen.queryByText(/pièce jointe/i)).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Voir le détail' }))
  expect(
    await screen.findByText('Consultations communautaires approuvées.'),
  ).toBeVisible()
  expect(screen.getByText('Trois journées de consultations.')).toBeVisible()
  expect(screen.getByText('Modification approuvée')).toBeVisible()
  expect(screen.queryByText(/Révision [0-9]+/)).not.toBeInTheDocument()
  expect(screen.getByText(/10 janvier 2027/)).toBeVisible()
  expect(screen.getByText(/5 février 2027/)).toBeVisible()
  expect(screen.getAllByText(/90.000 F CFA/).length).toBeGreaterThan(0)
  expect(screen.getAllByText(/30.000 F CFA/).length).toBeGreaterThanOrEqual(2)
  expect(screen.getByText(/11 mars 2027/)).toBeVisible()
  expect(screen.getByText(/12 mars 2027/)).toBeVisible()
  expect(screen.getByText('13 mars 2027')).toBeVisible()
  expect(screen.queryByText(/commentaire interne/i)).not.toBeInTheDocument()
  expect(screen.queryByText(/pièce jointe/i)).not.toBeInTheDocument()
  fireEvent.click(
    screen.getByRole('button', { name: 'Consulter la fiche PDF' }),
  )
  await waitFor(() => expect(createObjectURL).toHaveBeenCalledOnce())
  expect(
    await screen.findByTitle('Fiche de suivi de l’activité - Aperçu'),
  ).toHaveAttribute('src', 'blob:partner-fiche')
  expect(downloadClick).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: 'Télécharger' }))
  expect(downloadClick).toHaveBeenCalledOnce()
  fireEvent.click(screen.getAllByRole('button', { name: 'Fermer' })[0])
  expect(revokeObjectURL).toHaveBeenCalledWith('blob:partner-fiche')
  fireEvent.click(
    screen.getByRole('button', { name: 'Consulter la fiche PDF' }),
  )
  await waitFor(() =>
    expect(
      router.options.context.queryClient.getQueryData([
        'partner-portal',
        'partner-user',
        'detail',
        'activity-1',
      ]),
    ).toBeNull(),
  )
  expect(
    router.options.context.queryClient.getQueriesData({
      queryKey: ['partner-portal', 'partner-user', 'documents', 'activity-1'],
    }),
  ).toEqual([])
  expect(
    screen.queryByRole('button', { name: 'Consulter la fiche PDF' }),
  ).not.toBeInTheDocument()
  await act(() =>
    router.options.context.queryClient.refetchQueries({
      queryKey: ['partner-portal', 'partner-user', 'detail', 'activity-1'],
    }),
  )
  fireEvent.click(
    await screen.findByRole('button', { name: 'Consulter la fiche PDF' }),
  )
  await waitFor(() => expect(resolveLateDownload).toBeTypeOf('function'))
  denyProjects = true
  await act(() =>
    router.options.context.queryClient.refetchQueries({
      queryKey: ['partner-portal', 'partner-user', 'projects'],
    }),
  )
  resolveLateDownload()
  expect(await screen.findByRole('alert')).toHaveTextContent('indisponible')
  await waitFor(() => expect(createObjectURL).toHaveBeenCalledOnce())
})

test('Partner detail distinguishes unfinished and validated-zero finance', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn((url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'partner-user',
                email: 'user@example.test',
                role: 'PARTENAIRE',
              },
              expires_at: new Date(Date.now() + 60_000).toISOString(),
            }),
          ),
        )
      if (path.endsWith('/partner-portal/profile/'))
        return Promise.resolve(
          new Response(JSON.stringify({ id: 'p1', name: 'Partenaire' })),
        )
      if (path.includes('/partner-portal/projects/?'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: [
                {
                  id: 'project-1',
                  reference: 'PRJ-001',
                  name: 'Projet',
                  state: 'active',
                },
              ],
              next: null,
              previous: null,
            }),
          ),
        )
      if (path.includes('/projects/project-1/ptas'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: [
                {
                  id: 'pta-1',
                  year: 2027,
                  metrics: {
                    physical: {
                      closed_activities: 1,
                      approved_activities: 2,
                    },
                    financial: {
                      closed_spending: '0',
                      approved_allocation: '200000',
                    },
                  },
                },
              ],
              next: null,
              previous: null,
            }),
          ),
        )
      if (path.includes('/ptas/pta-1/activities'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 2,
              data: [
                {
                  id: 'open',
                  reference: 'ACT-OPEN',
                  name: 'Activité en cours',
                  planned_start: '2027-01-01',
                  planned_end: '2027-02-01',
                  allocation: '100000',
                  state: 'approved',
                  approved_revision: 1,
                },
                {
                  id: 'zero',
                  reference: 'ACT-ZERO',
                  name: 'Activité sans dépense',
                  planned_start: '2027-03-01',
                  planned_end: '2027-04-01',
                  allocation: '100000',
                  state: 'closed',
                  approved_revision: 1,
                },
              ],
              next: null,
              previous: null,
            }),
          ),
        )
      const activityId = path.endsWith('/activities/open/')
        ? 'open'
        : path.endsWith('/activities/zero/')
          ? 'zero'
          : null
      if (activityId) {
        const zero = activityId === 'zero'
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: activityId,
              reference: zero ? 'ACT-ZERO' : 'ACT-OPEN',
              name: zero ? 'Activité sans dépense' : 'Activité en cours',
              description: 'Description approuvée.',
              planned_start: zero ? '2027-03-01' : '2027-01-01',
              planned_end: zero ? '2027-04-01' : '2027-02-01',
              allocation: '100000',
              state: zero ? 'closed' : 'approved',
              approved_revision: 1,
              context: {
                partner: 'Partenaire',
                project_reference: 'PRJ-001',
                project: 'Projet',
                year: 2027,
              },
              tasks: [],
              decisions: [
                {
                  kind: 'initial',
                  revision: 1,
                  decided_at: '2027-01-01T10:00:00Z',
                },
              ],
              finance: zero
                ? {
                    approved_allocation: '100000',
                    final_spending: '0',
                    zero_spending: true,
                    confirmed_transfer_amount: null,
                    confirmed_transfer_date: null,
                    reversement_required: '0',
                    reversement_amount: null,
                    reversement_date: null,
                    closed_at: '2027-04-03T10:00:00Z',
                  }
                : null,
            }),
          ),
        )
      }
      return Promise.resolve(new Response('{}', { status: 404 }))
    }),
  )
  render(
    <App
      router={makeRouter(createMemoryHistory({ initialEntries: ['/partner'] }))}
    />,
  )
  const openRow = (await screen.findByText('Activité en cours')).closest('li')
  fireEvent.click(
    within(openRow).getByRole('button', { name: 'Voir le détail' }),
  )
  expect(
    await screen.findByText(
      'Le résultat financier sera disponible après la clôture.',
    ),
  ).toBeVisible()
  const zeroRow = screen.getByText('Activité sans dépense').closest('li')
  fireEvent.click(
    within(zeroRow).getByRole('button', { name: 'Voir le détail' }),
  )
  expect(await screen.findByText('Dépense nulle validée')).toBeVisible()
  expect(screen.getByText('Aucun virement requis')).toBeVisible()
  expect(screen.getByText('Aucun reversement requis')).toBeVisible()
  expect(screen.getByText('3 avril 2027')).toBeVisible()
  expect(screen.getAllByText(/0 F CFA/).length).toBeGreaterThanOrEqual(2)
})

test('offline invalidation removes the Partner portfolio immediately', async () => {
  let sessionUnavailable = false
  vi.stubGlobal(
    'fetch',
    vi.fn((url) => {
      const path = String(url)
      if (path.includes('/auth/session') && sessionUnavailable)
        return Promise.resolve(new Response('{}', { status: 503 }))
      if (path.includes('/auth/session'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'partner-user',
                email: 'user@example.test',
                role: 'PARTENAIRE',
                partner_id: 'partner-1',
              },
              expires_at: new Date(Date.now() + 60_000).toISOString(),
            }),
          ),
        )
      if (path.endsWith('/partner-portal/profile/'))
        return Promise.resolve(
          new Response(
            JSON.stringify({ id: 'partner-1', name: 'Donnée privée' }),
          ),
        )
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: 0,
            data: [],
            next: null,
            previous: null,
          }),
        ),
      )
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/partner'] }),
  )
  render(<App router={router} />)
  expect(await screen.findByText('Bonjour, Donnée privée')).toBeVisible()
  await act(async () => window.dispatchEvent(new Event('offline')))
  expect(screen.queryByText('Bonjour, Donnée privée')).not.toBeInTheDocument()
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Connexion indisponible',
  )
  expect(
    router.options.context.queryClient
      .getQueriesData({ queryKey: ['partner-portal'] })
      .every(([, data]) => data === undefined),
  ).toBe(true)
  sessionUnavailable = true
  fireEvent(window, new Event('online'))
  expect(
    await screen.findByText(
      'Le service est momentanément indisponible. Votre accès local a été fermé. Actualisez la page pour revenir au formulaire de connexion.',
    ),
  ).toBeVisible()
  expect(screen.queryByText('Bonjour, Donnée privée')).not.toBeInTheDocument()
  expect(
    screen.queryByRole('button', { name: 'Réessayer la connexion' }),
  ).not.toBeInTheDocument()
  expect(router.state.location.pathname).toBe('/login')
})

test('a denied portal read removes that view without invalidating the session', async () => {
  let projects = 0
  vi.stubGlobal(
    'fetch',
    vi.fn((url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'partner-user',
                email: 'user@example.test',
                role: 'PARTENAIRE',
              },
              expires_at: new Date(Date.now() + 60_000).toISOString(),
            }),
          ),
        )
      if (path.endsWith('/partner-portal/profile/'))
        return Promise.resolve(
          new Response(JSON.stringify({ id: 'p1', name: 'Donnée privée' })),
        )
      if (path.includes('/partner-portal/projects/?')) {
        projects += 1
        return Promise.resolve(
          projects === 1
            ? new Response(
                JSON.stringify({
                  object: 'list',
                  count: 0,
                  data: [],
                  next: null,
                  previous: null,
                }),
              )
            : new Response('{}', { status: 403 }),
        )
      }
      return Promise.resolve(new Response('{}', { status: 404 }))
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/partner'] }),
  )
  const view = render(<App router={router} />)
  expect(await screen.findByText('Bonjour, Donnée privée')).toBeVisible()
  const client = router.options.context.queryClient
  client.setQueryData(
    ['partner-portal', 'partner-user', 'projects', 'older'],
    Object.assign([{ id: 'private-project', name: 'Projet privé conservé' }], {
      object: 'list',
      count: 1,
      next: null,
      previous: null,
    }),
  )
  client.setQueryData(
    ['partner-portal', 'partner-user', 'ptas', 'private-project', ''],
    { data: [{ id: 'private-pta' }] },
  )
  view.unmount()
  await client.invalidateQueries({
    queryKey: ['partner-portal'],
  })
  render(<App router={router} />)
  expect(await screen.findByRole('alert')).toHaveTextContent('indisponible')
  expect(screen.queryByText('Bonjour, Donnée privée')).toBeNull()
  expect(
    client
      .getQueriesData({ queryKey: ['partner-portal', 'partner-user'] })
      .every(([, data]) => data === null),
  ).toBe(true)
})

test('a denied profile refetch removes its identity and dependent projections', async () => {
  let denyProfile = false
  let deferProjects = false
  let releaseProjects
  vi.stubGlobal(
    'fetch',
    vi.fn((url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'partner-user',
                email: 'partner@example.test',
                role: 'PARTENAIRE',
              },
              expires_at: new Date(Date.now() + 60_000).toISOString(),
            }),
          ),
        )
      if (path.endsWith('/partner-portal/profile/'))
        return Promise.resolve(
          denyProfile
            ? new Response('{}', { status: 403 })
            : new Response(JSON.stringify({ id: 'p1', name: 'Donnée privée' })),
        )
      if (deferProjects && path.includes('/partner-portal/projects/?'))
        return new Promise((resolve) => {
          releaseProjects = () =>
            resolve(
              new Response(
                JSON.stringify({
                  object: 'list',
                  count: 1,
                  data: [{ id: 'late-project', name: 'Projet privé tardif' }],
                  next: null,
                  previous: null,
                }),
              ),
            )
        })
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: 0,
            data: [],
            next: null,
            previous: null,
          }),
        ),
      )
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/partner'] }),
  )
  render(<App router={router} />)
  expect(await screen.findByText('Bonjour, Donnée privée')).toBeVisible()
  const client = router.options.context.queryClient
  const projectsKey = ['partner-portal', 'partner-user', 'projects', '']
  await waitFor(() => expect(client.getQueryData(projectsKey)).toBeDefined())

  deferProjects = true
  const lateProjects = client.refetchQueries({ queryKey: projectsKey })
  await waitFor(() => expect(releaseProjects).toBeTypeOf('function'))
  denyProfile = true
  await act(async () =>
    client.invalidateQueries({
      queryKey: [ApiUrls.partnerPortalProfile, 'partner-user'],
    }),
  )

  expect(await screen.findByRole('alert')).toHaveTextContent('indisponible')
  expect(screen.queryByText('Bonjour, Donnée privée')).not.toBeInTheDocument()
  expect(client.getQueryData(['auth', 'session']).state).toBe('verified')
  expect(
    client.getQueryData([ApiUrls.partnerPortalProfile, 'partner-user']),
  ).toBeNull()
  expect(
    client
      .getQueriesData({ queryKey: ['partner-portal', 'partner-user'] })
      .every(([, data]) => data === null),
  ).toBe(true)
  await act(async () => {
    releaseProjects()
    await lateProjects
  })
  expect(client.getQueryData(projectsKey)).toBeNull()
  expect(screen.queryByText('Projet privé tardif')).not.toBeInTheDocument()
})

test('an initially offline portal never requests private portfolio data', async () => {
  vi.spyOn(window.navigator, 'onLine', 'get').mockReturnValue(false)
  const fetch = vi.fn((url) => {
    if (String(url).includes('/auth/session'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'fixture',
            user: {
              id: 'partner-user',
              email: 'user@example.test',
              role: 'PARTENAIRE',
            },
          }),
        ),
      )
    return Promise.resolve(new Response('{}'))
  })
  vi.stubGlobal('fetch', fetch)
  render(
    <App
      router={makeRouter(createMemoryHistory({ initialEntries: ['/partner'] }))}
    />,
  )
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Connexion indisponible',
  )
  expect(
    fetch.mock.calls.every(
      ([url]) => !String(url).includes('/partner-portal/'),
    ),
  ).toBe(true)
})

test('portal pagination follows server cursors without changing the URL', async () => {
  const fetch = vi.fn((url) => {
    const path = String(url)
    if (path.includes('/auth/session'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'fixture',
            user: {
              id: 'partner-user',
              email: 'user@example.test',
              role: 'PARTENAIRE',
            },
            expires_at: new Date(Date.now() + 60_000).toISOString(),
          }),
        ),
      )
    if (path.endsWith('/partner-portal/profile/'))
      return Promise.resolve(
        new Response(JSON.stringify({ id: 'p1', name: 'Partenaire' })),
      )
    if (path.includes('/partner-portal/projects/?')) {
      const second = path.includes('cursor=second')
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: 2,
            data: [
              {
                id: second ? 'project-2' : 'project-1',
                reference: second ? 'PRJ-002' : 'PRJ-001',
                name: second ? 'Projet Deux' : 'Projet Un',
                state: 'active',
              },
            ],
            next: second
              ? null
              : '/api/v1/partner-portal/projects/?limit=60&cursor=second',
            previous: second
              ? '/api/v1/partner-portal/projects/?limit=60'
              : null,
          }),
        ),
      )
    }
    return Promise.resolve(
      new Response(
        JSON.stringify({
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        }),
      ),
    )
  })
  vi.stubGlobal('fetch', fetch)
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/partner'] }),
  )
  render(<App router={router} />)
  expect(await screen.findByText('Projet Un')).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: 'Suivant' }))
  expect(await screen.findByText('Projet Deux')).toBeVisible()
  await waitFor(() =>
    expect(
      fetch.mock.calls.some(([url]) => String(url).includes('cursor=second')),
    ).toBe(true),
  )
  expect(screen.getByRole('button', { name: 'Précédent' })).toBeEnabled()
  expect(router.state.location.search).toEqual({})

  fireEvent.click(screen.getByRole('button', { name: 'Précédent' }))
  expect(await screen.findByText('Projet Un')).toBeVisible()
  await act(async () => {
    await router.navigate({
      to: '/partner',
      search: { project: 'project-2' },
    })
  })
  expect(await screen.findByText('Projet Deux')).toBeVisible()
  expect(router.state.location.search).toEqual({ project: 'project-2' })
})

test.each([403, 503])(
  'a copied Partner selection reports resolver failure %s instead of an empty portfolio',
  async (status) => {
    const list = (data, next = null) => ({
      object: 'list',
      count: data.length,
      data,
      next,
      previous: null,
    })
    let failedResolverRequested = false
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url) => {
        const path = String(url)
        if (path.includes('/auth/session'))
          return new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'partner-user',
                email: 'partner@example.test',
                role: 'PARTENAIRE',
              },
              expires_at: new Date(Date.now() + 60_000).toISOString(),
            }),
          )
        if (path.endsWith('/partner-portal/profile/'))
          return new Response(
            JSON.stringify({ id: 'partner', name: 'Partenaire' }),
          )
        const request = new URL(path, window.location.origin)
        if (
          request.pathname.endsWith('/partner-portal/projects/') &&
          request.searchParams.get('cursor') === 'next'
        ) {
          failedResolverRequested = true
          return new Response('{}', { status })
        }
        if (path.includes('/partner-portal/projects/?'))
          return new Response(
            JSON.stringify(
              list(
                [{ id: 'project-1', name: 'Projet Un' }],
                '/api/v1/partner-portal/projects/?limit=60&cursor=next',
              ),
            ),
          )
        return new Response(JSON.stringify(list([])))
      }),
    )
    const router = makeRouter(
      createMemoryHistory({
        initialEntries: ['/partner?project=project-copied'],
      }),
    )
    render(<App router={router} />)
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'momentanément indisponible',
    )
    expect(failedResolverRequested).toBe(true)
    expect(screen.queryByText('Aucun projet')).not.toBeInTheDocument()
    if (status === 403) {
      const cachedPortalQueries = router.options.context.queryClient
        .getQueryCache()
        .findAll({ queryKey: ['partner-portal', 'partner-user'] })
      const failedResolver = cachedPortalQueries.find(
        (query) => query.queryKey[2] === 'selected-project',
      )
      expect(failedResolver?.state.status).toBe('error')
      expect(
        cachedPortalQueries
          .filter((query) => query !== failedResolver)
          .every((query) => query.state.data == null),
      ).toBe(true)
    }
  },
)

test('a copied Partner selection keeps loading until its first page resolves', async () => {
  let resolveProjects
  let markProjectsRequested
  const projects = new Promise((resolve) => {
    resolveProjects = resolve
  })
  const projectsRequested = new Promise((resolve) => {
    markProjectsRequested = resolve
  })
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'fixture',
            user: {
              id: 'partner-user',
              email: 'partner@example.test',
              role: 'PARTENAIRE',
            },
            expires_at: new Date(Date.now() + 60_000).toISOString(),
          }),
        )
      if (path.endsWith('/partner-portal/profile/'))
        return new Response(
          JSON.stringify({ id: 'partner', name: 'Partenaire' }),
        )
      if (path.includes('/partner-portal/projects/?')) {
        markProjectsRequested()
        return projects
      }
      return new Response(
        JSON.stringify({ data: [], next: null, previous: null }),
      )
    }),
  )
  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: ['/partner?project=project-copied'],
        }),
      )}
    />,
  )

  await projectsRequested
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()

  await act(async () => {
    resolveProjects(
      new Response(
        JSON.stringify({
          object: 'list',
          count: 1,
          data: [{ id: 'project-copied', name: 'Projet copié' }],
          next: null,
          previous: null,
        }),
      ),
    )
  })
  expect(await screen.findByText('Projet copié')).toBeVisible()
})

test('a denied copied Project cancels late sibling portfolio reads', async () => {
  let projectReads = 0
  let releaseLateRead
  let denySelectedProject
  vi.stubGlobal(
    'fetch',
    vi.fn((url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'partner-user',
                email: 'partner@example.test',
                role: 'PARTENAIRE',
              },
              expires_at: new Date(Date.now() + 60_000).toISOString(),
            }),
          ),
        )
      if (path.endsWith('/partner-portal/profile/'))
        return Promise.resolve(
          new Response(JSON.stringify({ id: 'partner', name: 'Partenaire' })),
        )
      if (path.includes('/partner-portal/projects/?')) {
        projectReads += 1
        if (projectReads > 1)
          return new Promise((resolve) => {
            denySelectedProject = () =>
              resolve(new Response('{}', { status: 404 }))
          })
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: [{ id: 'visible-project', name: 'Projet visible' }],
              next: '/api/v1/partner-portal/projects/?limit=60&cursor=next',
              previous: null,
            }),
          ),
        )
      }
      return Promise.resolve(new Response('{}', { status: 404 }))
    }),
  )
  const router = makeRouter(
    createMemoryHistory({
      initialEntries: ['/partner?project=missing-project'],
    }),
  )
  const client = router.options.context.queryClient
  render(<App router={router} />)
  await waitFor(() => expect(denySelectedProject).toBeTypeOf('function'))
  const lateRead = client
    .fetchQuery({
      queryKey: [
        'partner-portal',
        'partner-user',
        'ptas',
        'visible-project',
        '',
      ],
      queryFn: () =>
        new Promise((resolve) => {
          releaseLateRead = () =>
            resolve({ data: [{ id: 'late-private-pta' }] })
        }),
    })
    .catch(() => null)

  denySelectedProject()
  expect(await screen.findByRole('alert')).toHaveTextContent('indisponible')
  expect(projectReads).toBe(2)
  releaseLateRead()
  await lateRead
  expect(
    client
      .getQueriesData({ queryKey: ['partner-portal', 'partner-user'] })
      .every(([, data]) => data === null),
  ).toBe(true)
})

test('a denied PTA collection cancels late dependent reads and clears every retained page', async () => {
  let ptaReads = 0
  let denyPtas
  let releaseLateActivity
  const page = (data, next = null) => ({
    object: 'list',
    count: data.length,
    data,
    next,
    previous: null,
  })
  vi.stubGlobal(
    'fetch',
    vi.fn((url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'partner-user',
                email: 'partner@example.test',
                role: 'PARTENAIRE',
              },
              expires_at: new Date(Date.now() + 60_000).toISOString(),
            }),
          ),
        )
      if (path.endsWith('/partner-portal/profile/'))
        return Promise.resolve(
          new Response(JSON.stringify({ id: 'partner', name: 'Partenaire' })),
        )
      if (path.includes('/partner-portal/projects/?'))
        return Promise.resolve(
          new Response(
            JSON.stringify(
              page([
                {
                  id: 'project-1',
                  reference: 'PRJ-001',
                  name: 'Projet',
                  state: 'active',
                },
              ]),
            ),
          ),
        )
      if (path.includes('/projects/project-1/ptas/?')) {
        ptaReads += 1
        if (ptaReads > 1)
          return new Promise((resolve) => {
            denyPtas = () => resolve(new Response('{}', { status: 403 }))
          })
        return Promise.resolve(
          new Response(
            JSON.stringify(
              page([
                {
                  id: 'pta-1',
                  year: 2027,
                  metrics: {
                    physical: {
                      closed_activities: 0,
                      approved_activities: 1,
                    },
                    financial: {
                      closed_spending: '0',
                      approved_allocation: '100',
                    },
                  },
                },
              ]),
            ),
          ),
        )
      }
      if (path.includes('/ptas/pta-1/activities/?'))
        return Promise.resolve(new Response(JSON.stringify(page([]))))
      return Promise.resolve(new Response('{}', { status: 404 }))
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/partner'] }),
  )
  const client = router.options.context.queryClient
  render(<App router={router} />)
  expect(await screen.findByRole('heading', { name: 'PTA 2027' })).toBeVisible()
  client.setQueryData(
    ['partner-portal', 'partner-user', 'ptas', 'project-1', 'older'],
    Object.assign([{ id: 'private-pta' }], {
      object: 'list',
      count: 1,
      next: null,
      previous: null,
    }),
  )
  client.setQueryData(
    ['partner-portal', 'partner-user', 'activities', 'private-pta', ''],
    { data: [{ id: 'private-activity' }] },
  )
  const lateRead = client
    .fetchQuery({
      queryKey: [
        'partner-portal',
        'partner-user',
        'activities',
        'pta-1',
        'late',
      ],
      queryFn: () =>
        new Promise((resolve) => {
          releaseLateActivity = () =>
            resolve({ data: [{ id: 'late-private-activity' }] })
        }),
    })
    .catch(() => null)

  void client.invalidateQueries({
    queryKey: ['partner-portal', 'partner-user', 'ptas', 'project-1', ''],
    exact: true,
  })
  await waitFor(() => expect(denyPtas).toBeTypeOf('function'))
  await act(async () => denyPtas())
  await waitFor(() =>
    expect(
      client
        .getQueriesData({ queryKey: ['partner-portal', 'partner-user'] })
        .every(([, data]) => data === null),
    ).toBe(true),
  )
  releaseLateActivity()
  await lateRead

  expect(client.getQueryData(['auth', 'session'])?.user?.role).toBe(
    'PARTENAIRE',
  )
  expect(
    client
      .getQueriesData({ queryKey: ['partner-portal', 'partner-user'] })
      .every(([, data]) => data === null),
  ).toBe(true)
})

test('a copied PTA URL resolves the requested year across cursor pages', async () => {
  const ptaRequests = []
  const page = (data, next = null, previous = null) => ({
    object: 'list',
    count: 2,
    data,
    next,
    previous,
  })
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'fixture',
            user: {
              id: 'partner-user',
              email: 'partner@example.test',
              role: 'PARTENAIRE',
            },
            expires_at: new Date(Date.now() + 60_000).toISOString(),
          }),
        )
      if (path.endsWith('/partner-portal/profile/'))
        return new Response(
          JSON.stringify({ id: 'partner', name: 'Partenaire' }),
        )
      if (path.includes('/partner-portal/projects/?'))
        return new Response(
          JSON.stringify({
            object: 'list',
            count: 1,
            data: [
              {
                id: 'project-1',
                reference: 'PRJ-001',
                name: 'Projet',
                state: 'active',
              },
            ],
            next: null,
            previous: null,
          }),
        )
      if (path.includes('/projects/project-1/ptas/?')) {
        ptaRequests.push(path)
        const metrics = {
          physical: { closed_activities: 0, approved_activities: 1 },
          financial: { closed_spending: '0', approved_allocation: '100' },
        }
        return new Response(
          JSON.stringify(
            path.includes('cursor=next')
              ? page(
                  [{ id: 'pta-2', year: 2028, metrics }],
                  null,
                  '/api/v1/partner-portal/projects/project-1/ptas/?limit=60&cursor=previous',
                )
              : page(
                  [{ id: 'pta-1', year: 2027, metrics }],
                  '/api/v1/partner-portal/projects/project-1/ptas/?limit=60&cursor=next',
                ),
          ),
        )
      }
      if (path.includes('/ptas/pta-2/activities/?'))
        return new Response(
          JSON.stringify({
            object: 'list',
            count: 0,
            data: [],
            next: null,
            previous: null,
          }),
        )
      return new Response('{}', { status: 404 })
    }),
  )

  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: ['/partner?project=project-1&pta=pta-2'],
        }),
      )}
    />,
  )

  expect(await screen.findByRole('heading', { name: 'PTA 2028' })).toBeVisible()
  expect(ptaRequests).toHaveLength(2)
  expect(ptaRequests[1]).toContain(
    '/api/v1/partner-portal/projects/project-1/ptas/?limit=60&cursor=next',
  )
})

test('a denied Activity collection cancels late dependent reads and clears retained pages', async () => {
  let activityReads = 0
  let denyActivities
  let releaseLateDetail
  const page = (data) => ({
    object: 'list',
    count: data.length,
    data,
    next: null,
    previous: null,
  })
  vi.stubGlobal(
    'fetch',
    vi.fn((url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'partner-user',
                email: 'partner@example.test',
                role: 'PARTENAIRE',
              },
              expires_at: new Date(Date.now() + 60_000).toISOString(),
            }),
          ),
        )
      if (path.endsWith('/partner-portal/profile/'))
        return Promise.resolve(
          new Response(JSON.stringify({ id: 'partner', name: 'Partenaire' })),
        )
      if (path.includes('/partner-portal/projects/?'))
        return Promise.resolve(
          new Response(
            JSON.stringify(
              page([
                {
                  id: 'project-1',
                  reference: 'PRJ-001',
                  name: 'Projet',
                  state: 'active',
                },
              ]),
            ),
          ),
        )
      if (path.includes('/projects/project-1/ptas/?'))
        return Promise.resolve(
          new Response(
            JSON.stringify(
              page([
                {
                  id: 'pta-1',
                  year: 2027,
                  metrics: {
                    physical: {
                      closed_activities: 0,
                      approved_activities: 1,
                    },
                    financial: {
                      closed_spending: '0',
                      approved_allocation: '100',
                    },
                  },
                },
              ]),
            ),
          ),
        )
      if (path.includes('/ptas/pta-1/activities/?')) {
        activityReads += 1
        if (activityReads > 1)
          return new Promise((resolve) => {
            denyActivities = () => resolve(new Response('{}', { status: 403 }))
          })
        return Promise.resolve(
          new Response(
            JSON.stringify(
              page([
                {
                  id: 'activity-1',
                  reference: 'ACT-001',
                  name: 'Activité visible',
                  planned_start: '2027-01-01',
                  planned_end: '2027-02-01',
                  allocation: '100',
                  state: 'approved',
                  approved_revision: 1,
                },
              ]),
            ),
          ),
        )
      }
      return Promise.resolve(new Response('{}', { status: 404 }))
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/partner'] }),
  )
  const client = router.options.context.queryClient
  render(<App router={router} />)
  expect(await screen.findByText('Activité visible')).toBeVisible()
  client.setQueryData(
    ['partner-portal', 'partner-user', 'activities', 'pta-1', 'older'],
    Object.assign([{ id: 'private-activity' }], {
      object: 'list',
      count: 1,
      next: null,
      previous: null,
    }),
  )
  client.setQueryData(
    ['partner-portal', 'partner-user', 'detail', 'private-activity'],
    { id: 'private-activity', name: 'Détail privé' },
  )
  const lateRead = client
    .fetchQuery({
      queryKey: ['partner-portal', 'partner-user', 'documents', 'activity-1'],
      queryFn: () =>
        new Promise((resolve) => {
          releaseLateDetail = () =>
            resolve({ data: [{ id: 'late-private-document' }] })
        }),
    })
    .catch(() => null)

  void client.invalidateQueries({
    queryKey: ['partner-portal', 'partner-user', 'activities', 'pta-1', ''],
    exact: true,
  })
  await waitFor(() => expect(denyActivities).toBeTypeOf('function'))
  await act(async () => denyActivities())
  await waitFor(() =>
    expect(
      client
        .getQueriesData({ queryKey: ['partner-portal', 'partner-user'] })
        .every(([, data]) => data === null),
    ).toBe(true),
  )
  releaseLateDetail()
  await lateRead

  expect(client.getQueryData(['auth', 'session'])?.user?.role).toBe(
    'PARTENAIRE',
  )
  expect(
    client
      .getQueriesData({ queryKey: ['partner-portal', 'partner-user'] })
      .every(([, data]) => data === null),
  ).toBe(true)
})

test('a copied Activity URL resolves the requested item across cursor pages', async () => {
  const activityRequests = []
  let selectedDetailRequested = false
  const page = (data, next = null, previous = null, count = data.length) => ({
    object: 'list',
    count,
    data,
    next,
    previous,
  })
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'fixture',
            user: {
              id: 'partner-user',
              email: 'partner@example.test',
              role: 'PARTENAIRE',
            },
            expires_at: new Date(Date.now() + 60_000).toISOString(),
          }),
        )
      if (path.endsWith('/partner-portal/profile/'))
        return new Response(
          JSON.stringify({ id: 'partner', name: 'Partenaire' }),
        )
      if (path.includes('/partner-portal/projects/?'))
        return new Response(
          JSON.stringify(
            page([
              {
                id: 'project-1',
                reference: 'PRJ-001',
                name: 'Projet',
                state: 'active',
              },
            ]),
          ),
        )
      if (path.includes('/projects/project-1/ptas/?'))
        return new Response(
          JSON.stringify(
            page([
              {
                id: 'pta-1',
                year: 2027,
                metrics: {
                  physical: {
                    closed_activities: 0,
                    approved_activities: 2,
                  },
                  financial: {
                    closed_spending: '0',
                    approved_allocation: '200',
                  },
                },
              },
            ]),
          ),
        )
      if (path.includes('/ptas/pta-1/activities/?')) {
        activityRequests.push(path)
        const item = (id, name) => ({
          id,
          reference: id === 'activity-2' ? 'ACT-002' : 'ACT-001',
          name,
          planned_start: '2027-01-01',
          planned_end: '2027-02-01',
          allocation: '100',
          state: 'approved',
          approved_revision: 1,
        })
        return new Response(
          JSON.stringify(
            path.includes('cursor=next')
              ? page(
                  [item('activity-2', 'Activité copiée')],
                  null,
                  '/api/v1/partner-portal/ptas/pta-1/activities/?limit=60&cursor=previous',
                  2,
                )
              : page(
                  [item('activity-1', 'Activité initiale')],
                  '/api/v1/partner-portal/ptas/pta-1/activities/?limit=60&cursor=next',
                  null,
                  2,
                ),
          ),
        )
      }
      if (path.endsWith('/partner-portal/activities/activity-2/')) {
        selectedDetailRequested = true
        return new Response('{}')
      }
      return new Response('{}', { status: 404 })
    }),
  )

  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: [
            '/partner?project=project-1&pta=pta-1&activity=activity-2',
          ],
        }),
      )}
    />,
  )

  await waitFor(() => expect(selectedDetailRequested).toBe(true))
  expect(activityRequests).toHaveLength(2)
  expect(activityRequests[1]).toContain(
    '/api/v1/partner-portal/ptas/pta-1/activities/?limit=60&cursor=next',
  )
})

test('a copied Partner URL cannot display an Activity from another PTA', async () => {
  const page = (data) => ({
    object: 'list',
    count: data.length,
    data,
    next: null,
    previous: null,
  })
  const fetch = vi.fn(async (url) => {
    const path = String(url)
    if (path.includes('/auth/session'))
      return new Response(
        JSON.stringify({
          state: 'verified',
          csrf: 'fixture',
          user: {
            id: 'partner-user',
            email: 'partner@example.test',
            role: 'PARTENAIRE',
          },
          expires_at: new Date(Date.now() + 60_000).toISOString(),
        }),
      )
    if (path.endsWith('/partner-portal/profile/'))
      return new Response(JSON.stringify({ id: 'partner', name: 'Partenaire' }))
    if (path.includes('/partner-portal/projects/?'))
      return new Response(
        JSON.stringify(
          page([
            {
              id: 'project-1',
              reference: 'PRJ-001',
              name: 'Projet Un',
              state: 'active',
            },
          ]),
        ),
      )
    if (path.includes('/projects/project-1/ptas/?'))
      return new Response(
        JSON.stringify(
          page([
            {
              id: 'pta-1',
              year: 2027,
              metrics: {
                physical: { closed_activities: 0, approved_activities: 1 },
                financial: {
                  closed_spending: '0',
                  approved_allocation: '100',
                },
              },
            },
          ]),
        ),
      )
    if (path.includes('/ptas/pta-1/activities/?'))
      return new Response(
        JSON.stringify(
          page([
            {
              id: 'local-activity',
              reference: 'ACT-001',
              name: 'Activité locale',
              planned_start: '2027-01-01',
              planned_end: '2027-01-31',
              allocation: '100',
              state: 'approved',
            },
          ]),
        ),
      )
    return new Response(JSON.stringify(page([])))
  })
  vi.stubGlobal('fetch', fetch)

  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: [
            '/partner?project=project-1&pta=pta-1&activity=foreign-activity',
          ],
        }),
      )}
    />,
  )

  expect(await screen.findByText('Activité locale')).toBeVisible()
  await waitFor(() =>
    expect(
      fetch.mock.calls.some(([url]) =>
        String(url).endsWith('/partner-portal/activities/foreign-activity/'),
      ),
    ).toBe(false),
  )
})

test('a verified Partner can enter the portal from the profile sidebar', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn((url) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            String(url).endsWith('/auth/profile/')
              ? {
                  full_name: 'Partner Test',
                  first_name: 'Partner',
                  last_name: 'Test',
                  email: 'partner@example.test',
                  role: 'PARTENAIRE',
                }
              : {
                  state: 'verified',
                  csrf: 'csrf',
                  user: {
                    id: 'partner-user',
                    email: 'partner@example.test',
                    role: 'PARTENAIRE',
                    partner_id: 'partner-1',
                  },
                  expires_at: new Date(Date.now() + 60_000).toISOString(),
                },
          ),
        ),
      ),
    ),
  )
  render(
    <App
      router={makeRouter(
        createMemoryHistory({ initialEntries: ['/identity'] }),
      )}
    />,
  )
  expect(await screen.findByLabelText('Adresse email')).toHaveValue(
    'partner@example.test',
  )
  expect(
    await screen.findByRole('link', {
      name: 'Mes projets',
    }),
  ).toHaveAttribute('href', '/partner')
})
