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
  const reference = useRouterState({
    select: (state) => state.location.search.sso_ref,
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
  const standardLoginEnabled = session?.standard_login_enabled !== false
  if (!session?.sso || (session.sso === 'disabled' && standardLoginEnabled))
    return null
  const messages = {
    access_missing: strings.ssoAccessMissing,
    role_incompatible: strings.ssoRoleIncompatible,
    identity_unverified: strings.ssoIdentityUnverified,
    account_inactive: strings.ssoAccountInactive,
    account_login_method_mismatch: strings.ssoAccountLoginMethodMismatch,
    email_conflict: strings.ssoConflict,
    application_unavailable: strings.ssoApplicationUnavailable,
    request_expired: strings.ssoRequestExpired,
    provider_rejected: strings.ssoProviderRejected,
    provider_failure: strings.ssoProviderFailure,
    provider_unavailable: strings.ssoProviderFailure,
    denied: strings.ssoIdentityUnverified,
    conflict: strings.ssoConflict,
    cancelled: strings.ssoCancelled,
    unavailable: strings.ssoProviderFailure,
    invalid: strings.ssoRequestExpired,
  }
  const message = mutation.isError
    ? mutation.error?.code === 'sso_unavailable'
      ? strings.ssoProviderFailure
      : strings.ssoApplicationUnavailable
    : messages[reason] ||
      (session.sso !== 'ready' ? strings.ssoProviderFailure : null)
  const candidateReference = reference || mutation.error?.requestId
  const supportReference =
    typeof candidateReference === 'string' &&
    /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(
      candidateReference,
    )
      ? candidateReference
      : undefined
  return (
    <section
      aria-label={strings.ssoLogin}
      className={standardLoginEnabled ? 'grid gap-3 mb-6' : 'grid w-full gap-3'}
    >
      {message && (
        <div role="alert" className="grid gap-1 text-sm leading-5 text-danger">
          <p className="m-0">{message}</p>
          {supportReference && (
            <p className="m-0 wrap-anywhere">
              {strings.ssoReference}{' '}
              <span className="font-medium">{supportReference}</span>
            </p>
          )}
        </div>
      )}
      <Button
        className={
          !standardLoginEnabled
            ? 'h-[46px] min-h-[46px] w-full rounded-card'
            : undefined
        }
        type="button"
        variant="auth"
        loading={mutation.isPending}
        disabled={disabled || mutation.isPending || session.sso !== 'ready'}
        onClick={() => mutation.mutate()}
      >
        {standardLoginEnabled ? strings.ssoLogin : strings.loginSubmit}
      </Button>
    </section>
  )
}
