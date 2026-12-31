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
  makeExecutionRouter,
  openFinancialDrawer,
  detail,
} from './execution.test-support'

test('financial summary keeps the current authorization state on older history pages', async () => {
  const execution = detail({ started: true, completed: true })
  execution.virement_context = {
    ...execution.virement_context,
    disbursement_state: 'submitted',
  }
  const oldReturnedRequest = {
    id: 'old-returned-request',
    amount: '90000',
    state: 'returned',
    decisions: [],
    cancellation: null,
    allowed_actions: ['read'],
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
        return new Response(JSON.stringify(execution))
      if (path.includes('/disbursement-requests/?cursor=older'))
        return new Response(
          JSON.stringify({
            ...empty,
            count: 1,
            data: [oldReturnedRequest],
            previous: '/api/v1/activities/activity-1/disbursement-requests/',
          }),
        )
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

  const situation = within(
    await screen.findByRole('region', { name: 'Situation financière' }),
  )
  expect(
    within(situation.getByText('Montant autorisé').parentElement).getByText(
      'Autorisation en cours',
    ),
  ).toBeVisible()
})

test('a funding row opens only that current request without another read', async () => {
  const user = userEvent.setup()
  const current = detail({ started: true, completed: true })
  const funding = {
    object: 'list',
    count: 2,
    data: [
      {
        id: 'funding-new',
        amount: '25000',
        state: 'submitted',
        snapshot: { old_allocation: '100000', new_allocation: '125000' },
        submitted_at: '2026-11-02T09:00:00Z',
        decisions: [],
        cancellation: null,
        allowed_actions: ['read'],
      },
      {
        id: 'funding-old',
        amount: '10000',
        state: 'approved',
        snapshot: { old_allocation: '90000', new_allocation: '100000' },
        submitted_at: '2026-10-20T09:00:00Z',
        decisions: [],
        cancellation: null,
        allowed_actions: ['read'],
      },
    ],
    next: '/api/v1/activities/activity-1/funding-requests/?cursor=older-funding',
    previous: null,
    pending: [],
    allowed_actions: [],
    activity_version: current.version,
    approved_revision_id: current.approved_revision_id,
  }
  const fundingReads = []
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
              id: 'supervisor',
              email: 'supervisor@example.test',
              role: 'AGENT_VERIFICATEUR',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      if (path.includes('/funding-requests')) {
        fundingReads.push(path)
        return new Response(JSON.stringify(funding))
      }
      if (path.endsWith('/activities/activity-1/execution/'))
        return new Response(JSON.stringify(current))
      return new Response(
        JSON.stringify({
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        }),
      )
    }),
  )
  const router = makeExecutionRouter(
    createMemoryHistory({
      initialEntries: ['/execution/activities/activity-1'],
    }),
  )
  render(<App router={router} />)

  const requests = await screen.findByRole('region', {
    name: 'Demandes financières',
  })
  const fundingPagination = within(requests).getByRole('navigation', {
    name: 'Pagination - Financements complémentaires',
  })
  await user.click(
    within(fundingPagination).getByRole('button', { name: 'Suivant' }),
  )
  await waitFor(() => {
    expect(router.state.location.pathname).toBe(
      '/execution/activities/activity-1',
    )
    expect(router.state.location.search).toEqual({})
  })
  const currentRequests = await screen.findByRole('region', {
    name: 'Demandes financières',
  })
  await user.click(
    within(currentRequests).getAllByRole('button', { name: 'Consulter' })[0],
  )

  const dialog = await screen.findByRole('dialog', {
    name: 'Financement complémentaire',
  })
  expect(
    within(dialog).getByRole('heading', { name: /25.*000.*À prévalider/ }),
  ).toBeVisible()
  expect(
    within(dialog).queryByRole('heading', { name: /10.*000.*Approuvé/ }),
  ).toBeNull()
  expect(
    within(dialog).queryByRole('navigation', {
      name: 'Pagination - Financements complémentaires',
    }),
  ).toBeNull()
  expect(fundingReads).toHaveLength(2)
  expect(fundingReads).toEqual([
    expect.stringMatching(/\/funding-requests\/$/),
    expect.stringMatching(/\/funding-requests\/\?cursor=older-funding$/),
  ])
})

test('Agent submits a zero-spending declaration without financial requests', async () => {
  const user = userEvent.setup()
  let current = {
    ...detail({ started: true, completed: true }),
    spending_total: '0',
    balance: '100000',
    required_reversement: '0',
    realization_status: 'completed_pending_validation',
    closure_blockers: ['zero_spending_not_approved'],
    tasks: [
      {
        ...detail({ started: true, completed: true }).tasks[0],
        actual_spent: '0',
        variance: '-100000',
      },
    ],
  }
  let declarations = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
  }
  const emptyList = { ...declarations }
  let submissionAttempts = 0
  const cancellationWrites = []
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
    if (
      path.endsWith('/zero-spending-declarations/') &&
      options.method === 'POST'
    ) {
      submissionAttempts += 1
      if (submissionAttempts === 1)
        return Promise.resolve(
          new Response(
            JSON.stringify({
              detail: {
                code: 'zero_spending_invalid',
                message: 'La déclaration doit être corrigée.',
              },
            }),
            { status: 422 },
          ),
        )
      const body = JSON.parse(options.body)
      declarations = {
        ...declarations,
        count: 1,
        data: [
          {
            id: 'zero-1',
            activity_id: current.id,
            approved_revision_id: current.approved_revision_id,
            snapshot: { total: '0', operations: [] },
            reason: body.reason,
            state: 'submitted',
            submitter_id: 'agent',
            submitted_at: '2026-11-03T10:00:00Z',
            decisions: [],
            cancellation: null,
            allowed_actions: ['read', 'cancel'],
          },
        ],
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({ ...declarations.data[0], activity_version: 8 }),
        ),
      )
    }
    if (
      path.endsWith('/zero-spending-declarations/zero-1/cancellation/') &&
      options.method === 'POST'
    ) {
      const body = JSON.parse(options.body)
      cancellationWrites.push(body)
      declarations = {
        ...declarations,
        data: [
          {
            ...declarations.data[0],
            state: 'cancelled',
            cancellation: {
              actor_id: 'agent',
              occurred_at: '2026-11-03T10:05:00Z',
              reason: body.reason,
            },
            allowed_actions: ['read'],
          },
        ],
      }
      current = { ...current, version: 9 }
      return Promise.resolve(
        new Response(
          JSON.stringify({ ...declarations.data[0], activity_version: 9 }),
        ),
      )
    }
    if (path.endsWith('/zero-spending-declarations/'))
      return Promise.resolve(new Response(JSON.stringify(declarations)))
    if (path.endsWith('/activities/activity-1/execution/'))
      return Promise.resolve(new Response(JSON.stringify(current)))
    if (
      path.endsWith('/execution/history/') ||
      path.endsWith('/disbursement-requests/') ||
      path.endsWith('/virement-requests/')
    )
      return Promise.resolve(new Response(JSON.stringify(emptyList)))
    return Promise.resolve(new Response('{}', { status: 404 }))
  })
  vi.stubGlobal('fetch', fetch)
  const router = makeExecutionRouter(
    createMemoryHistory({
      initialEntries: ['/execution/activities/activity-1'],
    }),
  )
  render(<App router={router} />)
  await openFinancialDrawer(user)
  expect(
    await screen.findByRole('heading', {
      name: 'Déclaration de dépense nulle',
    }),
  ).toBeVisible()
  expect(screen.queryByText('Autorisation de décaissement')).toBeNull()
  expect(screen.queryByText('Autorisation de virement')).toBeNull()
  expect(
    screen.getByRole('heading', { name: 'Situation financière' }),
  ).toBeVisible()
  expect(screen.queryByText(/^Réalisation\s*:/)).not.toBeInTheDocument()
  expect(screen.queryByText('Écart financier')).not.toBeInTheDocument()
  expect(
    within(screen.getByText('Dépenses acceptées').parentElement).getByText(
      'Réalisation à soumettre',
    ),
  ).toBeVisible()
  await user.type(
    screen.getByLabelText('Motif de l’absence de dépense *'),
    'Les moyens propres ont suffi.',
  )
  current = { ...current, version: 8 }
  await act(async () =>
    router.options.context.queryClient.setQueryData(
      ['execution', 'agent', 'activity', 'activity-1'],
      current,
    ),
  )
  await user.click(
    screen.getByRole('button', { name: 'Soumettre la déclaration' }),
  )
  const dialog = screen.getByRole('dialog')
  expect(await within(dialog).findByRole('alert')).toHaveTextContent(
    'Vérifiez les informations saisies.',
  )
  expect(
    within(dialog).getByText('Déclaration refusée. Vérifiez le motif saisi.'),
  ).toBeVisible()
  expect(
    within(dialog).getByLabelText('Motif de l’absence de dépense *'),
  ).toHaveValue('Les moyens propres ont suffi.')
  await user.click(
    within(dialog).getByRole('button', { name: 'Soumettre la déclaration' }),
  )
  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  expect(fetch).toHaveBeenCalledWith(
    '/api/v1/activities/activity-1/zero-spending-declarations/',
    expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({
        expected_version: 7,
        expected_approved_revision_id: current.approved_revision_id,
        reason: 'Les moyens propres ont suffi.',
      }),
    }),
  )

  const requests = await screen.findByRole('region', {
    name: 'Demandes financières',
  })
  await user.click(
    await within(requests).findByRole('button', { name: 'Consulter' }),
  )
  const cancellationDialog = await screen.findByRole('dialog', {
    name: 'Déclaration sans dépense',
  })
  await user.type(
    within(cancellationDialog).getByLabelText('Motif d’annulation *'),
    'Une dépense doit être corrigée.',
  )
  await user.click(
    within(cancellationDialog).getByRole('button', {
      name: 'Annuler la déclaration',
    }),
  )
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(cancellationWrites).toEqual([
    {
      expected_version: 8,
      reason: 'Une dépense doit être corrigée.',
    },
  ])

  await openFinancialDrawer(user)
  expect(screen.getByLabelText('Motif de l’absence de dépense *')).toBeVisible()
})

