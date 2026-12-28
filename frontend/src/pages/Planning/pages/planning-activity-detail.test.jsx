import {
  selectOption,
  act,
  render,
  screen,
  waitFor,
  within,
  userEvent,
  ApiUrls,
  createMemoryHistory,
  expect,
  test,
  vi,
  App,
  makeRouter,
  ActivityForm,
  physicalExecutionLabel,
  addThreeMonths,
  formatDate,
  formatExactPercentage,
  formatPercentage,
  localDateInput,
  annualPageFetch,
} from './planning.test-support'

test.each([
  ['2027-01-31', '2027-04-30'],
  ['2027-02-28', '2027-05-28'],
  ['2027-08-31', '2027-11-30'],
  ['2026-11-30', '2027-02-28'],
  ['2027-11-30', '2028-02-29'],
])(
  'adds three calendar months to %s without timezone arithmetic',
  (start, end) => {
    expect(addThreeMonths(start)).toBe(end)
  },
)

test('formats annual rates without capping and preserves zero denominators', () => {
  expect(formatPercentage('11', '10')).toBe('110 %')
  expect(formatPercentage('1', '3')).toBe('33,3 %')
  expect(formatPercentage('0', '0')).toBe('Non calculable')
})

test.each([
  [null, '-'],
  [{ realization_status: 'not_started', progress: null }, 'Non démarrée'],
  [{ realization_status: 'in_progress', progress: '0.00' }, 'En cours'],
  [{ realization_status: 'in_progress', progress: '37.50' }, '38 %'],
  [
    {
      realization_status: 'completed_pending_validation',
      progress: '100.00',
    },
    'Terminée',
  ],
  [{ realization_status: 'validated', progress: '100.00' }, 'Terminée'],
])('formats physical execution as one meaningful value', (execution, label) => {
  expect(physicalExecutionLabel(execution)).toBe(label)
})

test('formats stored progress without API trailing zeros', () => {
  expect(formatExactPercentage('20.00')).toBe('20 %')
  expect(formatExactPercentage('20.50')).toBe('20,5 %')
  expect(formatExactPercentage('invalid')).toBe('-')
})

test('an approved Activity shows its due administrative reminder without repeating dates in Programming', async () => {
  const end = new Date()
  end.setDate(end.getDate() + 10)
  const plannedEnd = localDateInput(end)
  const start = new Date(end)
  start.setDate(start.getDate() - 30)
  const plannedStart = localDateInput(start)
  const activity = {
    id: 'reminder-activity',
    pta_id: 'pta-1',
    project_id: 'project-1',
    project_name: 'Projet enfance',
    partner_name: 'UNICEF',
    pta_name: 'PTA 2026',
    placement_year: end.getFullYear(),
    reference: 'ACT-REMINDER',
    name: 'Formation des relais',
    description: 'Former les relais communautaires.',
    planned_start: plannedStart,
    planned_end: plannedEnd,
    allocation: '1000000',
    state: 'approved',
    version: 4,
    current_revision_id: 'revision-1',
    approved_revision_id: 'revision-1',
    approved_allocation: '1000000',
    approved: { planned_start: plannedStart, planned_end: plannedEnd },
    candidate: null,
    amendment: null,
    withdrawal: null,
    transfer: null,
    closure: null,
    execution_paused: false,
    tasks: [],
    correction: null,
    agent_ids: ['agent'],
    agents: [
      {
        id: 'agent',
        email: 'aicha@example.test',
        full_name: 'Aïcha Agent',
      },
    ],
    creator: {
      id: 'supervisor',
      email: 'supervisor@example.test',
      full_name: 'Sali Superviseure',
    },
    allowed_actions: ['read'],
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
              email: 'aicha@example.test',
              role: 'AGENT_SAISIE',
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        )
      if (path.endsWith('/activities/reminder-activity/'))
        return new Response(JSON.stringify(activity))
      if (path.endsWith('/activities/reminder-activity/execution/'))
        return new Response(
          JSON.stringify({
            realization_status: 'not_started',
            progress: null,
            closure: null,
            pause_reason: 'funding_required',
            closure_blockers: ['financial_insufficiency_unresolved'],
          }),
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
    }),
  )
  const router = makeRouter(
    createMemoryHistory({
      initialEntries: ['/planning/activities/reminder-activity'],
    }),
  )
  render(<App router={router} />)
  await waitFor(() =>
    expect(router.state.location.pathname).toBe(
      '/execution/activities/reminder-activity',
    ),
  )
  const reminder = await screen.findByRole('heading', {
    name: 'Relance administrative',
  })
  const reminderCard = reminder.closest('aside')
  expect(within(reminderCard).getByText('Échéance')).toBeVisible()
  expect(within(reminderCard).getByText(formatDate(plannedEnd))).toBeVisible()
  expect(within(reminderCard).getByText('Aïcha Agent')).toBeVisible()
  expect(within(reminderCard).getByText(/Relance prévue le/)).toBeVisible()
  expect(screen.getByText('Financement à régulariser')).toBeVisible()

  const programmingCard = screen
    .getByRole('heading', { name: 'Programmation' })
    .closest('section')
  expect(within(programmingCard).queryByText('Début prévu')).toBeNull()
  expect(within(programmingCard).queryByText('Fin prévue')).toBeNull()

  await userEvent.click(screen.getByRole('link', { name: 'Tableau de bord' }))
  await waitFor(() => expect(router.state.location.pathname).toBe('/dashboard'))
})

