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
  renderActivityWorkflowPage,
  amendmentHistoryFetch,
} from './planning.test-support'

test('a saved draft stays editable after submission rejection and retries with its saved version', async () => {
  const user = userEvent.setup()
  let activity = {
    id: 'activity-1',
    project_id: 'project-1',
    pta_id: 'pta-1',
    placement_year: 2027,
    reference: 'ACT-000001',
    name: 'Formation',
    description: '',
    planned_start: '2027-01-01',
    planned_end: '2027-02-01',
    allocation: '100',
    state: 'draft',
    version: 1,
    agent_ids: ['agent'],
    allowed_actions: ['read', 'edit', 'submit'],
    tasks: [
      {
        id: 'task-1',
        name: 'Préparer',
        type_id: 'type-1',
        allocation: '100',
        weight: '100',
        planned_start: '2027-01-01',
        planned_end: '2027-02-01',
        subtasks: [],
      },
    ],
  }
  let attempts = 0
  const versions = []
  const taskIds = []
  const fetcher = vi.fn(async (url, options = {}) => {
    const path = new URL(url, window.location.origin).pathname
    if (path.endsWith('/auth/session'))
      return new Response(
        JSON.stringify({
          state: 'verified',
          csrf: 'csrf',
          user: {
            id: 'agent',
            role: 'AGENT_SAISIE',
            email: 'agent@example.test',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        }),
      )
    if (
      path.endsWith('/activity-1/submissions/') &&
      options.method === 'POST'
    ) {
      attempts++
      if (attempts === 1)
        return new Response(
          JSON.stringify({
            code: 'pta_required',
            message: 'Le PTA 2027 doit être créé pour ce projet.',
          }),
          { status: 422 },
        )
      activity = {
        ...activity,
        state: 'submitted',
        version: activity.version + 1,
        allowed_actions: ['read'],
      }
      return new Response(
        JSON.stringify({
          id: 'revision-1',
          activity_version: activity.version,
        }),
      )
    }
    if (path.endsWith('/activities/activity-1/')) {
      if (options.method === 'PATCH') {
        const body = JSON.parse(options.body)
        versions.push(body.expected_version)
        taskIds.push(body.tasks?.[0]?.id)
        activity = {
          ...activity,
          ...body,
          version: activity.version + 1,
          tasks: body.tasks?.map((task) => ({ ...task, id: 'saved-task' })),
        }
      }
      return new Response(JSON.stringify(activity))
    }
    const data = path.endsWith('/task-categories/')
      ? [{ id: 'type-1', label: 'Atelier' }]
      : []
    return new Response(
      JSON.stringify({
        object: 'list',
        count: data.length,
        data,
        next: null,
        previous: null,
      }),
    )
  })
  vi.stubGlobal('fetch', fetcher)
  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: ['/planning/activities/activity-1'],
        }),
      )}
    />,
  )
  await user.click(await screen.findByRole('button', { name: /Modifier/i }))
  await user.click(
    await screen.findByRole('button', { name: 'Soumettre pour prévalidation' }),
  )
  expect(
    await screen.findByText('Le PTA 2027 doit être créé pour ce projet.'),
  ).toBeVisible()
  const name = screen.getByLabelText('Intitulé de l’activité', { exact: true })
  expect(name).toHaveValue('Formation')
  await user.clear(name)
  await user.click(
    screen.getByRole('button', { name: 'Soumettre pour prévalidation' }),
  )
  expect(
    screen.queryByText('Le PTA 2027 doit être créé pour ce projet.'),
  ).not.toBeInTheDocument()
  await user.type(name, 'Formation corrigée')
  await user.click(
    screen.getByRole('button', { name: 'Soumettre pour prévalidation' }),
  )
  await waitFor(() =>
    expect(
      screen.queryByLabelText('Intitulé de l’activité', { exact: true }),
    ).not.toBeInTheDocument(),
  )
  expect(versions).toEqual([1, 2])
  expect(taskIds).toEqual(['task-1', 'saved-task'])
  expect(attempts).toBe(2)
})

