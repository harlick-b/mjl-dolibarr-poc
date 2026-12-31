import {
  act,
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
  ExecutionView,
  TaskEditor,
  makeExecutionRouter,
  openFinancialDrawer,
  detail,
} from './execution.test-support'

test('a spending correction preserves completion for a legacy unweighted Task', async () => {
  const user = userEvent.setup()
  const mutate = vi.fn().mockResolvedValue({})
  const activity = detail({ started: true, completed: true })
  const task = {
    ...activity.tasks[0],
    weight: null,
    progress: null,
  }
  render(
    <TaskEditor
      activity={activity}
      task={task}
      target={task}
      isSubtask={false}
      pending={false}
      mutate={mutate}
    />,
  )
  expect(screen.getByLabelText('Tâche physiquement terminée')).toBeChecked()
  expect(screen.getByLabelText('Observation')).not.toBeRequired()
  const amount = screen.getByLabelText('Dépense enregistrée (F CFA)')
  await user.clear(amount)
  await user.type(amount, '90000')
  await user.type(
    screen.getByLabelText('Motif de la correction *'),
    'Montant corrigé.',
  )
  await user.click(screen.getByRole('button', { name: 'Enregistrer' }))
  expect(mutate).toHaveBeenCalledWith(
    task.id,
    null,
    expect.objectContaining({
      actual_spent: '90000',
      execution_completed: true,
      correction_reason: 'Montant corrigé.',
    }),
  )
  expect(mutate.mock.calls[0][2]).not.toHaveProperty('progress')
})

test('the Task editor shows its localized planned period', () => {
  const activity = detail({ started: true })
  const task = {
    ...activity.tasks[0],
    planned_start: '2026-10-28',
    planned_end: '2026-12-31',
  }

  render(
    <TaskEditor
      activity={activity}
      task={task}
      target={task}
      isSubtask={false}
      pending={false}
      mutate={vi.fn()}
      onCancel={() => {}}
    />,
  )

  const period = screen.getByText(/28 octobre 2026.*31 décembre 2026/)
  expect(period).toBeVisible()
})

test.each([
  ['Task', false],
  ['Subtask', true],
])(
  'an observation-only %s correction requires and submits its reason',
  async (_, isSubtask) => {
    const user = userEvent.setup()
    const mutate = vi.fn().mockResolvedValue({})
    const activity = detail({ started: true, completed: true })
    const task = {
      ...activity.tasks[0],
      actual_spent: '90000',
      execution_observation: 'Justification initiale.',
    }
    const target = isSubtask
      ? {
          ...task,
          id: '33333333-3333-4333-8333-333333333333',
          name: 'Réserver la salle',
          weight: '100.00',
        }
      : task

    render(
      <TaskEditor
        activity={activity}
        task={task}
        target={target}
        isSubtask={isSubtask}
        pending={false}
        mutate={mutate}
        onCancel={() => {}}
      />,
    )

    expect(
      screen.queryByLabelText('Motif de la correction *'),
    ).not.toBeInTheDocument()
    const observation = screen.getByLabelText('Observation')
    await user.clear(observation)
    await user.type(observation, 'Justification corrigée.')
    await user.type(
      screen.getByLabelText('Motif de la correction *'),
      'Préciser la justification.',
    )
    await user.click(screen.getByRole('button', { name: 'Enregistrer' }))

    expect(mutate).toHaveBeenCalledWith(
      task.id,
      isSubtask ? target.id : null,
      expect.objectContaining({
        execution_observation: 'Justification corrigée.',
        correction_reason: 'Préciser la justification.',
      }),
    )
  },
)

test('a Task overrun inside the Activity budget warns and requires confirmation', async () => {
  const user = userEvent.setup()
  const mutate = vi.fn().mockResolvedValue({})
  const activity = detail()
  const task = {
    ...activity.tasks[0],
    approved_allocation: '50000',
  }
  activity.tasks = [
    task,
    {
      ...task,
      id: '44444444-4444-4444-8444-444444444444',
      actual_spent: '40000',
    },
  ]
  render(
    <TaskEditor
      activity={activity}
      task={task}
      target={task}
      isSubtask={false}
      pending={false}
      mutate={mutate}
      onCancel={() => {}}
    />,
  )

  await user.type(screen.getByLabelText('Dépense enregistrée (F CFA)'), '60000')
  expect(screen.getByRole('alert')).toHaveTextContent(
    'le total de l’activité reste dans son budget approuvé',
  )
  expect(screen.getByRole('button', { name: 'Enregistrer' })).toBeDisabled()
  await user.click(
    screen.getByLabelText('Je confirme que ce montant est correct.'),
  )
  expect(screen.getByRole('button', { name: 'Enregistrer' })).toBeEnabled()
})

