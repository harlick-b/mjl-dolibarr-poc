import { test, expect } from '@playwright/test'

async function adminFixture(page) {
  await page.route('**/api/v1/**', async (route) => {
    const url = new URL(route.request().url())
    let body = {
      count: 0,
      data: [],
      next: null,
      previous: null,
      object: 'list',
    }
    if (url.pathname === '/api/v1/auth/session')
      body = {
        state: 'verified',
        csrf: 'test',
        user: {
          id: 'admin',
          email: 'admin@example.test',
          role: 'ADMIN_PLATEFORME',
        },
        expires_at: new Date(Date.now() + 3600000).toISOString(),
      }
    if (url.pathname === '/api/v1/auth/profile/')
      body = {
        full_name: 'Admin Test',
        first_name: 'Admin',
        last_name: 'Test',
        email: 'admin@example.test',
        role: 'ADMIN_PLATEFORME',
      }
    if (url.pathname === '/api/v1/access/users')
      body = {
        items: url.searchParams.has('q')
          ? []
          : [
              {
                id: 'admin',
                full_name: 'Admin Test',
                email: 'admin@example.test',
                role: 'ADMIN_PLATEFORME',
                state: 'active',
                version: 1,
              },
              {
                id: 'agent',
                full_name: 'Agent Test',
                email: 'agent@example.test',
                role: 'AGENT_SAISIE',
                state: 'active',
                version: 1,
              },
            ],
        total: url.searchParams.has('q') ? 0 : 2,
        page: 1,
        size: 20,
      }
    if (url.pathname === '/api/v1/access/roles/')
      body = {
        ...body,
        count: 1,
        data: [{ id: 'AGENT_SAISIE', name: 'Agent de saisie', active: true }],
      }

    await route.fulfill({ json: body })
  })
}

test('Admin lands on a clean URL and filters remain shareable with browser history', async ({
  page,
}) => {
  await adminFixture(page)
  await page.goto('/')
  await expect(page).toHaveURL(
    (url) =>
      url.pathname === '/access/users' && url.search === '' && url.hash === '',
  )
  await expect(
    page.getByRole('table', { name: 'Comptes utilisateurs' }),
  ).toBeVisible()
  await expect(
    page
      .getByRole('navigation', { name: 'Administration' })
      .getByRole('link', { name: 'Historique' }),
  ).toBeVisible()
  await expect(
    page.getByRole('link', { name: 'Utilisateurs', exact: true }),
  ).toHaveAttribute('aria-current', 'page')
  await expect(
    page.getByRole('columnheader', { name: 'Accès à SIGRE' }),
  ).toBeVisible()
  await expect(page).toHaveTitle('Utilisateurs - SIGRE')
  await page.setViewportSize({ width: 1850, height: 969 })
  await page.screenshot({ path: '/tmp/mjl-admin-users.png', fullPage: true })
  await page
    .getByRole('searchbox', { name: 'Rechercher un utilisateur…' })
    .fill('absent@example.test')
  await expect(page).toHaveURL(
    (url) =>
      url.pathname === '/access/users' &&
      url.searchParams.size === 1 &&
      url.searchParams.get('q') === 'absent@example.test',
  )
  await expect(
    page.getByRole('heading', { name: 'Aucun résultat' }),
  ).toBeVisible()
  await page.getByRole('button', { name: 'Réinitialiser' }).click()
  await expect(page).toHaveURL(
    (url) =>
      url.pathname === '/access/users' && url.search === '' && url.hash === '',
  )
  await page.goBack()
  await expect(
    page.getByRole('searchbox', { name: 'Rechercher un utilisateur…' }),
  ).toHaveValue('absent@example.test')
  await page.goForward()
  await expect(page).toHaveURL(
    (url) =>
      url.pathname === '/access/users' && url.search === '' && url.hash === '',
  )
  await expect(page.getByRole('combobox', { name: 'Rôle' })).toBeVisible()
  await expect(page.getByLabel('État du compte')).toHaveCount(0)
  await page.getByRole('combobox', { name: 'Rôle' }).click()
  await page
    .getByRole('option', { name: 'Agent de saisie', exact: true })
    .click()
  await expect(page).toHaveURL(/role=AGENT_SAISIE/)
  await expect(page.getByRole('combobox', { name: 'Rôle' })).toBeVisible()
  await page.screenshot({
    path: '/tmp/mjl-admin-users-filter.png',
    fullPage: true,
  })
})

test('Admin account and history retain the same navigation and Users fits a narrow viewport', async ({
  page,
}) => {
  await adminFixture(page)
  await page.goto('/access/users')
  await page.getByRole('button', { name: 'Mon compte', exact: true }).click()
  await page.getByRole('menuitem', { name: 'Mon profil', exact: true }).click()
  await expect(
    page.getByRole('heading', { name: 'Mon profil', exact: true }),
  ).toBeVisible()
  await expect(
    page.getByRole('navigation', { name: 'Administration' }),
  ).toBeVisible()
  await page.getByRole('link', { name: 'Historique', exact: true }).click()
  await expect(page).toHaveURL(
    (url) =>
      url.pathname === '/history' && url.search === '' && url.hash === '',
  )
  await expect(
    page.getByRole('navigation', { name: 'Administration' }),
  ).toBeVisible()
  await expect(
    page.getByRole('link', { name: 'Planification', exact: true }),
  ).toHaveCount(0)
  await page
    .getByRole('navigation', { name: 'Administration' })
    .getByRole('link', { name: 'Administration', exact: true })
    .click()
  await page.setViewportSize({ width: 375, height: 812 })
  await expect(
    page.getByRole('table', { name: 'Comptes utilisateurs' }),
  ).toBeVisible()
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true)
})