test('historical zero-spending page points to the active declaration', async () => {
  const user = userEvent.setup()
  const current = {
    ...detail({ started: true, completed: true }),
    spending_total: '0',
    mutation_unavailable_reason: 'zero_spending_frozen',
    closure_blockers: ['zero_spending_not_approved'],
  }
  const active = {
    id: 'zero-current',
    activity_id: current.id,
    approved_revision_id: current.approved_revision_id,
    snapshot: { total: '0', operations: [] },
    reason: 'Déclaration active.',
    state: 'submitted',
    submitter_id: 'agent',
    submitted_at: '2026-11-03T12:00:00Z',
    decisions: [],
    allowed_actions: ['read'],
    activity_version: 8,
  }
  const returned = {
    ...active,
    id: 'zero-returned',
    reason: 'Ancienne déclaration.',
    state: 'returned',
  }
  const emptyList = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
  }
  const fetch = vi.fn((url) => {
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
    if (path.includes('/zero-spending-declarations/?cursor=older'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: 2,
            data: [returned],
            next: null,
            previous:
              '/api/v1/activities/activity-1/zero-spending-declarations/?cursor=newer',
          }),
        ),
      )
    if (
      path.endsWith('/zero-spending-declarations/') ||
      path.includes('/zero-spending-declarations/?cursor=newer')
    )
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: 2,
            data: [active, returned],
            next: '/api/v1/activities/activity-1/zero-spending-declarations/?cursor=older',
            previous: null,
          }),
        ),
      )
    if (path.endsWith('/activities/activity-1/execution/'))
      return Promise.resolve(new Response(JSON.stringify(current)))
    if (
      path.endsWith('/execution/history/') ||
      path.endsWith('/disbursement-requests/') ||
      path.endsWith('/virement-requests/')
    )
      return Promise.resolve(new Response(JSON.stringify(emptyList)))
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
  await openFinancialDrawer(user, 'Reprendre')
  expect(await screen.findByText('Motif : Ancienne déclaration.')).toBeVisible()
  expect(
    screen.queryByRole('button', { name: 'Soumettre la déclaration' }),
  ).toBeNull()
  await user.click(screen.getByText('Déclarations retournées ou annulées'))
  const historicalEntry = screen
    .getByText('Ancienne déclaration.')
    .closest('li')
  expect(
    within(historicalEntry).getByText('Retournée pour correction'),
  ).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Précédent' }))
  await openFinancialDrawer(user, 'Reprendre')
  expect(await screen.findByText('Motif : Ancienne déclaration.')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Fermer' }))
  await openFinancialDrawer(user, 'Consulter')
  expect(await screen.findByText('Motif : Déclaration active.')).toBeVisible()
})

test('completed work exposes the financial blocker without a closure action', async () => {
  const current = {
    ...detail({ started: true, completed: true }),
    closure_blockers: ['zero_spending_not_approved'],
  }
  const emptyList = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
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
      if (path.includes('/funding-requests'))
        return new Response(
          JSON.stringify({
            ...emptyList,
            pending: [],
            allowed_actions: [],
            activity_version: current.version,
            approved_revision_id: current.approved_revision_id,
          }),
        )
      if (path.endsWith('/activities/activity-1/execution/'))
        return new Response(JSON.stringify(current))
      return new Response(JSON.stringify(emptyList))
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

  const closureRow = (
    await screen.findByText('Clôture de l’activité', {
      exact: true,
      selector: 'strong',
    })
  ).closest('section')
  expect(closureRow).toHaveTextContent(
    'La déclaration sans dépense doit être validée.',
  )
  expect(within(closureRow).queryByRole('button')).toBeNull()
})

