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
  makeExecutionRouter,
  openAdministrativeDrawer,
  detail,
} from './execution.test-support'
import { ReversementRequestReview } from './sections/ReversementSection'

test('reversement cancellation appears once after its dated decisions', () => {
  const { container } = render(
    <ReversementRequestReview
      request={{
        state: 'cancelled',
        amount: '100000',
        observation: null,
        attachment: null,
        decisions: [
          {
            id: 'supervisor-decision',
            stage: 'supervisor',
            outcome: 'prevalidated',
            actor_name: 'Romuald AMOUSSOUVI',
            decided_at: '2026-10-28T10:00:00Z',
          },
        ],
        cancellation: {
          actor_name: 'Yoann Agent',
          occurred_at: '2026-10-30T10:00:00Z',
          reason: 'Demande déposée en double.',
        },
      }}
    />,
  )
  const review = within(container)
  const decision = review.getByText(
    'Le Superviseur Romuald AMOUSSOUVI a prévalidé la demande.',
  )
  const cancellation = review.getByText(
    'La demande a été annulée par Yoann Agent.',
  )
  expect(
    decision.compareDocumentPosition(cancellation) &
      Node.DOCUMENT_POSITION_FOLLOWING,
  ).toBeTruthy()
  expect(review.getAllByRole('heading', { name: 'Décisions' })).toHaveLength(1)
  expect(review.getByText('Demande déposée en double.')).toBeVisible()
  expect(
    container.querySelector('time[datetime="2026-10-30T10:00:00Z"]'),
  ).toHaveTextContent('30 octobre 2026 à 11:00')
})

