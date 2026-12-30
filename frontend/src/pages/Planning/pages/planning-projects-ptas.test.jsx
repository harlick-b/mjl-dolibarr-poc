import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
  userEvent,
  createMemoryHistory,
  expect,
  test,
  vi,
  App,
  makeRouter,
  annualPageFetch,
  renderAnnualPage,
  renderProjectsForClosure,
} from './planning.test-support'

test('the annual plan stays in page loading until its Activity list is ready', async () => {
  let resolveActivities
  const baseFetch = annualPageFetch(vi.fn())
  const fetch = vi.fn((url, options) => {
    if (String(url).includes('/ptas/pta-1/activities'))
      return new Promise((resolve) => {
        resolveActivities = resolve
      })
    return baseFetch(url, options)
  })
  vi.stubGlobal('fetch', fetch)
  renderAnnualPage()

  await waitFor(() => expect(resolveActivities).toBeTypeOf('function'))
  expect(
    screen.getByRole('status', {
      name: 'Chargement : Planification des activités sur l’année',
    }),
  ).toBeVisible()
  expect(screen.queryByRole('heading', { name: 'PTA Justice 2027' })).toBeNull()

  resolveActivities(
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
  const heading = await screen.findByRole('heading', {
    name: 'Projet métriques',
  })
  expect(heading).toBeVisible()
  const header = heading.closest('header')
  expect(header).toHaveTextContent('PTA 2027')
  expect(header).toHaveTextContent('Description du PTA')
  expect(header).toHaveTextContent('Programme annuel de protection')
  expect(screen.queryByRole('heading', { name: 'PTA Justice 2027' })).toBeNull()
})

test('the annual plan shows whole-PTA planning counts and approved budget', async () => {
  vi.stubGlobal('fetch', annualPageFetch(vi.fn()))
  renderAnnualPage()

  const metrics = await screen.findByRole('region', {
    name: 'Synthèse du PTA',
  })
  expect(within(metrics).getByText('Activités planifiées')).toBeVisible()
  expect(within(metrics).getByText('9')).toBeVisible()
  expect(within(metrics).getByText('Approuvées')).toBeVisible()
  expect(within(metrics).getByText('5')).toBeVisible()
  expect(within(metrics).getByText(/9.*200.*000/)).toBeVisible()
})

test('an amendment keeps approved dates visible in the PTA table and calendar', async () => {
  const baseFetch = annualPageFetch(vi.fn())
  vi.stubGlobal(
    'fetch',
    vi.fn((url, options) => {
      if (String(url).includes('/ptas/pta-1/activities/'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: [
                {
                  id: 'activity-1',
                  project_id: 'project-1',
                  pta_id: 'pta-1',
                  placement_year: 2027,
                  reference: 'ACT-2027-001',
                  name: 'Atelier prolongé',
                  state: 'amendment_draft',
                  approved_revision_id: 'revision-1',
                  planned_start: null,
                  planned_end: null,
                  approved_planned_start: '2027-11-01',
                  approved_planned_end: '2028-02-01',
                  allocation: '120000',
                  approved_allocation: '100000',
                  operation_count: 1,
                  agents: ['Aïcha Agent'],
                },
              ],
              next: null,
              previous: null,
            }),
          ),
        )
      return baseFetch(url, options)
    }),
  )
  renderAnnualPage()

  const row = (
    await screen.findByRole('link', { name: 'Atelier prolongé' })
  ).closest('tr')
  expect(row).toHaveTextContent('Activité pluriannuelle (période approuvée)')
  expect(row).toHaveTextContent('1 novembre 2027')
  expect(row).toHaveTextContent('1 février 2028')
  expect(row).toHaveTextContent('Période proposée : - au -')
  expect(row).toHaveTextContent('100 000')
  expect(row).toHaveTextContent('Montant proposé : 120 000')

  fireEvent.click(screen.getByRole('button', { name: 'Calendrier' }))
  expect(
    await screen.findByRole('button', {
      name: /Atelier prolongé, du 1 novembre 2027 au 1 février 2028/,
    }),
  ).toBeVisible()
})

