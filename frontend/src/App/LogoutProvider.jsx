/* eslint-disable react-refresh/only-export-components -- one logout context and its consumer. */
import { createContext, useContext, useRef, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import useAPI from '@/hooks/useAPI'
import {
  useAccess,
  broadcastAuthenticationChange,
} from '@/context/AccessProvider'
import { PageLoading } from '@/components/shared/PageLoading'
import { FallbackState } from '@/components/shared/FallbackState'
import { Button } from '@/components/ui/button'
import { strings } from '@/locales/fr/AuthView'

const LogoutContext = createContext(null)
export function LogoutProvider({ children }) {
  const access = useAccess()
  const { api } = useAPI()
  const running = useRef(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(false)
  const mutation = useMutation({
    mutationKey: ['auth', 'logout'],
    retry: false,
    networkMode: 'always',
    mutationFn: (csrf) =>
      api.auth('logout', {
        body: {},
        returnResponse: true,
        csrf,
        signal: AbortSignal.timeout(10_000),
      }),
    meta: { localError: true },
  })
  async function logout() {
    if (running.current) return
    running.current = true
    setBusy(true)
    setError(false)
    let csrf = access.session?.csrf
    const recovering = access.reason === 'service-unavailable'
    const held = access.reason === 'logout' || recovering
    access.holdLogout(csrf)
    try {
      if (held || !csrf) csrf = await access.prepareLogout()
      const result = await mutation.mutateAsync(csrf)
      broadcastAuthenticationChange()
      access.releaseLogout()
      const fresh = await access.verify({
        manual: true,
        reason: 'logout-complete',
      })
      if (fresh?.state !== 'anonymous') {
        access.holdLogout(fresh?.csrf)
        throw new Error('Logout context changed')
      }
      const destination = result?.headers?.get('X-MJL-Logout-URL')
      if (destination) {
        const url = new URL(destination)
        if (url.protocol !== 'https:' || url.username || url.password)
          throw new Error('Invalid logout redirect')
        window.location.assign(url.href)
      }
    } catch (error) {
      if (
        recovering ||
        error?.status >= 500 ||
        ['network', 'timeout'].includes(error?.kind) ||
        error?.name === 'TimeoutError'
      ) {
        access.holdUnavailable()
      } else setError(true)
    } finally {
      running.current = false
      setBusy(false)
      mutation.reset()
    }
  }
  return (
    <LogoutContext.Provider value={{ logout, busy, error }}>
      {children}
    </LogoutContext.Provider>
  )
}
export const useLogout = () => useContext(LogoutContext)

export function LogoutScreen() {
  const { logout, busy } = useLogout()
  return (
    <main
      className="min-h-dvh grid place-items-center bg-background px-6"
      data-ui="logout-screen"
    >
      {busy ? (
        <PageLoading
          title={strings.logoutHeading}
          label={strings.logoutHeading}
          className="min-h-0"
        />
      ) : (
        <FallbackState
          title={strings.logoutHeading}
          action={
            <Button type="button" onClick={logout}>
              {strings.retryLogout}
            </Button>
          }
        >
          <p>{strings.logoutUnconfirmed}</p>
        </FallbackState>
      )}
    </main>
  )
}