test('a returned Activity presents the existing correction in the shared notice', async () => {
  const activity = {
    id: 'returned-activity',
    pta_id: 'pta-1',
    project_id: 'project-1',
    project_name: 'Projet enfance',
    partner_name: 'UNICEF',
    pta_name: 'PTA 2026',
    placement_year: 2026,
    reference: 'ACT-RETURNED',
    name: 'Forums communautaires',
    description: 'Renforcer l’accès à la justice.',
    planned_start: '2026-10-05',
    planned_end: '2027-01-05',
    allocation: '4200000',
    state: 'returned_supervisor',
    version: 3,
    tasks: [],
    correction: {
      actor_role: 'VALIDATEUR_DEFINITIF',
      reason:
        'Préciser les communes couvertes.\n\nDistinguer les frais de mobilisation.',
    },
    latest_decision_actor: {
      id: 'validator',
      full_name: 'Clarisse AKPON',
    },
    agent_ids: ['agent'],
    agents: [],
    creator: null,
    allowed_actions: ['read'],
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
      if (path.endsWith('/activities/returned-activity/'))
        return new Response(JSON.stringify(activity))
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
  const router = makeRouter(
    createMemoryHistory({
      initialEntries: ['/execution/activities/returned-activity#finance'],
    }),
  )
  render(<App router={router} />)

  const notice = await screen.findByRole('status', {
    name: 'Programmation retournée pour correction',
  })
  expect(screen.getByRole('heading', { name: 'Programmation' })).toBeVisible()
  expect(screen.queryByText('Montant autorisé')).not.toBeInTheDocument()
  expect(notice).toHaveTextContent(
    'Retour demandé par Clarisse AKPON (Validateur définitif).',
  )
  expect(notice).toHaveTextContent(
    'Préciser les communes couvertes. Distinguer les frais de mobilisation.',
  )
  await waitFor(() => {
    expect(router.state.location.pathname).toBe(
      '/planning/activities/returned-activity',
    )
    expect(router.state.location.hash).toBe('')
  })
})

test('an edited Activity retains its draft version after a background refresh', async () => {
  const submit = vi.fn()
  const user = userEvent.setup()
  const initial = {
    version: 1,
    name: 'Activité initiale',
    description: 'Description',
    planned_start: '2027-01-01',
    planned_end: '2027-04-01',
    allocation: '100',
    tasks: [
      {
        id: 'operation-1',
        type_id: 'type-1',
        name: 'Atelier',
        allocation: '100',
      },
    ],
  }
  const props = {
    types: [{ id: 'type-1', label: 'Atelier' }],
    pending: false,
    onSubmit: submit,
  }
  const { rerender } = render(<ActivityForm {...props} initial={initial} />)
  await user.type(
    screen.getByLabelText('Intitulé de l’activité', { exact: true }),
    ' modifiée',
  )
  rerender(
    <ActivityForm
      {...props}
      initial={{
        ...initial,
        version: 2,
        planned_end: '2027-05-01',
        tasks: [{ ...initial.tasks[0], allocation: '200' }],
      }}
    />,
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  expect(submit).toHaveBeenCalledWith(
    expect.objectContaining({
      expected_version: 1,
      name: 'Activité initiale modifiée',
      allocation: '100',
      planned_end: '2027-04-01',
    }),
    'draft',
  )
})

test('an edited Activity keeps its manual amount while Task totals change', async () => {
  const user = userEvent.setup()
  render(
    <ActivityForm
      initial={{
        version: 1,
        name: 'Activité initiale',
        description: 'Description',
        planned_start: '2027-01-01',
        planned_end: '2027-04-01',
        allocation: '100',
        tasks: [
          {
            id: 'operation-1',
            type_id: 'type-1',
            name: 'Atelier',
            allocation: '100',
          },
        ],
      }}
      types={[{ id: 'type-1', label: 'Atelier' }]}
      pending={false}
      onSubmit={vi.fn()}
    />,
  )
  await user.click(screen.getByRole('button', { name: 'Modifier' }))
  const operationAmount = screen.getByLabelText('Montant prévu de la tâche')
  await user.clear(operationAmount)
  await user.type(operationAmount, '80')
  await user.click(screen.getByRole('button', { name: 'Enregistrer la tâche' }))
  expect(screen.getByRole('complementary')).toHaveTextContent('20 F CFA')
  expect(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  ).toBeEnabled()
  const plannedAmount = screen.getByLabelText(
    'Montant prévu de l’activité (F CFA)',
  )
  await user.clear(plannedAmount)
  await user.type(plannedAmount, '80')
  expect(screen.getByRole('complementary')).toHaveTextContent('0 F CFA')
  expect(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  ).toBeEnabled()
})

test('a cleared Activity amount remains empty in the saved Draft', async () => {
  const submit = vi.fn()
  const user = userEvent.setup()
  render(
    <ActivityForm
      initial={{
        version: 1,
        name: 'Activité initiale',
        description: 'Description',
        planned_start: '2027-01-01',
        planned_end: '2027-04-01',
        allocation: '100',
        tasks: [
          {
            id: 'task-1',
            type_id: 'type-1',
            name: 'Atelier',
            allocation: '100',
          },
        ],
      }}
      types={[{ id: 'type-1', label: 'Atelier' }]}
      pending={false}
      onSubmit={submit}
    />,
  )
  await user.clear(screen.getByLabelText('Montant prévu de l’activité (F CFA)'))
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  expect(submit).toHaveBeenCalledWith(
    expect.objectContaining({ allocation: null }),
    'draft',
  )
})

test('an Agent can clear an obsolete draft budget after removing its Operations', async () => {
  const submit = vi.fn()
  const user = userEvent.setup()
  render(
    <ActivityForm
      initial={{
        version: 1,
        name: 'Brouillon à reprendre',
        description: '',
        planned_start: null,
        planned_end: null,
        allocation: '100',
        tasks: [],
      }}
      types={[]}
      pending={false}
      onSubmit={submit}
    />,
  )
  await user.clear(screen.getByLabelText('Montant prévu de l’activité (F CFA)'))
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  expect(submit).toHaveBeenCalledWith(
    expect.objectContaining({ allocation: null, tasks: [] }),
    'draft',
  )
})

test('subtasks start blank and keep manually entered totals', async () => {
  const user = userEvent.setup()
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
  render(
    <ActivityForm
      initial={{
        version: 1,
        state: 'draft',
        name: 'Répartition',
        description: '',
        planned_start: null,
        planned_end: null,
        allocation: '100',
        tasks: [
          {
            id: '11111111-1111-4111-8111-111111111111',
            type_id: 'type-1',
            name: 'Préparer',
            description: '',
            allocation: '100',
            weight: '',
            planned_start: '',
            planned_end: '',
            subtasks: [],
          },
        ],
      }}
      types={[{ id: 'type-1', label: 'Atelier' }]}
      pending={false}
      onSubmit={vi.fn()}
    />,
  )
  await user.click(screen.getByRole('button', { name: 'Modifier' }))
  const add = screen.getByRole('button', { name: 'Ajouter une sous-tâche' })
  await user.click(add)
  const first = screen.getByLabelText('Montant prévu de la sous-tâche')
  expect(first).toHaveValue('')
  expect(screen.getByLabelText('Pondération de la sous-tâche (%)')).toHaveValue(
    '',
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer la sous-tâche' }),
  )
  expect(
    within(screen.getByRole('dialog')).getByLabelText('Intitulé'),
  ).toHaveAttribute('data-value-missing', 'true')
  expect(first).toHaveAttribute('data-value-missing', 'true')
  await user.type(
    within(screen.getByRole('dialog')).getByLabelText('Intitulé'),
    'Salle',
  )
  await user.type(first, '60')
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer la sous-tâche' }),
  )
  expect(screen.getByText(/60 F CFA \/ 100 F CFA/)).toBeVisible()
})

test('a returned correction can save incomplete dates and weights', async () => {
  const submit = vi.fn()
  const user = userEvent.setup()
  render(
    <ActivityForm
      year={2027}
      initial={{
        version: 3,
        state: 'returned_supervisor',
        name: 'Correction à compléter',
        description: '',
        planned_start: null,
        planned_end: null,
        allocation: '100',
        tasks: [
          {
            id: 'operation-1',
            type_id: 'type-1',
            name: 'Atelier',
            allocation: '100',
          },
        ],
      }}
      types={[{ id: 'type-1', label: 'Atelier' }]}
      pending={false}
      onSubmit={submit}
    />,
  )
  expect(screen.getByLabelText('Description')).not.toBeRequired()
  expect(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  ).toBeEnabled()
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  expect(submit).toHaveBeenCalledWith(expect.any(Object), 'draft')
})

test.each([['is unavailable', false]])(
  'a decision attachment %s in the prevalidation modal',
  async (_case, recovered) => {
    const user = userEvent.setup()
    HTMLDialogElement.prototype.showModal = function () {
      this.open = true
    }
    HTMLDialogElement.prototype.close = function () {
      this.open = false
      this.dispatchEvent(new Event('close'))
    }
    let decisionCalls = 0
    let uploadCalls = 0
    let activity = {
      id: 'review-1',
      pta_id: 'pta-1',
      project_id: 'project-1',
      project_name: 'Justice locale',
      partner_name: 'Partenaire public',
      pta_name: 'PTA 2027',
      reference: 'ACT-1',
      name: 'Coordination',
      description: 'Préparation',
      state: 'submitted',
      version: 2,
      planned_start: '2027-01-01',
      planned_end: '2027-04-01',
      placement_year: 2027,
      allocation: '100',
      tasks: [],
      agent_ids: ['agent-1'],
      agents: [
        {
          id: 'agent-1',
          email: 'agent@example.test',
          full_name: 'Aïcha Agent',
        },
      ],
      current_revision_id: 'revision-1',
      current_revision_number: 1,
      current_submitter: {
        id: 'agent-1',
        email: 'agent@example.test',
        full_name: 'Aïcha Agent',
      },
      approved_revision_id: null,
      approved_allocation: null,
      correction: null,
      amendment: null,
      withdrawal: null,
      transfer: null,
      execution_paused: false,
      allowed_actions: ['read', 'prevalidate', 'assign_agents'],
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
          path.endsWith('/revisions/revision-1/decisions/') &&
          options.method === 'POST'
        ) {
          decisionCalls += 1
          activity = {
            ...activity,
            state: 'prevalidated',
            version: 3,
            allowed_actions: ['read', 'assign_agents'],
          }
          return new Response(
            JSON.stringify({
              id: 'decision-1',
              activity_version: 3,
              reason: 'Programmation vérifiée.',
            }),
            { status: 201 },
          )
        }
        if (
          path.endsWith('/activities/review-1/documents/') &&
          options.method === 'POST'
        ) {
          uploadCalls += 1
          if (uploadCalls === 1) {
            if (recovered) throw new TypeError('lost response')
            return new Response(
              JSON.stringify({ code: 'service_unavailable' }),
              {
                status: 503,
              },
            )
          }
          return new Response(JSON.stringify({ id: 'document-1' }), {
            status: 201,
          })
        }
        if (path.endsWith('/activities/review-1/documents/?limit=60')) {
          const collision = {
            id: 'existing-document',
            name: 'note.pdf',
            size: 8,
            uploaded_by_id: 'supervisor',
            uploaded_at: '2099-01-01T00:00:00Z',
          }
          const uploaded = {
            id: 'document-1',
            name: 'note.pdf',
            size: 8,
            uploaded_by_id: 'supervisor',
            uploaded_at: '2001-01-01T00:00:00Z',
          }
          const data =
            recovered && uploadCalls > 0 ? [collision, uploaded] : [collision]
          return new Response(
            JSON.stringify({
              object: 'list',
              count: data.length,
              data,
              next: null,
              previous: null,
            }),
          )
        }
        if (path.endsWith('/activities/review-1/'))
          return new Response(JSON.stringify(activity))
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
    const router = makeRouter(
      createMemoryHistory({
        initialEntries: ['/planning/activities/review-1'],
      }),
    )
    const notificationKey = [
      ApiUrls.notifications,
      'supervisor',
      { cursor: '', state: 'all', limit: 60 },
    ]
    const ptaSummaryKey = ['planning', 'supervisor', 'pta', 'project-1', 2027]
    render(<App router={router} />)
    const prevalidate = await screen.findByRole('button', {
      name: 'Prévalider',
    })
    expect(screen.getByText('À prévalider')).toBeVisible()
    const purpose = screen.getByText('Objet de l’activité').parentElement
    expect(purpose).toBeVisible()
    expect(within(purpose).getByText('Préparation')).toBeVisible()
    expect(screen.queryByText('Prochaine étape')).not.toBeInTheDocument()
    router.options.context.queryClient.setQueryData(
      notificationKey,
      Object.assign([{ id: 'notice-1', handled_at: null }], {
        object: 'list',
        count: 1,
        next: null,
        previous: null,
      }),
    )
    router.options.context.queryClient.setQueryData(ptaSummaryKey, {
      summary: { review: 1 },
    })
    await user.click(prevalidate)
    await user.type(
      screen.getByLabelText('Observation'),
      'Programmation vérifiée.',
    )
    expect(
      screen.queryByLabelText('Pièce justificative'),
    ).not.toBeInTheDocument()
    await user.click(
      screen.getByRole('button', { name: 'Prévalider et transmettre' }),
    )
    await waitFor(() => expect(decisionCalls).toBe(1))
    await waitFor(() =>
      expect(
        router.options.context.queryClient.getQueryState(ptaSummaryKey)
          ?.isInvalidated,
      ).toBe(true),
    )
    await waitFor(() =>
      expect(
        router.options.context.queryClient.getQueryState(notificationKey)
          ?.isInvalidated,
      ).toBe(true),
    )
    expect(uploadCalls).toBe(0)
    expect(decisionCalls).toBe(1)
    expect(await screen.findByText('À valider définitivement')).toBeVisible()
  },
)

test('a new Activity keeps its request key across a lost-response retry', async () => {
  const submit = vi.fn()
  const user = userEvent.setup()
  render(
    <ActivityForm
      year={2027}
      types={[{ id: 'type-1', label: 'Atelier' }]}
      pending={false}
      onSubmit={submit}
    />,
  )
  await user.type(
    screen.getByLabelText('Intitulé de l’activité', { exact: true }),
    'Activité',
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  expect(submit).toHaveBeenCalledTimes(2)
  expect(submit.mock.calls[0][0].request_key).toBe(
    submit.mock.calls[1][0].request_key,
  )
})

test.each([
  ['new', undefined],
  [
    'existing',
    {
      id: 'activity-1',
      version: 1,
      name: 'Activité existante',
      description: '',
      planned_start: null,
      planned_end: null,
      allocation: null,
      tasks: [],
    },
  ],
])(
  'the %s Activity Task breadcrumb returns to its Activity Draft',
  async (_case, initial) => {
    const user = userEvent.setup()
    render(
      <ActivityForm
        year={2027}
        projectId="project-1"
        initial={initial}
        types={[]}
        pending={false}
        onSubmit={vi.fn()}
      />,
    )

    await user.click(screen.getByRole('button', { name: 'Ajouter une tâche' }))
    await user.click(screen.getByRole('link', { name: /activité/i }))

    expect(
      screen.getByRole('heading', { name: 'Informations générales' }),
    ).toBeVisible()
    expect(
      screen.queryByRole('heading', { name: 'Ajouter une tâche' }),
    ).not.toBeInTheDocument()
  },
)

test('an approved Activity Task editor keeps the Execution breadcrumb', async () => {
  const user = userEvent.setup()
  render(
    <ActivityForm
      year={2027}
      projectId="project-1"
      initial={{
        id: 'activity-1',
        approved_revision_id: 'revision-1',
        version: 1,
        name: 'Activité approuvée',
        description: '',
        planned_start: '2027-01-01',
        planned_end: '2027-01-31',
        allocation: '100',
        tasks: [],
      }}
      types={[]}
      pending={false}
      onSubmit={vi.fn()}
    />,
  )

  await user.click(screen.getByRole('button', { name: 'Ajouter une tâche' }))
  const breadcrumb = screen.getByRole('navigation', {
    name: 'Fil d’Ariane de l’activité',
  })
  expect(
    within(breadcrumb).getByRole('link', { name: 'Réalisation' }),
  ).toBeVisible()
  expect(within(breadcrumb).queryByText('Prévisions (PTA)')).toBeNull()
})

test('Draft validation reports entered Task and Subtask bounds before saving', async () => {
  const submit = vi.fn()
  const user = userEvent.setup()
  render(
    <ActivityForm
      year={2027}
      types={[{ id: 'category-1', label: 'Formation' }]}
      initial={{
        id: 'activity-1',
        version: 1,
        name: 'Activité bornée',
        description: '',
        planned_start: '2027-02-01',
        planned_end: '2027-02-28',
        allocation: '100',
        tasks: [
          {
            id: 'task-1',
            type_id: 'category-1',
            name: 'Préparation',
            description: '',
            allocation: '100',
            weight: '101',
            planned_start: '2027-01-31',
            planned_end: '2027-02-28',
            subtasks: [
              {
                id: 'subtask-1',
                name: 'Supports',
                description: '',
                allocation: '100',
                weight: '101',
                planned_start: '2027-02-01',
                planned_end: '2027-03-01',
              },
            ],
          },
        ],
      }}
      pending={false}
      onSubmit={submit}
    />,
  )

  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )

  const alert = screen.getByRole('alert')
  expect(alert).toHaveTextContent(
    'Tâche 1 « Préparation » : la pondération saisie doit être un nombre entier compris entre 0 et 100 %.',
  )
  expect(alert).toHaveTextContent(
    'Tâche 1 « Préparation » : les dates doivent rester dans la période de l’activité.',
  )
  expect(alert).toHaveTextContent(
    'sous-tâche 1 « Supports » : la pondération saisie doit être un nombre entier compris entre 0 et 100 %.',
  )
  expect(alert).toHaveTextContent(
    'sous-tâche 1 « Supports » : les dates doivent rester dans la période de la tâche.',
  )
  expect(submit).not.toHaveBeenCalled()
})

test('a Task creates and selects a Category from the Category control', async () => {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
  }
  const createType = vi
    .fn()
    .mockResolvedValue({ id: 'type-new', label: 'Logistique' })
  const user = userEvent.setup()
  render(
    <ActivityForm
      year={2027}
      types={[{ id: 'type-1', label: 'Atelier' }]}
      pending={false}
      onCreateType={createType}
      onSubmit={vi.fn()}
    />,
  )
  await user.click(screen.getByRole('button', { name: 'Ajouter une tâche' }))
  await selectOption(screen.getByLabelText('Catégorie'), 'Créer une catégorie')
  const dialog = screen.getByRole('dialog', { name: 'Créer une catégorie' })
  await user.type(within(dialog).getByLabelText('Nom *'), 'Logistique')
  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  await waitFor(() => expect(dialog).not.toBeInTheDocument())
  expect(createType).toHaveBeenCalledWith({
    label: 'Logistique',
    description: null,
  })
  expect(screen.getByLabelText('Catégorie')).toHaveTextContent('Logistique')
})

