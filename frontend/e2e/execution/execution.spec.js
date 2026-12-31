import { expect, test } from '@playwright/test'
import { executionFixture, planningFixture } from '../support/execution-fixture'

// Controlled API scenarios; service-worker/offline caching is covered separately.
test.use({ serviceWorkers: 'block' })

const emptyCollection = {
  object: 'list',
  count: 0,
  data: [],
  next: null,
  previous: null,
}
const emptyFunding = { ...emptyCollection, pending: [], allowed_actions: [] }

test('PTA-7A Agent submits the zero-spending path without payment controls', async ({
  page,
}) => {
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
  }
  let declarations = empty
  let mutations = 0
  const detail = {
    id: 'activity-zero',
    pta_id: 'pta-1',
    project_id: 'project-1',
    project_name: 'Justice des mineurs',
    partner_name: 'UNICEF',
    pta_name: 'PTA 2026',
    approved_revision_number: 1,
    agents: ['Agent de test'],
    reference: 'ACT-000100',
    name: 'Activité réalisée sans dépense',
    planned_start: '2026-10-01',
    planned_end: '2026-10-30',
    approved_allocation: '100000',
    approved_revision_id: '11111111-1111-4111-8111-111111111111',
    version: 7,
    state: 'approved',
    closure: null,
    closure_blockers: ['zero_spending_not_approved'],
    execution_paused: false,
    pause_reason: null,
    mutation_unavailable_reason: null,
    completed_operations: 1,
    operation_count: 1,
    works_completed: true,
    spending_total: '0',
    virement_context: {
      disbursement_request_id: null,
      amount: null,
      current_request_id: null,
      current_state: null,
      can_submit: false,
      unavailable_reason: 'disbursement_required',
    },
    allowed_actions: ['read'],
    operations: [
      {
        id: 'operation-1',
        type_id: 'type-1',
        type_label: 'Formation',
        name: 'Réaliser la formation',
        approved_allocation: '100000',
        position: 1,
        execution_started_at: '2026-10-01T09:00:00Z',
        execution_completed: true,
        actual_spent: '0',
        execution_observation: 'Moyens propres utilisés.',
        variance: '-100000',
        allowed_actions: ['record'],
      },
    ],
  }
  await page.route('**/api/v1/**', async (route) => {
    const request = route.request()
    const path = new URL(route.request().url()).pathname
    if (path === '/api/v1/auth/session')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'csrf',
          user: {
            id: 'agent',
            email: 'user@example.test',
            role: 'AGENT_SAISIE',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        },
      })
    if (
      path.endsWith('/zero-spending-declarations/') &&
      request.method() === 'POST'
    ) {
      mutations += 1
      const body = request.postDataJSON()
      declarations = {
        ...empty,
        count: 1,
        data: [
          {
            id: 'zero-1',
            activity_id: detail.id,
            approved_revision_id: detail.approved_revision_id,
            snapshot: { total: '0', operations: [] },
            reason: body.reason,
            state: 'submitted',
            submitter_id: 'agent',
            submitted_at: '2026-11-03T10:00:00Z',
            decisions: [],
            allowed_actions: ['read'],
          },
        ],
      }
      return route.fulfill({
        json: { ...declarations.data[0], activity_version: 8 },
      })
    }
    if (path.endsWith('/zero-spending-declarations/'))
      return route.fulfill({ json: declarations })
    if (path.endsWith('/activities/activity-zero/execution'))
      return route.fulfill({ json: detail })
    if (
      path.endsWith('/execution/history/') ||
      path.endsWith('/disbursement-requests/') ||
      path.endsWith('/virement-requests/')
    )
      return route.fulfill({ json: empty })
    if (path.endsWith('/funding-requests/'))
      return route.fulfill({ json: emptyFunding })
    if (
      new URL(route.request().url()).pathname.endsWith(
        '/zero-spending-declarations/',
      )
    )
      return route.fulfill({ json: emptyCollection })
    return route.fulfill({ status: 404, json: {} })
  })
  await page.goto('/execution/activities/activity-zero')
  await expect(
    page.getByRole('heading', { name: 'Déclaration de dépense nulle' }),
  ).toBeVisible()
  await expect(page.getByText('Autorisation de décaissement')).toHaveCount(0)
  await page.screenshot({
    path: '/tmp/mjl-tailwind-execution-desktop.png',
    fullPage: true,
  })
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(page.getByLabel('Motif de l’absence de dépense')).toBeVisible()
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true)
  await page.screenshot({
    path: '/tmp/mjl-tailwind-execution-mobile.png',
    fullPage: true,
  })

  await page.getByLabel('Motif de l’absence de dépense').fill('Moyens propres.')
  await page.context().setOffline(true)
  await expect(
    page.getByRole('heading', { name: 'Connexion indisponible' }),
  ).toBeVisible()
  expect(mutations).toBe(0)
  await page.context().setOffline(false)
  await page.reload()
  await page.getByLabel('Motif de l’absence de dépense').fill('Moyens propres.')
  await page.getByRole('button', { name: 'Soumettre la déclaration' }).click()
  await expect(page.getByText('Motif : Moyens propres.')).toBeVisible()
  expect(mutations).toBe(1)
})

