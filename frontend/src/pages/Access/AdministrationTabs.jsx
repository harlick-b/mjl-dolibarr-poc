import { Link } from '@tanstack/react-router'
import { Urls } from '@/data/Urls'
import { strings as t } from '@/locales/fr/Roles'

export function AdministrationTabs({ active }) {
  return (
    <nav
      aria-label={t.administration}
      className="mb-6 flex gap-6 border-b border-border"
    >
      {[
        [Urls.accessUsers, t.users],
        [Urls.accessRoles, t.roles],
      ].map(([to, label]) => (
        <Link
          key={to}
          to={to}
          className={`py-3 text-sm ${active === to ? 'border-b-2 border-primary text-primary' : 'text-muted-foreground'}`}
          aria-current={active === to ? 'page' : undefined}
        >
          {label}
        </Link>
      ))}
    </nav>
  )
}