test('reopening Category creation from a Task clears a previous request error', async () => {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
  }
  const createType = vi
    .fn()
    .mockRejectedValue(new Error('Service indisponible'))
  const user = userEvent.setup()
  render(
    <ActivityForm
      year={2027}
      types={[]}
      pending={false}
      onCreateType={createType}
      onSubmit={vi.fn()}
    />,
  )
  await user.click(screen.getByRole('button', { name: 'Ajouter une tâche' }))
  await selectOption(screen.getByLabelText('Catégorie'), 'Créer une catégorie')
  let dialog = screen.getByRole('dialog', { name: 'Créer une catégorie' })
  await user.type(within(dialog).getByLabelText('Nom *'), 'Logistique')
  await user.click(within(dialog).getByRole('button', { name: 'Enregistrer' }))
  expect(await within(dialog).findByRole('alert')).toHaveTextContent(
    'Service indisponible',
  )
  await user.click(within(dialog).getByRole('button', { name: 'Fermer' }))
  await selectOption(screen.getByLabelText('Catégorie'), 'Créer une catégorie')
  dialog = screen.getByRole('dialog', { name: 'Créer une catégorie' })
  expect(within(dialog).queryByRole('alert')).not.toBeInTheDocument()
})

test.each(['ADMIN_PLATEFORME', 'PARTENAIRE'])(
  '%s cannot see planning records',
  async (role) => {
    const fetch = vi.fn(() =>
      Promise.resolve(
        new Response(
          JSON.stringify({
            state: 'verified',
            csrf: 'fixture',
            user: {
              id: 'admin',
              email: 'user@example.test',
              role,
            },
            expires_at: new Date(Date.now() + 60000).toISOString(),
          }),
        ),
      ),
    )
    vi.stubGlobal('fetch', fetch)
    render(
      <App
        router={makeRouter(
          createMemoryHistory({ initialEntries: ['/projects'] }),
        )}
      />,
    )
    expect(await screen.findByRole('alert')).toHaveTextContent(
      role === 'PARTENAIRE'
        ? 'Impossible de vérifier votre accès'
        : 'Accès refusé',
    )
    if (role === 'ADMIN_PLATEFORME')
      expect(
        screen.getByRole('link', { name: 'Retour à mon espace' }),
      ).toBeVisible()
    expect(fetch.mock.calls.every(([url]) => url.includes('/auth/'))).toBe(true)
  },
)