test('Agent submits finalized spending for disbursement authorization', async () => {
  const user = userEvent.setup()
  let requests = []
  let cancellationAttempts = 0
  const fetch = vi.fn((url, options = {}) => {
    const path = String(url)
    if (
      [
        '/api/v1/activities/activity-1/reversement-requests/',
        '/api/v1/activities/activity-1/zero-spending-declarations/',
      ].includes(path) ||
      path.startsWith('/api/v1/notifications/')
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
    if (path.endsWith('/disbursement-requests/') && options.method === 'POST') {
      requests = [
        {
          id: '33333333-3333-4333-8333-333333333333',
          activity_id: 'activity-1',
          amount: '100000',
          state: 'submitted',
          activity_version: 8,
          decisions: [],
          cancellation: null,
          allowed_actions: ['read', 'cancel'],
        },
      ]
      return Promise.resolve(new Response(JSON.stringify(requests[0])))
    }
    if (path.endsWith('/cancellation/') && options.method === 'POST') {
      cancellationAttempts += 1
      if (cancellationAttempts === 1)
        return Promise.resolve(
          new Response(
            JSON.stringify({
              detail: {
                code: 'version_conflict',
                message: 'La demande a changé. Réessayez.',
              },
            }),
            { status: 409 },
          ),
        )
      requests[0] = {
        ...requests[0],
        state: 'cancelled',
        activity_version: 9,
        cancellation: { reason: 'Corriger les montants.' },
        allowed_actions: ['read'],
      }
      return Promise.resolve(new Response(JSON.stringify(requests[0])))
    }
    if (
      path.includes('/disbursement-requests/') &&
      !path.endsWith('/disbursement-requests/')
    )
      return Promise.resolve(new Response(JSON.stringify(requests[0])))
    if (path.endsWith('/disbursement-requests/'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: requests.length,
            data: requests,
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
    if (path.endsWith('/activities/activity-1/execution/'))
      return Promise.resolve(
        new Response(
          JSON.stringify(detail({ started: true, completed: true })),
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
  await openFinancialDrawer(user)
  await user.click(
    await screen.findByRole('button', {
      name: 'Faire la demande',
    }),
  )
  await waitFor(() =>
    expect(
      within(
        screen.getByRole('region', { name: 'Demandes financières' }),
      ).getByText('À prévalider'),
    ).toBeVisible(),
  )
  await waitFor(() =>
    expect(fetch).toHaveBeenCalledWith(
      '/api/v1/activities/activity-1/disbursement-requests/',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          expected_version: 7,
          expected_approved_revision_id: '11111111-1111-4111-8111-111111111111',
          amount: '100000',
          observation: '',
        }),
      }),
    ),
  )
  await user.click(
    screen.getByRole('button', {
      name: 'Consulter',
    }),
  )
  expect(
    await screen.findByRole('dialog', { name: 'Demande de décaissement' }),
  ).toBeVisible()
  expect(fetch).not.toHaveBeenCalledWith(
    '/api/v1/activities/activity-1/disbursement-requests/33333333-3333-4333-8333-333333333333/',
    expect.anything(),
  )
  await user.type(screen.getByLabelText('Motif *'), 'Corriger les montants.')
  await user.click(screen.getByRole('button', { name: 'Annuler la demande' }))
  const cancellationDialog = screen.getByRole('dialog', {
    name: 'Demande de décaissement',
  })
  expect(
    await within(cancellationDialog).findByRole('alert'),
  ).toHaveTextContent(
    'Vérification refusée. Vérifiez les informations saisies.',
  )
  expect(within(cancellationDialog).getByLabelText('Motif *')).toHaveValue(
    'Corriger les montants.',
  )
  await user.click(
    within(cancellationDialog).getByRole('button', {
      name: 'Annuler la demande',
    }),
  )
  await waitFor(() =>
    expect(
      screen.queryByRole('dialog', { name: 'Demande de décaissement' }),
    ).toBeNull(),
  )
  const requestsRegion = screen.getByRole('region', {
    name: 'Demandes financières',
  })
  expect(
    await within(requestsRegion).findByText('Annulée', { exact: true }),
  ).toBeVisible()
  expect(
    within(requestsRegion).queryByText('À prévalider'),
  ).not.toBeInTheDocument()
  await user.click(
    within(requestsRegion).getByRole('button', { name: 'Consulter' }),
  )
  const cancelled = await screen.findByRole('dialog', {
    name: 'Demande de décaissement',
  })
  expect(within(cancelled).getByText('Annulée', { exact: true })).toBeVisible()
  expect(
    within(cancelled).queryByRole('button', { name: 'Annuler la demande' }),
  ).not.toBeInTheDocument()
})

test('financial review opens as a local modal without replacing the Activity page', async () => {
  const user = userEvent.setup()
  let decisionBody = null
  let decisionAttempts = 0
  let request = {
    id: '33333333-3333-4333-8333-333333333333',
    activity_id: 'activity-1',
    amount: '100000',
    state: 'submitted',
    submitted_at: '2026-10-29T09:00:00Z',
    activity_version: 7,
    decisions: [],
    cancellation: null,
    allowed_actions: ['read', 'prevalidate', 'return'],
  }
  const olderRequest = {
    ...request,
    id: '22222222-2222-4222-8222-222222222222',
    amount: '50000',
    state: 'cancelled',
    submitted_at: '2026-10-20T09:00:00Z',
    allowed_actions: ['read'],
  }
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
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
              id: 'supervisor',
              email: 'supervisor@example.test',
              role: 'AGENT_VERIFICATEUR',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      if (
        path.endsWith(`/disbursement-requests/${request.id}/decisions/`) &&
        options.method === 'POST'
      ) {
        decisionAttempts += 1
        decisionBody = JSON.parse(options.body)
        if (decisionAttempts === 1)
          return new Response(
            JSON.stringify({
              detail: {
                code: 'version_conflict',
                message: 'La demande a changé. Réessayez.',
              },
            }),
            { status: 409 },
          )
        request = {
          ...request,
          state: 'prevalidated',
          activity_version: 8,
          allowed_actions: ['read'],
          decisions: [
            {
              id: 'decision-1',
              stage: 'supervisor',
              outcome: 'prevalidated',
              actor_name: 'Superviseur',
              decided_at: '2026-10-30T09:00:00Z',
              reason: 'Dossier vérifié.',
            },
          ],
        }
        return new Response(JSON.stringify(request))
      }
      if (path.endsWith(`/disbursement-requests/${request.id}/`))
        return new Response(JSON.stringify(request))
      if (path.includes('/disbursement-requests/?cursor=older'))
        return new Response(
          JSON.stringify({
            ...empty,
            count: 2,
            data: [olderRequest],
            previous: '/api/v1/activities/activity-1/disbursement-requests/',
          }),
        )
      if (path.endsWith('/disbursement-requests/'))
        return new Response(
          JSON.stringify({
            ...empty,
            count: 2,
            data: [request],
            next: '/api/v1/activities/activity-1/disbursement-requests/?cursor=older',
          }),
        )
      if (path.endsWith('/activities/activity-1/execution/'))
        return new Response(
          JSON.stringify(detail({ started: true, completed: true })),
        )
      return new Response(JSON.stringify(empty))
    }),
  )

  const history = createMemoryHistory({
    initialEntries: ['/execution/activities/activity-1'],
  })
  const router = makeExecutionRouter(history)
  render(<App router={router} />)

  const financialRequests = await screen.findByRole('region', {
    name: 'Demandes financières',
  })
  await user.click(
    within(financialRequests).getByRole('button', { name: 'Suivant' }),
  )
  await waitFor(() => expect(history.location.search).toBe(''))
  const olderFinancialRequests = await screen.findByRole('region', {
    name: 'Demandes financières',
  })
  expect(
    await within(olderFinancialRequests).findByText('50 000 F CFA'),
  ).toBeVisible()
  await user.click(
    within(olderFinancialRequests).getByRole('button', { name: 'Précédent' }),
  )
  const currentFinancialRequests = await screen.findByRole('region', {
    name: 'Demandes financières',
  })
  expect(
    await within(currentFinancialRequests).findByText('100 000 F CFA'),
  ).toBeVisible()

  const dialog = await openFinancialDrawer(user, 'Examiner')
  expect(dialog).toHaveAccessibleName('Demande de décaissement')
  expect(history.location.search).toBe('')
  expect(currentFinancialRequests).toBeInTheDocument()
  expect(within(dialog).queryByLabelText(/montant/i)).toBeNull()
  expect(within(dialog).queryByLabelText(/pièce|fichier/i)).toBeNull()
  expect(within(dialog).queryByText('Pièces justificatives')).toBeNull()
  expect(within(dialog).queryByText(/Historique des demandes/)).toBeNull()
  const refreshedRequest = {
    ...request,
    state: 'prevalidated',
    allowed_actions: ['read'],
    decisions: [
      {
        id: 'remote-decision',
        stage: 'supervisor',
        outcome: 'prevalidated',
        actor_name: 'Autre Superviseur',
        decided_at: '2026-10-30T08:00:00Z',
        reason: 'Décision distante.',
      },
    ],
  }
  const financeQueryKey = router.options.context.queryClient
    .getQueryCache()
    .getAll()
    .find((query) => query.queryKey[2] === 'finance')?.queryKey
  expect(financeQueryKey).toBeDefined()
  await act(async () =>
    router.options.context.queryClient.setQueryData(financeQueryKey, {
      ...empty,
      count: 1,
      data: [refreshedRequest],
    }),
  )
  expect(await within(dialog).findByText('Décision distante.')).toBeVisible()
  expect(
    within(dialog).queryByRole('button', { name: 'Prévalider' }),
  ).toBeNull()
  await act(async () =>
    router.options.context.queryClient.setQueryData(financeQueryKey, {
      ...empty,
      count: 1,
      data: [request],
    }),
  )
  await user.type(
    await within(dialog).findByLabelText('Observation / motif du retour'),
    'Dossier vérifié.',
  )
  await act(async () =>
    router.options.context.queryClient.setQueryData(financeQueryKey, {
      ...empty,
      count: 1,
      data: [{ ...request, activity_version: 9 }],
    }),
  )
  await user.click(within(dialog).getByRole('button', { name: 'Prévalider' }))

  await waitFor(() => expect(decisionAttempts).toBe(1))
  expect(await within(dialog).findByRole('alert')).toHaveTextContent(
    'Vérifiez les informations saisies.',
  )
  expect(
    within(dialog).getByText(
      'Vérification refusée. Vérifiez les informations saisies.',
    ),
  ).toBeVisible()
  expect(screen.getByRole('dialog')).toBeVisible()
  expect(
    within(dialog).getByLabelText('Observation / motif du retour'),
  ).toHaveValue('Dossier vérifié.')
  await user.click(within(dialog).getByRole('button', { name: 'Prévalider' }))

  await waitFor(() =>
    expect(decisionBody).toEqual({
      expected_version: 7,
      decision: 'prevalidate',
      reason: 'Dossier vérifié.',
    }),
  )
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(
    within(currentFinancialRequests).queryByText(
      /^Prévalidation · Superviseur/,
    ),
  ).not.toBeInTheDocument()

  await act(async () =>
    history.push(
      `/execution/activities/activity-1?financeRequest=${request.id}`,
    ),
  )
  await waitFor(() =>
    expect(history.location.search.financeRequest).toBeUndefined(),
  )
  expect(screen.queryByRole('dialog')).toBeNull()
})

test('virement review uses the shared decision composition and submits its observation', async () => {
  const user = userEvent.setup()
  const requestId = '44444444-4444-4444-8444-444444444444'
  let decisionBody = null
  let request = {
    id: requestId,
    activity_id: 'activity-1',
    disbursement_request_id: '33333333-3333-4333-8333-333333333333',
    amount: '100000',
    state: 'submitted',
    submitted_at: '2026-10-29T09:00:00Z',
    activity_version: 7,
    decisions: [],
    cancellation: null,
    allowed_actions: ['read', 'prevalidate', 'return'],
  }
  const execution = detail({ started: true, completed: true })
  execution.virement_context = {
    disbursement_request_id: request.disbursement_request_id,
    amount: request.amount,
    current_request_id: request.id,
    current_state: request.state,
    can_submit: false,
    unavailable_reason: 'virement_exists',
  }
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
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
              id: 'supervisor',
              email: 'supervisor@example.test',
              role: 'AGENT_VERIFICATEUR',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      if (
        path.endsWith(`/virement-requests/${requestId}/decisions/`) &&
        options.method === 'POST'
      ) {
        decisionBody = JSON.parse(options.body)
        request = {
          ...request,
          state: 'prevalidated',
          activity_version: 8,
          allowed_actions: ['read'],
        }
        return new Response(JSON.stringify(request))
      }
      if (path.endsWith(`/virement-requests/${requestId}/`))
        return new Response(JSON.stringify(request))
      if (path.endsWith('/virement-requests/'))
        return new Response(
          JSON.stringify({ ...empty, count: 1, data: [request] }),
        )
      if (path.endsWith('/activities/activity-1/execution/'))
        return new Response(JSON.stringify(execution))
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

  const dialog = await openFinancialDrawer(user, 'Examiner')
  expect(dialog).toHaveAccessibleName('Demande de virement')
  expect(within(dialog).getByText('À prévalider')).toBeVisible()
  expect(within(dialog).queryByText(/Type de demande/)).toBeNull()
  expect(
    within(dialog).getByText('Date de soumission: 29 octobre 2026'),
  ).toBeVisible()
  expect(
    within(dialog).queryByRole('heading', { name: 'Décisions' }),
  ).toBeNull()
  expect(within(dialog).queryByText('Aucune décision.')).toBeNull()
  expect(within(dialog).queryByText(/Historique des demandes/)).toBeNull()
  await user.type(
    within(dialog).getByLabelText('Observation / motif du retour'),
    'Virement vérifié.',
  )
  await user.click(within(dialog).getByRole('button', { name: 'Prévalider' }))

  await waitFor(() =>
    expect(decisionBody).toEqual({
      expected_version: 7,
      decision: 'prevalidate',
      reason: 'Virement vérifié.',
    }),
  )
  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
  )
  const requestsRegion = screen.getByRole('region', {
    name: 'Demandes financières',
  })
  expect(
    await within(requestsRegion).findByText('À valider', { exact: true }),
  ).toBeVisible()
  expect(
    within(requestsRegion).queryByText('À prévalider'),
  ).not.toBeInTheDocument()
  await user.click(
    within(requestsRegion).getByRole('button', { name: 'Consulter' }),
  )
  const reviewed = await screen.findByRole('dialog', {
    name: 'Demande de virement',
  })
  expect(within(reviewed).getByText('À valider', { exact: true })).toBeVisible()
  expect(
    within(reviewed).queryByRole('button', { name: 'Prévalider' }),
  ).not.toBeInTheDocument()
})

