import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, test, vi } from 'vitest'
import { KeycloakLogin } from '@/pages/Auth/components/KeycloakLogin'
import { LogoutProvider, useLogout } from './LogoutProvider'

const mocks = vi.hoisted(() => ({
  auth: vi.fn(),
  access: {
    session: { csrf: 'synthetic-csrf' },
    holdLogout: vi.fn(),
    releaseLogout: vi.fn(),
    verify: vi.fn(),
  },
}))
vi.mock('@/hooks/useAPI', () => ({
  default: () => ({ api: { auth: mocks.auth } }),
}))
vi.mock('@tanstack/react-router', () => ({ useRouterState: () => undefined }))
vi.mock('@/context/AccessProvider', () => ({
  useAccess: () => mocks.access,
  broadcastAuthenticationChange: vi.fn(),
}))

function mount(children) {
  const assign = vi.fn()
  const realWindow = window
  vi.stubGlobal(
    'window',
    new Proxy(realWindow, {
      get(target, key) {
        return key === 'location' ? { assign } : Reflect.get(target, key)
      },
    }),
  )
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  render(
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>,
  )
  return assign
}

function LogoutButton() {
  const { logout, busy } = useLogout()
  return (
    <button disabled={busy} onClick={logout}>
      Déconnexion
    </button>
  )
}

test('ministry login follows the server-provided authorization URL', async () => {
  const destination =
    'https://sso.example.test/auth?state=synthetic&code_challenge=synthetic'
  mocks.auth.mockResolvedValue({ authorization_url: destination })
  const assign = mount(
    <KeycloakLogin session={{ sso: 'ready', csrf: 'synthetic-csrf' }} />,
  )
  await userEvent.click(
    screen.getByRole('button', { name: 'Connexion ministère' }),
  )
  await waitFor(() => expect(assign).toHaveBeenCalledWith(destination))
  expect(mocks.auth).toHaveBeenCalledWith(
    'keycloak/start',
    expect.objectContaining({ body: {}, csrf: 'synthetic-csrf' }),
  )
})

test('failed ministry login allows retry without switching to standard login', async () => {
  mocks.auth.mockRejectedValue(new Error('Unavailable'))
  const assign = mount(
    <KeycloakLogin session={{ sso: 'ready', csrf: 'synthetic-csrf' }} />,
  )
  await userEvent.click(
    screen.getByRole('button', { name: 'Connexion ministère' }),
  )
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'SIGRE ne peut pas terminer la connexion pour le moment',
  )
  expect(
    screen.getByRole('button', { name: 'Connexion ministère' }),
  ).toBeEnabled()
  expect(assign).not.toHaveBeenCalled()
})

test('failed ministry login displays the server request reference', async () => {
  mocks.auth.mockRejectedValue(
    Object.assign(new Error('Unavailable'), {
      requestId: '11111111-1111-4111-8111-111111111111',
    }),
  )
  const assign = mount(
    <KeycloakLogin session={{ sso: 'ready', csrf: 'synthetic-csrf' }} />,
  )
  await userEvent.click(
    screen.getByRole('button', { name: 'Connexion ministère' }),
  )
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Référence de suivi : 11111111-1111-4111-8111-111111111111',
  )
  expect(assign).not.toHaveBeenCalled()
})

test.each([null, 'https://sso.example.test/logout?client_id=sigre'])(
  'logout closes the local session before optional provider navigation (%s)',
  async (destination) => {
    mocks.auth.mockResolvedValue({
      headers: new Headers(
        destination ? { 'X-MJL-Logout-URL': destination } : {},
      ),
    })
    mocks.access.verify.mockResolvedValue({ state: 'anonymous' })
    const assign = mount(
      <LogoutProvider>
        <LogoutButton />
      </LogoutProvider>,
    )
    await userEvent.click(screen.getByRole('button', { name: 'Déconnexion' }))
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Déconnexion' })).toBeEnabled(),
    )
    expect(mocks.auth).toHaveBeenCalledWith(
      'logout',
      expect.objectContaining({
        body: {},
        csrf: 'synthetic-csrf',
        returnResponse: true,
      }),
    )
    expect(mocks.access.verify).toHaveBeenCalledWith({
      manual: true,
      reason: 'logout-complete',
    })
    if (destination) expect(assign).toHaveBeenCalledWith(destination)
    else expect(assign).not.toHaveBeenCalled()
  },
)