test.each(['success', 'failure'])(
  'an uncertain workflow response stays blocked through %s reconciliation',
  async (refetchOutcome) => {
    const user = userEvent.setup()
    HTMLDialogElement.prototype.showModal = function () {
      this.open = true
    }
    HTMLDialogElement.prototype.close = function () {
      this.open = false
      this.dispatchEvent(new Event('close'))
    }
    let committed = false
    let activityReads = 0
    let submissionCalls = 0
    let resolveActivityRefetch
    const activityRefetch = new Promise((resolve) => {
      resolveActivityRefetch = resolve
    })
    const draft = {
      id: 'activity-uncertain',
      pta_id: 'pta-1',
      project_id: 'project-1',
      reference: 'ACT-000099',
      name: 'Activité à réconcilier',
      description: 'Réponse réseau perdue',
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
          allocation: '100000',
          weight: '100',
          planned_start: '2027-01-10',
          planned_end: '2027-04-10',
          position: 1,
          subtasks: [],
        },
      ],
      agent_ids: [],
      allowed_actions: ['read', 'edit', 'submit'],
    }
    const revision = {
      id: 'revision-uncertain',
      revision_number: 1,
      activity_version: 2,
      submitted_at: '2027-01-02T10:00:00Z',
      decisions: [],
    }
    const fetch = vi.fn((url) => {
      const path = String(url)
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
      if (path.endsWith('/activities/activity-next/'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              ...draft,
              id: 'activity-next',
              name: 'Activité suivante',
            }),
          ),
        )
      if (path.endsWith('/activities/activity-uncertain/submissions/')) {
        submissionCalls += 1
        committed = true
        return Promise.reject(new TypeError('lost response'))
      }
      if (path.endsWith('/activities/activity-uncertain/')) {
        activityReads += 1
        if (committed) return activityRefetch
        return Promise.resolve(new Response(JSON.stringify(draft)))
      }
      if (path.endsWith(`/revisions/${revision.id}/`))
        return Promise.resolve(new Response(JSON.stringify(revision)))
      if (path.includes('/activities/activity-uncertain/revisions'))
        return Promise.resolve(
          new Response(
            JSON.stringify({
              object: 'list',
              count: committed ? 1 : 0,
              data: committed ? [revision] : [],
              next: null,
              previous: null,
            }),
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
    })
    vi.stubGlobal('fetch', fetch)
    const router = makeRouter(
      createMemoryHistory({
        initialEntries: ['/planning/activities/activity-uncertain'],
      }),
    )
    render(<App router={router} />)
    await user.click(
      await screen.findByRole('button', {
        name: 'Soumettre pour prévalidation',
      }),
    )
    await user.click(
      screen.getByRole('dialog').querySelector('button[type="submit"]'),
    )
    await waitFor(() => expect(submissionCalls).toBe(1))
    expect(
      screen.getByRole('button', { name: 'Soumettre pour prévalidation' }),
    ).toBeDisabled()
    expect(
      screen.getByRole('dialog').querySelector('button[type="submit"]'),
    ).toBeDisabled()
    await act(async () => {
      resolveActivityRefetch(
        refetchOutcome === 'success'
          ? new Response(
              JSON.stringify({
                ...draft,
                state: 'submitted',
                version: 2,
                current_revision_id: revision.id,
                allowed_actions: ['read'],
              }),
            )
          : new Response(JSON.stringify({ code: 'service_unavailable' }), {
              status: 503,
            }),
      )
    })
    expect(activityReads).toBeGreaterThanOrEqual(2)
    expect(submissionCalls).toBe(1)
    if (refetchOutcome === 'success') {
      expect((await screen.findAllByText('À prévalider'))[0]).toBeVisible()
      expect(
        screen.queryByRole('button', { name: 'Soumettre pour prévalidation' }),
      ).not.toBeInTheDocument()
    } else {
      expect(
        await screen.findByText(
          'Les données de planification sont indisponibles.',
        ),
      ).toBeVisible()
      expect(
        screen.getByRole('button', { name: 'Soumettre pour prévalidation' }),
      ).toBeDisabled()
    }
    await act(async () => {
      await router.navigate({
        to: '/planning/activities/$activityId',
        params: { activityId: 'activity-next' },
      })
    })
    expect(
      await screen.findByRole('button', {
        name: 'Soumettre pour prévalidation',
      }),
    ).toBeEnabled()
  },
)