test('an Activity budget overrun explains the required reviewed modification', async () => {
  const user = userEvent.setup()
  const activity = detail()
  const task = activity.tasks[0]
  render(
    <TaskEditor
      activity={activity}
      task={task}
      target={task}
      isSubtask={false}
      pending={false}
      mutate={vi.fn()}
      onCancel={() => {}}
    />,
  )

  await user.type(
    screen.getByLabelText('Dépense enregistrée (F CFA)'),
    '110000',
  )
  expect(screen.getByRole('alert')).toHaveTextContent(
    'une modification du budget devra être validée avant de poursuivre',
  )
})

test('equivalent progress formatting does not require a correction reason', async () => {
  const user = userEvent.setup()
  const activity = detail({ started: true })
  const task = activity.tasks[0]
  render(
    <TaskEditor
      activity={activity}
      task={task}
      target={task}
      isSubtask={false}
      pending={false}
      mutate={vi.fn()}
      onCancel={() => {}}
    />,
  )

  const progress = screen.getByLabelText('Avancement physique (%)')
  await user.clear(progress)
  await user.type(progress, '0')

  expect(
    screen.queryByLabelText('Motif de la correction *'),
  ).not.toBeInTheDocument()
})

test('a Subtask uses whole-number progress and derives completion at 100 percent', async () => {
  const user = userEvent.setup()
  const mutate = vi.fn().mockResolvedValue({})
  const activity = detail({ started: true })
  const task = activity.tasks[0]
  const subtask = {
    ...task,
    id: '33333333-3333-4333-8333-333333333333',
    name: 'Réserver la salle',
    progress: '25.00',
    execution_completed: false,
  }
  render(
    <TaskEditor
      activity={activity}
      task={task}
      target={subtask}
      isSubtask
      pending={false}
      mutate={mutate}
      onCancel={() => {}}
    />,
  )

  expect(
    screen.queryByLabelText('Sous-tâche physiquement terminée'),
  ).not.toBeInTheDocument()
  const progress = screen.getByLabelText('Avancement physique (%)')
  await user.clear(progress)
  await user.type(progress, '100')
  await user.type(
    screen.getByLabelText('Motif de la correction *'),
    'Travail achevé.',
  )
  await user.click(screen.getByRole('button', { name: 'Enregistrer' }))

  expect(mutate).toHaveBeenCalledWith(
    task.id,
    subtask.id,
    expect.objectContaining({
      progress: '100',
      execution_completed: true,
      correction_reason: 'Travail achevé.',
    }),
  )
})

test('execution Activity URLs discard obsolete query state', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      if (String(url).includes('/auth/session'))
        return new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: 'agent',
              email: 'agent@example.test',
              role: 'AGENT_SAISIE',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      return new Response(JSON.stringify({}))
    }),
  )
  const router = makeRouter(
    createMemoryHistory({
      initialEntries: [
        '/execution/activities/activity-1?financeRequest=request-1&virementRequest=virement-1&financeCursor=older',
      ],
    }),
    { planning: () => <p>Canonical activity shell</p> },
  )
  render(<App router={router} />)

  expect(await screen.findByText('Canonical activity shell')).toBeVisible()
  expect(router.state.location.pathname).toBe(
    '/execution/activities/activity-1',
  )
  expect(router.state.location.search).toEqual({})
  expect(router.state.location.hash).toBe('')
})