test.each([
  ['100.00', '100.00', true],
  ['100', '100', true],
  ['99.50', '100.00', false],
  ['100.00', '99.50', false],
])(
  'saved Activity weights %s / %s preserve submission eligibility',
  async (taskWeight, subtaskWeight, canSubmit) => {
    const user = userEvent.setup()
    let submittedActivityReads = 0
    HTMLDialogElement.prototype.showModal = function () {
      this.open = true
    }
    HTMLDialogElement.prototype.close = function () {
      this.open = false
      this.dispatchEvent(new Event('close'))
    }
    let activity = {
      id: 'activity-1',
      pta_id: 'pta-1',
      project_id: 'project-1',
      reference: 'ACT-000001',
      name: 'Atelier',
      description: 'Préparation de l’atelier',
      planned_start: '2027-01-10',
      planned_end: '2027-04-10',
      allocation: '100000',
      state: 'draft',
      version: 1,
      current_revision_id: null,
      approved_revision_id: null,
      approved_allocation: null,
      tasks: [
        {
          id: 'operation-1',
          type_id: 'type-1',
          name: 'Préparer',
          description: 'Préparer la logistique complète.',
          allocation: '100000',
          weight: taskWeight,
          position: 1,
          planned_start: '2027-01-10',
          planned_end: '2027-04-10',
          subtasks: [
            {
              id: 'subtask-1',
              name: 'Réserver la salle',
              description: 'Confirmer le lieu.',
              allocation: '100000',
              weight: subtaskWeight,
              position: 1,
              planned_start: '2027-01-10',
              planned_end: '2027-02-10',
            },
          ],
        },
      ],
      agent_ids: ['agent'],
      allowed_actions: ['read', 'edit', 'submit'],
    }
    const revision = {
      id: 'revision-1',
      revision_number: 1,
      activity_version: 2,
    }
    const fetch = vi.fn((url, options = {}) => {
      const method = options.method || 'GET'
      if (url === '/api/v1/auth/session' && method === 'GET')
        return Promise.resolve(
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
        )
      if (
        url === '/api/v1/activities/activity-1/submissions/' &&
        method === 'POST'
      ) {
        activity = {
          ...activity,
          state: 'submitted',
          version: 2,
          current_revision_id: revision.id,
          current_revision_number: 1,
          current_submitter: {
            id: 'agent',
            email: 'user@example.test',
            full_name: 'Agent de test',
          },
          allowed_actions: ['read'],
        }
        return Promise.resolve(
          new Response(JSON.stringify(revision), { status: 201 }),
        )
      }
      if (url === '/api/v1/activities/activity-1/' && method === 'GET') {
        if (activity.state === 'submitted') submittedActivityReads += 1
        return Promise.resolve(new Response(JSON.stringify(activity)))
      }
      throw new Error(`Unexpected request in submission flow: ${url}`)
    })
    vi.stubGlobal('fetch', fetch)
    const router = makeRouter(
      createMemoryHistory({
        initialEntries: ['/planning/activities/activity-1'],
      }),
    )
    render(<App router={router} />)
    if (!canSubmit) {
      await screen.findByRole('heading', { name: 'Atelier' })
      expect(
        screen.queryByRole('button', { name: 'Soumettre pour prévalidation' }),
      ).not.toBeInTheDocument()
      expect(
        fetch.mock.calls.some(
          ([url, options]) =>
            url === '/api/v1/activities/activity-1/submissions/' &&
            options?.method === 'POST',
        ),
      ).toBe(false)
      return
    }
    await user.click(
      await screen.findByRole('button', {
        name: 'Soumettre pour prévalidation',
      }),
    )
    await user.click(
      screen.getByRole('dialog').querySelector('button[type="submit"]'),
    )
    await waitFor(() =>
      expect(fetch).toHaveBeenCalledWith(
        '/api/v1/activities/activity-1/submissions/',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({ expected_version: 1 }),
        }),
      ),
    )
    expect((await screen.findAllByText('À prévalider'))[0]).toBeVisible()
    expect(submittedActivityReads).toBeGreaterThanOrEqual(1)
    expect(
      screen.queryByRole('button', { name: 'Soumettre pour prévalidation' }),
    ).not.toBeInTheDocument()
  },
)