test('closure Agent records the exact reversement and corrections after closure', async () => {
  const user = userEvent.setup()
  const requestId = '44444444-4444-4444-8444-444444444444'
  const execution = detail({ started: true, completed: true })
  execution.approved_allocation = '300000'
  execution.spending_total = '200000'
  execution.reversement_status = 'required'
  execution.closure = {
    closed_by_id: 'agent',
    closed_by_name: 'Yoann Agent',
    closed_at: '2026-10-28T09:00:00Z',
  }
  execution.virement_context = {
    disbursement_request_id: '33333333-3333-4333-8333-333333333333',
    amount: '200000',
    current_request_id: requestId,
    current_state: 'approved',
    can_submit: false,
    unavailable_reason: 'virement_exists',
  }
  const confirmation = {
    id: 'confirmation-1',
    revision: 1,
    amount: '200000',
    transfer_date: '2026-10-27',
    note: 'VIREMENT-001',
    actor_id: 'agent',
    actor_name: 'Yoann Agent',
    recorded_at: '2026-10-27T10:00:00Z',
    correction_reason: null,
  }
  let declarations = []
  let reversementDeclarationAttempts = 0
  let reversementEvidence = []
  let reversementUploadAttempts = 0
  let resolveEvidenceUpload
  let virement = {
    id: requestId,
    activity_id: 'activity-1',
    amount: '200000',
    state: 'approved',
    decisions: [],
    cancellation: null,
    allowed_actions: ['read', 'correct_confirmation'],
    current_confirmation: confirmation,
    reversement: {
      required_amount: '100000',
      declared_amount: '0',
      status: 'required',
      current_declaration: null,
      allowed_actions: ['read', 'declare'],
    },
    activity_version: 8,
  }
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
  }
  const approvedReversementRequest = {
    id: 'reversement-request-1',
    activity_id: 'activity-1',
    state: 'approved',
    amount: '100000',
    observation: null,
    decisions: [
      {
        id: 'supervisor-decision',
        stage: 'supervisor',
        outcome: 'prevalidated',
        actor_name: 'Romuald AMOUSSOUVI',
        decided_at: '2026-10-28T10:00:00Z',
      },
    ],
    cancellation: null,
    allowed_actions: ['read'],
  }
  const fetch = vi.fn((url, options = {}) => {
    const path = String(url)
    if (path.endsWith('/activities/activity-1/reversement-requests/'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            ...empty,
            count: 1,
            data: [approvedReversementRequest],
            allowed_actions: [],
            activity_version: 8,
          }),
        ),
      )
    if (path.endsWith('/activities/activity-1/documents/?limit=100'))
      return Promise.resolve(
        new Response(JSON.stringify({ ...empty, data: reversementEvidence })),
      )
    if (
      path.endsWith('/activities/activity-1/documents/') &&
      options.method === 'POST'
    ) {
      reversementUploadAttempts += 1
      if (reversementUploadAttempts === 1)
        return Promise.resolve(
          new Response(JSON.stringify({ code: 'temporary_failure' }), {
            status: 500,
            headers: { 'Content-Type': 'application/json' },
          }),
        )
      reversementEvidence = [
        {
          id: 'reversement-proof-1',
          name: 'preuve-reversement.pdf',
          size: options.body.size,
          uploaded_by_id: 'agent',
        },
      ]
      return new Promise((resolve) => {
        resolveEvidenceUpload = () =>
          resolve(
            new Response(JSON.stringify(reversementEvidence[0]), {
              status: 201,
              headers: { 'Content-Type': 'application/json' },
            }),
          )
      })
    }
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
      path.endsWith(`/virement-requests/${requestId}/reversement/`) &&
      options.method === 'POST'
    ) {
      reversementDeclarationAttempts += 1
      if (reversementDeclarationAttempts === 1)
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
      const body = JSON.parse(options.body)
      const declared = {
        id: 'reversement-1',
        request_id: requestId,
        revision: 1,
        returned_amount: '100000',
        return_date: body.return_date,
        note: body.note,
        actor_id: 'agent',
        actor_name: 'Yoann Agent',
        recorded_at: '2026-10-28T10:00:00Z',
        correction_reason: null,
        activity_version: 9,
      }
      declarations = [declared]
      virement = {
        ...virement,
        activity_version: 9,
        allowed_actions: ['read'],
        reversement: {
          ...virement.reversement,
          declared_amount: '100000',
          status: 'declared',
          current_declaration: declared,
          allowed_actions: ['read', 'correct'],
        },
      }
      execution.version = 9
      return Promise.resolve(new Response(JSON.stringify(declared)))
    }
    if (
      path.endsWith(
        `/virement-requests/${requestId}/reversement/corrections/`,
      ) &&
      options.method === 'POST'
    ) {
      const body = JSON.parse(options.body)
      const corrected = {
        ...declarations[0],
        id: 'reversement-2',
        revision: 2,
        return_date: body.return_date,
        note: body.note,
        correction_reason: body.reason,
        recorded_at: '2026-10-29T10:00:00Z',
        activity_version: 10,
      }
      declarations = [corrected, ...declarations]
      virement = {
        ...virement,
        activity_version: 10,
        reversement: {
          ...virement.reversement,
          current_declaration: corrected,
          allowed_actions: ['read'],
        },
      }
      execution.version = 10
      return Promise.resolve(new Response(JSON.stringify(corrected)))
    }
    if (path.endsWith(`/virement-requests/${requestId}/reversement/history/`))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            ...empty,
            count: declarations.length,
            data: declarations,
          }),
        ),
      )
    if (path.endsWith(`/virement-requests/${requestId}/confirmation/history/`))
      return Promise.resolve(new Response(JSON.stringify(empty)))
    if (path.endsWith(`/virement-requests/${requestId}/`))
      return Promise.resolve(new Response(JSON.stringify(virement)))
    if (path.endsWith('/activities/activity-1/execution/'))
      return Promise.resolve(new Response(JSON.stringify(execution)))
    if (
      path.endsWith('/execution/history/') ||
      path.endsWith('/disbursement-requests/') ||
      path.endsWith('/virement-requests/')
    )
      return Promise.resolve(new Response(JSON.stringify(empty)))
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

  const rowAction = await screen.findByRole('button', {
    name: 'Enregistrer le reversement',
  })
  const reversementRow = rowAction.closest('section')
  expect(reversementRow).toHaveTextContent('100 000 F CFA')
  const reversementDialog = within(
    await openAdministrativeDrawer(
      user,
      'Enregistrer le reversement',
      'Confirmer le reversement effectué',
    ),
  )
  expect(
    reversementDialog.getByText('Former les équipes', { exact: true }),
  ).toBeVisible()
  expect(
    reversementDialog.getByText(
      'Déclaration d’un reversement effectué hors de SIGRE.',
    ),
  ).toBeVisible()
  const panel = within(
    reversementDialog.getByText('Montant à reverser').parentElement,
  )
  expect(
    within(panel.getByText('Montant à reverser').parentElement).getByText(
      '100 000 F CFA',
      { exact: true },
    ),
  ).toBeVisible()
  const dialog = reversementDialog
  expect(dialog.getAllByText('100 000 F CFA', { exact: true })).toHaveLength(1)
  expect(dialog.getByText(/montant dépensé/i)).toHaveTextContent(
    '200 000 F CFA',
  )
  expect(dialog.queryByRole('textbox', { name: /montant/i })).toBeNull()
  await user.click(
    dialog.getByRole('button', {
      name: /Date effective du reversement : Choisir une date/,
    }),
  )
  fireEvent.change(
    dialog.getByLabelText('Date effective du reversement', {
      selector: 'input',
    }),
    { target: { value: '2026-10-28' } },
  )
  await user.type(
    dialog.getByLabelText(/Référence ou commentaire du reversement/),
    'REVERSEMENT-001',
  )
  const evidence = new File(['preuve'], 'preuve-reversement.pdf', {
    type: 'application/pdf',
  })
  await user.upload(
    dialog.getByLabelText(/Pièce justificative du reversement/),
    evidence,
  )
  await user.click(dialog.getByLabelText(/montant exact a été reversé/))
  await user.click(
    dialog.getByRole('button', { name: 'Enregistrer le reversement' }),
  )
  await waitFor(() =>
    expect(
      dialog.getByRole('button', { name: 'Enregistrer le reversement' }),
    ).toBeEnabled(),
  )
  expect(await dialog.findByRole('alert')).toHaveTextContent(
    'Vérification refusée. Vérifiez les informations saisies.',
  )
  expect(
    screen.getByRole('dialog', {
      name: 'Confirmer le reversement effectué',
    }),
  ).toBeVisible()
  expect(
    dialog.getByRole('button', {
      name: 'Date effective du reversement : 28 octobre 2026',
    }),
  ).toBeVisible()
  expect(
    dialog.getByLabelText(/Référence ou commentaire du reversement/),
  ).toHaveValue('REVERSEMENT-001')
  expect(
    dialog.getByLabelText(/Pièce justificative du reversement/).files[0],
  ).toBe(evidence)
  await user.click(
    dialog.getByRole('button', { name: 'Enregistrer le reversement' }),
  )
  await waitFor(() =>
    expect(fetch).toHaveBeenCalledWith(
      `/api/v1/activities/activity-1/virement-requests/${requestId}/reversement/`,
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          expected_version: 8,
          return_date: '2026-10-28',
          note: 'REVERSEMENT-001',
        }),
      }),
    ),
  )
  expect(fetch).toHaveBeenCalledWith(
    '/api/v1/activities/activity-1/documents/',
    expect.objectContaining({
      method: 'POST',
      body: evidence,
      headers: expect.objectContaining({
        'X-Document-Purpose': 'reversement',
      }),
    }),
  )
  expect(
    await screen.findByText(
      'Le reversement est enregistré, mais la pièce n’a pas pu être ajoutée.',
    ),
  ).toBeVisible()
  expect(
    fetch.mock.calls.filter(
      ([path, options]) =>
        String(path).endsWith(`/virement-requests/${requestId}/reversement/`) &&
        options.method === 'POST',
    ),
  ).toHaveLength(2)
  await user.click(
    screen.getByRole('button', { name: 'Réessayer l’ajout de la pièce' }),
  )
  await waitFor(() => expect(resolveEvidenceUpload).toBeTypeOf('function'))
  const retryEvidence = screen.getByRole('button', {
    name: 'Réessayer l’ajout de la pièce',
  })
  expect(retryEvidence).toBeDisabled()
  await user.click(retryEvidence)
  expect(reversementUploadAttempts).toBe(2)
  await act(async () => resolveEvidenceUpload())
  await screen.findByText('Pièce justificative ajoutée.')
  expect(
    screen.queryByText(
      'Le reversement est enregistré, mais la pièce n’a pas pu être ajoutée.',
    ),
  ).not.toBeInTheDocument()
  expect(reversementEvidence).toHaveLength(1)
  await waitFor(() =>
    expect(
      screen.queryByRole('dialog', {
        name: 'Confirmer le reversement effectué',
      }),
    ).not.toBeInTheDocument(),
  )
  await user.click(
    await screen.findByRole('button', { name: 'Modifier le reversement' }),
  )
  const correctionDialog = within(
    screen.getByRole('dialog', {
      name: 'Modifier le reversement effectué',
    }),
  )
  await user.click(
    correctionDialog.getByRole('button', {
      name: /Date effective du reversement : 28 octobre 2026/,
    }),
  )
  fireEvent.change(
    correctionDialog.getByLabelText('Date effective du reversement', {
      selector: 'input',
    }),
    { target: { value: '2026-10-29' } },
  )
  await user.type(
    correctionDialog.getByLabelText('Motif de la correction du reversement *'),
    'Date corrigée.',
  )
  await user.click(
    correctionDialog.getByLabelText(/montant exact a été reversé/),
  )
  const correctButton = correctionDialog.getByRole('button', {
    name: 'Corriger le reversement',
  })
  await waitFor(() => expect(correctButton).toBeEnabled())
  await user.click(correctButton)
  await waitFor(() =>
    expect(fetch).toHaveBeenCalledWith(
      `/api/v1/activities/activity-1/virement-requests/${requestId}/reversement/corrections/`,
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          expected_version: 9,
          return_date: '2026-10-29',
          note: 'REVERSEMENT-001',
          reason: 'Date corrigée.',
        }),
      }),
    ),
  )
  await waitFor(() =>
    expect(
      screen.queryByRole('dialog', {
        name: 'Modifier le reversement effectué',
      }),
    ).not.toBeInTheDocument(),
  )
  const historyDialog = within(
    await openAdministrativeDrawer(
      user,
      'Consulter le reversement',
      'Consulter le reversement',
    ),
  )
  expect(
    historyDialog.queryByRole('button', { name: 'Corriger le reversement' }),
  ).not.toBeInTheDocument()
  expect(
    historyDialog.queryByText('Aucune observation.'),
  ).not.toBeInTheDocument()
  expect(
    historyDialog.getByText(
      'Le Superviseur Romuald AMOUSSOUVI a prévalidé la demande.',
    ),
  ).toBeVisible()
  expect(
    historyDialog.queryByText(/supervisor|prevalidated|validator|approved/),
  ).toBeNull()
  await user.click(
    await historyDialog.findByText('Historique des reversements (1)'),
  )
  expect(
    historyDialog.queryByText('Reversement corrigé'),
  ).not.toBeInTheDocument()
  expect(historyDialog.getByText('Reversement initial')).toBeVisible()
  expect(historyDialog.getAllByText(/Yoann Agent/)).toHaveLength(1)
  expect(historyDialog.queryByText(/^Version /)).not.toBeInTheDocument()
}, 15000)