test('activity tabs keep one header and preserve the execution sidebar context', async () => {
  const user = userEvent.setup()
  const createObjectURL = vi.fn(() => 'blob:activity-fiche')
  const revokeObjectURL = vi.fn()
  const anchorClick = vi
    .spyOn(HTMLAnchorElement.prototype, 'click')
    .mockImplementation(() => {})
  const NativeURL = URL
  class DownloadURL extends NativeURL {}
  DownloadURL.createObjectURL = createObjectURL
  DownloadURL.revokeObjectURL = revokeObjectURL
  vi.stubGlobal('URL', DownloadURL)
  const execution = detail({ started: true, completed: true })
  const activity = {
    ...execution,
    allocation: '100000',
    placement_year: 2026,
    agents: [
      {
        id: 'agent',
        email: 'agent@example.test',
        full_name: 'Agent de test',
      },
    ],
    agent_ids: ['agent'],
    tasks: execution.tasks.map((operation) => ({
      ...operation,
      allocation: operation.approved_allocation,
    })),
    approved: {
      name: execution.name,
      description: execution.description,
      planned_start: execution.planned_start,
      planned_end: execution.planned_end,
      allocation: execution.approved_allocation,
      tasks: execution.tasks,
    },
    candidate: null,
    amendment: null,
    withdrawal: null,
    transfer: null,
    correction: null,
    allowed_actions: [
      'read',
      'open_amendment',
      'request_withdrawal',
      'request_transfer',
    ],
  }
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
    pending: [],
    allowed_actions: [],
    activity_version: execution.version,
    approved_revision_id: execution.approved_revision_id,
  }
  const historicalRequest = {
    id: 'finance-returned',
    amount: '100000',
    state: 'returned',
    decisions: [],
    cancellation: null,
    allowed_actions: ['read'],
    activity_version: execution.version,
  }
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: 'agent',
              email: 'agent@example.test',
              role: 'AGENT_SAISIE',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      if (path.endsWith('/activities/activity-1/fiche.pdf'))
        return new Response('pdf', {
          headers: {
            'Content-Type': 'application/pdf',
            'Content-Disposition': 'attachment; filename="ACT-000001.pdf"',
          },
        })
      if (path.endsWith('/activities/activity-1/execution/'))
        return new Response(JSON.stringify(execution))
      if (path.endsWith('/activities/activity-1/'))
        return new Response(JSON.stringify(activity))
      if (path.endsWith('/funding-requests/'))
        return new Response('{}', { status: 503 })
      if (path.endsWith('/disbursement-requests/finance-returned/'))
        return new Response(JSON.stringify(historicalRequest))
      if (path.includes('/disbursement-requests/?cursor=older'))
        return new Response(
          JSON.stringify({
            ...empty,
            count: 1,
            data: [historicalRequest],
            previous: '/api/v1/activities/activity-1/disbursement-requests/',
          }),
        )
      if (path.endsWith('/disbursement-requests/'))
        return new Response(
          JSON.stringify({
            ...empty,
            count: 1,
            data: [historicalRequest],
            next: '/api/v1/activities/activity-1/disbursement-requests/?cursor=older',
          }),
        )
      return new Response(JSON.stringify(empty))
    }),
  )
  const router = makeRouter(
    createMemoryHistory({
      initialEntries: ['/execution/activities/activity-1'],
    }),
  )
  render(<App router={router} />)

  const header = await screen.findByRole(
    'heading',
    { name: 'Former les équipes' },
    { timeout: 5000 },
  )
  expect(
    fetch.mock.calls.some(([url]) =>
      String(url).endsWith('/api/v1/activities/activity-1/execution/'),
    ),
  ).toBe(true)
  const activityHeader = header.closest('[data-ui="activity-header"]')
  expect(await within(activityHeader).findByText('Terminée')).toBeVisible()
  expect(within(activityHeader).queryByText('100 %')).toBeNull()
  expect(
    within(
      screen.getByRole('navigation', { name: 'Espace de travail' }),
    ).getByRole('link', { name: 'Réalisation' }),
  ).toHaveAttribute('aria-current', 'page')
  await user.click(await screen.findByRole('link', { name: 'Finance' }))
  expect(await screen.findByText('Montant autorisé')).toBeVisible()
  const financialRequests = screen.getByRole('region', {
    name: 'Demandes financières',
  })
  expect(
    within(financialRequests).getByRole('button', { name: 'Suivant' }),
  ).toBeEnabled()
  await user.click(
    within(financialRequests).getByRole('button', { name: 'Suivant' }),
  )
  await waitFor(() => {
    expect(router.state.location.pathname).toBe(
      '/execution/activities/activity-1',
    )
    expect(router.state.location.hash).toBe('finance')
    expect(router.state.location.search).toEqual({})
  })
  expect(
    await screen.findByRole('region', { name: 'Demandes financières' }),
  ).toBeVisible()
  const financialFacts = within(
    screen.getByRole('region', { name: 'Situation financière' }),
  )
  for (const label of [
    'Montant prévu',
    'Montant autorisé',
    'Dépenses enregistrées',
    'Dépenses acceptées',
  ])
    expect(financialFacts.getByText(label)).toBeVisible()
  for (const action of [
    'Demander une modification',
    'Demander un retrait',
    'Demander un transfert',
  ])
    expect(
      screen.queryByRole('button', { name: action }),
    ).not.toBeInTheDocument()
  const activitySheet = screen.getByRole('button', {
    name: 'Fiche récapitulative',
  })
  expect(activitySheet).toBeVisible()
  await user.click(
    screen.getByRole('button', {
      name: 'Choisir le format de la fiche récapitulative',
    }),
  )
  expect(screen.getByRole('button', { name: 'PDF' })).toBeVisible()
  expect(screen.getByRole('button', { name: 'Excel' })).toBeVisible()
  await user.keyboard('{Escape}')
  await user.click(activitySheet)
  await waitFor(() => expect(anchorClick).toHaveBeenCalledOnce())
  expect(
    screen.queryByRole('dialog', { name: 'Fiche récapitulative' }),
  ).not.toBeInTheDocument()
  expect(createObjectURL).toHaveBeenCalledOnce()
  await waitFor(() =>
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:activity-fiche'),
  )
  await openFinancialDrawer(user, 'Reprendre')
  expect(screen.queryByText(/Historique des demandes/)).toBeNull()

  await user.click(screen.getByRole('link', { name: 'Programmation' }))
  expect(screen.getByRole('heading', { name: 'Former les équipes' })).toBe(
    header,
  )
  expect(
    within(
      screen.getByRole('navigation', { name: 'Espace de travail' }),
    ).getByRole('link', { name: 'Réalisation' }),
  ).toHaveAttribute('aria-current', 'page')
  expect(screen.queryByText('Montant autorisé')).not.toBeInTheDocument()
  for (const action of [
    'Demander une modification',
    'Demander un retrait',
    'Demander un transfert',
  ])
    expect(screen.getByRole('button', { name: action })).toBeVisible()

  for (const tab of ['Historique', 'Pièces justificatives', 'Programmation']) {
    await user.click(screen.getByRole('link', { name: tab }))
    expect(screen.getByRole('heading', { name: 'Former les équipes' })).toBe(
      header,
    )
    const breadcrumb = screen.getByRole('navigation', {
      name: 'Fil d’Ariane de l’activité',
    })
    expect(
      within(breadcrumb).getByRole('link', { name: 'Réalisation' }),
    ).toHaveAttribute('href', '/execution')
    expect(
      within(breadcrumb).queryByText('Prévisions (PTA)'),
    ).not.toBeInTheDocument()
    for (const name of [
      'Demander une modification',
      'Demander un retrait',
      'Demander un transfert',
    ]) {
      if (tab === 'Programmation') {
        expect(screen.getByRole('button', { name })).toBeVisible()
      } else {
        expect(screen.queryByRole('button', { name })).not.toBeInTheDocument()
      }
    }
  }

  await user.click(screen.getByRole('link', { name: 'Finance' }))
  expect(screen.getByRole('heading', { name: 'Former les équipes' })).toBe(
    header,
  )
  expect(await screen.findByText('Montant autorisé')).toBeVisible()

  await act(async () => {
    await router.navigate({
      to: '/execution/activities/$activityId',
      params: { activityId: 'activity-1' },
      search: {},
      hash: 'realization',
    })
  })
  await user.click(
    await screen.findByRole('link', { name: 'Consulter la demande' }),
  )
  await waitFor(() => expect(router.state.location.hash).toBe('finance'))
  expect(router.state.location.pathname).toBe(
    '/execution/activities/activity-1',
  )
  expect(
    within(
      screen.getByRole('navigation', { name: 'Espace de travail' }),
    ).getByRole('link', { name: 'Réalisation' }),
  ).toHaveAttribute('aria-current', 'page')
})

