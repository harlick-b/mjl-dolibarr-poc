import { test, expect } from '@playwright/test'

test('waiting account cannot mount business pages and can log out on mobile', async ({
  page,
}) => {
  let verified = true
  const unexpected = []
  await page.route('**/api/v1/**', (route) => {
    const path = new URL(route.request().url()).pathname
    if (path === '/api/v1/auth/logout') {
      verified = false
      return route.fulfill({ status: 204 })
    }
    if (path === '/api/v1/auth/session')
      return route.fulfill({
        json: verified
          ? {
              state: 'verified',
              csrf: 'fixture',
              expires_at: new Date(Date.now() + 3600000).toISOString(),
              user: {
                id: 'waiting',
                email: 'waiting@example.test',
                role: null,
                application_access: true,
                identity_source: 'standard',
              },
            }
          : { state: 'anonymous', csrf: 'fixture' },
      })
    unexpected.push(path)
    return route.fulfill({ status: 500, json: { code: 'unexpected_request' } })
  })
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/planning')
  await expect(
    page.getByRole('heading', { name: 'Votre accès est en préparation' }),
  ).toBeVisible()
  await expect(page.getByRole('navigation')).toHaveCount(0)
  await page.screenshot({
    path: '/tmp/phase4-waiting-mobile.png',
    fullPage: true,
  })
  await page.getByRole('link', { name: 'Se déconnecter' }).click()
  await expect(page).toHaveURL(/\/login$/)
  expect(unexpected).toEqual([])
})
