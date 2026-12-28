import { test, expect } from '@playwright/test'

const list = (data = [], next = null, previous = null) => ({
  object: 'list',
  count: data.length,
  data,
  next,
  previous,
})
const projects = [
  {
    id: 'one',
    name: 'Protection des enfants et accompagnement des acteurs de la justice dans les communes',
    partner_name: 'UNICEF',
  },
  { id: 'two', name: 'Accès à la justice', partner_name: 'Union européenne' },
]

for (const module of ['planning', 'execution']) {
  test(`${module}: project pagination, year selection and recovery on mobile`, async ({
    page,
  }) => {
    const unexpected = []
    let failDestination = true
    await page.route('**/api/v1/**', async (route) => {
      const url = new URL(route.request().url())
      const path = url.pathname
      if (path === '/api/v1/auth/session')
        return route.fulfill({
          json: {
            state: 'verified',
            csrf: 'fixture',
            user: {
              id: 'agent',
              role: 'AGENT_SAISIE',
              email: 'agent@example.test',
              full_name: 'Agent Test',
            },
            expires_at: new Date(Date.now() + 3600000).toISOString(),
          },
        })
      if (path === '/api/v1/projects/')
        return route.fulfill({
          json: url.searchParams.has('cursor')
            ? list([projects[1]], null, '/api/v1/projects/')
            : list([projects[0]], '/api/v1/projects/?cursor=second'),
        })
      const project = projects.find((row) =>
        path.startsWith(`/api/v1/projects/${row.id}/`),
      )
      if (project) {
        const years = [2027, 2026].map((year) => ({
          id: `${project.id}-${year}`,
          year,
          project_id: project.id,
          name: `PTA ${year}`,
          allowed_actions: ['read'],
        }))
        if (path.endsWith('/ptas/')) {
          if (project.id === 'two' && failDestination)
            return route.fulfill({ status: 503, json: {} })
          return route.fulfill({ json: list(years) })
        }
        if (path === `/api/v1/projects/${project.id}/`)
          return route.fulfill({ json: project })
        const year = Number(path.split('/').at(-2))
        return route.fulfill({
          json: {
            project,
            year,
            pta: years.find((row) => row.year === year),
            summary: {
              activities: 0,
              approved: 0,
              review: 0,
              correction: 0,
              draft: 0,
              approved_allocation: '0',
            },
            approved_plan: { activity_count: 0, allocation: '0' },
            allowed_actions: ['read'],
          },
        })
      }
      if (
        /^\/api\/v1\/ptas\/.*\/(activities|execution|activity-agents|agents)\/$/.test(
          path,
        ) ||
        path === '/api/v1/notifications/'
      )
        return route.fulfill({ json: list() })
      unexpected.push(path)
      return route.fulfill({ status: 500, json: {} })
    })
    await page.setViewportSize({ width: 390, height: 844 })
    await page.goto(
      module === 'planning'
        ? '/projects/one/ptas/2027'
        : '/execution?project=one&pta=one-2027',
    )
    const selector = page.getByRole('region', {
      name: 'Choix du projet et du PTA',
    })
    const project = selector.getByRole('combobox', {
      name: 'Projet',
      exact: true,
    })
    const year = selector.getByRole('combobox', { name: 'Année du PTA' })
    await expect(project).toContainText(projects[0].name)
    await expect(year).toContainText('2027')
    await expect(page.locator('body')).toHaveJSProperty('scrollWidth', 390)
    await year.click()
    await page.getByRole('option', { name: '2026', exact: true }).click()
    await expect(year).toContainText('2026')
    await selector.getByRole('button', { name: 'Suivant' }).click()
    await expect(project).toContainText(projects[0].name)
    await project.click()
    await page
      .getByRole('option', { name: projects[1].name, exact: true })
      .click()
    await expect(
      selector.getByRole('button', { name: 'Conserver le projet actuel' }),
    ).toBeVisible()
    await expect(project).toContainText(projects[0].name)
    failDestination = false
    await selector.getByRole('button', { name: /Réessayer/ }).click()
    await expect(project).toContainText(projects[1].name)
    await expect(year).toContainText('2026')
    await page.screenshot({ path: `/tmp/phase2-selector-${module}-mobile.png` })
    await page.setViewportSize({ width: 1440, height: 900 })
    await page.screenshot({
      path: `/tmp/phase2-selector-${module}-desktop.png`,
    })
    await page.reload()
    await expect(project).toContainText(projects[1].name)
    await expect(year).toContainText('2026')
    await page.goBack()
    await expect(project).toContainText(projects[0].name)
    expect(unexpected).toEqual([])
  })
}
