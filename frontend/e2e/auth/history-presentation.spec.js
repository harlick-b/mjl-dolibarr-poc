import { test, expect } from '@playwright/test'

async function historyFixture(
  page,
  role = 'VALIDATEUR_DEFINITIF',
  long = false,
  groupOverrides = {},
) {
  const activity = {
    id: 'activity-1',
    name: 'Formation des agents communaux',
    reference: 'ACT-001',
    approved_revision_id: 'revision-1',
  }
  const event = {
    id: 1,
    action: 'activity.submit',
    label: 'Activité soumise',
    occurred_at: '2026-12-04T09:00:00Z',
    actor: { full_name: 'Anne Martin', email: 'anne@example.test' },
    activity,
    changes: long
      ? Array.from({ length: 30 }, (_, index) => ({
          field: `Tâche ${index + 1} · Description`,
          before: 'Description initiale',
          after: `Description corrigée ${'TexteTrèsLongSansEspace'.repeat(30)}`,
        }))
      : [],
    facts: [],
    reason: null,
    subject: activity.name,
    outcome: 'ok',
  }
  const group = {
    record_type: 'disbursement_request',
    record_id: 'request-1',
    name: 'Demande de décaissement',
    label: 'Demande de décaissement',
    reference: null,
    project: { id: 'project-1', name: 'Projet communal' },
    activity,
    current_status_label: 'Approuvée',
    latest_event: event,
    event_count: 1,
    ...groupOverrides,
  }
  await page.route('**/api/v1/**', async (route) => {
    const url = new URL(route.request().url())
    let body = {
      object: 'list',
      count: 0,
      data: [],
      next: null,
      previous: null,
    }
    if (url.pathname.includes('/auth/session'))
      body = {
        state: 'verified',
        csrf: 'test',
        user: { id: 'reader', email: 'reader@example.test', role },
        expires_at: new Date(Date.now() + 3600000).toISOString(),
      }
    else if (url.pathname.includes('/filter-options'))
      body = {
        ...body,
        count: 1,
        data: [{ id: 'project-1', label: 'Projet communal' }],
      }
    else if (
      url.pathname.includes('/events/') ||
      url.pathname === '/api/v1/audit-events/'
    )
      body =
        url.searchParams.get('q') === 'absent'
          ? body
          : { ...body, count: 1, data: [event] }
    else if (url.pathname === '/api/v1/audit-groups/')
      body =
        url.searchParams.get('q') === 'absent'
          ? body
          : { ...body, count: 1, data: [group] }
    await route.fulfill({ json: body })
  })
}

test('History keeps readable request context and a bounded drawer at desktop and mobile widths', async ({
  page,
}, testInfo) => {
  await historyFixture(page)
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/history')
  await expect(
    page.getByText('ACT-001 — Formation des agents communaux'),
  ).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath('history-desktop.png') })
  await page.getByRole('button', { name: 'Filtres', exact: true }).click()
  const filters = page.getByRole('dialog', { name: 'Filtres de l’historique' })
  await expect(
    filters.getByRole('combobox', { name: 'Type de dossier' }),
  ).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath('history-filters.png') })
  await page.keyboard.press('Escape')
  await expect(filters).toHaveCount(0)
  await expect(
    page.getByRole('button', { name: 'Filtres', exact: true }),
  ).toBeFocused()
  await page.getByRole('button', { name: 'Consulter' }).click()
  const drawer = page.getByRole('dialog', {
    name: 'Demande de décaissement',
    exact: true,
  })
  await expect(drawer.getByText(/Soumis par Anne Martin/)).toBeVisible()
  await expect(drawer).toHaveCSS('width', '700px')
  await page.screenshot({ path: testInfo.outputPath('history-drawer.png') })
  await page.setViewportSize({ width: 390, height: 720 })
  await expect(drawer).toHaveCSS('width', '390px')
  await page.screenshot({ path: testInfo.outputPath('history-mobile.png') })
  await page.keyboard.press('Escape')
  await expect(page.getByRole('button', { name: 'Consulter' })).toBeFocused()
})