test('the annual plan temporarily hides its export actions', async () => {
  vi.stubGlobal('fetch', annualPageFetch(vi.fn()))
  renderAnnualPage()

  await screen.findByRole('region', { name: 'Synthèse du PTA' })
  expect(
    screen.queryByRole('button', { name: 'Exporter le PTA en CSV' }),
  ).not.toBeInTheDocument()
  expect(
    screen.queryByRole('button', { name: 'Rapport de travail Excel' }),
  ).not.toBeInTheDocument()
  expect(
    screen.queryByRole('button', { name: 'Rapport de travail PDF' }),
  ).not.toBeInTheDocument()
})

// Temporarily skipped with the hidden PTA export controls. Restore these UI
// interaction checks when the commented rendering block is enabled again.
test.skip.each([
  ['xlsx', 'Excel'],
  ['pdf', 'PDF'],
])(
  'annual %s uses the selected PTA and protected download',
  async (format, label) => {
    const anchorClick = vi
      .spyOn(HTMLAnchorElement.prototype, 'click')
      .mockImplementation(() => {})
    const createObjectURL = vi.fn(() => 'blob:xlsx')
    vi.stubGlobal('URL', { ...URL, createObjectURL, revokeObjectURL: vi.fn() })
    const fetch = annualPageFetch(() =>
      Promise.resolve(
        new Response('xlsx', {
          headers: {
            'Content-Type':
              'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'Content-Disposition': `attachment; filename="sigre-pta-2027-test.${format}"`,
          },
        }),
      ),
    )
    vi.stubGlobal('fetch', fetch)
    renderAnnualPage()
    fireEvent.click(
      await screen.findByRole('button', {
        name: `Rapport de travail ${label}`,
      }),
    )
    await waitFor(() => expect(createObjectURL).toHaveBeenCalledOnce())
    const request = fetch.mock.calls.find(([url]) =>
      String(url).endsWith('/ptas/pta-1/exports/'),
    )[1]
    expect(request.method).toBe('POST')
    expect(JSON.parse(request.body)).toEqual({ format })
    expect(request.headers['X-CSRF-Token']).toBe('csrf')
    expect(anchorClick.mock.instances.at(-1).download).toBe(
      `sigre-pta-2027-test.${format}`,
    )
  },
)

test.skip('an offline annual export is neither sent nor replayed', async () => {
  const user = userEvent.setup()
  const online = vi.spyOn(window.navigator, 'onLine', 'get')
  const createObjectURL = vi.fn()
  let exportSignal
  vi.stubGlobal('URL', { ...URL, createObjectURL, revokeObjectURL: vi.fn() })
  const fetch = annualPageFetch(
    (options) =>
      new Promise((_resolve, reject) => {
        exportSignal = options.signal
        options.signal.addEventListener('abort', () =>
          reject(new DOMException('Aborted', 'AbortError')),
        )
      }),
  )
  vi.stubGlobal('fetch', fetch)
  renderAnnualPage()
  await screen.findByRole('region', { name: 'Synthèse du PTA' })

  online.mockReturnValue(false)
  await user.click(
    screen.getByRole('button', { name: 'Exporter le PTA en CSV' }),
  )
  await waitFor(() =>
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Connexion indisponible',
    ),
  )
  expect(
    fetch.mock.calls.filter(([url]) =>
      String(url).endsWith('/ptas/pta-1/exports/'),
    ),
  ).toHaveLength(0)
  expect(createObjectURL).not.toHaveBeenCalled()

  online.mockReturnValue(true)
  window.dispatchEvent(new Event('online'))
  await user.click(
    screen.getByRole('button', { name: 'Exporter le PTA en CSV' }),
  )
  await waitFor(() => expect(exportSignal).toBeDefined())
  online.mockReturnValue(false)
  window.dispatchEvent(new Event('offline'))
  expect(
    await screen.findByRole('heading', { name: 'Connexion indisponible' }),
  ).toBeVisible()
  await waitFor(() => expect(exportSignal.aborted).toBe(true))
  expect(
    fetch.mock.calls.filter(([url]) =>
      String(url).endsWith('/ptas/pta-1/exports/'),
    ),
  ).toHaveLength(1)
  expect(createObjectURL).not.toHaveBeenCalled()
  expect(screen.queryByText('Export CSV téléchargé.')).not.toBeInTheDocument()
  online.mockReturnValue(true)
  window.dispatchEvent(new Event('online'))
  online.mockRestore()
})