test('Admin history masks the sidebar identity on offline and cross-tab invalidation', async ({
  page,
  context,
}) => {
  await adminFixture(page)
  let hold = false
  let release
  await page.route('**/api/v1/auth/session', async (route) => {
    if (hold)
      await new Promise((resolve) => {
        release = resolve
      })
    await route.fulfill({
      json: {
        state: 'verified',
        csrf: 'test',
        user: {
          id: 'admin',
          email: 'admin@example.test',
          role: 'ADMIN_PLATEFORME',
        },
        expires_at: new Date(Date.now() + 3600000).toISOString(),
      },
    })
  })
  await page.goto('/history')
  await expect(
    page.getByRole('button', { name: 'Mon compte', exact: true }),
  ).toBeVisible()
  await context.setOffline(true)
  await expect(
    page.getByRole('button', { name: 'Mon compte', exact: true }),
  ).toHaveCount(0)
  await context.setOffline(false)
  await expect(
    page.getByRole('button', { name: 'Mon compte', exact: true }),
  ).toBeVisible()
  hold = true
  await page.evaluate(() => {
    const channel = new BroadcastChannel('mjl-auth')
    channel.postMessage('changed')
    channel.close()
  })
  await expect(
    page.getByRole('button', { name: 'Mon compte', exact: true }),
  ).toHaveCount(0)
  await expect.poll(() => typeof release).toBe('function')
  release()
  await expect(
    page.getByRole('button', { name: 'Mon compte', exact: true }),
  ).toBeVisible()
})

test('session service failure clears protected users and returns to login', async ({
  page,
}) => {
  let releaseInitialRead
  let sessionReads = 0
  let logoutRequests = 0
  await adminFixture(page)
  await page.route('**/api/v1/auth/session', async (route) => {
    if (route.request().method() !== 'GET')
      throw new Error(`Unexpected session method: ${route.request().method()}`)
    sessionReads += 1
    if (sessionReads === 1)
      await new Promise((resolve) => {
        releaseInitialRead = resolve
      })
    await route.fulfill(
      sessionReads === 1
        ? { status: 503, json: {} }
        : { json: { state: 'anonymous', csrf: `fresh-${sessionReads}` } },
    )
  })
  await page.route('**/api/v1/auth/logout', async (route) => {
    if (route.request().method() !== 'POST')
      throw new Error(`Unexpected logout method: ${route.request().method()}`)
    logoutRequests += 1
    await route.fulfill({ status: 204 })
  })
  await page.goto('/access/users')
  await expect(
    page.getByRole('status', { name: 'Vérification de votre accès' }),
  ).toBeVisible()
  await expect(
    page.getByRole('table', { name: 'Comptes utilisateurs' }),
  ).toHaveCount(0)
  await expect.poll(() => typeof releaseInitialRead).toBe('function')
  releaseInitialRead()
  await expect(page).toHaveURL(/\/login$/)
  await expect(page.getByLabel('Mot de passe *', { exact: true })).toBeVisible()
  await expect(
    page.getByRole('table', { name: 'Comptes utilisateurs' }),
  ).toHaveCount(0)
  expect(sessionReads).toBe(3)
  expect(logoutRequests).toBe(1)
})

test('history shows the minimal page loader while its data loads', async ({
  page,
}) => {
  await adminFixture(page)
  let finish
  await page.route(
    /\/api\/v1\/audit-(events|groups)\/?(\?|$)/,
    async (route) => {
      await new Promise((resolve) => {
        finish = resolve
      })
      await route.fulfill({
        json: {
          object: 'list',
          count: 0,
          data: [],
          next: null,
          previous: null,
        },
      })
    },
  )
  await page.goto('/history')
  await expect(
    page.getByRole('status', { name: 'Chargement : Historique' }),
  ).toBeVisible()
  await expect(
    page.getByRole('heading', { name: 'Historique', exact: true }),
  ).toHaveCount(0)
  await expect.poll(() => typeof finish).toBe('function')
  finish()
  await expect(
    page.getByRole('heading', { name: 'Aucun événement' }),
  ).toBeVisible()
})

test('account hides identity behind access verification during its session check', async ({
  page,
}) => {
  await adminFixture(page)
  let finish
  await page.route('**/api/v1/auth/session', async (route) => {
    await new Promise((resolve) => {
      finish = resolve
    })
    await route.fulfill({
      json: {
        state: 'verified',
        csrf: 'test',
        user: {
          id: 'admin',
          email: 'admin@example.test',
          role: 'ADMIN_PLATEFORME',
        },
        expires_at: new Date(Date.now() + 3600000).toISOString(),
      },
    })
  })
  await page.goto('/identity')
  await expect(
    page.getByRole('status', { name: 'Vérification de votre accès' }),
  ).toBeVisible()
  await expect(
    page.getByText('admin@example.test', { exact: true }),
  ).toHaveCount(0)
  finish()
  await expect(
    page.getByRole('heading', { name: 'Mon profil', exact: true }),
  ).toBeVisible()
})