test('virement review displays the total of previously authorized virements', async () => {
  const execution = detail({ started: true, completed: true })
  execution.virement_context = {
    ...execution.virement_context,
    authorized_amount: '100000',
    transferred_amount: '25000',
  }
  const request = {
    id: 'virement-missing',
    activity_version: execution.version,
    amount: null,
    state: 'submitted',
    decisions: [],
    allowed_actions: ['read'],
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
        return new Response(JSON.stringify(execution))
      if (path.endsWith('/virement-requests/'))
        return new Response(
          JSON.stringify({ ...empty, count: 1, data: [request] }),
        )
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

  await userEvent
    .setup()
    .click(await screen.findByRole('button', { name: 'Consulter' }))
  const dialog = await screen.findByRole('dialog', {
    name: 'Demande de virement',
  })
  expect(
    within(
      within(dialog).getByText('Virements déjà autorisés').parentElement,
    ).getByText('25 000 F CFA'),
  ).toBeVisible()
})

test('Agent sees the next partial-virement form while the approved one remains confirmable', async () => {
  const user = userEvent.setup()
  const sourceId = '33333333-3333-4333-8333-333333333333'
  const requestId = '44444444-4444-4444-8444-444444444444'
  const approvedRequestId = '44444444-4444-4444-8444-444444444443'
  const approvedVirement = {
    id: approvedRequestId,
    activity_id: 'activity-1',
    disbursement_request_id: sourceId,
    amount: '25000',
    state: 'approved',
    submitter_id: 'agent',
    submitted_at: '2026-10-28T09:00:00Z',
    cancellation: null,
    decisions: [],
    allowed_actions: ['read', 'declare_confirmation'],
    current_confirmation: null,
    activity_version: 7,
  }
  let virement = approvedVirement
  const execution = detail({ started: true, completed: true })
  execution.disbursement_can_submit = false
  execution.virement_context = {
    disbursement_request_id: sourceId,
    amount: '100000',
    transferred_amount: '25000',
    current_request_id: approvedRequestId,
    current_state: 'approved',
    can_submit: true,
    unavailable_reason: null,
  }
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
    if (path.endsWith('/disbursement-requests/'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: 1,
            data: [],
            next: null,
            previous: null,
          }),
        ),
      )
    if (path.endsWith('/virement-requests/') && options.method === 'POST') {
      virement = {
        id: requestId,
        activity_id: 'activity-1',
        disbursement_request_id: sourceId,
        approved_revision_id: execution.approved_revision_id,
        amount: '100000',
        state: 'submitted',
        submitter_id: 'agent',
        submitted_at: new Date().toISOString(),
        cancellation: null,
        decisions: [],
        allowed_actions: ['read', 'cancel'],
        activity_version: 8,
      }
      execution.version = 8
      execution.virement_context = {
        ...execution.virement_context,
        current_request_id: requestId,
        current_state: 'submitted',
        can_submit: false,
        unavailable_reason: 'virement_exists',
      }
      return Promise.resolve(new Response(JSON.stringify(virement)))
    }
    if (
      path.endsWith(
        `/virement-requests/${approvedRequestId}/confirmation/history/`,
      )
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
    if (path.endsWith(`/virement-requests/${approvedRequestId}/`))
      return Promise.resolve(new Response(JSON.stringify(approvedVirement)))
    if (path.endsWith(`/virement-requests/${requestId}/`))
      return Promise.resolve(new Response(JSON.stringify(virement)))
    if (path.endsWith('/virement-requests/'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: virement ? 1 : 0,
            data: virement ? [virement] : [],
            next: null,
            previous: null,
          }),
        ),
      )
    if (path.endsWith('/activities/activity-1/execution/'))
      return Promise.resolve(new Response(JSON.stringify(execution)))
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
  const requestDialog = await openFinancialDrawer(
    user,
    'Nouvelle demande',
    null,
    true,
    'Autorisation de virement',
    false,
  )
  expect(within(requestDialog).getByText('Budget prévu')).toBeVisible()
  expect(
    within(requestDialog).getByText('Virements déjà autorisés'),
  ).toBeVisible()
  expect(
    within(
      within(requestDialog).getByText('Virements déjà autorisés').parentElement,
    ).getByText('25 000 F CFA'),
  ).toBeVisible()
  expect(
    within(requestDialog).getByRole('textbox', {
      name: 'Montant total demandé (F CFA)',
    }),
  ).toHaveValue('100\u202f000')
  await waitFor(() =>
    expect(
      within(requestDialog).getByRole('button', { name: 'Faire la demande' }),
    ).toBeEnabled(),
  )
})