test('agent records tasks before the collapsed financial workflow', async () => {
  let current = detail()
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
    pending: [],
    allowed_actions: [],
  }
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: 'agent',
              email: 'agent@example.test',
              role: 'AGENT_SAISIE',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      if (path.endsWith('/activities/activity-1/execution/'))
        return new Response(JSON.stringify(current))
      return new Response(JSON.stringify(empty))
    }),
  )
  const router = makeExecutionRouter(
    createMemoryHistory({
      initialEntries: ['/execution/activities/activity-1'],
    }),
  )
  render(<App router={router} />)

  expect(await screen.findByText('Montant autorisé')).toBeVisible()
  expect(screen.getByText('Dépenses acceptées')).toBeVisible()
  const financialSituation = within(
    screen.getByRole('region', { name: 'Situation financière' }),
  )
  expect(
    within(
      financialSituation.getByText('Dépenses enregistrées').parentElement,
    ).getByText('Non renseigné'),
  ).toBeVisible()
  expect(
    within(screen.getByText('Dépenses acceptées').parentElement).getByText(
      'Réalisation à soumettre',
    ),
  ).toBeVisible()
  expect(
    screen.queryByText('Autorisations et montants confirmés'),
  ).not.toBeInTheDocument()
  expect(
    screen.getByRole('button', { name: 'Renseigner Préparer la session' }),
  ).toBeVisible()

  const administration = within(
    screen.getByRole('region', { name: 'Demandes financières' }),
  )
  expect(
    administration.getByRole('heading', { name: 'Demandes financières' }),
  ).toBeVisible()
  expect(administration.getByText('Aucune demande financière.')).toBeVisible()
  expect(
    administration.queryByRole('button', { name: /Soumettre/ }),
  ).not.toBeInTheDocument()

  current = {
    ...current,
    spending_total: '0',
    tasks: current.tasks.map((operation) => ({
      ...operation,
      actual_spent: '0',
    })),
  }
  await act(async () =>
    router.options.context.queryClient.setQueryData(
      ['execution', 'agent', 'activity', 'activity-1'],
      current,
    ),
  )
  expect(administration.getByText('Aucune demande financière.')).toBeVisible()
  expect(administration.queryByText('Déclaration sans dépense')).toBeNull()
})