test('PTA-3F eligible Agent closes and keeps terminal evidence', async ({
  page,
}) => {
  let closed = false
  let closureMutations = 0
  let role = 'AGENT_SAISIE'
  const empty = {
    object: 'list',
    count: 0,
    data: [],
    next: null,
    previous: null,
  }
  const detail = () => ({
    id: 'activity-close',
    pta_id: 'pta-1',
    project_id: 'project-1',
    project_name: 'Justice des mineurs',
    partner_name: 'UNICEF',
    pta_name: 'PTA 2026',
    approved_revision_number: 1,
    agents: ['Agent de test'],
    reference: 'ACT-000099',
    name: 'Activité prête à clôturer',
    planned_start: '2026-10-01',
    planned_end: '2026-10-30',
    approved_allocation: '100000',
    approved_revision_id: '11111111-1111-4111-8111-111111111111',
    version: closed ? 13 : 12,
    state: closed ? 'closed' : 'approved',
    closure: closed
      ? { closed_by_id: 'agent', closed_at: '2026-10-30T15:00:00Z' }
      : null,
    closure_blockers: [],
    execution_paused: closed,
    pause_reason: closed ? 'activity_closed' : null,
    mutation_unavailable_reason: closed ? 'activity_closed' : null,
    completed_tasks: 1,
    task_count: 1,
    works_completed: true,
    spending_total: '100000',
    realization_status: 'validated',
    progress: '100.00',
    disbursement_can_submit: false,
    disbursement_remaining_amount: '0',
    required_reversement: '0',
    virement_context: {
      disbursement_request_id: 'disbursement-1',
      amount: '100000',
      current_request_id: 'virement-1',
      current_state: 'approved',
      authorized_amount: '100000',
      transferred_amount: '100000',
      can_submit: false,
      unavailable_reason: 'virement_exists',
    },
    allowed_actions: closed ? ['read'] : ['read', 'close'],
    tasks: [
      {
        id: 'operation-1',
        type_id: 'type-1',
        type_label: 'Formation',
        name: 'Réaliser la formation',
        approved_allocation: '100000',
        position: 1,
        execution_started_at: '2026-10-01T09:00:00Z',
        execution_completed: true,
        weight: '100.00',
        progress: '100.00',
        subtasks: [],
        actual_spent: '100000',
        execution_observation: 'Terminée.',
        variance: '0',
        allowed_actions: [],
      },
    ],
  })
  const decisions = [
    {
      id: 'review-1',
      stage: 'supervisor',
      outcome: 'prevalidated',
      decided_at: '2026-10-29T09:00:00Z',
      reason: null,
    },
    {
      id: 'review-2',
      stage: 'validator',
      outcome: 'approved',
      decided_at: '2026-10-29T10:00:00Z',
      reason: null,
    },
  ]
  const disbursement = {
    id: 'disbursement-1',
    activity_id: 'activity-close',
    approved_revision_id: detail().approved_revision_id,
    amount: '100000',
    state: 'approved',
    submitted_at: '2026-10-28T09:00:00Z',
    submitter_id: 'agent',
    observation: 'Session terminée.',
    decisions,
    cancellation: null,
    allowed_actions: ['read'],
  }
  const virement = {
    ...disbursement,
    id: 'virement-1',
    disbursement_request_id: disbursement.id,
    submitted_at: '2026-10-29T11:00:00Z',
    decisions: decisions.map((decision, index) => ({
      ...decision,
      id: `virement-review-${index}`,
      decided_at: `2026-10-30T${index === 0 ? '09' : '10'}:00:00Z`,
    })),
    current_confirmation: {
      id: 'confirmation-1',
      amount: '100000',
      revision: 1,
      transfer_date: '2026-10-30',
      note: 'BANQUE-001',
      recorded_at: '2026-10-30T12:00:00Z',
      actor_id: 'agent',
      actor_name: 'Agent de test',
      correction_reason: null,
    },
  }
  await page.route('**/api/v1/**', async (route) => {
    const request = route.request()
    const path = new URL(route.request().url()).pathname
    if (path === '/api/v1/auth/session')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'csrf',
          user: {
            id: role === 'AGENT_SAISIE' ? 'agent' : 'reviewer',
            email: 'actor@example.test',
            role,
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        },
      })
    if (
      path === '/api/v1/activities/activity-close/closure/' &&
      request.method() === 'POST'
    ) {
      closureMutations += 1
      expect(request.postDataJSON()).toEqual({ expected_version: 12 })
      closed = true
      return route.fulfill({ json: detail() })
    }
    if (path.endsWith('/activities/activity-close/execution/'))
      return route.fulfill({ json: detail() })
    if (path === '/api/v1/activities/activity-close/')
      return route.fulfill({ json: planningFixture(detail()) })
    if (
      path === '/api/v1/activities/activity-close/virement-requests/virement-1/'
    )
      return route.fulfill({
        json: { ...virement, activity_version: detail().version },
      })
    if (path === '/api/v1/activities/activity-close/disbursement-requests/')
      return route.fulfill({
        json: { ...empty, count: 1, data: [disbursement] },
      })
    if (path === '/api/v1/activities/activity-close/virement-requests/')
      return route.fulfill({ json: { ...empty, count: 1, data: [virement] } })
    if (
      path === '/api/v1/notifications/' ||
      path.endsWith('/reversement-requests/') ||
      path.endsWith('/execution/history/')
    )
      return route.fulfill({ json: empty })
    if (path.endsWith('/funding-requests/'))
      return route.fulfill({ json: emptyFunding })
    if (
      new URL(route.request().url()).pathname.endsWith(
        '/zero-spending-declarations/',
      )
    )
      return route.fulfill({ json: emptyCollection })
    return route.fulfill({ status: 404, json: {} })
  })
  await page.goto('/execution/activities/activity-close')
  await page.getByRole('link', { name: 'Finance' }).click()
  const closureOpener = page.getByRole('button', {
    name: 'Clôturer l’activité',
  })
  await expect(closureOpener).toBeVisible()
  expect(closureMutations).toBe(0)
  await closureOpener.click()
  let closureDialog = page.getByRole('dialog', {
    name: 'Clôturer l’activité',
  })
  await expect(
    closureDialog.getByText('Activité prête à clôturer'),
  ).toBeVisible()
  await expect(closureDialog.getByText(/100.*000 F CFA/)).toBeVisible()
  await page.setViewportSize({ width: 390, height: 844 })
  const closureBox = await closureDialog.boundingBox()
  expect(closureBox).not.toBeNull()
  expect(closureBox.x).toBeGreaterThanOrEqual(0)
  expect(closureBox.x + closureBox.width).toBeLessThanOrEqual(390)
  await page.keyboard.press('Escape')
  await expect(closureDialog).toBeHidden()
  await expect(closureOpener).toBeFocused()
  await closureOpener.click()
  closureDialog = page.getByRole('dialog', { name: 'Clôturer l’activité' })
  await closureDialog
    .getByLabel(/Je confirme que l’Activité est entièrement réalisée/)
    .check()
  await closureDialog
    .getByRole('button', { name: 'Confirmer la clôture' })
    .click()
  const completedClosure = page
    .locator('section[data-administrative-state="complete"]')
    .filter({ hasText: 'Clôture de l’activité' })
  await expect(completedClosure).toBeVisible()
  await expect(
    page.getByRole('button', { name: 'Clôturer l’activité' }),
  ).toHaveCount(0)
  expect(closureMutations).toBe(1)
  role = 'AGENT_VERIFICATEUR'
  await page.reload()
  await page.getByRole('link', { name: 'Finance' }).click()
  await expect(
    page
      .locator('section[data-administrative-state="complete"]')
      .filter({ hasText: 'Clôture de l’activité' }),
  ).toBeVisible()
  await expect(
    page.getByRole('button', { name: 'Clôturer l’activité' }),
  ).toHaveCount(0)
  expect(closureMutations).toBe(1)
})

