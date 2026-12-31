import { expect, test } from '@playwright/test'

for (const width of [390, 1280]) {
  test(`admitted ministry account waits and logs out at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 850 })
    let signedIn = true
    const unexpected = []
    await page.route('**/api/v1/**', async (route) => {
      const path = new URL(route.request().url()).pathname
      if (
        path === '/api/v1/auth/logout' &&
        route.request().method() === 'POST'
      ) {
        signedIn = false
        return route.fulfill({ status: 204 })
      }
      if (path === '/api/v1/auth/session') {
        return route.fulfill({
          json: signedIn
            ? {
                state: 'verified',
                csrf: 'synthetic-csrf',
                user: {
                  id: 'waiting',
                  email: 'waiting@example.test',
                  role: null,
                  application_access: true,
                  identity_source: 'keycloak',
                },
                expires_at: new Date(Date.now() + 3600000).toISOString(),
              }
            : {
                state: 'anonymous',
                csrf: 'synthetic-new-csrf',
                sso: 'ready',
                standard_login_enabled: false,
              },
        })
      }
      unexpected.push(path)
      return route.fulfill({
        status: 403,
        json: { code: 'business_forbidden' },
      })
    })
    await page.goto('/planning')
    await expect(
      page.getByRole('heading', { name: 'Votre accès est en préparation' }),
    ).toBeVisible()
    await expect(page.getByRole('navigation')).toHaveCount(0)
    await expect(page).toHaveTitle(/Votre accès est en préparation/)
    await page.screenshot({ path: test.info().outputPath('waiting.png') })
    await page.getByRole('link', { name: 'Se déconnecter' }).click()
    await expect(page).toHaveURL(/\/login$/)
    await expect(
      page
        .getByRole('region', { name: 'Connexion ministère' })
        .getByRole('button', { name: 'Se connecter', exact: true }),
    ).toBeVisible()
    await expect(
      page.getByLabel('Mot de passe *', { exact: true }),
    ).toHaveCount(0)
    await expect(
      page.getByRole('textbox', { name: 'Adresse e-mail *', exact: true }),
    ).toHaveCount(0)
    expect(signedIn).toBe(false)
    expect(unexpected).toEqual([])
  })
}