test('Admin removed filters stay removed when reopening and applying the panel', async ({
  page,
}) => {
  await historyFixture(page, 'ADMIN_PLATEFORME')
  await page.goto('/history?project=project-1')
  await page.getByRole('button', { name: /Projet : Projet communal/ }).click()
  await expect(page).not.toHaveURL(/project=/)
  await page.getByRole('button', { name: 'Filtres', exact: true }).click()
  await page.getByRole('button', { name: 'Appliquer', exact: true }).click()
  await expect(page).not.toHaveURL(/project=/)
})

test('Search survives opening filters and ignores dismissed filter edits', async ({
  page,
}) => {
  await historyFixture(page)
  await page.goto('/history')
  const search = page.getByRole('textbox', {
    name: 'Rechercher une action, un utilisateur ou un élément',
    exact: true,
  })
  await search.fill('formation')
  await page.getByRole('button', { name: 'Filtres', exact: true }).click()
  await expect(search).toHaveValue('formation')
  await page.getByRole('combobox', { name: 'Type de dossier' }).click()
  await page
    .getByRole('option', { name: 'Demande de virement', exact: true })
    .click()
  await page.keyboard.press('Escape')
  await search.press('Enter')
  await expect(page).toHaveURL(/q=formation/)
  await expect(page).not.toHaveURL(/record_type=/)
})

test('Activity drawer distinguishes an approved baseline from a draft modification', async ({
  page,
}) => {
  await historyFixture(page, 'VALIDATEUR_DEFINITIF', false, {
    record_type: 'activity',
    name: 'Formation des agents communaux',
    current_status_label: 'Réalisation à compléter',
    activity_context: {
      state: 'amendment_draft',
      approved_revision_id: 'revision-1',
      current_revision_id: 'revision-2',
      amendment_id: 'amendment-1',
      withdrawal_id: null,
      transfer_id: null,
    },
  })
  await page.goto('/history')
  await page.getByRole('button', { name: 'Consulter' }).click()
  const drawer = page.getByRole('dialog', {
    name: 'Formation des agents communaux',
    exact: true,
  })
  await expect(
    drawer.getByText('Réalisation à compléter', { exact: true }),
  ).toBeVisible()
  await expect(
    drawer.getByText('Programmation approuvée conservée', { exact: true }),
  ).toBeVisible()
  await expect(
    drawer.getByText('Modification en préparation', { exact: true }),
  ).toBeVisible()
  await expect(drawer).not.toContainText('revision-2')
})

test('Admin Activity search uses Activity wording rather than Agent wording', async ({
  page,
}) => {
  await historyFixture(page, 'ADMIN_PLATEFORME')
  await page.goto('/history')
  await page.getByRole('button', { name: 'Filtres', exact: true }).click()
  await page
    .getByText('Activité', { exact: true })
    .locator('..')
    .getByRole('button')
    .click()
  await expect(
    page.getByRole('button', { name: 'Fermer Activité', exact: true }),
  ).toBeVisible()
  await expect(page.getByText('Agent affecté', { exact: true })).toHaveCount(0)
})

