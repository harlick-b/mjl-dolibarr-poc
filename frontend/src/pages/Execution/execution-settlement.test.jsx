import {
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

test('Agent declares the fixed approved virement amount without retyping it', async () => {
  const user = userEvent.setup()
  const requestId = '44444444-4444-4444-8444-444444444444'
  const execution = detail({ started: true, completed: true })
  execution.virement_context = {
    disbursement_request_id: '33333333-3333-4333-8333-333333333333',
    amount: '100000',
    current_request_id: requestId,
    current_state: 'approved',
    can_submit: false,
    unavailable_reason: 'virement_exists',
    confirmation_revision: null,
  }
  let virement = {
    id: requestId,
    activity_id: 'activity-1',
    amount: '100000',
    state: 'approved',
    decisions: [],
    cancellation: null,
    allowed_actions: ['read', 'declare_confirmation'],
    current_confirmation: null,
    activity_version: 7,
  }
  let confirmations = []
  let confirmationAttempts = 0
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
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
    if (
      path.endsWith(
        `/virement-requests/${requestId}/confirmation/corrections/`,
      ) &&
      options.method === 'POST'
    ) {
      const body = JSON.parse(options.body)
      const revision = confirmations.length + 1
      const corrected = {
        id: `confirmation-${revision}`,
        revision,
        amount: '100000',
        transfer_date: body.transfer_date,
        note: body.note,
        actor_id: 'agent',
        actor_name: 'Yoann Agent',
        recorded_at: `2026-10-29T1${revision}:00:00Z`,
        correction_reason: body.reason,
      }
      confirmations = [corrected, ...confirmations]
      virement = {
        ...virement,
        current_confirmation: corrected,
        activity_version: 7 + revision,
      }
      execution.version = 7 + revision
      return Promise.resolve(new Response(JSON.stringify(corrected)))
    }
    if (
      path.endsWith(`/virement-requests/${requestId}/confirmation/`) &&
      options.method === 'POST'
    ) {
      confirmationAttempts += 1
      if (confirmationAttempts === 1)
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
        id: 'confirmation-1',
        revision: 1,
        amount: '100000',
        transfer_date: body.transfer_date,
        note: body.note,
        actor_id: 'agent',
        actor_name: 'Yoann Agent',
        recorded_at: '2026-10-29T10:00:00Z',
        correction_reason: null,
      }
      confirmations = [declared]
      virement = {
        ...virement,
        current_confirmation: declared,
        allowed_actions: ['read', 'correct_confirmation'],
        activity_version: 8,
      }
      execution.version = 8
      return Promise.resolve(
        new Response(JSON.stringify(virement.current_confirmation)),
      )
    }
    if (path.endsWith(`/virement-requests/${requestId}/confirmation/history/`))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            ...empty,
            count: confirmations.length,
            data: confirmations,
          }),
        ),
      )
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
  const virementDialog = within(
    await openAdministrativeDrawer(
      user,
      'Enregistrer le virement',
      'Confirmer le virement effectué',
    ),
  )
  expect(await virementDialog.findByText('Former les équipes')).toBeVisible()
  expect(
    virementDialog.getByLabelText('Montant réellement viré (F CFA)'),
  ).toHaveValue('100 000')
  expect(
    virementDialog.getByLabelText('Montant réellement viré (F CFA)'),
  ).toHaveAttribute('readonly')
  await user.click(
    virementDialog.getByRole('button', {
      name: /Date effective du virement/,
    }),
  )
  fireEvent.change(
    virementDialog.getByLabelText('Date effective du virement'),
    {
      target: { value: '2026-10-28' },
    },
  )
  await user.type(
    virementDialog.getByLabelText(/Référence ou commentaire/),
    'TEST-001',
  )
  await user.click(virementDialog.getByLabelText(/Je confirme que ce montant/))
  await user.click(
    virementDialog.getByRole('button', {
      name: 'Confirmer la déclaration',
    }),
  )
  await waitFor(() =>
    expect(
      virementDialog.getByRole('button', {
        name: 'Confirmer la déclaration',
      }),
    ).toBeEnabled(),
  )
  expect(await virementDialog.findByRole('alert')).toHaveTextContent(
    'Vérification refusée. Vérifiez les informations saisies.',
  )
  expect(
    screen.getByRole('dialog', { name: 'Confirmer le virement effectué' }),
  ).toBeVisible()
  expect(
    virementDialog.getByRole('button', {
      name: 'Date effective du virement : 28 octobre 2026',
    }),
  ).toBeVisible()
  expect(virementDialog.getByLabelText(/Référence ou commentaire/)).toHaveValue(
    'TEST-001',
  )
  await user.click(
    virementDialog.getByRole('button', {
      name: 'Confirmer la déclaration',
    }),
  )
  expect(fetch).toHaveBeenCalledWith(
    `/api/v1/activities/activity-1/virement-requests/${requestId}/confirmation/`,
    expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({
        expected_version: 7,
        transfer_date: '2026-10-28',
        note: 'TEST-001',
      }),
    }),
  )
  let virementPanel = within(
    await openAdministrativeDrawer(
      user,
      'Modifier le virement',
      'Modifier le virement effectué',
    ),
  )
  await virementPanel.findByRole('button', {
    name: 'Corriger la déclaration',
  })
  await user.click(
    virementPanel.getByRole('button', { name: /Date effective du virement/ }),
  )
  fireEvent.change(screen.getByLabelText('Date effective du virement'), {
    target: { value: '2026-10-27' },
  })
  await user.clear(virementPanel.getByLabelText(/Référence ou commentaire/))
  await user.type(
    virementPanel.getByLabelText(/Référence ou commentaire/),
    'TEST-002',
  )
  await user.type(
    virementPanel.getByLabelText('Motif de la correction *'),
    'Première correction.',
  )
  await user.click(virementPanel.getByLabelText(/Je confirme que ce montant/))
  await user.click(
    virementPanel.getByRole('button', { name: 'Corriger la déclaration' }),
  )
  await waitFor(() =>
    expect(
      screen.queryByRole('dialog', { name: 'Modifier le virement effectué' }),
    ).not.toBeInTheDocument(),
  )
  virementPanel = within(
    await openAdministrativeDrawer(
      user,
      'Modifier le virement',
      'Modifier le virement effectué',
    ),
  )
  expect(
    virementPanel.getByRole('button', {
      name: 'Date effective du virement : 27 octobre 2026',
    }),
  ).toBeVisible()
  await user.type(
    virementPanel.getByLabelText('Motif de la correction *'),
    'Deuxième correction.',
  )
  await user.clear(virementPanel.getByLabelText(/Référence ou commentaire/))
  await user.type(
    virementPanel.getByLabelText(/Référence ou commentaire/),
    'TEST-003',
  )
  await user.click(virementPanel.getByLabelText(/Je confirme que ce montant/))
  await user.click(
    virementPanel.getByRole('button', { name: 'Corriger la déclaration' }),
  )
  await waitFor(() =>
    expect(
      screen.queryByRole('dialog', { name: 'Modifier le virement effectué' }),
    ).not.toBeInTheDocument(),
  )
  virementPanel = within(
    await openAdministrativeDrawer(
      user,
      'Modifier le virement',
      'Modifier le virement effectué',
    ),
  )
  const recordedTransfer = within(
    await virementPanel.findByRole('region', { name: 'Virement enregistré' }),
  )
  expect(recordedTransfer.getByText(/100.*000 F CFA/)).toBeVisible()
  expect(recordedTransfer.getByText('27 octobre 2026')).toBeVisible()
  expect(recordedTransfer.getByText('TEST-003')).toBeVisible()
  expect(
    virementPanel.queryByText(/Historique des déclarations/),
  ).not.toBeInTheDocument()
  expect(virementPanel.queryByText(/^Version /)).not.toBeInTheDocument()
}, 15000)
