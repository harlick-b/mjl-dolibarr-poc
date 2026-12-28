import { expect, test } from '@playwright/test'

const empty = {
  object: 'list',
  count: 0,
  data: [],
  next: null,
  previous: null,
  pending: [],
  allowed_actions: [],
}

const tasks = [
  {
    id: 'task-1',
    type_id: 'type-1',
    type_label: 'Formation',
    name: 'Atelier et missions de terrain',
    description: '',
    planned_start: '2026-07-19',
    planned_end: '2026-10-19',
    approved_allocation: '900000',
    allocation: '900000',
    weight: '60.00',
    progress: '40.00',
    position: 1,
    execution_started_at: '2026-07-19T09:00:00Z',
    execution_completed: false,
    actual_spent: '650000',
    execution_observation: 'Missions en cours.',
    allowed_actions: ['record'],
    subtasks: [],
  },
  {
    id: 'task-2',
    type_id: 'type-2',
    type_label: 'Production',
    name: 'Restitution et documentation',
    description: '',
    planned_start: '2026-07-19',
    planned_end: '2026-10-19',
    approved_allocation: '300000',
    allocation: '300000',
    weight: '40.00',
    progress: '0.00',
    position: 2,
    execution_started_at: null,
    execution_completed: false,
    actual_spent: null,
    execution_observation: '',
    allowed_actions: ['read'],
    subtasks: [
      {
        id: 'subtask-1',
        name: 'Préparation des supports communaux',
        description: '',
        planned_start: '2026-07-19',
        planned_end: '2026-08-19',
        approved_allocation: '100000',
        weight: '40.00',
        execution_started_at: null,
        execution_completed: false,
        actual_spent: null,
        execution_observation: '',
        allowed_actions: ['read'],
      },
      {
        id: 'subtask-2',
        name: 'Compte rendu des missions',
        description: '',
        planned_start: '2026-07-19',
        planned_end: '2026-10-19',
        approved_allocation: '200000',
        weight: '60.00',
        execution_started_at: null,
        execution_completed: false,
        actual_spent: null,
        execution_observation: '',
        allowed_actions: ['read'],
      },
    ],
  },
]

const execution = {
  id: 'activity-1',
  pta_id: 'pta-1',
  project_id: 'project-1',
  project_name: 'Protection de l’enfant et accès à la justice',
  partner_name: 'UNICEF',
  pta_name: 'PTA 2026',
  reference: 'MJL-A006',
  name: 'Suivi des points d’accès à la justice',
  description: 'Suivre les activités de terrain.',
  planned_start: '2026-07-19',
  planned_end: '2026-10-19',
  approved_allocation: '1200000',
  approved_revision_id: '11111111-1111-4111-8111-111111111111',
  version: 6,
  state: 'approved',
  closure: null,
  closure_blockers: ['execution_incomplete'],
  execution_paused: false,
  pause_reason: null,
  mutation_unavailable_reason: null,
  completed_tasks: 0,
  task_count: 2,
  progress: '20.00',
  works_completed: false,
  spending_total: '650000',
  balance: null,
  required_reversement: null,
  realization_status: 'in_progress',
  virement_context: {
    disbursement_request_id: null,
    disbursement_state: null,
    amount: null,
    current_request_id: null,
    current_state: null,
    can_submit: false,
    unavailable_reason: 'disbursement_required',
  },
  allowed_actions: ['read'],
  tasks,
}

const activity = {
  ...execution,
  placement_year: 2026,
  allocation: execution.approved_allocation,
  agents: [
    {
      id: 'agent',
      full_name: 'Aïcha HOUNKPATIN',
      email: 'aicha@example.test',
    },
    {
      id: 'agent-2',
      full_name: 'Patrick ADJOVI',
      email: 'patrick@example.test',
    },
  ],
  agent_ids: ['agent', 'agent-2'],
  tasks,
  approved: null,
  candidate: null,
  amendment: null,
  withdrawal: null,
  transfer: null,
  correction: null,
  creator: { id: 'agent', full_name: 'Aïcha HOUNKPATIN' },
  allowed_actions: ['read'],
}

