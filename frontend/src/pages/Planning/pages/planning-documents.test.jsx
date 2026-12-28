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
} from './planning.test-support'

test('an Agent manages Activity documents without losing modal state', async () => {
  const user = userEvent.setup()
  const createObjectURL = vi.fn(() => 'blob:preview')
  const revokeObjectURL = vi.fn()
  const NativeURL = URL
  class PreviewURL extends NativeURL {}
  PreviewURL.createObjectURL = createObjectURL
  PreviewURL.revokeObjectURL = revokeObjectURL
  vi.stubGlobal('URL', PreviewURL)
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
  const approved = {
    name: 'Atelier approuvé',
    description: 'Version approuvée',
    planned_start: '2027-01-10',
    planned_end: '2027-04-10',
    allocation: '100000',
    tasks: [
      {
        id: 'operation-1',
        type_id: 'type-1',
        name: 'Préparer',
        description: 'Préparer la logistique complète.',
        allocation: '100000',
        weight: '100.00',
        position: 1,
        planned_start: '2027-01-10',
        planned_end: '2027-04-10',
        subtasks: [
          {
            id: 'subtask-1',
            name: 'Réserver la salle',
            description: 'Confirmer le lieu.',
            allocation: '100000',
            weight: '100.00',
            position: 1,
            planned_start: '2027-01-10',
            planned_end: '2027-02-10',
          },
        ],
      },
    ],
  }
  const activity = {
    id: 'activity-1',
    pta_id: 'pta-1',
    project_id: 'project-1',
    reference: 'ACT-000001',
    ...approved,
    state: 'approved',
    version: 4,
    current_revision_id: 'revision-1',
    approved_revision_id: 'revision-1',
    approved_allocation: '100000',
    approved,
    candidate: null,
    amendment: null,
    withdrawal: null,
    transfer: null,
    placement_year: 2027,
    execution_paused: false,
    tasks: approved.tasks,
    correction: null,
    agent_ids: ['agent'],
    allowed_actions: ['read'],
  }
  let documents = []
  let previewStatus = 200
  let withdrawalAttempts = 0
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
    if (path.endsWith('/documents/document-1/preview/'))
      return Promise.resolve(
        new Response(previewStatus === 200 ? 'png' : '{}', {
          status: previewStatus,
        }),
      )
    if (
      path.endsWith('/documents/document-conflict/withdrawal/') &&
      options.method === 'POST'
    ) {
      const body = JSON.parse(options.body)
      documents = documents.map((document) =>
        document.id === 'document-conflict'
          ? {
              ...document,
              withdrawal: {
                reason: body.reason,
                withdrawn_by_id: 'agent',
                withdrawn_at: '2027-01-02T12:30:00Z',
                replacement_document_id: null,
                replacement_document_name: null,
              },
              allowed_actions: [],
            }
          : document,
      )
      return Promise.resolve(
        new Response(JSON.stringify({ code: 'document_withdrawn' }), {
          status: 409,
          headers: { 'Content-Type': 'application/json' },
        }),
      )
    }
    if (
      path.endsWith('/documents/document-2/withdrawal/') &&
      options.method === 'POST'
    ) {
      withdrawalAttempts += 1
      if (withdrawalAttempts === 1)
        return Promise.resolve(
          new Response(JSON.stringify({ detail: 'Retrait indisponible.' }), {
            status: 500,
            headers: { 'Content-Type': 'application/json' },
          }),
        )
      const body = JSON.parse(options.body)
      documents = documents.map((document) =>
        document.id === 'document-2'
          ? {
              ...document,
              withdrawal: {
                reason: body.reason,
                withdrawn_by_id: 'agent',
                withdrawn_at: '2027-01-02T11:00:00Z',
                replacement_document_id: body.replacement_document_id,
                replacement_document_name: 'preuve.png',
              },
              allowed_actions: [],
            }
          : document,
      )
      return Promise.resolve(
        new Response(
          JSON.stringify(documents.find(({ id }) => id === 'document-2')),
          {
            status: 201,
            headers: { 'Content-Type': 'application/json' },
          },
        ),
      )
    }
    if (path.endsWith('/activities/activity-1/documents/?limit=60'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: 2,
            data: [
              {
                id: 'document-newest',
                activity_id: 'activity-1',
                name: 'autre-piece.png',
                media_type: 'image/png',
                size: 3,
                uploaded_by_id: 'agent',
                uploaded_at: '2027-01-02T12:00:00Z',
                withdrawal: null,
                allowed_actions: ['withdraw'],
              },
            ],
            next: '/api/v1/activities/activity-1/documents/?limit=60&cursor=candidate-next',
            previous: null,
          }),
        ),
      )
    if (
      path.endsWith(
        '/activities/activity-1/documents/?limit=60&cursor=candidate-next',
      )
    )
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: 2,
            data: documents.filter((document) => document.id === 'document-1'),
            next: null,
            previous: '/api/v1/activities/activity-1/documents/?limit=60',
          }),
        ),
      )
    if (path.endsWith('/activities/activity-1/documents/?cursor=older'))
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: documents.length,
            data: documents.filter((document) => document.id === 'document-2'),
            next: null,
            previous: '/api/v1/activities/activity-1/documents/',
          }),
        ),
      )
    if (path.endsWith('/activities/activity-1/documents/')) {
      if (options.method === 'POST') {
        documents = [
          {
            id: 'document-1',
            activity_id: 'activity-1',
            name: 'preuve.png',
            media_type: 'image/png',
            size: 3,
            uploaded_by_id: 'agent',
            uploaded_at: '2027-01-02T10:00:00Z',
            withdrawal: null,
            allowed_actions: ['withdraw'],
          },
          {
            id: 'document-2',
            activity_id: 'activity-1',
            name: 'preuve.pdf',
            media_type: 'application/pdf',
            size: 3,
            uploaded_by_id: 'agent',
            uploaded_at: '2027-01-02T09:00:00Z',
            withdrawal: null,
            allowed_actions: ['withdraw'],
          },
          {
            id: 'document-conflict',
            activity_id: 'activity-1',
            name: 'archive.pdf',
            media_type: 'application/pdf',
            size: 3,
            uploaded_by_id: 'agent',
            uploaded_at: '2027-01-01T09:00:00Z',
            withdrawal: null,
            allowed_actions: ['withdraw'],
          },
        ]
        return Promise.resolve(
          new Response(JSON.stringify(documents[0]), { status: 201 }),
        )
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({
            object: 'list',
            count: documents.length,
            data: documents,
            next: '/api/v1/activities/activity-1/documents/?cursor=older',
            previous: null,
          }),
        ),
      )
    }
    if (path.endsWith('/activities/activity-1/'))
      return Promise.resolve(new Response(JSON.stringify(activity)))
    if (path.includes('/activities/activity-1/revisions'))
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
      initialEntries: ['/execution/activities/activity-1'],
    }),
  )
  const accessKey = ['access', 'admin', 'users', {}]
  router.options.context.queryClient.setQueryData(accessKey, { items: [] })
  render(<App router={router} />)
  const activitySheet = await screen.findByRole('button', {
    name: 'Fiche récapitulative',
  })
  expect(activitySheet).toBeVisible()
  await user.click(
    screen.getByRole('link', { name: 'Pièces justificatives', exact: true }),
  )
  expect(await screen.findByText('Aucune pièce justificative')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Ajouter une pièce' }))
  await user.upload(
    screen.getByLabelText('Choisir un fichier PDF, JPEG ou PNG *'),
    new File(['png'], 'preuve.png', { type: 'image/png' }),
  )
  const online = vi.spyOn(window.navigator, 'onLine', 'get')
  online.mockReturnValue(false)
  fireEvent.submit(
    screen.getByRole('dialog').querySelector('button[type="submit"]').form,
  )
  expect(
    (
      await screen.findAllByText(
        'Connexion indisponible. Aucune action envoyée.',
      )
    )[0],
  ).toBeVisible()
  expect(
    fetch.mock.calls.filter(
      ([url, options]) =>
        String(url).endsWith('/activities/activity-1/documents/') &&
        options?.method === 'POST',
    ),
  ).toHaveLength(0)
  online.mockReturnValue(true)
  window.dispatchEvent(new Event('online'))
  await act(async () => Promise.resolve())
  expect(
    fetch.mock.calls.filter(
      ([url, options]) =>
        String(url).endsWith('/activities/activity-1/documents/') &&
        options?.method === 'POST',
    ),
  ).toHaveLength(0)
  fireEvent.submit(
    screen.getByRole('dialog').querySelector('button[type="submit"]').form,
  )
  await waitFor(() =>
    expect(
      screen.queryByRole('dialog', { name: 'Ajouter une pièce' }),
    ).not.toBeInTheDocument(),
  )
  const imageRow = (await screen.findByText('preuve.png')).closest('li')
  expect(
    within(imageRow).getByRole('button', { name: 'Télécharger' }),
  ).toBeVisible()
  const previewButton = within(imageRow).getByRole('button', {
    name: 'Aperçu de preuve.png',
  })
  online.mockReturnValue(false)
  await user.click(previewButton)
  let preview = screen.getByRole('dialog', { name: 'Aperçu - preuve.png' })
  expect(await within(preview).findByRole('alert')).toHaveTextContent(
    'Connexion indisponible',
  )
  expect(
    fetch.mock.calls.filter(([url]) => String(url).endsWith('/preview/')),
  ).toHaveLength(0)
  await user.click(
    within(preview).getAllByRole('button', { name: 'Fermer' })[0],
  )
  online.mockReturnValue(true)
  await user.click(previewButton)
  preview = screen.getByRole('dialog', { name: 'Aperçu - preuve.png' })
  expect(
    await within(preview).findByRole('img', { name: 'Aperçu de preuve.png' }),
  ).toHaveAttribute('src', 'blob:preview')
  expect(createObjectURL).toHaveBeenCalledOnce()
  expect(
    fetch.mock.calls.filter(([url]) => String(url).endsWith('/preview/')),
  ).toHaveLength(1)
  expect(
    within(preview).getByRole('button', { name: 'Télécharger' }),
  ).toBeVisible()
  await user.click(
    within(preview).getAllByRole('button', { name: 'Fermer' })[0],
  )
  expect(preview).not.toBeVisible()
  expect(revokeObjectURL).toHaveBeenCalledWith('blob:preview')
  await user.click(
    within(screen.getByRole('navigation', { name: 'Pagination' })).getByRole(
      'button',
      { name: 'Suivant' },
    ),
  )
  await waitFor(() => expect(screen.queryByText('preuve.png')).toBeNull())
  const pdfRow = screen.getByText('preuve.pdf').closest('li')
  expect(within(pdfRow).queryByRole('button', { name: /Aperçu/ })).toBeNull()
  expect(fetch).toHaveBeenCalledWith(
    '/api/v1/activities/activity-1/documents/',
    expect.objectContaining({
      method: 'POST',
      body: expect.any(File),
      headers: expect.objectContaining({
        'Content-Type': 'image/png',
        'X-File-Name': 'preuve.png',
      }),
    }),
  )
  await user.click(
    within(pdfRow).getByRole('button', { name: 'Retirer la pièce' }),
  )
  const withdrawalDialog = screen.getByRole('dialog', {
    name: 'Retirer la pièce',
  })
  await user.type(
    within(withdrawalDialog).getByLabelText('Motif du retrait *'),
    'Pièce incorrecte.',
  )
  documents = documents.map((document) =>
    document.id === 'document-2'
      ? { ...document, name: 'preuve-actualisée.pdf' }
      : document,
  )
  const currentDocumentPage = router.options.context.queryClient
    .getQueryCache()
    .getAll()
    .find(
      (query) =>
        query.queryKey.at(-1) === 'older' &&
        query.state.data?.data?.some(
          (document) => document.id === 'document-2',
        ),
    )
  act(() => {
    router.options.context.queryClient.setQueryData(
      currentDocumentPage.queryKey,
      (page) => ({
        ...page,
        data: page.data.map((document) =>
          document.id === 'document-2'
            ? { ...document, name: 'preuve-actualisée.pdf' }
            : document,
        ),
      }),
    )
  })
  expect(
    await within(withdrawalDialog).findByRole('heading', {
      name: 'Retirer la pièce - preuve-actualisée.pdf',
    }),
  ).toBeVisible()
  expect(
    within(withdrawalDialog).getByLabelText('Motif du retrait *'),
  ).toHaveValue('Pièce incorrecte.')
  expect(
    within(withdrawalDialog).queryByRole('option', { name: 'preuve.png' }),
  ).toBeNull()
  await user.click(
    within(withdrawalDialog).getByRole('button', { name: 'Suivant' }),
  )
  await user.click(within(withdrawalDialog).getByLabelText('Pièce corrigée'))
  await user.click(await screen.findByRole('option', { name: 'preuve.png' }))
  act(() => {
    router.options.context.queryClient.setQueryData(
      currentDocumentPage.queryKey,
      (page) => ({
        ...page,
        data: page.data.map((document) =>
          document.id === 'document-2'
            ? { ...document, name: 'preuve-vérifiée.pdf' }
            : document,
        ),
      }),
    )
  })
  expect(
    await within(withdrawalDialog).findByRole('heading', {
      name: 'Retirer la pièce - preuve-vérifiée.pdf',
    }),
  ).toBeVisible()
  expect(
    within(withdrawalDialog).getByLabelText('Pièce corrigée'),
  ).toHaveTextContent('preuve.png')
  online.mockReturnValue(false)
  await user.click(
    within(withdrawalDialog).getByRole('button', { name: 'Retirer' }),
  )
  expect(
    fetch.mock.calls.filter(([url]) =>
      String(url).endsWith('/documents/document-2/withdrawal/'),
    ),
  ).toHaveLength(0)
  online.mockReturnValue(true)
  window.dispatchEvent(new Event('online'))
  await user.click(
    within(withdrawalDialog).getByRole('button', { name: 'Retirer' }),
  )
  expect(await within(withdrawalDialog).findByRole('alert')).toHaveTextContent(
    'Vérification refusée. Vérifiez les informations saisies.',
  )
  expect(
    within(withdrawalDialog).getByLabelText('Motif du retrait *'),
  ).toHaveValue('Pièce incorrecte.')
  await user.click(
    within(withdrawalDialog).getByRole('button', { name: 'Retirer' }),
  )
  const withdrawnStatus = await screen.findByText(/Pièce retirée/)
  const withdrawnRow = withdrawnStatus.closest('li')
  await waitFor(() =>
    expect(
      screen.getByRole('heading', { name: 'Pièces justificatives' }),
    ).toHaveFocus(),
  )
  expect(
    within(withdrawnRow).queryByRole('link', { name: 'Télécharger' }),
  ).toBeNull()
  expect(
    within(withdrawnRow).queryByRole('button', { name: /Aperçu/ }),
  ).toBeNull()
  expect(withdrawnRow).toHaveTextContent('Pièce incorrecte.')
  expect(withdrawnRow).toHaveTextContent('Remplacée par preuve.png')
  expect(fetch).toHaveBeenCalledWith(
    '/api/v1/activities/activity-1/documents/document-2/withdrawal/',
    expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({
        reason: 'Pièce incorrecte.',
        replacement_document_id: 'document-1',
      }),
    }),
  )
  expect(
    screen.queryByRole('dialog', { name: 'Retirer la pièce' }),
  ).not.toBeInTheDocument()
  await user.click(
    within(screen.getByRole('navigation', { name: 'Pagination' })).getByRole(
      'button',
      { name: 'Précédent' },
    ),
  )
  const reconciledRow = (await screen.findByText('archive.pdf')).closest('li')
  await user.click(
    within(reconciledRow).getByRole('button', { name: 'Retirer la pièce' }),
  )
  const conflictDialog = screen.getByRole('dialog', {
    name: 'Retirer la pièce',
  })
  await user.type(
    within(conflictDialog).getByLabelText('Motif du retrait *'),
    'Retrait déjà enregistré.',
  )
  await user.click(
    within(conflictDialog).getByRole('button', { name: 'Retirer' }),
  )
  await waitFor(() =>
    expect(
      screen.queryByRole('dialog', { name: 'Retirer la pièce' }),
    ).not.toBeInTheDocument(),
  )
  expect(reconciledRow).toHaveTextContent('Retrait déjà enregistré.')
  expect(fetch).toHaveBeenCalledWith(
    '/api/v1/activities/activity-1/documents/document-conflict/withdrawal/',
    expect.objectContaining({ method: 'POST' }),
  )
  expect(
    screen.getByRole('heading', { name: 'Pièces justificatives' }),
  ).toHaveFocus()
})