test('shows an active realization correction to a read-only reviewer', async () => {
  const current = detail({ started: true, completed: true })
  const returned = {
    id: 'disbursement-returned',
    state: 'returned',
    submitted_at: '2026-08-01T10:00:00+01:00',
    decisions: [
      {
        id: 'decision-returned',
        outcome: 'returned',
        actor_name: 'Clarisse AKPON',
        actor_role: 'VALIDATEUR_DEFINITIF',
        decided_at: '2026-08-07T15:20:00+01:00',
        reason:
          'Préciser les dépenses enregistrées.\n\nJoindre les éléments attendus.',
      },
    ],
  }
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
    pending: [],
    allowed_actions: [],
  }
  const fetch = vi.fn(async (url) => {
    const path = String(url)
    if (path.includes('/auth/session'))
      return new Response(
        JSON.stringify({
          state: 'verified',
          csrf: 'csrf',
          user: {
            id: 'supervisor',
            email: 'supervisor@example.test',
            role: 'AGENT_VERIFICATEUR',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        }),
      )
    if (path.endsWith('/activities/activity-1/execution/'))
      return new Response(JSON.stringify(current))
    if (path.endsWith('/activities/activity-1/disbursement-requests/'))
      return new Response(
        JSON.stringify({ ...empty, count: 1, data: [returned] }),
      )
    return new Response(JSON.stringify(empty))
  })
  vi.stubGlobal('fetch', fetch)
  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/activity-1'],
        }),
        {
          execution: () => (
            <ExecutionView screen="detail" section="realization" />
          ),
        },
      )}
    />,
  )

  const notice = await screen.findByRole('status', {
    name: 'Réalisation retournée pour correction',
  })
  expect(notice).toHaveTextContent(
    'Retour demandé par Clarisse AKPON (Validateur définitif) le 7 août 2026 à 15:20.',
  )
  expect(notice).toHaveTextContent(
    'Préciser les dépenses enregistrées. Joindre les éléments attendus.',
  )
  expect(fetch).toHaveBeenCalledWith(
    '/api/v1/activities/activity-1/disbursement-requests/',
    expect.any(Object),
  )
  expect(fetch).toHaveBeenCalledWith(
    '/api/v1/activities/activity-1/zero-spending-declarations/',
    expect.any(Object),
  )
  expect(screen.getAllByText('En correction').length).toBeGreaterThan(0)
})

test('agent completes a subtask and keeps the draft after a failed save', async () => {
  const user = userEvent.setup()
  let attempts = 0
  let current = {
    ...detail({ started: true }),
    progress: '0.00',
    tasks: [
      {
        ...detail({ started: true }).tasks[0],
        description: 'Préparation générale',
        weight: '100.00',
        progress: '0.00',
        actual_spent: null,
        execution_completed: false,
        subtasks: [
          {
            id: 'subtask-1',
            name: 'Réserver la salle',
            description: 'Confirmer la réservation.',
            weight: '50.00',
            approved_allocation: '50000',
            progress: '0.00',
            execution_started_at: null,
            execution_completed: false,
            actual_spent: null,
            execution_observation: '',
            allowed_actions: ['record'],
          },
          {
            id: 'subtask-2',
            name: 'Préparer les supports',
            description: '',
            weight: '50.00',
            approved_allocation: '50000',
            progress: '0.00',
            execution_started_at: null,
            execution_completed: false,
            actual_spent: null,
            execution_observation: '',
            allowed_actions: ['record'],
          },
        ],
      },
    ],
  }
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
    pending: [],
    allowed_actions: [],
  }
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url, options = {}) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: 'agent',
              email: 'agent@example.test',
              role: 'AGENT_SAISIE',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      if (options.method === 'PATCH' && path.includes('/subtasks/subtask-1')) {
        attempts += 1
        if (attempts === 1)
          return new Response(JSON.stringify({ code: 'activity_stale' }), {
            status: 409,
          })
        current = {
          ...current,
          version: 7,
          progress: '50.00',
          spending_total: null,
          tasks: [
            {
              ...current.tasks[0],
              progress: '50.00',
              subtasks: current.tasks[0].subtasks.map((child) =>
                child.id === 'subtask-1'
                  ? {
                      ...child,
                      progress: '100.00',
                      execution_started_at: '2026-11-13T09:00:00Z',
                      execution_completed: true,
                      actual_spent: '45000',
                      execution_observation: 'Salle confirmée.',
                    }
                  : child,
              ),
            },
          ],
        }
        return new Response(JSON.stringify(current))
      }
      if (path.endsWith('/activities/activity-1/execution/'))
        return new Response(JSON.stringify(current))
      return new Response(JSON.stringify(empty))
    }),
  )
  render(
    <App
      router={makeExecutionRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/activity-1'],
        }),
      )}
    />,
  )

  await user.click(await screen.findByRole('button', { name: 'Développer' }))
  await user.click(
    await screen.findByRole('button', { name: 'Renseigner Réserver la salle' }),
  )
  const dialog = screen.getByRole('dialog', { name: 'Réserver la salle' })
  expect(dialog).toHaveTextContent(
    'Former les équipesTâche : Préparer la session',
  )
  const progress = within(dialog).getByLabelText('Avancement physique (%)')
  await user.clear(progress)
  await user.type(progress, '100')
  await user.type(
    within(dialog).getByLabelText('Dépense enregistrée (F CFA)'),
    '45000',
  )
  await user.type(
    within(dialog).getByLabelText('Observation'),
    'Salle confirmée.',
  )
  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() => expect(attempts).toBe(1))
  expect(
    screen.getByRole('dialog', { name: 'Réserver la salle' }),
  ).toBeVisible()
  expect(within(dialog).getByRole('alert')).toHaveTextContent(
    'Vérification refusée. Vérifiez les informations saisies.',
  )
  expect(screen.getByLabelText('Dépense enregistrée (F CFA)')).toHaveValue(
    '45 000',
  )
  expect(screen.getByLabelText('Avancement physique (%)')).toHaveValue('100')
  await user.click(screen.getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() =>
    expect(
      screen.queryByRole('dialog', { name: 'Réserver la salle' }),
    ).not.toBeInTheDocument(),
  )
  const parentRow = screen.getAllByText('Préparer la session')[0].closest('tr')
  expect(within(parentRow).getByText('50 %')).toBeVisible()
})