test.each([false, true])(
  'an uncertain virement submission reconciles before retry (committed: %s)',
  async (committed) => {
    const user = userEvent.setup()
    const execution = detail({ started: true, completed: true })
    execution.virement_context = {
      disbursement_request_id: '33333333-3333-4333-8333-333333333333',
      amount: '100000',
      current_request_id: null,
      current_state: null,
      can_submit: true,
      unavailable_reason: null,
    }
    let recoveredRequest = null
    let posts = 0
    let executionCalls = 0
    let finishReconciliation
    const list = new Response(
      JSON.stringify({
        object: 'list',
        count: 0,
        data: [],
        next: null,
        previous: null,
      }),
    )
    const fetch = vi.fn((url, options = {}) => {
      const path = String(url)
      if (
        [
          '/api/v1/activities/activity-1/reversement-requests/',
          '/api/v1/activities/activity-1/zero-spending-declarations/',
        ].includes(path) ||
        path.startsWith('/api/v1/notifications/')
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
      if (
        path === '/api/v1/activities/activity-1/virement-requests/' &&
        options.method === 'POST'
      ) {
        posts += 1
        if (committed) {
          recoveredRequest = {
            id: '44444444-4444-4444-8444-444444444444',
            activity_id: execution.id,
            disbursement_request_id:
              execution.virement_context.disbursement_request_id,
            approved_revision_id: execution.approved_revision_id,
            amount: '100000',
            observation: 'Paiement de la session',
            state: 'submitted',
            submitted_at: '2026-10-29T09:00:00Z',
            activity_version: 8,
            decisions: [],
            cancellation: null,
            allowed_actions: ['read', 'cancel'],
          }
          execution.version = 8
          execution.virement_context = {
            ...execution.virement_context,
            current_request_id: recoveredRequest.id,
            current_state: 'submitted',
            can_submit: false,
            unavailable_reason: 'virement_exists',
          }
        }
        return Promise.reject(new TypeError('Synthetic uncertain response'))
      }
      if (recoveredRequest && path.endsWith('/virement-requests/'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: [recoveredRequest],
              next: null,
              previous: null,
            }),
          ),
        )
      if (
        recoveredRequest &&
        path.endsWith(`/virement-requests/${recoveredRequest.id}/`)
      )
        return Promise.resolve(new Response(JSON.stringify(recoveredRequest)))
      if (path.endsWith('/activities/activity-1/execution/')) {
        executionCalls += 1
        if (executionCalls !== 2)
          return Promise.resolve(new Response(JSON.stringify(execution)))
        return new Promise((resolve) => {
          finishReconciliation = () =>
            resolve(new Response(JSON.stringify(execution)))
        })
      }
      if (
        path.endsWith('/execution/history/') ||
        path.endsWith('/disbursement-requests/') ||
        path.endsWith('/virement-requests/')
      )
        return Promise.resolve(list.clone())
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
    await openFinancialDrawer(user)
    const submit = await screen.findByRole('button', {
      name: 'Faire la demande',
    })
    await user.type(
      screen.getByLabelText('Observation'),
      'Paiement de la session',
    )
    await user.click(submit)
    await waitFor(() => expect(finishReconciliation).toBeDefined())
    expect(submit).toBeDisabled()
    finishReconciliation()
    if (!committed) {
      await waitFor(() => expect(submit).toBeEnabled())
    } else {
      await waitFor(() =>
        expect(
          screen.queryByRole('button', { name: 'Faire la demande' }),
        ).not.toBeInTheDocument(),
      )
      // Leave the uncertain form through its visible control, then inspect the
      // recovered request in the naturally refreshed list (no reload/cache injection).
      const openDialog = screen.queryByRole('dialog')
      if (openDialog)
        await user.click(
          within(openDialog).getByRole('button', {
            name: 'Annuler',
            exact: true,
          }),
        )
      const requestsRegion = await screen.findByRole('region', {
        name: 'Demandes financières',
      })
      expect(
        await within(requestsRegion).findByText('À prévalider', {
          exact: true,
        }),
      ).toBeVisible()
      await user.click(
        within(requestsRegion).getByRole('button', { name: 'Consulter' }),
      )
      const recovered = await screen.findByRole('dialog', {
        name: 'Demande de virement',
      })
      expect(
        within(recovered).getByText('Paiement de la session'),
      ).toBeVisible()
      expect(
        within(recovered).queryByRole('button', { name: 'Faire la demande' }),
      ).not.toBeInTheDocument()
    }
    expect(posts).toBe(1)
  },
)

test('a funding review can cancel and keeps a rejected return reason for retry', async () => {
  const user = userEvent.setup()
  const current = {
    ...detail(),
    execution_paused: true,
    pause_reason: 'funding_required',
    mutation_unavailable_reason: 'funding_required',
  }
  const request = {
    id: 'funding-return',
    amount: '20000',
    snapshot: {
      old_allocation: '100000',
      new_allocation: '120000',
    },
    submitted_at: '2026-11-04T09:00:00Z',
    state: 'submitted',
    decisions: [],
    cancellation: null,
    allowed_actions: ['read', 'prevalidate', 'return'],
  }
  const funding = {
    object: 'list',
    count: 1,
    data: [request],
    next: null,
    previous: null,
    pending: [],
    allowed_actions: [],
    activity_version: current.version,
    approved_revision_id: current.approved_revision_id,
  }
  const writes = []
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
              id: 'supervisor',
              email: 'supervisor@example.test',
              role: 'AGENT_VERIFICATEUR',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      if (
        path.endsWith(`/funding-requests/${request.id}/decisions/`) &&
        options.method === 'POST'
      ) {
        writes.push(JSON.parse(options.body))
        if (writes.length === 1)
          return new Response(
            JSON.stringify({
              detail: {
                code: 'funding_return_invalid',
                message: 'Précisez le motif du retour.',
              },
            }),
            { status: 422 },
          )
        return new Response(JSON.stringify({ ...request, state: 'returned' }), {
          status: 201,
        })
      }
      if (path.endsWith('/funding-requests/'))
        return new Response(JSON.stringify(funding))
      if (path.endsWith('/activities/activity-1/execution/'))
        return new Response(JSON.stringify(current))
      return new Response(
        JSON.stringify({
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        }),
      )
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

  let dialog = await openFinancialDrawer(user, 'Examiner')
  await user.click(within(dialog).getByRole('button', { name: 'Annuler' }))
  expect(screen.queryByRole('dialog')).toBeNull()

  dialog = await openFinancialDrawer(user, 'Examiner')
  const reason = within(dialog).getByLabelText('Motif')
  await user.type(reason, 'La hausse doit être justifiée.')
  await user.click(
    within(dialog).getByRole('button', { name: 'Retourner le complément' }),
  )

  expect(await within(dialog).findByRole('alert')).toHaveTextContent(
    'Vérifiez les informations saisies.',
  )
  expect(
    within(dialog).getByText(
      'Vérification refusée. Vérifiez les informations saisies.',
    ),
  ).toBeVisible()
  expect(reason).toHaveValue('La hausse doit être justifiée.')
  expect(writes[0]).toEqual({
    expected_version: 5,
    decision: 'return',
    reason: 'La hausse doit être justifiée.',
  })

  await user.click(
    within(dialog).getByRole('button', { name: 'Retourner le complément' }),
  )
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(writes).toHaveLength(2)
})

test('a genuine overrun without an approved budget increase exposes the revision route', async () => {
  const current = {
    ...detail({ started: true, completed: true }),
    spending_total: '110000',
    execution_paused: true,
    pause_reason: 'funding_required',
    mutation_unavailable_reason: 'funding_required',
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
      if (path.endsWith('/funding-requests/'))
        return new Response(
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
        )
      if (path.endsWith('/activities/activity-1/execution/'))
        return new Response(JSON.stringify(current))
      return new Response(
        JSON.stringify({
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        }),
      )
    }),
  )
  render(
    <App
      router={makeExecutionRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/activity-1#realization'],
        }),
      )}
    />,
  )

  expect(
    await screen.findByText(
      'Le total des dépenses dépasse le budget approuvé. Corrigez une erreur de saisie ou révisez le budget de l’activité.',
    ),
  ).toBeVisible()
  expect(
    screen.getByRole('link', { name: 'Réviser le budget' }),
  ).toHaveAttribute('href', '/execution/activities/activity-1')
})

test.each(['disbursement', 'virement', 'zero-spending'])(
  'returned history stays readable and permits eligible submission: %s',
  async (flow) => {
    const kind = flow === 'zero-spending' ? 'disbursement' : flow
    const requestRoot =
      kind === 'disbursement' ? '/disbursement-requests/' : `/${kind}-requests/`
    const user = userEvent.setup()
    const current = detail({ started: true, completed: true })
    if (flow === 'zero-spending') current.spending_total = '0'
    const source = 'source-1'
    const returned = {
      id: 'returned-1',
      state: 'returned',
      amount: '100000',
      activity_version: current.version,
      allowed_actions: ['read'],
      cancellation: null,
      decisions: [
        {
          id: 'decision-1',
          stage: 'supervisor',
          outcome: 'returned',
          actor_name: 'Yoann Superviseur',
          actor_role: 'AGENT_VERIFICATEUR',
          decided_at: '2026-11-22T18:16:00+01:00',
          reason: 'Vérifier le dossier.\n\nPréciser le montant demandé.',
        },
      ],
    }
    const requests = [returned]
    if (kind === 'virement')
      current.virement_context = {
        disbursement_request_id: source,
        amount: '100000',
        current_request_id: null,
        current_state: null,
        can_submit: true,
        unavailable_reason: null,
      }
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
          ).split('?')[0]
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
        else if (path.endsWith('/execution/')) body = current
        else if (path.endsWith(requestRoot) && options.method === 'POST') {
          writes.push({ path, body: JSON.parse(options.body) })
          const fresh = {
            ...returned,
            id: 'fresh-1',
            state: 'submitted',
            decisions: [],
            allowed_actions: ['read', 'cancel'],
          }
          requests.unshift(fresh)
          if (kind === 'virement')
            current.virement_context = {
              ...current.virement_context,
              current_request_id: fresh.id,
              can_submit: false,
            }
          body = fresh
        } else if (path.endsWith(requestRoot))
          body = { ...body, count: requests.length, data: requests }
        else if (path.endsWith(`${requestRoot}returned-1/`)) body = returned
        else if (path.endsWith(`${requestRoot}fresh-1/`)) body = requests[0]
        return new Response(JSON.stringify(body))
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
    if (flow === 'zero-spending') {
      await openFinancialDrawer(user, 'Reprendre')
      expect(
        await screen.findByRole('status', {
          name: 'Demande retournée pour correction',
        }),
      ).toHaveTextContent(
        'Retour demandé par Yoann Superviseur (Superviseur) le 22 novembre 2026 à 18:16.',
      )
      await user.click(screen.getByRole('button', { name: 'Fermer' }))
      await openFinancialDrawer(user)
    } else {
      await openFinancialDrawer(user, 'Reprendre')
      expect(
        await screen.findByRole('status', {
          name: 'Demande retournée pour correction',
        }),
      ).toHaveTextContent('Préciser le montant demandé.')
      expect(screen.getAllByText(/Vérifier le dossier/)).toHaveLength(1)
    }
    expect(
      screen.queryByRole('button', { name: 'Annuler la demande' }),
    ).not.toBeInTheDocument()
    if (flow === 'zero-spending') {
      expect(
        screen.getByRole('heading', { name: 'Déclaration de dépense nulle' }),
      ).toBeVisible()
      expect(
        screen.queryByRole('button', { name: /Soumettre 0/ }),
      ).not.toBeInTheDocument()
      expect(
        screen.queryByRole('heading', { name: 'Autorisation de virement' }),
      ).not.toBeInTheDocument()
      expect(writes).toHaveLength(0)
      return
    }
    await user.click(
      screen.getByRole('button', {
        name: 'Faire la demande',
      }),
    )
    await waitFor(() => expect(writes).toHaveLength(1))
    expect(writes[0].body).toEqual(
      kind === 'virement'
        ? {
            expected_version: current.version,
            expected_disbursement_request_id: source,
            amount: '100000',
            observation: '',
          }
        : {
            expected_version: current.version,
            expected_approved_revision_id: current.approved_revision_id,
            amount: '100000',
            observation: '',
          },
    )
    expect(requests[1]).toBe(returned)
    expect(returned.state).toBe('returned')
    await openFinancialDrawer(user, 'Reprendre')
    expect(
      screen.queryByRole('status', {
        name: 'Demande retournée pour correction',
      }),
    ).not.toBeInTheDocument()
    expect(screen.getByText(/Vérifier le dossier/)).toBeVisible()
  },
)