test('Validator can reset rejected filters and correct a reversed date range before applying', async ({
  page,
}) => {
  await historyFixture(page)
  await page.route('**/api/v1/audit-groups/**', async (route) => {
    const params = new URL(route.request().url()).searchParams
    if (
      params.get('date_from') > params.get('date_to') &&
      params.has('date_to')
    ) {
      await route.fulfill({
        status: 422,
        json: { code: 'input_invalid', message: 'Vérifiez les dates.' },
      })
    } else await route.fallback()
  })
  await page.goto('/history?date_from=2026-12-20&date_to=2026-12-01')
  await page.getByRole('button', { name: 'Réinitialiser', exact: true }).click()
  await expect(
    page.getByRole('columnheader', { name: 'Dossier', exact: true }),
  ).toBeVisible()
  await page.getByRole('button', { name: 'Filtres', exact: true }).click()
  await page.getByRole('button', { name: /^Date de début de période/ }).click()
  await page
    .getByLabel('Date de début de période', { exact: true })
    .fill('2026-12-20')
  await page.getByRole('button', { name: /^Date de fin de période/ }).click()
  await page
    .getByLabel('Date de fin de période', { exact: true })
    .fill('2026-12-01')
  await page.getByRole('button', { name: 'Appliquer', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText(
    'La date de fin doit être égale ou postérieure à la date de début.',
  )
  await expect(page).not.toHaveURL(/date_from=/)
  await page
    .getByRole('dialog', { name: 'Filtres de l’historique' })
    .getByRole('button', { name: 'Réinitialiser', exact: true })
    .click()
  await expect(page.getByRole('alert')).toHaveCount(0)
})

test('Admin Reset then Apply clears applied filters and keeps the table headers', async ({
  page,
}, testInfo) => {
  await historyFixture(page, 'ADMIN_PLATEFORME')
  await page.goto('/history?project=project-1')
  await page.getByRole('button', { name: 'Filtres', exact: true }).click()
  const panel = page.getByRole('dialog', { name: 'Filtres de l’historique' })
  await panel
    .getByRole('button', { name: 'Réinitialiser', exact: true })
    .click()
  await panel.getByRole('button', { name: 'Appliquer', exact: true }).click()
  await expect(page).not.toHaveURL(/project=/)
  await expect(
    page.getByRole('columnheader', { name: 'Consultation' }),
  ).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath('history-admin.png') })
  await page.goto('/history?q=absent')
  await expect(
    page.getByRole('columnheader', { name: 'Date', exact: true }),
  ).toBeVisible()
  await expect(
    page.getByText(
      'Aucun événement ne correspond à votre recherche ou aux filtres sélectionnés.',
    ),
  ).toBeVisible()
})

test('Admin long changes remain contained and the last change stays reachable on mobile', async ({
  page,
}, testInfo) => {
  await historyFixture(page, 'ADMIN_PLATEFORME', true)
  await page.setViewportSize({ width: 390, height: 720 })
  await page.goto('/history')
  await page.getByRole('button', { name: 'Consulter' }).click()
  const drawer = page.getByRole('dialog', {
    name: 'Activité soumise',
    exact: true,
  })
  await expect(drawer).toHaveCSS('width', '390px')
  await expect(drawer).toBeVisible()
  const last = drawer.getByText('Tâche 30, Description', { exact: true })
  await last.scrollIntoViewIfNeeded()
  await expect(last).toBeVisible()
  const value = drawer.getByText(/^Description corrigée/).last()
  const valueBox = await value.boundingBox()
  expect(valueBox.x + valueBox.width).toBeLessThanOrEqual(390)
  expect(
    await value.evaluate(
      (element) => element.scrollWidth <= element.clientWidth,
    ),
  ).toBe(true)
  expect(
    await drawer.evaluate(
      (element) => element.scrollWidth <= element.clientWidth,
    ),
  ).toBe(true)
  await page.screenshot({
    path: testInfo.outputPath('history-admin-long-mobile.png'),
  })
  await page.keyboard.press('Escape')
  await expect(page.getByRole('button', { name: 'Consulter' })).toBeFocused()
})

test('History filtered empty results retain headers and explain the empty selection', async ({
  page,
}) => {
  await historyFixture(page)
  await page.goto('/history?q=absent')
  await expect(
    page.getByRole('columnheader', { name: 'Dossier', exact: true }),
  ).toBeVisible()
  await expect(
    page.getByText(
      'Aucun événement ne correspond à votre recherche ou aux filtres sélectionnés.',
    ),
  ).toBeVisible()
})