test('an amendment request refreshes the Activity into amendment preparation', async () => {
  const user = userEvent.setup()
  renderActivityWorkflowPage('open_amendment')

  await user.click(
    await screen.findByRole('button', { name: 'Demander une modification' }),
  )
  await user.type(
    screen.getByLabelText('Motif de la modification *'),
    'Adapter.',
  )
  await user.click(screen.getByRole('button', { name: 'Confirmer' }))

  await screen.findByRole('region', { name: 'Modification en préparation' })
  expect(
    screen.queryByText(/exécution de cette activité est suspendue/i),
  ).not.toBeInTheDocument()
  expect(
    screen.getByRole('region', { name: 'Modification en préparation' }),
  ).toBeVisible()
  const breadcrumb = screen.getByRole('navigation', {
    name: 'Fil d’Ariane de l’activité',
  })
  expect(
    within(breadcrumb).getByRole('link', { name: 'Réalisation' }),
  ).toHaveAttribute('href', '/execution')
  expect(within(breadcrumb).queryByText('Prévisions (PTA)')).toBeNull()
})

test('a withdrawal request refreshes the Activity into withdrawal review', async () => {
  const user = userEvent.setup()
  renderActivityWorkflowPage('request_withdrawal')

  await user.click(
    await screen.findByRole('button', { name: 'Demander un retrait' }),
  )
  await user.type(screen.getByLabelText('Motif du retrait *'), 'Retirer.')
  await user.click(screen.getByRole('button', { name: 'Confirmer' }))

  expect(await screen.findByText('Demande de retrait en cours')).toBeVisible()
})

test('a withdrawal request explains a missing reason inside the dialog', async () => {
  const user = userEvent.setup()
  renderActivityWorkflowPage('request_withdrawal')

  await user.click(
    await screen.findByRole('button', { name: 'Demander un retrait' }),
  )
  await user.click(screen.getByRole('button', { name: 'Confirmer' }))

  expect((await screen.findAllByText('Indiquez un motif.')).length).toBe(2)
  expect(screen.getByRole('dialog')).toBeVisible()
})

test('a transfer request refreshes the Activity into transfer review', async () => {
  const user = userEvent.setup()
  renderActivityWorkflowPage('request_transfer')

  await user.click(
    await screen.findByRole('button', {
      name: 'Demander un transfert',
    }),
  )
  await user.type(screen.getByLabelText('Motif du transfert *'), 'Reporter.')
  await user.click(
    screen.getByRole('button', { name: /Nouvelle date de début/ }),
  )
  fireEvent.change(
    screen
      .getAllByLabelText('Nouvelle date de début')
      .find((element) => element.type === 'date'),
    {
      target: { value: '2028-01-01' },
    },
  )
  await user.click(screen.getByRole('button', { name: /Nouvelle date de fin/ }))
  fireEvent.change(screen.getByLabelText('Nouvelle date de fin'), {
    target: { value: '2028-08-31' },
  })
  await user.click(screen.getByRole('combobox', { name: /PTA cible/ }))
  await user.click(screen.getByRole('option', { name: 'PTA 2028' }))
  await user.click(screen.getByRole('button', { name: /Préparer : début/ }))
  fireEvent.change(screen.getByLabelText('Préparer : début'), {
    target: { value: '2028-02-01' },
  })
  await user.click(screen.getByRole('button', { name: /Préparer : fin/ }))
  fireEvent.change(screen.getByLabelText('Préparer : fin'), {
    target: { value: '2028-08-31' },
  })
  await user.click(screen.getByRole('button', { name: 'Confirmer' }))

  expect(await screen.findByText('Demande de transfert en cours')).toBeVisible()
})