test('Agent records Task progress, completion and a reasoned spending correction', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 })
  let current = executionFixture()
  const writes = []
  const unexpected = []
  const taskId = current.tasks[0].id
  await page.route('**/api/v1/**', async (route) => {
    const request = route.request()
    const path = new URL(request.url()).pathname
    if (path === '/api/v1/auth/session' && request.method() === 'GET')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'csrf',
          user: {
            id: 'agent',
            email: 'agent@example.test',
            role: 'AGENT_SAISIE',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        },
      })
    if (
      path === `/api/v1/activities/activity-1/tasks/${taskId}/execution/` &&
      request.method() === 'PATCH'
    ) {
      const body = request.postDataJSON()
      writes.push(body)
      const task = {
        ...current.tasks[0],
        progress: `${body.progress}.00`,
        execution_started_at: '2026-10-28T09:00:00Z',
        execution_completed: body.execution_completed,
        actual_spent: body.actual_spent,
        execution_observation: body.execution_observation,
        variance: String(Number(body.actual_spent) - 100000),
      }
      current = {
        ...current,
        version: current.version + 1,
        tasks: [task],
        progress: task.progress,
        spending_total: task.actual_spent,
        works_completed: task.execution_completed,
        completed_tasks: task.execution_completed ? 1 : 0,
        realization_status: task.execution_completed
          ? 'completed_pending_validation'
          : 'in_progress',
        closure_blockers: task.execution_completed
          ? ['disbursement_not_approved']
          : ['execution_incomplete'],
        disbursement_can_submit: task.execution_completed,
        disbursement_remaining_amount: task.execution_completed
          ? task.actual_spent
          : null,
      }
      return route.fulfill({ json: current })
    }
    if (request.method() === 'GET') {
      if (path === '/api/v1/activities/activity-1/')
        return route.fulfill({ json: planningFixture(current) })
      if (path === '/api/v1/activities/activity-1/execution/')
        return route.fulfill({ json: current })
      if (path === '/api/v1/activities/activity-1/funding-requests/')
        return route.fulfill({ json: emptyFunding })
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
        ].includes(path)
      )
        return route.fulfill({ json: emptyCollection })
    }
    unexpected.push(`${request.method()} ${path}`)
    return route.fulfill({ status: 404, json: {} })
  })
  await page.goto('/execution/activities/activity-1')
  await expect(
    page.getByRole('heading', { name: 'Former les équipes' }),
  ).toBeVisible()
  await page
    .getByRole('navigation', { name: 'Rubriques de l’activité' })
    .getByRole('link', { name: 'Réalisation', exact: true })
    .click()
  const row = page.getByRole('row').filter({ hasText: 'Préparer la session' })
  await row
    .getByRole('button', { name: 'Renseigner Préparer la session' })
    .click()
  const dialog = page.getByRole('dialog', { name: 'Préparer la session' })
  await dialog.getByLabel('Avancement physique (%)').fill('40')
  await dialog.getByLabel('Dépense enregistrée (F CFA)').fill('40000')
  await dialog
    .getByRole('textbox', { name: 'Observation', exact: true })
    .fill('Préparation en cours.')
  await dialog.getByRole('button', { name: 'Enregistrer', exact: true }).click()
  await expect(dialog).toHaveCount(0)
  await expect(row).toContainText('40 %')
  await expect(row).toContainText('40 000 F CFA')

  await row
    .getByRole('button', {
      name: 'Modifier la réalisation Préparer la session',
    })
    .click()
  await expect(dialog.getByLabel('Avancement physique (%)')).toHaveValue('40')
  await expect(dialog.getByLabel('Dépense enregistrée (F CFA)')).toHaveValue(
    /^40[\s\u202f]?000$/,
  )
  await dialog.getByLabel('Avancement physique (%)').fill('100')
  await dialog.getByLabel('Dépense enregistrée (F CFA)').focus()
  await dialog
    .getByLabel('Dépense enregistrée (F CFA)')
    .press('ControlOrMeta+A')
  await dialog
    .getByLabel('Dépense enregistrée (F CFA)')
    .pressSequentially('100000')
  await dialog
    .getByRole('textbox', { name: 'Observation', exact: true })
    .fill('Session terminée.')
  await dialog
    .getByLabel('Motif de la correction *')
    .fill('Travaux et paiements finalisés.')
  await dialog.getByRole('button', { name: 'Enregistrer', exact: true }).click()
  await expect(dialog).toHaveCount(0)
  await expect(row).toContainText('100 %')
  await expect(row).toContainText('100 000 F CFA')

  await row
    .getByRole('button', {
      name: 'Modifier la réalisation Préparer la session',
    })
    .click()
  await dialog.getByLabel('Dépense enregistrée (F CFA)').focus()
  await dialog
    .getByLabel('Dépense enregistrée (F CFA)')
    .press('ControlOrMeta+A')
  await dialog
    .getByLabel('Dépense enregistrée (F CFA)')
    .pressSequentially('90000')
  await dialog
    .getByLabel('Motif de la correction *')
    .fill('Facture corrigée après vérification.')
  await dialog.getByRole('button', { name: 'Enregistrer', exact: true }).click()
  await expect(dialog).toHaveCount(0)
  await expect(row).toContainText('90 000 F CFA')
  await expect(row).toContainText('100 %')
  await row
    .getByRole('button', {
      name: 'Modifier la réalisation Préparer la session',
    })
    .click()
  await expect(dialog.getByLabel('Dépense enregistrée (F CFA)')).toHaveValue(
    /^90[\s\u202f]?000$/,
  )
  await expect(dialog.getByLabel('Avancement physique (%)')).toHaveValue('100')
  await expect(
    dialog.getByRole('textbox', { name: 'Observation', exact: true }),
  ).toHaveValue('Session terminée.')
  expect(writes).toEqual([
    expect.objectContaining({
      action: 'record',
      expected_version: 5,
      progress: '40',
      actual_spent: '40000',
      execution_completed: false,
    }),
    expect.objectContaining({
      action: 'record',
      expected_version: 6,
      progress: '100',
      actual_spent: '100000',
      execution_completed: true,
      correction_reason: 'Travaux et paiements finalisés.',
    }),
    expect.objectContaining({
      action: 'record',
      expected_version: 7,
      progress: '100',
      actual_spent: '90000',
      execution_completed: true,
      correction_reason: 'Facture corrigée après vérification.',
    }),
  ])
  await page.context().setOffline(true)
  await expect(
    page.getByRole('heading', { name: 'Connexion indisponible' }),
  ).toBeVisible()
  await page.context().setOffline(false)
  await expect(
    page.getByRole('heading', { name: 'Former les équipes' }),
  ).toBeVisible()
  expect(writes).toHaveLength(3)
  expect(unexpected).toEqual([])
})

test('reviewer sees pause, resume and paginated history without mutation controls', async ({
  page,
}) => {
  let paused = true
  await page.route('**/api/v1/**', async (route) => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.pathname === '/api/v1/auth/session')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'csrf',
          user: {
            id: 'reviewer',
            email: 'user@example.test',
            role: 'AGENT_VERIFICATEUR',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        },
      })
    if (url.pathname.endsWith('/execution/history/')) {
      const second = Boolean(url.searchParams.get('cursor'))
      return route.fulfill({
        json: {
          object: 'list',
          count: 2,
          data: [
            {
              id: second ? 'older' : 'newer',
              action: 'operation.execution_started',
              actor_id: 'agent',
              occurred_at: second
                ? '2026-10-27T09:00:00Z'
                : '2026-10-28T09:00:00Z',
              operation_id: 'operation-1',
              approved_revision_id: 'revision-1',
              approved_allocation: '100000',
              before: {},
              after: {},
              correction_reason: null,
            },
          ],
          next: second
            ? null
            : 'http://127.0.0.1:4173/api/v1/activities/activity-1/execution/history/?cursor=older',
          previous: second
            ? 'http://127.0.0.1:4173/api/v1/activities/activity-1/execution/history/'
            : null,
        },
      })
    }
    if (url.pathname.endsWith('/disbursement-requests/'))
      return route.fulfill({
        json: {
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        },
      })
    if (url.pathname.endsWith('/virement-requests'))
      return route.fulfill({
        json: {
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        },
      })
    if (url.pathname.endsWith('/activities/activity-1/execution'))
      return route.fulfill({
        json: {
          id: 'activity-1',
          pta_id: 'pta-1',
          project_id: 'project-1',
          project_name: 'Justice des mineurs',
          partner_name: 'UNICEF',
          pta_name: 'PTA 2026',
          approved_revision_number: 1,
          agents: ['Agent de test'],
          reference: 'ACT-000001',
          name: 'Former les équipes',
          planned_start: '2026-10-28',
          planned_end: '2026-12-31',
          approved_allocation: '100000',
          approved_revision_id: 'revision-1',
          version: 5,
          execution_paused: paused,
          pause_reason: paused ? 'amendment_pending' : null,
          mutation_unavailable_reason: paused
            ? 'amendment_pending'
            : 'reviewer_read_only',
          completed_operations: 0,
          operation_count: 1,
          works_completed: false,
          spending_total: null,
          virement_context: {
            disbursement_request_id: null,
            amount: null,
            current_request_id: null,
            current_state: null,
            can_submit: false,
            unavailable_reason: 'disbursement_required',
          },
          allowed_actions: ['read'],
          operations: [
            {
              id: 'operation-1',
              type_id: 'type-1',
              type_label: 'Formation',
              name: 'Préparer la session',
              approved_allocation: '100000',
              position: 1,
              execution_started_at: null,
              execution_completed: false,
              actual_spent: null,
              execution_observation: '',
              variance: null,
              allowed_actions: [],
            },
          ],
        },
      })
    if (new URL(route.request().url()).pathname.endsWith('/funding-requests'))
      return route.fulfill({ json: emptyFunding })
    if (
      new URL(route.request().url()).pathname.endsWith(
        '/zero-spending-declarations/',
      )
    )
      return route.fulfill({ json: emptyCollection })
    return route.fulfill({ status: 404, json: {} })
  })
  await page.goto('/execution/activities/activity-1')
  await expect(page.getByText(/une modification est en cours/)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Démarrer' })).toHaveCount(0)
  await page.getByRole('button', { name: 'Suivant' }).click()
  await expect(page.getByText('2026-10-27T09:00:00Z')).toBeVisible()
  paused = false
  await page.reload()
  await expect(page.getByText(/uniquement la consultation/)).toBeVisible()
})

