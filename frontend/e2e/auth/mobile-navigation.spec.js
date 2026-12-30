import { test, expect } from '@playwright/test'

test('mobile navigation supports keyboard dismissal and closes after profile navigation', async ({
  page,
}) => {
  const unexpected = []
  const user = {
    id: 'admin',
    full_name: 'Admin Test',
    first_name: 'Admin',
    last_name: 'Test',
    email: 'admin@example.test',
    role: 'ADMIN_PLATEFORME',
  }
  await page.route('**/api/v1/**', (route) => {
    const path = new URL(route.request().url()).pathname
    if (path === '/api/v1/auth/session')
      return route.fulfill({
        json: {
          state: 'verified',
          csrf: 'fixture',
          user,
          expires_at: new Date(Date.now() + 3600000).toISOString(),
        },
      })
    if (path === '/api/v1/auth/profile/') return route.fulfill({ json: user })
    unexpected.push(path)
    return route.fulfill({ status: 500, json: { code: 'unexpected_request' } })
  })
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/profile')
  const opener = page.getByRole('button', { name: 'Ouvrir le menu' })
  const navigation = page.getByRole('navigation', { name: 'Administration' })
  await expect(page.getByRole('heading', { name: 'Mon profil' })).toBeVisible()
  await expect(navigation).toBeHidden()
  await opener.focus()
  await page.keyboard.press('Enter')
  await expect(navigation).toBeVisible()
  await navigation.getByRole('link', { name: 'Utilisateurs' }).focus()
  await page.keyboard.press('Escape')
  await expect(navigation).toBeHidden()
  await expect(opener).toBeFocused()

  // A verified fallback page retains the same sidebar, allowing a real route
  // change through the nested account menu without unrelated list fixtures.
  await page.goto('/page-inexistante')
  await opener.click()
  await page.getByRole('button', { name: 'Mon compte', exact: true }).click()
  await page.getByRole('menuitem', { name: 'Mon profil' }).click()
  await expect(page).toHaveURL(/\/profile$/)
  await expect(page.getByRole('heading', { name: 'Mon profil' })).toBeVisible()
  await expect(navigation).toBeHidden()
  await opener.click()
  await page.getByRole('button', { name: 'Mon compte', exact: true }).click()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('menu', { name: 'Mon compte' })).toBeHidden()
  await expect(navigation).toBeVisible()
  await expect(
    page.getByRole('button', { name: 'Mon compte', exact: true }),
  ).toBeFocused()
  expect(unexpected).toEqual([])
})
