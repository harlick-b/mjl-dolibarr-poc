import { businessActionClassName } from '@/components/ui/button-variants'
import { Link } from '@tanstack/react-router'
import { workspacePath } from '@/helpers/userRoles'
import { FallbackState } from '@/components/shared/FallbackState'
import { strings } from '@/locales/fr/common'

export function AccessDeniedState({ role }) {
  return (
    <FallbackState
      title={strings.accessDenied}
      action={
        <Link to={workspacePath(role)} className={businessActionClassName}>
          {strings.returnToWorkspace}
        </Link>
      }
    >
      <p>{strings.accessDeniedMessage}</p>
    </FallbackState>
  )
}
