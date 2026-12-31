import { test, expect } from '@playwright/test'

// Controlled API responses: this checks the current UI, not SSO provisioning or
// database persistence. Server authorization/link integrity has API coverage.
for (const width of [390, 1280]) {
  test(`Admin links the intended PTF through confirmation and recovery at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 850 })
    let account = {
      id: 'ptf',
      full_name: 'Esther Test',
      email: 'esther@example.test',
      role: 'PARTENAIRE',
      state: 'active',
      version: 3,
      application_access: true,
      identity_source: 'keycloak',
      allowed_actions: ['link_partner'],
    }
    const unexpected = []
    const writes = []
    let releaseSave
    await page.route('**/api/v1/**', async (route) => {
      const request = route.request()
      const url = new URL(request.url())
      const path = url.pathname
      if (path === '/api/v1/auth/session' && request.method() === 'GET')
        return route.fulfill({
          json: {
            state: 'verified',
            csrf: 'synthetic-csrf',
            user: {
              id: 'admin',
              email: 'admin@example.test',
              role: 'ADMIN_PLATEFORME',
              identity_source: 'keycloak',
              application_access: true,
            },
            expires_at: new Date(Date.now() + 3600000).toISOString(),
          },
        })
      if (path === '/api/v1/access/users' && request.method() === 'GET')
        return route.fulfill({
          json: { items: [account], total: 1, page: 1, size: 20 },
        })
      if (path === '/api/v1/access/roles/' && request.method() === 'GET')
        return route.fulfill({
          json: {
            object: 'list',
            data: [],
            count: 0,
            next: null,
            previous: null,
          },
        })
      if (
        path === '/api/v1/access/partner-options/' &&
        request.method() === 'GET'
      ) {
        const partners = [
          { id: 'unicef', name: 'UNICEF' },
          { id: 'swiss', name: 'Coopération Suisse' },
        ]
        const data = partners.filter((partner) =>
          partner.name
            .toLowerCase()
            .includes((url.searchParams.get('q') || '').toLowerCase()),
        )
        return route.fulfill({
          json: {
            object: 'list',
            data,
            count: data.length,
            next: null,
            previous: null,
          },
        })
      }
      if (
        path === '/api/v1/access/users/ptf/partner' &&
        request.method() === 'POST'
      ) {
        writes.push(request.postDataJSON())
        if (writes.length === 1)
          return route.fulfill({ status: 503, json: { code: 'unavailable' } })
        await new Promise((resolve) => {
          releaseSave = resolve
        })
        account = {
          ...account,
          partner_id: 'swiss',
          partner_name: 'Coopération Suisse',
          version: 4,
          allowed_actions: [],
        }
        return route.fulfill({ status: 204 })
      }
      unexpected.push(`${request.method()} ${path}`)
      return route.fulfill({
        status: 500,
        json: { code: 'unexpected_request' },
      })
    })

    await page.goto('/')
    await expect(page).toHaveURL(/\/access\/users$/)
    const row = page.getByRole('row').filter({ hasText: 'esther@example.test' })
    await expect(row).toContainText('Esther Test')
    await expect(
      page.getByRole('button', { name: 'Inviter un utilisateur' }),
    ).toHaveCount(0)
    const actions = row.getByRole('button', {
      name: 'Actions pour Esther Test',
    })
    await actions.click()
    await page
      .getByRole('button', { name: 'Associer un partenaire', exact: true })
      .click()
    const dialog = page.getByRole('dialog', {
      name: 'Associer un partenaire',
      exact: true,
    })
    await expect(dialog).toContainText('esther@example.test')
    const submit = dialog.getByRole('button', {
      name: 'Associer le partenaire',
    })
    await expect(submit).toBeDisabled()
    await dialog.press('Tab')
    expect(
      await dialog.evaluate((node) => node.contains(document.activeElement)),
    ).toBe(true)
    await dialog.press('Escape')
    await expect(dialog).toHaveCount(0)
    await expect(actions).toBeFocused()
    await actions.click()
    await page
      .getByRole('button', { name: 'Associer un partenaire', exact: true })
      .click()
    const picker = dialog.getByRole('button', {
      name: 'Partenaire',
      exact: true,
    })
    await picker.focus()
    await page.keyboard.press('Enter')
    const search = dialog.getByRole('searchbox', {
      name: 'Rechercher un partenaire',
    })
    await expect(search).toBeFocused()
    await search.fill('Suisse')
    const choice = dialog.getByRole('button', {
      name: 'Coopération Suisse',
      exact: true,
    })
    await expect(choice).toBeVisible()
    await search.press('Enter')
    expect(writes).toHaveLength(0)
    await search.press('Tab')
    await expect(choice).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(picker).toHaveText('Coopération Suisse')
    await expect(
      dialog.getByText(
        'Une fois confirmée, cette association ne pourra plus être modifiée.',
      ),
    ).toHaveCount(0)
    await submit.click()
    const confirmation = page.getByRole('dialog', {
      name: 'Confirmer l’association',
      exact: true,
    })
    await expect(confirmation).toContainText(
      'Associer Esther Test au partenaire Coopération Suisse ?',
    )
    await expect(confirmation).toContainText(
      'Une fois confirmée, cette association ne pourra plus être modifiée.',
    )
    await confirmation.getByRole('button', { name: 'Annuler' }).click()
    await expect(submit).toBeFocused()
    await expect(picker).toHaveText('Coopération Suisse')
    expect(writes).toHaveLength(0)
    await submit.click()
    const confirm = confirmation.getByRole('button', {
      name: 'Confirmer l’association',
    })
    await confirm.click()
    await expect(confirmation.getByRole('alert')).toContainText(
      'L’association n’a pas pu être confirmée.',
    )
    expect(writes).toEqual([{ partner_id: 'swiss', expected_version: 3 }])
    await confirm.click()
    await expect.poll(() => typeof releaseSave).toBe('function')
    await expect(confirm).toBeDisabled()
    await expect(
      confirmation.getByRole('button', { name: 'Annuler' }),
    ).toBeDisabled()
    expect(writes).toHaveLength(2)
    releaseSave()
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await expect(row).toContainText('Coopération Suisse')
    await expect(actions).toHaveCount(0)
    await expect(row.getByRole('button', { name: 'Permissions' })).toBeVisible()
    expect(writes).toEqual(
      Array(2).fill({ partner_id: 'swiss', expected_version: 3 }),
    )
    expect(unexpected).toEqual([])
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true)
    await page.screenshot({
      path: test.info().outputPath('linked-partner.png'),
    })
  })
}