test.each([403, 404])(
  'calendar clears retained results after access denial %s',
  async (status) => {
    const base = annualPageFetch()
    let denied = false
    vi.stubGlobal(
      'fetch',
      vi.fn((url, options) => {
        const path = String(url)
        if (path.includes('/ptas/pta-1/activities'))
          return Promise.resolve(
            new Response(
              JSON.stringify(
                denied
                  ? { code: 'access_denied', message: 'Accès refusé' }
                  : {
                      object: 'list',
                      count: 1,
                      data: [
                        {
                          id: 'calendar-only',
                          name: 'Activité confidentielle',
                          planned_start: '2027-03-01',
                          planned_end: '2027-03-20',
                        },
                      ],
                      next: null,
                      previous: null,
                    },
              ),
              { status: denied ? status : 200 },
            ),
          )
        return base(url, options)
      }),
    )
    const router = makeRouter(
      createMemoryHistory({
        initialEntries: ['/projects/project-1/ptas/2027?view=calendar'],
      }),
    )
    render(<App router={router} />)
    await screen.findByText('Activité confidentielle')
    denied = true
    await act(async () => {
      await router.options.context.queryClient.invalidateQueries({
        queryKey: ['planning', 'agent', 'activities'],
      })
    })
    await waitFor(() =>
      expect(
        screen.queryByText('Activité confidentielle'),
      ).not.toBeInTheDocument(),
    )
    const queries = router.options.context.queryClient.getQueriesData({
      queryKey: ['planning', 'agent', 'activities'],
    })
    expect(queries.every(([, value]) => value == null)).toBe(true)
  },
)