test('expense correction draft exposes exact values and the next submission on mobile', async ({
  page,
}) => {
  let detail = {
    ...activity,
    allowed_actions: ['read', 'open_amendment'],
    expense_correction_context: {
      items: [
        {
          task_id: 'task-1',
          subtask_id: null,
          name: 'Salle',
          old_amount: '80000',
          new_amount: '80000',
        },
      ],
      payments: [{ id: 'payment-1', amount: '80000', state: 'approved' }],
      disbursement_pending: false,
    },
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
            full_name: 'Aïcha Agent',
            email: 'agent@example.test',
            role: 'AGENT_SAISIE',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        },
      })
    if (path.endsWith('/amendments/')) {
      const body = route.request().postDataJSON()
      expect(body.expense_changes).toEqual([
        { task_id: 'task-1', subtask_id: null, amount: '70000' },
      ])
      detail = {
        ...detail,
        state: 'amendment_draft',
        version: 5,
        allowed_actions: ['read', 'submit', 'cancel_amendment'],
        amendment: {
          id: 'amendment-1',
          reason: body.reason,
          correction_amount: '70000',
          original_spending_amount: '80000',
          expense_items: [
            {
              ...detail.expense_correction_context.items[0],
              new_amount: '70000',
            },
          ],
        },
      }
      return route.fulfill({ status: 201, json: detail })
    }
    if (path === '/api/v1/activities/activity-1/')
      return route.fulfill({ json: detail })
    if (path.replace(/\/$/, '') === '/api/v1/activities/activity-1/execution')
      return route.fulfill({ json: execution })
    return route.fulfill({ json: empty })
  })
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/execution/activities/activity-1#realization')
  await page.getByRole('button', { name: 'Demander une modification' }).click()
  const expense = page.getByLabel('Dépense proposée - Salle *')
  await expense.focus()
  await expect(expense).toHaveValue('80000')
  await expense.press('ControlOrMeta+A')
  await expense.press('Backspace')
  await expect(expense).toHaveValue('')
  await expense.pressSequentially('70000')
  await page
    .getByLabel('Motif de la modification *')
    .fill('Erreur sur la facture de salle.')
  await expect(
    page.getByText('Virements annulés à la soumission'),
  ).toBeVisible()
  await page.getByRole('button', { name: 'Enregistrer le brouillon' }).click()
  await expect(page.getByRole('dialog')).not.toBeVisible()
  await expect(
    page.getByRole('heading', { name: 'Correction des dépenses' }),
  ).toBeVisible()
  const submit = page.getByRole('button', {
    name: 'Soumettre pour prévalidation',
  })
  await expect(submit).toBeVisible()
  await submit.focus()
  await submit.press('Enter')
  await expect(page.getByRole('dialog')).toBeVisible()
  expect(
    await page.getByRole('dialog').evaluate((dialog) => {
      const bounds = dialog.getBoundingClientRect()
      return (
        bounds.left >= 0 &&
        bounds.right <= window.innerWidth &&
        dialog.scrollWidth <= dialog.clientWidth
      )
    }),
  ).toBe(true)
  await page.screenshot({
    path: '/tmp/mjl-expense-correction-mobile.png',
    fullPage: false,
  })
  await page.setViewportSize({ width: 1440, height: 1000 })
  await expect(page.getByRole('dialog')).toBeVisible()
  await page.screenshot({
    path: '/tmp/mjl-expense-correction-desktop.png',
    fullPage: false,
  })
})