test('a related virement uses the Activity reversement owner for history and correction', async () => {
  const user = userEvent.setup()
  const activityId = 'activity-owner-routing'
  const selectedId = '44444444-4444-4444-8444-444444444444'
  const ownerId = '55555555-5555-4555-8555-555555555555'
  const execution = detail({ started: true, completed: true })
  execution.id = activityId
  execution.approved_allocation = '300000'
  execution.spending_total = '200000'
  execution.virement_context = {
    disbursement_request_id: '33333333-3333-4333-8333-333333333333',
    amount: '200000',
    current_request_id: selectedId,
    current_state: 'approved',
    can_submit: false,
    unavailable_reason: 'virement_exists',
  }
  const declaration = {
    id: 'reversement-1',
    request_id: ownerId,
    revision: 1,
    returned_amount: '100000',
    return_date: '2026-10-28',
    note: 'REVERSEMENT-001',
    actor_id: 'agent',
    actor_name: 'Yoann Agent',
    recorded_at: '2026-10-28T10:00:00Z',
    correction_reason: null,
  }
  const virement = {
    id: selectedId,
    amount: '100000',
    state: 'approved',
    decisions: [],
    cancellation: null,
    allowed_actions: ['read'],
    current_confirmation: {
      id: 'confirmation-2',
      revision: 1,
      amount: '100000',
      transfer_date: '2026-10-27',
      note: null,
      actor_id: 'agent',
      recorded_at: '2026-10-27T10:00:00Z',
      correction_reason: null,
    },
    reversement: {
      required_amount: '100000',
      declared_amount: '100000',
      status: 'declared',
      current_declaration: declaration,
      allowed_actions: ['read', 'correct'],
    },
    activity_version: 9,
  }
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
  }
  const fetch = vi.fn((url, options = {}) => {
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
    if (path.endsWith(`/virement-requests/${selectedId}/`))
      return Promise.resolve(new Response(JSON.stringify(virement)))
    if (path.endsWith(`/virement-requests/${ownerId}/reversement/history/`))
      return Promise.resolve(new Response(JSON.stringify(empty)))
    if (
      path.endsWith(`/virement-requests/${ownerId}/reversement/corrections/`) &&
      options.method === 'POST'
    )
      return Promise.resolve(
        new Response(
          JSON.stringify({
            ...declaration,
            revision: 2,
            correction_reason: 'Date vérifiée.',
            activity_version: 10,
          }),
        ),
      )
    if (path.endsWith(`/activities/${activityId}/execution/`))
      return Promise.resolve(new Response(JSON.stringify(execution)))
    if (path.includes('/funding-requests'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            ...empty,
            pending: [],
            allowed_actions: [],
            activity_version: 0,
            approved_revision_id: null,
          }),
        ),
      )
    return Promise.resolve(new Response(JSON.stringify(empty)))
  })
  vi.stubGlobal('fetch', fetch)
  render(
    <App
      router={makeExecutionRouter(
        createMemoryHistory({
          initialEntries: [`/execution/activities/${activityId}`],
        }),
      )}
    />,
  )

  const dialog = within(
    await openAdministrativeDrawer(
      user,
      'Modifier le reversement',
      'Modifier le reversement effectué',
    ),
  )
  expect(dialog.getByText(/montant dépensé/i)).toHaveTextContent(
    '200 000 F CFA',
  )
  expect(fetch).toHaveBeenCalledWith(
    `/api/v1/activities/${activityId}/virement-requests/${ownerId}/reversement/history/`,
    expect.objectContaining({ method: 'GET' }),
  )
  await user.type(
    dialog.getByLabelText('Motif de la correction du reversement *'),
    'Date vérifiée.',
  )
  await user.click(dialog.getByLabelText(/montant exact a été reversé/))
  await user.click(
    dialog.getByRole('button', { name: 'Corriger le reversement' }),
  )
  await waitFor(() =>
    expect(fetch).toHaveBeenCalledWith(
      `/api/v1/activities/${activityId}/virement-requests/${ownerId}/reversement/corrections/`,
      expect.objectContaining({ method: 'POST' }),
    ),
  )
  await waitFor(() =>
    expect(
      screen.queryByRole('dialog', {
        name: 'Modifier le reversement effectué',
      }),
    ).not.toBeInTheDocument(),
  )
})