test.skip('a denied annual export does not invalidate the session', async () => {
  const user = userEvent.setup()
  const createObjectURL = vi.fn()
  vi.stubGlobal('URL', { ...URL, createObjectURL, revokeObjectURL: vi.fn() })
  const fetch = annualPageFetch(() =>
    Promise.resolve(
      new Response(JSON.stringify({ code: 'forbidden' }), { status: 403 }),
    ),
  )
  vi.stubGlobal('fetch', fetch)
  renderAnnualPage()
  await screen.findByRole('region', { name: 'Synthèse du PTA' })

  await user.click(
    screen.getByRole('button', { name: 'Exporter le PTA en CSV' }),
  )
  await waitFor(() => expect(createObjectURL).not.toHaveBeenCalled())
  expect(
    fetch.mock.calls.filter(([url]) =>
      String(url).endsWith('/ptas/pta-1/exports/'),
    ),
  ).toHaveLength(1)
  expect(createObjectURL).not.toHaveBeenCalled()
  expect(screen.queryByText('Export CSV téléchargé.')).not.toBeInTheDocument()
})

test('a Supervisor starts with the full Activity list and two review shortcuts', async () => {
  const fetch = annualPageFetch(vi.fn(), 'AGENT_VERIFICATEUR')
  vi.stubGlobal('fetch', fetch)
  renderAnnualPage()

  await screen.findByRole('region', { name: 'Synthèse du PTA' })
  expect(screen.getByRole('button', { name: /Agent affecté/ })).toBeVisible()
  expect(
    screen.getByRole('button', { name: 'Soumise pour prévalidation' }),
  ).toHaveAttribute('aria-pressed', 'false')
  expect(
    screen.getByRole('button', { name: 'Validation définitive attendue' }),
  ).toHaveAttribute('aria-pressed', 'false')
  expect(
    screen.queryByRole('button', { name: 'En correction' }),
  ).not.toBeInTheDocument()
  await waitFor(() =>
    expect(
      fetch.mock.calls.some(([url]) => {
        const request = new URL(String(url), 'http://localhost')
        return (
          request.pathname.endsWith('/ptas/pta-1/activities/') &&
          !request.searchParams.has('state') &&
          !request.searchParams.has('review')
        )
      }),
    ).toBe(true),
  )
})

test('the PTA list keeps only the status badge and matching review action', async () => {
  const baseFetch = annualPageFetch(vi.fn(), 'VALIDATEUR_DEFINITIF')
  vi.stubGlobal(
    'fetch',
    vi.fn((url, options) => {
      if (String(url).includes('/ptas/pta-1/activities'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: [
                {
                  id: 'activity-review',
                  name: 'Formation des relais',
                  reference: 'ACT-2027-004',
                  planned_start: '2027-02-01',
                  planned_end: '2027-02-28',
                  allocation: '250000',
                  operation_count: 2,
                  agents: ['Aïcha Agent'],
                  state: 'prevalidated',
                  review_action: 'approve',
                },
              ],
              next: null,
              previous: null,
            }),
          ),
        )
      return baseFetch(url, options)
    }),
  )
  renderAnnualPage()

  expect(
    await screen.findAllByText('Validation définitive attendue'),
  ).not.toHaveLength(0)
  expect(screen.queryByText('Décision finale attendue')).not.toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Valider' })).toBeVisible()
})

test('the PTA list keeps an ineligible prevalidated Activity read-only', async () => {
  const baseFetch = annualPageFetch(vi.fn(), 'AGENT_SAISIE')
  vi.stubGlobal(
    'fetch',
    vi.fn((url, options) => {
      if (String(url).includes('/ptas/pta-1/activities'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: [
                {
                  id: 'activity-read-only',
                  name: 'Formation des relais',
                  reference: 'ACT-2027-004',
                  planned_start: '2027-02-01',
                  planned_end: '2027-02-28',
                  allocation: '250000',
                  operation_count: 2,
                  agents: ['Aïcha Agent'],
                  state: 'prevalidated',
                  review_action: null,
                },
              ],
              next: null,
              previous: null,
            }),
          ),
        )
      return baseFetch(url, options)
    }),
  )
  renderAnnualPage()

  expect(
    await screen.findAllByText('Validation définitive attendue'),
  ).not.toHaveLength(0)
  expect(screen.queryByText('Décision finale attendue')).not.toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Consulter' })).toBeVisible()
  expect(screen.queryByRole('link', { name: 'Valider' })).toBeNull()
})