test('Activity realization and finance follow the approved detail composition', async ({
  page,
}) => {
  let financeRequests = empty
  let executionFails = false
  await page.route('**/api/v1/**', (route) => {
    const path = new URL(route.request().url()).pathname
    if (path === '/api/v1/auth/session')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'csrf',
          user: {
            id: 'agent',
            full_name: 'Aïcha HOUNKPATIN',
            email: 'aicha@example.test',
            role: 'AGENT_SAISIE',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        },
      })
    if (path === '/api/v1/activities/activity-1/')
      return route.fulfill({ json: activity })
    if (path.replace(/\/$/, '') === '/api/v1/activities/activity-1/execution')
      return executionFails
        ? route.fulfill({ status: 503, json: {} })
        : route.fulfill({ json: execution })
    if (path === '/api/v1/activities/activity-1/disbursement-requests/')
      return route.fulfill({ json: financeRequests })
    if (path.startsWith('/api/v1/activities/activity-1/disbursement-requests/'))
      return route.fulfill({
        json:
          financeRequests.data.find((request) =>
            path.replace(/\/$/, '').endsWith(`/${request.id}`),
          ) || {},
      })
    return route.fulfill({ json: empty })
  })

  await page.setViewportSize({ width: 1846, height: 970 })
  await page.goto('/execution/activities/activity-1#realization')
  await expect(page.getByRole('heading', { name: activity.name })).toBeVisible()
  await expect(page.getByText('Révision', { exact: true })).toHaveCount(0)
  await expect(page.getByText('Avancement physique')).toBeVisible()
  await expect(
    page.getByRole('columnheader', { name: 'Tâche / période' }),
  ).toBeVisible()
  await expect(
    page.getByRole('button', { name: 'Développer' }),
  ).toHaveAttribute('aria-expanded', 'false')
  await expect(
    page.getByRole('heading', { name: 'Validation de la réalisation' }),
  ).toBeVisible()
  const validation = page
    .getByRole('heading', { name: 'Validation de la réalisation' })
    .locator('..')
    .locator('..')
  await expect(validation.getByText('Consulter', { exact: true })).toBeVisible()
  await page.screenshot({
    path: '/tmp/mjl-activity-realization.png',
    fullPage: true,
  })

  await page
    .getByRole('button', {
      name: 'Modifier la réalisation Atelier et missions de terrain',
    })
    .click()
  const taskDialog = page.getByRole('dialog', {
    name: 'Atelier et missions de terrain',
  })
  await expect(taskDialog).toBeVisible()
  await expect(taskDialog.getByText('Montant prévu')).toBeVisible()
  await expect(taskDialog.getByText('Période prévue')).toBeVisible()
  await expect(
    taskDialog.getByRole('button', { name: 'Annuler' }),
  ).toBeVisible()
  await page.screenshot({
    path: '/tmp/mjl-activity-task-modal.png',
    fullPage: true,
  })
  await taskDialog.getByRole('button', { name: 'Annuler' }).click()
  await expect(taskDialog).toBeHidden()

  await page.getByRole('button', { name: 'Développer' }).click()
  await expect(
    page.getByText('Préparation des supports communaux'),
  ).toBeVisible()
  await page.screenshot({
    path: '/tmp/mjl-activity-realization-subtasks.png',
    fullPage: true,
  })

  await page.setViewportSize({ width: 390, height: 844 })
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', 390)
  await page.screenshot({
    path: '/tmp/mjl-activity-realization-mobile.png',
    fullPage: true,
  })
  await page.setViewportSize({ width: 1846, height: 970 })

  await page.getByRole('link', { name: 'Finance', exact: true }).click()
  for (const name of [
    'Situation financière',
    'Demandes financières',
    'Suivi administratif et clôture',
  ])
    await expect(page.getByRole('region', { name })).toBeVisible()
  await expect(page.getByText('Dépenses par tâche')).toHaveCount(0)
  const financialSituation = page.getByRole('region', {
    name: 'Situation financière',
  })
  await expect(financialSituation.getByText(/^Réalisation\s*:/)).toHaveCount(0)
  await expect(
    financialSituation.getByText('Autorisation à obtenir'),
  ).toBeVisible()
  await expect(
    financialSituation.getByText('650 000 F CFA (dépenses partielles)'),
  ).toBeVisible()
  await expect(
    financialSituation.getByText('Réalisation à soumettre'),
  ).toBeVisible()
  await expect(financialSituation.getByText('Écart financier')).toHaveCount(0)
  await expect(
    financialSituation.getByRole('link', { name: 'Consulter la réalisation' }),
  ).toHaveCount(0)
  const administration = page.getByRole('region', {
    name: 'Suivi administratif et clôture',
  })
  await expect(administration.locator('details')).toHaveCount(0)
  await page.screenshot({
    path: '/tmp/mjl-activity-finance.png',
    fullPage: true,
  })

  await page.setViewportSize({ width: 390, height: 844 })
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', 390)
  await page.screenshot({
    path: '/tmp/mjl-activity-finance-mobile.png',
    fullPage: true,
  })

  execution.works_completed = true
  financeRequests = {
    ...empty,
    count: 1,
    data: [
      {
        id: 'request-1',
        submitter_name: 'Aïcha HOUNKPATIN',
        amount: '650000',
        state: 'submitted',
        submitted_at: '2026-09-28T10:00:00Z',
        decisions: [
          {
            id: 'decision-1',
            stage: 'supervisor',
            outcome: 'prevalidated',
            actor_name: 'Clarisse AKPON',
            decided_at: '2026-09-29T11:30:00Z',
          },
        ],
        allowed_actions: ['read'],
      },
    ],
  }
  execution.virement_context.disbursement_state = 'submitted'
  await page.setViewportSize({ width: 1846, height: 970 })
  await page.reload()
  await expect(
    financialSituation.getByText('Autorisation en cours'),
  ).toBeVisible()
  await expect(
    page.getByRole('columnheader', { name: 'Demande / date' }),
  ).toBeVisible()
  await expect(page.getByText(/Clarisse AKPON/)).toHaveCount(0)
  await page
    .getByRole('region', { name: 'Demandes financières' })
    .getByRole('button', { name: 'Consulter' })
    .click()
  const requestDialog = page.getByRole('dialog', {
    name: 'Demande de décaissement',
  })
  await expect(requestDialog).toBeVisible()
  await expect(
    requestDialog.getByText('Décision prise par: Clarisse AKPON'),
  ).toBeVisible()
  await expect(requestDialog.getByText(/Type de demande/)).toHaveCount(0)
  await page.screenshot({
    path: '/tmp/mjl-activity-request-drawer.png',
    fullPage: true,
  })
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', 390)
  await expect(requestDialog).toBeVisible()
  await page.screenshot({ path: '/tmp/phase2-financial-mobile.png' })
  await page.getByRole('button', { name: 'Fermer', exact: true }).click()

  financeRequests = {
    ...financeRequests,
    data: [{ ...financeRequests.data[0], state: 'approved' }],
  }
  execution.virement_context = {
    ...execution.virement_context,
    disbursement_request_id: 'request-1',
    disbursement_state: 'approved',
    authorized_amount: '650000',
    amount: '650000',
  }
  await page.reload()
  await expect(
    financialSituation
      .getByText('Montant autorisé')
      .locator('..')
      .getByText('650 000 F CFA', { exact: true }),
  ).toBeVisible()

  await page.setViewportSize({ width: 1846, height: 970 })
  await page.goto('/execution/activities/activity-1')
  await expect(
    page.getByRole('heading', { name: 'Programmation' }),
  ).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Tâches' })).toBeVisible()
  await expect(
    page.getByRole('heading', { name: 'Budget et validation' }),
  ).toBeVisible()
  await expect(
    page
      .getByRole('heading', { name: 'Budget et validation' })
      .locator('..')
      .getByText('Montant prévu', { exact: true }),
  ).toBeVisible()
  await expect(page.getByText(/Montant prévu · révision/i)).toHaveCount(0)
  await page.screenshot({
    path: '/tmp/mjl-activity-programming.png',
    fullPage: true,
  })

  executionFails = true
  await page.goto('/execution/activities/activity-1')
  await expect(
    page.getByText('Le suivi de réalisation est temporairement indisponible.'),
  ).toBeVisible()
})