test.each([
  ['AGENT_VERIFICATEUR', 'submitted', ['read'], 'Consulter', null],
  [
    'VALIDATEUR_DEFINITIF',
    'prevalidated',
    ['read', 'approve', 'return'],
    'Examiner',
    'Autoriser',
  ],
])(
  '%s opens the current disbursement locally and sees the projected decision',
  async (role, state, allowedActions, rowAction, decisionAction) => {
    const user = userEvent.setup()
    const request = {
      id: '33333333-3333-4333-8333-333333333333',
      activity_id: 'activity-1',
      amount: '100000',
      state,
      submitted_at: '2026-10-29T09:00:00Z',
      activity_version: 7,
      decisions:
        state === 'prevalidated'
          ? [
              {
                id: 'decision-1',
                stage: 'supervisor',
                outcome: 'prevalidated',
                actor_name: 'Superviseur',
                decided_at: '2026-10-30T09:00:00Z',
                reason: 'Dossier vérifié.',
              },
            ]
          : [],
      cancellation: null,
      allowed_actions: allowedActions,
    }
    const empty = {
      object: 'list',
      count: 0,
      data: [],
      next: null,
      previous: null,
    }
    const fetch = vi.fn(async (url) => {
      const path = String(url)
      if (path.includes('/auth/session'))
        return new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'csrf',
            user: {
              id: role === 'AGENT_VERIFICATEUR' ? 'supervisor' : 'validator',
              email: 'reviewer@example.test',
              role,
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      if (path.endsWith('/activities/activity-1/execution/'))
        return new Response(
          JSON.stringify(detail({ started: true, completed: true })),
        )
      if (path.endsWith('/disbursement-requests/'))
        return new Response(
          JSON.stringify({ ...empty, count: 1, data: [request] }),
        )
      if (path.includes('/funding-requests'))
        return new Response(
          JSON.stringify({
            ...empty,
            pending: [],
            allowed_actions: [],
            activity_version: 7,
            approved_revision_id: null,
          }),
        )
      return new Response(JSON.stringify(empty))
    })
    vi.stubGlobal('fetch', fetch)
    const history = createMemoryHistory({
      initialEntries: ['/execution/activities/activity-1'],
    })
    render(<App router={makeExecutionRouter(history)} />)

    const requests = await screen.findByRole('region', {
      name: 'Demandes financières',
    })
    await user.click(
      await within(requests).findByRole('button', { name: rowAction }),
    )

    const dialog = await screen.findByRole('dialog', {
      name: 'Demande de décaissement',
    })
    expect(dialog).toBeVisible()
    expect(history.location.pathname).toBe('/execution/activities/activity-1')
    expect(history.location.search).toBe('')
    expect(fetch).not.toHaveBeenCalledWith(
      `/api/v1/activities/activity-1/disbursement-requests/${request.id}/`,
      expect.anything(),
    )
    if (decisionAction)
      expect(
        within(dialog).getByRole('button', { name: decisionAction }),
      ).toBeVisible()
  },
)

test.each([
  ['décaissement', '/disbursement-requests/', 'Faire la demande'],
  ['virement', '/virement-requests/', 'Faire la demande'],
])(
  'offline invalidation aborts and clears a pending %s mutation',
  async (_label, mutationPath, buttonName) => {
    const user = userEvent.setup()
    let mutationSignal
    const execution = detail({ started: true, completed: true })
    if (mutationPath === '/virement-requests/')
      execution.virement_context = {
        disbursement_request_id: '33333333-3333-4333-8333-333333333333',
        amount: '100000',
        current_request_id: null,
        current_state: null,
        can_submit: true,
        unavailable_reason: null,
        confirmation_revision: null,
      }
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
      if (path.endsWith(mutationPath) && options.method === 'POST') {
        mutationSignal = options.signal
        return new Promise((_resolve, reject) =>
          options.signal.addEventListener('abort', () =>
            reject(new DOMException('Aborted', 'AbortError')),
          ),
        )
      }
      if (path.endsWith('/disbursement-requests/'))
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
      if (path.endsWith('/activities/activity-1/execution/'))
        return Promise.resolve(new Response(JSON.stringify(execution)))
      return Promise.resolve(new Response('{}', { status: 404 }))
    })
    vi.stubGlobal('fetch', fetch)
    const router = makeExecutionRouter(
      createMemoryHistory({
        initialEntries: ['/execution/activities/activity-1'],
      }),
    )
    render(<App router={router} />)
    await openFinancialDrawer(user)
    await user.click(await screen.findByRole('button', { name: buttonName }))
    await waitFor(() => expect(mutationSignal).toBeDefined())
    window.dispatchEvent(new Event('offline'))
    expect(
      await screen.findByRole('heading', { name: 'Connexion indisponible' }),
    ).toBeVisible()
    await waitFor(() => expect(mutationSignal.aborted).toBe(true))
    expect(
      router.options.context.queryClient.getMutationCache().getAll(),
    ).toEqual([])
    window.dispatchEvent(new Event('online'))
  },
)

test.each([
  ['AGENT_SAISIE', 'submit', 'Demander le financement complémentaire'],
  ['AGENT_VERIFICATEUR', 'prevalidate', 'Prévalider le complément'],
  ['VALIDATEUR_DEFINITIF', 'approve', 'Approuver le complément'],
])(
  'funding %s uses the exact basis and reconciles execution',
  async (role, action, label) => {
    const user = userEvent.setup()
    let current = {
      ...detail(),
      approved_allocation: '120000',
      execution_paused: true,
      pause_reason: 'funding_required',
      mutation_unavailable_reason: 'funding_required',
      tasks: detail().tasks.map((row) => ({
        ...row,
        approved_allocation: '120000',
        allowed_actions: [],
      })),
    }
    const basis = {
      base_revision_id: 'old',
      approved_revision_id: current.approved_revision_id,
      old_allocation: '100000',
      new_allocation: '120000',
      amount: '20000',
    }
    const row = {
      id: 'funding-1',
      activity_id: current.id,
      amount: '20000',
      snapshot: basis,
      submitted_at: '2026-11-04T09:00:00Z',
      state: action === 'approve' ? 'prevalidated' : 'submitted',
      decisions: [],
      cancellation: null,
      allowed_actions: ['read', action],
    }
    let funding = {
      object: 'list',
      count: action === 'submit' ? 0 : 1,
      data: action === 'submit' ? [] : [row],
      next: null,
      previous: null,
      pending: [basis],
      allowed_actions: action === 'submit' ? ['submit'] : [],
      activity_version: current.version,
      approved_revision_id: current.approved_revision_id,
    }
    const writes = []
    const mutationPath =
      action === 'submit'
        ? '/api/v1/activities/activity-1/funding-requests/'
        : '/api/v1/activities/activity-1/funding-requests/funding-1/decisions/'
    const unexpected = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url, options = {}) => {
        const path = String(url)
        if (path.includes('/auth/session'))
          return new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'csrf',
              user: { id: 'actor', email: 'actor@example.test', role },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          )
        if (options.method === 'POST' && path === mutationPath) {
          writes.push({ path, body: JSON.parse(options.body) })
          current = {
            ...current,
            version: 6,
            execution_paused: action !== 'approve',
            pause_reason: action === 'approve' ? null : 'funding_required',
            mutation_unavailable_reason:
              action === 'approve' ? null : 'funding_required',
          }
          funding = {
            ...funding,
            activity_version: 6,
            pending: action === 'approve' ? [] : [basis],
            allowed_actions: [],
            data: [
              {
                ...row,
                state:
                  action === 'submit'
                    ? 'submitted'
                    : action === 'approve'
                      ? 'approved'
                      : 'prevalidated',
                allowed_actions: ['read'],
              },
            ],
            count: 1,
          }
          return new Response(
            JSON.stringify({ ...funding.data[0], activity_version: 6 }),
            {
              status: 201,
            },
          )
        }
        if (!options.method || options.method === 'GET') {
          if (path === '/api/v1/activities/activity-1/funding-requests/')
            return new Response(JSON.stringify(funding))
          if (
            path === '/api/v1/activities/activity-1/funding-requests/funding-1/'
          )
            return new Response(JSON.stringify(funding.data[0]))
          if (path === '/api/v1/activities/activity-1/execution/')
            return new Response(JSON.stringify(current))
          if (
            [
              '/api/v1/notifications/',
              ...[
                'execution/history',
                'disbursement-requests',
                'virement-requests',
                'reversement-requests',
                'zero-spending-declarations',
              ].map((name) => `/api/v1/activities/activity-1/${name}/`),
            ].includes(path.split('?')[0])
          )
            return new Response(
              JSON.stringify({
                object: 'list',
                count: 0,
                data: [],
                next: null,
                previous: null,
              }),
            )
        }
        unexpected.push(`${options.method || 'GET'} ${path}`)
        return new Response('{}', { status: 404 })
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
    await openFinancialDrawer(
      user,
      action === 'submit' ? 'Nouvelle demande' : 'Examiner',
    )
    const pauseGuidance =
      'Corrigez une erreur de saisie ou faites valider une modification du budget avant de poursuivre.'
    expect(screen.getByText(pauseGuidance, { exact: true })).toBeVisible()
    await user.click(await screen.findByRole('button', { name: label }))
    await waitFor(() => expect(writes).toHaveLength(1))
    expect(writes[0].body.expected_version).toBe(5)
    expect(writes[0].body).not.toHaveProperty('amount')
    if (action === 'submit')
      expect(writes[0].body.expected_approved_revision_id).toBe(
        current.approved_revision_id,
      )
    else expect(writes[0].body.decision).toBe(action)
    await waitFor(() =>
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
    )
    const requests = screen.getByRole('region', {
      name: 'Demandes financières',
    })
    const stateLabel =
      action === 'submit'
        ? 'À prévalider'
        : action === 'prevalidate'
          ? 'À valider'
          : 'Approuvée'
    expect(
      await within(requests).findByText(stateLabel, { exact: true }),
    ).toBeVisible()
    await user.click(
      within(requests).getByRole('button', { name: 'Consulter' }),
    )
    const saved = await screen.findByRole('dialog', {
      name: 'Financement complémentaire',
    })
    expect(within(saved).getByRole('heading', { level: 3 })).toHaveTextContent(
      '20 000 F CFA',
    )
    expect(
      within(saved).queryByRole('button', { name: label }),
    ).not.toBeInTheDocument()
    if (action === 'approve')
      expect(within(saved).queryByText(pauseGuidance)).not.toBeInTheDocument()
    else expect(within(saved).getByText(pauseGuidance)).toBeVisible()
    expect(writes[0].path).toBe(mutationPath)
    expect(unexpected).toEqual([])
    await act(async () => window.dispatchEvent(new Event('offline')))
    expect(
      screen.queryByRole('button', { name: label }),
    ).not.toBeInTheDocument()
    expect(writes).toHaveLength(1)
    await act(async () => window.dispatchEvent(new Event('online')))
  },
)