test('execution detail stays in page loading until all first-view reads are ready', async () => {
  let resolveFinance
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
    pending: [],
    allowed_actions: [],
  }
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: 'agent',
              email: 'agent@example.test',
              role: 'AGENT_SAISIE',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      if (path.endsWith('/activities/activity-1/execution/'))
        return new Response(JSON.stringify(detail({ started: true })))
      if (path.includes('/disbursement-requests/'))
        return new Promise((resolve) => {
          resolveFinance = resolve
        })
      return new Response(JSON.stringify(empty))
    }),
  )
  render(
    <App
      router={makeExecutionRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/activity-1'],
        }),
      )}
    />,
  )

  await waitFor(() => expect(resolveFinance).toBeTypeOf('function'))
  expect(
    screen.getByRole('status', {
      name: 'Chargement : Détail de la réalisation',
    }),
  ).toBeVisible()
  expect(screen.queryByText('Montant autorisé')).toBeNull()

  resolveFinance(new Response(JSON.stringify(empty)))
  expect(await screen.findByText('Montant autorisé')).toBeVisible()
})

test('an execution correction keeps its version across refresh and closing restores server values', async () => {
  const user = userEvent.setup()
  let current = detail({ started: true, completed: true })
  const writes = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url, options = {}) => {
      const path = String(url)
      if (path.includes('/funding-requests'))
        return new Response(
          JSON.stringify({
            object: 'list',
            count: 0,
            data: [],
            next: null,
            previous: null,
            pending: [],
            allowed_actions: [],
            activity_version: 0,
            approved_revision_id: null,
          }),
        )
      if (path.includes('/funding-requests'))
        return new Response(
          JSON.stringify({
            object: 'list',
            count: 0,
            data: [],
            next: null,
            previous: null,
            pending: [],
            allowed_actions: [],
            activity_version: 0,
            approved_revision_id: null,
          }),
        )
      if (options.method === 'PATCH') {
        writes.push(JSON.parse(options.body))
        if (writes.length === 1)
          return new Response(JSON.stringify({ code: 'activity_stale' }), {
            status: 409,
          })
        return new Response(JSON.stringify({ ...current, version: 9 }))
      }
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
            id: 'agent',
            email: 'user@example.test',
            role: 'AGENT_SAISIE',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        }
      else if (path.endsWith('/activities/activity-1/execution/'))
        body = current
      return new Response(JSON.stringify(body))
    }),
  )
  const router = makeExecutionRouter(
    createMemoryHistory({
      initialEntries: ['/execution/activities/activity-1'],
    }),
  )
  render(<App router={router} />)
  expect(await screen.findByText('Montant autorisé')).toBeVisible()
  expect(screen.getAllByText('Dépenses enregistrées')[0]).toBeVisible()
  expect(screen.getByText('Dépenses acceptées')).toBeVisible()
  const administration = within(
    screen.getByRole('region', { name: 'Demandes financières' }),
  )
  const financialDialog = await openFinancialDrawer(
    user,
    'Nouvelle demande',
    'Non renseigné',
    false,
  )
  expect(financialDialog).toHaveAccessibleName('Demande de décaissement')
  expect(
    within(
      screen.getByRole('region', {
        name: 'Suivi administratif et clôture',
      }),
    ).getAllByText('Clôture de l’activité', { exact: true })[0],
  ).toBeVisible()
  expect(
    administration.queryByRole('link', {
      name: 'Consulter les pièces justificatives',
    }),
  ).not.toBeInTheDocument()
  await user.click(
    screen.getByRole('button', {
      name: 'Modifier la réalisation Préparer la session',
    }),
  )
  expect(
    screen.getByRole('dialog', { name: 'Préparer la session' }),
  ).toHaveTextContent('Former les équipes')
  expect(
    screen.getByRole('dialog', { name: 'Préparer la session' }),
  ).toHaveTextContent('Montant prévu')
  expect(screen.getByLabelText('Dépense enregistrée (F CFA)')).toBeVisible()
  expect(screen.getByLabelText('Avancement physique (%)')).toBeVisible()
  expect(
    within(
      screen.getByRole('dialog', { name: 'Préparer la session' }),
    ).queryByText('Pièces justificatives'),
  ).not.toBeInTheDocument()
  await user.clear(screen.getByLabelText('Dépense enregistrée (F CFA)'))
  await user.type(
    screen.getByLabelText('Dépense enregistrée (F CFA)'),
    '115000',
  )
  await user.type(
    await screen.findByLabelText('Motif de la correction *'),
    'Corriger la dépense.',
  )
  await user.click(
    screen.getByLabelText('Je confirme que ce montant est correct.'),
  )
  current = {
    ...current,
    version: 8,
    tasks: [
      {
        ...current.tasks[0],
        actual_spent: '110000',
        progress: '0.00',
        execution_completed: false,
        execution_observation: 'Correction distante.',
      },
    ],
  }
  await act(async () =>
    router.options.context.queryClient.setQueryData(
      ['execution', 'agent', 'activity', 'activity-1'],
      current,
    ),
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer', exact: true }),
  )
  await waitFor(() =>
    expect(writes[0]).toEqual(
      expect.objectContaining({
        expected_version: 7,
        actual_spent: '115000',
      }),
    ),
  )
  const editor = screen.getByRole('dialog', { name: 'Préparer la session' })
  await waitFor(() =>
    expect(
      within(editor).getByRole('button', { name: 'Annuler' }),
    ).toBeEnabled(),
  )
  await user.click(within(editor).getByRole('button', { name: 'Annuler' }))
  await user.click(
    screen.getByRole('button', {
      name: 'Modifier la réalisation Préparer la session',
    }),
  )
  expect(screen.getByLabelText('Dépense enregistrée (F CFA)')).toHaveValue(
    '110 000',
  )
  expect(screen.getByLabelText('Avancement physique (%)')).toHaveValue('0')
  await user.clear(screen.getByLabelText('Dépense enregistrée (F CFA)'))
  await user.type(
    screen.getByLabelText('Dépense enregistrée (F CFA)'),
    '120000',
  )
  await user.type(
    await screen.findByLabelText('Motif de la correction *'),
    'Compléter.',
  )
  expect(
    screen.getByRole('button', { name: 'Enregistrer', exact: true }),
  ).toBeDisabled()
  await user.click(
    screen.getByLabelText('Je confirme que ce montant est correct.'),
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer', exact: true }),
  )
  await waitFor(() =>
    expect(writes[1]).toEqual(
      expect.objectContaining({ expected_version: 8, actual_spent: '120000' }),
    ),
  )
})

