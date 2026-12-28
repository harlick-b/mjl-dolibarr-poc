import { test, expect } from '@playwright/test'

const metric = (value) => ({ value, availability: 'complete', reason: null })
const list = (data) => ({
  object: 'list',
  count: data.length,
  data,
  next: null,
  previous: null,
})
const historical = {
  value: null,
  availability: 'unavailable',
  reason: 'historical_data_unavailable',
}
const moneyKeys = [
  'approved_budget',
  'authorized_disbursements',
  'authorized_transfers',
  'confirmed_transfers',
  'recorded_spending',
  'accepted_spending',
  'pending_returns',
  'completed_returns',
]

async function dashboard(page, role) {
  const calls = []
  const projects = [
    { id: 'one', label: 'Accès à la justice' },
    { id: 'two', label: 'Formation des juridictions' },
  ]
  const partners = [
    { id: 'partner-one', label: 'Partenaire Un' },
    { id: 'partner-two', label: 'Partenaire Deux' },
  ]
  await page.route('**/api/v1/**', async (route) => {
    const url = new URL(route.request().url())
    calls.push(url.pathname)
    let body = list([])
    if (url.pathname === '/api/v1/auth/session')
      body = {
        state: 'verified',
        csrf: 'fixture',
        user: {
          id: 'actor',
          full_name: 'Jeanne Martin',
          email: 'actor@example.test',
          role,
        },
        expires_at: new Date(Date.now() + 86400000).toISOString(),
      }
    if (url.pathname === '/api/v1/dashboard/options/') {
      const kind = url.searchParams.get('kind')
      const choices =
        kind === 'project'
          ? projects
          : kind === 'partner'
            ? partners
            : [2026, 2025].map((year) => ({
                id: String(year),
                label: String(year),
              }))
      body = list(
        url.searchParams.has('selected')
          ? choices.filter((row) => row.id === url.searchParams.get('selected'))
          : choices,
      )
    }
    if (url.pathname === '/api/v1/dashboard/') {
      const period = url.searchParams.get('view') === 'period'
      const values = Object.fromEntries(
        moneyKeys.map((key) => [key, metric('0')]),
      )
      const total = {
        ...values,
        approved_budget: metric('1000000'),
        recorded_spending: period ? historical : metric('140000'),
        accepted_spending: period ? historical : metric('0'),
        financial_rate: metric('14.0'),
      }
      const comparison = projects.map((project, index) => ({
        id: project.id,
        name: project.label,
        partner_name: partners[index].label,
        metrics: {
          ...values,
          approved_budget: metric(index ? '900000' : '100000'),
          recorded_spending: period
            ? historical
            : metric(index ? '90000' : '50000'),
          accepted_spending: period ? historical : metric('0'),
          financial_rate: metric(index ? '10.0' : '50.0'),
        },
      }))
      body = {
        object: 'dashboard_report',
        scope: { view: period ? 'period' : 'pta', year: 2026 },
        metrics: period
          ? {
              authorized_disbursements: metric('0'),
              confirmed_transfers: metric('0'),
              recorded_spending: historical,
              accepted_spending: historical,
            }
          : {
              approved_budget: total.approved_budget,
              recorded_spending: total.recorded_spending,
              financial_rate: total.financial_rate,
              mean_physical_progress: {
                ...metric(null),
                sum_basis_points: '18000',
                activity_count: 3,
              },
            },
        total,
        comparison: list(comparison),
        can_group_by_partner: false,
        ...(!period
          ? {
              physical: {
                total: 3,
                not_started: 1,
                in_progress: 1,
                completed: 1,
                closed: 0,
                overdue: 1,
              },
            }
          : {}),
      }
    }
    if (url.pathname === '/api/v1/dashboard/attention/')
      body = {
        ...list(
          [
            'Formation des équipes',
            'Rencontres départementales',
            'Suivi des points d’accès au droit',
          ].map((name, index) => ({
            activity_id: `activity-${index}`,
            name,
            reason:
              role === 'AGENT_SAISIE'
                ? 'draft_to_complete'
                : role === 'AGENT_VERIFICATEUR'
                  ? 'planning_prevalidation'
                  : 'planning_approval',
            action: role === 'AGENT_SAISIE' ? 'edit' : 'review_planning',
            destination: 'planning',
          })),
        ),
        count: 4,
      }
    await route.fulfill({ json: body })
  })
  return calls
}

for (const [role, label] of [
  ['AGENT_SAISIE', 'agent'],
  ['AGENT_VERIFICATEUR', 'superviseur'],
  ['VALIDATEUR_DEFINITIF', 'validateur'],
]) {
  test(`${label}: reference layout, label help and narrow reporting`, async ({
    page,
  }) => {
    const errors = []
    page.on('pageerror', (error) => errors.push(error.message))
    const calls = await dashboard(page, role)
    await page.setViewportSize({ width: 1848, height: 974 })
    await page.goto('/dashboard?year=2026')
    await expect(
      page.getByRole('button', {
        name: 'Avancement physique moyen : 60 %',
        exact: true,
      }),
    ).toBeVisible()
    await expect(
      page.getByText('Formation des équipes', { exact: true }),
    ).toBeVisible()
    await expect(page.getByText('?', { exact: true })).toHaveCount(0)
    const headings = await page.locator('main h2').allTextContents()
    expect(headings).toEqual(
      role === 'VALIDATEUR_DEFINITIF'
        ? [
            'Situation financière',
            'Exécution des activités',
            'À votre attention',
          ]
        : [
            'À votre attention',
            'Exécution des activités',
            'Situation financière',
          ],
    )
    await page.screenshot({
      path: `/tmp/dashboard-corrected-${label}.png`,
      fullPage: true,
    })
    const help = page.getByRole('button', {
      name: 'Taux d’exécution financière',
      exact: true,
    })
    await help.focus()
    await page.keyboard.press('Enter')
    await expect(
      page.getByRole('dialog', { name: 'Taux d’exécution financière' }),
    ).toContainText('Dépenses enregistrées rapportées au budget approuvé.')
    await page.keyboard.press('Escape')
    await expect(help).toBeFocused()
    for (const width of [768, 390]) {
      await page.setViewportSize({ width, height: 900 })
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true)
      await expect(
        page.getByRole('columnheader', { name: 'Total', exact: true }),
      ).toBeVisible()
      await page.screenshot({
        path: `/tmp/dashboard-corrected-${label}-${width}.png`,
        fullPage: true,
      })
    }
    const count = calls.filter(
      (path) => path === '/api/v1/dashboard/attention/',
    ).length
    await page
      .getByRole('button', { name: 'Bilan financier par période', exact: true })
      .click()
    await expect(
      page.getByRole('heading', {
        name: 'Opérations financières de la période',
      }),
    ).toBeVisible()
    await expect(
      page.getByRole('heading', { name: 'À votre attention' }),
    ).toHaveCount(0)
    await expect(
      page.getByRole('button', {
        name: 'Dépenses enregistrées : Indisponible',
        exact: true,
      }),
    ).toBeVisible()
    expect(
      calls.filter((path) => path === '/api/v1/dashboard/attention/').length,
    ).toBe(count)
    await page.screenshot({
      path: `/tmp/dashboard-corrected-${label}-period-mobile.png`,
      fullPage: true,
    })
    await page.setViewportSize({ width: 1848, height: 974 })
    await page.screenshot({
      path: `/tmp/dashboard-corrected-${label}-period.png`,
      fullPage: true,
    })
    expect(errors).toEqual([])
  })
}