test('a reasoned execution correction refreshes funding without a redundant pause banner', async () => {
  const user = userEvent.setup()
  let current = {
    ...detail({ started: true, completed: true }),
    execution_paused: true,
    pause_reason: 'funding_required',
    mutation_unavailable_reason: 'funding_required',
  }
  let fundingReads = 0
  const writes = []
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
              email: 'user@example.test',
              role: 'AGENT_SAISIE',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      if (options.method === 'PATCH') {
        writes.push(JSON.parse(options.body))
        current = {
          ...current,
          version: 8,
          tasks: current.tasks.map((row) => ({
            ...row,
            actual_spent: '90000',
          })),
        }
        return new Response(JSON.stringify(current))
      }
      if (path.endsWith('/funding-requests/')) {
        fundingReads++
        return new Response(
          JSON.stringify({
            object: 'list',
            count: 0,
            data: [],
            next: null,
            previous: null,
            pending: [
              {
                old_allocation: '100000',
                new_allocation: '120000',
                amount: '20000',
              },
            ],
            allowed_actions: ['submit'],
            activity_version: current.version,
            approved_revision_id: current.approved_revision_id,
          }),
        )
      }
      if (path.endsWith('/execution/'))
        return new Response(JSON.stringify(current))
      return new Response(
        JSON.stringify({
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        }),
      )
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
  await user.click(
    await screen.findByRole('button', {
      name: 'Modifier la réalisation Préparer la session',
    }),
  )
  const amount = await screen.findByLabelText('Dépense enregistrée (F CFA)')
  await user.clear(amount)
  await user.type(amount, '90000')
  await user.type(
    screen.getByLabelText('Motif de la correction *'),
    'Montant rectifié après vérification.',
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer', exact: true }),
  )
  await waitFor(() => expect(writes).toHaveLength(1))
  await waitFor(() => expect(fundingReads).toBeGreaterThan(1))
  await openFinancialDrawer(user)
  await waitFor(() =>
    expect(
      screen.getByRole('button', {
        name: 'Demander le financement complémentaire',
      }),
    ).toBeEnabled(),
  )
  expect(screen.queryByText(/La réalisation est suspendue/)).toBeNull()
})

test.each([503, 403, 404])(
  'a funding refresh failure %s preserves the operation draft and discards only denied data',
  async (status) => {
    const user = userEvent.setup()
    let failFunding = false
    const funding = {
      object: 'list',
      count: 1,
      data: [
        {
          id: 'funding-background',
          amount: '77777',
          snapshot: {
            old_allocation: '100000',
            new_allocation: '177777',
          },
          submitted_at: '2026-11-04T09:00:00Z',
          state: 'submitted',
          decisions: [],
          cancellation: null,
          allowed_actions: ['read'],
        },
      ],
      next: null,
      previous: null,
      pending: [],
      allowed_actions: [],
      activity_version: 7,
      approved_revision_id: '11111111-1111-4111-8111-111111111111',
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
                email: 'user@example.test',
                role: 'AGENT_SAISIE',
              },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          )
        if (path.endsWith('/execution/'))
          return new Response(
            JSON.stringify(detail({ started: true, completed: true })),
          )
        if (path.endsWith('/funding-requests/'))
          return failFunding
            ? new Response('{}', { status })
            : new Response(JSON.stringify(funding))
        return new Response(
          JSON.stringify({
            object: 'list',
            count: 0,
            data: [],
            next: null,
            previous: null,
          }),
        )
      }),
    )
    const router = makeExecutionRouter(
      createMemoryHistory({
        initialEntries: ['/execution/activities/activity-1'],
      }),
    )
    render(<App router={router} />)
    await user.click(
      await screen.findByRole(
        'button',
        { name: 'Modifier la réalisation Préparer la session' },
        { timeout: 3000 },
      ),
    )
    await user.clear(screen.getByLabelText('Dépense enregistrée (F CFA)'))
    await user.type(
      screen.getByLabelText('Dépense enregistrée (F CFA)'),
      '110000',
    )
    await user.type(
      await screen.findByLabelText('Observation'),
      ' Brouillon local.',
    )
    expect(
      (await screen.findAllByText(/77.*777 F CFA/)).length,
    ).toBeGreaterThan(0)

    failFunding = true
    await act(async () =>
      router.options.context.queryClient.invalidateQueries({
        queryKey: ['execution', 'agent', 'funding'],
      }),
    )

    await waitFor(() =>
      expect(
        router.options.context.queryClient.getQueryCache().find({
          queryKey: ['execution', 'agent', 'funding'],
          exact: false,
        })?.state.status,
      ).toBe('error'),
    )
    expect(screen.getByLabelText('Observation')).toHaveValue(
      'Session terminée. Brouillon local.',
    )
    const cached = router.options.context.queryClient.getQueryCache().find({
      queryKey: ['execution', 'agent', 'funding'],
      exact: false,
    })?.state.data
    if (status === 503) expect(cached).toEqual(funding)
    else expect(cached).toBeNull()
  },
)

