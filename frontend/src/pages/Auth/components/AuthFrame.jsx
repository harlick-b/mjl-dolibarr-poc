import { Helmet } from 'react-helmet-async'
import { LoaderCircle } from 'lucide-react'
import { ApplicationSidebar } from '@/components/shared/ApplicationSidebar'
import { AuthCard } from './AuthCard'
import { PageLoading } from '@/components/shared/PageLoading'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { strings } from '@/locales/fr/AuthView'
import { strings as common } from '@/locales/fr/common'
import { authTitle } from '../auth-title'
import { APP_NAME, appTitle } from '@/data/Branding'

export function AuthFrame({
  user,
  title,
  busy,
  children,
  loading = false,
  ministryOnly = false,
}) {
  return (
    <div
      className={
        user
          ? 'grid grid-cols-[256px_minmax(0,_1fr)] min-h-screen [&_small]:block [&_small]:text-muted-foreground [&_small]:mt-1 max-[761px]:grid-cols-[minmax(0,_1fr)]'
          : 'min-h-dvh grid grid-cols-[min(360px,_24%)_minmax(0,_1fr)] max-[761px]:grid-cols-1'
      }
      data-ui={user ? 'access-layout' : 'auth-layout'}
    >
      <Helmet>
        <title>{appTitle(title)}</title>
      </Helmet>
      {user ? (
        <ApplicationSidebar user={user} />
      ) : (
        <aside
          className="relative overflow-hidden bg-navy max-[761px]:hidden"
          data-ui="auth-brand"
          aria-hidden="true"
        >
          {[
            'top-[20%] left-[15%]',
            'top-[30%] left-[30%]',
            'top-[40%] left-[45%]',
            'top-[50%] left-[60%]',
          ].map((position) => (
            <span
              key={position}
              className={cn(
                'absolute h-[110%] w-[110%] -rotate-12 rounded-t-[999px] border border-support/25 bg-linear-to-r from-support/20 to-transparent',
                position,
              )}
            />
          ))}
        </aside>
      )}
      <main
        className={cn(
          'grid min-w-0 gap-8 px-8 py-6 max-[761px]:gap-6 max-[761px]:px-4',
          user
            ? 'grid-rows-1'
            : ministryOnly
              ? 'place-items-center bg-background'
              : 'grid-rows-[auto_1fr]',
        )}
      >
        {!user && !ministryOnly && (
          <header className="flex items-center text-navy">
            <img
              className="rounded-control"
              src="/logo-192.png"
              alt={APP_NAME}
              width="36"
              height="36"
            />
          </header>
        )}
        {loading || ministryOnly ? (
          children
        ) : (
          <AuthCard busy={busy}>{children}</AuthCard>
        )}
      </main>
    </div>
  )
}

export function AuthLoading({ path }) {
  return (
    <AuthFrame title={authTitle(path)} busy loading>
      <PageLoading title={authTitle(path)} className="min-h-0 h-full" />
    </AuthFrame>
  )
}

export function AccessVerificationState({
  failed = false,
  offline = false,
  onRetry,
}) {
  const title = offline
    ? strings.offlineTitle
    : failed
      ? strings.verificationFailed
      : strings.verificationTitle
  return (
    <AuthFrame title={title} busy={!failed}>
      <div
        className="grid gap-4 [&_p]:m-0 [&_[data-ui~='auth-primary']]:mt-2"
        role={failed ? 'alert' : 'status'}
        aria-label={failed ? undefined : strings.verificationTitle}
        aria-busy={failed ? undefined : 'true'}
      >
        <div className="flex items-center gap-3">
          {!failed && (
            <LoaderCircle
              className="text-primary animate-spin [animation-duration:0.8s]"
              size={22}
              aria-hidden="true"
            />
          )}
          <h1>{title}</h1>
        </div>
        <p>
          {offline
            ? strings.offlineMessage
            : failed
              ? strings.verificationFailedMessage
              : strings.verificationMessage}
        </p>
        {failed && (
          <Button
            variant="auth"
            data-ui="auth-primary"
            onClick={onRetry}
            type="button"
          >
            {common.retry}
          </Button>
        )}
      </div>
    </AuthFrame>
  )
}