test('the PTA list uses a compact correction badge', async () => {
  const baseFetch = annualPageFetch(vi.fn())
  vi.stubGlobal(
    'fetch',
    vi.fn((url, options) => {
      if (String(url).includes('/ptas/pta-1/activities'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: [
                {
                  id: 'activity-returned',
                  name: 'Formation à corriger',
                  reference: 'ACT-2027-005',
                  planned_start: '2027-03-01',
                  planned_end: '2027-03-31',
                  allocation: '250000',
                  operation_count: 2,
                  agents: ['Aïcha Agent'],
                  state: 'returned_supervisor',
                  review_action: null,
                },
              ],
              next: null,
              previous: null,
            }),
          ),
        )
      return baseFetch(url, options)
    }),
  )
  renderAnnualPage()

  expect(await screen.findByText('Correction demandée')).toBeVisible()
  expect(
    screen.queryByText('Correction demandée par le Superviseur'),
  ).not.toBeInTheDocument()
})

test('an Agent filter from the URL resolves its label beside Filters', async () => {
  const fetch = annualPageFetch(vi.fn(), 'AGENT_VERIFICATEUR')
  vi.stubGlobal('fetch', fetch)
  renderAnnualPage(
    '/projects/project-1/ptas/2027?agent=00000000-0000-0000-0000-000000000001',
  )

  await screen.findByRole('region', { name: 'Synthèse du PTA' })
  await waitFor(() =>
    expect(
      fetch.mock.calls.some(([url]) =>
        String(url).includes('agent=00000000-0000-0000-0000-000000000001'),
      ),
    ).toBe(true),
  )

  const chip = await screen.findByRole('button', {
    name: 'Retirer le filtre Agent affecté',
  })
  expect(chip).toHaveTextContent('Aïcha Agent ×')
  expect(
    screen.getByRole('button', { name: 'Agent affecté (1 sélectionné)' }),
  ).toBeVisible()
})

test('an Agent sees the empty planning workspace', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn((url) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            url.includes('/auth/')
              ? {
                  state: 'verified',
                  csrf: 'fixture',
                  user: {
                    id: 'agent',
                    email: 'agent@example.test',
                    role: 'AGENT_SAISIE',
                  },
                  expires_at: new Date(Date.now() + 60000).toISOString(),
                }
              : {
                  object: 'list',
                  count: 0,
                  data: [],
                  next: null,
                  previous: null,
                },
          ),
        ),
      ),
    ),
  )
  render(
    <App
      router={makeRouter(
        createMemoryHistory({ initialEntries: ['/planning'] }),
      )}
    />,
  )
  await screen.findByText('Aucun PTA')
  expect(
    screen.getByRole('heading', { name: 'Prévisions (PTA)', level: 1 }),
  ).toBeVisible()
  expect(screen.getByText('Aucun PTA')).toBeVisible()
  expect(
    screen.queryByRole('button', { name: 'Créer un projet' }),
  ).not.toBeInTheDocument()
})

test('Validator creation uses a modal dialog and returns focus on Escape', async () => {
  const user = userEvent.setup()
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
  vi.stubGlobal(
    'fetch',
    vi.fn((url) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            url.includes('/auth/')
              ? {
                  state: 'verified',
                  csrf: 'fixture',
                  user: {
                    id: 'validator',
                    email: 'user@example.test',
                    role: 'VALIDATEUR_DEFINITIF',
                  },
                  expires_at: new Date(Date.now() + 60000).toISOString(),
                }
              : {
                  object: 'list',
                  count: 0,
                  data: [],
                  next: null,
                  previous: null,
                },
          ),
        ),
      ),
    ),
  )
  render(
    <App
      router={makeRouter(
        createMemoryHistory({ initialEntries: ['/partners'] }),
      )}
    />,
  )
  await screen.findByRole('heading', {
    name: 'Partenaires',
    level: 1,
  })
  const opener = screen.getByRole('button', {
    name: 'Créer un partenaire',
  })
  await user.click(opener)
  const dialog = screen.getByRole('dialog', { name: 'Créer un partenaire' })
  expect(dialog).toHaveAttribute('open')
  fireEvent(dialog, new Event('cancel', { cancelable: true }))
  await waitFor(() => {
    expect(
      screen.queryByRole('dialog', { name: 'Créer un partenaire' }),
    ).not.toBeInTheDocument()
    expect(opener).toHaveFocus()
  })
})

