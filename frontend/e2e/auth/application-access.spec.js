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

test('Admin changes application access without deactivating the account', async ({
  page,
}) => {
  let user = {
    id: 'agent',
    email: 'agent@example.test',
    full_name: 'Access Agent',
    role: 'AGENT_SAISIE',
    state: 'active',
    version: 2,
    application_access: true,
    identity_source: 'standard',
  }
  const unexpected = []
  await page.route('**/api/v1/**', (route) => {
    const path = new URL(route.request().url()).pathname
    if (path === '/api/v1/auth/session')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'fixture',
          expires_at: new Date(Date.now() + 3600000).toISOString(),
          user: {
            id: 'admin',
            email: 'admin@example.test',
            role: 'ADMIN_PLATEFORME',
            application_access: true,
            identity_source: 'standard',
          },
        },
      })
    if (
      path === '/api/v1/access/users/agent/application-access' &&
      route.request().method() === 'PATCH'
    ) {
      expect(route.request().postDataJSON()).toEqual({
        expected_version: 2,
        application_access: false,
      })
      user = { ...user, application_access: false, version: 3 }
      return route.fulfill({ json: user })
    }
    if (path === '/api/v1/access/users')
      return route.fulfill({
        json: { items: [user], total: 1, page: 1, size: 20 },
      })
    unexpected.push(path)
    return route.fulfill({ status: 500, json: { code: 'unexpected_request' } })
  })
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/access/users')
  await page.getByRole('button', { name: 'Modifier l’accès' }).click()
  await expect(page.getByRole('dialog')).toBeVisible()
  await page.screenshot({
    path: '/tmp/phase4-access-mobile.png',
    fullPage: true,
  })
  await page
    .getByRole('checkbox', { name: 'Autoriser l’accès à SIGRE' })
    .uncheck()
  await page.getByRole('button', { name: 'Enregistrer' }).click()
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(page.getByRole('cell', { name: 'Retiré' })).toBeVisible()
  await expect(
    page.getByRole('cell', { name: 'Actif', exact: true }),
  ).toBeVisible()
  expect(unexpected).toEqual([])
})

test('Admin assigns a waiting account through the shared role modal on mobile', async ({
  page,
}) => {
  let user = {
    id: 'waiting-role',
    email: 'waiting@example.test',
    full_name: 'Waiting Role',
    role: null,
    state: 'active',
    version: 2,
    application_access: true,
    identity_source: 'standard',
  }
  const writes = []
  const unexpected = []
  await page.route('**/api/v1/**', (route) => {
    const path = new URL(route.request().url()).pathname
    if (path === '/api/v1/auth/session')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'fixture',
          expires_at: new Date(Date.now() + 3600000).toISOString(),
          user: {
            id: 'admin',
            email: 'admin@example.test',
            role: 'ADMIN_PLATEFORME',
            application_access: true,
            identity_source: 'standard',
          },
        },
      })
    if (
      path === '/api/v1/access/users/waiting-role' &&
      route.request().method() === 'PATCH'
    ) {
      const body = route.request().postDataJSON()
      writes.push(body)
      user = { ...user, role: body.role, version: 3 }
      return route.fulfill({ json: user })
    }
    if (path === '/api/v1/access/users')
      return route.fulfill({
        json: { items: [user], total: 1, page: 1, size: 20 },
      })
    unexpected.push(path)
    return route.fulfill({ status: 500, json: { code: 'unexpected_request' } })
  })
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/access/users')
  await page.getByRole('button', { name: 'Modifier le rôle' }).click()
  const dialog = page.getByRole('dialog', { name: 'Modifier le rôle' })
  await dialog.getByRole('button', { name: 'Confirmer le rôle' }).click()
  await expect(dialog.getByText('Choisissez un rôle.')).toBeVisible()
  expect(writes).toEqual([])
  await dialog.getByRole('combobox', { name: /^Nouveau rôle/ }).click()
  await page
    .getByRole('option', { name: 'Agent superviseur et prévalidateur' })
    .click()
  await page.screenshot({ path: '/tmp/phase4-role-mobile.png', fullPage: true })
  await dialog.getByRole('button', { name: 'Confirmer le rôle' }).click()
  await expect(dialog).toHaveCount(0)
  await expect(
    page.getByRole('cell', { name: 'Agent superviseur et prévalidateur' }),
  ).toBeVisible()
  expect(writes).toEqual([{ expected_version: 2, role: 'AGENT_VERIFICATEUR' }])
  expect(unexpected).toEqual([])
})
