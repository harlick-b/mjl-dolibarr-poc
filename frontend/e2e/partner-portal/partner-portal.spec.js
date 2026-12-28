import { test, expect } from '@playwright/test'

test('Partner pages stay disabled on desktop and mobile', async ({ page }) => {
  const unexpected = []
  await page.route('**/api/v1/**', (route) => {
    const path = new URL(route.request().url()).pathname
    if (path === '/api/v1/auth/session')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'fixture',
          user: {
            id: 'agent',
            email: 'agent@example.test',
            role: 'AGENT_SAISIE',
          },
          expires_at: new Date(Date.now() + 3600000).toISOString(),
        },
      })
    if (path === '/api/v1/notifications/')
      return route.fulfill({
        json: {
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        },
      })
    unexpected.push(path)
    return route.fulfill({ status: 500, json: { code: 'unexpected_request' } })
  })
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 })
    for (const path of ['/partner', '/partner/exports']) {
      await page.goto(path)
      await expect(
        page.getByRole('heading', { name: 'Accès refusé' }),
      ).toBeVisible()
      await expect(page.getByRole('link', { name: 'Mes projets' })).toHaveCount(
        0,
      )
    }
  }
  expect(unexpected).toEqual([])
})