test('Activity History ignores obsolete amendment detail links', async () => {
  vi.stubGlobal('fetch', amendmentHistoryFetch())
  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/activity-1#history'],
        }),
      )}
    />,
  )
  expect(await screen.findByText('Aucun événement')).toBeVisible()
  expect(screen.queryByText('Modification approuvée')).not.toBeInTheDocument()
  expect(screen.queryByText('Nouveau nom approuvé')).not.toBeInTheDocument()
  expect(screen.queryByText(/agent-1/)).not.toBeInTheDocument()
})

test('an obsolete amendment detail failure does not block Activity History', async () => {
  vi.stubGlobal('fetch', amendmentHistoryFetch({ failed: true }))
  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/activity-1#history'],
        }),
      )}
    />,
  )
  expect(await screen.findByText('Aucun événement')).toBeVisible()
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})

test('a failed Activity History request does not also show the empty state', async () => {
  vi.stubGlobal('fetch', amendmentHistoryFetch({ historyFailed: true }))
  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/activity-1#history'],
        }),
      )}
    />,
  )
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Les données de planification sont indisponibles.',
  )
  expect(screen.queryByText('Aucun événement')).not.toBeInTheDocument()
})

test('authentication loss aborts an in-flight planning mutation and masks it', async () => {
  const user = userEvent.setup()
  let mutationSignal
  vi.stubGlobal(
    'fetch',
    vi.fn((url, options = {}) => {
      if (url.includes('/auth/'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'validator',
                email: 'user@example.test',
                role: 'VALIDATEUR_DEFINITIF',
              },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          ),
        )
      if (options.method === 'POST') {
        mutationSignal = options.signal
        return new Promise((_resolve, reject) =>
          options.signal.addEventListener('abort', () =>
            reject(new DOMException('Aborted', 'AbortError')),
          ),
        )
      }
      const data = url.endsWith('/partners/?limit=60')
        ? [
            {
              id: 'partner-1',
              name: 'Partenaire',
              active: true,
              allowed_actions: [],
            },
          ]
        : []
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: data.length,
            data,
            next: null,
            previous: null,
          }),
        ),
      )
    }),
  )
  render(
    <App
      router={makeRouter(
        createMemoryHistory({ initialEntries: ['/projects'] }),
      )}
    />,
  )
  const opener = await screen.findByRole('button', { name: 'Créer un projet' })
  await waitFor(() => expect(opener).toBeEnabled())
  await user.click(opener)
  await user.type(screen.getByLabelText('Nom *'), 'Projet retardé')
  await user.click(
    within(screen.getByRole('dialog')).getByRole('button', {
      name: 'Enregistrer',
      exact: true,
    }),
  )
  window.dispatchEvent(new Event('offline'))
  expect(
    await screen.findByRole('heading', { name: 'Connexion indisponible' }),
  ).toBeVisible()
  expect(mutationSignal.aborted).toBe(true)
  expect(
    screen.queryByText('Modifications enregistrées.'),
  ).not.toBeInTheDocument()
})

test('a planning mutation invalidates and visibly refreshes the cached list', async () => {
  const user = userEvent.setup()
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
  let partnerReads = 0
  let created = false
  const requestUrls = []
  vi.stubGlobal(
    'fetch',
    vi.fn((url, options = {}) => {
      requestUrls.push(String(url))
      if (url.includes('/auth/'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'validator',
                email: 'user@example.test',
                role: 'VALIDATEUR_DEFINITIF',
              },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          ),
        )
      if (
        String(url).includes('/api/v1/partners') &&
        options.method === 'POST'
      ) {
        created = true
        return Promise.resolve(
          new Response(JSON.stringify({ id: 'partner-1' }), { status: 201 }),
        )
      }
      let data = []
      if (String(url).includes('/api/v1/partners')) {
        partnerReads += 1
        if (created)
          data = [
            {
              id: 'partner-1',
              name: 'Partenaire actualisé',
              active: true,
              allowed_actions: ['read'],
            },
          ]
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: data.length,
            data,
            next: null,
            previous: null,
          }),
        ),
      )
    }),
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
  expect(requestUrls.join('|')).toContain('/api/v1/partners')
  await user.click(screen.getByRole('button', { name: 'Créer un partenaire' }))
  const dialog = screen.getByRole('dialog')
  await user.type(
    within(dialog).getByLabelText('Nom *'),
    'Partenaire actualisé',
  )
  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() => expect(partnerReads).toBeGreaterThanOrEqual(2))
  expect(await screen.findByText('Partenaire actualisé')).toBeVisible()
})