test('the Task execution modal keeps its planned period inside the viewport', async ({
  page,
}) => {
  const activity = {
    id: 'activity-layout',
    pta_id: 'pta-1',
    project_id: 'project-1',
    project_name: 'Justice des mineurs',
    partner_name: 'UNICEF',
    pta_name: 'PTA 2026',
    placement_year: 2026,
    reference: 'ACT-000010',
    name: 'Former les équipes',
    description: '',
    planned_start: '2026-10-28',
    planned_end: '2026-12-31',
    allocation: '120000',
    state: 'approved',
    version: 7,
    current_revision_id: '11111111-1111-4111-8111-111111111111',
    approved_revision_id: '11111111-1111-4111-8111-111111111111',
    approved_allocation: '120000',
    approved: {
      planned_start: '2026-10-28',
      planned_end: '2026-12-31',
    },
    candidate: null,
    amendment: null,
    withdrawal: null,
    transfer: null,
    closure: null,
    correction: null,
    execution_paused: false,
    tasks: [],
    agent_ids: ['agent'],
    agents: [
      {
        id: 'agent',
        email: 'agent@example.test',
        full_name: 'Agent de test',
      },
    ],
    creator: {
      id: 'agent',
      email: 'agent@example.test',
      full_name: 'Agent de test',
    },
    allowed_actions: ['read'],
  }
  const execution = {
    id: activity.id,
    pta_id: activity.pta_id,
    project_id: activity.project_id,
    project_name: activity.project_name,
    partner_name: activity.partner_name,
    pta_name: activity.pta_name,
    agents: ['Agent de test'],
    reference: activity.reference,
    name: activity.name,
    planned_start: activity.planned_start,
    planned_end: activity.planned_end,
    approved_allocation: activity.approved_allocation,
    approved_revision_id: activity.approved_revision_id,
    version: activity.version,
    closure: null,
    closure_blockers: ['financial_validation_required'],
    execution_paused: false,
    pause_reason: null,
    mutation_unavailable_reason: null,
    completed_tasks: 1,
    task_count: 1,
    progress: '100.00',
    works_completed: true,
    spending_total: '100000',
    realization_status: 'completed_pending_validation',
    disbursement_can_submit: true,
    disbursement_remaining_amount: '100000',
    virement_context: {
      disbursement_request_id: null,
      disbursement_state: null,
      amount: null,
      authorized_amount: null,
      transferred_amount: null,
      current_request_id: null,
      current_state: null,
      can_submit: false,
      unavailable_reason: 'disbursement_required',
    },
    allowed_actions: ['read'],
    tasks: [
      {
        id: 'task-1',
        type_id: 'type-1',
        type_label: 'Formation',
        name: 'Préparer la session',
        approved_allocation: '120000',
        planned_start: '2026-10-28',
        planned_end: '2026-12-31',
        weight: '100.00',
        progress: '100.00',
        position: 1,
        execution_started_at: '2026-10-28T09:00:00Z',
        execution_completed: true,
        actual_spent: '100000',
        execution_observation: 'Travaux terminés.',
        variance: '-20000',
        allowed_actions: ['record'],
        subtasks: [],
      },
    ],
  }
  await page.route('**/api/v1/**', async (route) => {
    const path = new URL(route.request().url()).pathname
    if (path === '/api/v1/auth/session')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'csrf',
          user: {
            id: 'agent',
            email: 'agent@example.test',
            role: 'AGENT_SAISIE',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        },
      })
    if (path.endsWith('/activities/activity-layout/execution'))
      return route.fulfill({ json: execution })
    if (path.endsWith('/activities/activity-layout/'))
      return route.fulfill({ json: activity })
    if (path.endsWith('/funding-requests'))
      return route.fulfill({ json: emptyFunding })
    return route.fulfill({ json: emptyCollection })
  })

  await page.setViewportSize({ width: 1280, height: 844 })
  await page.goto('/execution/activities/activity-layout#realization')
  await page
    .getByRole('button', {
      name: 'Modifier la réalisation Préparer la session',
    })
    .click()
  const taskDialog = page.getByRole('dialog', { name: 'Préparer la session' })
  const period = taskDialog.getByText(/28 octobre 2026.*31 décembre 2026/)
  await expect(period).toBeVisible()
  await expect
    .poll(() =>
      taskDialog.evaluate(
        (element) => element.scrollWidth <= element.clientWidth,
      ),
    )
    .toBe(true)

  await page.setViewportSize({ width: 390, height: 844 })
  await expect(period).toBeVisible()
  await expect
    .poll(() =>
      taskDialog.evaluate(
        (element) => element.scrollWidth <= element.clientWidth,
      ),
    )
    .toBe(true)
})