test('an assigned Agent completes a start-only brief and gets clear missing-date feedback', async () => {
  const submit = vi.fn()
  const user = userEvent.setup()
  render(
    <ActivityForm
      year={2027}
      initial={{
        version: 4,
        name: 'Brief',
        description: '',
        planned_start: '2027-01-01',
        planned_end: null,
        allocation: null,
        tasks: [],
      }}
      types={[{ id: 'type-1', label: 'Atelier' }]}
      pending={false}
      onSubmit={submit}
    />,
  )
  expect(
    screen.getByLabelText('Intitulé de l’activité', { exact: true }),
  ).toHaveValue('Brief')
  expect(
    screen.getByRole('button', { name: /^Date de fin/ }),
  ).toHaveTextContent('Choisir une date')
  await user.type(screen.getByLabelText('Description'), 'Plan complété')
  await user.click(screen.getByRole('button', { name: /Ajouter une tâche/ }))
  await selectOption(screen.getByLabelText('Catégorie'), 'Atelier')
  await user.type(screen.getByLabelText('Intitulé'), 'Préparer')
  await user.type(screen.getByLabelText('Montant prévu de la tâche'), '10')
  await user.click(screen.getByRole('button', { name: 'Enregistrer la tâche' }))
  await user.type(
    screen.getByLabelText('Montant prévu de l’activité (F CFA)'),
    '10',
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  expect(submit).toHaveBeenCalledWith(
    expect.objectContaining({ planned_end: null, allocation: '10' }),
    'draft',
  )
  await user.click(
    screen.getByRole('button', { name: 'Soumettre pour prévalidation' }),
  )
  expect(
    screen
      .getByRole('heading', { name: 'Vérifiez les informations saisies.' })
      .closest('[role="alert"]'),
  ).toHaveTextContent('Renseignez une période valide pour l’activité')
  expect(screen.getByRole('button', { name: /^Date de fin/ })).toHaveAttribute(
    'data-value-missing',
    'true',
  )
  await user.click(screen.getAllByRole('button', { name: /^Date de fin/ })[0])
  await user.click(
    screen.getByRole('button', { name: /dimanche 31 janvier 2027/i }),
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  expect(submit).toHaveBeenCalledWith(
    expect.objectContaining({
      expected_version: 4,
      planned_start: '2027-01-01',
      planned_end: '2027-01-31',
      allocation: '10',
    }),
    'draft',
  )
  await user.click(screen.getByRole('button', { name: 'Modifier' }))
  await user.type(screen.getByLabelText('Pondération de la tâche (%)'), '100')
  await user.click(screen.getByRole('button', { name: /^Début prévu/ }))
  await user.click(
    screen.getByRole('button', { name: /vendredi 1 janvier 2027/i }),
  )
  await user.click(screen.getByRole('button', { name: /^Fin prévu/ }))
  await user.click(
    screen.getByRole('button', { name: /dimanche 31 janvier 2027/i }),
  )
  await user.click(screen.getByRole('button', { name: 'Enregistrer la tâche' }))
  await user.click(
    screen.getByRole('button', { name: 'Soumettre pour prévalidation' }),
  )
  expect(submit).toHaveBeenLastCalledWith(
    expect.objectContaining({
      tasks: [expect.objectContaining({ name: 'Préparer', allocation: '10' })],
    }),
    'submit',
  )
})

test('activity field errors remain on edit and clear only on the next draft submission', async () => {
  const submit = vi.fn().mockResolvedValue(false)
  const user = userEvent.setup()
  render(<ActivityForm year={2027} pending={false} onSubmit={submit} />)
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  const name = screen.getByLabelText('Intitulé de l’activité', { exact: true })
  expect(name).toHaveAttribute('aria-invalid', 'true')
  await user.type(name, 'Formation')
  expect(name).toHaveAttribute('aria-invalid', 'true')
  expect(screen.getByText('Vérifiez les informations saisies.')).toBeVisible()
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  expect(submit).toHaveBeenCalledOnce()
  expect(name).not.toHaveAttribute('aria-invalid', 'true')
})

test('a newly saved activity reuses its identity and version after a rejected submission', async () => {
  const user = userEvent.setup()
  const submit = vi
    .fn()
    .mockRejectedValueOnce(
      Object.assign(new Error('Le PTA 2027 doit être créé pour ce projet.'), {
        status: 422,
        savedActivity: { id: 'saved-activity', version: 2 },
      }),
    )
    .mockResolvedValue(false)
  render(<ActivityForm year={2027} pending={false} onSubmit={submit} />)
  await user.type(
    screen.getByLabelText('Intitulé de l’activité', { exact: true }),
    'Formation',
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  await screen.findByText('Le PTA 2027 doit être créé pour ce projet.')
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  expect(submit).toHaveBeenLastCalledWith(
    expect.objectContaining({ expected_version: 2 }),
    'draft',
    null,
    'saved-activity',
  )
  expect(submit.mock.calls[1][0]).not.toHaveProperty('request_key')
})

test('a started Task must be completed or removed without losing its input', async () => {
  const submit = vi.fn()
  const user = userEvent.setup()
  render(
    <ActivityForm
      year={2027}
      types={[{ id: 'type-1', label: 'Atelier' }]}
      pending={false}
      onSubmit={submit}
    />,
  )
  await user.type(
    screen.getByLabelText('Intitulé de l’activité', { exact: true }),
    'Brouillon terrain',
  )
  await user.click(screen.getByRole('button', { name: 'Ajouter une tâche' }))
  await user.type(screen.getByLabelText('Intitulé'), 'Préparer')
  expect(
    screen.getByRole('button', { name: 'Enregistrer la tâche' }),
  ).toBeEnabled()
  await user.click(screen.getByRole('button', { name: 'Enregistrer la tâche' }))
  expect(screen.getByLabelText('Montant prévu de la tâche')).toHaveAttribute(
    'data-value-missing',
    'true',
  )
  expect(screen.getByLabelText('Intitulé')).toHaveValue('Préparer')
  expect(submit).not.toHaveBeenCalled()
  await user.type(screen.getByLabelText('Montant prévu de la tâche'), '0')
  expect(screen.getByLabelText('Montant prévu de la tâche')).toHaveAttribute(
    'aria-invalid',
    'true',
  )
  await user.click(screen.getByRole('button', { name: 'Enregistrer la tâche' }))
  expect(screen.getByText('Préparer')).toBeVisible()
})

test('server task and subtask errors stay attached to their submitted rows', async () => {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
  const user = userEvent.setup()
  const submit = vi.fn().mockRejectedValue(
    Object.assign(new Error('Vérifiez les informations saisies.'), {
      status: 422,
      fields: [
        {
          path: ['tasks', 0, 'description'],
          message: 'Saisissez au maximum 4 000 caractères.',
        },
        {
          path: ['tasks', 0, 'subtasks', 0, 'weight'],
          message: 'Saisissez une pondération entière entre 1 et 100 %.',
        },
      ],
    }),
  )
  render(
    <ActivityForm
      year={2027}
      pending={false}
      onSubmit={submit}
      initial={{
        name: 'Formation',
        version: 1,
        allocation: '100',
        tasks: [
          {
            id: 'task-a',
            name: 'Préparer',
            allocation: '100',
            subtasks: [
              {
                id: 'child-a',
                name: 'Invitations',
                allocation: '100',
              },
            ],
          },
        ],
      }}
    />,
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  await screen.findByText(
    'Préparer, Invitations : Saisissez une pondération entière entre 1 et 100 %.',
  )
  await user.click(screen.getByRole('button', { name: 'Modifier' }))
  const description = screen.getByLabelText('Description')
  expect(description).toHaveAccessibleDescription(
    'Saisissez au maximum 4 000 caractères.',
  )
  await user.type(description, 'Préparation des invitations')
  expect(description).toHaveAttribute('aria-invalid', 'true')
  await user.click(screen.getByRole('button', { name: 'Modifier' }))
  const weight = screen.getByLabelText('Pondération de la sous-tâche (%)')
  expect(weight).toHaveAttribute('aria-invalid', 'true')
  await user.type(weight, '100')
  expect(weight).toHaveAttribute('aria-invalid', 'true')
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer la sous-tâche' }),
  )
  await user.click(screen.getByRole('button', { name: 'Modifier' }))
  expect(
    screen.getByLabelText('Pondération de la sous-tâche (%)'),
  ).not.toHaveAttribute('aria-invalid', 'true')
  await user.click(
    within(screen.getByRole('dialog')).getByRole('button', { name: 'Annuler' }),
  )
  await user.click(screen.getByRole('button', { name: 'Enregistrer la tâche' }))
  await user.click(screen.getByRole('button', { name: 'Modifier' }))
  expect(screen.getByLabelText('Description')).not.toHaveAttribute(
    'aria-invalid',
    'true',
  )
})

test('leaving the Task page restores focus to the Activity Task section', async () => {
  const user = userEvent.setup()
  render(
    <ActivityForm
      year={2027}
      initial={{
        version: 1,
        name: 'Brouillon',
        description: '',
        planned_start: null,
        planned_end: null,
        allocation: '100',
        tasks: [
          {
            id: 'task-1',
            type_id: null,
            name: 'Préparer',
            allocation: '100',
            subtasks: [],
          },
        ],
      }}
      types={[]}
      pending={false}
      onSubmit={vi.fn()}
    />,
  )
  const taskHeading = () =>
    screen.getByRole('heading', { name: 'Tâches et budget' })

  await user.click(screen.getByRole('button', { name: 'Modifier' }))
  await user.click(screen.getByRole('button', { name: 'Annuler' }))
  await waitFor(() => expect(taskHeading()).toHaveFocus())

  await user.click(screen.getByRole('button', { name: 'Modifier' }))
  await user.click(screen.getByRole('button', { name: 'Enregistrer la tâche' }))
  await waitFor(() => expect(taskHeading()).toHaveFocus())
})

test('a Task started only through its description is not silently discarded', async () => {
  const submit = vi.fn()
  const user = userEvent.setup()
  render(
    <ActivityForm
      year={2027}
      types={[{ id: 'type-1', label: 'Atelier' }]}
      pending={false}
      onSubmit={submit}
    />,
  )
  await user.type(
    screen.getByLabelText('Intitulé de l’activité', { exact: true }),
    'Brouillon descriptif',
  )
  await user.click(screen.getByRole('button', { name: 'Ajouter une tâche' }))
  await user.type(screen.getByLabelText('Description'), 'À organiser')
  expect(
    screen.getByRole('button', { name: 'Enregistrer la tâche' }),
  ).toBeEnabled()
  await user.click(screen.getByRole('button', { name: 'Enregistrer la tâche' }))
  expect(screen.getByLabelText('Intitulé')).toHaveAttribute(
    'data-value-missing',
    'true',
  )
  expect(screen.getByLabelText('Montant prévu de la tâche')).toHaveAttribute(
    'data-value-missing',
    'true',
  )
  expect(submit).not.toHaveBeenCalled()
  expect(screen.getByLabelText('Description')).toHaveValue('À organiser')
})

test('an Activity attachment stays attached to the saved Draft command', async () => {
  const submit = vi.fn()
  const user = userEvent.setup()
  const file = new File(['preuve'], 'preuve.pdf', {
    type: 'application/pdf',
  })
  render(
    <ActivityForm
      year={2027}
      initial={{
        version: 2,
        name: 'Brouillon documenté',
        description: '',
        planned_start: null,
        planned_end: null,
        allocation: null,
        tasks: [],
      }}
      types={[]}
      pending={false}
      onSubmit={submit}
    />,
  )

  await user.upload(screen.getByLabelText('Fichier facultatif'), file)
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )

  expect(submit).toHaveBeenCalledWith(
    expect.objectContaining({ expected_version: 2 }),
    'draft',
    file,
  )
})

test('removing a Task requires confirmation before changing the Draft', async () => {
  const user = userEvent.setup()
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
  render(
    <ActivityForm
      year={2027}
      initial={{
        version: 1,
        name: 'Brouillon',
        description: '',
        planned_start: null,
        planned_end: null,
        allocation: '100',
        tasks: [
          {
            id: '11111111-1111-4111-8111-111111111111',
            type_id: null,
            name: 'Préparation',
            allocation: '100',
            subtasks: [],
          },
        ],
      }}
      types={[]}
      pending={false}
      onSubmit={vi.fn()}
    />,
  )

  await user.click(screen.getByRole('button', { name: 'Retirer' }))
  const dialog = screen.getByRole('dialog', { name: 'Retirer la tâche' })
  expect(screen.getByText('Préparation')).toBeVisible()
  await user.click(within(dialog).getByRole('button', { name: 'Retirer' }))
  expect(screen.queryByText('Préparation')).not.toBeInTheDocument()
  expect(screen.getByText('Aucune tâche.')).toBeVisible()
})

test('new activity loads its context and operation choices without fetching activity lists', async () => {
  const fetch = annualPageFetch()
  vi.stubGlobal('fetch', fetch)
  const router = makeRouter(
    createMemoryHistory({ initialEntries: ['/projects/project-1/ptas/2027'] }),
  )
  render(<App router={router} />)
  await screen.findByRole('region', { name: 'Synthèse du PTA' })
  const activityRequests = () =>
    fetch.mock.calls
      .map(([url]) => new URL(url, 'http://localhost'))
      .filter((url) => url.pathname === '/api/v1/ptas/pta-1/activities/')
  expect(activityRequests().some((url) => !url.searchParams.has('agent'))).toBe(
    true,
  )
  const boundary = fetch.mock.calls.length
  await act(async () => {
    await router.navigate({
      to: '/projects/$projectId/ptas/$year/activities/new',
      params: { projectId: 'project-1', year: '2027' },
    })
  })
  await screen.findByRole('heading', { name: 'Informations générales' })
  const newPaths = fetch.mock.calls
    .slice(boundary)
    .map(([url]) => new URL(url, 'http://localhost').pathname)
  expect(newPaths).toContain('/api/v1/task-categories/')
  expect(newPaths.filter((path) => path.startsWith('/api/v1/ptas/'))).toEqual(
    [],
  )
})

test('a failed Category request does not block saving a new Activity Draft', async () => {
  const user = userEvent.setup()
  const base = annualPageFetch()
  const fetch = vi.fn(async (url, options = {}) => {
    const path = new URL(String(url), 'http://localhost').pathname
    if (path === '/api/v1/task-categories/')
      return new Response(JSON.stringify({ code: 'service_unavailable' }), {
        status: 503,
      })
    if (
      path === '/api/v1/projects/project-1/ptas/2027/activities/' &&
      options.method === 'POST'
    )
      return new Response(
        JSON.stringify({ id: 'saved-draft', version: 1, state: 'draft' }),
        { status: 201 },
      )
    return base(url, options)
  })
  vi.stubGlobal('fetch', fetch)
  render(
    <App
      router={makeRouter(
        createMemoryHistory({
          initialEntries: ['/projects/project-1/ptas/2027/activities/new'],
        }),
      )}
    />,
  )

  expect(
    await screen.findByRole('heading', { name: 'Informations générales' }),
  ).toBeVisible()
  expect(
    screen.getByText('Les données de planification sont indisponibles.'),
  ).toBeVisible()
  expect(
    screen.getByRole('button', { name: 'Soumettre pour prévalidation' }),
  ).toBeDisabled()
  await user.type(
    screen.getByLabelText('Intitulé de l’activité', { exact: true }),
    'Brouillon sans catégorie',
  )
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )

  await waitFor(() =>
    expect(
      fetch.mock.calls.some(([url, options]) => {
        const path = new URL(String(url), 'http://localhost').pathname
        return (
          path === '/api/v1/projects/project-1/ptas/2027/activities/' &&
          options?.method === 'POST'
        )
      }),
    ).toBe(true),
  )
})

test('unavailable Categories still allow Draft saving but block submission', async () => {
  const user = userEvent.setup()
  const cancel = vi.fn()
  const submit = vi.fn()
  render(
    <ActivityForm
      types={[]}
      optionsUnavailable
      initial={{
        version: 1,
        name: 'Brouillon local',
        description: '',
        planned_start: null,
        planned_end: null,
        allocation: null,
        tasks: [],
      }}
      onCancel={cancel}
      onSubmit={submit}
    />,
  )
  expect(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  ).toBeEnabled()
  expect(
    screen.getByRole('button', { name: 'Soumettre pour prévalidation' }),
  ).toBeDisabled()
  await user.click(
    screen.getByRole('button', { name: 'Enregistrer le brouillon' }),
  )
  expect(submit).toHaveBeenCalledWith(
    expect.objectContaining({ tasks: [] }),
    'draft',
  )
  const button = screen.getByRole('button', { name: 'Annuler' })
  expect(button).toBeEnabled()
  await user.click(button)
  expect(cancel).toHaveBeenCalledOnce()
})

test('the Task editor can reach later Category pages', async () => {
  const user = userEvent.setup()
  const onTypePage = vi.fn()
  render(
    <ActivityForm
      year={2027}
      types={[{ id: 'category-1', label: 'Première page' }]}
      typeResult={{
        data: [{ id: 'category-1', label: 'Première page' }],
        previous: null,
        next: '/api/v1/task-categories/?cursor=second-page',
      }}
      onTypePage={onTypePage}
      pending={false}
      onSubmit={vi.fn()}
    />,
  )

  await user.click(screen.getByRole('button', { name: 'Ajouter une tâche' }))
  await user.click(screen.getByRole('button', { name: 'Suivant' }))

  expect(onTypePage).toHaveBeenCalledWith(
    '/api/v1/task-categories/?cursor=second-page',
  )
})