test('partial Subtask progress survives save and reload', async ({ page }) => {
  let current = structuredClone(execution)
  current.version = 6
  current.tasks[1].subtasks[1] = {
    ...current.tasks[1].subtasks[1],
    progress: '0.00',
    allowed_actions: ['record'],
  }
  current.tasks[1].subtasks[0] = {
    ...current.tasks[1].subtasks[0],
    progress: '0.00',
  }
  const writes = []
  await page.route('**/api/v1/**', (route) => {
    const request = route.request()
    const path = new URL(request.url()).pathname
    if (path === '/api/v1/auth/session')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'csrf',
          user: {
            id: 'agent',
            full_name: 'Aïcha HOUNKPATIN',
            email: 'aicha@example.test',
            role: 'AGENT_SAISIE',
          },
          expires_at: new Date(Date.now() + 60000).toISOString(),
        },
      })
    if (
      path ===
        '/api/v1/activities/activity-1/tasks/task-2/subtasks/subtask-2/execution/' &&
      request.method() === 'PATCH'
    ) {
      const body = request.postDataJSON()
      writes.push(body)
      current = structuredClone(current)
      current.version += 1
      current.tasks[1].subtasks[1] = {
        ...current.tasks[1].subtasks[1],
        progress: `${Number(body.progress).toFixed(2)}`,
        execution_started_at: '2026-12-02T09:00:00Z',
        execution_completed: body.execution_completed,
        actual_spent: body.actual_spent,
        execution_observation: body.execution_observation,
      }
      return route.fulfill({ json: current })
    }
    if (path === '/api/v1/activities/activity-1/execution/')
      return route.fulfill({ json: current })
    if (path === '/api/v1/activities/activity-1/')
      return route.fulfill({ json: { ...activity, tasks: current.tasks } })
    return route.fulfill({ json: empty })
  })

  await page.goto('/execution/activities/activity-1#realization')
  await page.getByRole('button', { name: 'Développer' }).click()
  await page
    .getByRole('button', { name: 'Renseigner Compte rendu des missions' })
    .click()
  const dialog = page.getByRole('dialog', {
    name: 'Compte rendu des missions',
  })
  const progress = dialog.getByLabel('Avancement physique (%)')
  await expect(progress).toHaveAttribute('step', '1')
  await progress.fill('25')
  await dialog.getByRole('button', { name: 'Enregistrer' }).click()
  await expect(page.getByText('25 %', { exact: true })).toBeVisible()

  await page.reload()
  await page.getByRole('button', { name: 'Développer' }).click()
  await page
    .getByRole('button', { name: 'Modifier Compte rendu des missions' })
    .click()
  await expect(
    page
      .getByRole('dialog', { name: 'Compte rendu des missions' })
      .getByLabel('Avancement physique (%)'),
  ).toHaveValue('25')
  expect(writes).toEqual([
    expect.objectContaining({
      progress: '25',
      execution_completed: false,
      actual_spent: null,
    }),
  ])
})