test('PTA-3B through PTA-3E administrative settlement journey', async ({
  page,
}) => {
  test.setTimeout(90_000)
  await page.setViewportSize({ width: 390, height: 844 })
  let role = 'AGENT_SAISIE'
  let version = 7
  let request = null
  let requestNumber = 0
  let virement = null
  let returnedVirement = null
  let returnedDisbursement = null
  let virementNumber = 0
  let confirmations = []
  let confirmationMutationCount = 0
  let reversements = []
  let reversementMutationCount = 0
  const actions = () => {
    if (!request) return []
    if (
      role === 'AGENT_SAISIE' &&
      ['submitted', 'prevalidated'].includes(request.state)
    )
      return ['read', 'cancel']
    if (role === 'AGENT_VERIFICATEUR' && request.state === 'submitted')
      return ['read', 'prevalidate', 'return']
    if (role === 'VALIDATEUR_DEFINITIF' && request.state === 'prevalidated')
      return ['read', 'approve', 'return']
    return ['read']
  }
  const financial = () =>
    request
      ? { ...request, activity_version: version, allowed_actions: actions() }
      : null
  const virementActions = () => {
    if (!virement) return []
    if (
      role === 'AGENT_SAISIE' &&
      ['submitted', 'prevalidated'].includes(virement.state)
    )
      return ['read', 'cancel']
    if (role === 'AGENT_VERIFICATEUR' && virement.state === 'submitted')
      return ['read', 'prevalidate', 'return']
    if (role === 'VALIDATEUR_DEFINITIF' && virement.state === 'prevalidated')
      return ['read', 'approve', 'return']
    if (role === 'AGENT_SAISIE' && virement.state === 'approved') {
      if (reversements.length) return ['read']
      return [
        'read',
        confirmations.length ? 'correct_confirmation' : 'declare_confirmation',
      ]
    }
    return ['read']
  }
  const reversementResult = () => {
    if (!confirmations.length) return null
    const current = reversements[0] || null
    return {
      required_amount: '20000',
      declared_amount: current ? '20000' : '0',
      status: current ? 'declared' : 'required',
      current_declaration: current,
      allowed_actions:
        role === 'AGENT_SAISIE'
          ? ['read', current ? 'correct' : 'declare']
          : ['read'],
    }
  }
  const virementResult = () =>
    virement
      ? {
          ...virement,
          activity_version: version,
          allowed_actions: virementActions(),
          reversement: reversementResult(),
        }
      : null
  const planningActivity = () => ({
    id: 'activity-1',
    pta_id: 'pta-1',
    project_id: 'project-1',
    project_name: 'Justice des mineurs',
    partner_name: 'UNICEF',
    pta_name: 'PTA 2026',
    placement_year: 2026,
    reference: 'ACT-000001',
    name: 'Former les équipes',
    description: 'Former les équipes de terrain.',
    planned_start: '2026-10-28',
    planned_end: '2026-12-31',
    allocation: '120000',
    state: 'approved',
    version,
    current_revision_id: '11111111-1111-4111-8111-111111111111',
    approved_revision_id: '11111111-1111-4111-8111-111111111111',
    approved_allocation: '120000',
    approved: {
      planned_start: '2026-10-28',
      planned_end: '2026-12-31',
    },
    candidate: null,
    amendment: null,
    withdrawal: null,
    transfer: null,
    closure: null,
    correction: null,
    execution_paused: false,
    tasks: [],
    agent_ids: ['agent'],
    agents: [
      {
        id: 'agent',
        email: 'agent@example.test',
        full_name: 'Agent de test',
      },
    ],
    creator: {
      id: 'agent',
      email: 'agent@example.test',
      full_name: 'Agent de test',
    },
    allowed_actions: ['read'],
  })
  await page.route('**/api/v1/**', async (route) => {
    const incoming = route.request()
    const path = new URL(incoming.url()).pathname
    if (path === '/api/v1/auth/session')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'csrf',
          user: { id: role, email: 'actor@example.test', role },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        },
      })
    if (path.endsWith('/execution/history/'))
      return route.fulfill({
        json: {
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        },
      })
    if (path.endsWith('/activities/activity-1/'))
      return route.fulfill({ json: planningActivity() })
    if (path.endsWith('/virement-requests/') && incoming.method() === 'POST') {
      if (virement?.state === 'returned')
        returnedVirement = structuredClone(virementResult())
      version += 1
      virementNumber += 1
      virement = {
        id: `44444444-4444-4444-8444-${String(virementNumber).padStart(12, '4')}`,
        activity_id: 'activity-1',
        disbursement_request_id: request.id,
        approved_revision_id: '11111111-1111-4111-8111-111111111111',
        amount: '100000',
        state: 'submitted',
        submitter_id: 'agent',
        submitted_at: '2026-10-28T13:00:00Z',
        decisions: [],
        cancellation: null,
        current_confirmation: null,
      }
      return route.fulfill({ status: 201, json: virementResult() })
    }
    if (
      path.includes('/virement-requests/') &&
      path.endsWith('/decisions/') &&
      incoming.method() === 'POST'
    ) {
      const body = incoming.postDataJSON()
      version += 1
      if (body.decision === 'prevalidate') {
        virement.state = 'prevalidated'
        virement.decisions.push({
          id: 'virement-supervisor',
          stage: 'supervisor',
          outcome: 'prevalidated',
          reason: null,
        })
      } else if (body.decision === 'approve') {
        virement.state = 'approved'
        virement.decisions.push({
          id: 'virement-validator',
          stage: 'validator',
          outcome: 'approved',
          reason: null,
        })
      } else {
        virement.state = 'returned'
        virement.decisions.push({
          id: `virement-return-${virementNumber}`,
          stage: role === 'AGENT_VERIFICATEUR' ? 'supervisor' : 'validator',
          outcome: 'returned',
          reason: body.reason,
        })
      }
      return route.fulfill({ status: 201, json: virementResult() })
    }
    if (
      virement &&
      path.endsWith(`/virement-requests/${virement.id}/confirmation/`) &&
      incoming.method() === 'POST'
    ) {
      const body = incoming.postDataJSON()
      confirmationMutationCount += 1
      version += 1
      confirmations = [
        {
          id: 'confirmation-1',
          activity_id: 'activity-1',
          request_id: virement.id,
          revision: 1,
          amount: '100000',
          transfer_date: body.transfer_date,
          note: body.note,
          actor_id: 'agent',
          recorded_at: '2026-10-29T09:00:00Z',
          correction_reason: null,
        },
      ]
      virement.current_confirmation = confirmations[0]
      return route.fulfill({ status: 201, json: confirmations[0] })
    }
    if (
      virement &&
      path.endsWith(
        `/virement-requests/${virement.id}/confirmation/corrections/`,
      ) &&
      incoming.method() === 'POST'
    ) {
      const body = incoming.postDataJSON()
      confirmationMutationCount += 1
      version += 1
      const corrected = {
        id: 'confirmation-2',
        activity_id: 'activity-1',
        request_id: virement.id,
        revision: 2,
        amount: '100000',
        transfer_date: body.transfer_date,
        note: body.note,
        actor_id: 'agent',
        recorded_at: '2026-10-29T10:00:00Z',
        correction_reason: body.reason,
      }
      confirmations = [corrected, ...confirmations]
      virement.current_confirmation = corrected
      return route.fulfill({ status: 201, json: corrected })
    }
    if (
      virement &&
      path.endsWith(
        `/virement-requests/${virement.id}/reversement/corrections/`,
      ) &&
      incoming.method() === 'POST'
    ) {
      const body = incoming.postDataJSON()
      reversementMutationCount += 1
      version += 1
      const corrected = {
        id: 'reversement-2',
        activity_id: 'activity-1',
        request_id: virement.id,
        confirmation_id: confirmations[0].id,
        revision: 2,
        returned_amount: '20000',
        return_date: body.return_date,
        note: body.note,
        actor_id: 'agent',
        recorded_at: '2026-10-29T12:00:00Z',
        correction_reason: body.reason,
      }
      reversements = [corrected, ...reversements]
      return route.fulfill({ status: 201, json: corrected })
    }
    if (
      virement &&
      path.endsWith(`/virement-requests/${virement.id}/reversement/`) &&
      incoming.method() === 'POST'
    ) {
      const body = incoming.postDataJSON()
      reversementMutationCount += 1
      version += 1
      reversements = [
        {
          id: 'reversement-1',
          activity_id: 'activity-1',
          request_id: virement.id,
          confirmation_id: confirmations[0].id,
          revision: 1,
          returned_amount: '20000',
          return_date: body.return_date,
          note: body.note,
          actor_id: 'agent',
          recorded_at: '2026-10-29T11:00:00Z',
          correction_reason: null,
        },
      ]
      return route.fulfill({ status: 201, json: reversements[0] })
    }
    if (
      virement &&
      path.endsWith(`/virement-requests/${virement.id}/reversement/history/`)
    ) {
      const older =
        new URL(incoming.url()).searchParams.get('cursor') === 'older'
      return route.fulfill({
        json: {
          object: 'list',
          count: reversements.length,
          data: older ? reversements.slice(1) : reversements.slice(0, 1),
          next:
            !older && reversements.length > 1
              ? `/api/v1/activities/activity-1/virement-requests/${virement.id}/reversement/history/?cursor=older`
              : null,
          previous:
            older && reversements.length > 1
              ? `/api/v1/activities/activity-1/virement-requests/${virement.id}/reversement/history/?cursor=newer`
              : null,
        },
      })
    }
    if (
      path.includes('/virement-requests/') &&
      path.endsWith('/cancellation/') &&
      incoming.method() === 'POST'
    ) {
      version += 1
      virement.state = 'cancelled'
      virement.cancellation = { reason: incoming.postDataJSON().reason }
      return route.fulfill({ status: 201, json: virementResult() })
    }
    if (
      virement &&
      path.endsWith(`/virement-requests/${virement.id}/`) &&
      incoming.method() === 'GET'
    )
      return route.fulfill({ json: virementResult() })
    if (
      returnedVirement &&
      path.endsWith(`/virement-requests/${returnedVirement.id}/`) &&
      incoming.method() === 'GET'
    )
      return route.fulfill({ json: returnedVirement })
    if (path.endsWith('/virement-requests/')) {
      const historical = new URL(incoming.url()).searchParams.has('cursor')
      return route.fulfill({
        json: {
          object: 'list',
          count: virementNumber,
          data: historical
            ? returnedVirement
              ? [returnedVirement]
              : []
            : virement
              ? [virementResult()]
              : [],
          next:
            !historical && returnedVirement
              ? '/api/v1/activities/activity-1/virement-requests?cursor=older'
              : null,
          previous:
            historical && returnedVirement
              ? '/api/v1/activities/activity-1/virement-requests?cursor=newer'
              : null,
        },
      })
    }
    if (
      path.endsWith('/disbursement-requests/') &&
      incoming.method() === 'POST'
    ) {
      if (request?.state === 'returned')
        returnedDisbursement = structuredClone(financial())
      version += 1
      requestNumber += 1
      request = {
        id: `33333333-3333-4333-8333-${String(requestNumber).padStart(12, '3')}`,
        activity_id: 'activity-1',
        amount: '100000',
        state: 'submitted',
        submitted_at: '2026-10-28T11:00:00Z',
        decisions: [],
        cancellation: null,
      }
      return route.fulfill({ status: 201, json: financial() })
    }
    if (path.endsWith('/decisions/') && incoming.method() === 'POST') {
      const body = incoming.postDataJSON()
      version += 1
      if (body.decision === 'prevalidate') {
        request.state = 'prevalidated'
        request.decisions.push({
          id: 'decision-supervisor',
          stage: 'supervisor',
          outcome: 'prevalidated',
          reason: null,
        })
      } else if (body.decision === 'approve') {
        request.state = 'approved'
        request.decisions.push({
          id: 'decision-validator',
          stage: 'validator',
          outcome: 'approved',
          reason: null,
        })
      } else {
        request.state = 'returned'
        request.decisions.push({
          id: `decision-return-${requestNumber}`,
          stage: role === 'AGENT_VERIFICATEUR' ? 'supervisor' : 'validator',
          outcome: 'returned',
          reason: body.reason,
        })
      }
      return route.fulfill({ status: 201, json: financial() })
    }
    if (path.endsWith('/cancellation/') && incoming.method() === 'POST') {
      const body = incoming.postDataJSON()
      version += 1
      request.state = 'cancelled'
      request.cancellation = { reason: body.reason }
      return route.fulfill({ status: 201, json: financial() })
    }
    if (
      path.endsWith('/disbursement-requests/') &&
      new URL(incoming.url()).searchParams.get('cursor') === 'older'
    )
      return route.fulfill({
        json: {
          object: 'list',
          count: 2,
          data: returnedDisbursement ? [returnedDisbursement] : [],
          next: null,
          previous:
            'http://127.0.0.1:4173/api/v1/activities/activity-1/disbursement-requests/?cursor=newer',
        },
      })
    if (path.endsWith('/disbursement-requests/'))
      return route.fulfill({
        json: {
          object: 'list',
          count: request ? 2 : 0,
          data: request ? [financial()] : [],
          next: request
            ? 'http://127.0.0.1:4173/api/v1/activities/activity-1/disbursement-requests/?cursor=older'
            : null,
          previous: null,
        },
      })
    if (path.endsWith('/activities/activity-1/execution/'))
      return route.fulfill({
        json: {
          id: 'activity-1',
          pta_id: 'pta-1',
          project_id: 'project-1',
          project_name: 'Justice des mineurs',
          partner_name: 'UNICEF',
          pta_name: 'PTA 2026',
          approved_revision_number: 1,
          agents: ['Agent de test'],
          reference: 'ACT-000001',
          name: 'Former les équipes',
          planned_start: '2026-10-28',
          planned_end: '2026-12-31',
          approved_allocation: '120000',
          approved_revision_id: '11111111-1111-4111-8111-111111111111',
          version,
          execution_paused: false,
          pause_reason: null,
          mutation_unavailable_reason:
            role === 'AGENT_SAISIE' ? null : 'reviewer_read_only',
          completed_operations: 1,
          operation_count: 1,
          works_completed: true,
          spending_total: '100000',
          realization_status:
            request?.state === 'approved' ? 'validated' : 'not_started',
          disbursement_can_submit:
            role === 'AGENT_SAISIE' &&
            (!request || ['returned', 'cancelled'].includes(request.state)),
          disbursement_remaining_amount: '100000',
          virement_context: {
            disbursement_request_id:
              request?.state === 'approved' ? request.id : null,
            amount: request?.state === 'approved' ? request.amount : null,
            current_request_id:
              virement && !['returned', 'cancelled'].includes(virement.state)
                ? virement.id
                : null,
            current_state:
              virement && !['returned', 'cancelled'].includes(virement.state)
                ? virement.state
                : null,
            can_submit:
              role === 'AGENT_SAISIE' &&
              request?.state === 'approved' &&
              (!virement || ['returned', 'cancelled'].includes(virement.state)),
            unavailable_reason:
              virement && !['returned', 'cancelled'].includes(virement.state)
                ? 'virement_exists'
                : request?.state === 'approved'
                  ? role === 'AGENT_SAISIE'
                    ? null
                    : 'reviewer_read_only'
                  : 'disbursement_required',
          },
          allowed_actions: ['read'],
          operations: [
            {
              id: 'operation-1',
              type_id: 'type-1',
              type_label: 'Formation',
              name: 'Préparer la session',
              approved_allocation: '120000',
              position: 1,
              execution_started_at: '2026-10-28T09:00:00Z',
              execution_completed: true,
              actual_spent: '100000',
              execution_observation: 'Travaux terminés.',
              variance: '-20000',
              allowed_actions:
                role === 'AGENT_SAISIE' && !request ? ['record'] : [],
            },
          ],
        },
      })
    if (path.endsWith('/funding-requests/'))
      return route.fulfill({ json: emptyFunding })
    if (
      new URL(route.request().url()).pathname.endsWith(
        '/zero-spending-declarations/',
      )
    )
      return route.fulfill({ json: emptyCollection })
    return route.fulfill({ status: 404, json: {} })
  })

  await page.goto('/execution/activities/activity-1')
  await page.getByRole('link', { name: 'Finance' }).click()
  await page.getByRole('button', { name: 'Nouvelle demande' }).click()
  await page
    .getByRole('dialog', { name: 'Nouvelle demande' })
    .getByRole('button', { name: 'Créer - Autorisation de décaissement' })
    .click()
  await page
    .getByRole('dialog', { name: 'Demande de décaissement' })
    .getByRole('button', { name: 'Faire la demande' })
    .click()
  await expect(page.getByText('À prévalider').first()).toBeVisible()

  role = 'AGENT_VERIFICATEUR'
  await page.reload()
  await page.getByRole('button', { name: 'Examiner' }).click()
  const disbursementReview = page.getByRole('dialog', {
    name: 'Demande de décaissement',
  })
  await page.setViewportSize({ width: 1440, height: 900 })
  await expect(disbursementReview).toBeVisible()
  await page.screenshot({
    path: '/tmp/mjl-financial-review-desktop.png',
  })
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(disbursementReview).toBeVisible()
  const mobileReviewBox = await disbursementReview.boundingBox()
  expect(mobileReviewBox).not.toBeNull()
  expect(mobileReviewBox.x).toBeGreaterThanOrEqual(0)
  expect(mobileReviewBox.x + mobileReviewBox.width).toBeLessThanOrEqual(390)
  await page.screenshot({
    path: '/tmp/mjl-financial-review-mobile.png',
  })
  await disbursementReview
    .getByLabel('Observation / motif du retour')
    .fill('Préciser la dépense.')
  await disbursementReview
    .getByRole('button', { name: 'Retourner en correction' })
    .click()
  await expect(page.getByText('À corriger').first()).toBeVisible()

  role = 'AGENT_SAISIE'
  await page.reload()
  await page.getByRole('button', { name: 'Reprendre' }).click()
  const returnedDisbursementModal = page.getByRole('dialog', {
    name: 'Demande de décaissement',
  })
  await expect(
    returnedDisbursementModal.getByText(/Préciser la dépense/),
  ).toBeVisible()
  await expect(
    returnedDisbursementModal.getByRole('button', {
      name: 'Annuler la demande',
    }),
  ).toHaveCount(0)
  await returnedDisbursementModal
    .getByRole('button', { name: 'Faire la demande' })
    .click()
  await expect(page.getByText('À prévalider').first()).toBeVisible()

  role = 'AGENT_VERIFICATEUR'
  await page.reload()
  await page.getByRole('button', { name: 'Examiner' }).click()
  await page
    .getByRole('dialog', { name: 'Demande de décaissement' })
    .getByRole('button', { name: 'Prévalider' })
    .click()
  await expect(page.getByText('À valider').first()).toBeVisible()

  role = 'VALIDATEUR_DEFINITIF'
  await page.reload()
  await page.getByRole('button', { name: 'Examiner' }).click()
  await page
    .getByRole('dialog', { name: 'Demande de décaissement' })
    .getByRole('button', { name: 'Autoriser' })
    .click()
  await expect(page.getByText('Approuvée').first()).toBeVisible()
  await expect(page.getByText(/Historique des demandes/)).toHaveCount(0)

  role = 'AGENT_SAISIE'
  await page.reload()
  await page.getByRole('button', { name: 'Nouvelle demande' }).click()
  await page
    .getByRole('dialog', { name: 'Nouvelle demande' })
    .getByRole('button', { name: 'Créer - Autorisation de virement' })
    .click()
  await page
    .getByRole('dialog', { name: 'Demande de virement' })
    .getByRole('button', { name: 'Faire la demande' })
    .click()
  await expect(
    page.getByText('À prévalider', { exact: true }).last(),
  ).toBeVisible()

  role = 'AGENT_VERIFICATEUR'
  await page.reload()
  await page.getByRole('button', { name: 'Examiner' }).click()
  const virementReview = page.getByRole('dialog', {
    name: 'Demande de virement',
  })
  await virementReview
    .getByLabel('Observation / motif du retour')
    .fill('Compléter le dossier.')
  await virementReview
    .getByRole('button', { name: 'Retourner en correction' })
    .click()
  await expect(
    page.getByText('À corriger', { exact: true }).last(),
  ).toBeVisible()

  role = 'AGENT_SAISIE'
  await page.reload()
  await page.getByRole('button', { name: 'Reprendre' }).click()
  const returnedVirementModal = page.getByRole('dialog', {
    name: 'Demande de virement',
  })
  await expect(
    returnedVirementModal.getByText(/Compléter le dossier/),
  ).toBeVisible()
  await expect(
    returnedVirementModal.getByRole('button', { name: 'Annuler la demande' }),
  ).toHaveCount(0)
  await returnedVirementModal
    .getByRole('button', { name: 'Faire la demande' })
    .click()

  role = 'AGENT_VERIFICATEUR'
  await page.reload()
  await page.getByRole('button', { name: 'Examiner' }).click()
  await page
    .getByRole('dialog', { name: 'Demande de virement' })
    .getByRole('button', { name: 'Prévalider' })
    .click()
  role = 'VALIDATEUR_DEFINITIF'
  await page.reload()
  await page.getByRole('button', { name: 'Examiner' }).click()
  await page
    .getByRole('dialog', { name: 'Demande de virement' })
    .getByRole('button', { name: 'Autoriser' })
    .click()
  await expect(
    page.getByText('Approuvée', { exact: true }).last(),
  ).toBeVisible()
  const virementSection = page

  role = 'AGENT_SAISIE'
  await page.reload()
  await page.getByRole('button', { name: 'Enregistrer le virement' }).click()
  let externalTransferDialog = page.getByRole('dialog', {
    name: 'Confirmer le virement effectué',
  })
  await externalTransferDialog
    .getByRole('button', {
      name: /Date effective du virement : Choisir une date/,
    })
    .click()
  await externalTransferDialog.locator('input[type="date"]').fill('2026-10-28')
  await externalTransferDialog
    .getByLabel('Référence ou commentaire')
    .fill('BANQUE-001')
  await externalTransferDialog
    .getByLabel('Je confirme que ce montant a été viré.')
    .check()
  await externalTransferDialog
    .getByRole('button', { name: 'Confirmer la déclaration' })
    .click()
  await page.getByRole('button', { name: 'Modifier le virement' }).click()
  externalTransferDialog = page.getByRole('dialog', {
    name: 'Modifier le virement effectué',
  })
  let recordedTransfer = externalTransferDialog.getByRole('region', {
    name: 'Virement enregistré',
  })
  await expect(recordedTransfer.getByText(/100.*000 F CFA/)).toBeVisible()
  await expect(recordedTransfer.getByText('28 octobre 2026')).toBeVisible()
  await expect(recordedTransfer.getByText('BANQUE-001')).toBeVisible()
  await expect(
    recordedTransfer.getByText('Enregistré', { exact: true }),
  ).toBeVisible()
  await expect(recordedTransfer.locator('time')).toBeVisible()
  await externalTransferDialog
    .getByRole('button', {
      name: /Date effective du virement : 28 octobre 2026/,
    })
    .click()
  await externalTransferDialog.locator('input[type="date"]').fill('2026-10-27')
  await externalTransferDialog
    .getByLabel('Référence ou commentaire')
    .fill('BANQUE-002')
  await externalTransferDialog
    .getByLabel('Motif de la correction *')
    .fill('Date bancaire corrigée.')
  await externalTransferDialog
    .getByLabel('Je confirme que ce montant a été viré.')
    .check()
  await externalTransferDialog
    .getByRole('button', { name: 'Corriger la déclaration' })
    .click()
  await page.getByRole('button', { name: 'Modifier le virement' }).click()
  recordedTransfer = externalTransferDialog.getByRole('region', {
    name: 'Virement enregistré',
  })
  await expect(recordedTransfer.getByText(/100.*000 F CFA/)).toBeVisible()
  await expect(recordedTransfer.getByText('27 octobre 2026')).toBeVisible()
  await expect(recordedTransfer.getByText('BANQUE-002')).toBeVisible()
  await expect(
    recordedTransfer.getByText('Enregistré', { exact: true }),
  ).toBeVisible()
  await expect(recordedTransfer.locator('time')).toBeVisible()
  await expect(
    externalTransferDialog.getByText(/Historique des déclarations/),
  ).toHaveCount(0)

  await expect(
    externalTransferDialog.getByRole('button', {
      name: 'Corriger la déclaration',
    }),
  ).toBeVisible()
  expect(confirmationMutationCount).toBe(2)
  await externalTransferDialog.getByRole('button', { name: 'Fermer' }).click()
  const reversementSection = page
  await expect(
    reversementSection.getByText(/reversement requis/).first(),
  ).toBeVisible()
  await page.setViewportSize({ width: 1440, height: 900 })
  const reversementOpener = reversementSection.getByRole('button', {
    name: 'Enregistrer le reversement',
  })
  await reversementOpener.click()
  let reversementDialog = page.getByRole('dialog', {
    name: 'Confirmer le reversement effectué',
  })
  await expect(reversementDialog.getByText('Former les équipes')).toBeVisible()
  await expect(
    reversementDialog.getByText('20 000 F CFA', { exact: true }).first(),
  ).toBeVisible()
  await page.setViewportSize({ width: 390, height: 844 })
  const reversementBox = await reversementDialog.boundingBox()
  expect(reversementBox).not.toBeNull()
  expect(reversementBox.x).toBeGreaterThanOrEqual(0)
  expect(reversementBox.x + reversementBox.width).toBeLessThanOrEqual(390)
  await page.keyboard.press('Escape')
  await expect(reversementDialog).toBeHidden()
  await expect(reversementOpener).toBeFocused()
  await reversementOpener.click()
  await reversementDialog
    .getByRole('button', {
      name: /Date effective du reversement : Choisir une date/,
    })
    .click()
  await reversementDialog
    .getByRole('combobox', { name: 'Choisir le mois' })
    .click()
  await reversementDialog.getByRole('option', { name: 'octobre' }).click()
  await reversementDialog
    .getByRole('grid')
    .getByRole('button', { name: /mercredi 28 octobre 2026/i })
    .click()
  await reversementDialog
    .getByLabel(/Référence ou commentaire du reversement/)
    .fill('REVERSEMENT-001')
  await reversementDialog.getByLabel(/montant exact a été reversé/).check()
  await reversementDialog
    .getByRole('button', { name: 'Enregistrer le reversement' })
    .click()
  await expect(reversementDialog).toBeHidden()
  await expect(
    virementSection.getByRole('button', { name: 'Modifier le virement' }),
  ).toHaveCount(0)

  await reversementSection
    .getByRole('button', { name: 'Modifier le reversement' })
    .click()
  reversementDialog = page.getByRole('dialog', {
    name: 'Modifier le reversement effectué',
  })
  await expect(
    reversementDialog
      .getByRole('definition')
      .filter({ hasText: 'REVERSEMENT-001' }),
  ).toBeVisible()
  await reversementDialog
    .getByRole('button', {
      name: /Date effective du reversement : 28 octobre 2026/,
    })
    .click()
  await reversementDialog
    .getByRole('grid')
    .getByRole('button', { name: /jeudi 29 octobre 2026/i })
    .click()
  await reversementDialog
    .getByLabel(/Référence ou commentaire du reversement/)
    .fill('REVERSEMENT-002')
  await reversementDialog
    .getByLabel('Motif de la correction du reversement')
    .fill('Date de reversement corrigée.')
  await reversementDialog.getByLabel(/montant exact a été reversé/).check()
  await reversementDialog
    .getByRole('button', { name: 'Corriger le reversement' })
    .click()
  await expect(reversementDialog).toBeHidden()
  await reversementSection
    .getByRole('button', { name: 'Modifier le reversement' })
    .click()
  reversementDialog = page.getByRole('dialog', {
    name: 'Modifier le reversement effectué',
  })
  await expect(
    reversementDialog
      .getByRole('definition')
      .filter({ hasText: 'REVERSEMENT-002' }),
  ).toBeVisible()
  await reversementDialog.getByText('Historique des reversements (2)').click()
  const activityUrl = page.url()
  await reversementDialog
    .getByRole('navigation', {
      name: 'Pagination des déclarations de reversement',
    })
    .getByRole('button', { name: 'Suivant' })
    .click()
  await expect(page).toHaveURL(activityUrl)
  await reversementSection
    .getByRole('button', { name: 'Modifier le reversement' })
    .click()
  await reversementDialog.getByText('Historique des reversements (2)').click()
  await expect(
    reversementDialog
      .getByRole('listitem')
      .filter({ hasText: 'REVERSEMENT-001' }),
  ).toBeVisible()
  await reversementDialog
    .getByRole('navigation', {
      name: 'Pagination des déclarations de reversement',
    })
    .getByRole('button', { name: 'Précédent' })
    .click()
  await expect(page).toHaveURL(activityUrl)
  await reversementSection
    .getByRole('button', { name: 'Modifier le reversement' })
    .click()
  reversementDialog = page.getByRole('dialog', {
    name: 'Modifier le reversement effectué',
  })
  await reversementDialog.getByText('Historique des reversements (2)').click()
  await expect(
    reversementDialog
      .getByRole('listitem')
      .filter({ hasText: 'REVERSEMENT-002' }),
  ).toBeVisible()
  expect(reversementMutationCount).toBe(2)

  await page.context().setOffline(true)
  await expect(
    page.getByRole('heading', { name: 'Connexion indisponible' }),
  ).toBeVisible()
  await page.context().setOffline(false)
  expect(confirmationMutationCount).toBe(2)
  expect(reversementMutationCount).toBe(2)
  await expect(
    reversementSection.getByRole('button', { name: 'Modifier le reversement' }),
  ).toBeVisible()
  expect(confirmationMutationCount).toBe(2)
  expect(reversementMutationCount).toBe(2)

  role = 'AGENT_VERIFICATEUR'
  await page.reload()
  await expect(
    virementSection.getByRole('button', { name: 'Modifier le virement' }),
  ).toHaveCount(0)
  await expect(
    reversementSection.getByRole('button', { name: 'Modifier le reversement' }),
  ).toHaveCount(0)

  role = 'AGENT_SAISIE'
  await page.reload()
  await expect(
    virementSection.getByText(/Historique des demandes/),
  ).toHaveCount(0)
})
