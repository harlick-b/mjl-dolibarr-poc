import { useMutation } from '@tanstack/react-query'
import { useRouterState } from '@tanstack/react-router'
import { Button } from '@/components/ui/button'
import useAPI from '@/hooks/useAPI'
import { strings } from '@/locales/fr/AuthView'

export function KeycloakLogin({ session, disabled }) {
  const { api } = useAPI()
  const reason = useRouterState({
    select: (state) => state.location.search.sso,
  })
  const mutation = useMutation({
    mutationKey: ['auth', 'keycloak'],
    retry: false,
    mutationFn: async () => {
      const result = await api.auth('keycloak/start', {
        body: {},
        csrf: session.csrf,
        signal: AbortSignal.timeout(15_000),
      })
      const url = new URL(result.authorization_url)
      if (url.protocol !== 'https:' || url.username || url.password)
        throw new Error('Invalid redirect')
      window.location.assign(url.href)
    },
    meta: { localError: true },
  })
  if (!session?.sso || session.sso === 'disabled') return null
  const messages = {
    denied: strings.ssoDenied,
    conflict: strings.ssoConflict,
    cancelled: strings.ssoCancelled,
    unavailable: strings.ssoUnavailable,
    invalid: strings.ssoInvalid,
  }
  const message = mutation.isError
    ? strings.ssoUnavailable
    : messages[reason] ||
      (session.sso !== 'ready' ? strings.ssoUnavailable : null)
  return (
    <section aria-label={strings.ssoLogin} className="grid gap-3 mb-6">
      {message && <p role="alert">{message}</p>}
      <Button
        type="button"
        variant="auth"
        loading={mutation.isPending}
        disabled={disabled || mutation.isPending || session.sso !== 'ready'}
        onClick={() => mutation.mutate()}
      >
        {strings.ssoLogin}
      </Button>
      <h2 className="mt-4 text-sm font-semibold">{strings.standardLogin}</h2>
    </section>
  )
}