test('zero reversement displays settlement without a declaration form', async () => {
  const requestId = '44444444-4444-4444-8444-444444444444'
  const execution = detail({ started: true, completed: true })
  execution.virement_context = {
    disbursement_request_id: '33333333-3333-4333-8333-333333333333',
    amount: '100000',
    current_request_id: requestId,
    current_state: 'approved',
    can_submit: false,
    unavailable_reason: 'virement_exists',
  }
  const virement = {
    id: requestId,
    amount: '100000',
    state: 'approved',
    decisions: [],
    cancellation: null,
    allowed_actions: ['read', 'correct_confirmation'],
    current_confirmation: {
      id: 'confirmation-1',
      revision: 1,
      amount: '100000',
      transfer_date: '2026-10-27',
      note: null,
      actor_id: 'agent',
      recorded_at: '2026-10-27T10:00:00Z',
      correction_reason: null,
    },
    reversement: {
      required_amount: '0',
      declared_amount: '0',
      status: 'not_required',
      current_declaration: null,
      allowed_actions: ['read'],
    },
    activity_version: 8,
  }
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
  }
  vi.stubGlobal('fetch', (url) => {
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
    if (path.endsWith(`/virement-requests/${requestId}/`))
      return Promise.resolve(new Response(JSON.stringify(virement)))
    if (path.endsWith('/activities/activity-1/execution/'))
      return Promise.resolve(new Response(JSON.stringify(execution)))
    return Promise.resolve(new Response(JSON.stringify(empty)))
  })
  render(
    <App
      router={makeExecutionRouter(
        createMemoryHistory({
          initialEntries: ['/execution/activities/activity-1'],
        }),
      )}
    />,
  )
  const confirmationStep = (
    await screen.findByRole('button', { name: 'Modifier le virement' })
  ).closest('section')
  expect(confirmationStep).toHaveAttribute(
    'data-administrative-state',
    'complete',
  )
  expect(confirmationStep).toHaveTextContent('100 000 F CFA')
  expect(
    screen.queryByRole('button', { name: 'Enregistrer le reversement' }),
  ).not.toBeInTheDocument()
})

test('document permission denial hides attachment access and restoring it restores the link', () => {
  const request = { attachment: { name: 'preuve.pdf' }, decisions: [] }
  const { rerender } = render(
    <ReversementRequestReview
      request={request}
      detail={{ id: 'activity', permissions: [] }}
    />,
  )
  expect(
    screen.queryByRole('link', { name: 'Télécharger la pièce jointe' }),
  ).toBeNull()
  rerender(
    <ReversementRequestReview
      request={request}
      detail={{
        id: 'activity',
        permissions: ['document.read', 'document.download'],
      }}
    />,
  )
  expect(
    screen.getByRole('link', { name: 'Télécharger la pièce jointe' }),
  ).toBeVisible()
})