test('a 409 planning mutation refetches server state before another action', async () => {
  const user = userEvent.setup()
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
  let partnerReads = 0
  let conflict = false
  vi.stubGlobal(
    'fetch',
    vi.fn((url, options = {}) => {
      if (url.includes('/auth/'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'validator',
                email: 'user@example.test',
                role: 'VALIDATEUR_DEFINITIF',
              },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          ),
        )
      if (options.method === 'POST') {
        conflict = true
        return Promise.resolve(
          new Response(
            JSON.stringify({
              code: 'activity_stale',
              message: 'Version obsolète.',
            }),
            { status: 409 },
          ),
        )
      }
      if (String(url).includes('/api/v1/partners')) partnerReads += 1
      const data = conflict
        ? [
            {
              id: 'partner-new',
              name: 'Partenaire créé ailleurs',
              active: true,
              allowed_actions: ['read'],
            },
          ]
        : []
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: data.length,
            data,
            next: null,
            previous: null,
          }),
        ),
      )
    }),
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
  await user.click(screen.getByRole('button', { name: 'Créer un partenaire' }))
  const dialog = screen.getByRole('dialog')
  await user.type(within(dialog).getByLabelText('Nom *'), 'Conflit')
  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() => expect(partnerReads).toBeGreaterThanOrEqual(2))
  expect(await screen.findByText('Partenaire créé ailleurs')).toBeVisible()
  expect(within(dialog).getByLabelText('Nom *')).toHaveValue('Conflit')
  expect(within(dialog).getByRole('alert')).toBeVisible()
})

test('a delayed planning result cannot repopulate content after access denial', async () => {
  let releasePartners
  let reportPartnerRequest
  const partnerRequested = new Promise((resolve) => {
    reportPartnerRequest = resolve
  })
  const delayedPartners = new Promise((resolve) => {
    releasePartners = resolve
  })
  vi.stubGlobal(
    'fetch',
    vi.fn((url) => {
      if (url.includes('/auth/'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'fixture',
              user: {
                id: 'agent',
                email: 'user@example.test',
                role: 'VALIDATEUR_DEFINITIF',
              },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          ),
        )
      if (String(url).includes('/api/v1/partners')) {
        reportPartnerRequest()
        return delayedPartners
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
    }),
  )
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/partners'] }),
  )
  expect(router.state.location.pathname).toBe('/partners')
  render(<App router={router} />)
  await partnerRequested
  await screen.findByRole('status', { name: 'Chargement : Partenaires' })
  await waitFor(() =>
    expect(
      document.querySelector('[data-access-protected]'),
    ).toBeInTheDocument(),
  )
  act(() => router.options.context.access.offline())
  expect(
    await screen.findByRole('heading', { name: 'Connexion indisponible' }),
  ).toBeVisible()
  await act(async () => {
    releasePartners(
      new Response(
        JSON.stringify({
          object: 'list',
          count: 1,
          data: [
            {
              id: 'secret',
              name: 'Partenaire retardé',
              active: true,
              allowed_actions: [],
            },
          ],
          next: null,
          previous: null,
        }),
      ),
    )
  })
  await waitFor(() =>
    expect(screen.queryByText('Partenaire retardé')).not.toBeInTheDocument(),
  )
})