test('Agent records an Operation and its start in one submission', async () => {
  const user = userEvent.setup()
  let current = detail()
  const fetch = vi.fn((url, options = {}) => {
    const path = String(url)
    if (path.includes('/funding-requests'))
      return new Response(
        JSON.stringify({
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
          pending: [],
          allowed_actions: [],
          activity_version: 0,
          approved_revision_id: null,
        }),
      )
    if (path.includes('/auth/session'))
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
    if (path.endsWith('/execution/history/'))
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
    if (
      path.endsWith('/disbursement-requests/') ||
      path.endsWith('/zero-spending-declarations/')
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
    if (path.endsWith('/virement-requests/'))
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
    if (path.includes('/tasks/') && options.method === 'PATCH') {
      current = detail({ started: true, completed: true })
      return Promise.resolve(new Response(JSON.stringify(current)))
    }
    if (path.endsWith('/activities/activity-1/execution/'))
      return Promise.resolve(new Response(JSON.stringify(current)))
    return Promise.resolve(new Response('{}', { status: 404 }))
  })
  vi.stubGlobal('fetch', fetch)
  render(
    <App
      router={makeExecutionRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/activity-1'],
        }),
      )}
    />,
  )
  expect(await screen.findByText('Montant autorisé')).toBeVisible()
  expect(screen.getByText('Non commencée')).toBeVisible()
  await user.click(
    screen.getByRole('button', { name: 'Renseigner Préparer la session' }),
  )
  expect(screen.queryByRole('button', { name: 'Démarrer' })).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Enregistrer' }))
  expect(
    await screen.findByText(
      'Renseignez l’avancement ou la dépense avant d’enregistrer.',
    ),
  ).toBeVisible()
  expect(
    await screen.findByLabelText('Dépense enregistrée (F CFA)'),
  ).toBeVisible()
  await user.type(
    screen.getByLabelText('Dépense enregistrée (F CFA)'),
    '100000',
  )
  await user.clear(screen.getByLabelText('Avancement physique (%)'))
  await user.type(screen.getByLabelText('Avancement physique (%)'), '100')
  await user.click(screen.getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() =>
    expect(fetch).toHaveBeenCalledWith(
      '/api/v1/activities/activity-1/tasks/22222222-2222-4222-8222-222222222222/execution/',
      expect.objectContaining({
        method: 'PATCH',
        body: JSON.stringify({
          action: 'record',
          expected_version: 5,
          expected_approved_revision_id: '11111111-1111-4111-8111-111111111111',
          actual_spent: '100000',
          execution_completed: true,
          execution_observation: '',
          progress: '100',
        }),
      }),
    ),
  )
})