test('projects check Partner availability before enabling creation', async () => {
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '')
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
  }
  const fetch = vi.fn(async (url) => {
    const path = String(url)
    if (path.includes('/auth/session'))
      return new Response(
        JSON.stringify({
          state: 'verified',
          csrf: 'test',
          user: {
            id: 'validator',
            email: 'validator@example.test',
            role: 'VALIDATEUR_DEFINITIF',
          },
          expires_at: new Date(Date.now() + 3600000).toISOString(),
        }),
      )
    if (path.includes('/projects') || path.includes('/partners'))
      return new Response(
        JSON.stringify({
          object: 'list',
          data: [],
          count: 0,
          next: null,
          previous: null,
        }),
      )
    return new Response(
      JSON.stringify({ code: 'unexpected', message: 'Unexpected request' }),
      { status: 503 },
    )
  })
  vi.stubGlobal('fetch', fetch)
  render(
    <App
      router={makeRouter(
        createMemoryHistory({ initialEntries: ['/projects'] }),
      )}
    />,
  )
  expect(await screen.findByText('Aucun projet')).toBeVisible()
  await waitFor(() =>
    expect(
      fetch.mock.calls.map(
        ([url]) => new URL(url, 'http://localhost').pathname,
      ),
    ).toContain('/api/v1/partners/'),
  )
  expect(
    screen.getByRole('button', { name: 'Créer un projet', exact: true }),
  ).toBeDisabled()
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})

test('failed Project edit keeps the draft and retries with its starting version', async () => {
  const user = userEvent.setup()
  const { update, replaceProjects, project } = renderProjectsForClosure({
    failEditOnce: true,
  })
  await user.click(await screen.findByRole('button', { name: 'Modifier' }))
  const dialog = screen.getByRole('dialog')
  const name = within(dialog).getByRole('textbox', { name: 'Nom *' })
  await user.clear(name)
  await user.type(name, 'Projet saisi')

  replaceProjects([{ ...project(), name: 'Projet actualisé', version: 2 }])
  expect(name).toHaveValue('Projet saisi')

  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  expect(await within(dialog).findByRole('alert')).toHaveTextContent(
    'Service indisponible. Réessayez plus tard.',
  )
  expect(name).toHaveValue('Projet saisi')

  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() => expect(update).toHaveBeenCalledTimes(2))
  expect(update).toHaveBeenLastCalledWith({
    action: 'edit',
    name: 'Projet saisi',
    expected_version: 1,
  })
  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  expect(await screen.findByText('Projet saisi')).toBeVisible()
})

test('removing the Project being edited closes the dialog and focuses the heading', async () => {
  const user = userEvent.setup()
  const { replaceProjects } = renderProjectsForClosure()
  const heading = await screen.findByRole('heading', {
    name: 'Projets',
    level: 1,
  })
  await user.click(screen.getByRole('button', { name: 'Modifier' }))

  replaceProjects([])

  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  await waitFor(() => expect(heading).toHaveFocus())
})

test('Project closure follows the current Query row and submits its version', async () => {
  const user = userEvent.setup()
  const { update, replaceProjects, project } = renderProjectsForClosure()
  await user.click(await screen.findByRole('button', { name: 'Clôturer' }))
  expect(screen.getByRole('dialog')).toHaveTextContent('Projet initial')

  replaceProjects([{ ...project(), name: 'Projet actualisé', version: 2 }])
  await waitFor(() =>
    expect(screen.getByRole('dialog')).toHaveTextContent('Projet actualisé'),
  )

  await user.click(
    within(screen.getByRole('dialog')).getByRole('button', {
      name: 'Clôturer',
    }),
  )
  await waitFor(() =>
    expect(update).toHaveBeenCalledWith({
      action: 'close',
      expected_version: 2,
    }),
  )
  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  expect(await screen.findByText('Clôturé')).toBeVisible()
  expect(
    screen.queryByRole('button', { name: 'Clôturer' }),
  ).not.toBeInTheDocument()
})

