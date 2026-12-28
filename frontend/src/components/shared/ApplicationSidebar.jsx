import { Urls } from '@/data/Urls'
import { Link, useLocation, useRouter } from '@tanstack/react-router'
import { useEffect, useRef, useState } from 'react'
import {
  LayoutDashboard,
  Folder,
  ClipboardList,
  Building2,
  Users,
  History,
  Download,
  Menu,
  X,
} from 'lucide-react'
import { authorization, pageForPath } from '@/helpers/userRoles'
import { NotificationMenu } from '@/components/shared/notifications/NotificationMenu'
import { AccountMenu } from './AccountMenu'
import { strings } from '@/locales/fr/Navigation'
import { APP_NAME } from '@/data/Branding'
const icons = {
  dashboard: LayoutDashboard,
  planning: Folder,
  execution: ClipboardList,
  partners: Building2,
  projects: Folder,
  accounts: Users,
  audit: History,
  exports: Download,
}
export function ApplicationSidebar({ user }) {
  const location = useLocation()
  const path = location.pathname
  const router = useRouter()
  const menuButton = useRef(null)
  const [mobileOpen, setMobileOpen] = useState(false)
  const policy = authorization(user ? { state: 'verified', user } : null)
  const active = pageForPath(path)?.id

  useEffect(
    () => router.subscribe('onResolved', () => setMobileOpen(false)),
    [router],
  )

  return (
    <aside
      data-ui="access-sidebar"
      className="sticky top-0 flex h-dvh min-w-0 flex-col border-r border-border bg-white max-[761px]:static max-[761px]:h-auto max-[761px]:border-r-0 max-[761px]:border-b"
      onKeyDown={(event) => {
        if (
          event.key === 'Escape' &&
          mobileOpen &&
          !event.defaultPrevented &&
          !event.target.closest('[role="menu"], [aria-haspopup="menu"], dialog')
        ) {
          event.preventDefault()
          setMobileOpen(false)
          menuButton.current?.focus()
        }
      }}
    >
      <div className="flex h-24 shrink-0 items-center justify-between px-6 max-[761px]:h-16">
        <Link
          to={policy.workspace}
          aria-label={
            policy.workspace === Urls.dashboard
              ? strings.brand
              : `${APP_NAME} - ${strings.accounts}`
          }
          className="flex items-center"
          onClick={() => setMobileOpen(false)}
        >
          <img
            src="/logo-192.png"
            alt=""
            width="40"
            height="40"
            className="rounded-control"
          />
        </Link>
        <button
          ref={menuButton}
          type="button"
          className="hidden min-h-11 min-w-11 items-center justify-center rounded-control border border-strong-border text-navy hover:bg-background focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary max-[761px]:inline-flex"
          aria-label={mobileOpen ? strings.close : strings.openMenu}
          aria-expanded={mobileOpen}
          aria-controls="application-navigation"
          onClick={() => setMobileOpen((open) => !open)}
        >
          {mobileOpen ? (
            <X size={20} aria-hidden="true" />
          ) : (
            <Menu size={20} aria-hidden="true" />
          )}
        </button>
      </div>
      <div
        id="application-navigation"
        className={`${mobileOpen ? 'flex' : 'hidden'} min-h-0 flex-1 flex-col max-[761px]:border-t max-[761px]:border-border min-[762px]:flex`}
      >
        {policy.can('partner') && (
          <p className="px-6 pb-4 text-xs text-muted-foreground">
            {strings.partnerSpace}
            <span className="block">{strings.readOnly}</span>
          </p>
        )}
        <nav
          aria-label={
            policy.can('accounts')
              ? strings.administration
              : policy.can('partner')
                ? strings.partnerSpace
                : strings.workspace
          }
          className="grid min-h-0 content-start gap-2 overflow-y-auto px-4 py-3 max-[761px]:overflow-visible"
        >
          {policy.navigation.map((page) => {
            const Icon = icons[page.icon]
            return (
              <Link
                key={page.id}
                to={page.path}
                activeOptions={{ exact: true }}
                activeProps={{
                  'aria-current': active === page.id ? 'page' : undefined,
                }}
                aria-current={active === page.id ? 'page' : undefined}
                onClick={() => setMobileOpen(false)}
                className="flex min-h-11 min-w-0 items-center gap-3 rounded-card px-3 py-2 text-sm text-navy hover:bg-background aria-[current=page]:bg-selected aria-[current=page]:font-semibold aria-[current=page]:text-primary"
              >
                <Icon size={18} aria-hidden="true" />
                {page.label}
              </Link>
            )
          })}
        </nav>
        <div className="mt-auto min-w-0 shrink-0 px-4 pb-4 pt-6">
          <NotificationMenu />
          <AccountMenu user={user} />
        </div>
      </div>
    </aside>
  )
}