test.each([
  [
    'execution.progress',
    'Avancement physique (%)',
    'Dépense enregistrée (F CFA)',
  ],
  ['expense.correct', 'Dépense enregistrée (F CFA)', 'Avancement physique (%)'],
])('the editor limits changes to %s', async (permission, editable, locked) => {
  const user = userEvent.setup()
  const mutate = vi.fn().mockResolvedValue({})
  const activity = { ...detail({ started: true }), permissions: [permission] }
  const task = {
    ...activity.tasks[0],
    weight: '100',
    progress: '50.00',
    actual_spent: '1000',
    execution_completed: false,
  }
  render(
    <TaskEditor
      activity={activity}
      task={task}
      target={task}
      isSubtask={false}
      pending={false}
      mutate={mutate}
    />,
  )
  expect(screen.getByLabelText(locked)).toBeDisabled()
  const input = screen.getByLabelText(editable)
  expect(input).toBeEnabled()
  await user.clear(input)
  await user.type(input, permission === 'expense.correct' ? '2000' : '60')
  await user.type(
    screen.getByLabelText('Motif de la correction *'),
    'Valeur mise à jour',
  )
  await user.click(screen.getByRole('button', { name: 'Enregistrer' }))
  expect(mutate).toHaveBeenCalledWith(
    task.id,
    null,
    expect.objectContaining({
      progress: permission === 'execution.progress' ? '60' : '50',
      ...(permission === 'expense.correct' ? { actual_spent: '2000' } : {}),
    }),
  )
})

test('finance access opens requests without physical execution access', async () => {
  const current = {
    ...detail({ started: true }),
    readable_sections: ['finance'],
    progress: null,
    completed_tasks: null,
    works_completed: null,
    spending_total: null,
    balance: null,
    realization_status: null,
    permissions: [],
    allowed_actions: [],
  }
  const fetch = vi.fn((url) => {
    const path = String(url)
    if (path.includes('/auth/session'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'csrf',
            expires_at: new Date(Date.now() + 60000).toISOString(),
            user: {
              id: 'agent',
              email: 'user@example.test',
              role: 'AGENT_SAISIE',
              permissions: [
                'partner.read',
                'project.read',
                'pta.read',
                'activity.read',
                'finance.read',
              ],
            },
          }),
        ),
      )
    if (path.endsWith('/activities/activity-1/execution/'))
      return Promise.resolve(new Response(JSON.stringify(current)))
    if (
      /\/(funding|disbursement|virement|reversement)-requests\//.test(path) ||
      path.endsWith('/zero-spending-declarations/')
    )
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: 0,
            data: [],
            next: null,
            previous: null,
            pending: [],
            allowed_actions: [],
            activity_version: current.version,
            approved_revision_id: current.approved_revision_id,
          }),
        ),
      )
    return Promise.resolve(new Response('{}', { status: 404 }))
  })
  vi.stubGlobal('fetch', fetch)
  render(
    <App
      router={makeExecutionRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/activity-1'],
        }),
      )}
    />,
  )
  expect(
    await screen.findByRole('region', { name: 'Demandes financières' }),
  ).toBeVisible()
  expect(
    screen.queryByRole('button', { name: 'Renseigner Préparer la session' }),
  ).not.toBeInTheDocument()
  expect(screen.queryByText('Avancement physique')).not.toBeInTheDocument()
  expect(
    fetch.mock.calls.some(([url]) =>
      String(url).includes('/disbursement-requests/'),
    ),
  ).toBe(true)
  expect(
    fetch.mock.calls.some(([url]) =>
      String(url).includes('/execution/history/'),
    ),
  ).toBe(false)
})
