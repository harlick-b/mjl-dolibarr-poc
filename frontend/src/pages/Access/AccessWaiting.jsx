import { Link } from '@tanstack/react-router'
import { Helmet } from 'react-helmet-async'
import { FallbackState } from '@/components/shared/FallbackState'
import { Button } from '@/components/ui/button'
import { Urls } from '@/data/Urls'
import { appTitle } from '@/data/Branding'
import { strings } from '@/locales/fr/AccessView'

export function AccessWaiting() {
  return (
    <>
      <Helmet>
        <title>{appTitle(strings.waitingTitle)}</title>
      </Helmet>
      <FallbackState
        title={strings.waitingTitle}
        action={
          <Button asChild>
            <Link to={Urls.logout}>{strings.waitingLogout}</Link>
          </Button>
        }
      >
        <p>{strings.waitingMessage}</p>
      </FallbackState>
    </>
  )
}