test('failed Project closure stays visible with its error and can be retried', async () => {
  const user = userEvent.setup()
  const { update } = renderProjectsForClosure({ failCloseOnce: true })
  await user.click(await screen.findByRole('button', { name: 'Clôturer' }))
  const dialog = screen.getByRole('dialog')

  await user.click(within(dialog).getByRole('button', { name: 'Clôturer' }))
  expect(await within(dialog).findByRole('alert')).toHaveTextContent(
    'Service indisponible. Réessayez plus tard.',
  )
  expect(dialog).toBeInTheDocument()

  await user.click(within(dialog).getByRole('button', { name: 'Clôturer' }))
  await waitFor(() => expect(update).toHaveBeenCalledTimes(2))
  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  expect(await screen.findByText('Clôturé')).toBeVisible()
})

test('removing the Project being closed returns focus to the Projects heading', async () => {
  const user = userEvent.setup()
  const { replaceProjects } = renderProjectsForClosure()
  const heading = await screen.findByRole('heading', {
    name: 'Projets',
    level: 1,
  })
  await user.click(screen.getByRole('button', { name: 'Clôturer' }))

  replaceProjects([])

  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  await waitFor(() => expect(heading).toHaveFocus())
})

test('a failed background project refresh preserves the open draft and offers local retry', async () => {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
  }
  let failed = false
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      if (url.endsWith('/session'))
        return new Response(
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
        )
      if (url.endsWith('/partners/?limit=60'))
        return new Response(
          JSON.stringify({
            object: 'list',
            data: [{ id: 'partner', name: 'Partenaire', active: true }],
            count: 1,
            next: null,
            previous: null,
          }),
        )
      if (url.includes('/projects/') && failed)
        return new Response('{}', { status: 503 })
      return new Response(
        JSON.stringify({
          object: 'list',
          data: [],
          count: 0,
          next: null,
          previous: null,
        }),
      )
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/projects'] }),
  )
  render(<App router={router} />)
  await userEvent.click(
    await screen.findByRole('button', { name: 'Créer un projet' }),
  )
  const input = screen.getByRole('dialog').querySelector('input[name="name"]')
  await userEvent.type(input, 'Projet en cours de saisie')
  failed = true
  await act(async () => {
    await router.options.context.queryClient.invalidateQueries({
      queryKey: ['/api/v1/projects', 'validator'],
    })
  })
  expect(await screen.findByRole('button', { name: 'Réessayer' })).toBeVisible()
  expect(screen.getByDisplayValue('Projet en cours de saisie')).toBeVisible()
  failed = false
  await userEvent.click(screen.getByRole('button', { name: 'Réessayer' }))
  await waitFor(() =>
    expect(
      screen.queryByRole('button', { name: 'Réessayer' }),
    ).not.toBeInTheDocument(),
  )
  expect(screen.getByDisplayValue('Projet en cours de saisie')).toBeVisible()
})

test.each([
  [['expense_correction.prevalidate'], 'submitted'],
  [['expense_correction.return_final'], 'prevalidated'],
  [['planning.prevalidate', 'expense_correction.approve'], null],
])(
  'my reviews keeps correction permissions %j in the requested queue',
  async (permissions, state) => {
    const baseFetch = annualPageFetch(vi.fn())
    const fetch = vi.fn(async (url, options) => {
      const response = await baseFetch(url, options)
      if (!String(url).includes('/auth/session')) return response
      const session = await response.json()
      session.user.permissions = [
        'partner.read',
        'project.read',
        'pta.read',
        'activity.read',
        'execution.read',
        'expense.read',
        'finance.read',
        ...permissions,
      ]
      return new Response(JSON.stringify(session))
    })
    vi.stubGlobal('fetch', fetch)
    renderAnnualPage('/projects/project-1/ptas/2027?review=mine')
    await waitFor(() => {
      const call = fetch.mock.calls.find(([url]) =>
        String(url).includes('/ptas/pta-1/activities/'),
      )
      expect(call).toBeDefined()
      const query = new URL(call[0], window.location.origin).searchParams
      expect(query.get('review')).toBe('mine')
      expect(query.get('state')).toBe(state)
    })
  },
)

test('project editing remains available without activity access', async () => {
  const user = userEvent.setup()
  renderProjectsForClosure({
    permissions: ['partner.read', 'project.read', 'project.edit'],
  })
  await user.click(await screen.findByRole('button', { name: 'Modifier' }))
  expect(await screen.findByRole('dialog')).toBeVisible()
  expect(
    screen.queryByRole('button', { name: 'Créer un projet' }),
  ).not.toBeInTheDocument()
})