test.each([
  ['submitted', 'À prévalider'],
  ['returned', 'À corriger'],
])(
  'an older approved funding request does not mark a newer %s request as complete',
  async (currentState, expectedStatus) => {
    const current = detail({ started: true, completed: true })
    const funding = {
      object: 'list',
      count: 2,
      data: [
        {
          id: 'funding-new',
          amount: '25000',
          state: currentState,
          snapshot: { old_allocation: '100000', new_allocation: '125000' },
          submitted_at: '2026-11-02T09:00:00Z',
          decisions: [],
          cancellation: null,
          allowed_actions: ['read'],
        },
        {
          id: 'funding-old',
          amount: '10000',
          state: 'approved',
          snapshot: { old_allocation: '90000', new_allocation: '100000' },
          submitted_at: '2026-10-20T09:00:00Z',
          decisions: [],
          cancellation: null,
          allowed_actions: ['read'],
        },
      ],
      next: null,
      previous: null,
      pending: [],
      allowed_actions: [],
      activity_version: current.version,
      approved_revision_id: current.approved_revision_id,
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
                id: 'supervisor',
                email: 'supervisor@example.test',
                role: 'AGENT_VERIFICATEUR',
              },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          )
        if (path.endsWith('/funding-requests/'))
          return new Response(JSON.stringify(funding))
        if (path.endsWith('/activities/activity-1/execution/'))
          return new Response(JSON.stringify(current))
        return new Response(
          JSON.stringify({
            object: 'list',
            count: 0,
            data: [],
            next: null,
            previous: null,
          }),
        )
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

    const requests = await screen.findByRole('region', {
      name: 'Demandes financières',
    })
    expect(within(requests).getByText(expectedStatus)).toBeVisible()
    expect(
      within(requests).getAllByText('Financement complémentaire', {
        exact: true,
      }),
    ).toHaveLength(2)
  },
)
test.each([
  ['AGENT_VERIFICATEUR', 'submitted', 'prevalidate', 'Prévalider', null],
  ['VALIDATEUR_DEFINITIF', 'prevalidated', 'approve', 'Valider', null],
  [
    'AGENT_VERIFICATEUR',
    'submitted',
    'return',
    'Retourner',
    'Précisez le motif.',
  ],
])(
  '%s performs the projected zero-spending review action',
  async (role, initialState, decision, buttonLabel, returnReason) => {
    const user = userEvent.setup()
    const current = {
      ...detail({ started: true, completed: true }),
      spending_total: '0',
      mutation_unavailable_reason: 'zero_spending_frozen',
      closure_blockers: ['zero_spending_not_approved'],
    }
    let declaration = {
      id: 'zero-1',
      activity_id: current.id,
      approved_revision_id: current.approved_revision_id,
      snapshot: { total: '0', operations: [] },
      reason: 'Les moyens propres ont suffi.',
      state: initialState,
      submitter_id: 'agent',
      submitted_at: '2026-11-03T10:00:00Z',
      decisions:
        initialState === 'prevalidated'
          ? [
              {
                id: 'decision-1',
                stage: 'supervisor',
                outcome: 'prevalidated',
                actor_id: 'supervisor',
                actor_role: 'AGENT_VERIFICATEUR',
                decided_at: '2026-11-03T11:00:00Z',
                reason: null,
                prevalidation_decision_id: null,
              },
            ]
          : [],
      allowed_actions: [decision, 'return'],
      activity_version: 7,
    }
    const emptyList = {
      object: 'list',
      count: 0,
      data: [],
      next: null,
      previous: null,
    }
    const fetch = vi.fn((url) => {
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
      if (path.includes('/auth/session'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              state: 'verified',
              csrf: 'csrf',
              user: { id: 'reviewer', email: 'reviewer@example.test', role },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          ),
        )
      if (path.endsWith('/zero-spending-declarations/zero-1/decisions/')) {
        declaration = {
          ...declaration,
          state: decision === 'approve' ? 'approved' : 'prevalidated',
          allowed_actions: ['read'],
          activity_version: 8,
        }
        if (decision === 'approve') {
          current.closure_blockers = []
          current.allowed_actions = ['read', 'close']
        }
        return Promise.resolve(new Response(JSON.stringify(declaration)))
      }
      if (path.endsWith('/zero-spending-declarations/'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: 1,
              data: [declaration],
              next: null,
              previous: null,
            }),
          ),
        )
      if (path.endsWith('/activities/activity-1/execution/'))
        return Promise.resolve(new Response(JSON.stringify(current)))
      if (
        path.endsWith('/execution/history/') ||
        path.endsWith('/disbursement-requests/') ||
        path.endsWith('/virement-requests/')
      )
        return Promise.resolve(new Response(JSON.stringify(emptyList)))
      return Promise.resolve(new Response('{}', { status: 404 }))
    })
    vi.stubGlobal('fetch', fetch)
    const router = makeExecutionRouter(
      createMemoryHistory({
        initialEntries: ['/execution/activities/activity-1'],
      }),
    )
    render(<App router={router} />)
    await openFinancialDrawer(user, 'Examiner')
    if (decision === 'prevalidate') {
      expect(await screen.findByLabelText('Motif du retour *')).toBeVisible()
    }
    if (decision === 'return') {
      await user.type(
        await screen.findByLabelText('Motif du retour *'),
        returnReason,
      )
      declaration = { ...declaration, activity_version: 9 }
      const zeroQuery = router.options.context.queryClient
        .getQueryCache()
        .getAll()
        .find((query) => query.queryKey[2] === 'zero-spending')
      await act(async () =>
        router.options.context.queryClient.setQueryData(zeroQuery.queryKey, {
          object: 'list',
          count: 1,
          data: [declaration],
          next: null,
          previous: null,
        }),
      )
    }
    await user.click(await screen.findByRole('button', { name: buttonLabel }))
    await waitFor(() =>
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument(),
    )
    if (decision === 'approve') {
      await waitFor(() =>
        expect(
          within(
            screen.getByRole('region', { name: 'Demandes financières' }),
          ).getByText('Approuvée'),
        ).toBeVisible(),
      )
    }
    expect(fetch).toHaveBeenCalledWith(
      '/api/v1/activities/activity-1/zero-spending-declarations/zero-1/decisions/',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          expected_version: 7,
          decision,
          ...(returnReason ? { reason: returnReason } : {}),
        }),
      }),
    )
    if (decision === 'approve') {
      expect(
        await screen.findByRole('button', { name: 'Clôturer l’activité' }),
      ).toBeVisible()
    }
  },
)

test.each([
  ['AGENT_VERIFICATEUR', 'submitted', 'prevalidate'],
  ['VALIDATEUR_DEFINITIF', 'prevalidated', 'approve'],
])(
  '%s opens a pending request from Finance without a closure action',
  async (role, state, action) => {
    const user = userEvent.setup()
    const current = {
      ...detail({ started: true, completed: true }),
      spending_total: '0',
      closure_blockers: ['zero_spending_not_approved'],
    }
    const emptyList = {
      object: 'list',
      count: 0,
      data: [],
      next: null,
      previous: null,
    }
    const declaration = {
      id: 'zero-pending',
      activity_id: current.id,
      approved_revision_id: current.approved_revision_id,
      snapshot: { total: '0', operations: [] },
      reason: 'Les moyens propres ont suffi.',
      state,
      submitter_id: 'agent',
      submitted_at: '2026-11-03T10:00:00Z',
      decisions: [],
      allowed_actions: [action, 'return'],
      activity_version: current.version,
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
              user: { id: 'reviewer', email: 'reviewer@example.test', role },
              expires_at: new Date(Date.now() + 60000).toISOString(),
            }),
          )
        if (path.includes('/funding-requests'))
          return new Response(
            JSON.stringify({
              ...emptyList,
              pending: [],
              allowed_actions: [],
              activity_version: current.version,
              approved_revision_id: current.approved_revision_id,
            }),
          )
        if (path.endsWith('/zero-spending-declarations/'))
          return new Response(
            JSON.stringify({ ...emptyList, count: 1, data: [declaration] }),
          )
        if (path.endsWith('/activities/activity-1/execution/'))
          return new Response(JSON.stringify(current))
        return new Response(JSON.stringify(emptyList))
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

    const closureRow = (
      await screen.findByText('Clôture de l’activité', {
        exact: true,
        selector: 'strong',
      })
    ).closest('section')
    expect(closureRow).toHaveTextContent(
      'La déclaration sans dépense doit être validée.',
    )
    expect(within(closureRow).queryByRole('button')).toBeNull()
    await user.click(
      within(
        screen.getByRole('region', { name: 'Demandes financières' }),
      ).getByRole('button', {
        name: 'Examiner',
      }),
    )
    const requestDialog = screen.getByRole('dialog', {
      name: 'Déclaration sans dépense',
    })
    expect(
      within(requestDialog).getByText('Motif : Les moyens propres ont suffi.'),
    ).toBeVisible()
  },
)

test.each([31457280, 31457281])(
  'financial attachment boundary: %s bytes',
  async (size) => {
    const { FinancialRequestCreateForm } =
      await import('./FinancialRequestDetails')
    const submit = vi.fn().mockResolvedValue(true)
    const file = new File(['image'], 'preuve.png', { type: 'image/png' })
    Object.defineProperty(file, 'size', { value: size })
    render(
      <FinancialRequestCreateForm
        maximumAmount="1000"
        pending={false}
        onCancel={() => {}}
        onSubmit={submit}
      />,
    )
    await userEvent.upload(screen.getByLabelText('Pièce justificative'), file)
    await userEvent.click(
      screen.getByRole('button', { name: 'Faire la demande' }),
    )
    if (size === 31457280) {
      await waitFor(() =>
        expect(submit).toHaveBeenCalledWith(
          { amount: '1000', observation: '' },
          file,
        ),
      )
    } else {
      expect(
        await screen.findByText('Le fichier ne doit pas dépasser 30 MiB.', {
          selector: 'span',
        }),
      ).toBeVisible()
      expect(submit).not.toHaveBeenCalled()
      expect(screen.getByLabelText('Pièce justificative')).toHaveAttribute(
        'aria-invalid',
        'true',
      )
    }
  },
)

test('denying document upload keeps a financial request available without a file', async () => {
  const { FinancialRequestCreateForm } =
    await import('./FinancialRequestDetails')
  const submit = vi.fn().mockResolvedValue(true)
  render(
    <FinancialRequestCreateForm
      canUpload={false}
      maximumAmount="1000"
      pending={false}
      onCancel={() => {}}
      onSubmit={submit}
    />,
  )
  expect(screen.queryByLabelText('Pièce justificative')).toBeNull()
  await userEvent.click(
    screen.getByRole('button', { name: 'Faire la demande' }),
  )
  await waitFor(() =>
    expect(submit).toHaveBeenCalledWith(
      { amount: '1000', observation: '' },
      null,
    ),
  )
})
